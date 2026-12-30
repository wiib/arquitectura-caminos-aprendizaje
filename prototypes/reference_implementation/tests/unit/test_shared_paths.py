"""
Catálogo compartido de caminos, de solo lectura (ADR-019, RU-D1, RU-D4, RU-D5; PLAN-reutilizar-caminos.md, F2).

Al elegir una destreza, un docente ve los caminos de otros docentes para esa destreza, aprobados y en revisión, con
filtros y sin identificar al autor. Los caminos anteriores, sin destreza registrada, aparecen como relacionados si
el RAG recuperó ese código.
"""

import uuid

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.dependencies import get_material_store, get_review_service
from src.cloud_generation_service.governance import DraftRepository, MaterialStore, ReviewService
from src.cloud_generation_service.main import app
from src.shared.models import ReviewAction, TargetGradeLevel

FORBIDDEN_KEYS = {"owner_id", "assigned_reviewer_ids", "draft_id", "review_history", "last_decision", "generation_request"}


@pytest.fixture
def catalog(tmp_path):
    materials = MaterialStore(tmp_path / "materials")
    service = ReviewService(DraftRepository(tmp_path / "drafts"), materials, bundles_dir=tmp_path / "bundles")
    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    try:
        yield TestClient(app), service
    finally:
        app.dependency_overrides.clear()


def _seed(service, base, owner, code=None, refs=None, grade=None, title=None):
    bundle = base.model_copy(deep=True)
    bundle.bundle_id = str(uuid.uuid4())
    if refs is not None:
        bundle.curriculum_metadata.rag_source_references = refs
    if grade is not None:
        bundle.curriculum_metadata.target_level = grade
    if title is not None:
        bundle.curriculum_metadata.title = title
    return service.create_draft(owner, bundle, {"curriculum_standard_code": code}, {})


def _get(client, user="doc_b", **params):
    return client.get("/api/v1/shared-paths", headers={"X-User-Id": user}, params=params)


def test_lists_other_teachers_paths_for_a_skill_without_identifying_them(catalog, sample_math_bundle):
    client, service = catalog
    own = _seed(service, sample_math_bundle, "doc_b", code="M.4.1.20", refs=[])
    other = _seed(service, sample_math_bundle, "doc_a", code="M.4.1.20", refs=[], title="Ecuaciones en Q (A)")
    unrelated = _seed(service, sample_math_bundle, "doc_c", code="M.4.1.21", refs=["M.4.1.21"])

    res = _get(client, skill_code="m.4.1.20")

    assert res.status_code == 200, res.text
    items = res.json()
    assert [i["bundle_id"] for i in items] == [other.bundle.bundle_id]
    item = items[0]
    assert item["match"] == "SKILL"
    assert item["curriculum_standard_code"] == "M.4.1.20"
    assert item["title"] == "Ecuaciones en Q (A)"
    assert item["status"] == "IN_REVIEW" and item["has_approved_version"] is False
    assert FORBIDDEN_KEYS.isdisjoint(item)
    assert own.bundle.bundle_id not in res.text and unrelated.bundle.bundle_id not in res.text
    assert "doc_a" not in res.text


def test_previous_paths_match_by_rag_references_as_related(catalog, sample_math_bundle):
    client, service = catalog
    exact = _seed(service, sample_math_bundle, "doc_a", code="M.4.1.20", refs=[])
    legacy = _seed(service, sample_math_bundle, "doc_c", code=None, refs=["MINEDUC-M.4.1.20", "M.4.1.21"])

    items = _get(client, skill_code="M.4.1.20").json()

    assert [(i["bundle_id"], i["match"]) for i in items] == [
        (exact.bundle.bundle_id, "SKILL"),
        (legacy.bundle.bundle_id, "RELATED"),
    ]
    assert items[1]["curriculum_standard_code"] is None


def test_status_and_grade_filters(catalog, sample_math_bundle):
    client, service = catalog
    approved = _seed(service, sample_math_bundle, "doc_a", code="M.4.1.20")
    service.review(approved.draft_id, "doc_a", ReviewAction.APPROVE)
    in_review = _seed(service, sample_math_bundle, "doc_a", code="M.4.1.20")
    changes = _seed(service, sample_math_bundle, "doc_a", code="M.4.1.20")
    service.review(changes.draft_id, "doc_a", ReviewAction.REQUEST_CHANGES, "ajustar")
    rejected = _seed(service, sample_math_bundle, "doc_a", code="M.4.1.20")
    service.review(rejected.draft_id, "doc_a", ReviewAction.REJECT, "no sirve")
    other_grade = _seed(service, sample_math_bundle, "doc_a", code="M.4.1.20", grade=TargetGradeLevel.EGB_SUPERIOR_8VO)

    every = {i["bundle_id"]: i for i in _get(client, skill_code="M.4.1.20").json()}
    assert rejected.bundle.bundle_id not in every
    assert every[approved.bundle.bundle_id]["status"] == "APPROVED"
    assert every[approved.bundle.bundle_id]["has_approved_version"] is True
    assert every[changes.bundle.bundle_id]["status"] == "IN_REVIEW"

    only_approved = _get(client, skill_code="M.4.1.20", status="APPROVED").json()
    assert [i["bundle_id"] for i in only_approved] == [approved.bundle.bundle_id]
    in_review_ids = {i["bundle_id"] for i in _get(client, skill_code="M.4.1.20", status="IN_REVIEW").json()}
    assert in_review_ids == {in_review.bundle.bundle_id, changes.bundle.bundle_id, other_grade.bundle.bundle_id}
    eighth = _get(client, skill_code="M.4.1.20", grade_level="EGB_SUPERIOR_8VO").json()
    assert [i["bundle_id"] for i in eighth] == [other_grade.bundle.bundle_id]


def test_without_skill_lists_every_shared_path(catalog, sample_math_bundle):
    client, service = catalog
    a = _seed(service, sample_math_bundle, "doc_a", code="M.4.1.20")
    c = _seed(service, sample_math_bundle, "doc_c", code=None, refs=[])

    items = _get(client).json()

    assert {i["bundle_id"] for i in items} == {a.bundle.bundle_id, c.bundle.bundle_id}
    assert all(i["match"] is None for i in items)


def test_preview_returns_the_path_read_only_without_author(catalog, sample_math_bundle):
    client, service = catalog
    other = _seed(service, sample_math_bundle, "doc_a", code="M.4.1.20")

    res = client.get(f"/api/v1/shared-paths/{other.bundle.bundle_id}", headers={"X-User-Id": "doc_b"})

    assert res.status_code == 200, res.text
    body = res.json()
    assert body["bundle_id"] == other.bundle.bundle_id
    assert body["bundle"]["bundle_id"] == other.bundle.bundle_id
    assert len(body["bundle"]["nodes"]) == len(sample_math_bundle.nodes)
    assert FORBIDDEN_KEYS.isdisjoint(body) and "doc_a" not in res.text


def test_preview_hides_rejected_and_unknown_paths(catalog, sample_math_bundle):
    client, service = catalog
    rejected = _seed(service, sample_math_bundle, "doc_a")
    service.review(rejected.draft_id, "doc_a", ReviewAction.REJECT, "no sirve")
    headers = {"X-User-Id": "doc_b"}

    assert client.get(f"/api/v1/shared-paths/{rejected.bundle.bundle_id}", headers=headers).status_code == 404
    assert client.get(f"/api/v1/shared-paths/{uuid.uuid4()}", headers=headers).status_code == 404


def test_requires_identity_and_a_valid_skill_code(catalog):
    client, _ = catalog
    assert client.get("/api/v1/shared-paths").status_code == 401
    assert _get(client, skill_code="no es un código").status_code == 422
    assert _get(client, status="REJECTED").status_code == 422
