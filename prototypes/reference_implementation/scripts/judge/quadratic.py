"""
Verificación determinista de ecuaciones de segundo grado (PLAN-curriculum-expansion.md, fase 2; destreza M.4.1.59).

Complementa ``deterministic`` sin modificarlo: sus salidas forman parte de la calibración de R4 y deben poder
reproducirse, así que la ecuación cuadrática se verifica aquí y solo la usan los análisis que la piden. Reutiliza el
evaluador seguro de expresiones (sin ``eval``) y aritmética exacta con fracciones.

Es tan conservadora como la capa lineal: calcula solo raíces reales racionales. Raíces irracionales, sin solución
real, respuestas con texto o una opción que da solo parte de las raíces quedan «no calculable» y pasan al juez y a la
revisión del equipo.
"""

from __future__ import annotations

import ast
import re
from fractions import Fraction
from math import isqrt
from typing import Any, Dict, FrozenSet, Optional

from .deterministic import _MATH_CHARS, _NUMBER, NotComputable, _evaluate, _implicit_multiplication, _normalize

_SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_SEPARATOR = re.compile(r"\s*(?:;|,\s|\by\b|\bo\b)\s*")


def _rational_sqrt(value: Fraction) -> Fraction:
    num, den = value.numerator, value.denominator
    root_num, root_den = isqrt(num), isqrt(den)
    if root_num * root_num != num or root_den * root_den != den:
        raise NotComputable("Las raíces no son racionales.")
    return Fraction(root_num, root_den)


def solve_quadratic_equation(equation: str) -> FrozenSet[Fraction]:
    """
    Raíces reales racionales de ``lhs = rhs`` de segundo grado en una sola letra.

    Lanza ``NotComputable`` si la ecuación no es de segundo grado, si sus raíces no son reales o no son racionales.
    Una raíz doble se devuelve una sola vez.
    """
    text = _normalize(equation)
    if text.count("=") != 1:
        raise NotComputable("Se requiere exactamente un signo igual.")
    letters = set(re.findall(r"[a-zA-Z]", text))
    if len(letters) != 1:
        raise NotComputable("Se requiere exactamente una incógnita de una letra.")
    variable = letters.pop()
    lhs, rhs = (_implicit_multiplication(side.strip(), variable) for side in text.split("="))
    try:
        trees = [ast.parse(side, mode="eval") for side in (lhs, rhs)]
    except SyntaxError as exc:
        raise NotComputable("Sintaxis no reconocida.") from exc

    def f(x: Fraction) -> Fraction:
        return _evaluate(trees[0], variable, x) - _evaluate(trees[1], variable, x)

    c = f(Fraction(0))
    plus, minus = f(Fraction(1)), f(Fraction(-1))
    a = (plus + minus) / 2 - c
    b = (plus - minus) / 2
    # Grado exactamente 2: el polinomio a·x² + b·x + c debe reproducir la ecuación en otros dos puntos.
    if a == 0 or any(f(Fraction(x)) != a * x * x + b * x + c for x in (2, 3, -4)):
        raise NotComputable("La ecuación no es de segundo grado.")
    discriminant = b * b - 4 * a * c
    if discriminant < 0:
        raise NotComputable("La ecuación no tiene raíces reales.")
    root = _rational_sqrt(discriminant)
    return frozenset({(-b + root) / (2 * a), (-b - root) / (2 * a)})


def parse_roots(text: str) -> FrozenSet[Fraction]:
    """
    Raíces de una opción: «x = 3 y x = −2», «x₁ = 3; x₂ = −2», «{−2, 3}», «x = 2,5».

    La coma decimal sin espacio («2,5») es un decimal; «, » separa raíces. Lanza ``NotComputable`` si queda algo que
    no sea una lista de números.
    """
    value = _normalize(text).translate(_SUBSCRIPTS).strip().rstrip(".")
    value = re.sub(r"(\d),(\d)", r"\1.\2", value)
    value = re.sub(r"\b[a-zA-Z]\d?\s*=", " ", value)
    value = value.strip().strip("{}").strip()
    pieces = [piece.replace(" ", "") for piece in _SEPARATOR.split(value) if piece.strip()]
    if not pieces or not all(_NUMBER.match(piece) for piece in pieces):
        raise NotComputable("La opción no es una lista de raíces.")
    return frozenset(Fraction(piece) for piece in pieces)


def find_quadratic_equation(question: str) -> Optional[str]:
    """Primera ecuación de segundo grado con una sola letra y raíces racionales dentro del enunciado, o ``None``."""
    text = _normalize(question)
    for index, char in enumerate(text):
        if char != "=":
            continue
        left_start = index
        while left_start > 0 and text[left_start - 1] in _MATH_CHARS:
            left_start -= 1
        right_end = index + 1
        while right_end < len(text) and text[right_end] in _MATH_CHARS:
            right_end += 1
        left, right = text[left_start:index], text[index + 1 : right_end]
        for i in range(len(left)):
            for j in range(len(right), 0, -1):
                candidate = f"{left[i:].strip()}={right[:j].strip()}"
                if "**2" not in candidate:
                    continue
                try:
                    solve_quadratic_equation(candidate)
                except NotComputable:
                    continue
                return candidate
    return None


def check_quadratic_assessment(rubric: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recalcula la clave de una evaluación cuya pregunta contiene una ecuación de segundo grado.

    ``coincide`` si la opción correcta da exactamente las raíces; ``no_coincide`` si da algún valor que no es raíz;
    ``no_calculable`` en cualquier otro caso, incluida una opción que da solo parte de las raíces (la pregunta puede
    pedir una sola, por ejemplo la positiva).
    """
    options = rubric.get("options") or []
    correct = [option for option in options if option.get("is_correct")]
    result: Dict[str, Any] = {"computed": "no_calculable"}
    equation = find_quadratic_equation(rubric.get("question_prompt", ""))
    if equation is None or len(correct) != 1:
        return result
    try:
        expected = solve_quadratic_equation(equation)
        marked = parse_roots(correct[0].get("text", ""))
    except NotComputable:
        return result
    if marked == expected:
        computed = "coincide"
    elif marked - expected:
        computed = "no_coincide"
    else:
        return result
    return {
        "computed": computed,
        "equation": equation,
        "expected": sorted(str(root) for root in expected),
        "marked": sorted(str(root) for root in marked),
    }
