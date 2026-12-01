"""
Modelos Pydantic v2 para el Perfil Cognitivo del Estudiante, Conocimiento y Telemetría.
Conforme a Kaplan (2021) y la especificación de datos (VP-04).
"""

from typing import List, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field
import uuid


class ConceptMastery(BaseModel):
    """
    Nivel de dominio actual en un concepto STEM específico (Knowledge Tracing).
    """
    concept_key: str = Field(..., description="Clave única del concepto (ej. eq_linear_sign_rules).")
    mastery_score: float = Field(0.0, ge=0.0, le=1.0, description="Nivel de dominio [0.0 a 1.0].")
    total_attempts: int = Field(0, ge=0, description="Total de intentos acumulados.")
    successful_attempts: int = Field(0, ge=0, description="Total de aciertos.")
    last_evaluated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class TaskAttempt(BaseModel):
    """
    Registro inmutable de un intento de resolución en una actividad o evaluación formativa.
    """
    attempt_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = Field(..., description="UUID de la sesión de estudio.")
    student_uuid: str = Field(..., description="Identificador seudonimizado del alumno.")
    node_id: str = Field(..., description="Nodo del grafo.")
    artifact_id: str = Field(..., description="Artefacto evaluado.")
    concept_key: str = Field(..., description="Concepto STEM evaluado.")
    raw_score: float = Field(..., ge=0.0, le=1.0, description="1.0 para acierto, 0.0 para error.")
    hints_used: int = Field(0, ge=0, description="Cantidad de pistas solicitadas.")
    time_spent_seconds: int = Field(0, ge=0, description="Tiempo de resolución en segundos.")
    selected_option_id: Optional[str] = Field(None, description="Opción seleccionada.")
    diagnosed_misconception: Optional[str] = Field(None, description="Error conceptual diagnosticado.")
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class MisconceptionLog(BaseModel):
    """
    Bitácora de errores conceptuales diagnosticados para activar remediación adaptativa.
    """
    log_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    student_uuid: str = Field(...)
    concept_key: str = Field(...)
    misconception_type: str = Field(...)
    recurrence_count: int = Field(1, ge=1)
    first_observed_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    last_observed_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    remediation_triggered: bool = Field(False)


class LearningSession(BaseModel):
    """
    Sesión de estudio offline del estudiante.
    """
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    bundle_id: str = Field(...)
    started_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    ended_at: Optional[str] = None
    nodes_completed: int = Field(0, ge=0)


class StudentProfile(BaseModel):
    """
    Perfil cognitivo consolidado del estudiante.
    """
    student_uuid: str = Field(default_factory=lambda: str(uuid.uuid4()))
    grade_level: str = Field("EGB_SUPERIOR_9NO")
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    last_active_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    total_sessions_count: int = Field(0, ge=0)
    sync_version: int = Field(1, ge=1)


class StudentTelemetryPayload(BaseModel):
    """
    Carga útil de deltas generada por el móvil para sincronización asíncrona hacia la nube.
    """
    client_id: str = Field(..., description="UUID del estudiante o terminal.")
    sync_timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    sessions: List[LearningSession] = Field(default_factory=list)
    concept_masteries: List[ConceptMastery] = Field(default_factory=list)
    task_attempts: List[TaskAttempt] = Field(default_factory=list)
