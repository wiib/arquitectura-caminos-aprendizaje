"""
Pruebas de la regeneración acotada (fase 3): ámbito declarado, subgrafo y empalme determinista.

La garantía que se verifica: lo que queda fuera del ámbito solicitado no puede cambiar, aunque el
modelo devuelva el camino completo con cambios de más.
"""

import json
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
    resolve_scope,
    splice_units,
    subgraph_bundle,
)
from src.cloud_generation_service.main import app
from src.shared.models import ContentOrigin, LearningPathBundle, LearningEdge, ReviewAction, ReviewScopeMode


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


def _nodes_by_id(bundle: LearningPathBundle):
    return {node.node_id: node for node in bundle.nodes}


# ------------------------------------------------------------------ ámbito y subgrafo
def test_artifact_scope_expands_to_its_node(sample_math_bundle):
    nodes, artifacts = resolve_scope(sample_math_bundle, RegenerationScope(ReviewScopeMode.NODES, artifact_ids=["art_02_quiz"]))
    assert nodes == {"node_02_practice"} and artifacts == {"art_02_quiz"}


def test_unknown_scope_ids_are_rejected(sample_math_bundle):
    with pytest.raises(ScopeViolationError, match="nodos indicados"):
        resolve_scope(sample_math_bundle, RegenerationScope(ReviewScopeMode.NODES, node_ids=["nodo_fantasma"]))
    with pytest.raises(ScopeViolationError, match="artefactos indicados"):
        resolve_scope(sample_math_bundle, RegenerationScope(ReviewScopeMode.NODES, artifact_ids=["art_fantasma"]))
    with pytest.raises(ScopeViolationError, match="al menos un nodo"):
        resolve_scope(sample_math_bundle, RegenerationScope(ReviewScopeMode.NODES))


def test_subgraph_contains_only_the_scoped_nodes(sample_math_bundle):
    scope = RegenerationScope(ReviewScopeMode.NODES, node_ids=["node_02_practice"])
    subgraph = subgraph_bundle(sample_math_bundle, scope)

    assert [n.node_id for n in subgraph.nodes] == ["node_02_practice"]
    assert subgraph.nodes[0] == _nodes_by_id(sample_math_bundle)["node_02_practice"]
    assert subgraph.edges == []  # no hay aristas internas al ámbito
    assert subgraph.bundle_id == sample_math_bundle.bundle_id
    assert subgraph.curriculum_metadata == sample_math_bundle.curriculum_metadata


# ------------------------------------------------------------------ empalme
def test_out_of_scope_changes_are_discarded(sample_math_bundle):
    """El modelo devuelve el camino completo con cambios de más: solo se aplica el ámbito."""
    scope = RegenerationScope(ReviewScopeMode.NODES, node_ids=["node_02_practice"])
    regenerated = sample_math_bundle.model_copy(deep=True)
    regenerated.nodes[0].title = "TÍTULO QUE NADIE PIDIÓ"
    regenerated.nodes[0].artifacts[0].content_payload.text_content = "Contenido inventado fuera del ámbito."
    regenerated.nodes[1].title = "Práctica con casos del campo"

    result, report = splice_units(sample_math_bundle, regenerated, scope)

    assert _nodes_by_id(result)["node_01_concept"] == _nodes_by_id(sample_math_bundle)["node_01_concept"]
    assert _nodes_by_id(result)["node_02_practice"].title == "Práctica con casos del campo"
    assert report["nodes_updated"] == ["node_02_practice"]
    assert result.nodes[0].title != "TÍTULO QUE NADIE PIDIÓ"


def test_artifact_scope_changes_only_that_artifact(sample_math_bundle):
    scope = RegenerationScope(ReviewScopeMode.NODES, artifact_ids=["art_02_quiz"])
    regenerated = sample_math_bundle.model_copy(deep=True)
    scoped = _nodes_by_id(regenerated)["node_02_practice"]
    scoped.title = "Título que no corresponde a este ámbito"
    scoped.artifacts[0].content_payload.text_content = "Enunciado nuevo: 3x - 5 = 16 con un caso del mercado."

    result, report = splice_units(sample_math_bundle, regenerated, scope)
    node = _nodes_by_id(result)["node_02_practice"]

    assert node.title == "Despeje de Ecuaciones Lineales"  # fuera del ámbito del artefacto
    assert node.artifacts[0].content_payload.text_content.startswith("Enunciado nuevo")
    assert report["artifacts_updated"] == ["art_02_quiz"]


def test_boundary_edges_survive_and_internal_edges_follow_the_model(sample_math_bundle):
    scope = RegenerationScope(ReviewScopeMode.NODES, node_ids=["node_02_practice"])
    regenerated = sample_math_bundle.model_copy(deep=True)
    # Arista interna que no existía: el modelo puede proponerla dentro del ámbito.
    regenerated.edges.append(
        LearningEdge(source_node_id="node_02_practice", target_node_id="node_02_practice", edge_type="PREREQUISITE")
    )

    with pytest.raises(ScopeViolationError, match="ciclo"):
        splice_units(sample_math_bundle, regenerated, scope)

    regenerated.edges.pop()
    result, _ = splice_units(sample_math_bundle, regenerated, scope)
    boundary = {(e.source_node_id, e.target_node_id) for e in result.edges}
    assert ("node_01_concept", "node_02_practice") in boundary
    assert ("node_02_practice", "node_03_advanced") in boundary


def test_manual_material_is_never_overwritten(sample_math_bundle):
    previous = sample_math_bundle.model_copy(deep=True)
    _nodes_by_id(previous)["node_02_practice"].artifacts[0].origin = ContentOrigin.TEACHER_MANUAL

    scope = RegenerationScope(ReviewScopeMode.NODES, artifact_ids=["art_02_quiz"])
    regenerated = previous.model_copy(deep=True)
    artifact = _nodes_by_id(regenerated)["node_02_practice"].artifacts[0]
    artifact.content_payload.text_content = "La IA intentó reemplazar el material del docente."
    artifact.origin = ContentOrigin.AI_GENERATED

    result, report = splice_units(previous, regenerated, scope)

    kept = _nodes_by_id(result)["node_02_practice"].artifacts[0]
    assert kept.origin == ContentOrigin.TEACHER_MANUAL
    assert kept.content_payload.text_content != "La IA intentó reemplazar el material del docente."
    assert report["manual_preserved"] == ["art_02_quiz"]


def test_manual_artifact_omitted_from_a_scoped_node_is_reinserted(sample_math_bundle):
    previous = sample_math_bundle.model_copy(deep=True)
    manual = _nodes_by_id(previous)["node_02_practice"].artifacts[0]
    manual.origin = ContentOrigin.TEACHER_MANUAL

    scope = RegenerationScope(ReviewScopeMode.NODES, node_ids=["node_02_practice"])
    regenerated = previous.model_copy(deep=True)
    _nodes_by_id(regenerated)["node_02_practice"].artifacts = []

    with pytest.raises(ScopeViolationError, match="sin artefactos"):
        splice_units(previous, regenerated, scope)

    replacement = manual.model_copy(deep=True)
    replacement.origin = ContentOrigin.AI_GENERATED
    replacement.artifact_id = "art_nuevo_quiz"
    _nodes_by_id(regenerated)["node_02_practice"].artifacts = [replacement]

    result, report = splice_units(previous, regenerated, scope)
    ids = [a.artifact_id for a in _nodes_by_id(result)["node_02_practice"].artifacts]
    assert ids == ["art_nuevo_quiz", "art_02_quiz"]
    assert report["manual_preserved"] == ["art_02_quiz"]


def test_concept_key_and_missing_nodes_are_violations(sample_math_bundle):
    scope = RegenerationScope(ReviewScopeMode.NODES, node_ids=["node_02_practice"])

    renamed = sample_math_bundle.model_copy(deep=True)
    _nodes_by_id(renamed)["node_02_practice"].concept_key = "clave_inventada"
    with pytest.raises(ScopeViolationError, match="clave conceptual"):
        splice_units(sample_math_bundle, renamed, scope)

    missing = sample_math_bundle.model_copy(deep=True)
    missing.nodes = [n for n in missing.nodes if n.node_id != "node_02_practice"]
    with pytest.raises(ScopeViolationError, match="omite los nodos"):
        splice_units(sample_math_bundle, missing, scope)


# ------------------------------------------------------------------ servicio
def test_scoped_regeneration_leaves_the_rest_of_the_path_untouched(workspace, sample_math_bundle):
    service, _, _ = workspace
    draft = _draft(service, sample_math_bundle)
    original = {n.node_id: n.model_dump() for n in draft.bundle.nodes}

    service.review(
        draft.draft_id,
        "doc_1",
        ReviewAction.REQUEST_REGENERATION,
        "Mejore solo el enunciado de práctica.",
        scope_mode=ReviewScopeMode.NODES,
        target_node_ids=["node_02_practice"],
    )

    def fake(d, instructions, scope):
        assert scope.mode == ReviewScopeMode.NODES and scope.node_ids == ["node_02_practice"]
        unit = subgraph_bundle(d.bundle, scope)
        unit.nodes[0].title = "Práctica con casos del campo"
        return unit, {"model_used": "fake"}

    result = service.regenerate(draft.draft_id, fake)

    assert result.bundle.version == 2
    assert result.bundle.nodes[1].title == "Práctica con casos del campo"
    for node in result.bundle.nodes:
        if node.node_id != "node_02_practice":
            assert node.model_dump() == original[node.node_id]  # intacto, byte a byte
    assert result.generation_metrics["splice"]["nodes_updated"] == ["node_02_practice"]


def test_full_path_regeneration_reinserts_lost_manual_material(workspace, sample_math_bundle):
    service, _, _ = workspace
    previous = sample_math_bundle.model_copy(deep=True)
    manual = _nodes_by_id(previous)["node_01_concept"].artifacts[0]
    manual.origin = ContentOrigin.TEACHER_MANUAL
    draft = _draft(service, previous)
    service.review(draft.draft_id, "doc_1", ReviewAction.REQUEST_REGENERATION, "Cambios generales.")

    fresh = sample_math_bundle.model_copy(deep=True)
    fresh.nodes = [n for n in fresh.nodes if n.node_id != "node_01_concept"]  # la IA borró el nodo entero

    with pytest.raises(ScopeViolationError, match="material propio"):
        service.regenerate(draft.draft_id, lambda d, i, s: (fresh, {}))

    # Si el nodo sobrevive pero el artefacto desaparece, se reinserta y queda registrado.
    fresh = sample_math_bundle.model_copy(deep=True)
    _nodes_by_id(fresh)["node_01_concept"].artifacts = []
    result = service.regenerate(draft.draft_id, lambda d, i, s: (fresh, {}))
    kept = _nodes_by_id(result.bundle)["node_01_concept"].artifacts
    assert [a.artifact_id for a in kept] == [manual.artifact_id]
    assert kept[0].origin == ContentOrigin.TEACHER_MANUAL
    assert result.generation_metrics["manual_reinserted"] == [manual.artifact_id]


# ------------------------------------------------------------------ API
class _EchoUnitGenerator:
    """Devuelve el mismo subgrafo que recibió, con un cambio: simula un modelo obediente."""

    def __init__(self):
        self.messages = None
        self.temperature = None

    def generate_bundle(self, messages, model_preference=None, temperature=None, previous=None, prompt_version=None):
        self.messages = messages
        self.temperature = temperature
        user = messages[-1]["content"]
        start = user.rindex("<bundle_actual>") + len("<bundle_actual>")
        payload = json.loads(user[start:user.index("</bundle_actual>", start)])
        payload["nodes"][0]["title"] = "Práctica con casos del campo"
        return LearningPathBundle.model_validate(payload), {"tier_used": "BACK"}


def _api(service, materials, generator):
    class FakeRetriever:
        def retrieve_context(self, objective, top_k=3, **kwargs):
            return {"query_objective": objective, "retrieved_fragments": []}

    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    app.dependency_overrides[get_generation_service] = lambda: generator
    app.dependency_overrides[get_retriever] = lambda: FakeRetriever()
    return TestClient(app)


def test_review_persists_the_scope_in_the_history(workspace, sample_math_bundle):
    service, materials, _ = workspace
    draft = _draft(service, sample_math_bundle)

    client = _api(service, materials, _EchoUnitGenerator())
    try:
        res = client.post(
            f"/api/v1/drafts/{draft.draft_id}/review",
            headers={"X-User-Id": "doc_1"},
            json={
                "action": "REQUEST_REGENERATION",
                "comment": "Mejore el nodo de práctica.",
                "scope_mode": "NODES",
                "target_node_ids": ["node_02_practice"],
            },
        )
        assert res.status_code == 200, res.text
        record = res.json()["review_history"][-1]
        assert record["scope_mode"] == "NODES"
        assert record["target_node_ids"] == ["node_02_practice"]
    finally:
        app.dependency_overrides.clear()


def test_review_rejects_an_unknown_scope_before_generating(workspace, sample_math_bundle):
    service, materials, _ = workspace
    draft = _draft(service, sample_math_bundle)

    client = _api(service, materials, _EchoUnitGenerator())
    try:
        res = client.post(
            f"/api/v1/drafts/{draft.draft_id}/review",
            headers={"X-User-Id": "doc_1"},
            json={
                "action": "REQUEST_REGENERATION",
                "comment": "Cambie ese nodo.",
                "scope_mode": "NODES",
                "target_node_ids": ["nodo_inexistente"],
            },
        )
        assert res.status_code == 409
        assert "nodo_inexistente" in res.text
    finally:
        app.dependency_overrides.clear()


def test_regenerate_endpoint_sends_only_the_scoped_subgraph(workspace, sample_math_bundle):
    service, materials, _ = workspace
    draft = _draft(service, sample_math_bundle)
    service.review(
        draft.draft_id,
        "doc_1",
        ReviewAction.REQUEST_REGENERATION,
        "Mejore solo el nodo de práctica.",
        scope_mode=ReviewScopeMode.NODES,
        target_node_ids=["node_02_practice"],
    )
    original_other = _nodes_by_id(draft.bundle)["node_01_concept"].model_dump()

    generator = _EchoUnitGenerator()
    client = _api(service, materials, generator)
    try:
        res = client.post(f"/api/v1/drafts/{draft.draft_id}/regenerate", headers={"X-User-Id": "doc_1"})
        assert res.status_code == 200, res.text
        body = res.json()
    finally:
        app.dependency_overrides.clear()

    user = generator.messages[-1]["content"]
    body_start = user.rindex("<bundle_actual>")
    body_end = user.index("</bundle_actual>", body_start)
    assert "node_02_practice" in user[body_start:body_end]
    assert "node_01_concept" not in user[body_start:body_end]
    assert "ÁMBITO DE ESTA EDICIÓN" in user
    assert body["generation_metrics"]["prompt_mode"] == "regeneration_unit"
    assert body["generation_metrics"]["scope"]["mode"] == "NODES"

    nodes = {n["node_id"]: n for n in body["bundle"]["nodes"]}
    assert nodes["node_01_concept"] == original_other
    assert nodes["node_02_practice"]["title"] == "Práctica con casos del campo"
