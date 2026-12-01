"""Retroalimentación que la app pide al servidor: reformulación de la plantilla (regla 7 de ADR-017) y corrección de
la resolución (ADR-020, extensión experimental)."""

from .correction_prompt import (
    PROMPT_ID_FEEDBACK_CORRECTION,
    PROMPT_VERSION_FEEDBACK_CORRECTION,
    build_correction_messages,
)
from .correction_service import (
    CorrectionUnavailableError,
    FeedbackCorrectionService,
)
from .reformulation_prompt import (
    PROMPT_ID_FEEDBACK_REFORMULATION,
    PROMPT_VERSION_FEEDBACK_REFORMULATION,
    build_reformulation_messages,
)
from .reformulation_service import (
    FeedbackReformulationService,
    ReformulationUnavailableError,
)

__all__ = [
    "PROMPT_ID_FEEDBACK_CORRECTION",
    "PROMPT_VERSION_FEEDBACK_CORRECTION",
    "PROMPT_ID_FEEDBACK_REFORMULATION",
    "PROMPT_VERSION_FEEDBACK_REFORMULATION",
    "CorrectionUnavailableError",
    "FeedbackCorrectionService",
    "FeedbackReformulationService",
    "ReformulationUnavailableError",
    "build_correction_messages",
    "build_reformulation_messages",
]
