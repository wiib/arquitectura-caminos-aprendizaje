"""
Pruebas del trabajo de materialización: orden topológico, ejecución secuencial, fallo
fail-fast, persistencia de artefactos y reanudación sin repetir nodos exitosos.
"""

import threading

import pytest

from src.cloud_generation_service.governance import InvalidPlanTransitionError
from src.cloud_generation_service.materialization import (
    MaterializationConflictError,
    MaterializationJobNotFoundError,
    MaterializationJobStatus,
    MaterializationService,
    NodeJobStatus,
)
from src.shared.models import PlanStatus

from materialization_test_helpers import REQUEST, FakeGenerator, make_env


def test_start_creates_job_in_topological_order_and_marks_plan(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton)
    plan_id = env.plan_draft.plan_id

    job = env.service.start(plan_id)

    assert job.status == MaterializationJobStatus.QUEUED
    assert job.order == ["node_01", "node_02", "node_03", "node_04"]
    assert list(job.nodes) == job.order
    assert all(state.status == NodeJobStatus.PENDING for state in job.nodes.values())
    assert all(state.attempts == 0 for state in job.nodes.values())
    assert job.max_parallel_nodes == 1
    assert job.model_preference == "fake-node-model"

    plan = env.plan_service.get(plan_id)
    assert plan.status == PlanStatus.MATERIALIZING
    assert plan.materialization_job_id == job.job_id

    persisted = env.jobs.get(plan_id, job.job_id)
    assert persisted.order == job.order
    assert persisted.status == MaterializationJobStatus.QUEUED


def test_run_completes_job_creates_draft_and_marks_plan(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton)
    plan_id = env.plan_draft.plan_id
    job = env.service.start(plan_id)

    completed = env.service.run(plan_id, job.job_id)

    assert completed.status == MaterializationJobStatus.COMPLETED
    assert completed.error is None
    assert completed.bundle_id
    assert completed.draft_id
    assert env.generator.calls == completed.order
    for node_id in completed.order:
        state = completed.nodes[node_id]
        assert state.status == NodeJobStatus.SUCCEEDED
        assert state.attempts == 1
        assert state.artifacts
        assert state.metrics["prompt_version"] == "node-v5"
        assert state.metrics["attempt"] == 1
        assert state.metrics["idempotency_key"] == f"{plan_id}:{node_id}:1"

    plan = env.plan_service.get(plan_id)
    assert plan.status == PlanStatus.MATERIALIZED
    assert plan.materialized_draft_id == completed.draft_id

    draft = env.review_service.repo.get(completed.draft_id)
    assert draft.source_plan_id == plan_id
    assert draft.generation_request["source_plan_id"] == plan_id
    assert draft.generation_request["materialization_job_id"] == job.job_id
    assert draft.generation_metrics["materialization_job_id"] == job.job_id
    assert set(draft.generation_metrics["per_node"]) == set(completed.order)
    assert draft.bundle.bundle_id == completed.bundle_id
    assert [node.node_id for node in draft.bundle.nodes] == completed.order
    assert all(node.artifacts for node in draft.bundle.nodes)


def test_failure_is_fail_fast_and_resume_skips_successful_nodes(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton, failures={"node_02": 1})
    plan_id = env.plan_draft.plan_id
    job = env.service.start(plan_id)

    failed = env.service.run(plan_id, job.job_id)

    assert failed.status == MaterializationJobStatus.PARTIAL
    assert "node_02" in failed.error
    assert failed.nodes["node_01"].status == NodeJobStatus.SUCCEEDED
    assert failed.nodes["node_02"].status == NodeJobStatus.FAILED
    assert "fallo simulado" in failed.nodes["node_02"].error
    assert failed.nodes["node_03"].status == NodeJobStatus.PENDING
    assert failed.nodes["node_04"].status == NodeJobStatus.PENDING
    assert failed.draft_id is None
    assert env.generator.calls == ["node_01", "node_02"]

    plan = env.plan_service.get(plan_id)
    assert plan.status == PlanStatus.MATERIALIZATION_FAILED
    assert plan.materialized_draft_id is None
    assert "fallo simulado" in plan.generation_metrics["materialization_error"]

    persisted = env.jobs.get(plan_id, job.job_id)
    assert persisted.nodes["node_01"].artifacts
    assert persisted.nodes["node_02"].attempts == 1

    resumed = env.service.resume(plan_id)
    assert resumed.status == MaterializationJobStatus.QUEUED
    assert env.plan_service.get(plan_id).status == PlanStatus.MATERIALIZING

    completed = env.service.run(plan_id, resumed.job_id)

    assert completed.status == MaterializationJobStatus.COMPLETED
    assert env.generator.calls == ["node_01", "node_02", "node_02", "node_03", "node_04"]
    assert completed.nodes["node_01"].attempts == 1
    assert completed.nodes["node_02"].attempts == 2
    assert completed.nodes["node_02"].metrics["idempotency_key"] == f"{plan_id}:node_02:2"
    assert all(state.status == NodeJobStatus.SUCCEEDED for state in completed.nodes.values())
    assert env.plan_service.get(plan_id).status == PlanStatus.MATERIALIZED
    assert env.review_service.repo.get(completed.draft_id).source_plan_id == plan_id


def test_failure_before_any_success_marks_job_failed(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton, failures={"node_01": 1})
    plan_id = env.plan_draft.plan_id
    job = env.service.start(plan_id)

    failed = env.service.run(plan_id, job.job_id)

    assert failed.status == MaterializationJobStatus.FAILED
    assert failed.nodes["node_01"].status == NodeJobStatus.FAILED
    assert failed.nodes["node_02"].status == NodeJobStatus.PENDING
    assert env.plan_service.get(plan_id).status == PlanStatus.MATERIALIZATION_FAILED
    assert env.generator.calls == ["node_01"]


def test_start_rejects_unapproved_plan(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton, status=PlanStatus.PENDING_PLAN_REVIEW)

    with pytest.raises(InvalidPlanTransitionError, match="PLAN_APPROVED"):
        env.service.start(env.plan_draft.plan_id)

    assert env.jobs.list_for_plan(env.plan_draft.plan_id) == []


def test_start_rejects_second_job_while_plan_is_materializing(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton)
    plan_id = env.plan_draft.plan_id
    env.service.start(plan_id)

    with pytest.raises(InvalidPlanTransitionError, match="MATERIALIZING"):
        env.service.start(plan_id)


def test_resume_requires_failed_materialization(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton)
    plan_id = env.plan_draft.plan_id
    env.service.start(plan_id)

    with pytest.raises(InvalidPlanTransitionError, match="materialización fallida"):
        env.service.resume(plan_id)


def test_assembly_failure_keeps_nodes_and_resume_retries_only_assembly(
    tmp_path, sample_skeleton, monkeypatch
):
    from src.cloud_generation_service.materialization import service as service_module

    env = make_env(tmp_path, sample_skeleton)
    plan_id = env.plan_draft.plan_id
    job = env.service.start(plan_id)
    real_assemble = service_module.assemble_bundle

    def fail_assembly(*args, **kwargs):
        raise RuntimeError("fallo de ensamblado inyectado")

    monkeypatch.setattr(service_module, "assemble_bundle", fail_assembly)
    failed = env.service.run(plan_id, job.job_id)

    assert failed.status == MaterializationJobStatus.FAILED
    assert "Ensamblado del bundle" in failed.error
    assert all(state.status == NodeJobStatus.SUCCEEDED for state in failed.nodes.values())
    assert env.plan_service.get(plan_id).status == PlanStatus.MATERIALIZATION_FAILED
    assert env.generator.calls == failed.order
    assert failed.draft_id is None

    monkeypatch.setattr(service_module, "assemble_bundle", real_assemble)
    resumed = env.service.resume(plan_id)
    completed = env.service.run(plan_id, resumed.job_id)

    assert completed.status == MaterializationJobStatus.COMPLETED
    assert env.generator.calls == failed.order  # ningún nodo se regeneró
    assert env.plan_service.get(plan_id).status == PlanStatus.MATERIALIZED
    assert completed.draft_id


def test_get_current_returns_the_job_registered_on_the_plan(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton)
    plan_id = env.plan_draft.plan_id

    with pytest.raises(MaterializationJobNotFoundError):
        env.service.get_current(plan_id)

    job = env.service.start(plan_id)
    assert env.service.get_current(plan_id).job_id == job.job_id


def test_parallelism_other_than_one_is_rejected(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton)

    with pytest.raises(ValueError, match="max_parallel_nodes"):
        MaterializationService(
            plan_service=env.plan_service,
            review_service=env.review_service,
            generator=env.generator,
            job_repository=env.jobs,
            max_parallel_nodes=2,
        )


def test_totals_aggregate_tokens_cost_latency_and_cache(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton)
    plan_id = env.plan_draft.plan_id
    job = env.service.start(plan_id)

    completed = env.service.run(plan_id, job.job_id)
    totals = completed.totals

    assert totals.nodes_completed == 4
    assert totals.nodes_pending == 0
    assert totals.nodes_failed == 0
    assert totals.attempts == 4
    assert totals.total_tokens == 40
    assert totals.prompt_tokens == 32
    assert totals.completion_tokens == 8
    assert totals.reasoning_tokens == 4
    assert totals.text_completion_tokens == 4
    assert totals.total_generation_time_ms == 20
    assert totals.estimated_cost_usd == pytest.approx(0.000492)
    assert totals.cache_hit_tokens == 24
    assert totals.cache_miss_tokens == 8

    persisted = env.jobs.get(plan_id, completed.job_id)
    assert persisted.totals.total_tokens == 40

    draft = env.review_service.repo.get(completed.draft_id)
    assert draft.generation_metrics["totals"]["total_tokens"] == 40
    assert draft.generation_metrics["totals"]["estimated_cost_usd"] == pytest.approx(0.000492)


def test_partial_failure_totals_count_only_finished_nodes(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton, failures={"node_02": 1})
    plan_id = env.plan_draft.plan_id
    job = env.service.start(plan_id)

    failed = env.service.run(plan_id, job.job_id)
    assert failed.totals.nodes_completed == 1
    assert failed.totals.nodes_failed == 1
    assert failed.totals.nodes_pending == 2
    assert failed.totals.total_tokens == 10

    resumed = env.service.resume(plan_id)
    completed = env.service.run(plan_id, resumed.job_id)
    assert completed.totals.nodes_completed == 4
    assert completed.totals.total_tokens == 40
    assert completed.totals.attempts == 5


def test_materializations_of_different_plans_do_not_block_each_other(
    tmp_path, sample_skeleton
):
    """El lock de ejecución es por plan: un plan lento no serializa a los demás."""
    env = make_env(tmp_path, sample_skeleton)
    second_plan = sample_skeleton.model_copy(
        deep=True, update={"plan_id": "11111111-2222-4333-8444-555555555555"}
    )
    second = env.plan_service.create_plan_draft(
        owner_id="doc_2",
        plan=second_plan,
        generation_request={**REQUEST, "model_preference": "fake-node-model"},
        generation_metrics={"model_used": "fake-skeleton-model"},
    )
    second.status = PlanStatus.PLAN_APPROVED
    env.plan_service.repo.save(second)

    started = threading.Event()
    gate = threading.Event()

    class GateGenerator(FakeGenerator):
        """Bloquea el primer nodo hasta que la prueba libere la compuerta."""

        def __init__(self):
            super().__init__()
            self.blocked = False

        def generate_node_artifacts(
            self, messages, *, plan, node_id, model_preference=None, max_retries=3, prompt_version=None
        ):
            if not self.blocked:
                self.blocked = True
                started.set()
                assert gate.wait(5), "la compuerta no se liberó"
            return super().generate_node_artifacts(
                messages,
                plan=plan,
                node_id=node_id,
                model_preference=model_preference,
                max_retries=max_retries,
                prompt_version=prompt_version,
            )

    env.service.generator = GateGenerator()

    first_job = env.service.start(env.plan_draft.plan_id)
    results = {}

    def run_first():
        results["first"] = env.service.run(env.plan_draft.plan_id, first_job.job_id)

    first_thread = threading.Thread(target=run_first, daemon=True)
    first_thread.start()
    assert started.wait(5), "el primer plan no llegó al generador"

    def run_second():
        job = env.service.start(second.plan_id)
        results["second"] = env.service.run(second.plan_id, job.job_id)

    second_thread = threading.Thread(target=run_second, daemon=True)
    second_thread.start()
    second_thread.join(5)

    try:
        assert not second_thread.is_alive(), (
            "la materialización de un plan distinto quedó bloqueada por el lock global"
        )
        assert results["second"].status == MaterializationJobStatus.COMPLETED
    finally:
        gate.set()
        first_thread.join(5)

    assert not first_thread.is_alive()
    assert results["first"].status == MaterializationJobStatus.COMPLETED
