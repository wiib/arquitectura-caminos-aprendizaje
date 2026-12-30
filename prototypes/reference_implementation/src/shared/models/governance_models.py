"""
Modelos Pydantic v2 de gobernanza docente: revisión humana (human-in-the-loop),
material de referencia / material manual y guía de producción manual de video.
Conforme a la especificación 04_review_and_material_model.md (VP-04).
"""

from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field
import uuid


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Jerarquía de ejecución Edge -> Back -> Nube
# ---------------------------------------------------------------------------

class InferenceTier(str, Enum):
    """Niveles de ejecución ordenados por prioridad de uso (menor valor = primero)."""
    EDGE = "EDGE"    # Dispositivo móvil del estudiante (SLM local / plantillas)
    BACK = "BACK"    # Backend propio del sistema (modelo auto-hospedado, accesible por internet)
    CLOUD = "CLOUD"  # Proveedores comerciales de LLM (DeepSeek, OpenAI, ...)


# ---------------------------------------------------------------------------
# Revisión docente (aprobar / cambios / regenerar / rechazar)
# ---------------------------------------------------------------------------

class ReviewStatus(str, Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REGENERATION_REQUESTED = "REGENERATION_REQUESTED"
    REJECTED = "REJECTED"


class ReviewAction(str, Enum):
    APPROVE = "APPROVE"
    REQUEST_CHANGES = "REQUEST_CHANGES"
    REQUEST_REGENERATION = "REQUEST_REGENERATION"
    REJECT = "REJECT"


class ReviewScopeMode(str, Enum):
    """Ámbito de una regeneración: el camino completo o solo las unidades indicadas (D-07)."""
    FULL_PATH = "FULL_PATH"
    NODES = "NODES"


class ContentOrigin(str, Enum):
    AI_GENERATED = "AI_GENERATED"
    TEACHER_EDITED = "TEACHER_EDITED"
    TEACHER_MANUAL = "TEACHER_MANUAL"


class ReviewRecord(BaseModel):
    """Entrada inmutable de la bitácora de decisiones del revisor."""
    review_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    reviewer_id: str = Field(..., min_length=1, description="Identificador seudonimizado del docente/responsable.")
    action: ReviewAction
    comment: Optional[str] = Field(None, description="Instrucciones de cambio o motivo de rechazo.")
    target_node_id: Optional[str] = Field(None, description="Nodo específico al que aplica la observación.")
    target_artifact_id: Optional[str] = Field(None, description="Artefacto específico al que aplica la observación.")
    scope_mode: ReviewScopeMode = Field(
        ReviewScopeMode.FULL_PATH, description="Ámbito de la regeneración solicitada (solo para REQUEST_REGENERATION)."
    )
    target_node_ids: List[str] = Field(
        default_factory=list, description="Nodos a regenerar cuando el ámbito es NODES."
    )
    target_artifact_ids: List[str] = Field(
        default_factory=list, description="Artefactos a regenerar cuando el ámbito es NODES."
    )
    target_block_ids: List[str] = Field(
        default_factory=list,
        description="Bloques de un único artefacto a regenerar cuando el ámbito es NODES (ADR-014, B-D12).",
    )
    decided_at: datetime = Field(default_factory=_utcnow)


# ---------------------------------------------------------------------------
# Material de referencia y material definitivo manual
# ---------------------------------------------------------------------------

class MaterialKind(str, Enum):
    PDF = "PDF"
    IMAGE = "IMAGE"
    VIDEO = "VIDEO"
    TEXT = "TEXT"
    OTHER = "OTHER"


class MaterialRole(str, Enum):
    REFERENCE = "REFERENCE"  # Contexto para la generación (se inyecta en RAG/prompt)
    FINAL = "FINAL"          # Material definitivo manual: sustituye al generado por IA


class ReferenceMaterial(BaseModel):
    material_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: MaterialRole
    kind: MaterialKind
    filename: str = Field(..., min_length=1)
    description: Optional[str] = None
    sha256: str = Field(..., min_length=64, max_length=64)
    size_bytes: int = Field(..., ge=0)
    uploaded_by: str = Field(..., min_length=1)
    draft_id: Optional[str] = Field(None, description="Borrador al que se asocia (opcional).")
    shared_draft_ids: List[str] = Field(
        default_factory=list,
        description="Copias de un camino que pueden usar este material sin quitárselo al borrador original (ADR-019, RU-D9).",
    )
    target_node_id: Optional[str] = None
    target_artifact_id: Optional[str] = Field(
        None, description="Obligatorio en rol FINAL: artefacto que el material sustituye."
    )
    extracted_text: Optional[str] = Field(
        None, description="Texto extraído (PDF/TEXT) para anclaje contextual del LLM."
    )
    uploaded_at: datetime = Field(default_factory=_utcnow)


# ---------------------------------------------------------------------------
# Guía de producción manual de video (p. ej. con Google Flow)
# ---------------------------------------------------------------------------

class VideoScene(BaseModel):
    scene_number: int = Field(..., ge=1)
    duration_seconds: int = Field(..., ge=1, le=60)
    narration: str = Field(..., min_length=3, description="Texto del guion narrado en esta escena.")
    visual_description: str = Field(..., min_length=3, description="Qué se ve en pantalla.")
    generation_prompt: str = Field(
        ..., min_length=3, description="Prompt listo para copiar en la herramienta de generación de video."
    )
    on_screen_text: Optional[str] = None


class VideoProductionBrief(BaseModel):
    """
    Paquete de indicaciones que el sistema entrega al docente para producir
    manualmente un video. El sistema NO genera el video: provee guion, pasos y checklist.
    """
    title: str = Field(..., min_length=3)
    learning_objective: str = Field(..., min_length=5)
    target_audience: str = Field(default="Estudiantes de EGB Superior (12 a 15 años)")
    recommended_tool: str = Field(default="Google Flow", description="Herramienta sugerida (no obligatoria).")
    total_duration_seconds: int = Field(..., ge=5, le=900)
    script_summary: str = Field(..., min_length=5)
    scenes: List[VideoScene] = Field(..., min_length=1)
    production_steps: List[str] = Field(..., min_length=1, description="Pasos ordenados para producir el video.")
    technical_recommendations: List[str] = Field(
        default_factory=list,
        description="Formato, resolución, peso máximo, subtítulos y accesibilidad para dispositivos de gama baja.",
    )
    review_checklist: List[str] = Field(
        default_factory=list, description="Lista de verificación pedagógica antes de subir el video final."
    )
    upload_instructions: str = Field(
        default="Suba el video final como material FINAL asociado a este artefacto desde el portal docente.",
    )
