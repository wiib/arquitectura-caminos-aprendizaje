"""
Contratos de la retroalimentación que la app del estudiante pide al servidor, que la resuelve en BACK -> NUBE y la
devuelve validada:

- Reformulación de la plantilla (regla 7 de la enmienda de ADR-017): la app la pide sola, con internet, cuando el
  modelo local no está disponible o su reformulación no se acepta.
- Corrección de la resolución (ADR-020, extensión experimental): la app la pide con un botón.

Ningún contrato lleva identificadores del estudiante ni del teléfono (RNF-14): `extra="forbid"` rechaza cualquier
campo que no esté declarado.
"""

from enum import Enum
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from .governance_models import InferenceTier

# Topes de longitud del contrato (caracteres); el JSON Schema repite los mismos valores.
MAX_STUDENT_WORK_CHARS = 600


class TargetTone(str, Enum):
    """Tono pedido (mismos valores que `TargetTone` de la app y que el contrato del SLM)."""

    ENCOURAGING = "ENCOURAGING"
    SOCRATIC_CHALLENGE = "SOCRATIC_CHALLENGE"
    DIRECT_GUIDANCE = "DIRECT_GUIDANCE"


class FeedbackCorrectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    class_code: str = Field(..., min_length=1, max_length=16, description="Código de clase con que se vinculó la app.")
    exercise_text: str = Field(..., min_length=1, max_length=2000, description="Enunciado y pregunta del ejercicio.")
    correct_answer: str = Field(..., min_length=1, max_length=300, description="Texto de la opción correcta.")
    student_answer: str = Field(..., min_length=1, max_length=300, description="Texto de la opción que eligió el estudiante.")
    student_work: Optional[str] = Field(
        None, max_length=MAX_STUDENT_WORK_CHARS, description="Desarrollo que escribió el estudiante (opcional)."
    )
    diagnosed_error: Optional[str] = Field(
        None, max_length=500, description="Error que diagnosticó el docente para la opción elegida (`error_summary`)."
    )
    template_id: Optional[str] = Field(None, max_length=120)
    teacher_message: str = Field(..., min_length=1, max_length=1000, description="Plantilla del docente ya interpolada.")
    is_correct: bool
    attempt_number: int = Field(..., ge=1, le=50)
    target_tone: TargetTone = TargetTone.ENCOURAGING


class TierTraceEntry(BaseModel):
    tier: InferenceTier
    outcome: str
    detail: str = ""
    latency_ms: int = 0


class CorrectionUsage(BaseModel):
    """Datos de auditoría y costo de la llamada; la app no los muestra al estudiante (ADR-020)."""

    provider: str = ""
    model: str = ""
    generation_time_ms: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: Optional[float] = None


class FeedbackCorrectionResponse(BaseModel):
    text: str = Field(..., min_length=1)
    tier: Literal[InferenceTier.BACK, InferenceTier.CLOUD]
    source: Literal["BACK_SERVER", "CLOUD_FALLBACK"]
    prompt_id: str
    prompt_version: str
    latency_ms: int = Field(..., ge=0)
    tier_trace: List[TierTraceEntry] = Field(default_factory=list)
    usage: CorrectionUsage = Field(default_factory=CorrectionUsage)


class FeedbackReformulationRequest(BaseModel):
    """Plantilla ya interpolada y variables pedagógicas que necesitan el prompt y los guardrails (regla 8 de ADR-017)."""

    model_config = ConfigDict(extra="forbid")

    class_code: str = Field(..., min_length=1, max_length=16, description="Código de clase con que se vinculó la app.")
    template_id: Optional[str] = Field(None, max_length=120)
    teacher_message: str = Field(..., min_length=1, max_length=1000, description="Plantilla del docente ya interpolada.")
    rule: Optional[str] = Field(
        None, max_length=500, description="Variable `{rule}` de la plantilla; R-GD02 exige conservar sus términos clave."
    )
    correct_answer: Optional[str] = Field(
        None, max_length=300, description="Texto de la opción correcta; solo para R-GD05 en un intento incorrecto."
    )
    is_correct: bool
    attempt_number: int = Field(..., ge=1, le=50)
    target_tone: TargetTone = TargetTone.ENCOURAGING


class FeedbackReformulationResponse(BaseModel):
    text: str = Field(..., min_length=1)
    tier: Literal[InferenceTier.BACK, InferenceTier.CLOUD]
    source: Literal["BACK_SERVER", "CLOUD_FALLBACK"]
    prompt_id: str
    prompt_version: str
    latency_ms: int = Field(..., ge=0)
    tier_trace: List[TierTraceEntry] = Field(default_factory=list)
    usage: CorrectionUsage = Field(default_factory=CorrectionUsage)
