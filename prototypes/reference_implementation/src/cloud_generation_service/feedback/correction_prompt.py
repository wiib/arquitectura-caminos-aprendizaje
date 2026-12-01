"""
Prompt de la corrección de la resolución (`cloud.feedback_correction`, ADR-020).

El texto del sistema es fijo para que el proveedor pueda servirlo desde caché; lo que cambia por intento va en el
turno del usuario, incluida la línea «Dar la respuesta» (sí desde el tercer intento, RS-D5).
"""

from typing import Dict, List

from src.shared.models import FeedbackCorrectionRequest, TargetTone

PROMPT_ID_FEEDBACK_CORRECTION = "cloud.feedback_correction"
# Versión registrada en `prompt_registry.py`; súbela al cambiar el texto del prompt.
# v2 (2026-11-20): no repetir el mensaje del docente, revisar primero el desarrollo y citar el paso con error, y
# tratar el error del docente como probable (en la v1 Luna reformulaba la plantilla e ignoraba el desarrollo).
# v3 (2026-11-20): además de señalar el error, la regla en forma general y un ejemplo con otros números; 25 a 60
# palabras; operaciones con ×, ÷, + y − (los guardrails rechazan el asterisco).
PROMPT_VERSION_FEEDBACK_CORRECTION = "feedback-correction-v3"

# Desde este intento el modelo puede dar la respuesta correcta (RS-D5).
REVEAL_FROM_ATTEMPT = 3

SYSTEM_FEEDBACK_CORRECTION_PROMPT = (
    "Eres docente de matemáticas de colegio. Responde siempre en español.\n"
    "El estudiante ya leyó el mensaje del docente: no lo repitas, agrega algo nuevo.\n"
    "Si se equivocó, en este orden:\n"
    "1. Señala el primer error: si escribió su desarrollo, cita el paso con error; si no, explica el error de la "
    "respuesta elegida con el error probable que indicó el docente. Si su desarrollo no lleva a la respuesta que "
    "eligió, díselo.\n"
    "2. Escribe en forma general, con letras, la regla que debía aplicar (o el procedimiento correcto, si el error no "
    "es de una regla).\n"
    "3. Da un ejemplo corto con otros números que muestre la regla bien aplicada; no resuelvas su ejercicio.\n"
    "Si acertó, refuerza la regla que aplicó bien.\n"
    "Escribe las operaciones con ×, ÷, + y −, sin LaTeX ni asteriscos.\n"
    "Trátalo de tú, en 25 a 60 palabras, con el tono pedido. Si la línea «Dar la respuesta» dice no, no escribas la "
    "respuesta correcta.\n"
    'Devuelve solo un objeto JSON: {"mensaje": "..."}'
)

# Descripciones del tono: las mismas de `TargetTone.descriptionFor` en la app.
_TONE_DESCRIPTIONS = {
    TargetTone.ENCOURAGING: "cálido y motivador, que reconozca el esfuerzo",
    TargetTone.SOCRATIC_CHALLENGE: "socrático, que guíe con una pregunta sin dar la respuesta",
    TargetTone.DIRECT_GUIDANCE: "claro y directo, con un paso concreto a seguir",
}
_ENCOURAGING_INCORRECT = "cálido, que anime a revisar el error e intentarlo de nuevo"


def tone_description(tone: TargetTone, is_correct: bool) -> str:
    """Ante una respuesta incorrecta, el ánimo se dirige a corregir (como en la app)."""
    if tone == TargetTone.ENCOURAGING and not is_correct:
        return _ENCOURAGING_INCORRECT
    return _TONE_DESCRIPTIONS[tone]


def may_reveal_answer(request: FeedbackCorrectionRequest) -> bool:
    return request.is_correct or request.attempt_number >= REVEAL_FROM_ATTEMPT


def _line(value: str | None, empty: str) -> str:
    text = " ".join((value or "").split())
    return text or empty


def build_correction_messages(request: FeedbackCorrectionRequest) -> List[Dict[str, str]]:
    work = "\n".join(line.strip() for line in (request.student_work or "").strip().splitlines() if line.strip())
    user = (
        f"Ejercicio: {_line(request.exercise_text, '')}\n"
        f"Respuesta correcta: {_line(request.correct_answer, '')}\n"
        f"Respuesta del estudiante: {_line(request.student_answer, '')}\n"
        f"Desarrollo del estudiante: {work or 'no lo escribió'}\n"
        f"Error probable (según el docente): {_line(request.diagnosed_error, 'ninguno')}\n"
        f"Mensaje del docente (ya lo leyó): {_line(request.teacher_message, '')}\n"
        f"Tono: {tone_description(request.target_tone, request.is_correct)}\n"
        f"Intento: {request.attempt_number}\n"
        f"Dar la respuesta: {'sí' if may_reveal_answer(request) else 'no'}"
    )
    return [
        {"role": "system", "content": SYSTEM_FEEDBACK_CORRECTION_PROMPT},
        {"role": "user", "content": user},
    ]
