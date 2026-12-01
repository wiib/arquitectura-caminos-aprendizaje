"""
«Crear mi versión» de un camino de otro docente (ADR-019, RU-D3, RU-D6, RU-D8, RU-D9; PLAN-reutilizar-caminos.md, F5).

Desde el catálogo compartido, un docente copia un camino (aprobado o en revisión) para hacerle sus propios cambios: es
otro camino, con identidad nueva, a su nombre y pendiente de revisión. Guarda su procedencia, no identifica al autor,
recibe copias protegidas de las imágenes y puede usar el material de referencia del autor.
"""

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
    MediaConflictError,
    MediaService,
    MediaStore,
    ReviewService,
    published_bundle_access,
)
from src.cloud_generation_service.llm.image_base import GeneratedImage
from src.cloud_generation_service.main import app
from src.shared.models import ContentOrigin, MaterialRole, ReviewAction, ReviewStatus

from test_media_workflow import SLOT_A, make_png, slot, with_slots  # tests/unit está en sys.path (sin paquete)

AUTHOR = {"X-User-Id": "doc_a"}
FORKER = {"X-User-Id": "doc_b"}
THIRD = {"X-User-Id": "doc_c"}


class OneImage:
    def generate(self, prompt: str) -> GeneratedImage:
        return GeneratedImage(data=make_png(shade=7), provider="fake", model="fake-image-1",
                              estimated_cost_usd=0.0, latency_seconds=0.0)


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
            yield reviews, media, materials, TestClient(app)
        finally:
            app.dependency_overrides.clear()


def _authored(reviews, bundle, approve=True, **kwargs):
    copy = bundle.model_copy(deep=True)
    copy.bundle_id = str(uuid.uuid4())
    request = {"subject": "MATHEMATICS", "learning_objective": "Resolver ecuaciones.", "curriculum_standard_code": "M.4.1.20",
               "reviewer_ids": ["coordinador.a"]}
    draft = reviews.create_draft("doc_a", copy, request, {}, assigned_reviewer_ids=["coordinador.a"], **kwargs)
    return reviews.review(draft.draft_id, "doc_a", ReviewAction.APPROVE) if approve else draft


def _fork(client, bundle_id, headers=FORKER):
    return client.post(f"/api/v1/shared-paths/{bundle_id}/fork", headers=headers)


def test_forking_an_approved_path_creates_another_path_for_the_teacher(env, sample_math_bundle):
    reviews, _, _, client = env
    original = _authored(reviews, sample_math_bundle)

    r = _fork(client, original.bundle.bundle_id)

    assert r.status_code == 201, r.text
    mine = reviews.repo.get(r.json()["draft_id"])
    assert mine.owner_id == "doc_b" and mine.status == ReviewStatus.PENDING_REVIEW
    assert mine.bundle.bundle_id != original.bundle.bundle_id and mine.bundle.version == 1
    assert mine.generation_request["derived_from"] == {"bundle_id": original.bundle.bundle_id, "version": 1}
    assert mine.generation_request["copy_reason"] == "OWN_VERSION"
    assert mine.generation_request["curriculum_standard_code"] == "M.4.1.20"
    assert mine.assigned_reviewer_ids == []
    dump = mine.model_dump_json()
    assert "doc_a" not in dump and "coordinador.a" not in dump and original.draft_id not in dump
    assert reviews.repo.get(original.draft_id).status == ReviewStatus.APPROVED  # el original no cambia


def test_a_path_still_in_review_can_be_forked(env, sample_math_bundle):
    reviews, _, _, client = env
    in_review = _authored(reviews, sample_math_bundle, approve=False)

    r = _fork(client, in_review.bundle.bundle_id)

    assert r.status_code == 201, r.text
    mine = reviews.repo.get(r.json()["draft_id"])
    assert mine.generation_request["derived_from"] == {"bundle_id": in_review.bundle.bundle_id, "version": 1}


def test_the_fork_is_its_own_path_in_the_catalog_and_its_owner_can_publish_it(env, sample_math_bundle):
    reviews, _, _, client = env
    original = _authored(reviews, sample_math_bundle)
    mine = reviews.repo.get(_fork(client, original.bundle.bundle_id).json()["draft_id"])

    seen_by_third = client.get("/api/v1/shared-paths", params={"skill_code": "M.4.1.20"}, headers=THIRD).json()
    assert {(i["bundle_id"], i["status"]) for i in seen_by_third} == {
        (original.bundle.bundle_id, "APPROVED"), (mine.bundle.bundle_id, "IN_REVIEW"),
    }

    reviews.review(mine.draft_id, "doc_b", ReviewAction.APPROVE)
    course = client.post("/api/v1/courses", json={"name": "Curso B"}, headers=FORKER).json()
    r = client.put(f"/api/v1/courses/{course['course_id']}/bundles/{mine.bundle.bundle_id}", headers=FORKER)
    assert r.status_code == 200 and r.json()["reused_versions"] == {}  # es suyo: no es un camino reutilizado


def test_fork_images_are_protected_copies_and_the_reference_material_is_shared(env, sample_math_bundle):
    reviews, media, materials, client = env
    material = materials.save("Apuntes del autor.".encode(), "apuntes.txt", MaterialRole.REFERENCE, "doc_a")
    service = MediaService(reviews, media, OneImage())
    draft = _authored(reviews, with_slots(sample_math_bundle), approve=False, reference_material_ids=[material.material_id])
    generated = service.generate(draft.draft_id, SLOT_A, "doc_a")
    service.accept(draft.draft_id, generated.asset_id, "doc_a")
    original = reviews.review(draft.draft_id, "doc_a", ReviewAction.APPROVE)

    mine = reviews.repo.get(_fork(client, original.bundle.bundle_id).json()["draft_id"])

    copy = media.get(slot(reviews, mine.draft_id, SLOT_A).asset.asset_id)
    assert copy.draft_id == mine.draft_id and copy.origin == ContentOrigin.AI_GENERATED  # el origen no se falsea
    assert copy.copied_from_asset_id == generated.asset_id
    # RU-D3: la imagen del autor no se regenera en la copia; el docente la quita primero, como su propio material.
    assert copy.asset_id not in reviews._generated_asset_ids(mine)
    with pytest.raises(MediaConflictError):
        service.generate(mine.draft_id, SLOT_A, "doc_b")
    usable = materials.get_reference_materials([material.material_id], requester_id="doc_b", draft_id=mine.draft_id)
    assert [m.material_id for m in usable] == [material.material_id]
    # La versión nueva del propio autor no protege sus imágenes: sigue pudiendo regenerarlas.
    own_next = reviews.create_new_version(original.draft_id, "doc_a")
    own_copy = slot(reviews, own_next.draft_id, SLOT_A).asset.asset_id
    assert own_copy in reviews._generated_asset_ids(own_next)


def test_rejected_or_unknown_paths_cannot_be_forked(env, sample_math_bundle):
    reviews, _, _, client = env
    rejected = _authored(reviews, sample_math_bundle, approve=False)
    reviews.review(rejected.draft_id, "doc_a", ReviewAction.REJECT, "no sirve")

    assert _fork(client, rejected.bundle.bundle_id).status_code == 404
    assert _fork(client, str(uuid.uuid4())).status_code == 404
    assert client.post(f"/api/v1/shared-paths/{uuid.uuid4()}/fork").status_code == 401
