"""
Pruebas de la regeneración acotada (D-07), fase 1: prompt de edición anclado a la versión vigente.

Cubren que la versión actual viaja en el prompt, que las instrucciones van al final, que los
identificadores son declarados inmutables y que la temperatura de regeneración llega al cliente.
Ver `prototypes/teacher_web_portal/FINDINGS-regeneration.md` para el motivo.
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
from src.cloud_generation_service.config import settings
from src.cloud_generation_service.governance import DraftRepository, MaterialStore, ReviewService
from src.cloud_generation_service.llm.node_prompt import BLOCK_CATALOG_V4, BLOCK_KIND_RULES_V4
from src.cloud_generation_service.llm.prompt_templates import (
    SYSTEM_REGENERATION_EDITOR_PROMPT,
    build_regeneration_messages,
)
from src.cloud_generation_service.llm.tiered_generation import TieredGenerationService
from src.cloud_generation_service.main import app
from src.shared.models import ReviewAction


@pytest.fixture
def workspace(sample_math_bundle):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        materials = MaterialStore(root / "materials", max_upload_mb=1)
        service = ReviewService(DraftRepository(root / "drafts"), materials, bundles_dir=root / "bundles")
        yield service, materials, root


def _messages(sample_math_bundle, instructions="Cambia solo el enunciado del nodo de práctica."):
    return build_regeneration_messages(
        current_bundle=sample_math_bundle.model_dump(mode="json"),
        teacher_instructions=instructions,
        subject="MATHEMATICS",
        grade_level="EGB_SUPERIOR_9NO",
        learning_objective="Resolver ecuaciones de primer grado con una incógnita.",
        bloom_target="APPLY",
        rag_context={
            "query_objective": "ecuaciones",
            "retrieved_fragments": [
                {
                    "curriculum_standard_code": "M.4.1.20",
                    "official_source": "MINEDUC",
                    "content_text": "Resolver ecuaciones lineales.",
                    "documented_misconceptions": ["SIGN_CHANGE_TRANSPOSITION_ERROR"],
                }
            ],
        },
    )


def test_regeneration_prompt_uses_the_editor_system_prompt(sample_math_bundle):
    messages = _messages(sample_math_bundle)
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == SYSTEM_REGENERATION_EDITOR_PROMPT
    # La creación conserva su propio prompt: no se reutiliza el de edición.
    assert "NO estás creando un camino de aprendizaje nuevo" in messages[0]["content"]


def test_regeneration_prompt_declares_immutable_identifiers(sample_math_bundle):
    system = _messages(sample_math_bundle)[0]["content"]
    for field in ("bundle_id", "node_id", "artifact_id", "concept_key"):
        assert field in system
    assert "ALCANCE ESTRICTO" in system and "PRESERVACIÓN LITERAL" in system


def test_current_version_precedes_the_instructions(sample_math_bundle):
    """El bundle va primero y las instrucciones al final, para maximizar la obediencia."""
    user = _messages(sample_math_bundle, instructions="Pide un ejemplo agrario.")[-1]["content"]
    bundle_open = user.index("<bundle_actual>")
    bundle_close = user.index("</bundle_actual>")
    instructions_open = user.index("<instrucciones>")

    assert user.index("node_01_concept") > bundle_open
    assert bundle_close < instructions_open
    assert user.rstrip().endswith("</instrucciones>")
    assert "Pide un ejemplo agrario." in user[instructions_open:]


def test_prompt_carries_the_whole_bundle_with_its_identifiers(sample_math_bundle):
    user = _messages(sample_math_bundle)[-1]["content"]
    payload = json.loads(user[user.index("<bundle_actual>") + len("<bundle_actual>"):user.index("</bundle_actual>")])
    assert payload["bundle_id"] == sample_math_bundle.bundle_id
    assert [n["node_id"] for n in payload["nodes"]] == [n.node_id for n in sample_math_bundle.nodes]
    assert payload["edges"] == [e.model_dump(mode="json") for e in sample_math_bundle.edges]


def test_prompt_keeps_the_curricular_anchor(sample_math_bundle):
    user = _messages(sample_math_bundle)[-1]["content"]
    assert "M.4.1.20" in user and "MINEDUC" in user


def test_few_shot_teaches_a_minimal_edit_with_stable_ids(sample_math_bundle):
    messages = _messages(sample_math_bundle)
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user"]
    before = messages[1]["content"]
    after = json.loads(messages[2]["content"])

    ids_before = [n["node_id"] for n in json.loads(before[before.index("<bundle_actual>") + len("<bundle_actual>"):before.index("</bundle_actual>")])["nodes"]]
    assert [n["node_id"] for n in after["nodes"]] == ids_before
    # El ejemplo muestra una edición mínima: cambia un bloque, agrega otro sin `block_id` y conserva el resto.
    before_payload = json.loads(before[before.index("<bundle_actual>") + len("<bundle_actual>"):before.index("</bundle_actual>")])
    changed = [
        (b["node_id"], i)
        for b, a in zip(before_payload["nodes"], after["nodes"])
        for i, (ba, aa) in enumerate(zip(b["artifacts"], a["artifacts"]))
        if ba != aa
    ]
    assert changed == [("node_02_despeje", 0)]
    old_blocks = before_payload["nodes"][1]["artifacts"][0]["content_payload"]["blocks"]
    new_blocks = after["nodes"][1]["artifacts"][0]["content_payload"]["blocks"]
    assert [b.get("block_id") for b in new_blocks] == [b["block_id"] for b in old_blocks] + [None]
    assert new_blocks[0]["text"] != old_blocks[0]["text"] and new_blocks[1] == old_blocks[1]
    assert "text_content" not in json.dumps(after)


def test_few_shot_example_bundles_are_schema_valid():
    """
    El ejemplo few-shot pasa la misma validación que la respuesta del modelo (el modelo tiende a copiar su
    forma): la versión anterior es la vista sin campos derivados y la respuesta conserva sus `block_id`.
    """
    from src.cloud_generation_service.llm.prompt_templates import _regeneration_few_shot_example
    from src.cloud_generation_service.validation.block_rules import validate_model_bundle
    from src.cloud_generation_service.validation.schema_validator import SyntacticValidator

    messages = _regeneration_few_shot_example()
    before_user, after_assistant = messages[0]["content"], messages[1]["content"]
    before = json.loads(before_user[before_user.index("<bundle_actual>") + len("<bundle_actual>"):before_user.index("</bundle_actual>")])

    is_valid, previous, errors = validate_model_bundle(SyntacticValidator(), before)
    assert is_valid, errors
    is_valid, edited, errors = validate_model_bundle(SyntacticValidator(), json.loads(after_assistant), previous)
    assert is_valid, errors
    blocks = edited.nodes[1].artifacts[0].content_payload.blocks
    assert [b.block_id for b in blocks] == ["art_02_enunciado_b01", "art_02_enunciado_b02", "art_02_enunciado_b03"]


class _TemperatureClient:
    """Cliente mínimo que registra la temperatura aplicada antes de invocarse."""

    def __init__(self, payload):
        self.payload = payload
        self.temperature = None
        self.calls = 0

    def is_configured(self) -> bool:
        return True

    def invoke_structured_generation(self, messages):
        self.calls += 1
        return self.payload, {"total_tokens": 5, "generation_time_ms": 1, "model": "fake"}


def test_regeneration_temperature_reaches_every_tier(sample_math_bundle):
    payload = sample_math_bundle.model_dump(mode="json")
    back, cloud = _TemperatureClient(payload), _TemperatureClient(payload)
    svc = TieredGenerationService(back_client_factory=lambda: back, cloud_client_factory=lambda m=None: cloud)

    svc.generate_bundle([{"role": "user", "content": "edita"}], temperature=0.0)

    assert back.temperature == 0.0 and cloud.temperature == 0.0


def test_regeneration_temperature_is_optional(sample_math_bundle):
    """Sin temperatura explícita el cliente conserva la suya (la creación no cambia)."""
    payload = sample_math_bundle.model_dump(mode="json")
    back = _TemperatureClient(payload)
    svc = TieredGenerationService(back_client_factory=lambda: back, cloud_client_factory=lambda m=None: _TemperatureClient(payload))

    svc.generate_bundle([{"role": "user", "content": "genera"}])

    assert back.temperature is None


def test_regenerate_endpoint_sends_the_anchored_editor_prompt(workspace, sample_math_bundle):
    service, materials, _ = workspace
    draft = service.create_draft(
        "doc_1",
        sample_math_bundle,
        {
            "subject": "MATHEMATICS",
            "grade_level": "EGB_SUPERIOR_9NO",
            "learning_objective": "Resolver ecuaciones de primer grado con una incógnita en Q.",
            "bloom_target": "APPLY",
        },
        {"model_used": "x"},
    )
    service.review(draft.draft_id, "doc_1", ReviewAction.REQUEST_REGENERATION, "Use un ejemplo del campo.")
    captured = {}

    class CapturingGenerator:
        def generate_bundle(self, messages, model_preference=None, temperature=None, previous=None, prompt_version=None):
            captured["messages"] = messages
            captured["temperature"] = temperature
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
        res = client.post(f"/api/v1/drafts/{draft.draft_id}/regenerate", headers={"X-User-Id": "doc_1"})
        assert res.status_code == 200, res.text
        body = res.json()
    finally:
        app.dependency_overrides.clear()

    messages = captured["messages"]
    assert messages[0]["content"] == SYSTEM_REGENERATION_EDITOR_PROMPT
    user = messages[-1]["content"]
    assert "<bundle_actual>" in user and user.rstrip().endswith("</instrucciones>")
    assert "Use un ejemplo del campo." in user[user.index("<instrucciones>"):]
    assert "node_01_concept" in user[user.index("<bundle_actual>"):user.index("</bundle_actual>")]
    assert captured["temperature"] == settings.regeneration_temperature == 0.0
    assert body["generation_metrics"]["prompt_mode"] == "regeneration"
    assert body["generation_metrics"]["temperature"] == 0.0
    assert body["generation_metrics"]["prompt_id"] == "cloud.regeneration"
    assert body["generation_metrics"]["prompt_version"] == "regeneration-v3"
    assert body["bundle"]["version"] == 2


def test_regeneration_v3_shares_the_node_v4_block_rules_and_catalog():
    """B-D16: al editar un camino, el modelo conoce los intervalos sin cota igual que al materializarlo."""
    assert BLOCK_KIND_RULES_V4 in SYSTEM_REGENERATION_EDITOR_PROMPT
    assert BLOCK_CATALOG_V4 in SYSTEM_REGENERATION_EDITOR_PROMPT
    assert "unbounded_end" in SYSTEM_REGENERATION_EDITOR_PROMPT
