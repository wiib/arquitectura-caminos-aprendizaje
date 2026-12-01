"""
Servicio de retroalimentación: combina el modelo de decisión con las dos vías de entrega.

  - Determinista: plantilla validada del artefacto (o de la biblioteca por defecto), interpolada.
  - Inteligente: reformulación vía DegradationArbiter (EDGE -> BACK -> NUBE -> plantilla estática).
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
import re
import time

from src.shared.models import FeedbackCategory, StaticFeedbackTemplate

from ..degradation.degradation_arbiter import DegradationArbiter, FeedbackResult
from .decision_model import FeedbackContext, FeedbackDecision, FeedbackDecisionModel, FeedbackMode

# Biblioteca mínima de seguridad: garantiza retroalimentación aun si el bundle no trae plantillas.
DEFAULT_TEMPLATES: Dict[FeedbackCategory, str] = {
    FeedbackCategory.CORRECT_REINFORCEMENT: "¡Muy bien! Aplicaste correctamente {concept}. Sigue con el siguiente reto.",
    FeedbackCategory.MISCONCEPTION_REMEDIATION: "Revisemos algo: {student_error}. Recuerda que {rule}. ¿Qué cambia si revisas {guiding_question}?",
    FeedbackCategory.SOCRATIC_HINT: "Piensa en {guiding_question}. Recuerda que {rule}. ¿Qué paso darías primero?",
    FeedbackCategory.GENERAL_ENCOURAGEMENT: "Vas avanzando en {concept}. Cada intento te acerca a la respuesta. Inténtalo de nuevo con calma.",
}

_PLACEHOLDER = re.compile(r"\{(\w+)\}")
_FALLBACK_VALUE = "el paso anterior"


def render_template(template: str, variables: Dict[str, str]) -> str:
    """Interpolación segura: un marcador sin valor se sustituye por un texto neutro, nunca por '{x}'."""
    return _PLACEHOLDER.sub(lambda m: str(variables.get(m.group(1), _FALLBACK_VALUE)), template)


@dataclass
class FeedbackOutcome:
    decision: FeedbackDecision
    result: FeedbackResult
    template_id: Optional[str]


class FeedbackService:
    def __init__(
        self,
        arbiter: Optional[DegradationArbiter] = None,
        decision_model: Optional[FeedbackDecisionModel] = None,
    ):
        self.arbiter = arbiter or DegradationArbiter()
        self.model = decision_model or FeedbackDecisionModel()

    @staticmethod
    def _pick_template(
        category: FeedbackCategory, templates: List[StaticFeedbackTemplate]
    ) -> (Optional[str], str):
        for t in templates:
            if t.feedback_category == category:
                return t.template_id, t.raw_template_text
        return None, DEFAULT_TEMPLATES[category]

    def provide_feedback(
        self,
        ctx: FeedbackContext,
        templates: List[StaticFeedbackTemplate],
        variables: Dict[str, str],
        student_tone: str = "ENCOURAGING",
    ) -> FeedbackOutcome:
        decision = self.model.decide(ctx)
        template_id, raw_template = self._pick_template(decision.category, templates)
        # Marcadores faltantes se resuelven antes de cualquier ruta: la plantilla base siempre es segura.
        safe_vars = {m: variables.get(m, _FALLBACK_VALUE) for m in _PLACEHOLDER.findall(raw_template)}
        safe_vars.update(variables)

        if decision.mode == FeedbackMode.DETERMINISTIC_TEMPLATE:
            start = time.perf_counter()
            text = render_template(raw_template, safe_vars)
            result = FeedbackResult(
                text=text,
                source="STATIC_TEMPLATE_DETERMINISTIC",
                latency_ms=max(1, int((time.perf_counter() - start) * 1000)),
                guardrails_passed=True,
            )
        else:
            result = self.arbiter.resolve_feedback(raw_template, safe_vars, student_tone)

        return FeedbackOutcome(decision=decision, result=result, template_id=template_id)
