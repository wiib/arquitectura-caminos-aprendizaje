"""
Imágenes de los espacios MEDIA (ADR-015, RF-29, M1): almacén y validación de archivos, acciones del docente,
bloqueo de la aprobación, empaquetado bajo `media/` y reglas de regeneración. Sin proveedor real: un
generador falso devuelve PNG mínimos (invariante 10).
"""

import io
import json
import struct
import tempfile
import zipfile
import zlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.dependencies import (
    get_current_user,
    get_image_generator,
    get_media_service,
    get_review_service,
)
from src.cloud_generation_service.config import settings
from src.cloud_generation_service.governance import (
    ApprovalBlockedError,
    DraftRepository,
    InvalidTransitionError,
    MaterialStore,
    MediaConflictError,
    MediaFileError,
    MediaGenerationUnavailableError,
    MediaNotFoundError,
    MediaProviderError,
    MediaService,
    MediaStore,
    ReviewService,
    ScopeViolationError,
)
from src.cloud_generation_service.llm.image_base import GeneratedImage, ImageGenerationError
from src.cloud_generation_service.llm.image_prompt import IMAGE_PROMPT_VERSION
from src.cloud_generation_service.main import app
from src.shared.models import (
    ContentOrigin,
    MediaAssetStatus,
    MediaBlock,
    MediaEventAction,
    MediaKind,
    ReviewAction,
    ReviewScopeMode,
    ReviewStatus,
)

ARTIFACT = "art_01_intro"
SLOT_A = f"{ARTIFACT}_b02"
SLOT_B = f"{ARTIFACT}_b04"


def make_png(width: int = 4, height: int = 3, shade: int = 0) -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        crc = zlib.crc32(kind + body) & 0xFFFFFFFF
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", crc)

    raw = b"".join(b"\x00" + bytes([shade % 256, 80, 160]) * width for _ in range(height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


class FakeImageGenerator:
    def __init__(self):
        self.prompts = []
        self.fail = False

    def generate(self, prompt: str) -> GeneratedImage:
        if self.fail:
            raise ImageGenerationError("cuota agotada")
        self.prompts.append(prompt)
        return GeneratedImage(
            data=make_png(shade=len(self.prompts)), provider="fake", model="fake-image-1",
            estimated_cost_usd=0.014, latency_seconds=1.5,
        )


def with_slots(bundle):
    """Dos espacios de imagen en la explicación del primer nodo (sobre una copia: la fixture se comparte)."""
    bundle = bundle.model_copy(deep=True)
    payload = bundle.nodes[0].artifacts[0].content_payload
    payload.blocks = [
        {"kind": "TEXT", "block_id": f"{ARTIFACT}_b01", "role": "EXPLANATION", "text": "Una balanza se equilibra."},
        {
            "kind": "MEDIA", "block_id": SLOT_A, "media_kind": "IMAGE",
            "request": {"description": "Una balanza de dos platos en equilibrio.", "purpose": "Mostrar la igualdad."},
            "accessibility": {"alt_text": "Balanza en equilibrio.", "long_description": "Dos platos a la misma altura."},
        },
        {"kind": "TEXT", "block_id": f"{ARTIFACT}_b03", "role": "EXPLANATION", "text": "Lo mismo vale en una ecuación."},
        {
            "kind": "MEDIA", "block_id": SLOT_B, "media_kind": "IMAGE",
            "request": {"description": "Una ecuación escrita junto a una balanza.", "purpose": "Relacionar ambas ideas."},
            "accessibility": {"alt_text": "Ecuación y balanza.", "long_description": "Una ecuación junto a una balanza."},
        },
    ]
    return type(bundle).model_validate(bundle.model_dump(mode="json"))


@pytest.fixture
def media_env(sample_math_bundle):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        store = MediaStore(root / "media")
        reviews = ReviewService(
            DraftRepository(root / "drafts"), MaterialStore(root / "materials", max_upload_mb=1),
            bundles_dir=root / "bundles", media=store,
        )
        generator = FakeImageGenerator()
        service = MediaService(reviews, store, generator)
        draft = reviews.create_draft("doc_1", with_slots(sample_math_bundle), {"subject": "MATHEMATICS"}, {})
        yield service, reviews, store, generator, draft, root


def slot(reviews, draft_id, block_id) -> MediaBlock:
    bundle = reviews.repo.get(draft_id).bundle
    blocks = bundle.nodes[0].artifacts[0].content_payload.blocks
    return next(b for b in blocks if b.block_id == block_id)


# ---------------------------------------------------------------------------
# Almacén y validación de archivos
# ---------------------------------------------------------------------------

def test_store_reads_png_dimensions_and_hashes_the_file(media_env):
    _, _, store, _, draft, _ = media_env
    data = make_png(40, 30)

    asset = store.add(data, draft_id=draft.draft_id, artifact_id=ARTIFACT, block_id=SLOT_A,
                      origin=ContentOrigin.TEACHER_MANUAL, status=MediaAssetStatus.ACCEPTED, created_by="doc_1")

    assert (asset.mime_type, asset.width, asset.height, asset.filename) == ("image/png", 40, 30, "image.png")
    assert asset.size_bytes == len(data) and len(asset.sha256) == 64
    assert store.read_bytes(store.get(asset.asset_id)) == data


def test_store_reads_jpeg_and_webp_headers(media_env):
    _, _, store, _, draft, _ = media_env
    jpeg = b"\xff\xd8\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00" + b"\x00" * 9 + b"\xff\xc0" + struct.pack(
        ">HBHHB", 11, 8, 120, 200, 3) + b"\x00" * 10
    webp_vp8x = b"RIFF" + struct.pack("<I", 22) + b"WEBPVP8X" + struct.pack("<I", 10) + b"\x00" * 4 + (
        (299).to_bytes(3, "little") + (149).to_bytes(3, "little"))
    for data, mime, size in ((jpeg, "image/jpeg", (200, 120)), (webp_vp8x, "image/webp", (300, 150))):
        asset = store.add(data, draft_id=draft.draft_id, artifact_id=ARTIFACT, block_id=SLOT_A,
                          origin=ContentOrigin.TEACHER_MANUAL, status=MediaAssetStatus.ACCEPTED, created_by="doc_1")
        assert (asset.mime_type, asset.width, asset.height) == (mime, *size)


@pytest.mark.parametrize("data, message", [
    (b"", "vacío"),
    (b"GIF89a" + b"\x00" * 40, "PNG, JPEG o WebP"),
    (b"no soy una imagen", "PNG, JPEG o WebP"),
    (b"%PDF-1.7 " + b"\x00" * 40, "PNG, JPEG o WebP"),
])
def test_store_rejects_other_formats(media_env, data, message):
    _, _, store, _, draft, _ = media_env
    with pytest.raises(MediaFileError, match=message):
        store.add(data, draft_id=draft.draft_id, artifact_id=ARTIFACT, block_id=SLOT_A,
                  origin=ContentOrigin.TEACHER_MANUAL, status=MediaAssetStatus.ACCEPTED, created_by="doc_1")


def test_store_enforces_edge_and_size_limits(media_env):
    _, _, store, _, draft, root = media_env
    small = MediaStore(root / "small", max_image_mb=1, max_edge_px=64)
    args = dict(draft_id=draft.draft_id, artifact_id=ARTIFACT, block_id=SLOT_A,
                origin=ContentOrigin.TEACHER_MANUAL, status=MediaAssetStatus.ACCEPTED, created_by="doc_1")

    with pytest.raises(MediaFileError, match="64 px"):
        small.add(make_png(65, 10), **args)
    with pytest.raises(MediaFileError, match="1 MB"):
        small.add(make_png(8, 8) + b"\x00" * (1024 * 1024), **args)
    small.add(make_png(64, 64), **args)


def test_store_refuses_path_like_asset_ids(media_env):
    _, _, store, *_ = media_env
    with pytest.raises(MediaNotFoundError):
        store.get("../drafts")


# ---------------------------------------------------------------------------
# Acciones del docente
# ---------------------------------------------------------------------------

def test_generate_creates_a_pending_asset_with_provenance_and_history(media_env):
    service, reviews, store, generator, draft, _ = media_env

    asset = service.generate(draft.draft_id, SLOT_A, "doc_1")

    assert asset.status == MediaAssetStatus.PENDING_REVIEW and asset.origin == ContentOrigin.AI_GENERATED
    assert asset.provenance.provider == "fake" and asset.provenance.prompt_version == IMAGE_PROMPT_VERSION
    assert len(asset.provenance.prompt_sha256) == 64 and asset.provenance.estimated_cost_usd == 0.014
    assert slot(reviews, draft.draft_id, SLOT_A).asset.asset_id == asset.asset_id
    assert slot(reviews, draft.draft_id, SLOT_B).asset is None
    # El prompt lo arma el servidor con la petición del espacio, el nodo y el nivel.
    assert "balanza de dos platos" in generator.prompts[0] and "Balanza e Igualdad" in generator.prompts[0]
    assert "EGB_SUPERIOR_9NO" in generator.prompts[0] and "No incluyas texto" in generator.prompts[0]
    saved = reviews.repo.get(draft.draft_id)
    assert [(e.actor_id, e.action, e.block_id) for e in saved.media_events] == [("doc_1", MediaEventAction.GENERATED, SLOT_A)]
    assert reviews.repo.list_versions(draft.draft_id)[0]["reason"] == "imagen generada"


def test_generate_another_rejects_the_previous_one_but_keeps_it(media_env):
    service, reviews, store, _, draft, _ = media_env
    first = service.generate(draft.draft_id, SLOT_A, "doc_1")

    second = service.generate(draft.draft_id, SLOT_A, "doc_1")

    assert store.get(first.asset_id).status == MediaAssetStatus.REJECTED
    assert store.read_bytes(store.get(first.asset_id)) != store.read_bytes(second)
    assert slot(reviews, draft.draft_id, SLOT_A).asset.asset_id == second.asset_id
    actions = [e.action for e in reviews.repo.get(draft.draft_id).media_events]
    assert actions == [MediaEventAction.GENERATED, MediaEventAction.REJECTED, MediaEventAction.GENERATED]


def test_accept_only_applies_to_a_pending_image(media_env):
    service, reviews, store, _, draft, _ = media_env
    asset = service.generate(draft.draft_id, SLOT_A, "doc_1")

    accepted = service.accept(draft.draft_id, asset.asset_id, "doc_1")

    assert accepted.status == MediaAssetStatus.ACCEPTED and accepted.decided_by == "doc_1" and accepted.decided_at
    with pytest.raises(MediaConflictError):
        service.accept(draft.draft_id, asset.asset_id, "doc_1")


def test_upload_is_accepted_teacher_material_and_replaces_a_generated_image(media_env):
    service, reviews, store, _, draft, _ = media_env
    generated = service.generate(draft.draft_id, SLOT_A, "doc_1")

    uploaded = service.upload(draft.draft_id, SLOT_A, make_png(shade=9), "doc_1")

    assert uploaded.origin == ContentOrigin.TEACHER_MANUAL and uploaded.status == MediaAssetStatus.ACCEPTED
    assert uploaded.provenance is None
    assert store.get(generated.asset_id).status == MediaAssetStatus.REJECTED
    assert slot(reviews, draft.draft_id, SLOT_A).asset.asset_id == uploaded.asset_id


def test_generate_over_a_teacher_image_requires_removing_it_first(media_env):
    service, reviews, store, _, draft, _ = media_env
    uploaded = service.upload(draft.draft_id, SLOT_A, make_png(), "doc_1")

    with pytest.raises(MediaConflictError, match="quítela"):
        service.generate(draft.draft_id, SLOT_A, "doc_1")

    removed = service.remove(draft.draft_id, SLOT_A, "doc_1")
    assert removed.status == MediaAssetStatus.REMOVED and store.read_bytes(removed)  # se conserva el archivo
    assert slot(reviews, draft.draft_id, SLOT_A).asset is None
    assert service.generate(draft.draft_id, SLOT_A, "doc_1").status == MediaAssetStatus.PENDING_REVIEW
    assert store.get(uploaded.asset_id).status == MediaAssetStatus.REMOVED


def test_remove_needs_an_image_in_the_slot(media_env):
    service, _, _, _, draft, _ = media_env
    with pytest.raises(MediaConflictError, match="no tiene imagen"):
        service.remove(draft.draft_id, SLOT_A, "doc_1")


def test_invalid_slots_and_files_are_rejected_without_changing_the_draft(media_env):
    service, reviews, _, _, draft, _ = media_env
    revision = reviews.repo.get(draft.draft_id).revision

    with pytest.raises(ValueError, match="no tiene un espacio"):
        service.generate(draft.draft_id, f"{ARTIFACT}_b01", "doc_1")  # es un TEXT
    with pytest.raises(ValueError, match="no tiene un espacio"):
        service.upload(draft.draft_id, "inexistente", make_png(), "doc_1")
    with pytest.raises(MediaFileError):
        service.upload(draft.draft_id, SLOT_A, b"texto", "doc_1")
    assert reviews.repo.get(draft.draft_id).revision == revision


def test_video_slot_is_not_an_image_slot(media_env):
    service, reviews, _, _, draft, _ = media_env
    saved = reviews.repo.get(draft.draft_id)
    video = next(b for b in saved.bundle.nodes[0].artifacts[0].content_payload.blocks if b.block_id == SLOT_B)
    video.media_kind = MediaKind.VIDEO
    reviews.repo.save(saved)

    with pytest.raises(ValueError, match="de video"):
        service.generate(draft.draft_id, SLOT_B, "doc_1")


def test_generation_needs_an_adapter_and_reports_provider_failures(media_env):
    service, reviews, store, generator, draft, _ = media_env
    generator.fail = True
    with pytest.raises(MediaProviderError, match="cuota"):
        service.generate(draft.draft_id, SLOT_A, "doc_1")
    assert slot(reviews, draft.draft_id, SLOT_A).asset is None and store.list(draft.draft_id) == []

    with pytest.raises(MediaGenerationUnavailableError):
        MediaService(reviews, store, None).generate(draft.draft_id, SLOT_A, "doc_1")
    # Subir sigue disponible sin proveedor.
    assert MediaService(reviews, store, None).upload(draft.draft_id, SLOT_A, make_png(), "doc_1")


def test_actions_are_blocked_once_the_draft_is_not_editable(media_env):
    service, reviews, _, _, draft, _ = media_env
    reviews.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)

    with pytest.raises(InvalidTransitionError):
        service.generate(draft.draft_id, SLOT_A, "doc_1")
    with pytest.raises(InvalidTransitionError):
        service.upload(draft.draft_id, SLOT_A, make_png(), "doc_1")


def test_an_asset_of_another_draft_is_not_found(media_env, sample_math_bundle):
    service, reviews, _, _, draft, _ = media_env
    other = reviews.create_draft("doc_1", with_slots(sample_math_bundle), {"subject": "MATHEMATICS"}, {})
    asset = service.generate(other.draft_id, SLOT_A, "doc_1")

    with pytest.raises(MediaNotFoundError):
        service.accept(draft.draft_id, asset.asset_id, "doc_1")
    with pytest.raises(MediaNotFoundError):
        service.read_file(draft.draft_id, asset.asset_id)


def test_manual_edit_cannot_change_a_slot_file(media_env):
    service, reviews, _, _, draft, _ = media_env
    asset = service.generate(draft.draft_id, SLOT_A, "doc_1")
    edited = reviews.repo.get(draft.draft_id).bundle.model_copy(deep=True)
    for block in edited.nodes[0].artifacts[0].content_payload.blocks:
        if block.block_id == SLOT_A:
            block.asset = None

    with pytest.raises(ValueError, match="no se puede cambiar"):
        reviews.edit_bundle(draft.draft_id, "doc_1", edited)
    assert slot(reviews, draft.draft_id, SLOT_A).asset.asset_id == asset.asset_id


# ---------------------------------------------------------------------------
# Aprobación y empaquetado
# ---------------------------------------------------------------------------

def test_approval_is_blocked_while_an_image_is_pending(media_env):
    service, reviews, _, _, draft, _ = media_env
    service.generate(draft.draft_id, SLOT_A, "doc_1")

    with pytest.raises(ApprovalBlockedError) as blocked:
        reviews.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)

    assert any(SLOT_A in reason and "pendiente de revisión" in reason for reason in blocked.value.reasons)
    assert reviews.repo.get(draft.draft_id).status == ReviewStatus.PENDING_REVIEW


def test_approval_packages_accepted_images_with_checksums_and_omits_empty_slots(media_env):
    service, reviews, store, _, draft, root = media_env
    asset = service.generate(draft.draft_id, SLOT_A, "doc_1")
    service.accept(draft.draft_id, asset.asset_id, "doc_1")  # SLOT_B queda sin imagen

    approved = reviews.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)

    assert approved.status == ReviewStatus.APPROVED
    (bundle_file,) = (root / "bundles").glob("*.bundle")
    with zipfile.ZipFile(bundle_file) as zf:
        manifest = json.loads(zf.read("manifest.json"))
        path = f"media/{asset.asset_id}.png"
        assert path in zf.namelist()
        assert manifest["file_checksums"][path] == asset.sha256
        assert manifest["media_assets"][asset.asset_id] == {
            "path": path, "mime_type": "image/png", "sha256": asset.sha256, "size_bytes": asset.size_bytes,
            "width": asset.width, "height": asset.height, "origin": "AI_GENERATED",
        }
        packaged = json.loads(zf.read(f"artifacts/{ARTIFACT}.json"))["content_payload"]["blocks"]
    assert [b["block_id"] for b in packaged] == [f"{ARTIFACT}_b01", SLOT_A, f"{ARTIFACT}_b03"]
    # El borrador conserva el espacio vacío: solo el paquete lo omite.
    assert slot(reviews, draft.draft_id, SLOT_B) is not None
    assert BundlePackagerVerify.ok(bundle_file)


class BundlePackagerVerify:
    @staticmethod
    def ok(path) -> bool:
        from src.cloud_generation_service.packaging.bundle_packager import BundlePackager
        return BundlePackager.verify_bundle_integrity(path)[0]


def test_a_bundle_without_images_keeps_the_previous_shape(media_env, sample_math_bundle):
    _, reviews, _, _, _, root = media_env
    plain = reviews.create_draft("doc_1", sample_math_bundle, {"subject": "MATHEMATICS"}, {})

    reviews.review(plain.draft_id, "doc_1", ReviewAction.APPROVE)

    (bundle_file,) = (root / "bundles").glob("*.bundle")
    with zipfile.ZipFile(bundle_file) as zf:
        assert json.loads(zf.read("manifest.json"))["media_assets"] == {}
        assert not [n for n in zf.namelist() if n.startswith("media/")]


def test_image_budget_blocks_the_approval(media_env, monkeypatch):
    service, reviews, _, _, draft, _ = media_env
    asset = service.generate(draft.draft_id, SLOT_A, "doc_1")
    service.accept(draft.draft_id, asset.asset_id, "doc_1")
    monkeypatch.setattr(settings, "media_max_bundle_images_mb", 0)

    with pytest.raises(ApprovalBlockedError) as blocked:
        reviews.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)

    assert any("presupuesto" in reason for reason in blocked.value.reasons)


# ---------------------------------------------------------------------------
# Regeneración (ADR-015 §7)
# ---------------------------------------------------------------------------

def regenerate(reviews, draft, mutate=None, scope_kwargs=None, comment="cambiar el texto"):
    """Pide y ejecuta una regeneración; el modelo falso devuelve el bundle actual sin archivos."""
    scope_kwargs = scope_kwargs or {}
    reviews.review(draft.draft_id, "doc_1", ReviewAction.REQUEST_REGENERATION, comment, **scope_kwargs)

    def fake(current, instructions, scope):
        candidate = current.bundle.model_copy(deep=True)
        for block in (b for n in candidate.nodes for a in n.artifacts for b in a.content_payload.blocks or []):
            if isinstance(block, MediaBlock):
                block.asset = None  # el modelo no recibe ni escribe archivos
        if mutate:
            mutate(candidate)
        return candidate, {}

    return reviews.regenerate(draft.draft_id, fake)


def test_regeneration_empties_a_generated_image_slot_and_keeps_the_teacher_image(media_env):
    service, reviews, store, _, draft, _ = media_env
    generated = service.generate(draft.draft_id, SLOT_A, "doc_1")
    service.accept(draft.draft_id, generated.asset_id, "doc_1")
    uploaded = service.upload(draft.draft_id, SLOT_B, make_png(shade=7), "doc_1")
    before_revision = reviews.repo.get(draft.draft_id).revision

    regenerated = regenerate(reviews, draft)

    assert slot(reviews, draft.draft_id, SLOT_A).asset is None
    assert slot(reviews, draft.draft_id, SLOT_B).asset.asset_id == uploaded.asset_id
    assert store.get(generated.asset_id).status == MediaAssetStatus.REMOVED
    assert store.get(uploaded.asset_id).status == MediaAssetStatus.ACCEPTED
    assert regenerated.generation_metrics["media_discarded"] == [generated.asset_id]
    discarded = [e for e in regenerated.media_events if e.action == MediaEventAction.DISCARDED]
    assert [(e.asset_id, e.actor_id) for e in discarded] == [(generated.asset_id, "system")]
    # La versión anterior conserva la imagen en su instantánea.
    snapshot = reviews.repo.get_version(draft.draft_id, before_revision)["bundle"]
    blocks = snapshot["nodes"][0]["artifacts"][0]["content_payload"]["blocks"]
    assert next(b for b in blocks if b["block_id"] == SLOT_A)["asset"]["asset_id"] == generated.asset_id


def test_scoped_regeneration_leaves_images_outside_the_scope_alone(media_env):
    service, reviews, store, _, draft, _ = media_env
    generated = service.generate(draft.draft_id, SLOT_A, "doc_1")
    service.accept(draft.draft_id, generated.asset_id, "doc_1")

    regenerate(reviews, draft, scope_kwargs=dict(
        scope_mode=ReviewScopeMode.NODES, target_node_ids=["node_02_practice"]))

    assert slot(reviews, draft.draft_id, SLOT_A).asset.asset_id == generated.asset_id
    assert store.get(generated.asset_id).status == MediaAssetStatus.ACCEPTED


def test_block_regeneration_may_target_a_generated_image_slot_but_not_a_teacher_one(media_env):
    service, reviews, store, _, draft, _ = media_env
    generated = service.generate(draft.draft_id, SLOT_A, "doc_1")
    service.upload(draft.draft_id, SLOT_B, make_png(shade=3), "doc_1")

    with pytest.raises(ScopeViolationError, match="ya tiene un archivo"):
        reviews.review(draft.draft_id, "doc_1", ReviewAction.REQUEST_REGENERATION, "otra",
                       scope_mode=ReviewScopeMode.NODES, target_block_ids=[SLOT_B])

    regenerated = regenerate(reviews, draft, comment="otra ilustración", scope_kwargs=dict(
        scope_mode=ReviewScopeMode.NODES, target_block_ids=[SLOT_A]))

    assert slot(reviews, draft.draft_id, SLOT_A).asset is None
    assert slot(reviews, draft.draft_id, SLOT_B).asset is not None
    assert store.get(generated.asset_id).status == MediaAssetStatus.REMOVED
    assert regenerated.status == ReviewStatus.PENDING_REVIEW


def test_a_teacher_image_whose_slot_disappears_is_listed_unplaced_and_can_be_placed(media_env):
    service, reviews, store, _, draft, _ = media_env
    uploaded = service.upload(draft.draft_id, SLOT_B, make_png(shade=5), "doc_1")

    def drop_slot_b(candidate):
        payload = candidate.nodes[0].artifacts[0].content_payload
        payload.blocks = [b for b in payload.blocks if b.block_id != SLOT_B]

    regenerate(reviews, draft, mutate=drop_slot_b)

    assert store.get(uploaded.asset_id).status == MediaAssetStatus.ACCEPTED
    (item,) = [a for a in service.list_assets(draft.draft_id) if a["asset_id"] == uploaded.asset_id]
    assert item["unplaced"] is True and item["placed_block_id"] is None

    service.place(draft.draft_id, uploaded.asset_id, SLOT_A, "doc_1")
    (item,) = [a for a in service.list_assets(draft.draft_id) if a["asset_id"] == uploaded.asset_id]
    assert item["unplaced"] is False and item["placed_block_id"] == SLOT_A
    with pytest.raises(MediaConflictError):
        service.place(draft.draft_id, uploaded.asset_id, SLOT_A, "doc_1")


def test_unplaced_image_can_be_discarded_but_a_placed_one_cannot(media_env):
    service, reviews, store, _, draft, _ = media_env
    kept = service.upload(draft.draft_id, SLOT_A, make_png(shade=1), "doc_1")
    lost = service.upload(draft.draft_id, SLOT_B, make_png(shade=2), "doc_1")

    def drop_slot_b(candidate):
        payload = candidate.nodes[0].artifacts[0].content_payload
        payload.blocks = [b for b in payload.blocks if b.block_id != SLOT_B]

    regenerate(reviews, draft, mutate=drop_slot_b)

    with pytest.raises(MediaConflictError, match="ocupa un espacio"):
        service.discard(draft.draft_id, kept.asset_id, "doc_1")
    assert service.discard(draft.draft_id, lost.asset_id, "doc_1").status == MediaAssetStatus.REMOVED


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

@pytest.fixture
def api(media_env):
    service, reviews, store, generator, draft, _ = media_env
    app.dependency_overrides[get_review_service] = lambda: reviews
    app.dependency_overrides[get_media_service] = lambda: service
    try:
        yield TestClient(app), draft, generator, service
    finally:
        app.dependency_overrides.clear()


def headers(user="doc_1"):
    return {"X-User-Id": user}


def test_api_generate_accept_list_download_and_remove(api):
    client, draft, _, _ = api
    base = f"/api/v1/drafts/{draft.draft_id}"

    created = client.post(f"{base}/blocks/{SLOT_A}/image/generate", headers=headers())
    assert created.status_code == 201, created.text
    asset_id = created.json()["asset_id"]
    assert created.json()["status"] == "PENDING_REVIEW"

    assert client.post(f"/api/v1/drafts/{draft.draft_id}/review", headers=headers(), json={"action": "APPROVE"}).status_code == 409

    accepted = client.post(f"{base}/media/{asset_id}/accept", headers=headers())
    assert accepted.status_code == 200 and accepted.json()["status"] == "ACCEPTED"

    listing = client.get(f"{base}/media", headers=headers()).json()
    assert [(a["asset_id"], a["placed_block_id"], a["unplaced"]) for a in listing] == [(asset_id, SLOT_A, False)]

    file = client.get(f"{base}/media/{asset_id}/file", headers=headers())
    assert file.status_code == 200 and file.headers["content-type"] == "image/png" and file.content.startswith(b"\x89PNG")

    removed = client.delete(f"{base}/blocks/{SLOT_A}/image", headers=headers())
    assert removed.status_code == 200 and removed.json()["status"] == "REMOVED"
    assert client.delete(f"{base}/blocks/{SLOT_A}/image", headers=headers()).status_code == 409


def test_api_upload_validates_the_file(api):
    client, draft, _, _ = api
    url = f"/api/v1/drafts/{draft.draft_id}/blocks/{SLOT_B}/image/upload"

    bad = client.post(url, headers=headers(), files={"file": ("nota.txt", b"hola", "text/plain")})
    good = client.post(url, headers=headers(), files={"file": ("mi.png", make_png(), "image/png")})

    assert bad.status_code == 422 and "PNG, JPEG o WebP" in bad.json()["detail"]
    assert good.status_code == 201 and good.json()["origin"] == "TEACHER_MANUAL" and good.json()["status"] == "ACCEPTED"


def test_api_place_and_discard_routes(api):
    client, draft, _, service = api
    base = f"/api/v1/drafts/{draft.draft_id}"
    asset = service.upload(draft.draft_id, SLOT_A, make_png(), "doc_1")

    still_placed = client.post(f"{base}/media/{asset.asset_id}/discard", headers=headers())
    assert still_placed.status_code == 409
    assert client.post(f"{base}/media/{asset.asset_id}/place", headers=headers(), json={"block_id": SLOT_B}).status_code == 409


def test_api_authorization_and_errors(api):
    client, draft, generator, _ = api
    base = f"/api/v1/drafts/{draft.draft_id}"

    assert client.post(f"{base}/blocks/{SLOT_A}/image/generate").status_code == 401
    assert client.get(f"{base}/media", headers=headers("intruso")).status_code == 403
    assert client.post(f"{base}/blocks/{SLOT_A}/image/generate", headers=headers("intruso")).status_code == 403
    assert client.post("/api/v1/drafts/no-existe/blocks/x/image/generate", headers=headers()).status_code == 404
    assert client.post(f"{base}/blocks/nada/image/generate", headers=headers()).status_code == 422
    assert client.post(f"{base}/media/{'0' * 8}/accept", headers=headers()).status_code == 404

    generator.fail = True
    assert client.post(f"{base}/blocks/{SLOT_A}/image/generate", headers=headers()).status_code == 502


def test_api_generation_is_unavailable_without_an_adapter(media_env):
    service, reviews, store, _, draft, _ = media_env
    app.dependency_overrides[get_review_service] = lambda: reviews
    app.dependency_overrides[get_media_service] = lambda: MediaService(reviews, store, None)
    try:
        response = TestClient(app).post(
            f"/api/v1/drafts/{draft.draft_id}/blocks/{SLOT_A}/image/generate", headers=headers())
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
