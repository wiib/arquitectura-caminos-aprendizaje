"""
Modelos Pydantic v2 de los archivos de medios de un borrador (ADR-015, RF-29): imágenes que el docente
genera o sube para un espacio `MEDIA`, su procedencia y los eventos de revisión de cada archivo.

Estos modelos son del servidor: el bundle solo lleva `MediaAssetRef` (el `asset_id`), y el archivo viaja
bajo `media/` con su suma SHA-256 en `manifest.json`.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field

from .governance_models import ContentOrigin


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MediaAssetStatus(str, Enum):
    """Estado de revisión de un archivo; los rechazados y quitados se conservan para la auditoría."""

    PENDING_REVIEW = "PENDING_REVIEW"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    REMOVED = "REMOVED"


class MediaEventAction(str, Enum):
    GENERATED = "GENERATED"
    UPLOADED = "UPLOADED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"        # el docente pidió otra imagen y esta quedó descartada
    REMOVED = "REMOVED"          # el docente quitó el archivo del espacio
    PLACED = "PLACED"            # un archivo sin ubicar se colocó en un espacio
    DISCARDED = "DISCARDED"      # la regeneración vació el espacio de una imagen generada (ADR-015 §7)


class MediaProvenance(BaseModel):
    """Qué modelo y qué prompt produjeron una imagen generada, y cuánto costó."""

    model_config = ConfigDict(extra="forbid")

    provider: str = Field(..., min_length=1)
    model: str = Field(..., min_length=1)
    prompt_version: str = Field(..., min_length=1, description="Versión de la plantilla de prompt de imagen.")
    prompt_sha256: str = Field(..., min_length=64, max_length=64, description="Huella del prompt enviado.")
    generated_at: datetime = Field(default_factory=_utcnow)
    estimated_cost_usd: Optional[float] = Field(None, ge=0, description="Costo estimado por imagen.")
    latency_seconds: Optional[float] = Field(None, ge=0)


class MediaAsset(BaseModel):
    """Archivo de imagen de un espacio `MEDIA` (ADR-015 §4). El `asset_id` lo asigna el servidor."""

    model_config = ConfigDict(extra="forbid")

    asset_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    draft_id: str = Field(..., min_length=1)
    artifact_id: str = Field(..., min_length=1, description="Artefacto del espacio al que se asignó primero.")
    block_id: str = Field(..., min_length=1, description="Espacio `MEDIA` al que se asignó primero.")
    media_kind: str = Field("IMAGE", description="Solo IMAGE; el video sigue la ruta de RF-24 (ADR-015 §9).")
    mime_type: str = Field(..., pattern=r"^image/(png|jpeg|webp)$")
    filename: str = Field(..., min_length=1, description="Nombre del archivo dentro del almacén del recurso.")
    sha256: str = Field(..., min_length=64, max_length=64)
    size_bytes: int = Field(..., ge=1)
    width: int = Field(..., ge=1)
    height: int = Field(..., ge=1)
    origin: ContentOrigin = Field(..., description="AI_GENERATED o TEACHER_MANUAL.")
    status: MediaAssetStatus
    created_by: str = Field(..., min_length=1)
    created_at: datetime = Field(default_factory=_utcnow)
    decided_by: Optional[str] = None
    decided_at: Optional[datetime] = None
    provenance: Optional[MediaProvenance] = Field(None, description="Solo para imágenes generadas.")
    copied_from_asset_id: Optional[str] = Field(
        None,
        description="Imagen del autor de la que es copia, en un camino copiado por otro docente (ADR-019, RU-D3). "
        "Conserva su origen, pero se protege como material del docente: la regeneración no la reemplaza.",
    )


class MediaEvent(BaseModel):
    """Entrada del historial de medios del borrador: quién hizo qué y cuándo (RNF-15)."""

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    at: datetime = Field(default_factory=_utcnow)
    actor_id: str = Field(..., min_length=1)
    action: MediaEventAction
    asset_id: str = Field(..., min_length=1)
    block_id: Optional[str] = None
    detail: Optional[str] = None
