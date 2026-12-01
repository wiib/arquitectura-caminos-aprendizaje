"""
Retroalimentación determinista (plantillas) e inteligente (modelo de decisión + jerarquía de modelos).
"""

from .decision_model import (
    DecisionWeights,
    FeedbackContext,
    FeedbackDecision,
    FeedbackDecisionModel,
    FeedbackMode,
)
from .feedback_service import DEFAULT_TEMPLATES, FeedbackOutcome, FeedbackService, render_template

__all__ = [
    "DecisionWeights",
    "FeedbackContext",
    "FeedbackDecision",
    "FeedbackDecisionModel",
    "FeedbackMode",
    "DEFAULT_TEMPLATES",
    "FeedbackOutcome",
    "FeedbackService",
    "render_template",
]
