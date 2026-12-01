"""
Verificación determinista de la corrección (MODEL_SELECTION_PROTOCOL.md §6.3, capa 1).

Se aplica donde el artefacto tiene una respuesta calculable sin interpretación: una evaluación formativa cuya
pregunta contiene una ecuación lineal en una incógnita y cuya opción marcada como correcta es un número. La
ecuación se resuelve con fracciones exactas mediante un evaluador seguro de expresiones (sin ``eval``). Todo lo
demás queda «no calculable» y pasa al juicio guiado por referencia (capa 2). La cobertura se reporta: esta
capa es deliberadamente conservadora.
"""

from __future__ import annotations

import ast
import re
from fractions import Fraction
from typing import Any, Dict, List, Optional

_NORMALIZE = {"−": "-", "–": "-", "·": "*", "×": "*", "÷": "/", "²": "**2", "³": "**3"}
_MATH_CHARS = set("0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ +-*/().")
_NUMBER = re.compile(r"^[+-]?\d+(?:\.\d+)?(?:/\d+)?$")


class NotComputable(ValueError):
    """La expresión no es una ecuación lineal o un número que la capa determinista pueda resolver."""


def _normalize(text: str) -> str:
    for old, new in _NORMALIZE.items():
        text = text.replace(old, new)
    return text.replace("^", "**")


def _implicit_multiplication(expr: str, variable: str) -> str:
    expr = re.sub(rf"(\d)\s*({variable}|\()", r"\1*\2", expr)
    expr = re.sub(rf"\)\s*({variable}|\d|\()", r")*\1", expr)
    return re.sub(rf"({variable})\s*(\(|\d)", r"\1*\2", expr)


def _evaluate(node: ast.AST, variable: str, value: Fraction) -> Fraction:
    if isinstance(node, ast.Expression):
        return _evaluate(node.body, variable, value)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return Fraction(str(node.value))
    if isinstance(node, ast.Name) and node.id == variable:
        return value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        operand = _evaluate(node.operand, variable, value)
        return operand if isinstance(node.op, ast.UAdd) else -operand
    if isinstance(node, ast.BinOp):
        left, right = _evaluate(node.left, variable, value), _evaluate(node.right, variable, value)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise NotComputable("División por cero.")
            return left / right
        if isinstance(node.op, ast.Pow) and right.denominator == 1 and 0 <= right <= 3:
            return left ** int(right)
    raise NotComputable("Expresión fuera del subconjunto aritmético.")


def solve_linear_equation(equation: str) -> Fraction:
    """Resuelve ``lhs = rhs`` lineal en una sola letra; lanza ``NotComputable`` si no lo es."""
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

    b = f(Fraction(0))
    a = f(Fraction(1)) - b
    # Lineal si la diferencia es constante: f(2) = 2a + b y f(-3) = -3a + b.
    if a == 0 or f(Fraction(2)) != 2 * a + b or f(Fraction(-3)) != -3 * a + b:
        raise NotComputable("La ecuación no es lineal o no tiene solución única.")
    return -b / a


def parse_number(text: str) -> Fraction:
    """Número de una opción: «7», «-3/4», «x = 2.5»; lanza ``NotComputable`` si hay más contenido."""
    value = _normalize(text).strip().rstrip(".")
    if "=" in value:
        value = value.split("=")[-1].strip()
    value = value.replace(" ", "")
    if not _NUMBER.match(value):
        raise NotComputable("La opción no es un número.")
    return Fraction(value)


def find_equation(question: str) -> Optional[str]:
    """
    Primera ecuación lineal con una sola letra dentro del enunciado, o ``None``.

    Alrededor de cada «=» toma el tramo máximo de caracteres matemáticos y prueba primero los recortes más
    largos, de modo que «Resuelve la ecuación 3x + 5 = 20 y comprueba» da «3x + 5 = 20».
    """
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
                if not re.search(r"\d", candidate):
                    continue
                try:
                    solve_linear_equation(candidate)
                except NotComputable:
                    continue
                return candidate
    return None


def check_assessment(rubric: Dict[str, Any]) -> Dict[str, Any]:
    """
    Verificación de una evaluación formativa.

    Siempre comprueba la estructura (exactamente una opción correcta; distractores con error diagnosticado);
    recalcula la respuesta solo si la pregunta tiene una ecuación lineal y la opción correcta es un número.
    """
    options = rubric.get("options") or []
    correct = [option for option in options if option.get("is_correct")]
    result: Dict[str, Any] = {
        "single_correct_option": len(correct) == 1,
        "distractors_with_misconception": all(
            option.get("misconception_type") for option in options if not option.get("is_correct")
        ),
        "computed": "no_calculable",
    }
    equation = find_equation(rubric.get("question_prompt", ""))
    if equation is None or len(correct) != 1:
        return result
    try:
        expected = solve_linear_equation(equation)
        marked = parse_number(correct[0].get("text", ""))
    except NotComputable:
        return result
    result.update(
        {
            "computed": "coincide" if expected == marked else "no_coincide",
            "equation": equation,
            "expected": str(expected),
            "marked": str(marked),
        }
    )
    return result


def check_node(node: Dict[str, Any], labels: List[str]) -> List[Dict[str, Any]]:
    """Resultado determinista por artefacto de un nodo, con el rótulo neutral de cada uno."""
    checks = []
    for label, artifact in zip(labels, node.get("artifacts") or []):
        rubric = (artifact.get("content_payload") or {}).get("assessment_rubric")
        checks.append({"artefacto": label, **(check_assessment(rubric) if rubric else {"computed": "no_aplica"})})
    return checks
