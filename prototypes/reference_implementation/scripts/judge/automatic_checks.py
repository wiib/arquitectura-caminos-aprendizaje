"""
Ítems automáticos de la lista de verificación de calidad (thesis/QUALITY_CHECKLIST.md, ítems marcados «D»).

Cada ítem se responde «cumple», «no_cumple» o «no_aplica», con su evidencia:

- ``A4`` códigos de destreza declarados en ``rag_source_references`` presentes en el corpus curricular (por camino);
- ``C1`` legibilidad Flesch-Szigriszt del texto del nodo ≥ 55, banda «normal» de INFLESZ (por nodo);
- ``E1``, ``E3`` (repetición literal), ``E4`` y ``E5`` sobre las opciones de cada evaluación (por artefacto);
- ``K1`` clave de una evaluación con ecuación lineal y ``K2`` resultado final de un ejemplo resuelto con una sola
  incógnita (por artefacto), con el solucionador de ``deterministic`` y condiciones más estrictas que las de su
  ``check_assessment``: en la muestra regenerada, esa función marcaba como errores claves correctas cuya opción
  agregaba una justificación con otros números («x = 9, porque … = 2») o ecuaciones recortadas de un sistema.

``deterministic`` no se modifica: sus salidas forman parte de la calibración de R4 y deben poder reproducirse.
Lo que este módulo no puede decidir sin interpretación queda «no_aplica» y lo responden el juez y las personas.
"""

from __future__ import annotations

import json
import re
import unicodedata
from fractions import Fraction
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set

from .deterministic import NotComputable, find_equation, parse_number, solve_linear_equation

CUMPLE, NO_CUMPLE, NO_APLICA = "cumple", "no_cumple", "no_aplica"

READABILITY_THRESHOLD = 55.0
LONGEST_OPTION_RATIO = 1.25

_SKILL_CODE = re.compile(r"\b(?:M|CN)\.\d+\.\d+\.\d+\b")
_ALL_NONE_OF_ABOVE = re.compile(
    r"\b(?:todas\s+las|ninguna\s+de\s+las)\s+(?:opciones\s+)?anteriores\b"
    r"|\b(?:todas|ninguna)\s+(?:las\s+opciones\s+)?(?:son|es)\s+correctas?\b",
    re.IGNORECASE,
)
_WORD = re.compile(r"[a-záéíóúüñ]+", re.IGNORECASE)
# Fin de oración: . ! ? que no separan dígitos (3.5), o un salto de línea.
_SENTENCE_END = re.compile(r"(?<!\d)[.!?]+|[.!?]+(?!\d)|\n+")
_STRONG = set("aeoáéó")
_ACCENTED_WEAK = set("íú")
_VOWELS = set("aeiouáéíóúü")


# --- A4: códigos de destreza -------------------------------------------------------------------------------


def load_curriculum_codes(data_dir: Path) -> Set[str]:
    """Códigos ``curriculum_standard_code`` de las semillas JSON del corpus curricular."""
    codes: Set[str] = set()
    for path in sorted(Path(data_dir).glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            codes.update(item["curriculum_standard_code"] for item in data if item.get("curriculum_standard_code"))
    return codes


def check_declared_codes(bundle: Dict[str, Any], known_codes: Iterable[str]) -> Dict[str, Any]:
    """``A4``: los códigos extraídos de ``rag_source_references`` existen en el corpus; sin códigos, no aplica."""
    references = (bundle.get("curriculum_metadata") or {}).get("rag_source_references") or []
    known = set(known_codes)
    codes = sorted({code for reference in references for code in _SKILL_CODE.findall(reference)})
    without_code = [reference for reference in references if not _SKILL_CODE.search(reference)]
    unknown = [code for code in codes if code not in known]
    result = NO_APLICA if not codes else (NO_CUMPLE if unknown else CUMPLE)
    return {"resultado": result, "codigos": codes, "desconocidos": unknown, "referencias_sin_codigo": without_code}


# --- C1: legibilidad ---------------------------------------------------------------------------------------


def _letters(word: str) -> str:
    """Minúsculas con «u» muda de «que/qui/gue/gui» eliminada e «y» final tras vocal tratada como «i»."""
    word = unicodedata.normalize("NFC", word.lower())
    word = re.sub(r"(?<=[qg])u(?=[eiéí])", "", word)
    if word == "y":
        return "i"
    return re.sub(r"(?<=[aeiouáéíóú])y$", "i", word)


def count_syllables(word: str) -> int:
    """
    Sílabas de una palabra española por núcleos vocálicos.

    Dos vocales contiguas forman diptongo salvo que ambas sean fuertes (a, e, o, con o sin tilde) o una sea
    «í»/«ú» con tilde (hiato). La «h» separa núcleos, lo que subcuenta casos como «ahu-ma-do». Una palabra sin
    vocal (una variable como «x») cuenta como una sílaba.
    """
    letters = _letters(word)
    syllables = 0
    previous: Optional[str] = None
    for char in letters:
        if char not in _VOWELS:
            previous = None
            continue
        if previous is None:
            syllables += 1
        elif (previous in _STRONG and char in _STRONG) or previous in _ACCENTED_WEAK or char in _ACCENTED_WEAK:
            syllables += 1
        previous = char
    return max(syllables, 1)


def readability(text: str) -> Dict[str, Any]:
    """Índice de Flesch-Szigriszt: 206,835 − 62,3 × sílabas/palabras − palabras/frases (QUALITY_CHECKLIST.md §7)."""
    sentences = [segment for segment in _SENTENCE_END.split(text) if _WORD.search(segment)]
    words = _WORD.findall(text)
    if not words:
        return {"ifsz": None, "palabras": 0, "silabas": 0, "frases": 0}
    syllables = sum(count_syllables(word) for word in words)
    ifsz = 206.835 - 62.3 * syllables / len(words) - len(words) / len(sentences)
    return {"ifsz": round(ifsz, 2), "palabras": len(words), "silabas": syllables, "frases": len(sentences)}


def node_text(node: Dict[str, Any]) -> str:
    """Texto del nodo para ``C1``: el ``text_content`` de cada artefacto, en orden."""
    return "\n".join((artifact.get("content_payload") or {}).get("text_content", "") for artifact in node.get("artifacts") or [])


def check_readability(node: Dict[str, Any], threshold: float = READABILITY_THRESHOLD) -> Dict[str, Any]:
    """``C1``: legibilidad del nodo frente al límite inferior de la banda «normal» de INFLESZ."""
    measure = readability(node_text(node))
    if measure["ifsz"] is None:
        return {"resultado": NO_APLICA, **measure}
    return {"resultado": CUMPLE if measure["ifsz"] >= threshold else NO_CUMPLE, "umbral": threshold, **measure}


# --- Variables y resultados ---------------------------------------------------------------------------------

# Letra usada como incógnita: tras un dígito o un paréntesis («4x», «)x»), antes de un operador o de «=», «<», «>»
# («x + 5», «x = 7»), o tras un operador («+ x»). Las palabras de una letra del español («y», «a», «o») solo cuentan
# en esas posiciones.
_VARIABLE = re.compile(
    r"(?<=[\d)])([a-zA-Z])(?![a-zA-Z])"
    r"|(?<![\w])([a-zA-Z])(?=\s*[=<>+\-−*/])"
    r"|(?<=[+\-−*/=(])\s*([a-zA-Z])(?![a-zA-Z])"
)
# «x = 5» como resultado: el número no sigue con una letra, un paréntesis ni un operador («x = 3x + 1» no cuenta).
_RESULT_VALUE = r"[+\-−]?\d+(?:[.,]\d+)?(?:/\d+)?(?![\w(])(?!\s*[+\-−*/×·÷^=])"
# Opción que es solo un resultado: «7», «-3/4», «x = 2,5», con punto final opcional.
_PURE_RESULT = re.compile(r"^\s*(?:[a-zA-Z]\s*=\s*)?[+\-−]?\d+(?:[.,]\d+)?(?:/\d+)?\s*\.?\s*$")


def _variables(text: str) -> Set[str]:
    return {next(group for group in match.groups() if group) for match in _VARIABLE.finditer(text)}


def _check_key(rubric: Dict[str, Any], correct: List[Dict[str, Any]]) -> tuple:
    """
    ``K1``: solo decide si el enunciado usa una única incógnita, contiene una ecuación lineal en ella y la opción
    correcta es únicamente un resultado («x = 5» o «5»). Devuelve (resultado, detalle).
    """
    question = rubric.get("question_prompt", "")
    if len(correct) != 1 or not _PURE_RESULT.match(correct[0].get("text", "")):
        return NO_APLICA, "no_calculable"
    if len(_variables(question)) != 1:
        return NO_APLICA, "no_calculable"
    equation = find_equation(question)
    if equation is None:
        return NO_APLICA, "no_calculable"
    try:
        expected = solve_linear_equation(equation)
        marked = parse_number(correct[0]["text"].replace(",", ".").replace("−", "-"))
    except NotComputable:
        return NO_APLICA, "no_calculable"
    return (CUMPLE, "coincide") if expected == marked else (NO_CUMPLE, f"no_coincide: {equation} da {expected}, marcada {marked}")


# --- E1, E3, E4, E5 y K1: evaluaciones ---------------------------------------------------------------------


def _normalized_option(text: str) -> str:
    """Minúsculas sin tildes ni espacios repetidos ni puntuación final; conserva los signos matemáticos."""
    text = unicodedata.normalize("NFKD", text.casefold().replace("−", "-"))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", text).strip().rstrip(".,;:").strip()


def check_options(rubric: Dict[str, Any]) -> Dict[str, Any]:
    """Ítems ``E1``, ``E3`` (repetición literal), ``E4``, ``E5`` y ``K1`` de una evaluación formativa."""
    options = rubric.get("options") or []
    correct = [option for option in options if option.get("is_correct")]
    distractors = [option for option in options if not option.get("is_correct")]
    normalized = [_normalized_option(option.get("text", "")) for option in options]
    repeated = sorted({text for text in normalized if text and normalized.count(text) > 1})
    all_none = [option.get("text", "") for option in options if _ALL_NONE_OF_ABOVE.search(option.get("text", ""))]

    longest = NO_APLICA
    if len(correct) == 1 and distractors:
        correct_length = len(correct[0].get("text", "").strip())
        longest_distractor = max(len(option.get("text", "").strip()) for option in distractors)
        conspicuous = correct_length > longest_distractor and correct_length >= LONGEST_OPTION_RATIO * longest_distractor
        longest = NO_CUMPLE if conspicuous else CUMPLE

    key, computed = _check_key(rubric, correct)
    return {
        "E1": CUMPLE if len(correct) == 1 else NO_CUMPLE,
        "E3": NO_CUMPLE if repeated else CUMPLE,
        "E4": NO_CUMPLE if all_none else CUMPLE,
        "E5": longest,
        "K1": key,
        "evidencia": {"opciones_repetidas": repeated, "todas_ninguna": all_none, "clave": computed},
    }


# --- K2: ejemplos resueltos --------------------------------------------------------------------------------


def _stated_results(text: str) -> Dict[str, List[str]]:
    """Valores numéricos asignados a una sola letra («x = 5», «y = −2,5»), por letra y en orden."""
    found: Dict[str, List[str]] = {}
    for letter, value in re.findall(rf"(?<![\w])([a-zA-Z])\s*=\s*({_RESULT_VALUE})", text):
        found.setdefault(letter, []).append(value.replace(",", ".").replace("−", "-"))
    return found


def check_worked_example(text: str) -> Dict[str, Any]:
    """
    ``K2`` para un ejemplo resuelto con una ecuación lineal en una incógnita.

    Solo decide si el texto usa una única incógnita, le asigna siempre el mismo valor y su primera ecuación no
    trivial (no «x = n») es lineal en ella; entonces compara su solución con ese valor. Quedan «no_aplica» los
    sistemas, las fórmulas con varias letras, los textos sin ecuación y los que asignan valores distintos a la
    incógnita (varios ejemplos en un artefacto, o una resolución con error puesta como contraste).
    """
    stated = _stated_results(text)
    if len(stated) != 1 or len(_variables(text) | set(stated)) != 1:
        return {"resultado": NO_APLICA, "motivo": "ninguna o varias incógnitas"}
    letter, values = next(iter(stated.items()))
    if len({parse_number(value) for value in values}) != 1:
        return {"resultado": NO_APLICA, "motivo": "valores distintos para la incógnita"}
    remainder = re.sub(rf"(?<![\w]){letter}\s*=\s*{_RESULT_VALUE}", " ", text)
    equation = find_equation(remainder)
    if equation is None or letter not in equation:
        return {"resultado": NO_APLICA, "motivo": "sin ecuación lineal en la incógnita"}
    try:
        expected = solve_linear_equation(equation)
        stated_final = parse_number(values[-1])
    except NotComputable:
        return {"resultado": NO_APLICA, "motivo": "no calculable"}
    return {
        "resultado": CUMPLE if expected == stated_final else NO_CUMPLE,
        "ecuacion": equation,
        "esperado": str(expected),
        "declarado": str(stated_final),
    }


# --- Agregado por nodo -------------------------------------------------------------------------------------


def check_node(
    node: Dict[str, Any], labels: List[str], *, bundle: Dict[str, Any], known_codes: Iterable[str]
) -> Dict[str, Any]:
    """Ítems automáticos de un nodo: ``A4`` (del camino), ``C1`` y, por artefacto, evaluaciones y ejemplos."""
    artifacts = []
    for label, artifact in zip(labels, node.get("artifacts") or []):
        payload = artifact.get("content_payload") or {}
        entry: Dict[str, Any] = {"artefacto": label}
        if payload.get("assessment_rubric"):
            entry.update(check_options(payload["assessment_rubric"]))
        if artifact.get("artifact_type") == "WORKED_EXAMPLE":
            worked = check_worked_example(payload.get("text_content", ""))
            entry["K2"] = worked["resultado"]
            entry.setdefault("evidencia", {})["ejemplo_resuelto"] = worked
        artifacts.append(entry)
    return {
        "A4": check_declared_codes(bundle, known_codes),
        "C1": check_readability(node),
        "artefactos": artifacts,
    }
