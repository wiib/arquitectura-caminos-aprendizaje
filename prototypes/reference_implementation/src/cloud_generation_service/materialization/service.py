"""
Servicio de materialización por nodo con ejecución secuencial y reanudación.

El plan aprobado es la única fuente de estructura. El servicio materializa nodos en orden
topológico, persiste el progreso tras cada nodo y, si falla, conserva los nodos exitosos para
reintentar solo los pendientes o fallidos.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import logging
import threading

from src.shared.models import EducationalArtifact, PathSkeleton, PlanStatus
from ..continuity import build_continuity_state
from ..governance import (
    InvalidPlanTransitionError,
    MaterialStore,
    PlanDraft,
    PlanReviewService,
    ReviewService,
)
from ..graph_utils import topological_sort
from ..llm.node_prompt import build_node_messages
from ..llm.tiered_generation import TieredGenerationService
from ..rag.material_retriever import MaterialRetriever
from ..config import settings
from .assembly import assemble_bundle, create_materialized_draft
from .job_models import (
    MaterializationJob,
    MaterializationJobStatus,
    MaterializationTotals,
    NodeJobState,
    NodeJobStatus,
)
from .job_repository import MaterializationJobNotFoundError, MaterializationJobRepository

logger = logging.getLogger(__name__)


class MaterializationConflictError(Exception):
    """Ya existe un trabajo activo o el trabajo no admite la operación solicitada."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MaterializationService:
    """
    Orquesta el trabajo de materialización desde un plan en ``PLAN_APPROVED``.

    ``start`` crea el trabajo y marca el plan como ``MATERIALIZING``. ``run`` ejecuta los nodos
    pendientes; la API puede lanzarlo en segundo plano y el portal consulta el estado. ``start``
    y ``resume`` se serializan con un lock global (la comprobación de trabajo activo es corta),
    mientras que ``run`` usa un lock por plan: dos planes distintos pueden materializarse en
    paralelo sin que uno bloquee al otro, pero un plan nunca ejecuta dos trabajos a la vez.
    """

    def __init__(
        self,
        *,
        plan_service: PlanReviewService,
        review_service: ReviewService,
        generator: TieredGenerationService,
        job_repository: Optional[MaterializationJobRepository] = None,
        retriever: Optional[Any] = None,
        materials: Optional[MaterialStore] = None,
        material_retriever: Optional[MaterialRetriever] = None,
        max_retries: Optional[int] = None,
        max_parallel_nodes: int = 1,
    ):
        if max_parallel_nodes != 1:
            raise ValueError("La materialización secuencial de la fase 2 exige max_parallel_nodes = 1.")
        self.plan_service = plan_service
        self.review_service = review_service
        self.generator = generator
        self.jobs = job_repository or MaterializationJobRepository()
        self.retriever = retriever
        self.materials = materials
        self.material_retriever = material_retriever or (
            MaterialRetriever(materials) if materials is not None else None
        )
        self.max_retries = max_retries or settings.max_regeneration_retries
        self.max_parallel_nodes = max_parallel_nodes
        self._lock = threading.RLock()
        self._run_locks: Dict[str, threading.RLock] = {}
        self._run_locks_guard = threading.Lock()

    def _run_lock(self, plan_id: str) -> threading.RLock:
        """Lock por plan: materializaciones de planes distintos no se bloquean entre sí."""
        with self._run_locks_guard:
            return self._run_locks.setdefault(plan_id, threading.RLock())

    # ------------------------------------------------------------------ inicio y consulta
    def start(self, plan_id: str, model_preference: Optional[str] = None) -> MaterializationJob:
        """Crea un trabajo nuevo solo si el plan está aprobado y no hay otro activo."""
        with self._lock:
            plan_draft = self.plan_service.get(plan_id)
            if plan_draft.status != PlanStatus.PLAN_APPROVED:
                raise InvalidPlanTransitionError(
                    f"Solo un plan en PLAN_APPROVED puede materializarse; estado actual: "
                    f"{plan_draft.status.value}."
                )
            if plan_draft.materialization_job_id:
                raise MaterializationConflictError(
                    "El plan ya tiene un trabajo de materialización registrado."
                )
            active = [
                job
                for job in self.jobs.list_for_plan(plan_id)
                if job.status in {MaterializationJobStatus.QUEUED, MaterializationJobStatus.RUNNING}
            ]
            if active:
                raise MaterializationConflictError(
                    "Ya existe un trabajo de materialización activo para este plan."
                )

            order = topological_sort(
                [node.node_id for node in plan_draft.plan.nodes],
                plan_draft.plan.edges,
            )
            job = MaterializationJob(
                plan_id=plan_id,
                plan_version=plan_draft.plan.version,
                order=order,
                nodes={node_id: NodeJobState(node_id=node_id) for node_id in order},
                model_preference=(
                    model_preference or plan_draft.generation_request.get("model_preference")
                ),
                max_parallel_nodes=self.max_parallel_nodes,
            )
            self._save_job(job)
            try:
                self.plan_service.mark_materializing(plan_id, job.job_id)
            except Exception:
                self.jobs.delete(plan_id, job.job_id)
                raise
            return job

    def resume(
        self,
        plan_id: str,
        model_preference: Optional[str] = None,
    ) -> MaterializationJob:
        """Reabre un trabajo fallido; los nodos exitosos se conservan y no se repiten."""
        with self._lock:
            plan_draft = self.plan_service.get(plan_id)
            if plan_draft.status != PlanStatus.MATERIALIZATION_FAILED:
                raise InvalidPlanTransitionError(
                    "Solo un plan con materialización fallida puede reanudarse; estado actual: "
                    f"{plan_draft.status.value}."
                )
            if not plan_draft.materialization_job_id:
                raise MaterializationJobNotFoundError(plan_id)
            job = self.jobs.get(plan_id, plan_draft.materialization_job_id)
            if job.status == MaterializationJobStatus.COMPLETED:
                raise MaterializationConflictError("El trabajo ya está completado.")
            if job.status not in {
                MaterializationJobStatus.PARTIAL,
                MaterializationJobStatus.FAILED,
            }:
                raise MaterializationConflictError(
                    f"No se puede reanudar un trabajo en estado {job.status.value}."
                )

            self.plan_service.mark_materializing(plan_id, job.job_id)
            job.status = MaterializationJobStatus.QUEUED
            job.error = None
            job.bundle_id = None
            job.draft_id = None
            if model_preference:
                job.model_preference = model_preference
            self._save_job(job)
            return job

    def get_current(self, plan_id: str) -> MaterializationJob:
        plan_draft = self.plan_service.get(plan_id)
        if not plan_draft.materialization_job_id:
            raise MaterializationJobNotFoundError(plan_id)
        return self.jobs.get(plan_id, plan_draft.materialization_job_id)

    def get_job(self, plan_id: str, job_id: str) -> MaterializationJob:
        return self.jobs.get(plan_id, job_id)

    # ------------------------------------------------------------------ ejecución
    def run(self, plan_id: str, job_id: str) -> MaterializationJob:
        """
        Ejecuta el trabajo de forma secuencial hasta completarlo o fallar.

        El estado se persiste después de cada nodo. Ante un fallo se detiene el recorrido
        (fail-fast), conserva los artefactos exitosos y deja el plan en
        ``MATERIALIZATION_FAILED`` para una reanudación posterior.
        """
        with self._run_lock(plan_id):
            job = self.jobs.get(plan_id, job_id)
            if job.status == MaterializationJobStatus.COMPLETED:
                return job
            if job.status != MaterializationJobStatus.QUEUED:
                raise MaterializationConflictError(
                    f"El trabajo está en estado {job.status.value}; no se puede ejecutar."
                )
            plan_draft = self.plan_service.get(plan_id)
            if plan_draft.status != PlanStatus.MATERIALIZING:
                raise InvalidPlanTransitionError(
                    f"El plan no está en MATERIALIZING; estado actual: {plan_draft.status.value}."
                )

            job.status = MaterializationJobStatus.RUNNING
            job.error = None
            self._save_job(job)
            contents: Dict[str, List[EducationalArtifact]] = {}

            for node_id in job.order:
                state = job.nodes[node_id]
                if state.status == NodeJobStatus.SUCCEEDED and state.artifacts:
                    contents[node_id] = list(state.artifacts)
                    continue

                state.status = NodeJobStatus.RUNNING
                state.attempts += 1
                state.error = None
                state.metrics = {}
                state.started_at = _utcnow()
                state.finished_at = None
                self._save_job(job)
                idempotency_key = f"{plan_id}:{node_id}:{state.attempts}"

                try:
                    artifacts, metrics = self._generate_node(
                        plan_draft,
                        node_id,
                        contents,
                        model_preference=job.model_preference,
                    )
                    state.status = NodeJobStatus.SUCCEEDED
                    state.artifacts = list(artifacts)
                    state.metrics = {
                        **metrics,
                        "attempt": state.attempts,
                        "idempotency_key": idempotency_key,
                    }
                    state.finished_at = _utcnow()
                    contents[node_id] = list(artifacts)
                    self._save_job(job)
                except Exception as exc:  # el trabajo debe registrar cualquier fallo del nodo
                    state.status = NodeJobStatus.FAILED
                    state.error = str(exc) or exc.__class__.__name__
                    state.metrics = {
                        "attempt": state.attempts,
                        "idempotency_key": idempotency_key,
                    }
                    state.finished_at = _utcnow()
                    completed = any(
                        item.status == NodeJobStatus.SUCCEEDED for item in job.nodes.values()
                    )
                    job.status = (
                        MaterializationJobStatus.PARTIAL
                        if completed
                        else MaterializationJobStatus.FAILED
                    )
                    job.error = f"Nodo '{node_id}': {state.error}"
                    self._save_job(job)
                    self._mark_plan_failed(plan_id, job.error)
                    logger.warning("Materialización %s falló en %s: %s", job.job_id, node_id, state.error)
                    return job

            try:
                bundle = assemble_bundle(plan_draft.plan, contents)
                draft = create_materialized_draft(
                    plan_draft,
                    contents,
                    review_service=self.review_service,
                    job_id=job.job_id,
                    node_metrics={node_id: state.metrics for node_id, state in job.nodes.items()},
                    totals=job.totals.model_dump(),
                    bundle=bundle,
                )
            except Exception as exc:
                job.status = MaterializationJobStatus.FAILED
                job.error = f"Ensamblado del bundle: {str(exc) or exc.__class__.__name__}"
                self._save_job(job)
                self._mark_plan_failed(plan_id, job.error)
                logger.exception("Materialización %s falló al ensamblar el bundle", job.job_id)
                return job

            job.bundle_id = bundle.bundle_id
            job.draft_id = draft.draft_id
            job.status = MaterializationJobStatus.COMPLETED
            job.error = None
            self._save_job(job)
            self.plan_service.mark_materialized(plan_id, draft.draft_id)
            return job

    # ------------------------------------------------------------------ métricas del trabajo
    def _save_job(self, job: MaterializationJob) -> MaterializationJob:
        """Recalcula los totales y persiste el trabajo; el portal ve el avance agregado."""
        job.totals = self._compute_totals(job)
        return self.jobs.save(job)

    @staticmethod
    def _compute_totals(job: MaterializationJob) -> MaterializationTotals:
        """
        Agrega el costo y la latencia de los nodos.

        Solo cuenta las métricas que los nodos ya produjeron; un nodo pendiente o fallido no
        inventa consumo. Los nombres aceptan tanto el contrato del bucle de reparación
        (``total_tokens_consumed``) como las métricas directas del cliente (``total_tokens``).
        """
        totals = MaterializationTotals()
        for state in job.nodes.values():
            totals.attempts += state.attempts
            if state.status == NodeJobStatus.SUCCEEDED:
                totals.nodes_completed += 1
            elif state.status == NodeJobStatus.FAILED:
                totals.nodes_failed += 1
            else:
                totals.nodes_pending += 1

            metrics = state.metrics or {}
            totals.prompt_tokens += int(metrics.get("prompt_tokens", 0) or 0)
            totals.completion_tokens += int(metrics.get("completion_tokens", 0) or 0)
            totals.reasoning_tokens += int(metrics.get("reasoning_tokens", 0) or 0)
            totals.text_completion_tokens += int(metrics.get("text_completion_tokens", 0) or 0)
            totals.total_tokens += int(
                metrics.get("total_tokens_consumed", metrics.get("total_tokens", 0)) or 0
            )
            totals.total_generation_time_ms += int(
                metrics.get(
                    "total_generation_time_ms", metrics.get("generation_time_ms", 0)
                )
                or 0
            )
            totals.estimated_cost_usd += float(metrics.get("estimated_cost_usd", 0) or 0)
            totals.cache_hit_tokens += int(metrics.get("cache_hit_tokens", 0) or 0)
            totals.cache_miss_tokens += int(metrics.get("cache_miss_tokens", 0) or 0)
        totals.estimated_cost_usd = round(totals.estimated_cost_usd, 6)
        return totals

    # ------------------------------------------------------------------ generación de un nodo
    def _generate_node(
        self,
        plan_draft: PlanDraft,
        node_id: str,
        completed: Dict[str, List[EducationalArtifact]],
        *,
        model_preference: Optional[str],
    ) -> Tuple[List[EducationalArtifact], Dict[str, Any]]:
        node = next((item for item in plan_draft.plan.nodes if item.node_id == node_id), None)
        if node is None:
            raise ValueError(f"El nodo '{node_id}' no pertenece al plan.")

        query = (
            f"{node.title}. {node.concept_key}. "
            f"{plan_draft.plan.curriculum_metadata.learning_objective}"
        )
        rag_context = (
            self.retriever.retrieve_context(
                query,
                top_k=2,
                subject=plan_draft.plan.curriculum_metadata.subject.value,
                grade_level=plan_draft.plan.curriculum_metadata.target_level.value,
            )
            if self.retriever is not None
            else {"retrieved_fragments": []}
        )
        teacher_reference = (
            self.material_retriever.retrieve_text(
                plan_draft.reference_material_ids,
                query,
                requester_id=plan_draft.owner_id,
                subject=plan_draft.plan.curriculum_metadata.subject.value,
                grade_level=plan_draft.plan.curriculum_metadata.target_level.value,
            )
            if self.material_retriever is not None
            else ""
        )

        continuity = build_continuity_state(plan_draft.plan, node_id, completed)
        messages = build_node_messages(
            plan_draft.plan,
            node_id,
            rag_context,
            completed_artifacts=completed,
            teacher_reference_text=teacher_reference,
            continuity=continuity,
            rich_content_enabled=settings.rich_content_enabled,
            prompt_version=settings.node_prompt_version,
        )
        payload, metrics = self.generator.generate_node_artifacts(
            messages,
            plan=plan_draft.plan,
            node_id=node_id,
            model_preference=model_preference,
            max_retries=self.max_retries,
            prompt_version=settings.node_prompt_version,
        )
        return list(payload.artifacts), {
            **metrics,
            "continuity": continuity.as_metrics(),
        }

    def _mark_plan_failed(self, plan_id: str, error: str) -> None:
        try:
            self.plan_service.mark_materialization_failed(plan_id, error)
        except Exception:
            logger.exception("No se pudo marcar el plan %s como fallido", plan_id)
