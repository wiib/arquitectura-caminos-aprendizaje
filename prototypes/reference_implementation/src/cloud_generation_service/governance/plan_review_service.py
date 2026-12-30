"""
Gobernanza del plan estructural: edición, revisión y transiciones antes de materializar.

La estructura se revisa y aprueba sin generar artefactos. Solo un plan en ``PLAN_APPROVED``
podrá iniciar la materialización por nodo (fase 2); este servicio no empaqueta ni crea bundles.
"""

from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.shared.models import PathSkeleton, PlanStatus, ReviewAction, ReviewRecord
from ..validation.skeleton_validator import SkeletonValidator
from .access import AccessDeniedError, assert_owner_or_reviewer
from .plan_repository import PlanDraft, PlanDraftRepository, PlanNotFoundError

_EDITABLE = {PlanStatus.PENDING_PLAN_REVIEW, PlanStatus.CHANGES_REQUESTED}
_COMMENT_REQUIRED = {ReviewAction.REQUEST_CHANGES, ReviewAction.REJECT}


class InvalidPlanTransitionError(Exception):
    """La acción no es válida para el estado actual del plan."""


class PlanValidationError(Exception):
    """El esqueleto no cumple las reglas estructurales."""

    def __init__(self, errors: Sequence[str]):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors) or "El plan no cumple las reglas estructurales.")


class PlanApprovalBlockedError(Exception):
    """La aprobación encontró errores estructurales que deben corregirse."""

    def __init__(self, reasons: Sequence[str]):
        self.reasons = list(reasons)
        super().__init__("; ".join(self.reasons) or "La aprobación del plan está bloqueada.")


def assert_plan_access(plan: PlanDraft, user_id: str) -> None:
    assert_owner_or_reviewer(
        plan.owner_id,
        plan.assigned_reviewer_ids,
        user_id,
        resource_label="plan",
    )


class PlanReviewService:
    def __init__(
        self,
        repository: Optional[PlanDraftRepository] = None,
        validator: Optional[SkeletonValidator] = None,
    ):
        self.repo = repository or PlanDraftRepository()
        self.validator = validator or SkeletonValidator()

    # ------------------------------------------------------------------ creación y consulta
    def create_plan_draft(
        self,
        owner_id: str,
        plan: PathSkeleton,
        generation_request: Dict[str, Any],
        generation_metrics: Dict[str, Any],
        reference_material_ids: Optional[List[str]] = None,
        assigned_reviewer_ids: Optional[List[str]] = None,
    ) -> PlanDraft:
        errors, _ = self._validate_plan(plan, generation_request, strict=True)
        if errors:
            raise PlanValidationError(errors)

        draft = PlanDraft(
            plan_id=plan.plan_id,
            owner_id=owner_id,
            assigned_reviewer_ids=self._unique(assigned_reviewer_ids or []),
            plan=plan,
            generation_request=dict(generation_request),
            generation_metrics=dict(generation_metrics),
            reference_material_ids=list(reference_material_ids or []),
        )
        return self.repo.save(draft, reason="creación del plan")

    def get(self, plan_id: str) -> PlanDraft:
        return self.repo.get(plan_id)

    def list(self, status: Optional[PlanStatus] = None) -> List[PlanDraft]:
        return self.repo.list(status)

    def list_visible(self, user_id: str, status: Optional[PlanStatus] = None) -> List[PlanDraft]:
        return [
            plan
            for plan in self.repo.list(status)
            if plan.owner_id == user_id or user_id in plan.assigned_reviewer_ids
        ]

    def list_versions(self, plan_id: str) -> List[Dict[str, Any]]:
        return self.repo.list_versions(plan_id)

    def get_version(self, plan_id: str, revision: int) -> Dict[str, Any]:
        return self.repo.get_version(plan_id, revision)

    # ------------------------------------------------------------------ edición estructural
    def edit_plan(self, plan_id: str, editor_id: str, edited_plan: PathSkeleton) -> PlanDraft:
        draft = self.repo.get(plan_id)
        assert_plan_access(draft, editor_id)
        if draft.status not in _EDITABLE:
            raise InvalidPlanTransitionError(
                f"Un plan en estado {draft.status.value} no admite edición estructural."
            )

        edited_plan = edited_plan.model_copy(deep=True)
        # La metadata curricular es el anclaje aprobado de la solicitud original: una edición
        # estructural puede cambiar nodos y aristas, pero no el objetivo, el área ni el nivel.
        original = draft.plan.curriculum_metadata
        edited_plan.curriculum_metadata.subject = original.subject
        edited_plan.curriculum_metadata.target_level = original.target_level
        edited_plan.curriculum_metadata.learning_objective = original.learning_objective
        edited_plan.curriculum_metadata.bloom_target = original.bloom_target
        edited_plan.curriculum_metadata.rag_source_references = list(original.rag_source_references)

        errors, warnings = self._validate_plan(edited_plan, draft.generation_request, strict=False)
        if errors:
            raise PlanValidationError(errors)

        # El servidor conserva la identidad y versiona la edición; el cliente no la impone.
        edited_plan.plan_id = draft.plan_id
        edited_plan.version = draft.plan.version + 1
        draft.plan = edited_plan
        draft.status = PlanStatus.PENDING_PLAN_REVIEW
        self._sync_request_metadata(draft)
        metrics = dict(draft.generation_metrics)
        if warnings:
            metrics["last_edit_warnings"] = list(warnings)
        else:
            metrics.pop("last_edit_warnings", None)
        draft.generation_metrics = metrics
        return self.repo.save(draft, reason="edición del plan")

    # ------------------------------------------------------------------ revisión
    def review(
        self,
        plan_id: str,
        reviewer_id: str,
        action: ReviewAction,
        comment: Optional[str] = None,
    ) -> PlanDraft:
        draft = self.repo.get(plan_id)
        assert_plan_access(draft, reviewer_id)

        if action == ReviewAction.REQUEST_REGENERATION:
            raise InvalidPlanTransitionError(
                "La regeneración de contenido no aplica a un plan estructural; edite el esqueleto o "
                "solicite cambios."
            )
        if action in _COMMENT_REQUIRED and not (comment and comment.strip()):
            raise ValueError("Esta decisión requiere un comentario con las instrucciones o el motivo.")

        if action == ReviewAction.APPROVE:
            if draft.status != PlanStatus.PENDING_PLAN_REVIEW:
                raise InvalidPlanTransitionError(
                    "Solo se puede aprobar un plan en PENDING_PLAN_REVIEW."
                )
            blockers = self._approval_blockers(draft)
            if blockers:
                raise PlanApprovalBlockedError(blockers)
            draft.status = PlanStatus.PLAN_APPROVED
        elif action == ReviewAction.REQUEST_CHANGES:
            if draft.status not in {
                PlanStatus.PENDING_PLAN_REVIEW,
                PlanStatus.PLAN_APPROVED,
                PlanStatus.MATERIALIZATION_FAILED,
            }:
                raise InvalidPlanTransitionError(
                    f"Un plan en estado {draft.status.value} no admite una solicitud de cambios."
                )
            if draft.status == PlanStatus.PLAN_APPROVED and draft.materialization_job_id is not None:
                raise InvalidPlanTransitionError(
                    "El plan ya tiene un trabajo de materialización iniciado; no admite cambios."
                )
            if draft.status == PlanStatus.MATERIALIZATION_FAILED:
                # Un cambio posterior reabre la planificación: el trabajo fallido ya no bloquea
                # la siguiente materialización tras editar y aprobar el esqueleto.
                draft.materialization_job_id = None
                draft.generation_metrics = {
                    key: value
                    for key, value in draft.generation_metrics.items()
                    if key != "materialization_error"
                }
            draft.status = PlanStatus.CHANGES_REQUESTED
        elif action == ReviewAction.REJECT:
            if draft.status not in {
                PlanStatus.PENDING_PLAN_REVIEW,
                PlanStatus.CHANGES_REQUESTED,
            }:
                raise InvalidPlanTransitionError(
                    f"Un plan en estado {draft.status.value} no admite rechazo."
                )
            draft.status = PlanStatus.REJECTED
        else:
            raise InvalidPlanTransitionError(f"Acción de revisión no soportada: {action.value}.")

        record = ReviewRecord(
            reviewer_id=reviewer_id,
            action=action,
            comment=comment,
        )
        draft.review_history.append(record)
        return self.repo.save(draft, reason=f"decisión {action.value}")

    def _approval_blockers(self, draft: PlanDraft) -> List[str]:
        """Revalida la estructura; no comprueba multimedia porque aún no existe contenido."""
        errors, _ = self._validate_plan(draft.plan, draft.generation_request, strict=False)
        return errors

    # ------------------------------------------------------------------ materialización (fase 2)
    def mark_materializing(self, plan_id: str, job_id: str) -> PlanDraft:
        draft = self.repo.get(plan_id)
        if draft.status not in {PlanStatus.PLAN_APPROVED, PlanStatus.MATERIALIZATION_FAILED}:
            raise InvalidPlanTransitionError(
                "Solo un plan aprobado o con materialización fallida puede iniciar la materialización."
            )
        if draft.status == PlanStatus.PLAN_APPROVED and draft.materialization_job_id is not None:
            raise InvalidPlanTransitionError("El plan ya tiene un trabajo de materialización registrado.")
        draft.status = PlanStatus.MATERIALIZING
        draft.materialization_job_id = job_id
        draft.generation_metrics = {
            key: value
            for key, value in draft.generation_metrics.items()
            if key != "materialization_error"
        }
        return self.repo.save(draft, reason="inicio de materialización")

    def mark_materialized(self, plan_id: str, draft_id: str) -> PlanDraft:
        draft = self.repo.get(plan_id)
        if draft.status != PlanStatus.MATERIALIZING:
            raise InvalidPlanTransitionError("El plan no está en materialización.")
        draft.status = PlanStatus.MATERIALIZED
        draft.materialized_draft_id = draft_id
        return self.repo.save(draft, reason="materialización completada")

    def mark_materialization_failed(self, plan_id: str, error: str) -> PlanDraft:
        draft = self.repo.get(plan_id)
        if draft.status != PlanStatus.MATERIALIZING:
            raise InvalidPlanTransitionError("El plan no está en materialización.")
        draft.status = PlanStatus.MATERIALIZATION_FAILED
        draft.generation_metrics = {**draft.generation_metrics, "materialization_error": error}
        return self.repo.save(draft, reason="materialización fallida")

    # ------------------------------------------------------------------ utilidades
    def _validate_plan(
        self,
        plan: PathSkeleton,
        generation_request: Dict[str, Any],
        *,
        strict: bool,
    ) -> Tuple[List[str], List[str]]:
        requested = generation_request.get("requested_artifact_types") or []
        bloom_target = generation_request.get("bloom_target") or plan.curriculum_metadata.bloom_target
        is_valid, _, errors, warnings = self.validator.validate(
            plan,
            mode="canonical",
            strict=strict,
            bloom_target=bloom_target,
            requested_artifact_types=requested,
        )
        return errors, warnings

    @staticmethod
    def _sync_request_metadata(draft: PlanDraft) -> None:
        metadata = draft.plan.curriculum_metadata
        draft.generation_request = {
            **draft.generation_request,
            "subject": metadata.subject.value,
            "grade_level": metadata.target_level.value,
            "target_level": metadata.target_level.value,
            "learning_objective": metadata.learning_objective,
            "bloom_target": metadata.bloom_target.value,
        }

    @staticmethod
    def _unique(values: Sequence[str]) -> List[str]:
        result: List[str] = []
        for value in values:
            if value and value not in result:
                result.append(value)
        return result
