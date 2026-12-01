"""
Pruebas de la verificación determinista de ecuaciones de segundo grado (M.4.1.59, PLAN-curriculum-expansion.md fase 2).

Sin llamadas a modelos. Comprueban también que la capa lineal congelada (``deterministic``) no cambia su respuesta
ante una ecuación cuadrática.
"""

import sys
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from judge import deterministic, quadratic  # noqa: E402


@pytest.mark.parametrize(
    "equation, roots",
    [
        ("x² - 5x + 6 = 0", {2, 3}),
        ("x^2 + x = 12", {3, -4}),
        ("2x² = 8", {2, -2}),
        ("x(x − 4) = 0", {0, 4}),
        ("(x - 1)^2 = 0", {1}),
        ("4y² - 4y + 1 = 0", {Fraction(1, 2)}),
        ("6x² - x - 2 = 0", {Fraction(2, 3), Fraction(-1, 2)}),
    ],
)
def test_rational_roots_are_exact(equation, roots):
    assert quadratic.solve_quadratic_equation(equation) == frozenset(Fraction(r) for r in roots)


@pytest.mark.parametrize(
    "equation",
    ["x² - 2 = 0", "x² + 1 = 0", "3x + 5 = 20", "x³ = 8", "x² + y = 1", "x² = x² + 1", "import os = 1"],
)
def test_irrational_complex_non_quadratic_or_unsafe_input_is_not_computable(equation):
    with pytest.raises(deterministic.NotComputable):
        quadratic.solve_quadratic_equation(equation)


@pytest.mark.parametrize(
    "text, roots",
    [
        ("x = 3 y x = −2", {3, -2}),
        ("x₁ = 3; x₂ = −2", {3, -2}),
        ("{−2, 3}", {3, -2}),
        ("x = 2,5", {Fraction(5, 2)}),
        ("x = 1/2 o x = −1", {Fraction(1, 2), -1}),
    ],
)
def test_option_roots_are_parsed(text, roots):
    assert quadratic.parse_roots(text) == frozenset(Fraction(r) for r in roots)


@pytest.mark.parametrize("text", ["Tres y menos dos", "x = 3, porque 3 · 3 = 9", "No tiene solución real"])
def test_options_with_words_are_not_parsed(text):
    with pytest.raises(deterministic.NotComputable):
        quadratic.parse_roots(text)


def _rubric(correct_text, question="Resuelve la ecuación x² − 5x + 6 = 0 por factoreo."):
    return {
        "question_prompt": question,
        "options": [
            {"text": correct_text, "is_correct": True, "pedagogical_explanation": "", "misconception_type": None},
            {"text": "x = −2 y x = −3", "is_correct": False, "pedagogical_explanation": "",
             "misconception_type": "SIGN_ERROR"},
        ],
    }


def test_key_with_both_roots_matches():
    result = quadratic.check_quadratic_assessment(_rubric("x = 2 y x = 3"))
    assert result["computed"] == "coincide"
    assert result["expected"] == ["2", "3"] and result["marked"] == ["2", "3"]


def test_key_with_a_wrong_root_is_flagged():
    result = quadratic.check_quadratic_assessment(_rubric("x = 2 y x = −3"))
    assert result["computed"] == "no_coincide" and result["marked"] == ["-3", "2"]


def test_partial_key_irrational_roots_and_word_answers_are_not_computable():
    assert quadratic.check_quadratic_assessment(_rubric("x = 3"))["computed"] == "no_calculable"
    irrational = _rubric("x = ±√2", question="Resuelve x² − 2 = 0.")
    assert quadratic.check_quadratic_assessment(irrational)["computed"] == "no_calculable"
    assert quadratic.check_quadratic_assessment(_rubric("Dos y tres"))["computed"] == "no_calculable"
    linear = _rubric("x = 5", question="Resuelve la ecuación 3x + 5 = 20.")
    assert quadratic.check_quadratic_assessment(linear)["computed"] == "no_calculable"


def test_frozen_linear_layer_is_not_extended():
    # La capa lineal es parte de la calibración de R4 y no se toca. Limitación conocida que este módulo no corrige
    # allí: ante «x² − 5x + 6 = 0», find_equation toma el exponente como constante y resuelve la ecuación lineal
    # «2 - 5x + 6 = 0», así que marca como «no_coincide» una clave correcta. Por eso los análisis de ecuaciones
    # cuadráticas usan check_quadratic_assessment.
    assert deterministic.find_equation("Resuelve la ecuación x² − 5x + 6 = 0.") == "2 - 5x + 6=0."
    assert deterministic.check_assessment(_rubric("x = 2 y x = 3"))["computed"] == "no_coincide"
    assert quadratic.check_quadratic_assessment(_rubric("x = 2 y x = 3"))["computed"] == "coincide"
    assert not hasattr(deterministic, "solve_quadratic_equation")
