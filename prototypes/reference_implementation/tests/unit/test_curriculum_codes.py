"""
Código de la destreza del currículo en la generación (ADR-019, RU-D5; PLAN-reutilizar-caminos.md, F1).

El asistente envía el código de la destreza elegida; el servidor lo normaliza y lo guarda en la petición del
borrador para poder encontrar después los caminos de una destreza. Es opcional: sin él todo funciona como antes.
"""

import pytest
from fastapi.testclient import TestClient

from src.cloud_generation_service.api.curriculum_routes import GenerateLearningPathRequest
from src.cloud_generation_service.api.dependencies import (
    get_generation_service,
    get_material_store,
    get_retriever,
    get_review_service,
)
from src.cloud_generation_service.api.plan_routes import CreatePlanRequest
from src.cloud_generation_service.curriculum_codes import normalize_standard_code, standard_codes_in
from src.cloud_generation_service.governance import DraftRepository, MaterialStore, ReviewService
from src.cloud_generation_service.main import app

OBJECTIVE = "Resolver inecuaciones de primer grado con una incógnita en Q."


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("M.4.1.20", "M.4.1.20"),
        ("  m.4.1.20 ", "M.4.1.20"),
        ("MINEDUC-M.4.1.20", "M.4.1.20"),
        ("mineduc-cn.4.1.1", "CN.4.1.1"),
        ("", None),
        ("   ", None),
        (None, None),
    ],
)
def test_normalize_standard_code(raw, expected):
    assert normalize_standard_code(raw) == expected


@pytest.mark.parametrize("raw", ["M4120", "M.4.1", "destreza", "M.4.1.20; DROP", "CANON.1"])
def test_normalize_standard_code_rejects_other_formats(raw):
    with pytest.raises(ValueError):
        normalize_standard_code(raw)


def test_standard_codes_in_keeps_only_valid_codes_once():
    """Para emparejar caminos anteriores por `rag_source_references` (RU-D5) sin fallar por un valor raro."""
    refs = ["MINEDUC-M.4.1.20", "M.4.1.21", "m.4.1.20", "CANON.1", ""]
    assert standard_codes_in(refs) == ["M.4.1.20", "M.4.1.21"]


@pytest.mark.parametrize("model", [GenerateLearningPathRequest, CreatePlanRequest])
def test_requests_accept_optional_normalized_code(model):
    assert model(learning_objective=OBJECTIVE).curriculum_standard_code is None
    assert model(learning_objective=OBJECTIVE, curriculum_standard_code="mineduc-m.4.1.20").curriculum_standard_code == "M.4.1.20"
    with pytest.raises(ValueError):
        model(learning_objective=OBJECTIVE, curriculum_standard_code="no es un código")


@pytest.fixture
def review_service(tmp_path):
    materials = MaterialStore(tmp_path / "materials")
    service = ReviewService(DraftRepository(tmp_path / "drafts"), materials, bundles_dir=tmp_path / "bundles")
    return service, materials


def _generate(service, materials, bundle, body):
    class FakeGenerator:
        def generate_bundle(self, messages, model_preference=None, temperature=None, previous=None, prompt_version=None):
            return bundle.model_copy(deep=True), {"tier_used": "BACK"}

    class FakeRetriever:
        def retrieve_context(self, objective, top_k=3, **kwargs):
            return {"query_objective": objective, "retrieved_fragments": []}

    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    app.dependency_overrides[get_generation_service] = lambda: FakeGenerator()
    app.dependency_overrides[get_retriever] = lambda: FakeRetriever()
    try:
        client = TestClient(app)
        res = client.post("/api/v1/curriculum/generate-learning-path", headers={"X-User-Id": "doc_1"}, json=body)
        listing = client.get("/api/v1/drafts", headers={"X-User-Id": "doc_1"})
    finally:
        app.dependency_overrides.clear()
    return res, listing


def test_generation_stores_the_skill_code_and_lists_it(review_service, sample_math_bundle):
    service, materials = review_service
    res, listing = _generate(
        service, materials, sample_math_bundle,
        {"learning_objective": OBJECTIVE, "curriculum_standard_code": "MINEDUC-m.4.1.20"},
    )
    assert res.status_code == 201, res.text
    draft = service.repo.get(res.json()["draft_id"])
    assert draft.generation_request["curriculum_standard_code"] == "M.4.1.20"
    assert listing.json()[0]["curriculum_standard_code"] == "M.4.1.20"


def test_generation_without_skill_code_still_works(review_service, sample_math_bundle):
    service, materials = review_service
    res, listing = _generate(service, materials, sample_math_bundle, {"learning_objective": OBJECTIVE})
    assert res.status_code == 201, res.text
    assert service.repo.get(res.json()["draft_id"]).generation_request["curriculum_standard_code"] is None
    assert listing.json()[0]["curriculum_standard_code"] is None


def test_generation_rejects_a_malformed_skill_code(review_service, sample_math_bundle):
    service, materials = review_service
    res, _ = _generate(
        service, materials, sample_math_bundle,
        {"learning_objective": OBJECTIVE, "curriculum_standard_code": "no es un código"},
    )
    assert res.status_code == 422
