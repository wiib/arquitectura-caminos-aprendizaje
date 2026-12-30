"""
Prompt de la reformulación de la plantilla en el servidor (`cloud.feedback_reformulation`; regla 7 de la enmienda de
ADR-017; RN-D3 de PLAN-reformulacion-servidor.md).

Es la instrucción local `t2_reformulacion_v4` (`PromptBank.INSTRUCCION_REFORMULACION` de la app) con la última línea
cambiada para pedir JSON; el turno es el mismo de la app (`PromptBank.turnoReformulacion`): mensaje del docente, tono
e intento. Así el servidor hace la misma tarea que el modelo local y sus salidas pasan por los mismos guardrails.
"""

from typing import Dict, List

from src.shared.models import FeedbackReformulationRequest

from .correction_prompt import tone_description

PROMPT_ID_FEEDBACK_REFORMULATION = "cloud.feedback_reformulation"
# Versión registrada en `prompt_registry.py`; súbela al cambiar el texto del prompt.
# v1 (2026-11-26): aprobada por el autor; t2_reformulacion_v4 con salida JSON.
PROMPT_VERSION_FEEDBACK_REFORMULATION = "feedback-reformulation-v1"

SYSTEM_FEEDBACK_REFORMULATION_PROMPT = (
    "Eres docente de matemáticas de colegio. Responde siempre en español.\n"
    "Recibes un mensaje de retroalimentación que el docente ya aprobó y el tono pedido.\n"
    "Reescribe el mensaje para el estudiante, tratándolo de tú, en 15 a 35 palabras y con el tono pedido. "
    "Conserva la regla del mensaje con sus mismas palabras clave. No agregues números, cálculos, pasos ni la respuesta "
    "del ejercicio.\n"
    'Devuelve solo un objeto JSON: {"mensaje": "..."}'
)


def build_reformulation_messages(request: FeedbackReformulationRequest) -> List[Dict[str, str]]:
    user = (
        f"Mensaje del docente: {request.teacher_message.strip()}\n"
        f"Tono: {tone_description(request.target_tone, request.is_correct)}\n"
        f"Intento: {request.attempt_number}"
    )
    return [
        {"role": "system", "content": SYSTEM_FEEDBACK_REFORMULATION_PROMPT},
        {"role": "user", "content": user},
    ]
