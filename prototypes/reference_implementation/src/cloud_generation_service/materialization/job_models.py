"""
Modelos del trabajo de materialización por nodo y de su estado persistido.

Un trabajo conserva el orden topológico, el estado de cada nodo, sus intentos, métricas y los
artefactos ya materializados. Los artefactos se guardan en el propio trabajo para que una
reanudación no repita nodos exitosos ni dependa de memoria del proceso.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field

from src.shared.models import EducationalArtifact


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MaterializationJobStatus(str, Enum):
    """Estado global del trabajo de materialización."""

    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    PARTIAL = "PARTIAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class NodeJobStatus(str, Enum):
    """Estado de un nodo dentro del trabajo."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class NodeJobState(BaseModel):
    """Progreso, métricas y contenido materializado de un nodo."""

    node_id: str = Field(..., min_length=1)
    status: NodeJobStatus = NodeJobStatus.PENDING
    attempts: int = Field(0, ge=0)
    metrics: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None
    artifacts: List[EducationalArtifact] = Field(
        default_factory=list,
        description="Contenido ya validado; se conserva para reanudar sin repetir el nodo.",
    )
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class MaterializationTotals(BaseModel):
    """Agregado del camino para observar costo y latencia (puertas G4 y G5 del plan)."""

    nodes_completed: int = Field(0, ge=0)
    nodes_pending: int = Field(0, ge=0)
    nodes_failed: int = Field(0, ge=0)
    attempts: int = Field(0, ge=0)
    prompt_tokens: int = Field(0, ge=0)
    completion_tokens: int = Field(0, ge=0)
    reasoning_tokens: int = Field(0, ge=0)
    text_completion_tokens: int = Field(0, ge=0)
    total_tokens: int = Field(0, ge=0)
    total_generation_time_ms: int = Field(0, ge=0)
    estimated_cost_usd: float = Field(0.0, ge=0.0)
    cache_hit_tokens: int = Field(0, ge=0)
    cache_miss_tokens: int = Field(0, ge=0)


class MaterializationJob(BaseModel):
    """Trabajo reanudable que materializa los nodos de un plan aprobado."""

    job_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    plan_id: str = Field(..., min_length=1)
    plan_version: int = Field(1, ge=1)
    status: MaterializationJobStatus = MaterializationJobStatus.QUEUED
    nodes: Dict[str, NodeJobState] = Field(default_factory=dict)
    order: List[str] = Field(default_factory=list)
    totals: MaterializationTotals = Field(default_factory=MaterializationTotals)
    bundle_id: Optional[str] = None
    draft_id: Optional[str] = None
    error: Optional[str] = None
    model_preference: Optional[str] = None
    max_parallel_nodes: int = Field(
        1,
        ge=1,
        description="Paralelismo máximo; la fase 2 usa ejecución secuencial.",
    )
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)

    def touch(self) -> None:
        self.updated_at = _utcnow()
