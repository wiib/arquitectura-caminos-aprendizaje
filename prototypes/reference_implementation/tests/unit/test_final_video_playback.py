"""
Lectura del video final del docente para reproducirlo en el portal (ADR-021, RF-24).

Sin llamadas a modelos: borradores y material en un directorio temporal.
"""

import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.dependencies import get_material_store, get_review_service
from src.cloud_generation_service.governance import DraftRepository, MaterialStore, ReviewService
from src.cloud_generation_service.main import app
from src.shared.models import MaterialRole, VideoProductionBrief

BRIEF_JSON = {
    "title": "Potencias",
    "learning_objective": "Calcular potencias de números racionales",
    "total_duration_seconds": 20,
    "script_summary": "Una potencia es un producto de factores iguales.",
    "scenes": [
        {"scene_number": 1, "duration_seconds": 20, "narration": "Multiplicamos la base varias veces.",
         "visual_description": "Factores iguales", "generation_prompt": "Bloques que se repiten, estilo animación 2D."},
    ],
    "production_steps": ["Generar la escena", "Exportar MP4"],
}
VIDEO = b"\x00\x00\x00\x18ftypmp42" + b"0" * 64


@pytest.fixture
def client_and_draft(sample_math_bundle):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        materials = MaterialStore(root / "materials", max_upload_mb=1)
        service = ReviewService(DraftRepository(root / "drafts"), materials, bundles_dir=root / "bundles")
        draft = service.create_draft("doc_1", sample_math_bundle, {"subject": "MATHEMATICS"}, {"model_used": "x"})
        node_id = draft.bundle.nodes[0].node_id
        service.add_video_lesson(draft.draft_id, node_id, VideoProductionBrief.model_validate(BRIEF_JSON), artifact_id="vid_1")
        video = materials.save(VIDEO, "clase.mp4", MaterialRole.FINAL, "doc_1", target_artifact_id="vid_1")
        service.attach_final_material(draft.draft_id, video.material_id, "doc_1")

        app.dependency_overrides[get_review_service] = lambda: service
        app.dependency_overrides[get_material_store] = lambda: materials
        try:
            yield TestClient(app), service, materials, draft.draft_id, video.material_id
        finally:
            app.dependency_overrides.pop(get_review_service, None)
            app.dependency_overrides.pop(get_material_store, None)


def _url(draft_id, material_id):
    return f"/api/v1/drafts/{draft_id}/materials/{material_id}/file"


def test_owner_gets_the_attached_video_with_its_type(client_and_draft):
    client, _, _, draft_id, material_id = client_and_draft

    res = client.get(_url(draft_id, material_id), headers={"X-User-Id": "doc_1"})

    assert res.status_code == 200, res.text
    assert res.headers["content-type"] == "video/mp4"
    assert res.content == VIDEO


def test_assigned_reviewer_can_read_and_others_cannot(client_and_draft):
    client, service, _, draft_id, material_id = client_and_draft
    draft = service.repo.get(draft_id)
    draft.assigned_reviewer_ids = ["revisor_1"]
    service.repo.save(draft)

    assert client.get(_url(draft_id, material_id), headers={"X-User-Id": "revisor_1"}).status_code == 200
    assert client.get(_url(draft_id, material_id), headers={"X-User-Id": "otro"}).status_code == 403


def test_material_of_another_draft_or_unknown_is_not_found(client_and_draft, sample_math_bundle):
    client, service, materials, draft_id, _ = client_and_draft
    other = service.create_draft("doc_1", sample_math_bundle.model_copy(deep=True), {}, {"model_used": "x"})
    foreign = materials.save(VIDEO, "otra.mp4", MaterialRole.FINAL, "doc_1", target_artifact_id="vid_9")
    materials.attach_to_draft(foreign.material_id, other.draft_id)
    loose = materials.save(VIDEO, "suelta.mp4", MaterialRole.FINAL, "doc_1", target_artifact_id="vid_9")

    for material_id in (foreign.material_id, loose.material_id, "no-existe"):
        res = client.get(_url(draft_id, material_id), headers={"X-User-Id": "doc_1"})
        assert res.status_code == 404, material_id


def test_unknown_draft_is_not_found(client_and_draft):
    client, _, _, _, material_id = client_and_draft
    assert client.get(_url("no-existe", material_id), headers={"X-User-Id": "doc_1"}).status_code == 404


# ------------------------------------------------------------------ «Rehacer guía» (ADR-021)
from src.cloud_generation_service.api.dependencies import get_generation_service  # noqa: E402

SHORT = {**BRIEF_JSON, "title": "Potencias en 30 s", "total_duration_seconds": 30}


class FakeBriefGenerator:
    def __init__(self):
        self.calls = []

    def generate_video_brief(self, messages, model_preference=None):
        self.calls.append(messages)
        return VideoProductionBrief.model_validate(SHORT), {}


@pytest.fixture
def guide_only(sample_math_bundle):
    """Borrador con una lección de video que tiene guía y todavía no tiene video final."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        materials = MaterialStore(root / "materials", max_upload_mb=1)
        service = ReviewService(DraftRepository(root / "drafts"), materials, bundles_dir=root / "bundles")
        draft = service.create_draft("doc_1", sample_math_bundle, {"subject": "MATHEMATICS"}, {"model_used": "x"})
        node_id = draft.bundle.nodes[0].node_id
        service.add_video_lesson(draft.draft_id, node_id, VideoProductionBrief.model_validate(BRIEF_JSON), artifact_id="vid_1")
        generator = FakeBriefGenerator()
        app.dependency_overrides[get_review_service] = lambda: service
        app.dependency_overrides[get_generation_service] = lambda: generator
        try:
            yield TestClient(app), service, materials, generator, draft.draft_id, node_id
        finally:
            app.dependency_overrides.pop(get_review_service, None)
            app.dependency_overrides.pop(get_generation_service, None)


def _videos(draft):
    return [a for n in draft.bundle.nodes for a in n.artifacts if a.artifact_type.value == "VIDEO_LESSON"]


def test_redo_guide_replaces_it_in_the_same_lesson(guide_only):
    client, service, _, generator, draft_id, node_id = guide_only

    res = client.post(
        f"/api/v1/drafts/{draft_id}/nodes/{node_id}/video-lessons",
        json={"instructions": "", "max_duration_seconds": 30, "artifact_id": "vid_1"},
        headers={"X-User-Id": "doc_1"},
    )

    assert res.status_code == 200, res.text
    videos = _videos(service.repo.get(draft_id))
    assert [v.artifact_id for v in videos] == ["vid_1"]
    assert videos[0].content_payload.video_brief.title == "Potencias en 30 s"
    prompt = "\n".join(m["content"] for m in generator.calls[0])
    assert "30 segundos" in prompt and "La balanza y las ecuaciones" not in prompt


def test_without_artifact_id_a_second_guide_is_still_a_new_lesson(guide_only):
    client, service, _, _, draft_id, node_id = guide_only

    res = client.post(
        f"/api/v1/drafts/{draft_id}/nodes/{node_id}/video-lessons",
        json={"instructions": "", "max_duration_seconds": 60},
        headers={"X-User-Id": "doc_1"},
    )

    assert res.status_code == 200, res.text
    assert len(_videos(service.repo.get(draft_id))) == 2


@pytest.mark.parametrize("artifact_id", ["no-existe", None])
def test_redo_guide_rejects_an_unknown_lesson_without_calling_the_model(guide_only, artifact_id):
    client, service, _, generator, draft_id, node_id = guide_only
    if artifact_id is None:
        # Una lección sin guía: no hay nada que rehacer.
        draft = service.repo.get(draft_id)
        _videos(draft)[0].content_payload.video_brief = None
        service.repo.save(draft)
        artifact_id = "vid_1"

    res = client.post(
        f"/api/v1/drafts/{draft_id}/nodes/{node_id}/video-lessons",
        json={"max_duration_seconds": 30, "artifact_id": artifact_id},
        headers={"X-User-Id": "doc_1"},
    )

    assert res.status_code >= 400
    assert generator.calls == []


def test_redo_guide_is_refused_once_the_final_video_is_uploaded(guide_only):
    client, service, materials, generator, draft_id, node_id = guide_only
    video = materials.save(VIDEO, "clase.mp4", MaterialRole.FINAL, "doc_1", target_artifact_id="vid_1")
    service.attach_final_material(draft_id, video.material_id, "doc_1")

    res = client.post(
        f"/api/v1/drafts/{draft_id}/nodes/{node_id}/video-lessons",
        json={"max_duration_seconds": 30, "artifact_id": "vid_1"},
        headers={"X-User-Id": "doc_1"},
    )

    assert res.status_code >= 400 and "video final" in res.text
    assert generator.calls == []
