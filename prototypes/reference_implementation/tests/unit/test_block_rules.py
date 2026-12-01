"""
Pruebas de las reglas del cuerpo por bloques en el servidor (ADR-014, fase 2 del plan).

Cubren la salida del modelo (identidad por posición, campos derivados, secuencias por tipo y
prohibiciones), el bucle de reparación con un cliente falso, la edición manual del docente, el material
FINAL, la guía de video y el diff por bloques. No se realizan llamadas reales a ningún modelo.
"""

import copy
import tempfile
from pathlib import Path

import pytest

from src.cloud_generation_service.governance import (
    DraftRepository,
    MaterialStore,
    RegenerationScope,
    ReviewService,
    diff_bundles,
    splice_units,
)
from src.cloud_generation_service.validation.block_rules import (
    layout_rule,
    normalize_teacher_blocks,
    prepare_model_payload,
    validate_model_bundle,
)
from src.cloud_generation_service.validation.node_validator import (
    NodeArtifactLoopController,
    NodeArtifactValidator,
)
from src.cloud_generation_service.validation.schema_validator import SyntacticValidator
from src.shared.models import (
    ArtifactType,
    ContentOrigin,
    LearningPathBundle,
    MaterialRole,
    ReviewScopeMode,
    VideoProductionBrief,
)

# ---------------------------------------------------------------------------
# Fábricas de bloques y artefactos
# ---------------------------------------------------------------------------

ACCESSIBILITY = {
    "alt_text": "Gráfica de la recta y = 2x + 4 en el plano.",
    "long_description": "La recta corta el eje y en 4 y sube dos unidades por cada unidad de x.",
}


def text(role, body="Texto pedagógico claro para el estudiante de noveno."):
    return {"kind": "TEXT", "role": role, "text": body}


def steps(final_answer="x = 5"):
    block = {
        "kind": "STEPS",
        "steps": [
            {"label": "Restar 4", "text": "Restamos 4 en ambos miembros.", "expression": "2x = 10"},
            {"label": "Dividir entre 2", "text": "Dividimos ambos miembros entre 2."},
        ],
    }
    if final_answer is not None:
        block["final_answer"] = final_answer
    return block


def visual():
    return {
        "kind": "VISUAL",
        "spec": {
            "kind": "CARTESIAN_PLOT",
            "x_min": -10,
            "x_max": 10,
            "y_min": -10,
            "y_max": 20,
            "x_label": "x",
            "y_label": "y",
            "series": [{"label": "y = 2x + 4", "slope": 2, "intercept": 4}],
            "accessibility": ACCESSIBILITY,
        },
    }


def media(media_kind="IMAGE", asset=None):
    block = {
        "kind": "MEDIA",
        "media_kind": media_kind,
        "request": {
            "description": "Una balanza de dos platos en equilibrio con bloques iguales.",
            "purpose": "Mostrar que la igualdad se conserva al operar en ambos lados.",
        },
        "accessibility": {
            "alt_text": "Balanza de dos platos en equilibrio.",
            "long_description": "Cada plato tiene la misma cantidad de bloques y la balanza está nivelada.",
        },
    }
    if asset is not None:
        block["asset"] = asset
    return block


def rubric(correct=("x = 5", True)):
    return {
        "question_prompt": "¿Cuál es el valor de x en 2x + 4 = 14?",
        "options": [
            {
                "option_id": "opt_ok",
                "text": correct[0],
                "is_correct": correct[1],
                "pedagogical_explanation": "Correcto: 2x = 10 y x = 5.",
            },
            {
                "option_id": "opt_sign",
                "text": "x = 9",
                "is_correct": False,
                "pedagogical_explanation": "Sumaste 4 en lugar de restarlo al despejar.",
                "misconception_type": "SIGN_CHANGE_TRANSPOSITION_ERROR",
            },
        ],
    }


def question(**kwargs):
    return {"kind": "QUESTION", "rubric": rubric(**kwargs)}


TEMPLATE = {
    "template_id": "tpl_rule",
    "feedback_category": "SOCRATIC_HINT",
    "raw_template_text": "Recuerda que {rule}.",
    "variables": ["rule"],
}


def artifact(artifact_id, artifact_type, blocks, **payload):
    content = {"hints": ["Una pista socrática."], "static_templates": [TEMPLATE], "blocks": blocks}
    content.update(payload)
    return {"artifact_id": artifact_id, "artifact_type": artifact_type, "content_payload": content}


def node_two(worked=None, practice=None, video=None):
    """Nodo `node_02` del esqueleto de prueba: ejemplo resuelto, ejercicio y video."""
    return {
        "node_id": "node_02",
        "artifacts": [
            artifact("art_02_01", "WORKED_EXAMPLE", worked or [text("PROBLEM", "Resuelve 2x + 4 = 14."), steps()]),
            artifact("art_02_02", "PRACTICE_EXERCISE", practice or [text("PROBLEM", "Resuelve 3x - 5 = 16."), question()]),
            artifact("art_02_03", "VIDEO_LESSON", video or [text("INTRO", "Video breve sobre la transposición."), media("VIDEO")]),
        ],
    }


def node_one(analogy=None, assessment=None):
    """Nodo `node_01`: analogía contextual y evaluación formativa."""
    return {
        "node_id": "node_01",
        "artifacts": [
            artifact(
                "art_01_01",
                "CONTEXTUAL_ANALOGY",
                analogy or [text("CONTEXT", "Una balanza del mercado."), media(), text("EXPLANATION")],
            ),
            artifact("art_01_02", "FORMATIVE_ASSESSMENT", assessment or [text("PROBLEM", "Lee la ecuación."), question()]),
        ],
    }


def validate(sample_skeleton, node_id, payload):
    node = next(node for node in sample_skeleton.nodes if node.node_id == node_id)
    return NodeArtifactValidator().validate(payload, node=node)


def assert_rejected(sample_skeleton, node_id, payload, fragment):
    is_valid, _, errors, _ = validate(sample_skeleton, node_id, payload)
    assert not is_valid
    assert any(fragment in error for error in errors), errors


# ---------------------------------------------------------------------------
# Salida del modelo: identidad y campos derivados
# ---------------------------------------------------------------------------


def test_valid_blocks_get_server_ids_and_derived_fields(sample_skeleton):
    is_valid, payload, errors, _ = validate(sample_skeleton, "node_02", node_two())

    assert is_valid, errors
    worked, practice, video = payload.artifacts
    assert [block.block_id for block in worked.content_payload.blocks] == ["art_02_01_b01", "art_02_01_b02"]
    assert worked.content_payload.text_content.startswith("Resuelve 2x + 4 = 14.\n\nRestar 4:")
    assert worked.content_payload.text_content.endswith("Resultado: x = 5")
    assert practice.content_payload.assessment_rubric.question_prompt.startswith("¿Cuál es el valor")
    assert video.content_payload.blocks[1].media_kind.value == "VIDEO"


def test_model_text_and_ids_are_replaced_with_a_warning(sample_skeleton):
    payload = node_two()
    worked = payload["artifacts"][0]["content_payload"]
    worked["text_content"] = "Texto escrito por el modelo que el servidor descarta."
    worked["blocks"][0]["block_id"] = "inventado"

    is_valid, normalized, errors, warnings = validate(sample_skeleton, "node_02", payload)

    assert is_valid, errors
    content = normalized.artifacts[0].content_payload
    assert content.blocks[0].block_id == "art_02_01_b01"
    assert "descarta" not in content.text_content
    assert any("block_id propuestos por el modelo" in warning for warning in warnings)


def test_model_rubric_is_replaced_by_the_question_block(sample_skeleton):
    payload = node_one()
    payload["artifacts"][1]["content_payload"]["assessment_rubric"] = rubric(correct=("x = 7", True))

    is_valid, normalized, errors, _ = validate(sample_skeleton, "node_01", payload)

    assert is_valid, errors
    assert normalized.artifacts[1].content_payload.assessment_rubric.options[0].text == "x = 5"


def test_text_content_is_not_required_from_the_model(sample_skeleton):
    payload = node_two()
    for item in payload["artifacts"]:
        item["content_payload"].pop("text_content", None)

    is_valid, _, errors, _ = validate(sample_skeleton, "node_02", payload)

    assert is_valid, errors


def test_invalid_blocks_report_block_errors_not_text_errors(sample_skeleton):
    payload = node_two(worked=[text("PROBLEM", "Resuelve."), {"kind": "STEPS", "steps": []}])

    is_valid, _, errors, _ = validate(sample_skeleton, "node_02", payload)

    assert not is_valid
    assert any("blocks" in error for error in errors)
    assert not any("text_content" in error for error in errors)


def test_derived_text_must_be_useful(sample_skeleton):
    payload = node_two(
        video=[text("INTRO", "Video."), media("VIDEO")],
    )
    assert_rejected(sample_skeleton, "node_02", payload, "el texto de los bloques debe sumar al menos")


def test_prepare_does_not_mutate_the_input():
    payload = node_two()
    original = copy.deepcopy(payload)

    prepare_model_payload(payload)

    assert payload == original


# ---------------------------------------------------------------------------
# Secuencias por tipo y prohibiciones
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "worked, fragment",
    [
        ([steps(), text("PROBLEM", "Resuelve 2x + 4 = 14.")], "no cumple la regla de WORKED_EXAMPLE"),
        ([text("PROBLEM", "Resuelve 2x + 4 = 14."), media(), steps()], "no cumple la regla de WORKED_EXAMPLE"),
        ([text("PROBLEM", "Resuelve 2x + 4 = 14."), steps(final_answer=None)], "requieren 'final_answer'"),
        ([text("PROBLEM", "Resuelve 2x + 4 = 14."), steps(), question()], "no cumple la regla de WORKED_EXAMPLE"),
    ],
)
def test_worked_example_rules(sample_skeleton, worked, fragment):
    assert_rejected(sample_skeleton, "node_02", node_two(worked=worked), fragment)


def test_worked_example_accepts_optional_blocks(sample_skeleton):
    worked = [
        text("PROBLEM", "Resuelve 2x + 4 = 14."),
        visual(),
        steps(),
        text("COMMON_MISTAKE", "Sumar 4 en lugar de restarlo da x = 9."),
        text("SUMMARY", "Se despeja x operando igual en ambos miembros."),
    ]

    is_valid, _, errors, _ = validate(sample_skeleton, "node_02", node_two(worked=worked))

    assert is_valid, errors


@pytest.mark.parametrize(
    "practice",
    [
        [text("PROBLEM", "Resuelve 3x - 5 = 16."), question(), text("SUMMARY")],
        [text("PROBLEM", "Resuelve 3x - 5 = 16.")],
        [question(), text("PROBLEM", "Resuelve 3x - 5 = 16.")],
    ],
)
def test_practice_requires_one_final_question(sample_skeleton, practice):
    assert_rejected(sample_skeleton, "node_02", node_two(practice=practice), "PRACTICE_EXERCISE")


def test_practice_question_follows_assessment_rules(sample_skeleton):
    practice = [text("PROBLEM", "Resuelve 3x - 5 = 16."), question(correct=("x = 5", False))]

    assert_rejected(sample_skeleton, "node_02", node_two(practice=practice), "exactamente una opción correcta")


def test_assessment_allows_only_one_question_last(sample_skeleton):
    assessment = [question(), question()]

    assert_rejected(sample_skeleton, "node_01", node_one(assessment=assessment), "FORMATIVE_ASSESSMENT")


def test_analogy_rules(sample_skeleton):
    analogy = [text("EXPLANATION"), text("CONTEXT", "Una balanza del mercado.")]

    assert_rejected(sample_skeleton, "node_01", node_one(analogy=analogy), "CONTEXTUAL_ANALOGY")


def test_video_lesson_requires_a_video_slot(sample_skeleton):
    video = [text("INTRO", "Video breve sobre la transposición."), media("IMAGE")]

    assert_rejected(sample_skeleton, "node_02", node_two(video=video), "VIDEO_LESSON")


def test_video_slot_outside_video_lesson_is_rejected(sample_skeleton):
    analogy = [text("CONTEXT", "Una balanza del mercado."), media("VIDEO"), text("EXPLANATION")]

    assert_rejected(sample_skeleton, "node_01", node_one(analogy=analogy), "CONTEXTUAL_ANALOGY")


def test_model_cannot_supply_a_media_asset(sample_skeleton):
    analogy = [text("CONTEXT", "Una balanza del mercado."), media(asset={"asset_id": "asset_x"}), text("EXPLANATION")]

    assert_rejected(sample_skeleton, "node_01", node_one(analogy=analogy), "no puede traer 'asset'")


def test_blocks_and_rich_content_together_are_rejected(sample_skeleton):
    payload = node_two()
    payload["artifacts"][0]["content_payload"]["rich_content"] = visual()["spec"]

    assert_rejected(sample_skeleton, "node_02", payload, "'blocks' y 'rich_content' a la vez")


def test_theoretical_explanation_rules():
    from src.cloud_generation_service.validation.block_rules import block_errors
    from src.shared.models import EducationalArtifact

    def build(blocks):
        prepared, _, _ = prepare_model_payload({"artifacts": [artifact("art_x", "THEORETICAL_EXPLANATION", blocks)]})
        return EducationalArtifact.model_validate(prepared["artifacts"][0])

    valid = build([text("INTRO"), text("DEFINITION"), visual(), media(), text("EXPLANATION"), text("SUMMARY")])
    assert block_errors(valid, from_model=True) == []

    only_visual = build([text("INTRO"), visual()])
    assert any("DEFINITION o EXPLANATION" in error for error in block_errors(only_visual, from_model=True))

    with_question = build([text("DEFINITION"), question()])
    assert any("THEORETICAL_EXPLANATION" in error for error in block_errors(with_question, from_model=True))


def test_artifacts_without_blocks_keep_the_previous_rules(sample_skeleton):
    payload = node_two()
    for item in payload["artifacts"]:
        item["content_payload"].pop("blocks")
        item["content_payload"]["text_content"] = "Contenido pedagógico suficientemente descriptivo."

    is_valid, _, errors, _ = validate(sample_skeleton, "node_02", payload)

    assert is_valid, errors


def test_layout_rule_text_is_available_for_every_type():
    assert all(layout_rule(artifact_type) for artifact_type in ArtifactType)


# ---------------------------------------------------------------------------
# Bucle de reparación
# ---------------------------------------------------------------------------


class FakeClient:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.messages = []

    def invoke_structured_generation(self, messages):
        self.messages.append(copy.deepcopy(messages))
        payload = self.payloads[min(len(self.messages) - 1, len(self.payloads) - 1)]
        return copy.deepcopy(payload), {"total_tokens": 10, "generation_time_ms": 5, "model": "fake"}


def test_layout_violation_is_repaired_with_the_rule_in_the_message(sample_skeleton):
    node = next(node for node in sample_skeleton.nodes if node.node_id == "node_02")
    broken = node_two(worked=[steps(), text("PROBLEM", "Resuelve 2x + 4 = 14.")])
    client = FakeClient([broken, node_two()])

    payload, metrics = NodeArtifactLoopController().generate_with_retry_loop(
        client, [{"role": "user", "content": "materializa"}], node=node, max_retries=2
    )

    assert payload.artifacts[0].content_payload.blocks[0].kind == "TEXT"
    assert len(client.messages) == 2
    repair = client.messages[1][-1]["content"]
    assert layout_rule(ArtifactType.WORKED_EXAMPLE) in repair


def test_model_bundle_validation_assigns_ids_and_checks_layout(sample_math_bundle):
    payload = sample_math_bundle.model_dump(mode="json")
    content = payload["nodes"][0]["artifacts"][0]["content_payload"]
    content["blocks"] = [text("DEFINITION"), text("EXPLANATION")]

    is_valid, bundle, errors = validate_model_bundle(SyntacticValidator(), payload)

    assert is_valid, errors
    assert [b.block_id for b in bundle.nodes[0].artifacts[0].content_payload.blocks] == [
        "art_01_intro_b01",
        "art_01_intro_b02",
    ]

    content["blocks"] = [text("SUMMARY"), text("DEFINITION")]
    is_valid, _, errors = validate_model_bundle(SyntacticValidator(), payload)
    assert not is_valid
    assert any("THEORETICAL_EXPLANATION" in error for error in errors)


# ---------------------------------------------------------------------------
# Edición manual, material FINAL y guía de video
# ---------------------------------------------------------------------------


@pytest.fixture
def workspace():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        materials = MaterialStore(root / "materials", max_upload_mb=1)
        service = ReviewService(DraftRepository(root / "drafts"), materials, bundles_dir=root / "bundles")
        yield service, materials


REQUEST = {
    "subject": "MATHEMATICS",
    "grade_level": "EGB_SUPERIOR_9NO",
    "learning_objective": "Resolver ecuaciones de primer grado con una incógnita en Q.",
    "bloom_target": "APPLY",
}


def bundle_with_blocks(sample_math_bundle, blocks):
    payload = sample_math_bundle.model_dump(mode="json")
    payload["nodes"][0]["artifacts"][0]["content_payload"]["blocks"] = blocks
    is_valid, bundle, errors = validate_model_bundle(SyntacticValidator(), payload)
    assert is_valid, errors
    return bundle


def edited(bundle, blocks):
    payload = bundle.model_dump(mode="json")
    payload["nodes"][0]["artifacts"][0]["content_payload"]["blocks"] = blocks
    return LearningPathBundle.model_validate(payload)


def test_manual_edit_keeps_ids_numbers_new_blocks_and_marks_teacher_edited(workspace, sample_math_bundle):
    service, _ = workspace
    bundle = bundle_with_blocks(sample_math_bundle, [text("DEFINITION"), text("EXPLANATION")])
    draft = service.create_draft("doc_1", bundle, REQUEST, {"model_used": "x"})
    first, second = bundle.model_dump(mode="json")["nodes"][0]["artifacts"][0]["content_payload"]["blocks"]
    second["text"] = "La docente reescribió esta explicación con un ejemplo del mercado."

    new_summary = {**text("SUMMARY", "Resumen final de la docente."), "block_id": "tmp_1"}

    result = service.edit_bundle(draft.draft_id, "doc_1", edited(bundle, [first, second, new_summary]))

    artifact = result.bundle.nodes[0].artifacts[0]
    assert [b.block_id for b in artifact.content_payload.blocks] == ["art_01_intro_b01", "art_01_intro_b02", "art_01_intro_b03"]
    assert artifact.content_payload.text_content.endswith("Resumen final de la docente.")
    assert "mercado" in artifact.content_payload.text_content
    assert artifact.origin == ContentOrigin.TEACHER_EDITED


def test_manual_edit_cannot_add_a_media_asset(workspace, sample_math_bundle):
    service, _ = workspace
    bundle = bundle_with_blocks(sample_math_bundle, [text("DEFINITION"), media()])
    draft = service.create_draft("doc_1", bundle, REQUEST, {"model_used": "x"})
    blocks = bundle.model_dump(mode="json")["nodes"][0]["artifacts"][0]["content_payload"]["blocks"]
    blocks[1]["asset"] = {"asset_id": "asset_x"}

    with pytest.raises(ValueError, match="no se puede cambiar con la edición manual"):
        service.edit_bundle(draft.draft_id, "doc_1", edited(bundle, blocks))


def test_manual_edit_applies_the_layout_rules(workspace, sample_math_bundle):
    service, _ = workspace
    bundle = bundle_with_blocks(sample_math_bundle, [text("DEFINITION"), text("EXPLANATION")])
    draft = service.create_draft("doc_1", bundle, REQUEST, {"model_used": "x"})
    blocks = bundle.model_dump(mode="json")["nodes"][0]["artifacts"][0]["content_payload"]["blocks"]

    with pytest.raises(ValueError, match="THEORETICAL_EXPLANATION"):
        service.edit_bundle(draft.draft_id, "doc_1", edited(bundle, blocks[::-1] + [{**question(), "block_id": "tmp"}]))


def test_normalize_teacher_blocks_ignores_ids_from_other_artifacts(sample_math_bundle):
    bundle = bundle_with_blocks(sample_math_bundle, [text("DEFINITION")])
    moved = edited(bundle, [{**text("DEFINITION"), "block_id": "art_02_quiz_b01"}])

    result = normalize_teacher_blocks(moved, bundle)

    assert result.nodes[0].artifacts[0].content_payload.blocks[0].block_id == "art_01_intro_b02"


def test_final_text_material_replaces_the_blocks(workspace, sample_math_bundle):
    service, materials = workspace
    bundle = bundle_with_blocks(sample_math_bundle, [text("DEFINITION"), text("EXPLANATION")])
    draft = service.create_draft("doc_1", bundle, REQUEST, {"model_used": "x"})
    material = materials.save(
        "Explicación definitiva escrita por la docente del curso.".encode(),
        "def.txt",
        MaterialRole.FINAL,
        "doc_1",
        target_artifact_id="art_01_intro",
    )

    result = service.attach_final_material(draft.draft_id, material.material_id, "doc_1")

    content = result.bundle.nodes[0].artifacts[0].content_payload
    assert content.blocks is None
    assert content.text_content.startswith("Explicación definitiva")


def test_video_brief_fills_the_text_block_of_a_video_lesson(workspace, sample_math_bundle):
    service, _ = workspace
    payload = sample_math_bundle.model_dump(mode="json")
    payload["nodes"][0]["artifacts"].append(
        {
            "artifact_id": "vid_01",
            "artifact_type": "VIDEO_LESSON",
            "content_payload": {"text_content": "x", "blocks": [text("INTRO", "Video breve planificado."), media("VIDEO")]},
        }
    )
    is_valid, bundle, errors = validate_model_bundle(SyntacticValidator(), payload)
    assert is_valid, errors
    draft = service.create_draft("doc_1", bundle, REQUEST, {"model_used": "x"})
    brief = VideoProductionBrief.model_validate(
        {
            "title": "Transposición de términos",
            "learning_objective": "Explicar cómo se despeja x.",
            "total_duration_seconds": 120,
            "script_summary": "Un video de dos minutos sobre cómo despejar x en 2x + 4 = 14.",
            "scenes": [
                {
                    "scene_number": 1,
                    "duration_seconds": 30,
                    "narration": "Presentamos la ecuación.",
                    "visual_description": "Pizarra con la ecuación.",
                    "generation_prompt": "Pizarra escolar con la ecuación 2x + 4 = 14.",
                }
            ],
            "production_steps": ["Grabar la narración."],
            "technical_recommendations": ["720p, MP4."],
            "review_checklist": ["Revisar el audio."],
        }
    )

    result = service.add_video_lesson(draft.draft_id, "node_01_concept", brief, artifact_id="vid_01")

    content = next(a for a in result.bundle.nodes[0].artifacts if a.artifact_id == "vid_01").content_payload
    assert content.blocks[0].text == brief.script_summary
    assert content.text_content == brief.script_summary


# ---------------------------------------------------------------------------
# Auditoría y regeneración
# ---------------------------------------------------------------------------


def test_diff_reports_block_changes(sample_math_bundle):
    before = bundle_with_blocks(sample_math_bundle, [text("DEFINITION"), text("EXPLANATION"), text("SUMMARY")])
    blocks = before.model_dump(mode="json")["nodes"][0]["artifacts"][0]["content_payload"]["blocks"]
    blocks[1]["text"] = "Explicación cambiada por la docente con otro ejemplo."
    after = normalize_teacher_blocks(edited(before, [blocks[1], blocks[0], {**text("SUMMARY", "Resumen nuevo."), "block_id": "tmp"}]), before)

    changes = diff_bundles(before, after)

    entry = changes["artifacts_modified"][0]
    assert "blocks" in entry["fields"]
    assert entry["blocks"] == {
        "added": ["art_01_intro_b04"],
        "removed": ["art_01_intro_b03"],
        "modified": ["art_01_intro_b02"],
        "reordered": True,
    }


def test_regeneration_keeps_teacher_manual_artifacts_with_blocks(sample_math_bundle):
    previous = bundle_with_blocks(sample_math_bundle, [text("DEFINITION"), text("EXPLANATION")])
    previous.nodes[0].artifacts[0].origin = ContentOrigin.TEACHER_MANUAL
    regenerated = bundle_with_blocks(sample_math_bundle, [text("EXPLANATION", "Texto nuevo del modelo para el nodo.")])
    scope = RegenerationScope(ReviewScopeMode.NODES, node_ids=["node_01_concept"])

    result, report = splice_units(previous, regenerated, scope)

    assert result.nodes[0].artifacts[0] == previous.nodes[0].artifacts[0]
    assert "art_01_intro" in report["manual_preserved"]
