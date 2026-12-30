"""
Pruebas del auditor de cambios y del diff de versiones (fase 4 de la regeneración acotada, D-07).

Cubren tres cosas: qué cambió entre dos versiones, que el empalme no deje cambios fuera del ámbito, y que
una regeneración acotada rechazada se reintente una sola vez antes de fallar.
"""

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
    DraftRepository,
    MaterialStore,
    RegenerationScope,
    ReviewService,
    ScopeViolationError,
    assert_locality,
    audit_candidate,
    diff_bundles,
    splice_units,
    subgraph_bundle,
    verify_locality,
)
from src.cloud_generation_service.main import app
from src.shared.models import ContentOrigin, ReviewAction, ReviewScopeMode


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


def _nodes(bundle):
    return {node.node_id: node for node in bundle.nodes}


def _scoped(bundle, node_id="node_02_practice"):
    return RegenerationScope(ReviewScopeMode.NODES, node_ids=[node_id])


# ------------------------------------------------------------------ diff
def test_identical_bundles_have_an_empty_diff(sample_math_bundle):
    changes = diff_bundles(sample_math_bundle, sample_math_bundle.model_copy(deep=True))
    assert changes["is_empty"] is True
    assert not any(changes["counts"].values())


def test_diff_reports_changed_node_and_artifact_fields(sample_math_bundle):
    edited = sample_math_bundle.model_copy(deep=True)
    edited.nodes[1].title = "Despeje con casos del mercado"
    edited.nodes[1].artifacts[0].content_payload.text_content = "Nuevo enunciado con un caso del mercado local."

    changes = diff_bundles(sample_math_bundle, edited)

    assert changes["is_empty"] is False
    assert changes["nodes_modified"] == [
        {"node_id": "node_02_practice", "title": "Despeje con casos del mercado", "fields": ["title"]}
    ]
    assert changes["artifacts_modified"] == [
        {
            "artifact_id": "art_02_quiz",
            "node_id": "node_02_practice",
            "artifact_type": "FORMATIVE_ASSESSMENT",
            "fields": ["text_content"],
        }
    ]
    assert changes["counts"]["nodes_added"] == 0 and changes["counts"]["artifacts_removed"] == 0


def test_diff_reports_structural_changes(sample_math_bundle):
    edited = sample_math_bundle.model_copy(deep=True)
    removed = edited.nodes.pop(3)          # node_03_advanced
    edited.edges = [e for e in edited.edges if e.target_node_id != removed.node_id]
    edited.nodes[0].artifacts = edited.nodes[0].artifacts[:1]  # se elimina art_01_intro si hubiera más

    changes = diff_bundles(sample_math_bundle, edited)

    assert changes["nodes_removed"] == [{"node_id": "node_03_advanced", "title": removed.title}]
    assert changes["edges_removed"] == [
        {
            "source_node_id": "node_02_practice",
            "target_node_id": "node_03_advanced",
            "edge_type": "ACCELERATION_SHORTCUT",
        }
    ]
    assert changes["counts"]["nodes_removed"] == 1 and changes["counts"]["edges_removed"] == 1


# ------------------------------------------------------------------ localidad
def test_locality_holds_for_a_correct_splice(sample_math_bundle):
    scope = _scoped(sample_math_bundle)
    regenerated = sample_math_bundle.model_copy(deep=True)
    regenerated.nodes[1].title = "Práctica con casos del campo"

    result, _ = splice_units(sample_math_bundle, regenerated, scope)

    assert verify_locality(sample_math_bundle, result, scope) == []


def test_locality_detects_changes_outside_the_scope(sample_math_bundle):
    scope = _scoped(sample_math_bundle)
    tampered = sample_math_bundle.model_copy(deep=True)
    tampered.nodes[0].title = "Título cambiado por un fallo del empalme"

    violations = verify_locality(sample_math_bundle, tampered, scope)

    assert len(violations) == 1 and "node_01_concept" in violations[0]
    with pytest.raises(ScopeViolationError, match="fuera del ámbito"):
        assert_locality(sample_math_bundle, tampered, scope)


def test_locality_detects_a_sibling_artifact_change_in_artifact_scope(sample_math_bundle):
    previous = sample_math_bundle.model_copy(deep=True)
    previous.nodes[1].artifacts.append(previous.nodes[1].artifacts[0].model_copy(deep=True))
    previous.nodes[1].artifacts[1].artifact_id = "art_02_extra"
    scope = RegenerationScope(ReviewScopeMode.NODES, artifact_ids=["art_02_quiz"])

    tampered = previous.model_copy(deep=True)
    tampered.nodes[1].artifacts[1].content_payload.text_content = "Cambio en un artefacto no solicitado."

    violations = verify_locality(previous, tampered, scope)
    assert len(violations) == 1 and "art_02_extra" in violations[0]


def test_locality_requires_boundary_edges_to_survive(sample_math_bundle):
    scope = _scoped(sample_math_bundle)
    tampered = sample_math_bundle.model_copy(deep=True)
    tampered.edges = [e for e in tampered.edges if e.target_node_id != "node_03_advanced"]

    violations = verify_locality(sample_math_bundle, tampered, scope)
    assert any("arista fuera del ámbito" in violation for violation in violations)


def test_audit_records_what_the_model_brought_outside_the_scope(sample_math_bundle):
    scope = _scoped(sample_math_bundle)
    candidate = subgraph_bundle(sample_math_bundle, scope)
    candidate.nodes.append(sample_math_bundle.nodes[0].model_copy(deep=True))  # nodo no solicitado
    candidate.edges.append(sample_math_bundle.edges[0].model_copy(deep=True))
    invented = sample_math_bundle.nodes[0].model_copy(deep=True)
    invented.node_id = "node_inventado"
    candidate.nodes.append(invented)

    audit = audit_candidate(sample_math_bundle, candidate, scope)

    assert audit["ignored_nodes"] == ["node_01_concept", "node_inventado"]
    assert audit["invented_nodes"] == ["node_inventado"]
    assert audit["discarded"] is True


def test_audit_does_not_apply_to_full_path(sample_math_bundle):
    audit = audit_candidate(sample_math_bundle, sample_math_bundle, RegenerationScope())
    assert audit == {"mode": "FULL_PATH"}


# ------------------------------------------------------------------ reintento único
def test_scoped_regeneration_retries_once_with_the_violation_explained(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    service.review(
        draft.draft_id,
        "doc_1",
        ReviewAction.REQUEST_REGENERATION,
        "Mejore solo el nodo de práctica.",
        scope_mode=ReviewScopeMode.NODES,
        target_node_ids=["node_02_practice"],
    )

    retry_notes = []

    def flaky(d, instructions, scope):
        retry_notes.append(scope.retry_note)
        unit = subgraph_bundle(d.bundle, scope)
        if len(retry_notes) == 1:
            unit.nodes = []  # el modelo omitió el nodo solicitado: el empalme debe rechazarlo
            return unit, {"model_used": "intento-1"}
        unit.nodes[0].title = "Práctica con casos del campo"
        return unit, {"model_used": "intento-2"}

    result = service.regenerate(draft.draft_id, flaky)

    assert len(retry_notes) == 2
    assert retry_notes[0] == ""
    assert "no respetó el ámbito" in retry_notes[1]
    assert result.bundle.nodes[1].title == "Práctica con casos del campo"
    assert result.bundle.version == 2
    audit = result.generation_metrics["scope_audit"]
    assert audit["attempts"] == 2 and "omite los nodos" in audit["retry"]["first_error"]


def test_scoped_regeneration_fails_after_the_single_retry(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    service.review(
        draft.draft_id,
        "doc_1",
        ReviewAction.REQUEST_REGENERATION,
        "Mejore solo el nodo de práctica.",
        scope_mode=ReviewScopeMode.NODES,
        target_node_ids=["node_02_practice"],
    )

    attempts = []

    def hopeless(d, instructions, scope):
        attempts.append(1)
        unit = subgraph_bundle(d.bundle, scope)
        unit.nodes = []
        return unit, {}

    with pytest.raises(ScopeViolationError, match="omite los nodos"):
        service.regenerate(draft.draft_id, hopeless)

    assert len(attempts) == 2  # un reintento, no más
    untouched = service.repo.get(draft.draft_id)
    assert untouched.status.value == "REGENERATION_REQUESTED"
    assert untouched.bundle.version == 1 and untouched.regeneration_count == 0


# ------------------------------------------------------------------ diff de versiones
def test_diff_compares_the_current_version_with_the_previous_one(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    edited = sample_math_bundle.model_copy(deep=True)
    edited.nodes[0].artifacts[0].content_payload.text_content = "Explicación corregida por el docente."
    service.edit_bundle(draft.draft_id, "doc_1", edited)

    result = service.diff_versions(draft.draft_id)

    assert result["is_initial"] is False
    assert result["from"]["revision"] == 1 and result["to"]["revision"] == 2
    assert result["to"]["reason"] == "versión vigente"
    assert result["changes"]["artifacts_modified"][0]["artifact_id"] == "art_01_intro"


def test_diff_of_a_fresh_draft_has_no_previous_version(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)

    result = service.diff_versions(draft.draft_id)

    assert result["is_initial"] is True and result["from"] is None
    assert result["changes"]["is_empty"] is True


def test_diff_can_target_two_stored_revisions(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    for i in (1, 2):
        edited = sample_math_bundle.model_copy(deep=True)
        edited.nodes[0].title = f"Título revisado {i} del nodo inicial"
        service.edit_bundle(draft.draft_id, "doc_1", edited)

    result = service.diff_versions(draft.draft_id, from_revision=1, to_revision=2)

    assert result["from"]["revision"] == 1 and result["to"]["bundle_version"] == 1
    assert result["changes"]["nodes_modified"][0]["fields"] == ["title"]
    assert result["changes"]["nodes_modified"][0]["title"] == "Título revisado 1 del nodo inicial"


def test_diff_rejects_an_inverted_range(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    with pytest.raises(ValueError, match="no puede ser posterior"):
        service.diff_versions(draft.draft_id, from_revision=3, to_revision=2)


# ------------------------------------------------------------------ API del diff
class _NoopGenerator:
    def generate_bundle(self, messages, model_preference=None, temperature=None, previous=None, prompt_version=None):
        raise AssertionError("el diff no debe invocar al modelo")


def _api(service, materials):
    class FakeRetriever:
        def retrieve_context(self, objective, top_k=3, **kwargs):
            return {"query_objective": objective, "retrieved_fragments": []}

    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    app.dependency_overrides[get_generation_service] = _NoopGenerator
    app.dependency_overrides[get_retriever] = lambda: FakeRetriever()
    return TestClient(app)


def test_diff_endpoint_returns_the_changes(workspace, sample_math_bundle):
    service, materials, _ = workspace
    draft = _draft(service, sample_math_bundle)
    edited = sample_math_bundle.model_copy(deep=True)
    edited.nodes[1].title = "Práctica con casos del campo"
    service.edit_bundle(draft.draft_id, "doc_1", edited)

    client = _api(service, materials)
    try:
        res = client.get(f"/api/v1/drafts/{draft.draft_id}/diff", headers={"X-User-Id": "doc_1"})
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["from"]["revision"] == 1 and body["to"]["revision"] == 2
        assert body["changes"]["nodes_modified"][0]["node_id"] == "node_02_practice"

        explicit = client.get(
            f"/api/v1/drafts/{draft.draft_id}/diff?from=1&to=1", headers={"X-User-Id": "doc_1"}
        )
        assert explicit.status_code == 200 and explicit.json()["changes"]["is_empty"] is True
    finally:
        app.dependency_overrides.clear()


def test_diff_endpoint_requires_access(workspace, sample_math_bundle):
    service, materials, _ = workspace
    draft = _draft(service, sample_math_bundle)

    client = _api(service, materials)
    try:
        assert client.get(f"/api/v1/drafts/{draft.draft_id}/diff").status_code == 401
        assert client.get(
            f"/api/v1/drafts/{draft.draft_id}/diff", headers={"X-User-Id": "otro"}
        ).status_code == 403
        assert client.get(
            f"/api/v1/drafts/{draft.draft_id}/diff?to=9", headers={"X-User-Id": "doc_1"}
        ).status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_diff_reports_a_changed_visualization(sample_math_bundle):
    from src.shared.models import CartesianPlotSpec

    edited = sample_math_bundle.model_copy(deep=True)
    edited.nodes[0].artifacts[0].content_payload.rich_content = CartesianPlotSpec.model_validate(
        {
            "kind": "CARTESIAN_PLOT",
            "spec_version": 1,
            "x_min": -10,
            "x_max": 10,
            "y_min": -10,
            "y_max": 10,
            "x_label": "x",
            "y_label": "y",
            "series": [{"label": "recta base", "slope": 2, "intercept": 1}],
            "interactive": True,
            "accessibility": {
                "alt_text": "Gráfica de la recta y = 2x + 1 en el plano cartesiano.",
                "long_description": (
                    "La recta corta el eje y en 1 y sube dos unidades por cada unidad de x."
                ),
            },
        }
    )

    changes = diff_bundles(sample_math_bundle, edited)

    assert changes["artifacts_modified"] == [
        {
            "artifact_id": "art_01_intro",
            "node_id": "node_01_concept",
            "artifact_type": "THEORETICAL_EXPLANATION",
            "fields": ["rich_content"],
        }
    ]
