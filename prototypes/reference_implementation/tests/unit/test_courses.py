"""
Cursos con código de clase y sincronización filtrada por curso (D-03, E-01; PLAN-consumo-material.md, CM-D10).

El docente crea cursos, regenera su código y asigna caminos publicados; la app valida el código y, al sincronizar con
él, recibe solo los caminos asignados a ese curso. Sin código, `sync/downstream` conserva el comportamiento anterior.
"""

import tempfile
from itertools import cycle
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.dependencies import get_course_service, get_review_service
from src.cloud_generation_service.governance import (
    AccessDeniedError,
    BundleNotPublishedError,
    ClassCodeNotFoundError,
    CourseRepository,
    CourseService,
    DraftRepository,
    MaterialStore,
    ReviewService,
    normalize_class_code,
    published_bundle_access,
)
from src.cloud_generation_service.governance.course_service import CLASS_CODE_ALPHABET
from src.cloud_generation_service.main import app
from src.shared.models import ReviewAction

TEACHER = {"X-User-Id": "doc_1"}
OTHER = {"X-User-Id": "doc_2"}


def _courses(service: ReviewService, root: Path, generator=None) -> CourseService:
    return CourseService(
        repository=CourseRepository(root / "courses"),
        published_bundle_ids=lambda: {d.bundle.bundle_id for d in service.published_catalog()},
        bundle_access=published_bundle_access(service),
        code_generator=generator,
        latest_published_version=service.latest_published_version,  # como en dependencies.py (ADR-019)
    )


@pytest.fixture
def env():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        service = ReviewService(DraftRepository(root / "drafts"), MaterialStore(root / "materials"), bundles_dir=root / "bundles")
        courses = _courses(service, root)
        app.dependency_overrides[get_review_service] = lambda: service
        app.dependency_overrides[get_course_service] = lambda: courses
        try:
            yield service, courses, TestClient(app)
        finally:
            app.dependency_overrides.clear()


def _publish(service, bundle, owner="doc_1"):
    draft = service.create_draft(owner, bundle, {}, {})
    return service.review(draft.draft_id, owner, ReviewAction.APPROVE)


def _create(client, name="9no A – Matemática", headers=TEACHER):
    r = client.post("/api/v1/courses", json={"name": name}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


# ------------------------------------------------------------------ código de clase
def test_normalize_accepts_what_a_student_would_type():
    assert normalize_class_code(" ab-cd 23 ") == "ABCD23"
    for bad in ("", "ABC", "ABCDEFG", "ABCD0O", "ABCD1I", "ABCDL2", "ABC$EF"):
        with pytest.raises(ValueError):
            normalize_class_code(bad)


def test_generated_codes_are_unique_even_when_the_generator_repeats():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        service = ReviewService(DraftRepository(root / "drafts"), MaterialStore(root / "materials"), bundles_dir=root / "bundles")
        courses = _courses(service, root, generator=cycle(["AAAAAA", "AAAAAA", "BBBBBB"]).__next__)
        first = courses.create("Curso 1", "doc_1")
        second = courses.create("Curso 2", "doc_1")
        assert (first.class_code, second.class_code) == ("AAAAAA", "BBBBBB")


# ------------------------------------------------------------------ rutas del docente
def test_teacher_creates_and_lists_only_own_courses(env):
    _, _, client = env
    course = _create(client)
    assert len(course["class_code"]) == 6 and set(course["class_code"]) <= set(CLASS_CODE_ALPHABET)
    assert course["bundle_ids"] == []
    _create(client, "Otro", headers=OTHER)

    mine = client.get("/api/v1/courses", headers=TEACHER).json()
    assert [c["course_id"] for c in mine] == [course["course_id"]]


def test_course_routes_require_identity(env):
    _, _, client = env
    assert client.post("/api/v1/courses", json={"name": "x"}).status_code == 401
    assert client.get("/api/v1/courses").status_code == 401


def test_blank_name_is_rejected(env):
    _, _, client = env
    assert client.post("/api/v1/courses", json={"name": "   "}, headers=TEACHER).status_code == 422


def test_regenerated_code_invalidates_the_old_one(env):
    _, _, client = env
    course = _create(client)
    old = course["class_code"]
    renewed = client.post(f"/api/v1/courses/{course['course_id']}/class-code", headers=TEACHER).json()
    assert renewed["class_code"] != old
    assert client.get(f"/api/v1/sync/classes/{old}").status_code == 404
    assert client.get(f"/api/v1/sync/classes/{renewed['class_code']}").status_code == 200


def test_assign_requires_a_published_bundle_and_reuses_other_teachers_paths(env, sample_math_bundle):
    service, _, client = env
    course = _create(client)
    cid = course["course_id"]

    draft_only = service.create_draft("doc_1", sample_math_bundle.model_copy(update={"bundle_id": "b_draft"}), {}, {})
    assert client.put(f"/api/v1/courses/{cid}/bundles/{draft_only.bundle.bundle_id}", headers=TEACHER).status_code == 409

    mine = _publish(service, sample_math_bundle)
    r = client.put(f"/api/v1/courses/{cid}/bundles/{mine.bundle.bundle_id}", headers=TEACHER)
    assert r.status_code == 200 and r.json()["bundle_ids"] == [mine.bundle.bundle_id]
    assert r.json()["reused_versions"] == {}
    again = client.put(f"/api/v1/courses/{cid}/bundles/{mine.bundle.bundle_id}", headers=TEACHER)
    assert again.json()["bundle_ids"] == [mine.bundle.bundle_id]

    # Antes de ADR-019 un camino ajeno daba 403; ahora se usa tal como está, fijado en su versión aprobada.
    foreign = _publish(service, sample_math_bundle.model_copy(update={"bundle_id": "b_foreign"}), owner="doc_2")
    r = client.put(f"/api/v1/courses/{cid}/bundles/{foreign.bundle.bundle_id}", headers=TEACHER)
    assert r.status_code == 200, r.text
    assert r.json()["bundle_ids"] == [mine.bundle.bundle_id, "b_foreign"]
    assert r.json()["reused_versions"] == {"b_foreign": 1}


def test_without_reuse_a_foreign_path_is_still_forbidden(env, sample_math_bundle):
    """Un CourseService sin `latest_published_version` conserva la regla anterior (solo caminos propios)."""
    service, courses, _ = env
    strict = CourseService(courses.repo, courses._published, published_bundle_access(service))
    course = strict.create("Curso", "doc_1")
    foreign = _publish(service, sample_math_bundle.model_copy(update={"bundle_id": "b_foreign"}), owner="doc_2")
    with pytest.raises(AccessDeniedError):
        strict.assign(course.course_id, foreign.bundle.bundle_id, "doc_1")


def test_another_teacher_cannot_change_the_course(env, sample_math_bundle):
    service, _, client = env
    course = _create(client)
    approved = _publish(service, sample_math_bundle)
    cid = course["course_id"]
    assert client.put(f"/api/v1/courses/{cid}/bundles/{approved.bundle.bundle_id}", headers=OTHER).status_code == 403
    assert client.post(f"/api/v1/courses/{cid}/class-code", headers=OTHER).status_code == 403
    assert client.post("/api/v1/courses/no-existe/class-code", headers=TEACHER).status_code == 404


def test_unassign_removes_the_bundle(env, sample_math_bundle):
    service, _, client = env
    course = _create(client)
    approved = _publish(service, sample_math_bundle)
    cid, bid = course["course_id"], approved.bundle.bundle_id
    client.put(f"/api/v1/courses/{cid}/bundles/{bid}", headers=TEACHER)
    r = client.delete(f"/api/v1/courses/{cid}/bundles/{bid}", headers=TEACHER)
    assert r.status_code == 200 and r.json()["bundle_ids"] == []


# ------------------------------------------------------------------ app: validar el código
def test_app_validates_a_code_without_learning_who_the_teacher_is(env, sample_math_bundle):
    service, _, client = env
    course = _create(client)
    approved = _publish(service, sample_math_bundle)
    client.put(f"/api/v1/courses/{course['course_id']}/bundles/{approved.bundle.bundle_id}", headers=TEACHER)

    code = course["class_code"]
    typed = f"{code[:3].lower()}-{code[3:]}"
    r = client.get(f"/api/v1/sync/classes/{typed}")
    assert r.status_code == 200
    assert r.json() == {"class_code": code, "course_name": "9no A – Matemática", "assigned_bundles": 1}


def test_unknown_or_malformed_code(env):
    _, _, client = env
    assert client.get("/api/v1/sync/classes/ZZZZZZ").status_code == 404
    assert client.get("/api/v1/sync/classes/ABC").status_code == 422


# ------------------------------------------------------------------ sincronización por curso
def test_downstream_with_class_code_returns_only_assigned_bundles(env, sample_math_bundle):
    service, _, client = env
    course = _create(client)
    assigned = _publish(service, sample_math_bundle)
    not_assigned = _publish(service, sample_math_bundle.model_copy(update={"bundle_id": "b_otro"}))
    client.put(f"/api/v1/courses/{course['course_id']}/bundles/{assigned.bundle.bundle_id}", headers=TEACHER)

    r = client.post("/api/v1/sync/downstream", json={
        "client_id": "stu_1", "installed_bundles": [], "class_code": course["class_code"].lower(),
    })
    assert r.status_code == 200
    assert [p["bundle_id"] for p in r.json()["pending_bundles"]] == [assigned.bundle.bundle_id]

    without_code = client.post("/api/v1/sync/downstream", json={"client_id": "stu_1", "installed_bundles": []})
    assert {p["bundle_id"] for p in without_code.json()["pending_bundles"]} == {
        assigned.bundle.bundle_id, not_assigned.bundle.bundle_id,
    }


def test_downstream_with_an_unknown_code_is_404(env):
    _, _, client = env
    r = client.post("/api/v1/sync/downstream", json={"client_id": "stu_1", "installed_bundles": [], "class_code": "ZZZZZZ"})
    assert r.status_code == 404
    assert "código" in r.json()["detail"]


def test_service_errors_are_typed(env, sample_math_bundle):
    _, courses, _ = env
    course = courses.create("Curso", "doc_1")
    with pytest.raises(BundleNotPublishedError):
        courses.assign(course.course_id, "no-publicado", "doc_1")
    with pytest.raises(ClassCodeNotFoundError):
        courses.by_code("ZZZZZZ")
