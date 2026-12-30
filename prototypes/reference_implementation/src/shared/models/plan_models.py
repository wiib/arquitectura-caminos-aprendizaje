"""
Modelos Pydantic v2 del contrato intermedio de planificación (``PathSkeleton``) y del
contrato que consume el LLM (``SkeletonProposal``).

Un esqueleto describe la estructura pedagógica de un camino (nodos, Bloom, destrezas y
artefactos planificados) sin contener todavía el texto de los artefactos. No sustituye ni
relaja ``LearningPathBundle``: es un estado de planificación previo a la materialización.
"""

from enum import Enum
from typing import List, Optional
import uuid

from pydantic import BaseModel, Field, field_validator

from .artifact_models import ArtifactType, EducationalArtifact
from .graph_models import (
    BloomLevel,
    CurriculumMetadata,
    EdgeType,
    LearningEdge,
    NodeType,
    TriggerCondition,
)


class PlanStatus(str, Enum):
    """Estados del plan estructural antes y durante la materialización por nodo."""

    PENDING_PLAN_REVIEW = "PENDING_PLAN_REVIEW"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    PLAN_APPROVED = "PLAN_APPROVED"
    MATERIALIZING = "MATERIALIZING"
    MATERIALIZED = "MATERIALIZED"
    MATERIALIZATION_FAILED = "MATERIALIZATION_FAILED"
    REJECTED = "REJECTED"


class PlannedArtifact(BaseModel):
    """Artefacto previsto por el diseñador; el contenido se genera en la fase de materialización."""

    artifact_id: str = Field(
        ...,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Identificador asignado por el servidor (ej. art_01_01).",
    )
    artifact_type: ArtifactType = Field(..., description="Tipo didáctico del artefacto planificado.")
    purpose: str = Field(
        ...,
        min_length=10,
        description="Razón pedagógica por la que este artefacto existe en el nodo.",
    )


class SkeletonNode(BaseModel):
    """Nodo del esqueleto: estructura y artefactos previstos, sin contenido materializado."""

    node_id: str = Field(
        ...,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Identificador asignado por el servidor (ej. node_01).",
    )
    title: str = Field(..., min_length=3, description="Título pedagógico del nodo.")
    node_type: NodeType = Field(..., description="Tipo estructural del nodo.")
    bloom_level: BloomLevel = Field(..., description="Nivel cognitivo según la Taxonomía de Bloom.")
    concept_key: str = Field(
        ...,
        pattern=r"^[a-z][a-z0-9_]{2,63}$",
        description="Clave estable del concepto evaluado en la matriz de dominio.",
    )
    mastery_threshold: float = Field(
        0.7,
        ge=0.0,
        le=1.0,
        description="Umbral de dominio requerido para considerar aprobado el nodo.",
    )
    rationale: str = Field(
        ...,
        min_length=10,
        description="Justificación pedagógica de por qué existe el nodo y qué cubre.",
    )
    planned_artifacts: List[PlannedArtifact] = Field(
        ...,
        min_length=1,
        max_length=4,
        description="Artefactos que se materializarán para este nodo.",
    )


class PathSkeleton(BaseModel):
    """Contrato canónico de planificación; el servidor es dueño de sus identificadores."""

    plan_id: str = Field(..., description="UUID del plan asignado por el servidor.")
    version: int = Field(1, ge=1, description="Versión del plan; se incrementa en cada edición estructural.")
    curriculum_metadata: CurriculumMetadata = Field(..., description="Metadatos curriculares de la solicitud.")
    nodes: List[SkeletonNode] = Field(
        ...,
        min_length=1,
        max_length=8,
        description="Nodos del esqueleto; los planes generados exigen entre 3 y 8.",
    )
    edges: List[LearningEdge] = Field(..., description="Aristas del grafo estructural.")

    @field_validator("plan_id")
    @classmethod
    def _validate_plan_id(cls, value: str) -> str:
        try:
            uuid.UUID(value)
        except (ValueError, TypeError) as exc:
            raise ValueError("plan_id debe ser un UUID válido.") from exc
        return value


class NodeArtifactsPayload(BaseModel):
    """
    Salida del modelo al materializar un único nodo.

    El servidor comprueba que ``node_id`` y el conjunto exacto de artefactos coincidan con
    el esqueleto aprobado; ``origin`` se reemplaza siempre por ``AI_GENERATED``.
    """

    node_id: str = Field(..., pattern=r"^[A-Za-z0-9_-]+$", description="Nodo del esqueleto materializado.")
    artifacts: List[EducationalArtifact] = Field(
        ...,
        min_length=1,
        description="Artefactos del nodo, con los mismos IDs y tipos planificados.",
    )


class ProposalArtifact(BaseModel):
    """Artefacto propuesto por el modelo, sin identificador de servidor."""

    artifact_type: ArtifactType = Field(..., description="Tipo didáctico del artefacto.")
    purpose: str = Field(
        ...,
        min_length=10,
        description="Razón pedagógica por la que se propone este artefacto.",
    )


class ProposalNode(BaseModel):
    """Nodo propuesto por el modelo con una etiqueta local ``node_key``."""

    node_key: str = Field(
        ...,
        pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,63}$",
        description="Etiqueta local del nodo; el servidor la convierte en node_id.",
    )
    title: str = Field(..., min_length=3)
    node_type: NodeType
    bloom_level: BloomLevel
    concept_key: str = Field(
        ...,
        pattern=r"^[a-z][a-z0-9_]{2,63}$",
        description="Clave estable del concepto; el servidor la valida y conserva.",
    )
    mastery_threshold: float = Field(0.7, ge=0.0, le=1.0)
    rationale: str = Field(..., min_length=10)
    planned_artifacts: List[ProposalArtifact] = Field(..., min_length=1, max_length=4)


class ProposalEdge(BaseModel):
    """Arista propuesta entre dos ``node_key`` locales."""

    source_node_key: str = Field(..., min_length=1)
    target_node_key: str = Field(..., min_length=1)
    edge_type: EdgeType
    trigger_condition: Optional[TriggerCondition] = Field(
        None,
        description="Obligatoria para REMEDIATION_BRANCH y ACCELERATION_SHORTCUT.",
    )


class SkeletonProposal(BaseModel):
    """Contrato de salida del LLM: estructura completa con etiquetas locales, sin IDs de servidor."""

    title: str = Field(..., min_length=3)
    nodes: List[ProposalNode] = Field(..., min_length=1, max_length=8)
    edges: List[ProposalEdge] = Field(..., description="Aristas expresadas con node_key locales.")
