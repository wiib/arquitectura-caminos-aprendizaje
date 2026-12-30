"""
Fachada AdaptationCoordinator: Orquesta el ciclo adaptativo completo en el cliente móvil.
Integra evaluación, Knowledge Tracing, navegación de grafos, persistencia SQLite y retroalimentación.
"""

from typing import Optional, Dict, Any
from dataclasses import dataclass
import uuid
from datetime import datetime, timezone

from src.shared.models import FeedbackCategory, LearningPathBundle, LearningNode, TaskAttempt
from .core.evaluator import AssessmentEvaluator
from .core.knowledge_tracing import KnowledgeTracingService
from .core.graph_traversal import GraphTraversalService, TransitionType, TraversalDecision
from .core.remediation_stack import RemediationManager
from .storage.sqlite_repository import SQLiteAdaptationRepository
from .degradation.degradation_arbiter import DegradationArbiter, FeedbackResult
from .feedback import FeedbackContext, FeedbackService


@dataclass
class AdaptationResult:
    is_correct: bool
    raw_score: float
    updated_mastery: float
    transition_type: TransitionType
    next_node_id: Optional[str]  # None: el camino termina tras el ejemplo resuelto (ADR-023)
    remediation_depth: int
    diagnosed_misconception: Optional[str]
    feedback_text: str
    feedback_source: str
    feedback_latency_ms: int
    feedback_mode: str = "DETERMINISTIC_TEMPLATE"
    feedback_tier: Optional[str] = None  # EDGE | BACK | CLOUD | None (plantilla estática)


class AdaptationCoordinator:
    """
    Coordinador de alto nivel del Motor de Adaptación para la interfaz móvil.
    """

    def __init__(
        self,
        repository: SQLiteAdaptationRepository = None,
        arbiter: DegradationArbiter = None,
        feedback_service: FeedbackService = None
    ):
        self.repository = repository or SQLiteAdaptationRepository()
        self.arbiter = arbiter or DegradationArbiter()
        self.feedback_service = feedback_service or FeedbackService(arbiter=self.arbiter)
        self.remediation_mgr = RemediationManager()

    def advance_without_assessment(
        self,
        student_uuid: str,
        bundle: LearningPathBundle,
        node_id: str
    ) -> TraversalDecision:
        """
        El estudiante marca como leído un nodo sin evaluación y avanza (ADR-023). No hay respuesta que calificar,
        así que no se registra ningún intento ni cambia el dominio.
        """
        return GraphTraversalService.advance_without_assessment(
            bundle=bundle,
            current_node_id=node_id,
            student_uuid=student_uuid,
            remediation_mgr=self.remediation_mgr
        )

    def process_attempt(
        self,
        student_uuid: str,
        session_id: str,
        bundle: LearningPathBundle,
        node_id: str,
        artifact_id: str,
        selected_option_id: str,
        hints_used: int = 0,
        time_spent_seconds: int = 15
    ) -> AdaptationResult:
        # 1. Obtener nodo y artefacto actual
        current_node = next((n for n in bundle.nodes if n.node_id == node_id), None)
        if not current_node:
            raise ValueError(f"Nodo {node_id} no encontrado en el bundle.")

        artifact = next((a for a in current_node.artifacts if a.artifact_id == artifact_id), None)
        if not artifact or not artifact.content_payload.assessment_rubric:
            raise ValueError(f"Artefacto de evaluación {artifact_id} no encontrado o no tiene rúbrica.")

        # 2. Calificar deterministamente contra rúbrica
        rubric = artifact.content_payload.assessment_rubric
        eval_score = AssessmentEvaluator.evaluate(rubric, selected_option_id)

        # 3. Calcular nueva maestría conceptual M_c
        current_mastery = self.repository.get_mastery(student_uuid, current_node.concept_key)
        new_mastery = KnowledgeTracingService.calculate_new_mastery(
            current_mastery=current_mastery,
            score=eval_score.raw_score,
            hints_used=hints_used
        )

        # 4. Consultar historial de intentos y misconceptions
        attempts_count = self.repository.get_node_attempts_count(student_uuid, node_id) + 1
        misconception_count = 0
        if eval_score.diagnosed_misconception:
            misconception_count = self.repository.get_misconception_recurrence(
                student_uuid, current_node.concept_key, eval_score.diagnosed_misconception
            ) + 1

        # 5. Resolver bifurcación y siguiente paso en el grafo DAG
        decision = GraphTraversalService.resolve_next_step(
            bundle=bundle,
            current_node_id=node_id,
            student_uuid=student_uuid,
            updated_mastery=new_mastery,
            diagnosed_misconception=eval_score.diagnosed_misconception,
            attempts_count=attempts_count,
            misconception_count=misconception_count,
            remediation_mgr=self.remediation_mgr,
            is_correct=eval_score.is_correct,
            hints_used=hints_used
        )

        is_remediation_triggered = (decision.transition_type == TransitionType.REMEDIATION_INJECTED)

        # 6. Persistir transaccionalmente en SQLite con patrón Transactional Outbox
        attempt = TaskAttempt(
            attempt_id=str(uuid.uuid4()),
            session_id=session_id,
            student_uuid=student_uuid,
            node_id=node_id,
            artifact_id=artifact_id,
            concept_key=current_node.concept_key,
            raw_score=eval_score.raw_score,
            hints_used=hints_used,
            time_spent_seconds=time_spent_seconds,
            selected_option_id=selected_option_id,
            diagnosed_misconception=eval_score.diagnosed_misconception,
            created_at=datetime.now(timezone.utc).isoformat()
        )
        self.repository.record_attempt_and_update_state(
            attempt=attempt,
            new_mastery=new_mastery,
            is_remediation_triggered=is_remediation_triggered
        )

        # 7. Retroalimentación: el modelo de decisión elige categoría y modalidad
        #    (plantilla determinista o reformulación inteligente por la jerarquía EDGE -> BACK -> NUBE).
        template_vars = {
            "student_error": eval_score.pedagogical_explanation if not eval_score.is_correct else "acierto",
            "rule": f"en {current_node.title}, el concepto clave es {current_node.concept_key}",
            "guiding_question": "los pasos de resolución aplicados",
            "concept": current_node.concept_key
        }
        feedback_ctx = FeedbackContext(
            is_correct=eval_score.is_correct,
            mastery=new_mastery,
            attempt_number=attempts_count,
            hints_used=hints_used,
            diagnosed_misconception=eval_score.diagnosed_misconception,
            misconception_recurrence=misconception_count,
            time_spent_seconds=time_spent_seconds,
            recommended_category=FeedbackCategory(decision.recommended_template_category),
        )
        outcome = self.feedback_service.provide_feedback(
            ctx=feedback_ctx,
            templates=artifact.content_payload.static_templates,
            variables=template_vars,
        )
        fb_result = outcome.result

        return AdaptationResult(
            is_correct=eval_score.is_correct,
            raw_score=eval_score.raw_score,
            updated_mastery=new_mastery,
            transition_type=decision.transition_type,
            next_node_id=decision.next_node_id,
            remediation_depth=decision.remediation_depth,
            diagnosed_misconception=eval_score.diagnosed_misconception,
            feedback_text=fb_result.text,
            feedback_source=fb_result.source,
            feedback_latency_ms=fb_result.latency_ms,
            feedback_mode=outcome.decision.mode.value,
            feedback_tier=fb_result.tier.value if fb_result.tier else None
        )
