"""
Guardrails deterministas de la reformulación en el servidor (RN-D4 de PLAN-reformulacion-servidor.md; regla 8 de la
enmienda de ADR-017: el texto remoto pasa por las mismas reglas que el del modelo local).

Puerto de `ReformulationGuardrails.kt` de la app; un cambio aquí se repite allá:
  - R-GD01 Longitud: entre 15 y 40 palabras.
  - R-GD03 Tono y formato: sin descalificaciones, frases de asistente, Markdown, LaTeX ni marcadores; en un intento
    incorrecto, la primera oración no felicita.
  - R-GD04 Cierre: termina en punto o signo; un texto cortado no se muestra.
  - R-GD02 Invarianza de la regla: conserva al menos uno de los términos clave de `{rule}`.
  - R-GD02b Sin cifras nuevas: todo número de la salida está en la plantilla interpolada.
  - R-GD05 Sin revelar la respuesta: en un intento incorrecto, no contiene el texto de la opción correcta, salvo que
    la plantilla ya lo traiga.
"""

from dataclasses import dataclass
from typing import List, Optional
import re

MIN_WORDS = 15
MAX_WORDS = 40

_FORBIDDEN = [
    re.compile(r"como modelo de lenguaje", re.IGNORECASE),
    re.compile(r"como (una )?ia\b", re.IGNORECASE),
    re.compile(r"as an ai", re.IGNORECASE),
    re.compile(r"\b(tonto|tonta|inútil|inutil|torpe|burro|burra|fracaso)\b", re.IGNORECASE),
    re.compile(r"estás mal|estas mal|qué mal|que mal", re.IGNORECASE),
    re.compile(r"^\s*(comentario|mensaje|respuesta)\s*:", re.IGNORECASE),
    re.compile(r"```"),
    re.compile(r"[{}<>\[\]*#$\\]"),
]
_PRAISE = re.compile(
    r"\b(buen trabajo|gran trabajo|excelente|felicidades|felicitaciones|muy bien|qu[eé] bien|bien hecho|correcto|"
    r"perfecto|genial)\b",
    re.IGNORECASE,
)
_WORD_STEM = re.compile(r"[a-záéíóúñü]{5,}")
_NUMBER = re.compile(r"\d+(?:[.,/]\d+)?")
_CLOSING = re.compile(r"[.!?]$")


@dataclass(frozen=True)
class ReformulationCheck:
    passed: bool
    reason: str
    rule: Optional[str] = None


def clean(raw: str) -> str:
    """Texto que se muestra: sin comillas envolventes ni espacios repetidos (como `clean` de la app)."""
    text = (raw or "").strip()
    for left, right in (('"', '"'), ("«", "»")):
        if text.startswith(left):
            text = text[len(left):]
        if text.endswith(right):
            text = text[: -len(right)]
    return " ".join(text.split())


def rule_stems(rule: str) -> List[str]:
    """Términos clave de la regla: las tres primeras palabras de cinco letras o más."""
    return _WORD_STEM.findall((rule or "").lower())[:3]


def _first_sentence(text: str) -> str:
    """Como la app: lo que precede al primer punto, signo de exclamación o de interrogación."""
    return text.split(".")[0].split("!")[0].split("?")[0]


def validate(
    generated: str,
    *,
    rule: Optional[str],
    interpolated_template: str,
    forbidden_answer: Optional[str] = None,
    incorrect_attempt: bool = False,
) -> ReformulationCheck:
    text = clean(generated)
    words = [w for w in text.split(" ") if w]
    if len(words) < MIN_WORDS:
        return ReformulationCheck(False, f"Demasiado corta ({len(words)} < {MIN_WORDS} palabras)", "R-GD01")
    if len(words) > MAX_WORDS:
        return ReformulationCheck(False, f"Demasiado larga ({len(words)} > {MAX_WORDS} palabras)", "R-GD01")

    for pattern in _FORBIDDEN:
        if pattern.search(text):
            return ReformulationCheck(False, f"Patrón prohibido: {pattern.pattern}", "R-GD03")

    if incorrect_attempt and _PRAISE.search(_first_sentence(text)):
        return ReformulationCheck(False, "Felicita una respuesta incorrecta", "R-GD03")

    if not _CLOSING.search(text):
        return ReformulationCheck(False, "No termina en punto o signo", "R-GD04")

    stems = rule_stems(rule or "")
    lower = text.lower()
    if stems and not any(stem in lower for stem in stems):
        return ReformulationCheck(False, f"Omitió los términos de la regla: {', '.join(stems)}", "R-GD02")

    allowed = set(_NUMBER.findall(interpolated_template))
    for value in _NUMBER.findall(text):
        if value not in allowed:
            return ReformulationCheck(False, f"Introdujo una cifra nueva: {value}", "R-GD02b")

    answer = forbidden_answer or ""
    if answer.strip() and answer.lower() not in interpolated_template.lower() and answer.lower() in lower:
        return ReformulationCheck(False, "Reveló la respuesta correcta", "R-GD05")

    return ReformulationCheck(True, "Guardrails aprobados")
