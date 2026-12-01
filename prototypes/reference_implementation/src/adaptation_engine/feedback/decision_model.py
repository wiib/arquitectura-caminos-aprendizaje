"""
Modelo de decisión de retroalimentación (RF-23).

Decide, de forma determinista, interpretable y ligera (< 1 ms, sin dependencias):
  1. QUÉ categoría pedagógica de retroalimentación corresponde (refuerzo, remediación, pista socrática, ánimo).
  2. CÓMO entregarla:
     - DETERMINISTIC_TEMPLATE: plantilla validada interpolada, sin IA generativa.
     - INTELLIGENT: reformulación personalizada mediante la jerarquía EDGE -> BACK -> NUBE.

El modelo es una regresión logística de pesos fijos y auditables. Los pesos pueden recalibrarse
fuera de línea con la telemetría sincronizada sin modificar el resto del motor (ver ADR-007).
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple
import math

from src.shared.models import FeedbackCategory


class FeedbackMode(str, Enum):
    DETERMINISTIC_TEMPLATE = "DETERMINISTIC_TEMPLATE"
    INTELLIGENT = "INTELLIGENT"


@dataclass(frozen=True)
class FeedbackContext:
    is_correct: bool
    mastery: float                                  # M_c actualizado en [0, 1]
    attempt_number: int = 1                         # intento sobre el nodo actual (>= 1)
    hints_used: int = 0
    diagnosed_misconception: Optional[str] = None
    misconception_recurrence: int = 0               # veces que se repite el mismo error conceptual
    time_spent_seconds: int = 15
    expected_time_seconds: int = 60
    # Categoría sugerida por el recorrido del grafo (p. ej. ánimo al agotar la remediación); prevalece si existe.
    recommended_category: Optional[FeedbackCategory] = None


@dataclass(frozen=True)
class FeedbackDecision:
    mode: FeedbackMode
    category: FeedbackCategory
    personalization_score: float                    # probabilidad [0, 1] de que la personalización aporte valor
    rationale: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DecisionWeights:
    bias: float = -1.6
    incorrect: float = 1.4
    mastery_gap: float = 1.0          # multiplica (1 - mastery)
    extra_attempt: float = 0.6        # por intento adicional (tope 3)
    hint_used: float = 0.3            # por pista (tope 3)
    recurrent_misconception: float = 1.2
    has_misconception: float = 0.5
    slow_response: float = 0.4        # tiempo > 1.5x lo esperado
    quick_correct: float = -1.0       # acierto rápido: no requiere personalización


class FeedbackDecisionModel:
    """Modelo de decisión de retroalimentación determinista y explicable."""

    def __init__(
        self,
        weights: DecisionWeights = DecisionWeights(),
        intelligent_threshold: float = 0.60,
        intelligent_enabled: bool = True,
    ):
        self.w = weights
        self.threshold = intelligent_threshold
        self.intelligent_enabled = intelligent_enabled

    @staticmethod
    def _sigmoid(x: float) -> float:
        return 1.0 / (1.0 + math.exp(-x))

    def select_category(self, ctx: FeedbackContext) -> FeedbackCategory:
        if ctx.recommended_category is not None:
            return ctx.recommended_category
        if ctx.is_correct:
            return FeedbackCategory.CORRECT_REINFORCEMENT
        if ctx.diagnosed_misconception:
            return FeedbackCategory.MISCONCEPTION_REMEDIATION
        if ctx.attempt_number <= 1 and ctx.hints_used == 0:
            return FeedbackCategory.SOCRATIC_HINT
        return FeedbackCategory.GENERAL_ENCOURAGEMENT

    def score(self, ctx: FeedbackContext) -> Tuple[float, Dict[str, float]]:
        w = self.w
        slow = ctx.time_spent_seconds > 1.5 * max(1, ctx.expected_time_seconds)
        terms = {
            "bias": w.bias,
            "incorrect": 0.0 if ctx.is_correct else w.incorrect,
            "mastery_gap": w.mastery_gap * (1.0 - min(1.0, max(0.0, ctx.mastery))),
            "extra_attempts": w.extra_attempt * min(3, max(0, ctx.attempt_number - 1)),
            "hints": w.hint_used * min(3, max(0, ctx.hints_used)),
            "recurrent_misconception": w.recurrent_misconception if ctx.misconception_recurrence >= 2 else 0.0,
            "has_misconception": w.has_misconception if ctx.diagnosed_misconception else 0.0,
            "slow_response": w.slow_response if slow else 0.0,
            "quick_correct": w.quick_correct if (ctx.is_correct and not slow and ctx.hints_used == 0) else 0.0,
        }
        return self._sigmoid(sum(terms.values())), terms

    def decide(self, ctx: FeedbackContext) -> FeedbackDecision:
        category = self.select_category(ctx)
        probability, terms = self.score(ctx)
        rationale = [f"{name}={value:+.2f}" for name, value in terms.items() if value]

        if not self.intelligent_enabled:
            return FeedbackDecision(
                FeedbackMode.DETERMINISTIC_TEMPLATE, category, probability,
                rationale + ["modo inteligente deshabilitado por configuración"],
            )
        mode = FeedbackMode.INTELLIGENT if probability >= self.threshold else FeedbackMode.DETERMINISTIC_TEMPLATE
        rationale.append(f"p={probability:.2f} {'>=' if mode == FeedbackMode.INTELLIGENT else '<'} umbral {self.threshold:.2f}")
        return FeedbackDecision(mode, category, probability, rationale)
