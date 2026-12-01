"""
Pruebas de gobernanza del plan estructural: creación, edición versionada, revisión,
aprobación y transiciones de materialización, con persistencia en un directorio temporal.
"""

from copy import deepcopy

import pytest

from src.cloud_generation_service.governance import (
    AccessDeniedError,
    InvalidPlanTransitionError,
    PlanApprovalBlockedError,
    PlanDraftRepository,
    PlanNotFoundError,
    PlanReviewService,
    PlanValidationError,
    assert_plan_access,
)
from src.shared.models import ArtifactType, BloomLevel, EdgeType, LearningEdge, PlanStatus, ReviewAction


REQUEST = {
    "subject": "MATHEMATICS",
    "grade_level": "EGB_SUPERIOR_9NO",
    "learning_objective": "Resolver ecuaciones lineales aplicando propiedades de la igualdad.",
    "bloom_target": BloomLevel.APPLY.value,
    "requested_artifact_types": [artifact.value for artifact in ArtifactType],
}


@pytest.fixture
def service(tmp_path):
    return PlanReviewService(repository=PlanDraftRepository(base_dir=tmp_path / "plans"))


@pytest.fixture
def plan(service, sample_skeleton):
    return service.create_plan_draft(
        owner_id="teacher-1",
        plan=sample_skeleton,
        generation_request=deepcopy(REQUEST),
        generation_metrics={"regeneration_attempts": 1},
        reference_material_ids=["mat-1"],
        assigned_reviewer_ids=["reviewer-1"],
    )


def test_create_plan_starts_pending_with_snapshot(service, sample_skeleton):
    draft = service.create_plan_draft(
        owner_id="teacher-1",
        plan=sample_skeleton,
        generation_request=deepcopy(REQUEST),
        generation_metrics={"regeneration_attempts": 1},
        reference_material_ids=["mat-1"],
        assigned_reviewer_ids=["reviewer-1", "reviewer-1"],
    )

    assert draft.status == PlanStatus.PENDING_PLAN_REVIEW
    assert draft.revision == 1
    assert draft.assigned_reviewer_ids == ["reviewer-1"]
    assert draft.reference_material_ids == ["mat-1"]
    assert service.list_versions(draft.plan_id)[0]["reason"] == "creación del plan"


def test_list_visible_only_returns_owner_or_reviewer_plans(service, plan):
    assert [item.plan_id for item in service.list_visible("teacher-1")] == [plan.plan_id]
    assert [item.plan_id for item in service.list_visible("reviewer-1")] == [plan.plan_id]
    assert service.list_visible("stranger") == []
    assert [item.plan_id for item in service.list_visible("teacher-1", PlanStatus.PENDING_PLAN_REVIEW)] == [
        plan.plan_id
    ]


def test_edit_increments_version_and_returns_to_pending(service, plan, sample_skeleton):
    edited = sample_skeleton.model_copy(deep=True)
    edited.version = 99
    edited.plan_id = "00000000-0000-0000-0000-000000000000"
    edited.curriculum_metadata.title = "Ecuaciones lineales: versión del docente"
    edited.curriculum_metadata.bloom_target = BloomLevel.CREATE

    result = service.edit_plan(plan.plan_id, "teacher-1", edited)

    assert result.plan.plan_id == plan.plan_id
    assert result.plan.version == 2
    assert result.plan.curriculum_metadata.title == "Ecuaciones lineales: versión del docente"
    assert result.plan.curriculum_metadata.bloom_target == BloomLevel.APPLY
    assert result.status == PlanStatus.PENDING_PLAN_REVIEW
    assert result.revision == 2
    assert result.generation_request["bloom_target"] == "APPLY"


def test_reviewer_can_edit_but_stranger_cannot(service, plan, sample_skeleton):
    edited = sample_skeleton.model_copy(deep=True)
    result = service.edit_plan(plan.plan_id, "reviewer-1", edited)
    assert result.plan.version == 2

    with pytest.raises(AccessDeniedError):
        service.edit_plan(plan.plan_id, "stranger", edited)


def test_edit_rejects_invalid_structure_and_keeps_current_plan(service, plan):
    edited = plan.plan.model_copy(deep=True)
    edited.edges.append(
        LearningEdge(
            source_node_id="node_04",
            target_node_id="node_01",
            edge_type=EdgeType.PREREQUISITE,
        )
    )
    with pytest.raises(PlanValidationError) as exc:
        service.edit_plan(plan.plan_id, "teacher-1", edited)
    assert any("ciclo" in error for error in exc.value.errors)
    assert service.get(plan.plan_id).plan.version == 1


def test_request_changes_requires_comment(service, plan):
    with pytest.raises(ValueError):
        service.review(plan.plan_id, "teacher-1", ReviewAction.REQUEST_CHANGES)
    with pytest.raises(ValueError):
        service.review(plan.plan_id, "teacher-1", ReviewAction.REJECT, "   ")


def test_request_changes_edit_and_approve(service, plan, sample_skeleton):
    changed = service.review(
        plan.plan_id,
        "reviewer-1",
        ReviewAction.REQUEST_CHANGES,
        "Ajuste el nodo de refuerzo.",
    )
    assert changed.status == PlanStatus.CHANGES_REQUESTED
    assert changed.review_history[-1].comment == "Ajuste el nodo de refuerzo."

    edited = sample_skeleton.model_copy(deep=True)
    edited.nodes[2].title = "Refuerzo ajustado"
    pending = service.edit_plan(plan.plan_id, "teacher-1", edited)
    assert pending.status == PlanStatus.PENDING_PLAN_REVIEW
    assert pending.review_history[-1].action == ReviewAction.REQUEST_CHANGES

    approved = service.review(plan.plan_id, "teacher-1", ReviewAction.APPROVE)
    assert approved.status == PlanStatus.PLAN_APPROVED
    assert approved.review_history[-1].action == ReviewAction.APPROVE


def test_approval_from_changes_requested_is_invalid(service, plan):
    service.review(plan.plan_id, "teacher-1", ReviewAction.REQUEST_CHANGES, "Cambie algo.")
    with pytest.raises(InvalidPlanTransitionError):
        service.review(plan.plan_id, "teacher-1", ReviewAction.APPROVE)


def test_reject_is_terminal(service, plan):
    rejected = service.review(plan.plan_id, "teacher-1", ReviewAction.REJECT, "No cumple el objetivo.")
    assert rejected.status == PlanStatus.REJECTED

    with pytest.raises(InvalidPlanTransitionError):
        service.review(plan.plan_id, "teacher-1", ReviewAction.APPROVE)
    with pytest.raises(InvalidPlanTransitionError):
        service.edit_plan(plan.plan_id, "teacher-1", plan.plan)


def test_regeneration_action_is_invalid_for_plan(service, plan):
    with pytest.raises(InvalidPlanTransitionError):
        service.review(plan.plan_id, "teacher-1", ReviewAction.REQUEST_REGENERATION, "Regenere.")


def test_approval_is_blocked_by_structural_errors(service, plan):
    stored = service.repo.get(plan.plan_id)
    stored.plan.edges.append(
        LearningEdge(
            source_node_id="node_04",
            target_node_id="node_01",
            edge_type=EdgeType.PREREQUISITE,
        )
    )
    service.repo.save(stored)

    with pytest.raises(PlanApprovalBlockedError) as exc:
        service.review(plan.plan_id, "teacher-1", ReviewAction.APPROVE)
    assert any("ciclo" in reason for reason in exc.value.reasons)


def test_approved_plan_accepts_changes_only_before_materialization(service, plan):
    service.review(plan.plan_id, "teacher-1", ReviewAction.APPROVE)

    changed = service.review(
        plan.plan_id,
        "teacher-1",
        ReviewAction.REQUEST_CHANGES,
        "Ajuste previo a materializar.",
    )
    assert changed.status == PlanStatus.CHANGES_REQUESTED


def test_materialization_transitions_and_failure_recovery(service, plan):
    service.review(plan.plan_id, "teacher-1", ReviewAction.APPROVE)
    materializing = service.mark_materializing(plan.plan_id, "job-1")
    assert materializing.status == PlanStatus.MATERIALIZING
    assert materializing.materialization_job_id == "job-1"

    with pytest.raises(InvalidPlanTransitionError):
        service.mark_materializing(plan.plan_id, "job-2")

    failed = service.mark_materialization_failed(plan.plan_id, "timeout del nodo 3")
    assert failed.status == PlanStatus.MATERIALIZATION_FAILED
    assert failed.generation_metrics["materialization_error"] == "timeout del nodo 3"

    with pytest.raises(InvalidPlanTransitionError):
        service.review(plan.plan_id, "teacher-1", ReviewAction.REJECT, "No aplica en esta fase.")

    retry = service.mark_materializing(plan.plan_id, "job-2")
    assert retry.status == PlanStatus.MATERIALIZING
    assert retry.materialization_job_id == "job-2"
    assert "materialization_error" not in retry.generation_metrics
    service.mark_materialization_failed(plan.plan_id, "segundo timeout")

    changed = service.review(
        plan.plan_id,
        "teacher-1",
        ReviewAction.REQUEST_CHANGES,
        "Corrija el nodo que falló.",
    )
    assert changed.status == PlanStatus.CHANGES_REQUESTED
    assert changed.materialization_job_id is None
    assert "materialization_error" not in changed.generation_metrics

    edited = changed.plan.model_copy(deep=True)
    edited.nodes[0].title = "Nodo inicial corregido"
    pending = service.edit_plan(plan.plan_id, "teacher-1", edited)
    assert pending.status == PlanStatus.PENDING_PLAN_REVIEW
    service.review(plan.plan_id, "teacher-1", ReviewAction.APPROVE)
    restarted = service.mark_materializing(plan.plan_id, "job-3")
    assert restarted.status == PlanStatus.MATERIALIZING
    assert restarted.materialization_job_id == "job-3"


def test_materialized_plan_is_terminal(service, plan):
    service.review(plan.plan_id, "teacher-1", ReviewAction.APPROVE)
    service.mark_materializing(plan.plan_id, "job-1")
    materialized = service.mark_materialized(plan.plan_id, "draft-1")
    assert materialized.status == PlanStatus.MATERIALIZED
    assert materialized.materialized_draft_id == "draft-1"

    with pytest.raises(InvalidPlanTransitionError):
        service.review(plan.plan_id, "teacher-1", ReviewAction.REQUEST_CHANGES, "Tarde.")


def test_invalid_generation_request_is_rejected(service, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.nodes[1].planned_artifacts = [
        artifact
        for artifact in plan.nodes[1].planned_artifacts
        if artifact.artifact_type != ArtifactType.VIDEO_LESSON
    ]
    with pytest.raises(PlanValidationError) as exc:
        service.create_plan_draft(
            owner_id="teacher-1",
            plan=plan,
            generation_request=deepcopy(REQUEST),
            generation_metrics={},
        )
    assert any("VIDEO_LESSON" in error for error in exc.value.errors)


def test_snapshots_are_pruned_to_last_five(service, plan, sample_skeleton):
    current = plan
    for index in range(7):
        edited = current.plan.model_copy(deep=True)
        edited.curriculum_metadata.title = f"Versión {index + 2}"
        current = service.edit_plan(plan.plan_id, "teacher-1", edited)

    versions = service.list_versions(plan.plan_id)
    assert len(versions) == 5
    assert [item["revision"] for item in versions] == [8, 7, 6, 5, 4]
    assert service.get_version(plan.plan_id, 8)["plan"]["version"] == 8
    with pytest.raises(PlanNotFoundError):
        service.get_version(plan.plan_id, 1)


def test_access_helper_allows_owner_and_reviewer(service, plan):
    assert_plan_access(plan, "teacher-1")
    assert_plan_access(plan, "reviewer-1")
    with pytest.raises(AccessDeniedError):
        assert_plan_access(plan, "stranger")
