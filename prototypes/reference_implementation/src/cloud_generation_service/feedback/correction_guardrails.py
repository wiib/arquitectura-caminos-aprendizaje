"""
Guardrails deterministas de la corrección de la resolución (RS-D8 de PLAN-retroalimentacion-servidor.md; ADR-020).

Mismo conjunto que `CorrectionGuardrails.kt` de la app; un cambio aquí se repite allá:
  - R-GD01 Longitud: entre 15 y 75 palabras (el prompt pide 25 a 60 desde feedback-correction-v3; antes 15–60).
  - R-GD03 Tono y formato: sin descalificaciones, frases de asistente, Markdown, LaTeX, llaves ni marcadores; se
    permiten cifras y `<`, `>`, `=`, que una corrección necesita. En un intento incorrecto, la primera oración no
    felicita.
  - R-GD04 Cierre: termina en punto o signo; un texto cortado no se muestra.
  - R-GD05 Sin revelar la respuesta: en los intentos 1 y 2 de una respuesta incorrecta, el texto no contiene la
    respuesta correcta como término aislado, salvo que ya la traigan el mensaje del docente o el desarrollo del
    estudiante (citar su paso no revela nada; desde feedback-correction-v2).
No se aplican R-GD02 (palabras de la regla) ni R-GD02b (cifras nuevas): la corrección necesita las suyas.
"""

from dataclasses import dataclass
from typing import Optional
import re

MIN_WORDS = 15
MAX_WORDS = 75

_FORBIDDEN = [
    re.compile(r"como modelo de lenguaje", re.IGNORECASE),
    re.compile(r"como (una )?ia\b", re.IGNORECASE),
    re.compile(r"as an ai", re.IGNORECASE),
    re.compile(r"\b(tonto|tonta|inútil|inutil|torpe|burro|burra|fracaso)\b", re.IGNORECASE),
    re.compile(r"estás mal|estas mal|qué mal|que mal", re.IGNORECASE),
    re.compile(r"^\s*(comentario|mensaje|respuesta)\s*:", re.IGNORECASE),
    re.compile(r"```"),
    re.compile(r"[{}\[\]*#$\\]"),
]
_PRAISE = re.compile(
    r"\b(buen trabajo|gran trabajo|excelente|felicidades|felicitaciones|muy bien|qu[eé] bien|bien hecho|correcto|"
    r"perfecto|genial)\b",
    re.IGNORECASE,
)
# Fin de oración: punto o signo seguido de espacio o del final (no corta decimales como 0.875).
_SENTENCE_END = re.compile(r"[.!?](?:\s|$)")
_CLOSING = re.compile(r"[.!?]$")


@dataclass(frozen=True)
class CorrectionCheck:
    passed: bool
    reason: str
    rule: Optional[str] = None


def clean(raw: str) -> str:
    """Texto que se muestra: sin comillas envolventes ni espacios repetidos."""
    text = (raw or "").strip()
    for left, right in (('"', '"'), ("«", "»")):
        if text.startswith(left):
            text = text[len(left):]
        if text.endswith(right):
            text = text[: -len(right)]
    return " ".join(text.split())


def first_sentence(text: str) -> str:
    match = _SENTENCE_END.search(text)
    return text[: match.start()] if match else text


def contains_answer(text: str, answer: str) -> bool:
    """La respuesta aparece como término aislado (no como parte de otro número o palabra)."""
    answer = " ".join((answer or "").split())
    if not answer:
        return False
    pattern = r"(?<![\w.,])" + re.escape(answer) + r"(?![\w]|[.,]\d)"
    return re.search(pattern, " ".join(text.split()), re.IGNORECASE) is not None


def validate(
    generated: str,
    *,
    is_correct: bool,
    may_reveal_answer: bool,
    correct_answer: str,
    teacher_message: str,
    student_work: Optional[str] = None,
) -> CorrectionCheck:
    text = clean(generated)
    words = text.split()
    if len(words) < MIN_WORDS:
        return CorrectionCheck(False, f"Demasiado corta ({len(words)} < {MIN_WORDS} palabras)", "R-GD01")
    if len(words) > MAX_WORDS:
        return CorrectionCheck(False, f"Demasiado larga ({len(words)} > {MAX_WORDS} palabras)", "R-GD01")

    for pattern in _FORBIDDEN:
        if pattern.search(text):
            return CorrectionCheck(False, f"Patrón prohibido: {pattern.pattern}", "R-GD03")

    if not is_correct and _PRAISE.search(first_sentence(text)):
        return CorrectionCheck(False, "Felicita una respuesta incorrecta", "R-GD03")

    if not _CLOSING.search(text):
        return CorrectionCheck(False, "No termina en punto o signo", "R-GD04")

    already_seen = contains_answer(teacher_message, correct_answer) or contains_answer(student_work or "", correct_answer)
    if not may_reveal_answer and contains_answer(text, correct_answer) and not already_seen:
        return CorrectionCheck(False, "Reveló la respuesta correcta", "R-GD05")

    return CorrectionCheck(True, "Guardrails aprobados")
