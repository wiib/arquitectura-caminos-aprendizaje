"""
Pruebas del historial de versiones del borrador (fase 2 de la regeneración acotada, D-07).

Cubren que cada mutación del bundle deja una instantánea, que las revisiones son independientes de
`bundle.version` (la edición manual no incrementa la versión del bundle) y que se conservan solo las
últimas cinco.
"""

import json
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.dependencies import (
    get_generation_service,
    get_material_store,
    get_retriever,
    get_review_service,
)
from src.cloud_generation_service.governance import (
    DraftNotFoundError,
    DraftRepository,
    MaterialStore,
    ReviewService,
)
from src.cloud_generation_service.governance.draft_repository import VERSION_RETENTION
from src.cloud_generation_service.main import app
from src.shared.models import MaterialRole, ReviewAction


@pytest.fixture
def workspace():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        materials = MaterialStore(root / "materials", max_upload_mb=1)
        service = ReviewService(DraftRepository(root / "drafts"), materials, bundles_dir=root / "bundles")
        yield service, materials, root


def _request():
    return {
        "subject": "MATHEMATICS",
        "grade_level": "EGB_SUPERIOR_9NO",
        "learning_objective": "Resolver ecuaciones de primer grado con una incógnita en Q.",
        "bloom_target": "APPLY",
    }


def _draft(service, bundle, owner="doc_1"):
    return service.create_draft(owner, bundle, _request(), {"model_used": "x"})


# ------------------------------------------------------------------ instantáneas
def test_creation_records_the_first_revision(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)

    assert draft.revision == 1
    versions = service.list_versions(draft.draft_id)
    assert [v["revision"] for v in versions] == [1]
    assert versions[0]["reason"] == "creación"
    assert versions[0]["bundle_version"] == 1


def test_manual_edit_adds_a_revision_without_bumping_the_bundle_version(workspace, sample_math_bundle):
    """La edición manual no cambia `bundle.version`; la instantánea usa revisiones propias."""
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)

    edited = sample_math_bundle.model_copy(deep=True)
    edited.nodes[0].artifacts[0].content_payload.text_content = "Texto corregido por el docente en la revisión."
    result = service.edit_bundle(draft.draft_id, "doc_1", edited)

    assert result.bundle.version == 1 and result.revision == 2
    versions = service.list_versions(result.draft_id)
    assert [v["revision"] for v in versions] == [2, 1]
    assert versions[0]["reason"] == "edición manual"


def test_regeneration_and_material_attachments_add_revisions(workspace, sample_math_bundle):
    service, materials, _ = workspace
    draft = _draft(service, sample_math_bundle)

    material = materials.save(
        data=b"Video final del docente sobre ecuaciones",
        filename="clase.mp4",
        role=MaterialRole.FINAL,
        uploaded_by="doc_1",
        target_node_id="node_01_concept",
        target_artifact_id="art_01_intro",
    )
    service.attach_final_material(draft.draft_id, material.material_id, "doc_1")
    service.review(draft.draft_id, "doc_1", ReviewAction.REQUEST_REGENERATION, "Agregue un ejemplo del campo.")

    fresh = sample_math_bundle.model_copy(deep=True)
    fresh.nodes[0].title = "Balanza, igualdad y ejemplos del campo"
    result = service.regenerate(draft.draft_id, lambda d, i, s: (fresh, {"model_used": "y"}))

    reasons = [v["reason"] for v in service.list_versions(result.draft_id)]
    assert reasons == ["regeneración", "material final adjunto", "creación"]
    assert result.revision == 3
    assert result.bundle.version == 2  # la regeneración sí incrementa la versión del bundle


def test_snapshot_keeps_the_bundle_of_that_moment(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)

    edited = sample_math_bundle.model_copy(deep=True)
    edited.nodes[0].artifacts[0].content_payload.text_content = "Contenido de la segunda revisión del docente."
    service.edit_bundle(draft.draft_id, "doc_1", edited)

    first = service.get_version(draft.draft_id, 1)
    second = service.get_version(draft.draft_id, 2)
    assert first["bundle"]["nodes"][0]["artifacts"][0]["content_payload"]["text_content"] != (
        second["bundle"]["nodes"][0]["artifacts"][0]["content_payload"]["text_content"]
    )
    assert second["bundle"]["nodes"][0]["artifacts"][0]["content_payload"]["text_content"].startswith(
        "Contenido de la segunda"
    )


def test_retention_keeps_only_the_last_five_revisions(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)

    for i in range(VERSION_RETENTION + 2):
        edited = sample_math_bundle.model_copy(deep=True)
        edited.nodes[0].artifacts[0].content_payload.text_content = f"Corrección número {i} del docente sobre el tema."
        service.edit_bundle(draft.draft_id, "doc_1", edited)

    versions = service.list_versions(draft.draft_id)
    assert len(versions) == VERSION_RETENTION
    assert versions[0]["revision"] == VERSION_RETENTION + 3
    with pytest.raises(DraftNotFoundError):
        service.get_version(draft.draft_id, 1)  # la más antigua se podó


def test_unknown_revision_is_not_found(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    with pytest.raises(DraftNotFoundError):
        service.get_version(draft.draft_id, 99)


def test_legacy_draft_without_revision_field_still_loads(workspace, sample_math_bundle):
    """Compatibilidad hacia atrás: los borradores guardados antes de esta fase no tienen `revision`."""
    service, _, root = workspace
    draft = _draft(service, sample_math_bundle)

    path = root / "drafts" / f"{draft.draft_id}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload.pop("revision")
    path.write_text(json.dumps(payload), encoding="utf-8")

    reloaded = service.repo.get(draft.draft_id)
    assert reloaded.revision == 0
    versions = service.list_versions(draft.draft_id)
    assert len(versions) == 1 and versions[0]["reason"] == "creación"


# ------------------------------------------------------------------ API
def test_versions_api_lists_metadata_and_returns_a_bundle(workspace, sample_math_bundle):
    service, materials, _ = workspace
    draft = _draft(service, sample_math_bundle)
    edited = sample_math_bundle.model_copy(deep=True)
    edited.nodes[0].artifacts[0].content_payload.text_content = "Texto con el ejemplo agrario solicitado por el docente."
    service.edit_bundle(draft.draft_id, "doc_1", edited)

    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    try:
        client = TestClient(app)
        headers = {"X-User-Id": "doc_1"}
        listing = client.get(f"/api/v1/drafts/{draft.draft_id}/versions", headers=headers)
        assert listing.status_code == 200
        assert [v["revision"] for v in listing.json()] == [2, 1]

        detail = client.get(f"/api/v1/drafts/{draft.draft_id}/versions/1", headers=headers)
        assert detail.status_code == 200
        assert detail.json()["bundle"]["nodes"][0]["node_id"] == "node_01_concept"
    finally:
        app.dependency_overrides.clear()


def test_versions_api_requires_access(workspace, sample_math_bundle):
    service, materials, _ = workspace
    draft = _draft(service, sample_math_bundle)

    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    try:
        client = TestClient(app)
        assert client.get(f"/api/v1/drafts/{draft.draft_id}/versions").status_code == 401
        assert client.get(
            f"/api/v1/drafts/{draft.draft_id}/versions", headers={"X-User-Id": "otro"}
        ).status_code == 403
        assert client.get(
            f"/api/v1/drafts/{draft.draft_id}/versions/77", headers={"X-User-Id": "doc_1"}
        ).status_code == 404
    finally:
        app.dependency_overrides.clear()
