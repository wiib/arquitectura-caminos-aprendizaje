"""
Versiones de un camino y «usar tal como está» (ADR-019, RU-D2, RU-D6, RU-D11; PLAN-reutilizar-caminos.md, F3).

Un camino aprobado no se edita (APPROVED es terminal): su autor publica una versión nueva creando un borrador
sucesor del mismo camino con versión +1. Mientras se revisa, la versión aprobada sigue llegando a los estudiantes.
Otro docente puede asignar el camino aprobado a su curso tal como está: es el mismo camino, fijado en la versión
que había al asignarlo.
"""

import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.dependencies import get_course_service, get_review_service
from src.cloud_generation_service.governance import (
    AccessDeniedError,
    CourseRepository,
    CourseService,
    DraftRepository,
    InvalidTransitionError,
    MaterialStore,
    MediaService,
    MediaStore,
    ReviewService,
    published_bundle_access,
)
from src.cloud_generation_service.main import app
from src.shared.models import ContentOrigin, MediaAssetStatus, ReviewAction, ReviewStatus

from test_media_workflow import SLOT_A, make_png, slot, with_slots  # tests/unit está en sys.path (sin paquete)

AUTHOR = {"X-User-Id": "doc_a"}
REUSER = {"X-User-Id": "doc_b"}


@pytest.fixture
def env():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        media = MediaStore(root / "media")
        reviews = ReviewService(
            DraftRepository(root / "drafts"), MaterialStore(root / "materials"), bundles_dir=root / "bundles", media=media
        )
        courses = CourseService(
            repository=CourseRepository(root / "courses"),
            published_bundle_ids=lambda: {d.bundle.bundle_id for d in reviews.published_catalog()},
            bundle_access=published_bundle_access(reviews),
            latest_published_version=reviews.latest_published_version,
        )
        app.dependency_overrides[get_review_service] = lambda: reviews
        app.dependency_overrides[get_course_service] = lambda: courses
        try:
            yield reviews, courses, media, TestClient(app), root
        finally:
            app.dependency_overrides.clear()


def _approved(reviews, bundle, owner="doc_a"):
    copy = bundle.model_copy(deep=True)
    copy.bundle_id = str(uuid.uuid4())
    draft = reviews.create_draft(owner, copy, {"curriculum_standard_code": "M.4.1.20"}, {})
    return reviews.review(draft.draft_id, owner, ReviewAction.APPROVE)


def _course(client, headers):
    r = client.post("/api/v1/courses", json={"name": "Curso"}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def _sync(client, code, installed=None):
    body = {
        "client_id": str(uuid.uuid4()),
        "class_code": code,
        "installed_bundles": [{"bundle_id": b, "version": v} for b, v in (installed or {}).items()],
    }
    r = client.post("/api/v1/sync/downstream", json=body)
    assert r.status_code == 200, r.text
    return [(p["bundle_id"], p["version"]) for p in r.json()["pending_bundles"]]


# ---------------------------------------------------------------------------------------------- nueva versión
def test_new_version_is_a_pending_successor_and_the_approved_one_keeps_being_served(env, sample_math_bundle):
    reviews, _, _, client, root = env
    v1 = _approved(reviews, sample_math_bundle)

    r = client.post(f"/api/v1/drafts/{v1.draft_id}/new-version", headers=AUTHOR)

    assert r.status_code == 201, r.text
    v2 = reviews.repo.get(r.json()["draft_id"])
    assert v2.draft_id != v1.draft_id
    assert (v2.bundle.bundle_id, v2.bundle.version) == (v1.bundle.bundle_id, 2)
    assert v2.status == ReviewStatus.PENDING_REVIEW and v2.review_history == []
    assert v2.owner_id == "doc_a"
    assert v2.generation_request["curriculum_standard_code"] == "M.4.1.20"
    assert v2.generation_request["source_draft_id"] == v1.draft_id
    assert v2.generation_request["source_version"] == 1
    assert reviews.repo.get(v1.draft_id).status == ReviewStatus.APPROVED  # APPROVED sigue siendo terminal
    # Mientras se revisa la versión 2, se distribuye la 1.
    assert [(d.bundle.bundle_id, d.bundle.version) for d in reviews.published_catalog()] == [(v1.bundle.bundle_id, 1)]

    reviews.review(v2.draft_id, "doc_a", ReviewAction.APPROVE)
    assert [d.bundle.version for d in reviews.published_catalog()] == [2]
    assert [d.bundle.version for d in reviews.published_versions(v1.bundle.bundle_id)] == [1, 2]
    for version in (1, 2):  # ambas versiones siguen descargables
        assert (root / "bundles" / f"learning_path_{v1.bundle.bundle_id}_v{version}.bundle").is_file()


def test_new_version_rules(env, sample_math_bundle):
    reviews, _, _, client, _ = env
    v1 = _approved(reviews, sample_math_bundle)
    pending = reviews.create_draft("doc_a", sample_math_bundle.model_copy(deep=True), {}, {})

    assert client.post(f"/api/v1/drafts/{v1.draft_id}/new-version", headers=REUSER).status_code == 403
    assert client.post(f"/api/v1/drafts/{pending.draft_id}/new-version", headers=AUTHOR).status_code == 409
    v2 = client.post(f"/api/v1/drafts/{v1.draft_id}/new-version", headers=AUTHOR).json()
    # Solo una versión nueva abierta por camino.
    assert client.post(f"/api/v1/drafts/{v1.draft_id}/new-version", headers=AUTHOR).status_code == 409
    reviews.review(v2["draft_id"], "doc_a", ReviewAction.APPROVE)
    # Una versión vieja no se ramifica: la nueva se crea desde la última aprobada.
    assert client.post(f"/api/v1/drafts/{v1.draft_id}/new-version", headers=AUTHOR).status_code == 409
    assert client.post(f"/api/v1/drafts/{v2['draft_id']}/new-version", headers=AUTHOR).status_code == 201
    with pytest.raises(AccessDeniedError):
        reviews.create_new_version(v1.draft_id, "doc_b")
    with pytest.raises(InvalidTransitionError):
        reviews.create_new_version(pending.draft_id, "doc_a")


def test_new_version_gets_its_own_copy_of_the_images(env, sample_math_bundle):
    reviews, _, media, _, _ = env
    draft = reviews.create_draft("doc_a", with_slots(sample_math_bundle), {}, {})
    MediaService(reviews, media, None).upload(draft.draft_id, SLOT_A, make_png(), "doc_a")
    v1 = reviews.review(draft.draft_id, "doc_a", ReviewAction.APPROVE)
    original = slot(reviews, v1.draft_id, SLOT_A).asset.asset_id

    v2 = reviews.create_new_version(v1.draft_id, "doc_a")

    copied = slot(reviews, v2.draft_id, SLOT_A).asset.asset_id
    assert copied != original
    asset = media.get(copied)
    assert asset.draft_id == v2.draft_id
    assert (asset.origin, asset.status) == (ContentOrigin.TEACHER_MANUAL, MediaAssetStatus.ACCEPTED)
    assert media.read_bytes(asset) == media.read_bytes(media.get(original))
    assert media.get(original).draft_id == v1.draft_id  # la versión aprobada conserva su imagen
    assert reviews.review(v2.draft_id, "doc_a", ReviewAction.APPROVE).status == ReviewStatus.APPROVED


# ---------------------------------------------------------------------------------------------- tal como está
def test_reusing_an_approved_path_pins_the_version_for_that_course(env, sample_math_bundle):
    reviews, _, _, client, _ = env
    v1 = _approved(reviews, sample_math_bundle)
    bundle_id = v1.bundle.bundle_id
    own = _course(client, AUTHOR)
    reused = _course(client, REUSER)
    assert client.put(f"/api/v1/courses/{own['course_id']}/bundles/{bundle_id}", headers=AUTHOR).status_code == 200

    r = client.put(f"/api/v1/courses/{reused['course_id']}/bundles/{bundle_id}", headers=REUSER)

    assert r.status_code == 200, r.text
    assert r.json()["bundle_ids"] == [bundle_id] and r.json()["reused_versions"] == {bundle_id: 1}
    assert _sync(client, reused["class_code"]) == [(bundle_id, 1)]

    # El autor publica la versión 2: llega a su curso, no al del docente que lo reutiliza.
    v2 = reviews.create_new_version(v1.draft_id, "doc_a")
    reviews.review(v2.draft_id, "doc_a", ReviewAction.APPROVE)
    assert _sync(client, own["class_code"], {bundle_id: 1}) == [(bundle_id, 2)]
    assert _sync(client, reused["class_code"], {bundle_id: 1}) == []
    assert _sync(client, reused["class_code"]) == [(bundle_id, 1)]


def test_reused_path_keeps_being_served_while_the_author_reviews_a_new_version(env, sample_math_bundle):
    reviews, _, _, client, _ = env
    v1 = _approved(reviews, sample_math_bundle)
    course = _course(client, REUSER)
    client.put(f"/api/v1/courses/{course['course_id']}/bundles/{v1.bundle.bundle_id}", headers=REUSER)

    reviews.create_new_version(v1.draft_id, "doc_a")

    assert _sync(client, course["class_code"]) == [(v1.bundle.bundle_id, 1)]


def test_only_approved_paths_can_be_reused_and_unassign_clears_the_pin(env, sample_math_bundle):
    reviews, _, _, client, _ = env
    course = _course(client, REUSER)
    cid = course["course_id"]
    in_review = reviews.create_draft("doc_a", sample_math_bundle.model_copy(update={"bundle_id": str(uuid.uuid4())}), {}, {})
    assert client.put(f"/api/v1/courses/{cid}/bundles/{in_review.bundle.bundle_id}", headers=REUSER).status_code == 409

    v1 = _approved(reviews, sample_math_bundle)
    client.put(f"/api/v1/courses/{cid}/bundles/{v1.bundle.bundle_id}", headers=REUSER)
    r = client.delete(f"/api/v1/courses/{cid}/bundles/{v1.bundle.bundle_id}", headers=REUSER)

    assert r.status_code == 200, r.text
    assert r.json()["bundle_ids"] == [] and r.json()["reused_versions"] == {}


# ---------------------------------------------------------------------------------------------- catálogo
def test_catalog_shows_the_approved_version_while_a_new_one_is_in_review(env, sample_math_bundle):
    reviews, _, _, client, _ = env
    v1 = _approved(reviews, sample_math_bundle)
    v2 = reviews.create_new_version(v1.draft_id, "doc_a")
    v2.bundle.curriculum_metadata.title = "Versión 2 en revisión"
    reviews.repo.save(v2)

    items = client.get("/api/v1/shared-paths", params={"skill_code": "M.4.1.20"}, headers=REUSER).json()
    preview = client.get(f"/api/v1/shared-paths/{v1.bundle.bundle_id}", headers=REUSER).json()

    assert [(i["bundle_id"], i["status"], i["version"]) for i in items] == [(v1.bundle.bundle_id, "APPROVED", 1)]
    assert preview["version"] == 1 and preview["bundle"]["curriculum_metadata"]["title"] != "Versión 2 en revisión"
