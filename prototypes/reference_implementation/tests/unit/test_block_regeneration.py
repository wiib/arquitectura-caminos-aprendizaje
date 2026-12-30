"""
Pruebas de la regeneración con cuerpo por bloques (ADR-014, fase 3b de `PLAN-block-artifacts.md`).

Cubren la identidad de los bloques frente a la versión previa (B-O6), la devolución de los archivos de
los espacios MEDIA, el prompt `regeneration-v3`, la vista compacta de `<bundle_actual>`, el aviso de
regeneración sin cambios y la regeneración de bloques elegidos (fase 4a, `B-D12`). El modelo es un cliente falso que edita el bundle que recibe; no se realizan
llamadas reales a ningún modelo.
"""

import copy
import json
import tempfile
import zipfile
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
    diff_bundles,
)
from src.cloud_generation_service.governance.change_audit import verify_locality
from src.cloud_generation_service.llm.node_prompt import BLOCK_CATALOG_V4, SYSTEM_NODE_MATERIALIZER_PROMPT_V4
from src.cloud_generation_service.llm.prompt_templates import (
    SYSTEM_REGENERATION_EDITOR_PROMPT,
    build_regeneration_messages,
    regeneration_view,
)
from src.cloud_generation_service.llm.tiered_generation import TieredGenerationService
from src.cloud_generation_service.main import app
from src.cloud_generation_service.validation.block_rules import (
    layout_rule,
    resolve_block_ids,
    restore_media_assets,
    validate_model_bundle,
)
from src.cloud_generation_service.validation.schema_validator import SyntacticValidator
from src.shared.models import (
    ArtifactType,
    ContentOrigin,
    MediaAssetRef,
    ReviewAction,
    ReviewScopeMode,
    ReviewStatus,
    TextBlock,
    derive_text_content,
)
from src.shared.verbalization import verbalize

REQUEST = {
    "subject": "MATHEMATICS",
    "grade_level": "EGB_SUPERIOR_9NO",
    "learning_objective": "Resolver ecuaciones de primer grado con una incógnita en Q.",
    "bloom_target": "APPLY",
}


def text(role, body="Texto pedagógico claro para el estudiante de noveno."):
    return {"kind": "TEXT", "role": role, "text": body}


def media():
    return {
        "kind": "MEDIA",
        "media_kind": "IMAGE",
        "request": {
            "description": "Una balanza de dos platos en equilibrio con bloques iguales.",
            "purpose": "Mostrar que la igualdad se conserva al operar en ambos lados.",
        },
        "accessibility": {
            "alt_text": "Balanza de dos platos en equilibrio.",
            "long_description": "Cada plato tiene la misma cantidad de bloques y la balanza está nivelada.",
        },
    }


def question():
    return {
        "kind": "QUESTION",
        "rubric": {
            "question_prompt": "¿Cuál es el valor de x en 2x + 4 = 14?",
            "options": [
                {"option_id": "opt_ok", "text": "x = 5", "pedagogical_explanation": "Correcto: 2x = 10 y x = 5.", "is_correct": True},
                {
                    "option_id": "opt_sign",
                    "text": "x = 9",
                    "pedagogical_explanation": "Sumaste 4 en lugar de restarlo al despejar.",
                    "is_correct": False,
                    "misconception_type": "SIGN_CHANGE_TRANSPOSITION_ERROR",
                },
            ],
        },
    }


BLOCKS = [text("INTRO", "Hoy veremos qué es una ecuación."), text("DEFINITION"), media(), text("SUMMARY", "Una ecuación es una igualdad.")]


def bundle_with_blocks(sample_math_bundle, blocks=None, asset=None):
    """`art_01_intro` con bloques `_b01`–`_b04`; el tercero es un espacio MEDIA, con archivo si se indica."""
    payload = sample_math_bundle.model_dump(mode="json")
    payload["nodes"][0]["artifacts"][0]["content_payload"]["blocks"] = copy.deepcopy(blocks or BLOCKS)
    is_valid, bundle, errors = validate_model_bundle(SyntacticValidator(), payload)
    assert is_valid, errors
    if asset:
        bundle.nodes[0].artifacts[0].content_payload.blocks[2].asset = MediaAssetRef(asset_id=asset)
    return bundle


def model_answer(bundle, edit=None):
    """Lo que devolvería un modelo obediente: la vista que recibe, con el cambio aplicado."""
    payload = regeneration_view(bundle.model_dump(mode="json"))
    if edit:
        edit(payload["nodes"][0]["artifacts"][0]["content_payload"]["blocks"])
    return payload


def insert_explanation(blocks):
    blocks.insert(2, text("EXPLANATION", "Explicación nueva que pidió la docente."))


def ids(bundle):
    return [block.block_id for block in bundle.nodes[0].artifacts[0].content_payload.blocks]


# ---------------------------------------------------------------------------
# Identidad de los bloques (B-O6)
# ---------------------------------------------------------------------------


def test_known_ids_are_kept_and_new_blocks_numbered_after_the_highest():
    known = {"a_b01", "a_b02"}
    assert resolve_block_ids("a", ["a_b01", None, "a_b02"], known) == ["a_b01", "a_b03", "a_b02"]


def test_repeated_foreign_and_invented_ids_are_renumbered():
    known = {"a_b01", "a_b02"}
    proposed = ["a_b01", "a_b01", "z_b02", "a_b09", 7]
    assert resolve_block_ids("a", proposed, known) == ["a_b01", "a_b03", "a_b04", "a_b05", "a_b06"]


def test_without_a_previous_version_numbering_is_positional():
    assert resolve_block_ids("a", ["x", None, "a_b01"], set()) == ["a_b01", "a_b02", "a_b03"]


def test_an_inserted_block_keeps_the_later_ids_and_the_diff_shows_only_it(sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle)

    is_valid, regenerated, errors = validate_model_bundle(
        SyntacticValidator(), model_answer(previous, insert_explanation), previous
    )

    assert is_valid, errors
    assert ids(regenerated) == ["art_01_intro_b01", "art_01_intro_b02", "art_01_intro_b05", "art_01_intro_b03", "art_01_intro_b04"]
    assert diff_bundles(previous, regenerated)["artifacts_modified"][0]["blocks"] == {
        "added": ["art_01_intro_b05"],
        "removed": [],
        "modified": [],
        "reordered": False,
    }


def test_one_shot_validation_keeps_positional_ids(sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle)

    is_valid, generated, errors = validate_model_bundle(SyntacticValidator(), model_answer(previous, insert_explanation))

    assert is_valid, errors
    assert ids(generated) == [f"art_01_intro_b0{n}" for n in range(1, 6)]


# ---------------------------------------------------------------------------
# Archivos de los espacios MEDIA
# ---------------------------------------------------------------------------


def test_view_drops_server_owned_fields_only_in_artifacts_with_blocks(sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle, asset="img_0001")
    dumped = previous.model_dump(mode="json")

    view = regeneration_view(dumped)

    with_blocks = view["nodes"][0]["artifacts"][0]["content_payload"]
    assert not {"text_content", "assessment_rubric", "speech_text"} & with_blocks.keys()
    assert all("asset" not in block for block in with_blocks["blocks"])
    assert view["nodes"][1]["artifacts"][0]["content_payload"]["text_content"].startswith("Resuelve")
    assert dumped["nodes"][0]["artifacts"][0]["content_payload"]["blocks"][2]["asset"] == {"asset_id": "img_0001"}


def test_a_surviving_media_slot_gets_its_asset_back(sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle, asset="img_0001")
    _, candidate, errors = validate_model_bundle(SyntacticValidator(), model_answer(previous), previous)
    assert not errors

    restored = restore_media_assets(candidate, previous)

    assert restored == ["art_01_intro_b03"]
    assert candidate == previous


def test_a_removed_or_replaced_media_slot_is_not_restored(sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle, asset="img_0001")
    _, removed, errors = validate_model_bundle(
        SyntacticValidator(), model_answer(previous, lambda blocks: blocks.pop(2)), previous
    )
    assert not errors
    replaced = previous.model_copy(deep=True)
    replaced.nodes[0].artifacts[0].content_payload.blocks[2] = TextBlock(
        kind="TEXT", block_id="art_01_intro_b03", role="EXPLANATION", text="Ahora es una explicación en texto."
    )

    assert restore_media_assets(removed, previous) == []
    assert restore_media_assets(replaced, previous) == []


# ---------------------------------------------------------------------------
# Prompt regeneration-v3 y vista compacta
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("artifact_type", list(ArtifactType))
def test_prompt_states_the_validator_sequence_for_every_type(artifact_type):
    assert f"{artifact_type.value}: {layout_rule(artifact_type)}" in SYSTEM_REGENERATION_EDITOR_PROMPT


def test_prompt_shares_the_block_catalog_and_matches_the_question_rule():
    assert BLOCK_CATALOG_V4 in SYSTEM_REGENERATION_EDITOR_PROMPT and BLOCK_CATALOG_V4 in SYSTEM_NODE_MATERIALIZER_PROMPT_V4
    assert "entre 2 y 5 opciones y exactamente una correcta" in SYSTEM_REGENERATION_EDITOR_PROMPT
    assert "2 a 3 distractores" not in SYSTEM_REGENERATION_EDITOR_PROMPT
    assert "Un bloque nuevo va sin `block_id`" in SYSTEM_REGENERATION_EDITOR_PROMPT


def test_current_version_travels_as_compact_json_without_derived_fields(sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle, asset="img_0001")
    user = build_regeneration_messages(
        current_bundle=previous.model_dump(mode="json"),
        teacher_instructions="Agrega una explicación.",
        **REQUEST,
        rag_context={"retrieved_fragments": []},
    )[-1]["content"]

    sent = user[user.index("<bundle_actual>\n") + len("<bundle_actual>\n"):user.index("\n</bundle_actual>")]

    assert "\n" not in sent and '"asset"' not in sent
    assert json.loads(sent) == regeneration_view(previous.model_dump(mode="json"))
    assert len(sent) < len(json.dumps(previous.model_dump(mode="json"), ensure_ascii=False, indent=2))


# ---------------------------------------------------------------------------
# Regeneración por la API con un modelo falso
# ---------------------------------------------------------------------------


class EditingClient:
    """Cliente falso: lee `<bundle_actual>` del último mensaje y devuelve la vista con `edit` aplicado."""

    def __init__(self, edit=None):
        self.edit = edit
        self.messages = []

    def is_configured(self):
        return True

    def invoke_structured_generation(self, messages):
        self.messages.append(messages)
        user = messages[-1]["content"]
        start = user.rindex("<bundle_actual>") + len("<bundle_actual>")
        payload = json.loads(user[start:user.index("</bundle_actual>", start)])
        if self.edit:
            self.edit(payload["nodes"][0]["artifacts"][0]["content_payload"]["blocks"])
        return payload, {"total_tokens": 100, "generation_time_ms": 5, "model": "fake-model"}


@pytest.fixture
def regenerate(sample_math_bundle):
    """Crea un borrador con bloques y un archivo de imagen, pide regenerar `node_01_concept` y ejecuta."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        materials = MaterialStore(root / "materials", max_upload_mb=1)
        service = ReviewService(DraftRepository(root / "drafts"), materials, bundles_dir=root / "bundles")

        class FakeRetriever:
            def retrieve_context(self, objective, top_k=3, **kwargs):
                return {"query_objective": objective, "retrieved_fragments": []}

        def run(edit=None, **scope):
            bundle = bundle_with_blocks(sample_math_bundle, asset="img_0001")
            draft = service.create_draft("doc_1", bundle, REQUEST, {"model_used": "x"})
            service.review(
                draft.draft_id,
                "doc_1",
                ReviewAction.REQUEST_REGENERATION,
                "Agrega una explicación después de la definición.",
                scope_mode=ReviewScopeMode.NODES,
                **(scope or {"target_node_ids": ["node_01_concept"]}),
            )
            client = EditingClient(edit)
            generator = TieredGenerationService(
                back_client_factory=lambda: client, cloud_client_factory=lambda m=None: client
            )
            app.dependency_overrides[get_review_service] = lambda: service
            app.dependency_overrides[get_material_store] = lambda: materials
            app.dependency_overrides[get_generation_service] = lambda: generator
            app.dependency_overrides[get_retriever] = lambda: FakeRetriever()
            try:
                api = TestClient(app)
                headers = {"X-User-Id": "doc_1"}
                res = api.post(f"/api/v1/drafts/{draft.draft_id}/regenerate", headers=headers)
                assert res.status_code == 200, res.text
                diff = api.get(f"/api/v1/drafts/{draft.draft_id}/diff", headers=headers)
                assert diff.status_code == 200, diff.text
                return bundle, res.json(), diff.json(), client.messages
            finally:
                app.dependency_overrides.clear()

        yield run


def test_scoped_regeneration_keeps_ids_assets_and_reports_only_the_real_change(regenerate):
    before, body, diff, _ = regenerate(insert_explanation)

    blocks = body["bundle"]["nodes"][0]["artifacts"][0]["content_payload"]["blocks"]
    assert [block["block_id"] for block in blocks] == [
        "art_01_intro_b01", "art_01_intro_b02", "art_01_intro_b05", "art_01_intro_b03", "art_01_intro_b04"
    ]
    assert blocks[3]["asset"] == {"asset_id": "img_0001"}
    metrics = body["generation_metrics"]
    assert metrics["prompt_version"] == "regeneration-v3"
    assert metrics["media_restored"] == ["art_01_intro_b03"]
    assert metrics["unchanged"] is False
    assert diff["changes"]["artifacts_modified"][0]["blocks"] == {
        "added": ["art_01_intro_b05"],
        "removed": [],
        "modified": [],
        "reordered": False,
    }


def test_identical_answer_is_flagged_and_still_saved(regenerate):
    before, body, diff, _ = regenerate()

    assert body["generation_metrics"]["unchanged"] is True
    assert body["status"] == "PENDING_REVIEW" and body["bundle"]["version"] == before.version + 1
    assert diff["changes"]["artifacts_modified"] == []


# ---------------------------------------------------------------------------
# Regeneración de bloques elegidos (fase 4a, B-D12)
# ---------------------------------------------------------------------------


def two_artifact_bundle(sample_math_bundle, asset=None):
    """`art_01_intro` con bloques y `art_02_quiz` (otro nodo) también con bloques."""
    payload = bundle_with_blocks(sample_math_bundle).model_dump(mode="json")
    payload["nodes"][1]["artifacts"][0]["content_payload"]["blocks"] = [text("PROBLEM", "Lee la ecuación 2x + 4 = 14."), question()]
    is_valid, bundle, errors = validate_model_bundle(SyntacticValidator(), payload)
    assert is_valid, errors
    if asset:
        bundle.nodes[0].artifacts[0].content_payload.blocks[2].asset = MediaAssetRef(asset_id=asset)
    return bundle


@pytest.fixture
def service():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        yield ReviewService(DraftRepository(root / "drafts"), MaterialStore(root / "materials", max_upload_mb=1), bundles_dir=root / "bundles")


def request_blocks(service, bundle, block_ids, mode=ReviewScopeMode.NODES, **extra):
    draft = service.create_draft("doc_1", bundle, REQUEST, {"model_used": "x"})
    service.review(
        draft.draft_id, "doc_1", ReviewAction.REQUEST_REGENERATION, "Rehaz la definición con un ejemplo.",
        scope_mode=mode, target_block_ids=block_ids, **extra,
    )
    return draft.draft_id


@pytest.mark.parametrize(
    "block_ids, extra, mode, manual, message",
    [
        (["art_01_intro_b09"], {}, ReviewScopeMode.NODES, False, "no contiene los bloques"),
        (["art_01_intro_b02", "art_02_quiz_b01"], {}, ReviewScopeMode.NODES, False, "un solo artefacto"),
        (["art_01_intro_b02"], {"target_node_ids": ["node_02_practice"]}, ReviewScopeMode.NODES, False, "solo se admiten su nodo"),
        (["art_01_intro_b02"], {}, ReviewScopeMode.NODES, True, "material propio del docente"),
        (["art_01_intro_b03"], {}, ReviewScopeMode.NODES, False, "ya tiene un archivo"),
        (["art_01_intro_b02"], {}, ReviewScopeMode.FULL_PATH, False, "requiere el ámbito NODES"),
    ],
)
def test_block_scope_is_rejected_when_requested(service, sample_math_bundle, block_ids, extra, mode, manual, message):
    bundle = two_artifact_bundle(sample_math_bundle, asset="img_0001")
    if manual:
        bundle.nodes[0].artifacts[0].origin = ContentOrigin.TEACHER_MANUAL
    draft = service.create_draft("doc_1", bundle, REQUEST, {"model_used": "x"})

    with pytest.raises(ScopeViolationError, match=message):
        service.review(
            draft.draft_id, "doc_1", ReviewAction.REQUEST_REGENERATION, "Rehaz este paso.",
            scope_mode=mode, target_block_ids=block_ids, **extra,
        )

    assert service.repo.get(draft.draft_id).status == ReviewStatus.PENDING_REVIEW


def test_only_the_requested_blocks_change(service, sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle, asset="img_0001")
    draft_id = request_blocks(service, previous, ["art_01_intro_b02"])

    def rewrite(blocks):
        blocks[1]["text"] = "Una ecuación es una igualdad con una incógnita, como 2x + 4 = 14."
        blocks[3]["text"] = "Cambio que nadie pidió en el resumen."

    def answer(draft, instructions, scope):
        payload = model_answer(previous, rewrite)
        payload["nodes"][0]["artifacts"][0]["content_payload"]["hints"] = ["Pista que nadie pidió."]
        _, candidate, errors = validate_model_bundle(SyntacticValidator(), payload, previous)
        assert not errors
        return candidate, {}

    result = service.regenerate(draft_id, answer)

    before, after = previous.nodes[0].artifacts[0], result.bundle.nodes[0].artifacts[0]
    assert after.content_payload.blocks[1].text.startswith("Una ecuación es una igualdad con una incógnita")
    assert [b for i, b in enumerate(after.content_payload.blocks) if i != 1] == [
        b for i, b in enumerate(before.content_payload.blocks) if i != 1
    ]
    assert after.content_payload.hints == before.content_payload.hints
    assert "incógnita, como 2x + 4 = 14" in after.content_payload.text_content
    assert result.bundle.nodes[1:] == previous.nodes[1:] and result.bundle.edges == previous.edges
    metrics = result.generation_metrics
    assert metrics["splice"]["blocks_updated"] == ["art_01_intro_b02"]
    assert metrics["scope_audit"]["candidate"]["ignored_blocks"] == ["art_01_intro_b04"]
    assert diff_bundles(previous, result.bundle)["artifacts_modified"][0]["blocks"]["modified"] == ["art_01_intro_b02"]


def _answer_with(previous, edits):
    """`regenerate_fn` que devuelve, en cada intento, la vista con la edición correspondiente."""
    calls = []

    def answer(draft, instructions, scope):
        calls.append(scope.retry_note)
        payload = model_answer(previous, edits[min(len(calls), len(edits)) - 1])
        _, candidate, errors = validate_model_bundle(SyntacticValidator(), payload, previous)
        assert not errors, errors
        return candidate, {}

    return answer, calls


def test_a_block_that_changes_its_role_is_rejected_and_retried(service, sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle)
    draft_id = request_blocks(service, previous, ["art_01_intro_b02"])

    def wrong_role(blocks):
        blocks[1] = {**text("EXPLANATION", "Ahora es una explicación."), "block_id": blocks[1]["block_id"]}

    def right(blocks):
        blocks[1]["text"] = "Definición reescrita con un ejemplo cotidiano."

    answer, calls = _answer_with(previous, [wrong_role, right])
    result = service.regenerate(draft_id, answer)

    assert calls[0] == "" and "cambió la clase" in calls[1]
    assert result.generation_metrics["scope_audit"]["retry"]["first_error"].startswith("El modelo cambió la clase")
    assert result.bundle.nodes[0].artifacts[0].content_payload.blocks[1].text == "Definición reescrita con un ejemplo cotidiano."


def test_a_missing_block_fails_twice_and_leaves_the_draft_untouched(service, sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle)
    draft_id = request_blocks(service, previous, ["art_01_intro_b02"])

    def drop_id(blocks):
        del blocks[1]["block_id"]  # el servidor le da un número nuevo: el bloque pedido no vuelve

    answer, calls = _answer_with(previous, [drop_id])
    with pytest.raises(ScopeViolationError, match="omite los bloques solicitados: art_01_intro_b02"):
        service.regenerate(draft_id, answer)

    draft = service.repo.get(draft_id)
    assert len(calls) == 2
    assert draft.status == ReviewStatus.REGENERATION_REQUESTED and draft.bundle == previous


def test_locality_check_catches_a_change_outside_the_blocks(sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle)
    result = previous.model_copy(deep=True)
    result.nodes[0].artifacts[0].content_payload.blocks[3].text = "Resumen alterado por un empalme defectuoso."
    scope = RegenerationScope(ReviewScopeMode.NODES, block_ids=["art_01_intro_b02"])

    assert verify_locality(previous, result, scope) == ["bloque fuera del ámbito modificado: 'art_01_intro_b04'"]


def test_block_regeneration_through_the_api(regenerate):
    def rewrite(blocks):
        blocks[1]["text"] = "Una ecuación es una igualdad con una incógnita, como 2x + 4 = 14."

    _, body, diff, messages = regenerate(rewrite, target_block_ids=["art_01_intro_b02"])

    user = messages[0][-1]["content"]
    sent = json.loads(user[user.rindex("<bundle_actual>") + len("<bundle_actual>"):user.rindex("</bundle_actual>")])
    assert [n["node_id"] for n in sent["nodes"]] == ["node_01_concept"]
    assert [a["artifact_id"] for a in sent["nodes"][0]["artifacts"]] == ["art_01_intro"]
    assert "solo los bloques art_01_intro_b02 del artefacto 'art_01_intro'" in user
    metrics = body["generation_metrics"]
    assert metrics["prompt_mode"] == "regeneration_block"
    assert metrics["scope"]["block_ids"] == ["art_01_intro_b02"]
    assert metrics["splice"]["blocks_updated"] == ["art_01_intro_b02"]
    assert body["review_history"][-1]["target_block_ids"] == ["art_01_intro_b02"]
    assert diff["changes"]["artifacts_modified"][0]["blocks"] == {
        "added": [],
        "removed": [],
        "modified": ["art_01_intro_b02"],
        "reordered": False,
    }


def test_approval_derives_speech_text_from_the_packaged_blocks(sample_math_bundle, tmp_path):
    """ADR-014 §9: al aprobar, el `.bundle` lleva `speech_text` verbalizado a partir de los bloques."""
    service = ReviewService(
        DraftRepository(tmp_path / "drafts"),
        MaterialStore(tmp_path / "materials", max_upload_mb=1),
        bundles_dir=tmp_path / "bundles",
    )
    blocks = [
        text("INTRO", "Hoy veremos qué es una ecuación: 2x + 4 = 14."),
        text("DEFINITION"),
        media(),
        text("SUMMARY", "Una ecuación es una igualdad."),
    ]
    bundle = bundle_with_blocks(sample_math_bundle, blocks=blocks)
    draft = service.create_draft("doc_1", bundle, REQUEST, {"model_used": "x"})
    service.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)

    package = next((tmp_path / "bundles").glob("*.bundle"))
    with zipfile.ZipFile(package) as zf:
        artifact = json.loads(zf.read("artifacts/art_01_intro.json"))

    expected = verbalize(derive_text_content(bundle.nodes[0].artifacts[0].content_payload.blocks))
    assert artifact["content_payload"]["speech_text"] == expected
    assert "2x más 4 igual a 14" in expected
