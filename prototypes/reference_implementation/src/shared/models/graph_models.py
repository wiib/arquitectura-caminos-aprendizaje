"""
Modelos Pydantic v2 para el Grafo de Caminos de Aprendizaje (DAG), Nodos y Aristas.
Conforme a la especificación formal del modelo de datos (VP-04).
"""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, model_validator
import uuid

from .artifact_models import EducationalArtifact


class BloomLevel(str, Enum):
    REMEMBER = "REMEMBER"
    UNDERSTAND = "UNDERSTAND"
    APPLY = "APPLY"
    ANALYZE = "ANALYZE"
    EVALUATE = "EVALUATE"
    CREATE = "CREATE"


class NodeType(str, Enum):
    STANDARD = "STANDARD"
    REMEDIATION = "REMEDIATION"
    ACCELERATION = "ACCELERATION"
    CHECKPOINT = "CHECKPOINT"


class EdgeType(str, Enum):
    PREREQUISITE = "PREREQUISITE"
    REMEDIATION_BRANCH = "REMEDIATION_BRANCH"
    ACCELERATION_SHORTCUT = "ACCELERATION_SHORTCUT"


class ComparisonOperator(str, Enum):
    LT = "LT"
    LTE = "LTE"
    GT = "GT"
    GTE = "GTE"
    EQ = "EQ"


class TriggerCondition(BaseModel):
    """
    Condición matemática sobre la maestría conceptual para activar una arista en el grafo adaptativo.
    """
    operator: ComparisonOperator = Field(..., description="Operador relacional de comparación.")
    mastery_value: float = Field(..., ge=0.0, le=1.0, description="Valor umbral de maestría.")


class LearningEdge(BaseModel):
    """
    Arista dirigida de dependencia o bifurcación pedagógica entre dos nodos del grafo.
    """
    source_node_id: str = Field(..., description="ID del nodo origen.")
    target_node_id: str = Field(..., description="ID del nodo destino.")
    edge_type: EdgeType = Field(..., description="Naturaleza de la conexión.")
    trigger_condition: Optional[TriggerCondition] = Field(
        None, 
        description="Condición requerida para transitar esta arista (obligatoria para remediación y aceleración)."
    )


class LearningNode(BaseModel):
    """
    Nodo de aprendizaje dentro del Grafo Acíclico Dirigido (DAG).
    """
    node_id: str = Field(..., pattern=r"^[A-Za-z0-9_-]+$", description="Identificador único del nodo.")
    title: str = Field(..., min_length=3, description="Título pedagógico del nodo.")
    node_type: NodeType = Field(..., description="Tipo estructural del nodo.")
    bloom_level: BloomLevel = Field(..., description="Nivel cognitivo según la Taxonomía de Bloom.")
    concept_key: str = Field(..., description="Clave única del concepto STEM evaluado en la matriz de dominio.")
    mastery_threshold: float = Field(0.7, ge=0.0, le=1.0, description="Umbral de dominio para aprobar el nodo.")
    artifacts: List[EducationalArtifact] = Field(..., min_length=1, description="Artefactos contenidos en el nodo.")


class SubjectArea(str, Enum):
    MATHEMATICS = "MATHEMATICS"
    PHYSICS = "PHYSICS"
    CHEMISTRY = "CHEMISTRY"
    NATURAL_SCIENCES = "NATURAL_SCIENCES"
    TECHNOLOGY = "TECHNOLOGY"


class TargetGradeLevel(str, Enum):
    EGB_SUPERIOR_8VO = "EGB_SUPERIOR_8VO"
    EGB_SUPERIOR_9NO = "EGB_SUPERIOR_9NO"
    EGB_SUPERIOR_10MO = "EGB_SUPERIOR_10MO"


class CurriculumMetadata(BaseModel):
    """
    Metadatos curriculares que anclan el camino de aprendizaje a los estándares de EGB Superior.
    """
    title: str = Field(..., min_length=3, description="Nombre del curso o unidad temática.")
    subject: SubjectArea = Field(..., description="Área STEM (por defecto MATHEMATICS).")
    target_level: TargetGradeLevel = Field(..., description="Grado de EGB Superior.")
    learning_objective: str = Field(..., min_length=10, description="Objetivo curricular de aprendizaje.")
    bloom_target: BloomLevel = Field(..., description="Nivel máximo de Bloom a alcanzar en la unidad.")
    rag_source_references: List[str] = Field(
        default_factory=list, 
        description="Identificadores o destrezas del currículo oficial recuperados por RAG."
    )


class LearningPathBundle(BaseModel):
    """
    Paquete integral del camino de aprendizaje adaptativo STEM para distribución y consumo offline.
    """
    bundle_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="UUID del camino de aprendizaje.")
    version: int = Field(1, ge=1, description="Versión secuencial del paquete.")
    curriculum_metadata: CurriculumMetadata = Field(..., description="Metadatos curriculares del curso.")
    nodes: List[LearningNode] = Field(..., min_length=1, description="Nodos del grafo.")
    edges: List[LearningEdge] = Field(default_factory=list, description="Aristas de dependencia pedagógica.")

    @model_validator(mode="after")
    def _blocks_have_server_ids(self):
        # El modelo no propone block_id (ADR-014): en un bundle todos los bloques ya tienen uno
        # asignado por el servidor, único en todo el camino.
        seen = set()
        for node in self.nodes:
            for artifact in node.artifacts:
                for index, block in enumerate(artifact.content_payload.blocks or []):
                    if block.block_id is None:
                        raise ValueError(
                            f"El bloque {index} del artefacto '{artifact.artifact_id}' no tiene block_id."
                        )
                    if block.block_id in seen:
                        raise ValueError(f"El block_id '{block.block_id}' está repetido en el camino.")
                    seen.add(block.block_id)
        return self
