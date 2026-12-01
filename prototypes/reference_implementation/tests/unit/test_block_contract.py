"""
Pruebas del contrato del cuerpo por bloques (ADR-014): modelos Pydantic, acuerdo con JSON Schema,
identidad de bloques en el bundle, compatibilidad hacia atrás y derivación de los campos de
compatibilidad (`text_content`, `assessment_rubric`).
"""

import copy
import json

import jsonschema
import pytest
from pydantic import TypeAdapter, ValidationError

from src.cloud_generation_service.validation.schema_validator import SCHEMA_PATH, SyntacticValidator
from src.shared.models import (
    ArtifactBlock,
    ArtifactPayload,
    LearningPathBundle,
    MediaBlock,
    MediaKind,
    NodeArtifactsPayload,
    QuestionBlock,
    StepsBlock,
    TextBlock,
    TextRole,
    VisualBlock,
    derive_assessment_rubric,
    derive_speech_text,
    derive_text_content,
)

SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
DEFS = SCHEMA["$defs"]
BLOCK_ADAPTER = TypeAdapter(ArtifactBlock)

ACCESSIBILITY = {
    "alt_text": "Gráfica de la recta y = 2x + 1 en el plano cartesiano.",
    "long_description": "La recta corta el eje y en 1 y sube dos unidades por cada unidad que avanza en x.",
}

RUBRIC = {
    "question_prompt": "¿Cuál es la solución de 2x + 1 = 7?",
    "options": [
        {
            "option_id": "opt_1",
            "text": "x = 3",
            "is_correct": True,
            "pedagogical_explanation": "Se resta 1 y se divide entre 2 en ambos miembros.",
        },
        {
            "option_id": "opt_2",
            "text": "x = 4",
            "is_correct": False,
            "pedagogical_explanation": "Se sumó 1 en lugar de restarlo.",
            "misconception_type": "INVERSE_OPERATION",
        },
    ],
}


def text_block(**overrides):
    block = {"kind": "TEXT", "role": "EXPLANATION", "text": "Una ecuación lineal tiene una incógnita de grado uno."}
    block.update(overrides)
    return block


def steps_block(**overrides):
    block = {
        "kind": "STEPS",
        "steps": [
            {"label": "Aislar el término con x", "text": "Restamos 1 en ambos miembros.", "expression": "2x = 6"},
            {"label": "Despejar x", "text": "Dividimos ambos miembros entre 2."},
        ],
        "final_answer": "x = 3",
    }
    block.update(overrides)
    return block


def visual_block(**overrides):
    block = {
        "kind": "VISUAL",
        "spec": {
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
            "accessibility": ACCESSIBILITY,
        },
    }
    block.update(overrides)
    return block


def media_block(**overrides):
    block = {
        "kind": "MEDIA",
        "media_kind": "IMAGE",
        "request": {
            "description": "Una balanza de dos platos en equilibrio con bloques iguales en cada lado.",
            "purpose": "Mostrar que la igualdad se conserva al operar en ambos miembros.",
        },
        "accessibility": {
            "alt_text": "Balanza de dos platos en equilibrio.",
            "long_description": "Cada plato tiene la misma cantidad de bloques y la balanza está nivelada.",
        },
    }
    block.update(overrides)
    return block


def question_block(**overrides):
    block = {"kind": "QUESTION", "rubric": copy.deepcopy(RUBRIC)}
    block.update(overrides)
    return block


ALL_BLOCKS = [text_block, steps_block, visual_block, media_block, question_block]


def with_ids(blocks, prefix="art_01_intro"):
    return [{**block, "block_id": f"{prefix}_b{index:02d}"} for index, block in enumerate(blocks, start=1)]


def bundle_payload(sample_math_bundle, blocks):
    payload = sample_math_bundle.model_dump(mode="json")
    payload["nodes"][0]["artifacts"][0]["content_payload"]["blocks"] = blocks
    return payload


def assert_both_reject(payload):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=payload, schema=SCHEMA)
    with pytest.raises(ValidationError):
        LearningPathBundle.model_validate(payload)


# ---------------------------------------------------------------------------
# Modelos de bloque
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("factory", ALL_BLOCKS)
def test_each_block_kind_round_trips(factory):
    block = BLOCK_ADAPTER.validate_python(factory())

    dumped = BLOCK_ADAPTER.dump_python(block, mode="json")
    assert dumped["kind"] == factory()["kind"]
    assert dumped["block_id"] is None
    assert BLOCK_ADAPTER.validate_python(dumped) == block


def test_discriminator_selects_the_block_class():
    classes = [type(BLOCK_ADAPTER.validate_python(factory())) for factory in ALL_BLOCKS]

    assert classes == [TextBlock, StepsBlock, VisualBlock, MediaBlock, QuestionBlock]


@pytest.mark.parametrize("factory", ALL_BLOCKS)
def test_extra_properties_are_rejected(factory):
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(factory(html="<script>alert(1)</script>"))


def test_unknown_kind_and_audio_media_are_rejected():
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(text_block(kind="CALLOUT"))

    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(media_block(media_kind="AUDIO"))

    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(text_block(role="HEADING"))


def test_block_bounds_are_enforced():
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(text_block(text=""))
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(text_block(text="x" * 3001))
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(steps_block(steps=[]))
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(
            steps_block(steps=[{"label": f"Paso {i}", "text": "Texto del paso."} for i in range(13)])
        )
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(media_block(request={"description": "corta", "purpose": "Mostrar la idea."}))
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(media_block(accessibility={"alt_text": "corto", "long_description": "x" * 30}))
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(text_block(block_id="id con espacios"))


def test_b_o2_raised_limits_accept_the_pilot_maxima():
    """El piloto alcanzó 295/300 en `final_answer`, 6 intentos fallaron solo por el rótulo de nodo de 60 y cuatro
    más por el rótulo de arista de 40 (3) y la expresión de paso de 200 (1)."""

    def diagram(label, edge_label=None):
        return {
            "kind": "VISUAL",
            "spec": {
                "kind": "BLOCK_DIAGRAM",
                "spec_version": 1,
                "layout": "CHAIN",
                "nodes": [
                    {"key": "a", "label": label, "shape": "START"},
                    {"key": "b", "label": "Fin", "shape": "END"},
                ],
                "edges": [{"source": "a", "target": "b", "label": edge_label}],
                "accessibility": ACCESSIBILITY,
            },
        }

    BLOCK_ADAPTER.validate_python(diagram("N" * 120))
    BLOCK_ADAPTER.validate_python(diagram("Nodo", "F" * 80))
    BLOCK_ADAPTER.validate_python(steps_block(final_answer="A" * 500))
    BLOCK_ADAPTER.validate_python(
        steps_block(steps=[{"label": "Paso", "text": "Texto del paso.", "expression": "E" * 400}])
    )

    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(diagram("N" * 121))
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(diagram("Nodo", "F" * 81))
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(steps_block(final_answer="A" * 501))
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(
            steps_block(steps=[{"label": "Paso", "text": "Texto del paso.", "expression": "E" * 401}])
        )


def test_payload_block_count_is_bounded():
    with pytest.raises(ValidationError):
        ArtifactPayload.model_validate({"text_content": "Texto suficiente.", "blocks": []})
    with pytest.raises(ValidationError):
        ArtifactPayload.model_validate({"text_content": "Texto suficiente.", "blocks": [text_block()] * 13})


def test_steps_come_before_final_answer_in_the_model():
    fields = list(StepsBlock.model_fields)

    assert fields.index("steps") < fields.index("final_answer")


def test_speech_text_verbalizes_the_derived_text_content():
    blocks = [
        BLOCK_ADAPTER.validate_python(text_block(text="La ecuación 4x - 3 = 9 tiene una incógnita.")),
        BLOCK_ADAPTER.validate_python(steps_block(final_answer="x = 3")),
    ]

    speech = derive_speech_text(blocks)

    assert "4x menos 3 igual a 9" in speech
    assert "Resultado: x igual a 3" in speech
    assert speech == derive_speech_text(blocks)


# ---------------------------------------------------------------------------
# Acuerdo entre Pydantic y JSON Schema
# ---------------------------------------------------------------------------

BLOCK_MODELS = {
    "TextBlock": TextBlock,
    "StepsBlock": StepsBlock,
    "VisualBlock": VisualBlock,
    "MediaBlock": MediaBlock,
    "QuestionBlock": QuestionBlock,
}


@pytest.mark.parametrize("name", sorted(BLOCK_MODELS))
def test_schema_properties_and_required_fields_match_pydantic(name):
    model = BLOCK_MODELS[name]
    schema_def = DEFS[name]
    pydantic_required = {field for field, info in model.model_fields.items() if info.is_required()}

    assert set(schema_def["properties"]) == set(model.model_fields)
    # block_id es opcional en el modelo (salida del LLM) y obligatorio en el bundle (identidad del servidor).
    assert set(schema_def["required"]) == pydantic_required | {"block_id"}
    assert schema_def["additionalProperties"] is False


def test_schema_block_union_lists_every_kind():
    refs = {entry["$ref"].rsplit("/", 1)[-1] for entry in DEFS["ArtifactBlock"]["oneOf"]}
    kinds = {DEFS[name]["properties"]["kind"]["const"] for name in refs}

    assert refs == set(BLOCK_MODELS)
    assert kinds == {"TEXT", "STEPS", "VISUAL", "MEDIA", "QUESTION"}


def test_schema_enums_match_pydantic_enums():
    assert DEFS["TextBlock"]["properties"]["role"]["enum"] == [role.value for role in TextRole]
    assert DEFS["MediaBlock"]["properties"]["media_kind"]["enum"] == [kind.value for kind in MediaKind]


def test_schema_bounds_match_pydantic_bounds():
    payload_schema = DEFS["EducationalArtifact"]["properties"]["content_payload"]["properties"]
    blocks_array = payload_schema["blocks"]["anyOf"][0]
    blocks_field = ArtifactPayload.model_json_schema()["properties"]["blocks"]["anyOf"][0]

    assert (blocks_array["minItems"], blocks_array["maxItems"]) == (blocks_field["minItems"], blocks_field["maxItems"])
    assert DEFS["TextBlock"]["properties"]["text"]["maxLength"] == 3000
    assert DEFS["StepsBlock"]["properties"]["steps"]["maxItems"] == 12
    # B-O2 (2026-11-03): límites elevados tras el piloto de la Fase 6.
    assert DEFS["DiagramNode"]["properties"]["label"]["maxLength"] == 120
    assert DEFS["DiagramEdge"]["properties"]["label"]["maxLength"] == 80
    assert DEFS["Step"]["properties"]["expression"]["maxLength"] == 400
    assert DEFS["StepsBlock"]["properties"]["final_answer"]["maxLength"] == 500


# ---------------------------------------------------------------------------
# Bundle: identidad y compatibilidad
# ---------------------------------------------------------------------------


def test_bundle_with_every_block_kind_passes_both_validators(sample_math_bundle):
    payload = bundle_payload(sample_math_bundle, with_ids([factory() for factory in ALL_BLOCKS]))

    jsonschema.validate(instance=payload, schema=SCHEMA)
    is_valid, bundle, errors = SyntacticValidator().validate_payload(payload)

    assert is_valid, errors
    blocks = bundle.nodes[0].artifacts[0].content_payload.blocks
    assert [block.kind for block in blocks] == ["TEXT", "STEPS", "VISUAL", "MEDIA", "QUESTION"]
    assert blocks[3].asset is None


def test_bundle_without_blocks_remains_valid(sample_math_bundle):
    payload = sample_math_bundle.model_dump(mode="json")

    jsonschema.validate(instance=payload, schema=SCHEMA)
    is_valid, bundle, errors = SyntacticValidator().validate_payload(payload)

    assert is_valid, errors
    content = bundle.nodes[0].artifacts[0].content_payload
    assert content.blocks is None
    assert content.speech_text is None


def test_bundle_requires_block_id(sample_math_bundle):
    assert_both_reject(bundle_payload(sample_math_bundle, [text_block()]))


def test_bundle_rejects_repeated_block_id(sample_math_bundle):
    payload = bundle_payload(sample_math_bundle, with_ids([text_block()]))
    payload["nodes"][1]["artifacts"][0]["content_payload"]["blocks"] = with_ids([text_block()])

    jsonschema.validate(instance=payload, schema=SCHEMA)
    with pytest.raises(ValidationError) as error:
        LearningPathBundle.model_validate(payload)

    assert "está repetido en el camino" in str(error.value)


def test_bundle_rejects_unknown_kind_and_extra_property(sample_math_bundle):
    assert_both_reject(bundle_payload(sample_math_bundle, with_ids([text_block(kind="CALLOUT")])))
    assert_both_reject(bundle_payload(sample_math_bundle, with_ids([visual_block(script="alert(1)")])))


def test_bundle_accepts_media_asset_reference(sample_math_bundle):
    payload = bundle_payload(sample_math_bundle, with_ids([media_block(asset={"asset_id": "asset_01"})]))

    jsonschema.validate(instance=payload, schema=SCHEMA)
    bundle = LearningPathBundle.model_validate(payload)

    assert bundle.nodes[0].artifacts[0].content_payload.blocks[0].asset.asset_id == "asset_01"


def test_bundle_accepts_speech_text(sample_math_bundle):
    payload = sample_math_bundle.model_dump(mode="json")
    payload["nodes"][0]["artifacts"][0]["content_payload"]["speech_text"] = "Dos equis más uno igual a siete."

    jsonschema.validate(instance=payload, schema=SCHEMA)
    assert LearningPathBundle.model_validate(payload).nodes[0].artifacts[0].content_payload.speech_text


def test_node_payload_accepts_blocks_without_ids():
    payload = NodeArtifactsPayload.model_validate(
        {
            "node_id": "node_01_concept",
            "artifacts": [
                {
                    "artifact_id": "art_01_intro",
                    "artifact_type": "THEORETICAL_EXPLANATION",
                    "content_payload": {
                        "text_content": "El servidor reemplaza este texto.",
                        "blocks": [text_block(role="DEFINITION"), visual_block()],
                    },
                }
            ],
        }
    )

    blocks = payload.artifacts[0].content_payload.blocks
    assert [block.block_id for block in blocks] == [None, None]


# ---------------------------------------------------------------------------
# Derivación de los campos de compatibilidad
# ---------------------------------------------------------------------------


def parse(blocks):
    return [BLOCK_ADAPTER.validate_python(block) for block in blocks]


def test_text_content_follows_block_order():
    blocks = parse([text_block(role="PROBLEM", text="Resuelve 2x + 1 = 7."), steps_block(), question_block()])

    assert derive_text_content(blocks) == (
        "Resuelve 2x + 1 = 7.\n\n"
        "Aislar el término con x: Restamos 1 en ambos miembros.\n"
        "2x = 6\n"
        "Despejar x: Dividimos ambos miembros entre 2.\n"
        "Resultado: x = 3\n\n"
        "¿Cuál es la solución de 2x + 1 = 7?"
    )


def test_visual_contributes_long_description_and_media_contributes_nothing():
    blocks = parse([text_block(), media_block(), visual_block()])

    assert derive_text_content(blocks) == (
        "Una ecuación lineal tiene una incógnita de grado uno.\n\n" + ACCESSIBILITY["long_description"]
    )


def test_steps_without_final_answer_or_expression():
    blocks = parse([steps_block(steps=[{"label": "Leer", "text": "Identificamos los datos."}], final_answer=None)])

    assert derive_text_content(blocks) == "Leer: Identificamos los datos."


def test_text_content_strips_surrounding_whitespace():
    blocks = parse([text_block(text="  Primer párrafo.\n"), text_block(text="\nSegundo párrafo.  ")])

    assert derive_text_content(blocks) == "Primer párrafo.\n\nSegundo párrafo."


def test_derivation_is_deterministic():
    blocks = parse([factory() for factory in ALL_BLOCKS])

    assert derive_text_content(blocks) == derive_text_content(parse([factory() for factory in ALL_BLOCKS]))


def test_rubric_is_copied_from_the_question_block():
    blocks = parse([text_block(), question_block()])

    rubric = derive_assessment_rubric(blocks)

    assert rubric == blocks[1].rubric
    rubric.options[0].text = "cambiado"
    assert blocks[1].rubric.options[0].text == "x = 3"


def test_rubric_is_none_without_question():
    assert derive_assessment_rubric(parse([text_block(), steps_block()])) is None


def test_derived_text_satisfies_the_payload_contract():
    blocks = parse([factory() for factory in ALL_BLOCKS])

    payload = ArtifactPayload(
        text_content=derive_text_content(blocks),
        assessment_rubric=derive_assessment_rubric(blocks),
        blocks=blocks,
    )

    assert payload.assessment_rubric.question_prompt == RUBRIC["question_prompt"]
