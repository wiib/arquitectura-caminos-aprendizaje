"""
Pruebas unitarias para el recuperador curricular RAG y el almacén vectorial embebido.
"""

import pytest
from src.cloud_generation_service.rag.retriever import CurriculumRetriever
from src.cloud_generation_service.rag.vector_store import EmbeddedVectorStore


def test_vector_store_indexing_and_similarity():
    store = EmbeddedVectorStore()
    docs = [
        {
            "fragment_id": "DOC-1",
            "curriculum_standard_code": "M.4.1.20",
            "content_text": "Resolución de ecuaciones de primer grado con una incógnita en números racionales y balanza.",
            "key_concepts": ["ecuación", "igualdad", "balanza"]
        },
        {
            "fragment_id": "DOC-2",
            "curriculum_standard_code": "M.4.2.1",
            "content_text": "Cálculo del área y perímetro de polígonos regulares y triángulos.",
            "key_concepts": ["geometría", "área", "perímetro"]
        }
    ]
    store.add_documents(docs)
    
    results = store.similarity_search("cómo despejar una ecuación de primer grado", top_k=1)
    
    assert len(results) == 1
    top_doc, score = results[0]
    assert top_doc["curriculum_standard_code"] == "M.4.1.20"
    assert score > 0.0


def test_curriculum_retriever_seed_loading():
    retriever = CurriculumRetriever()
    
    # Debe cargar la semilla seed_math_egb.json y recuperar destrezas relevantes
    context = retriever.retrieve_context("Resolver ecuaciones de primer grado con una incógnita en Q M.4.1.20", top_k=2)
    
    assert "retrieved_fragments" in context
    assert len(context["retrieved_fragments"]) >= 1
    
    codes = [f["curriculum_standard_code"] for f in context["retrieved_fragments"]]
    assert "M.4.1.20" in codes
    
    frag_20 = next(f for f in context["retrieved_fragments"] if f["curriculum_standard_code"] == "M.4.1.20")
    assert "ecuaciones" in frag_20["content_text"].lower() or "balanza" in frag_20["content_text"].lower()
    assert len(frag_20.get("documented_misconceptions", [])) > 0


def test_curriculum_retriever_loads_science_seed():
    retriever = CurriculumRetriever()
    codes = {skill["curriculum_standard_code"] for skill in retriever.list_skills(subject="NATURAL_SCIENCES")}
    assert {"CN.4.1.3", "CN.4.2.3", "CN.4.3.8", "CN.4.3.9", "CN.4.4.7", "CN.4.4.10"} <= codes


def test_retriever_filters_by_subject_and_does_not_mix_science_into_math():
    retriever = CurriculumRetriever()
    context = retriever.retrieve_context(
        "resolver inecuaciones de primer grado con una incógnita en Q",
        top_k=3,
        subject="MATHEMATICS",
        grade_level="EGB_SUPERIOR_9NO",
    )
    codes = [fragment["curriculum_standard_code"] for fragment in context["retrieved_fragments"]]
    assert "M.4.1.21" in codes
    assert codes and all(code.startswith("M.") for code in codes)


def test_retriever_returns_focused_science_context():
    retriever = CurriculumRetriever()
    context = retriever.retrieve_context(
        "explicar el sistema inmunitario, las barreras inmunológicas y la vacunación",
        top_k=3,
        subject="NATURAL_SCIENCES",
        grade_level="EGB_SUPERIOR_9NO",
    )
    codes = [fragment["curriculum_standard_code"] for fragment in context["retrieved_fragments"]]
    assert codes[0] == "CN.4.2.3"
    assert all(code.startswith("CN.") for code in codes)
    assert len(codes) <= 3


# ------------------------------------------------------------------ ampliación a 30 destrezas (D-25)
NEW_SKILL_OBJECTIVES = {
    # Objetivos redactados como los escribiría un docente, sin copiar el texto oficial de la destreza.
    "M.4.1.39": ("MATHEMATICS", "EGB_SUPERIOR_9NO", "Expresar intervalos abiertos y cerrados con notación de intervalos y representarlos en la recta numérica."),
    "M.4.1.50": ("MATHEMATICS", "EGB_SUPERIOR_9NO", "Graficar una función lineal e identificar si es creciente o decreciente a partir de su pendiente."),
    "M.4.1.57": ("MATHEMATICS", "EGB_SUPERIOR_10MO", "Reconocer una función cuadrática y determinar el vértice, el eje de simetría, los máximos y mínimos de la parábola."),
    "M.4.1.59": ("MATHEMATICS", "EGB_SUPERIOR_10MO", "Resolver ecuaciones de segundo grado por factoreo, completación de cuadrados y fórmula general."),
    "M.4.2.6": ("MATHEMATICS", "EGB_SUPERIOR_8VO", "Construir figuras semejantes y calcular longitudes desconocidas usando la razón de semejanza."),
    "M.4.2.15": ("MATHEMATICS", "EGB_SUPERIOR_8VO", "Calcular la hipotenusa o un cateto de un triángulo rectángulo con el teorema de Pitágoras."),
    "M.4.2.18": ("MATHEMATICS", "EGB_SUPERIOR_9NO", "Calcular el área de un polígono regular descomponiéndolo en triángulos con la apotema."),
    "M.4.3.7": ("MATHEMATICS", "EGB_SUPERIOR_9NO", "Calcular la media, la mediana, la moda, la varianza y la desviación estándar de un conjunto de datos."),
    "M.4.3.10": ("MATHEMATICS", "EGB_SUPERIOR_9NO", "Calcular probabilidades contando casos con combinaciones y permutaciones."),
    "CN.4.1.6": ("NATURAL_SCIENCES", "EGB_SUPERIOR_9NO", "Describir las fases de la mitosis y la meiosis y su importancia en el ciclo celular."),
    "CN.4.1.11": ("NATURAL_SCIENCES", "EGB_SUPERIOR_8VO", "Modelar cómo fluye la energía entre productores, consumidores y descomponedores en una red alimenticia."),
    "CN.4.2.7": ("NATURAL_SCIENCES", "EGB_SUPERIOR_10MO", "Explicar cómo se transmiten los virus y qué medidas preventivas evitan el contagio."),
    "CN.4.3.3": ("NATURAL_SCIENCES", "EGB_SUPERIOR_8VO", "Diferenciar la rapidez de la velocidad considerando la dirección del movimiento de un objeto."),
    "CN.4.3.5": ("NATURAL_SCIENCES", "EGB_SUPERIOR_9NO", "Explicar por qué un objeto sometido a fuerzas equilibradas mantiene su velocidad constante."),
    "CN.4.4.3": ("NATURAL_SCIENCES", "EGB_SUPERIOR_8VO", "Describir los planetas, satélites, cometas y asteroides y construir un modelo del sistema solar."),
    "CN.4.4.17": ("NATURAL_SCIENCES", "EGB_SUPERIOR_10MO", "Explicar cómo se forman las rocas ígneas, sedimentarias y metamórficas en el ciclo de las rocas."),
    "CN.4.5.5": ("NATURAL_SCIENCES", "EGB_SUPERIOR_9NO", "Analizar cómo la deforestación, la contaminación y otras actividades humanas afectan los hábitats."),
}


def test_seeds_index_30_entries_with_page_grade_and_sourced_misconceptions():
    retriever = CurriculumRetriever()
    docs = retriever.vector_store.documents
    codes = [doc["curriculum_standard_code"] for doc in docs]
    assert len(docs) == 30 and len(set(codes)) == 30
    assert sum(code.startswith("M.") for code in codes) == 16
    assert sum(code.startswith("CN.") for code in codes) == 14
    assert set(NEW_SKILL_OBJECTIVES) <= set(codes)
    for doc in docs:
        code = doc["curriculum_standard_code"]
        assert doc["fragment_id"] == f"MINEDUC-{code}"
        assert doc["content_text"].startswith(f"Destreza con Criterio de Desempeño {code}: ")
        assert "(MINEDUC, 2019), p" in doc["official_source"], code
        assert doc["grade_level"] in {"EGB_SUPERIOR_8VO", "EGB_SUPERIOR_9NO", "EGB_SUPERIOR_10MO"}
        assert 5 <= len(doc["key_concepts"]) <= 7, code
        assert 1 <= len(doc["documented_misconceptions"]) <= 3, code
        for misconception in doc["documented_misconceptions"]:
            assert misconception["type"] and misconception["description"]
            assert "http" in misconception["source"], code
        if code.startswith("M."):
            assert "Criterio de evaluación CE.M.4." in doc["content_text"], code


@pytest.mark.parametrize("code", sorted(NEW_SKILL_OBJECTIVES))
def test_each_new_skill_is_retrieved_first_for_its_own_objective(code):
    subject, grade, objective = NEW_SKILL_OBJECTIVES[code]
    context = CurriculumRetriever().retrieve_context(objective, top_k=3, subject=subject, grade_level=grade)
    codes = [fragment["curriculum_standard_code"] for fragment in context["retrieved_fragments"]]
    assert codes and codes[0] == code
    prefix = "M." if subject == "MATHEMATICS" else "CN."
    assert all(item.startswith(prefix) for item in codes)
