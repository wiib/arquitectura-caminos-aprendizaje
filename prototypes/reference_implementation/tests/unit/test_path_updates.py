"""
Avisos de versión nueva de un camino reutilizado (ADR-019, RU-D2, RU-D8, RU-D9, RU-D10; PLAN-reutilizar-caminos.md, F4).

Cuando el autor aprueba una versión nueva de un camino que otro docente usa tal como está, ese docente recibe un aviso
con los cambios. Si lo acepta, sus cursos pasan a la versión nueva (sigue siendo un solo camino). Si lo rechaza, se
genera una copia a su nombre, en borrador, desde la versión que tenía; sus cursos siguen en esa versión mientras tanto.
"""

import json
import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.dependencies import get_course_service, get_review_service
from src.cloud_generation_service.governance import (
    CourseRepository,
    CourseService,
    DraftRepository,
    MaterialStore,
    MediaService,
    MediaStore,
    ReviewService,
    published_bundle_access,
)
from src.cloud_generation_service.main import app
from src.shared.models import MaterialRole, ReviewAction, ReviewStatus

from test_media_workflow import SLOT_A, make_png, slot, with_slots  # tests/unit está en sys.path (sin paquete)

AUTHOR = {"X-User-Id": "doc_a"}
REUSER = {"X-User-Id": "doc_b"}


@pytest.fixture
def env():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        media = MediaStore(root / "media")
        materials = MaterialStore(root / "materials")
        reviews = ReviewService(DraftRepository(root / "drafts"), materials, bundles_dir=root / "bundles", media=media)
        courses = CourseService(
            repository=CourseRepository(root / "courses"),
            published_bundle_ids=lambda: {d.bundle.bundle_id for d in reviews.published_catalog()},
            bundle_access=published_bundle_access(reviews),
            latest_published_version=reviews.latest_published_version,
        )
        app.dependency_overrides[get_review_service] = lambda: reviews
        app.dependency_overrides[get_course_service] = lambda: courses
        try:
            yield reviews, courses, media, materials, TestClient(app)
        finally:
            app.dependency_overrides.clear()


def _publish_and_reuse(reviews, client, bundle, course_names=("Curso B",)):
    """El docente A publica la v1 y el docente B la usa tal como está en sus cursos."""
    copy = bundle.model_copy(deep=True)
    copy.bundle_id = str(uuid.uuid4())
    request = {
        "subject": "MATHEMATICS", "learning_objective": "Resolver ecuaciones.", "curriculum_standard_code": "M.4.1.20",
        "reviewer_ids": ["coordinador.a"], "model_preference": "x:y",
    }
    v1 = reviews.create_draft("doc_a", copy, request, {}, assigned_reviewer_ids=["coordinador.a"])
    v1 = reviews.review(v1.draft_id, "doc_a", ReviewAction.APPROVE)
    courses = []
    for name in course_names:
        course = client.post("/api/v1/courses", json={"name": name}, headers=REUSER).json()
        client.put(f"/api/v1/courses/{course['course_id']}/bundles/{copy.bundle_id}", headers=REUSER)
        courses.append(course)
    return v1, courses


def _publish_v2(reviews, v1, title="Versión 2"):
    v2 = reviews.create_new_version(v1.draft_id, "doc_a")
    v2.bundle.nodes[0].title = title
    reviews.repo.save(v2)
    return reviews.review(v2.draft_id, "doc_a", ReviewAction.APPROVE)


def _notes(client, headers=REUSER):
    r = client.get("/api/v1/notifications", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def _sync(client, code, installed):
    body = {"client_id": "t", "class_code": code,
            "installed_bundles": [{"bundle_id": b, "version": v} for b, v in installed.items()]}
    return [(p["bundle_id"], p["version"]) for p in client.post("/api/v1/sync/downstream", json=body).json()["pending_bundles"]]


def test_no_notice_until_the_author_approves_a_new_version(env, sample_math_bundle):
    reviews, _, _, _, client = env
    v1, _ = _publish_and_reuse(reviews, client, sample_math_bundle)
    assert _notes(client) == []
    reviews.create_new_version(v1.draft_id, "doc_a")  # en revisión: todavía no hay nada que aceptar
    assert _notes(client) == []
    assert _notes(client, AUTHOR) == []  # el autor no recibe avisos de su propio camino


def test_notice_describes_the_new_version_and_the_affected_courses(env, sample_math_bundle):
    reviews, _, _, _, client = env
    v1, courses = _publish_and_reuse(reviews, client, sample_math_bundle, ("Curso B1", "Curso B2"))
    _publish_v2(reviews, v1, title="Nodo renombrado por el autor")

    notes = _notes(client)

    assert len(notes) == 1
    note = notes[0]
    assert note["kind"] == "PATH_UPDATE"
    assert (note["bundle_id"], note["current_version"], note["new_version"]) == (v1.bundle.bundle_id, 1, 2)
    assert sorted(c["name"] for c in note["courses"]) == ["Curso B1", "Curso B2"]
    modified = note["changes"]["nodes_modified"]
    assert modified and modified[0]["title"] == "Nodo renombrado por el autor"
    assert "doc_a" not in json.dumps(note) and "coordinador.a" not in json.dumps(note)


def test_accepting_moves_every_course_to_the_new_version(env, sample_math_bundle):
    reviews, _, _, _, client = env
    v1, courses = _publish_and_reuse(reviews, client, sample_math_bundle)
    _publish_v2(reviews, v1)
    bundle_id = v1.bundle.bundle_id

    r = client.post(f"/api/v1/notifications/{bundle_id}/accept", headers=REUSER)

    assert r.status_code == 200, r.text
    assert [c["reused_versions"][bundle_id] for c in r.json()] == [2]
    assert _notes(client) == []
    assert _sync(client, courses[0]["class_code"], {bundle_id: 1}) == [(bundle_id, 2)]


def test_rejecting_creates_a_draft_copy_and_keeps_the_courses_on_their_version(env, sample_math_bundle):
    reviews, _, _, _, client = env
    v1, courses = _publish_and_reuse(reviews, client, sample_math_bundle)
    _publish_v2(reviews, v1)
    bundle_id = v1.bundle.bundle_id

    r = client.post(f"/api/v1/notifications/{bundle_id}/reject", headers=REUSER)

    assert r.status_code == 201, r.text
    copy = reviews.repo.get(r.json()["draft_id"])
    assert copy.owner_id == "doc_b" and copy.status == ReviewStatus.PENDING_REVIEW
    assert copy.bundle.bundle_id not in (bundle_id,) and copy.bundle.version == 1
    assert copy.bundle.nodes[0].title == v1.bundle.nodes[0].title  # contenido de la versión que tenía
    assert copy.generation_request["derived_from"] == {"bundle_id": bundle_id, "version": 1}
    assert copy.generation_request["copy_reason"] == "UPDATE_DECLINED"
    assert copy.generation_request["curriculum_standard_code"] == "M.4.1.20"
    dump = copy.model_dump_json()
    assert "doc_a" not in dump and "coordinador.a" not in dump and v1.draft_id not in dump
    assert copy.assigned_reviewer_ids == []
    assert _notes(client) == []
    # RU-D10: los estudiantes siguen recibiendo la versión aceptada del original.
    assert _sync(client, courses[0]["class_code"], {}) == [(bundle_id, 1)]


def test_a_later_version_notifies_again_after_rejecting(env, sample_math_bundle):
    reviews, _, _, _, client = env
    v1, _ = _publish_and_reuse(reviews, client, sample_math_bundle)
    v2 = _publish_v2(reviews, v1)
    client.post(f"/api/v1/notifications/{v1.bundle.bundle_id}/reject", headers=REUSER)
    _publish_v2(reviews, v2, title="Versión 3")

    notes = _notes(client)

    assert [(n["current_version"], n["new_version"]) for n in notes] == [(1, 3)]


def test_copy_gets_its_own_images_and_can_use_the_authors_reference_material(env, sample_math_bundle):
    reviews, _, media, materials, client = env
    material = materials.save("Apuntes del autor sobre ecuaciones.".encode(), "apuntes.txt", MaterialRole.REFERENCE, "doc_a")
    copy = with_slots(sample_math_bundle)
    copy.bundle_id = str(uuid.uuid4())
    draft = reviews.create_draft("doc_a", copy, {}, {}, reference_material_ids=[material.material_id])
    MediaService(reviews, media, None).upload(draft.draft_id, SLOT_A, make_png(), "doc_a")
    v1 = reviews.review(draft.draft_id, "doc_a", ReviewAction.APPROVE)
    course = client.post("/api/v1/courses", json={"name": "Curso B"}, headers=REUSER).json()
    client.put(f"/api/v1/courses/{course['course_id']}/bundles/{copy.bundle_id}", headers=REUSER)
    _publish_v2(reviews, v1)

    mine = reviews.repo.get(client.post(f"/api/v1/notifications/{copy.bundle_id}/reject", headers=REUSER).json()["draft_id"])

    asset = media.get(slot(reviews, mine.draft_id, SLOT_A).asset.asset_id)
    assert asset.draft_id == mine.draft_id
    assert asset.copied_from_asset_id is not None  # imagen del autor protegida en la copia (RU-D3)
    assert mine.reference_material_ids == [material.material_id]
    usable = materials.get_reference_materials([material.material_id], requester_id="doc_b", draft_id=mine.draft_id)
    assert [m.material_id for m in usable] == [material.material_id]
    assert materials.get(material.material_id).draft_id == v1.draft_id  # el autor no pierde la asociación


def test_accept_or_reject_without_a_pending_update_is_404(env, sample_math_bundle):
    reviews, _, _, _, client = env
    v1, _ = _publish_and_reuse(reviews, client, sample_math_bundle)
    for action in ("accept", "reject"):
        assert client.post(f"/api/v1/notifications/{v1.bundle.bundle_id}/{action}", headers=REUSER).status_code == 404
    assert client.get("/api/v1/notifications").status_code == 401
