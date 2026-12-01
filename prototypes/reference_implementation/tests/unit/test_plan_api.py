"""
Pruebas HTTP de las rutas /api/v1/plans con generador, recuperador y almacén falsos.

Cubren autorización, errores de generación, edición, revisión y versiones sin llamar a un LLM real.
"""

from copy import deepcopy
import uuid

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.dependencies import (
    get_generation_service,
    get_material_store,
    get_plan_service,
    get_retriever,
)
from src.cloud_generation_service.governance import (
    MaterialNotFoundError,
    PlanDraftRepository,
    PlanReviewService,
)
from src.cloud_generation_service.main import app
from src.cloud_generation_service.validation.skeleton_validator import SkeletonGenerationExhaustedError
from src.shared.models import ReviewAction
from src.shared.tiering import AllTiersFailedError


class FakeRetriever:
    def retrieve_context(self, query, top_k=3, **kwargs):
        return {
            "retrieved_fragments": [
                {
                    "curriculum_standard_code": "M.4.1.20",
                    "official_source": "Currículo MINEDUC",
                    "content_text": "Resolver ecuaciones de primer grado con una incógnita.",
                    "documented_misconceptions": [],
                }
            ]
        }


class FakeStore:
    def get_reference_materials(self, material_ids, **kwargs):
        if material_ids:
            raise MaterialNotFoundError(material_ids[0])
        return []

    def reference_context(self, material_ids, **kwargs):
        return ""


class FakeGenerator:
    def __init__(self, skeleton, *, error=None):
        self.skeleton = skeleton
        self.error = error
        self.calls = []

    def generate_skeleton(self, messages, model_preference=None, **kwargs):
        self.calls.append({"messages": messages, "model_preference": model_preference, **kwargs})
        if self.error:
            raise self.error
        plan = self.skeleton.model_copy(deep=True)
        plan.plan_id = str(uuid.uuid4())
        return plan, {
            "regeneration_attempts": 1,
            "validation_passed": True,
            "validation_warnings": ["Advertencia de prueba."],
            "prompt_version": "skeleton-v1",
        }


@pytest.fixture
def api(tmp_path, sample_skeleton):
    service = PlanReviewService(repository=PlanDraftRepository(base_dir=tmp_path / "plans"))
    generator = FakeGenerator(sample_skeleton)
    app.dependency_overrides[get_plan_service] = lambda: service
    app.dependency_overrides[get_generation_service] = lambda: generator
    app.dependency_overrides[get_retriever] = lambda: FakeRetriever()
    app.dependency_overrides[get_material_store] = lambda: FakeStore()
    try:
        with TestClient(app) as client:
            yield client, service, generator
    finally:
        app.dependency_overrides.clear()


def _payload(**overrides):
    values = {
        "subject": "MATHEMATICS",
        "grade_level": "EGB_SUPERIOR_9NO",
        "learning_objective": "Resolver ecuaciones lineales aplicando propiedades de la igualdad.",
        "bloom_target": "APPLY",
        "reference_material_ids": [],
        "reviewer_ids": ["reviewer-1"],
        "requested_artifact_types": [
            "THEORETICAL_EXPLANATION",
            "CONTEXTUAL_ANALOGY",
            "WORKED_EXAMPLE",
            "PRACTICE_EXERCISE",
            "FORMATIVE_ASSESSMENT",
            "VIDEO_LESSON",
        ],
    }
    values.update(overrides)
    return values


def _create(client, **overrides):
    return client.post("/api/v1/plans", json=_payload(**overrides), headers={"X-User-Id": "teacher-1"})


def test_create_plan_returns_pending_plan_and_materialization_gate(api):
    client, service, generator = api
    assert generator.calls == []

    response = _create(client)

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "PENDING_PLAN_REVIEW"
    assert body["plan"]["plan_id"] == body["plan_id"]
    assert body["next_step"].startswith("Revise la estructura")
    assert body["validation_warnings"] == ["Advertencia de prueba."]
    assert len(generator.calls) == 1
    assert generator.calls[0]["request"]["requested_artifact_types"][0] == "THEORETICAL_EXPLANATION"
    assert generator.calls[0]["rag_context"]["retrieved_fragments"][0]["curriculum_standard_code"] == "M.4.1.20"
    stored = service.get(body["plan_id"])
    assert stored.assigned_reviewer_ids == ["reviewer-1"]


@pytest.mark.parametrize("version", ["skeleton-v1", "skeleton-v2"])
def test_create_uses_the_configured_skeleton_prompt_version(api, monkeypatch, version):
    from src.cloud_generation_service.config import settings
    from src.cloud_generation_service.llm.skeleton_prompt import _PROMPTS_BY_VERSION

    monkeypatch.setattr(settings, "skeleton_prompt_version", version)
    client, _, generator = api

    assert _create(client).status_code == 201
    call = generator.calls[0]
    assert call["prompt_version"] == version
    assert call["messages"][0]["content"] == _PROMPTS_BY_VERSION[version][0]


def test_create_stores_the_normalized_skill_code_for_the_draft(api):
    """ADR-019 (RU-D5): el plan guarda la destreza y el ensamblado la copia al borrador con la petición."""
    client, service, _ = api

    with_code = _create(client, curriculum_standard_code="mineduc-m.4.1.20")
    without_code = _create(client)

    assert with_code.status_code == 201, with_code.text
    assert service.get(with_code.json()["plan_id"]).generation_request["curriculum_standard_code"] == "M.4.1.20"
    assert service.get(without_code.json()["plan_id"]).generation_request["curriculum_standard_code"] is None
    assert _create(client, curriculum_standard_code="no es un código").status_code == 422


def test_create_requires_identity(api):
    client, _, _ = api
    response = client.post("/api/v1/plans", json=_payload())
    assert response.status_code == 401


def test_create_rejects_invalid_body(api):
    client, _, _ = api
    response = _create(client, learning_objective="corto")
    assert response.status_code == 422


def test_create_maps_missing_material_to_404(api):
    client, _, _ = api
    response = _create(client, reference_material_ids=["missing"])
    assert response.status_code == 404


def test_create_maps_generation_errors(api):
    client, _, generator = api
    generator.error = AllTiersFailedError([])
    assert _create(client).status_code == 503

    generator.error = SkeletonGenerationExhaustedError("sin esqueleto válido")
    assert _create(client).status_code == 422


def test_get_and_list_respect_owner_and_reviewer_access(api):
    client, _, _ = api
    created = _create(client).json()

    owner_get = client.get(f"/api/v1/plans/{created['plan_id']}", headers={"X-User-Id": "teacher-1"})
    assert owner_get.status_code == 200
    assert owner_get.json()["plan_id"] == created["plan_id"]

    reviewer_get = client.get(f"/api/v1/plans/{created['plan_id']}", headers={"X-User-Id": "reviewer-1"})
    assert reviewer_get.status_code == 200

    stranger_get = client.get(f"/api/v1/plans/{created['plan_id']}", headers={"X-User-Id": "stranger"})
    assert stranger_get.status_code == 403

    owner_list = client.get("/api/v1/plans", headers={"X-User-Id": "teacher-1"})
    assert owner_list.status_code == 200
    assert len(owner_list.json()) == 1
    assert owner_list.json()[0]["title"] == "Resolución de Ecuaciones Lineales en Q"

    stranger_list = client.get("/api/v1/plans", headers={"X-User-Id": "stranger"})
    assert stranger_list.json() == []

    missing = client.get("/api/v1/plans/00000000-0000-0000-0000-000000000000", headers={"X-User-Id": "teacher-1"})
    assert missing.status_code == 404


def test_put_edits_plan_and_freezes_server_identity(api):
    client, service, _ = api
    created = _create(client).json()
    edited = deepcopy(created["plan"])
    edited["plan_id"] = str(uuid.uuid4())
    edited["version"] = 99
    edited["curriculum_metadata"]["title"] = "Título ajustado por el docente"

    response = client.put(
        f"/api/v1/plans/{created['plan_id']}",
        json=edited,
        headers={"X-User-Id": "teacher-1"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["plan"]["plan_id"] == created["plan_id"]
    assert body["plan"]["version"] == 2
    assert body["plan"]["curriculum_metadata"]["title"] == "Título ajustado por el docente"
    assert body["status"] == "PENDING_PLAN_REVIEW"
    assert service.get(created["plan_id"]).plan.version == 2


def test_put_rejects_cycles_and_non_editable_states(api):
    client, _, _ = api
    created = _create(client).json()
    edited = deepcopy(created["plan"])
    edited["edges"].append(
        {"source_node_id": "node_04", "target_node_id": "node_01", "edge_type": "PREREQUISITE"}
    )

    invalid = client.put(
        f"/api/v1/plans/{created['plan_id']}",
        json=edited,
        headers={"X-User-Id": "teacher-1"},
    )
    assert invalid.status_code == 422
    assert "ciclo" in str(invalid.json()["detail"]["errors"])

    assert client.post(
        f"/api/v1/plans/{created['plan_id']}/review",
        json={"action": "APPROVE"},
        headers={"X-User-Id": "teacher-1"},
    ).status_code == 200
    locked = client.put(
        f"/api/v1/plans/{created['plan_id']}",
        json=created["plan"],
        headers={"X-User-Id": "teacher-1"},
    )
    assert locked.status_code == 409


def test_review_requires_comment_and_enforces_transitions(api):
    client, _, _ = api
    created = _create(client).json()
    missing_comment = client.post(
        f"/api/v1/plans/{created['plan_id']}/review",
        json={"action": ReviewAction.REQUEST_CHANGES.value},
        headers={"X-User-Id": "teacher-1"},
    )
    assert missing_comment.status_code == 422

    changes = client.post(
        f"/api/v1/plans/{created['plan_id']}/review",
        json={"action": "REQUEST_CHANGES", "comment": "Ajuste el nodo de refuerzo."},
        headers={"X-User-Id": "reviewer-1"},
    )
    assert changes.status_code == 200
    assert changes.json()["status"] == "CHANGES_REQUESTED"

    invalid_approve = client.post(
        f"/api/v1/plans/{created['plan_id']}/review",
        json={"action": "APPROVE"},
        headers={"X-User-Id": "teacher-1"},
    )
    assert invalid_approve.status_code == 409


def test_versions_are_listed_and_retrieved(api):
    client, _, _ = api
    created = _create(client).json()
    edited = deepcopy(created["plan"])
    edited["curriculum_metadata"]["title"] = "Segunda versión"
    assert client.put(
        f"/api/v1/plans/{created['plan_id']}",
        json=edited,
        headers={"X-User-Id": "teacher-1"},
    ).status_code == 200

    versions = client.get(
        f"/api/v1/plans/{created['plan_id']}/versions",
        headers={"X-User-Id": "teacher-1"},
    )
    assert versions.status_code == 200
    assert [item["revision"] for item in versions.json()] == [2, 1]

    snapshot = client.get(
        f"/api/v1/plans/{created['plan_id']}/versions/2",
        headers={"X-User-Id": "teacher-1"},
    )
    assert snapshot.status_code == 200
    assert snapshot.json()["plan"]["version"] == 2

    missing = client.get(
        f"/api/v1/plans/{created['plan_id']}/versions/99",
        headers={"X-User-Id": "teacher-1"},
    )
    assert missing.status_code == 404
