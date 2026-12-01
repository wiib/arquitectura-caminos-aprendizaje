"""
Pruebas HTTP de las rutas de materialización: inicio en segundo plano, consulta del trabajo,
reintento y autorización, con generadores y almacenamiento temporales.
"""

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.dependencies import (
    get_materialization_service,
    get_plan_service,
)
from src.cloud_generation_service.main import app
from src.shared.models import PlanStatus

from materialization_test_helpers import make_env


@pytest.fixture
def api(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton)
    app.dependency_overrides[get_plan_service] = lambda: env.plan_service
    app.dependency_overrides[get_materialization_service] = lambda: env.service
    try:
        with TestClient(app) as client:
            yield client, env
    finally:
        app.dependency_overrides.clear()


def _start(client, plan_id, **kwargs):
    return client.post(
        f"/api/v1/plans/{plan_id}/generate-artifacts",
        headers={"X-User-Id": "doc_1"},
        **kwargs,
    )


def _get(client, plan_id, user="doc_1"):
    return client.get(
        f"/api/v1/plans/{plan_id}/materialization",
        headers={"X-User-Id": user},
    )


def test_start_returns_202_and_background_job_completes(api):
    client, env = api
    plan_id = env.plan_draft.plan_id

    response = _start(client, plan_id, json={"model_preference": "modelo-docente"})

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "QUEUED"
    assert body["job_id"]
    assert body["model_preference"] == "modelo-docente"
    assert body["order"] == ["node_01", "node_02", "node_03", "node_04"]

    status = _get(client, plan_id)
    assert status.status_code == 200
    current = status.json()
    assert current["job_id"] == body["job_id"]
    assert current["status"] == "COMPLETED"
    assert current["draft_id"]
    assert all(state["status"] == "SUCCEEDED" for state in current["nodes"].values())

    plan = env.plan_service.get(plan_id)
    assert plan.status == PlanStatus.MATERIALIZED
    assert plan.materialized_draft_id == current["draft_id"]


def test_start_requires_identity(api):
    client, env = api
    response = client.post(f"/api/v1/plans/{env.plan_draft.plan_id}/generate-artifacts")
    assert response.status_code == 401


def test_start_rejects_unknown_plan(api):
    client, _ = api
    response = _start(client, "00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


def test_start_rejects_stranger(api):
    client, env = api
    response = client.post(
        f"/api/v1/plans/{env.plan_draft.plan_id}/generate-artifacts",
        headers={"X-User-Id": "stranger"},
    )
    assert response.status_code == 403


def test_start_rejects_plan_not_approved(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton, status=PlanStatus.PENDING_PLAN_REVIEW)
    app.dependency_overrides[get_plan_service] = lambda: env.plan_service
    app.dependency_overrides[get_materialization_service] = lambda: env.service
    try:
        with TestClient(app) as client:
            response = _start(client, env.plan_draft.plan_id)
        assert response.status_code == 409
        assert "PLAN_APPROVED" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_get_returns_404_before_materialization(api):
    client, env = api
    response = _get(client, env.plan_draft.plan_id)
    assert response.status_code == 404


def test_retry_resumes_only_failed_nodes(tmp_path, sample_skeleton):
    env = make_env(tmp_path, sample_skeleton, failures={"node_02": 1})
    app.dependency_overrides[get_plan_service] = lambda: env.plan_service
    app.dependency_overrides[get_materialization_service] = lambda: env.service
    try:
        with TestClient(app) as client:
            plan_id = env.plan_draft.plan_id
            first = _start(client, plan_id)
            assert first.status_code == 202

            failed = _get(client, plan_id)
            assert failed.status_code == 200
            failed_body = failed.json()
            assert failed_body["status"] == "PARTIAL"
            assert failed_body["nodes"]["node_01"]["status"] == "SUCCEEDED"
            assert failed_body["nodes"]["node_02"]["status"] == "FAILED"
            assert failed_body["nodes"]["node_03"]["status"] == "PENDING"

            retry = client.post(
                f"/api/v1/plans/{plan_id}/materialization/retry",
                headers={"X-User-Id": "doc_1"},
            )
            assert retry.status_code == 202
            assert retry.json()["status"] == "QUEUED"

            completed = _get(client, plan_id).json()
            assert completed["status"] == "COMPLETED"
            assert completed["nodes"]["node_01"]["attempts"] == 1
            assert completed["nodes"]["node_02"]["attempts"] == 2
            assert env.generator.calls == [
                "node_01",
                "node_02",
                "node_02",
                "node_03",
                "node_04",
            ]
    finally:
        app.dependency_overrides.clear()


def test_second_start_and_retry_after_completion_are_conflicts(api):
    client, env = api
    plan_id = env.plan_draft.plan_id
    assert _start(client, plan_id).status_code == 202

    second = _start(client, plan_id)
    assert second.status_code == 409

    retry = client.post(
        f"/api/v1/plans/{plan_id}/materialization/retry",
        headers={"X-User-Id": "doc_1"},
    )
    assert retry.status_code == 409
