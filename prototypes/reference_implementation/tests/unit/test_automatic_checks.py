"""
Pruebas de los ítems automáticos de la lista de verificación (thesis/QUALITY_CHECKLIST.md; V-07, fase 2).

Cubren el silabeo del español y el índice de Flesch-Szigriszt (C1), los códigos de destreza (A4), las opciones
de las evaluaciones (E1, E3, E4, E5, K1) y el resultado de los ejemplos resueltos (K2). Sin llamadas a proveedores.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from judge import automatic_checks as checks  # noqa: E402

CURRICULUM_DIR = ROOT / "src" / "cloud_generation_service" / "rag" / "curriculum_data"


@pytest.mark.parametrize(
    "word, syllables",
    [
        ("casa", 2), ("poeta", 3), ("aire", 2), ("río", 2), ("país", 2), ("ciudad", 2), ("guerra", 2),
        ("queso", 2), ("pingüino", 3), ("buey", 1), ("Uruguay", 3), ("hoy", 1), ("muy", 1), ("y", 1),
        ("aéreo", 4), ("leer", 2), ("murciélago", 4), ("acción", 2), ("oír", 2), ("baúl", 2), ("ahí", 2),
        ("prohibido", 4), ("aceleración", 5), ("fuerza", 2), ("ACELERACIÓN", 5), ("x", 1),
    ],
)
def test_spanish_syllable_count(word, syllables):
    assert checks.count_syllables(word) == syllables


def test_readability_uses_the_flesch_szigriszt_formula():
    # 7 palabras, 11 sílabas (la·ca-sa·es·ro-ja / el·pe-rro·co-me), 2 frases.
    measure = checks.readability("La casa es roja. El perro come.")

    assert (measure["palabras"], measure["silabas"], measure["frases"]) == (7, 11, 2)
    assert measure["ifsz"] == pytest.approx(206.835 - 62.3 * 11 / 7 - 7 / 2, abs=0.01)


def test_decimal_points_do_not_split_sentences_but_line_breaks_do():
    assert checks.readability("La masa es 3.5 kg. Luego sube.")["frases"] == 2
    assert checks.readability("Primero mide\nDespués anota")["frases"] == 2


def test_text_without_words_has_no_index():
    assert checks.readability("3 + 4 = 7")["ifsz"] is None


def _node(*texts, artifact_type="THEORETICAL_EXPLANATION", rubric=None):
    artifacts = [{"artifact_type": artifact_type, "content_payload": {"text_content": text}} for text in texts]
    if rubric is not None:
        artifacts[-1]["content_payload"]["assessment_rubric"] = rubric
    return {"artifacts": artifacts}


def test_readability_threshold_separates_simple_and_dense_text():
    simple = _node("La casa es roja. El perro come pan. Ana lee un libro.")
    dense = _node(
        "La caracterización termodinámica experimental correspondiente necesariamente presupone "
        "consideraciones metodológicas extraordinariamente especializadas e interdisciplinarias."
    )

    assert checks.check_readability(simple)["resultado"] == checks.CUMPLE
    result = checks.check_readability(dense)
    assert result["resultado"] == checks.NO_CUMPLE and result["umbral"] == 55.0


def _bundle(*references):
    return {"curriculum_metadata": {"rag_source_references": list(references)}}


def test_declared_codes_are_extracted_from_free_text_references():
    result = checks.check_declared_codes(
        _bundle("MINEDUC-M.4.1.21", "CN.4.2.3 - Currículo Nacional (MINEDUC, 2019), p. 205", "https://example.org"),
        {"M.4.1.21", "CN.4.2.3"},
    )

    assert result["resultado"] == checks.CUMPLE
    assert result["codigos"] == ["CN.4.2.3", "M.4.1.21"]
    assert result["referencias_sin_codigo"] == ["https://example.org"]


def test_unknown_or_missing_codes():
    assert checks.check_declared_codes(_bundle("M.4.9.99"), {"M.4.1.8"})["resultado"] == checks.NO_CUMPLE
    assert checks.check_declared_codes(_bundle("Fuente sin código"), {"M.4.1.8"})["resultado"] == checks.NO_APLICA


def test_curriculum_codes_are_loaded_from_the_seed_files(tmp_path):
    (tmp_path / "seed.json").write_text(
        json.dumps([{"curriculum_standard_code": "M.4.1.8"}, {"fragment_id": "sin código"}]), encoding="utf-8"
    )

    assert checks.load_curriculum_codes(tmp_path) == {"M.4.1.8"}
    assert "M.4.1.8" in checks.load_curriculum_codes(CURRICULUM_DIR)


def _option(text, correct=False):
    return {"text": text, "is_correct": correct, "pedagogical_explanation": "", "misconception_type": None if correct else "error"}


def _rubric(*options, question="¿Cuál es la fuerza neta?"):
    return {"question_prompt": question, "options": list(options)}


def test_well_formed_assessment_passes_every_option_item():
    result = checks.check_options(_rubric(_option("12 N", True), _option("20 N"), _option("28 N")))

    assert {item: result[item] for item in ("E1", "E3", "E4", "E5")} == dict.fromkeys(("E1", "E3", "E4", "E5"), checks.CUMPLE)
    assert result["K1"] == checks.NO_APLICA


def test_option_flaws_are_detected():
    two_correct = checks.check_options(_rubric(_option("12 N", True), _option("20 N", True), _option("28 N")))
    repeated = checks.check_options(_rubric(_option("12 N", True), _option("Doce N."), _option("doce n")))
    all_above = checks.check_options(_rubric(_option("12 N", True), _option("20 N"), _option("Todas las anteriores")))
    longest = checks.check_options(
        _rubric(_option("12 N, porque se restan las fuerzas de sentidos contrarios", True), _option("20 N"), _option("28 N"))
    )

    assert two_correct["E1"] == checks.NO_CUMPLE and two_correct["E5"] == checks.NO_APLICA
    assert repeated["E3"] == checks.NO_CUMPLE and repeated["evidencia"]["opciones_repetidas"] == ["doce n"]
    assert all_above["E4"] == checks.NO_CUMPLE
    assert longest["E5"] == checks.NO_CUMPLE


@pytest.mark.parametrize(
    "text", ["Todas las anteriores", "Ninguna de las anteriores", "ninguna de las opciones anteriores", "Todas son correctas"]
)
def test_all_or_none_of_the_above_variants(text):
    assert checks.check_options(_rubric(_option("12 N", True), _option("20 N"), _option(text)))["E4"] == checks.NO_CUMPLE


def test_correct_option_slightly_longer_is_not_conspicuous():
    result = checks.check_options(_rubric(_option("12 N a la derecha", True), _option("20 N a la izquierda"), _option("28 N")))

    assert result["E5"] == checks.CUMPLE


def test_wrong_key_on_a_linear_equation_fails_k1():
    rubric = _rubric(_option("x = 7", True), _option("x = 5"), question="Resuelve la ecuación 3x + 5 = 20.")

    assert checks.check_options(rubric)["K1"] == checks.NO_CUMPLE


def test_options_that_differ_only_in_operators_are_not_repeated():
    result = checks.check_options(_rubric(_option("n + 6", True), _option("6n"), _option("n − 6")))

    assert result["E3"] == checks.CUMPLE


@pytest.mark.parametrize(
    "question, correct_text",
    [
        # Falsos positivos de deterministic.check_assessment en la muestra regenerada del 2026-10-26.
        ("¿Cuál opción presenta la solución de (2/3)x - 4 = 2 y su comprobación correcta?", "x = 9, porque (2/3)·9 - 4 = 6 - 4 = 2."),
        ("En la balanza que representa 4x - 3 = 9, ¿qué acción mantiene el equilibrio?", "Agregar 3 pesas a cada plato, lo que da 4x = 12."),
        ("¿Cuál es la solución del sistema 3x + 2y = 12; 5x - 2y = 4?", "x = 2, y = 3"),
        ("¿Cuál es el par solución de 4x + 3y = 11 y 2x - 5y = -1?", "3"),
    ],
)
def test_key_check_abstains_outside_its_scope(question, correct_text):
    rubric = _rubric(_option(correct_text, True), _option("0"), question=question)

    assert checks.check_options(rubric)["K1"] == checks.NO_APLICA


def test_key_check_accepts_a_pure_result_with_decimal_comma():
    rubric = _rubric(_option("x = 2,5", True), _option("x = 5"), question="Resuelve 2x + 1 = 6.")

    assert checks.check_options(rubric)["K1"] == checks.CUMPLE


def test_worked_example_result_is_recomputed():
    correct = "Resolvemos 3x + 5 = 20. Restamos 5: 3x = 15. Dividimos entre 3: x = 5."
    wrong = "Resolvemos 3x + 5 = 20. Restamos 5: 3x = 15. Dividimos entre 3: x = 6."

    assert checks.check_worked_example(correct)["resultado"] == checks.CUMPLE
    result = checks.check_worked_example(wrong)
    assert result["resultado"] == checks.NO_CUMPLE and result["esperado"] == "5" and result["declarado"] == "6"


@pytest.mark.parametrize(
    "text",
    [
        "Sistema: x + y = 7 y x - y = 1. Entonces x = 4 e y = 3.",
        "La aceleración es a = 12/3 = 4 m/s².",
        "Una expresión como x = 3x + 1 no es un resultado.",
        "Sin ecuaciones en este texto.",
        # Dos ejemplos en un artefacto y una resolución con error puesta como contraste (muestra regenerada).
        "Ejemplo 1: Resuelve x + 5 = 12, entonces x = 7. Ejemplo 2: Resuelve x - 3 = -7, entonces x = -4.",
        "Resolvemos 4(x + 3) = 2x + 10 y obtenemos x = -1. Un estudiante con error obtiene x = 3,5.",
        "Con 2a + 4c = 80 y a = 10 se obtiene c = 15.",
    ],
)
def test_worked_example_outside_scope_is_not_applicable(text):
    assert checks.check_worked_example(text)["resultado"] == checks.NO_APLICA


def test_check_node_combines_path_node_and_artifact_items():
    node = {
        "artifacts": [
            {"artifact_type": "WORKED_EXAMPLE", "content_payload": {"text_content": "Resolvemos 2x = 8. Entonces x = 4."}},
            {
                "artifact_type": "FORMATIVE_ASSESSMENT",
                "content_payload": {
                    "text_content": "Responde la pregunta.",
                    "assessment_rubric": _rubric(_option("4", True), _option("6"), _option("16")),
                },
            },
        ]
    }

    result = checks.check_node(node, ["N1.A1", "N1.A2"], bundle=_bundle("M.4.1.20"), known_codes={"M.4.1.20"})

    assert result["A4"]["resultado"] == checks.CUMPLE
    assert result["C1"]["resultado"] in (checks.CUMPLE, checks.NO_CUMPLE)
    assert result["artefactos"][0]["K2"] == checks.CUMPLE and "E1" not in result["artefactos"][0]
    assert result["artefactos"][1]["E1"] == checks.CUMPLE and "K2" not in result["artefactos"][1]
