"""
Pruebas del catálogo curricular expuesto al Portal Web Docente (D-04 paso 1 y D-08 selector de errores)
y de la propagación de los tipos de artefacto solicitados al prompt de generación (D-04 paso 4).
"""

from fastapi.testclient import TestClient

from src.cloud_generation_service.llm.prompt_templates import build_generation_messages
from src.cloud_generation_service.main import app

HEADERS = {"X-User-Id": "docente_portal"}


def _client() -> TestClient:
    return TestClient(app)


# ------------------------------------------------------------------ catálogo de destrezas
def test_skills_requires_gateway_identity():
    with _client() as client:
        assert client.get("/api/v1/curriculum/skills").status_code == 401


def test_skills_lists_seed_catalog_with_misconceptions():
    with _client() as client:
        res = client.get("/api/v1/curriculum/skills", headers=HEADERS)
    assert res.status_code == 200, res.text
    skills = res.json()
    codes = {s["curriculum_standard_code"] for s in skills}
    assert "M.4.1.20" in codes

    eq_linear = next(s for s in skills if s["curriculum_standard_code"] == "M.4.1.20")
    assert eq_linear["topic"]
    assert eq_linear["subject"] == "MATHEMATICS"
    assert eq_linear["grade_level"] == "EGB_SUPERIOR_9NO"
    assert eq_linear["content_text"].startswith("Destreza")
    assert eq_linear["documented_misconceptions"]
    assert {"type", "description"} <= set(eq_linear["documented_misconceptions"][0])


def test_skills_catalog_lists_the_30_skills_by_subject():
    # Ampliación D-25: 16 destrezas de Matemática y 14 de Ciencias Naturales, cada una con sus errores documentados.
    with _client() as client:
        everything = client.get("/api/v1/curriculum/skills", headers=HEADERS)
        math = client.get("/api/v1/curriculum/skills", headers=HEADERS, params={"subject": "MATHEMATICS"})
        science = client.get("/api/v1/curriculum/skills", headers=HEADERS, params={"subject": "NATURAL_SCIENCES"})
    assert everything.status_code == math.status_code == science.status_code == 200
    assert len(everything.json()) == 30
    assert len(math.json()) == 16 and all(s["subject"] == "MATHEMATICS" for s in math.json())
    assert len(science.json()) == 14 and all(s["subject"] == "NATURAL_SCIENCES" for s in science.json())
    assert all(s["documented_misconceptions"] for s in everything.json())
    gravity_swap = {s["curriculum_standard_code"] for s in science.json()}
    assert "CN.4.3.5" in gravity_swap and "CN.4.3.14" not in gravity_swap


def test_skills_filters_by_grade_and_subject():
    with _client() as client:
        by_grade = client.get(
            "/api/v1/curriculum/skills",
            headers=HEADERS,
            params={"grade_level": "EGB_SUPERIOR_8VO"},
        )
        other_subject = client.get(
            "/api/v1/curriculum/skills",
            headers=HEADERS,
            params={"subject": "PHYSICS"},
        )
    assert by_grade.status_code == 200
    assert {s["grade_level"] for s in by_grade.json()} == {"EGB_SUPERIOR_8VO"}
    assert other_subject.status_code == 200
    assert other_subject.json() == []


def test_skills_free_text_search_ranks_the_relevant_destreza_first():
    with _client() as client:
        res = client.get(
            "/api/v1/curriculum/skills",
            headers=HEADERS,
            params={"q": "ecuaciones de primer grado con una incógnita"},
        )
    assert res.status_code == 200
    skills = res.json()
    assert skills, "La búsqueda semántica debe devolver al menos una destreza del currículo indexado."
    assert skills[0]["curriculum_standard_code"] == "M.4.1.20"


def test_get_skill_by_standard_code_fragment_id_and_unknown():
    with _client() as client:
        by_code = client.get("/api/v1/curriculum/skills/M.4.1.20", headers=HEADERS)
        by_fragment = client.get("/api/v1/curriculum/skills/MINEDUC-M.4.1.18", headers=HEADERS)
        unknown = client.get("/api/v1/curriculum/skills/M.9.9.99", headers=HEADERS)

    assert by_code.status_code == 200
    assert by_code.json()["curriculum_standard_code"] == "M.4.1.20"
    assert by_fragment.status_code == 200
    assert by_fragment.json()["curriculum_standard_code"] == "M.4.1.18"
    assert unknown.status_code == 404


# ------------------------------------------------------------------ contrato de generación
def test_generation_messages_include_requested_artifact_types():
    messages = build_generation_messages(
        subject="MATHEMATICS",
        grade_level="EGB_SUPERIOR_9NO",
        learning_objective="Resolver ecuaciones de primer grado con una incógnita en Q.",
        bloom_target="APPLY",
        rag_context={"retrieved_fragments": []},
        requested_artifact_types=["CONTEXTUAL_ANALOGY", "FORMATIVE_ASSESSMENT"],
    )
    user_content = messages[-1]["content"]
    assert "CONTEXTUAL_ANALOGY" in user_content
    assert "FORMATIVE_ASSESSMENT" in user_content


def test_generation_messages_without_artifact_types_do_not_add_the_line():
    messages = build_generation_messages(
        subject="MATHEMATICS",
        grade_level="EGB_SUPERIOR_9NO",
        learning_objective="Resolver ecuaciones de primer grado con una incógnita en Q.",
        bloom_target="APPLY",
        rag_context={"retrieved_fragments": []},
    )
    assert "Tipos de artefacto solicitados" not in messages[-1]["content"]
