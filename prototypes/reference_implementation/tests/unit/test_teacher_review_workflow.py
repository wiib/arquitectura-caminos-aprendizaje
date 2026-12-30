"""
Pruebas del flujo de revisión docente, material de referencia/manual y guía de video manual.
"""

import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.dependencies import (
    get_current_user,
    get_generation_service,
    get_material_store,
    get_retriever,
    get_review_service,
)
from src.cloud_generation_service.governance import (
    ApprovalBlockedError,
    DraftRepository,
    InvalidTransitionError,
    MaterialStore,
    ReviewService,
)
from src.cloud_generation_service.llm.tiered_generation import TieredGenerationService
from src.cloud_generation_service.main import app
from src.cloud_generation_service.packaging.bundle_packager import BundlePackager
from src.shared.models import (
    ArtifactType,
    ContentOrigin,
    MaterialRole,
    ReviewAction,
    ReviewStatus,
    VideoProductionBrief,
)
from src.shared.tiering import AllTiersFailedError

BRIEF_JSON = {
    "title": "La balanza y las ecuaciones",
    "learning_objective": "Resolver ecuaciones de primer grado con una incógnita",
    "total_duration_seconds": 40,
    "script_summary": "Una balanza en equilibrio muestra por qué restamos en ambos lados.",
    "scenes": [
        {"scene_number": 1, "duration_seconds": 20, "narration": "Imagina una balanza equilibrada.",
         "visual_description": "Balanza con cajas", "generation_prompt": "Una balanza antigua de dos platos en equilibrio, estilo animación 2D."},
        {"scene_number": 2, "duration_seconds": 20, "narration": "Quitamos lo mismo de ambos lados.",
         "visual_description": "Se retiran 3 manzanas", "generation_prompt": "Manos retirando tres manzanas de cada plato, estilo animación 2D."},
    ],
    "production_steps": ["Abrir la herramienta", "Generar escena 1", "Generar escena 2", "Montar y exportar MP4"],
}


@pytest.fixture
def workspace():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        materials = MaterialStore(root / "materials", max_upload_mb=1)
        service = ReviewService(DraftRepository(root / "drafts"), materials, bundles_dir=root / "bundles")
        yield service, materials, root


def _draft(service, bundle, owner="doc_1"):
    return service.create_draft(owner, bundle, {"subject": "MATHEMATICS"}, {"model_used": "x"})


# ------------------------------------------------------------------ revisión
def test_new_draft_is_pending_and_not_packaged(workspace, sample_math_bundle):
    service, _, root = workspace
    draft = _draft(service, sample_math_bundle)
    assert draft.status == ReviewStatus.PENDING_REVIEW
    assert not list((root / "bundles").glob("*.bundle"))


def test_approve_packages_bundle_with_approval_trace(workspace, sample_math_bundle):
    service, _, root = workspace
    draft = _draft(service, sample_math_bundle)
    approved = service.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)

    assert approved.status == ReviewStatus.APPROVED
    assert approved.published_sha256 and len(approved.published_sha256) == 64
    files = list((root / "bundles").glob("*.bundle"))
    assert len(files) == 1
    assert BundlePackager.verify_bundle_integrity(files[0])[0] is True


def test_reject_requires_comment_and_is_terminal(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    with pytest.raises(ValueError):
        service.review(draft.draft_id, "doc_1", ReviewAction.REJECT, comment="  ")
    rejected = service.review(draft.draft_id, "doc_1", ReviewAction.REJECT, comment="No alineado al currículo")
    assert rejected.status == ReviewStatus.REJECTED
    with pytest.raises(InvalidTransitionError):
        service.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)


def test_request_changes_then_edit_returns_to_pending_and_marks_origin(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    service.review(draft.draft_id, "doc_1", ReviewAction.REQUEST_CHANGES, "Simplificar el texto del nodo 1")

    # No se puede aprobar mientras haya cambios pendientes
    with pytest.raises(InvalidTransitionError):
        service.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)

    edited = draft.bundle.model_copy(deep=True)
    edited.nodes[0].artifacts[0].content_payload.text_content = "Texto simplificado por la docente para el grado."
    result = service.edit_bundle(draft.draft_id, "doc_1", edited)

    assert result.status == ReviewStatus.PENDING_REVIEW
    assert result.bundle.nodes[0].artifacts[0].origin == ContentOrigin.TEACHER_EDITED
    assert result.bundle.nodes[0].artifacts[0].content_payload.text_content.startswith("Texto simplificado")


def test_regeneration_applies_instructions_bumps_version_and_keeps_manual_work(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    first_artifact = draft.bundle.nodes[0].artifacts[0]
    first_artifact.origin = ContentOrigin.TEACHER_MANUAL
    service.repo.save(draft)

    with pytest.raises(InvalidTransitionError):  # sin solicitud previa no se regenera
        service.regenerate(draft.draft_id, lambda d, i, s: (sample_math_bundle, {}))

    service.review(draft.draft_id, "doc_1", ReviewAction.REQUEST_REGENERATION, "Agregar más ejemplos")
    seen = {}

    def fake_regen(d, instructions, scope):
        seen["instructions"] = instructions
        seen["scope"] = scope
        fresh = sample_math_bundle.model_copy(deep=True)
        fresh.nodes[0].artifacts[0].content_payload.text_content = "Contenido nuevo de la IA que no debe pisar lo manual."
        fresh.nodes[0].artifacts[0].origin = ContentOrigin.AI_GENERATED
        return fresh, {"model_used": "y"}

    result = service.regenerate(draft.draft_id, fake_regen)
    assert seen["instructions"] == "Agregar más ejemplos"
    assert result.status == ReviewStatus.PENDING_REVIEW
    assert result.bundle.version == 2 and result.regeneration_count == 1
    assert result.bundle.nodes[0].artifacts[0].origin == ContentOrigin.TEACHER_MANUAL  # material manual protegido


def test_history_records_every_decision(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    service.review(draft.draft_id, "doc_1", ReviewAction.REQUEST_CHANGES, "ajustar")
    service.review(draft.draft_id, "doc_2", ReviewAction.REJECT, "no procede")
    history = service.repo.get(draft.draft_id).review_history
    assert [(r.reviewer_id, r.action) for r in history] == [
        ("doc_1", ReviewAction.REQUEST_CHANGES), ("doc_2", ReviewAction.REJECT)
    ]


def test_drafts_list_exposes_inbox_summary_fields(workspace, sample_math_bundle):
    """La bandeja del portal (D-06) y la vista de publicación (D-11) necesitan más que título y estado."""
    service, materials, _ = workspace
    draft = _draft(service, sample_math_bundle)
    service.review(draft.draft_id, "doc_1", ReviewAction.REQUEST_CHANGES, "ajustar título del nodo")

    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    try:
        client = TestClient(app)
        res = client.get("/api/v1/drafts", headers={"X-User-Id": "doc_1"})
        assert res.status_code == 200, res.text
        item = res.json()[0]

        assert item["bundle_id"] == draft.bundle.bundle_id
        assert item["subject"] == "MATHEMATICS"
        assert item["grade_level"] == "EGB_SUPERIOR_9NO"
        assert item["bloom_target"] == "APPLY"
        assert item["node_count"] == len(sample_math_bundle.nodes)
        assert item["artifact_count"] == sum(len(n.artifacts) for n in sample_math_bundle.nodes)
        assert item["reference_material_count"] == 0
        assert item["last_decision"]["action"] == "REQUEST_CHANGES"
        assert item["last_decision"]["reviewer_id"] == "doc_1"
        assert item["last_decision"]["comment"] == "ajustar título del nodo"
        assert item["owner_id"] == "doc_1"
        assert item["published_sha256"] is None
    finally:
        app.dependency_overrides.clear()


def test_requested_artifact_types_reach_the_generation_prompt(workspace, sample_math_bundle):
    """Paso 4 del asistente (D-04): los tipos de artefacto elegidos deben influir en la generación."""
    service, materials, _ = workspace
    captured = {}

    class CapturingGenerator:
        def generate_bundle(self, messages, model_preference=None, temperature=None, previous=None, prompt_version=None):
            captured["user"] = messages[-1]["content"]
            return sample_math_bundle.model_copy(deep=True), {"tier_used": "BACK"}

    class FakeRetriever:
        def retrieve_context(self, objective, top_k=3, **kwargs):
            return {"query_objective": objective, "retrieved_fragments": []}

    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    app.dependency_overrides[get_generation_service] = lambda: CapturingGenerator()
    app.dependency_overrides[get_retriever] = lambda: FakeRetriever()
    try:
        client = TestClient(app)
        res = client.post(
            "/api/v1/curriculum/generate-learning-path",
            headers={"X-User-Id": "doc_1"},
            json={
                "learning_objective": "Resolver ecuaciones de primer grado con una incógnita en Q.",
                "requested_artifact_types": ["THEORETICAL_EXPLANATION", "FORMATIVE_ASSESSMENT"],
            },
        )
        assert res.status_code == 201, res.text
        assert service.repo.get(res.json()["draft_id"]).generation_request["requested_artifact_types"] == [
            "THEORETICAL_EXPLANATION",
            "FORMATIVE_ASSESSMENT",
        ]
    finally:
        app.dependency_overrides.clear()

    assert "THEORETICAL_EXPLANATION" in captured["user"]
    assert "FORMATIVE_ASSESSMENT" in captured["user"]


def test_generated_bundle_identity_is_assigned_by_the_server(workspace, sample_math_bundle):
    """El modelo copia `bundle_id`/`version` del ejemplo few-shot: el servicio no debe aceptarlos."""
    service, materials, _ = workspace
    demo_id = "a1b2c3d4-e5f6-4a5b-8c9d-0e1f2a3b4c5d"
    echoed = sample_math_bundle.model_copy(deep=True)
    echoed.bundle_id = demo_id
    echoed.version = 3

    class EchoGenerator:
        def generate_bundle(self, messages, model_preference=None, temperature=None, previous=None, prompt_version=None):
            return echoed.model_copy(deep=True), {"tier_used": "BACK"}

    class FakeRetriever:
        def retrieve_context(self, objective, top_k=3, **kwargs):
            return {"query_objective": objective, "retrieved_fragments": []}

    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    app.dependency_overrides[get_generation_service] = lambda: EchoGenerator()
    app.dependency_overrides[get_retriever] = lambda: FakeRetriever()
    try:
        client = TestClient(app)
        res = client.post(
            "/api/v1/curriculum/generate-learning-path",
            headers={"X-User-Id": "doc_1"},
            json={"learning_objective": "Resolver ecuaciones de primer grado con una incógnita en Q."},
        )
        assert res.status_code == 201, res.text
        body = res.json()
    finally:
        app.dependency_overrides.clear()

    assert body["bundle_id"] != demo_id
    assert str(uuid.UUID(body["bundle_id"])) == body["bundle_id"]
    draft = service.repo.get(body["draft_id"])
    assert draft.bundle.bundle_id == body["bundle_id"] and draft.bundle.version == 1


# ------------------------------------------------------------------ material manual
def test_final_text_material_replaces_ai_content(workspace, sample_math_bundle):
    service, materials, _ = workspace
    draft = _draft(service, sample_math_bundle)
    art_id = draft.bundle.nodes[0].artifacts[0].artifact_id
    m = materials.save("Explicación definitiva escrita por la docente del curso.".encode(), "def.txt",
                       MaterialRole.FINAL, "doc_1", target_artifact_id=art_id)
    result = service.attach_final_material(draft.draft_id, m.material_id, "doc_1")

    art = result.bundle.nodes[0].artifacts[0]
    assert art.origin == ContentOrigin.TEACHER_MANUAL
    assert art.content_payload.text_content.startswith("Explicación definitiva")


def test_final_material_requires_target_artifact_and_respects_size_limit(workspace):
    _, materials, _ = workspace
    with pytest.raises(ValueError):
        materials.save(b"x", "a.pdf", MaterialRole.FINAL, "doc_1")
    from src.cloud_generation_service.governance import MaterialTooLargeError
    with pytest.raises(MaterialTooLargeError):
        materials.save(b"0" * (2 * 1024 * 1024), "big.mp4", MaterialRole.REFERENCE, "doc_1")


def test_reference_material_feeds_generation_context_and_sanitizes_filename(workspace):
    _, materials, _ = workspace
    m = materials.save("Apuntes: la balanza mantiene el equilibrio.".encode(), "../../etc/apuntes.txt",
                       MaterialRole.REFERENCE, "doc_1")
    assert m.filename == "apuntes.txt"
    assert "balanza" in materials.reference_context([m.material_id])


# ------------------------------------------------------------------ video manual
def test_video_lesson_blocks_approval_until_final_video_is_uploaded(workspace, sample_math_bundle):
    service, materials, root = workspace
    draft = _draft(service, sample_math_bundle)
    node_id = draft.bundle.nodes[0].node_id
    brief = VideoProductionBrief.model_validate(BRIEF_JSON)
    draft = service.add_video_lesson(draft.draft_id, node_id, brief, artifact_id="vid_1")

    video_art = next(a for a in draft.bundle.nodes[0].artifacts if a.artifact_id == "vid_1")
    assert video_art.artifact_type == ArtifactType.VIDEO_LESSON
    assert video_art.content_payload.video_brief.recommended_tool == "Google Flow"

    with pytest.raises(ApprovalBlockedError) as err:
        service.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)
    assert "vid_1" in err.value.reasons[0]

    video = materials.save(b"\x00\x00\x00\x18ftypmp42" + b"0" * 64, "clase.mp4", MaterialRole.FINAL, "doc_1",
                           target_artifact_id="vid_1")
    service.attach_final_material(draft.draft_id, video.material_id, "doc_1")
    approved = service.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)

    assert approved.status == ReviewStatus.APPROVED
    import zipfile
    bundle_file = next((root / "bundles").glob("*.bundle"))
    with zipfile.ZipFile(bundle_file) as zf:
        assert any(n.startswith("media/") and n.endswith("clase.mp4") for n in zf.namelist())
    assert BundlePackager.verify_bundle_integrity(bundle_file)[0] is True


def test_video_brief_markdown_contains_script_steps_and_prompts():
    from src.cloud_generation_service.llm.video_brief_prompt import render_brief_markdown
    md = render_brief_markdown(VideoProductionBrief.model_validate(BRIEF_JSON))
    assert "Escena 1" in md and "Prompt para la herramienta" in md and "1. Abrir la herramienta" in md


# ------------------------------------------------------------------ generación por niveles
class _FakeClient:
    def __init__(self, configured=True, fail=False, payload=None, model="fake"):
        self._configured, self.fail, self.payload, self.model = configured, fail, payload, model
        self.calls = 0

    def is_configured(self):
        return self._configured

    def invoke_structured_generation(self, messages):
        self.calls += 1
        if self.fail:
            raise ConnectionError("down")
        return self.payload, {"total_tokens": 10, "generation_time_ms": 5, "model": self.model}


def test_generation_prefers_back_and_does_not_touch_cloud():
    back, cloud = _FakeClient(payload=BRIEF_JSON, model="back"), _FakeClient(payload=BRIEF_JSON, model="cloud")
    svc = TieredGenerationService(back_client_factory=lambda: back, cloud_client_factory=lambda m=None: cloud)
    brief, metrics = svc.generate_video_brief([{"role": "user", "content": "x"}])
    assert metrics["tier_used"] == "BACK" and cloud.calls == 0
    assert brief.title == BRIEF_JSON["title"]


def test_video_brief_repairs_malformed_json_on_the_same_tier():
    from src.cloud_generation_service.llm.base import MalformedStructuredResponseError

    class _MalformedOnceClient(_FakeClient):
        def invoke_structured_generation(self, messages):
            self.calls += 1
            if self.calls == 1:
                raise MalformedStructuredResponseError("JSON malformado.", '{"title": ', {"total_tokens": 10})
            self.last_messages = list(messages)
            return self.payload, {"total_tokens": 10, "generation_time_ms": 5, "model": self.model}

    back, cloud = _MalformedOnceClient(payload=BRIEF_JSON, model="back"), _FakeClient(payload=BRIEF_JSON)
    svc = TieredGenerationService(back_client_factory=lambda: back, cloud_client_factory=lambda m=None: cloud)
    brief, metrics = svc.generate_video_brief([{"role": "user", "content": "x"}])
    assert metrics["tier_used"] == "BACK" and metrics["regeneration_attempts"] == 2 and cloud.calls == 0
    assert back.last_messages[-2] == {"role": "assistant", "content": '{"title": '}
    assert brief.title == BRIEF_JSON["title"]


def test_generation_escalates_to_cloud_when_back_is_down_or_unconfigured():
    cloud = _FakeClient(payload=BRIEF_JSON, model="cloud")
    for back in (_FakeClient(fail=True), _FakeClient(configured=False)):
        svc = TieredGenerationService(back_client_factory=lambda b=back: b, cloud_client_factory=lambda m=None: cloud)
        _, metrics = svc.generate_video_brief([{"role": "user", "content": "x"}])
        assert metrics["tier_used"] == "CLOUD"


def test_generation_fails_with_trace_when_no_tier_available():
    svc = TieredGenerationService(
        back_client_factory=lambda: _FakeClient(configured=False),
        cloud_client_factory=lambda m=None: _FakeClient(configured=False),
    )
    with pytest.raises(AllTiersFailedError):
        svc.generate_video_brief([{"role": "user", "content": "x"}])


# ------------------------------------------------------------------ API
def test_api_end_to_end_review_flow(workspace, sample_math_bundle):
    service, materials, _ = workspace

    class FakeGenerator:
        def generate_bundle(self, messages, model_preference=None, temperature=None, previous=None, prompt_version=None):
            return sample_math_bundle.model_copy(deep=True), {"tier_used": "BACK"}

    class FakeRetriever:
        def retrieve_context(self, objective, top_k=3, **kwargs):
            return {"query_objective": objective, "retrieved_fragments": []}

    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    app.dependency_overrides[get_generation_service] = lambda: FakeGenerator()
    app.dependency_overrides[get_retriever] = lambda: FakeRetriever()
    try:
        client = TestClient(app)
        h = {"X-User-Id": "doc_1"}

        # Sin identidad: 401
        assert client.get("/api/v1/drafts").status_code == 401

        # Subir referencia
        up = client.post("/api/v1/materials", headers=h, data={"role": "REFERENCE"},
                         files={"file": ("apuntes.txt", "La balanza ilustra la igualdad.".encode(), "text/plain")})
        assert up.status_code == 201
        mid = up.json()["material_id"]

        # Generar -> borrador pendiente (nunca bundle descargable)
        gen = client.post("/api/v1/curriculum/generate-learning-path", headers=h, json={
            "learning_objective": "Resolver ecuaciones de primer grado con una incógnita en Q.",
            "reference_material_ids": [mid],
            "reviewer_ids": ["coordinador_1"],
        })
        assert gen.status_code == 201, gen.text
        draft_id = gen.json()["draft_id"]
        assert gen.json()["status"] == "PENDING_REVIEW"
        assert client.get(f"/api/v1/curriculum/bundles/{gen.json()['bundle_id']}/download").status_code == 404

        # Otro usuario no puede revisar
        assert client.post(f"/api/v1/drafts/{draft_id}/review", headers={"X-User-Id": "intruso"},
                           json={"action": "APPROVE"}).status_code == 403

        # Rechazar sin comentario: 422
        assert client.post(f"/api/v1/drafts/{draft_id}/review", headers=h,
                           json={"action": "REJECT"}).status_code == 422

        # Un responsable designado sí puede aprobar (distinto del propietario)
        ok = client.post(f"/api/v1/drafts/{draft_id}/review", headers={"X-User-Id": "coordinador_1"},
                         json={"action": "APPROVE"})
        assert ok.status_code == 200 and ok.json()["status"] == "APPROVED"

        # Estado terminal: segunda decisión -> 409
        assert client.post(f"/api/v1/drafts/{draft_id}/review", headers=h,
                           json={"action": "REJECT", "comment": "tarde"}).status_code == 409
    finally:
        app.dependency_overrides.clear()
