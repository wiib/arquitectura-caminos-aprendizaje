"""
Pruebas de materialización por nodo con clientes falsos.

No se realizan llamadas reales al LLM. Se cubren identidad exacta, reparación, reglas de
evaluación, plantillas, pistas, origen, video y métricas de observabilidad.
"""

from copy import deepcopy
import json

import pytest
from pydantic import ValidationError

from src.cloud_generation_service.llm.model_catalog import (
    ModelCatalog,
    ModelDescriptor,
    ProviderKind,
    UnknownModelError,
)
from src.cloud_generation_service.llm.tiered_generation import TieredGenerationService
from src.cloud_generation_service.validation.node_validator import (
    NodeArtifactValidator,
    NodeGenerationExhaustedError,
)
from src.shared.models import ContentOrigin, NodeArtifactsPayload


class FakeClient:
    def __init__(self, payloads, *, configured=True):
        self.payloads = list(payloads)
        self.configured = configured
        self.calls = 0
        self.messages = []

    def is_configured(self):
        return self.configured

    def invoke_structured_generation(self, messages):
        self.calls += 1
        self.messages.append(deepcopy(messages))
        payload = deepcopy(self.payloads[min(self.calls - 1, len(self.payloads) - 1)])
        return payload, {
            "total_tokens": 100,
            "generation_time_ms": 250,
            "model": "fake-model",
        }


# Valores de los marcadores que exige node-v5 (ADR-018); las pruebas de versiones anteriores los ignoran.
_DEFAULT_VARIABLES = {
    "rule": "lo que se hace en un miembro se hace en el otro",
    "guiding_question": "restar 4 en ambos miembros",
    "concept": "la ecuación de primer grado",
}


def _template(template_id="tpl_rule", text="Recuerda que {rule}.", variables=None):
    return {
        "template_id": template_id,
        "feedback_category": "SOCRATIC_HINT",
        "raw_template_text": text,
        "variables": ["rule"] if variables is None else variables,
    }


def _artifact(
    artifact_id,
    artifact_type,
    *,
    text="Contenido pedagógico suficientemente descriptivo para el nodo.",
    hints=None,
    rubric=None,
    templates=None,
    media_material_id=None,
    origin=None,
    feedback_variables=_DEFAULT_VARIABLES,
):
    payload = {
        "text_content": text,
        "hints": ["Una pista socrática."] if hints is None else hints,
        "static_templates": [_template()] if templates is None else templates,
    }
    if feedback_variables is not None:
        payload["feedback_variables"] = dict(feedback_variables)
    if rubric is not None:
        payload["assessment_rubric"] = rubric
    if media_material_id is not None:
        payload["media_material_id"] = media_material_id
    artifact = {
        "artifact_id": artifact_id,
        "artifact_type": artifact_type,
        "content_payload": payload,
    }
    if origin is not None:
        artifact["origin"] = origin
    return artifact


def node_two_payload():
    return {
        "node_id": "node_02",
        "artifacts": [
            _artifact(
                "art_02_01",
                "WORKED_EXAMPLE",
                text="Ejemplo resuelto: en 2x + 4 = 14, resta 4 en ambos lados y luego divide para 2.",
                templates=[_template("tpl_worked", "Aplicaste {rule} para obtener {concept}.", ["rule", "concept"])],
            ),
            _artifact(
                "art_02_02",
                "PRACTICE_EXERCISE",
                text="Resuelve 3x - 5 = 16 aplicando las propiedades de la igualdad.",
            ),
            _artifact(
                "art_02_03",
                "VIDEO_LESSON",
                text="Video breve para reforzar la transposición de términos en una igualdad.",
                media_material_id="media_inventada",
            ),
        ],
    }


def assessment_payload():
    return {
        "node_id": "node_04",
        "artifacts": [
            _artifact(
                "art_04_01",
                "FORMATIVE_ASSESSMENT",
                text="Resuelve 2x + 4 = 14 y elige el valor correcto de x.",
                rubric={
                    "question_prompt": "¿Cuál es el valor de x en 2x + 4 = 14?",
                    "options": [
                        {
                            "option_id": "opt_ok",
                            "text": "x = 5",
                            "is_correct": True,
                            "pedagogical_explanation": "Correcto: 2x = 10 y x = 5.",
                        },
                        {
                            "option_id": "opt_sign",
                            "text": "x = 9",
                            "is_correct": False,
                            "pedagogical_explanation": "Sumaste 4 en lugar de restarlo al despejar.",
                            "misconception_type": "SIGN_CHANGE_TRANSPOSITION_ERROR",
                            "error_summary": "sumaste 4 en lugar de restarlo",
                        },
                        {
                            "option_id": "opt_div",
                            "text": "x = 8",
                            "is_correct": False,
                            "pedagogical_explanation": "Restaste 2 en lugar de dividir entre 2.",
                            "misconception_type": "INVERSE_OPERATION_ERROR",
                            "error_summary": "restaste 2 en lugar de dividir entre 2",
                        },
                    ],
                },
            )
        ],
    }


_DEFAULT_RUBRIC = assessment_payload()["artifacts"][0]["content_payload"]["assessment_rubric"]


def _with_blocks(payload):
    """
    Convierte una salida de texto libre en la que pide ``node-v3`` y siguientes (ADR-014): el cuerpo va en
    ``blocks`` con la secuencia de su tipo, y el servidor deriva ``text_content`` y ``assessment_rubric``.
    """
    converted = deepcopy(payload)
    for item in converted["artifacts"]:
        content = item["content_payload"]
        body = content.pop("text_content")
        rubric = content.pop("assessment_rubric", None) or deepcopy(_DEFAULT_RUBRIC)
        kind = item["artifact_type"]
        if kind == "WORKED_EXAMPLE":
            blocks = [
                {"kind": "TEXT", "role": "PROBLEM", "text": body},
                {
                    "kind": "STEPS",
                    "steps": [
                        {"label": "Restar 4", "text": "Restamos 4 en ambos miembros.", "expression": "2x = 10"},
                        {"label": "Dividir entre 2", "text": "Dividimos ambos miembros entre 2."},
                    ],
                    "final_answer": "x = 5",
                },
            ]
        elif kind in ("PRACTICE_EXERCISE", "FORMATIVE_ASSESSMENT"):
            blocks = [{"kind": "TEXT", "role": "PROBLEM", "text": body}, {"kind": "QUESTION", "rubric": rubric}]
        elif kind == "VIDEO_LESSON":
            blocks = [
                {"kind": "TEXT", "role": "INTRO", "text": body},
                {
                    "kind": "MEDIA",
                    "media_kind": "VIDEO",
                    "request": {
                        "description": "Un docente resuelve una ecuación en la pizarra paso a paso.",
                        "purpose": "Reforzar la transposición de términos en una igualdad.",
                    },
                    "accessibility": {
                        "alt_text": "Docente resolviendo una ecuación en la pizarra.",
                        "long_description": "El docente resta 4 en ambos miembros y luego divide entre 2.",
                    },
                },
            ]
        else:
            raise ValueError(f"Tipo sin secuencia de prueba: {kind}")
        content["blocks"] = blocks
    return converted


def _validate(sample_skeleton, node_id, payload):
    node = next(node for node in sample_skeleton.nodes if node.node_id == node_id)
    return NodeArtifactValidator().validate(payload, node=node)


def _service(back_payloads, *, cloud_payloads=None):
    back = FakeClient(back_payloads)
    cloud = FakeClient(cloud_payloads or [node_two_payload()], configured=False)
    service = TieredGenerationService(
        back_client_factory=lambda: back,
        cloud_client_factory=lambda model=None: cloud,
    )
    return service, back, cloud


def test_generate_node_artifacts_returns_exact_plan_and_server_fields(sample_skeleton):
    payload = _with_blocks(node_two_payload())
    payload["artifacts"][0]["origin"] = "TEACHER_MANUAL"
    service, back, cloud = _service([payload])

    result, metrics = service.generate_node_artifacts(
        [{"role": "user", "content": "Materializa el nodo."}],
        plan=sample_skeleton,
        node_id="node_02",
        max_retries=2,
    )

    assert result.node_id == "node_02"
    assert [artifact.artifact_id for artifact in result.artifacts] == [
        "art_02_01",
        "art_02_02",
        "art_02_03",
    ]
    assert [artifact.artifact_type.value for artifact in result.artifacts] == [
        "WORKED_EXAMPLE",
        "PRACTICE_EXERCISE",
        "VIDEO_LESSON",
    ]
    assert all(artifact.origin == ContentOrigin.AI_GENERATED for artifact in result.artifacts)
    assert result.artifacts[2].content_payload.media_material_id is None
    assert back.calls == 1
    assert cloud.calls == 0
    assert metrics["node_id"] == "node_02"
    assert metrics["prompt_version"] == "node-v5"
    assert metrics["prompt_id"] == "cloud.node" and len(metrics["prompt_sha256"]) == 64
    assert metrics["tier_used"] == "BACK"
    assert metrics["regeneration_attempts"] == 1
    assert metrics["total_tokens_consumed"] == 100
    assert any("AI_GENERATED" in warning for warning in metrics["validation_warnings"])
    assert any("media_material_id" in warning for warning in metrics["validation_warnings"])


def test_generate_node_artifacts_repairs_identity_then_succeeds(sample_skeleton):
    invalid = _with_blocks(node_two_payload())
    invalid["artifacts"][0]["artifact_id"] = "art_02_99"
    service, back, _ = _service([invalid, _with_blocks(node_two_payload())])

    result, metrics = service.generate_node_artifacts(
        [{"role": "user", "content": "Materializa el nodo."}],
        plan=sample_skeleton,
        node_id="node_02",
        max_retries=3,
    )

    assert result is not None
    assert back.calls == 2
    assert metrics["regeneration_attempts"] == 2
    assert metrics["total_tokens_consumed"] == 200
    repair_message = back.messages[1][-1]["content"]
    assert "[ERROR DE VALIDACIÓN DEL NODO" in repair_message
    assert "art_02_99" in repair_message


def test_generate_node_artifacts_repairs_semantic_error(sample_skeleton):
    invalid = _with_blocks(assessment_payload())
    invalid["artifacts"][0]["content_payload"]["blocks"][-1]["rubric"]["options"][1]["is_correct"] = True
    service, back, _ = _service([invalid, _with_blocks(assessment_payload())])

    result, metrics = service.generate_node_artifacts(
        [{"role": "user", "content": "Materializa el nodo."}],
        plan=sample_skeleton,
        node_id="node_04",
        max_retries=3,
    )

    assert result is not None
    assert back.calls == 2
    assert metrics["regeneration_attempts"] == 2
    assert "exactamente una opción correcta" in back.messages[1][-1]["content"]


def test_generate_node_artifacts_exhaustion_surfaces_typed_error(sample_skeleton):
    invalid = node_two_payload()
    invalid["node_id"] = "node_99"
    service, back, _ = _service([invalid])

    with pytest.raises(NodeGenerationExhaustedError):
        service.generate_node_artifacts(
            [{"role": "user", "content": "Materializa el nodo."}],
            plan=sample_skeleton,
            node_id="node_02",
            max_retries=2,
        )
    assert back.calls == 2


def test_generate_node_artifacts_rejects_unknown_node(sample_skeleton):
    service, _, _ = _service([node_two_payload()])

    with pytest.raises(ValueError):
        service.generate_node_artifacts(
            [{"role": "user", "content": "Materializa el nodo."}],
            plan=sample_skeleton,
            node_id="node_missing",
        )


def test_validator_reorders_artifacts_to_plan_order(sample_skeleton):
    payload = node_two_payload()
    payload["artifacts"][2]["content_payload"].pop("media_material_id", None)
    payload["artifacts"].reverse()

    is_valid, normalized, errors, warnings = _validate(sample_skeleton, "node_02", payload)

    assert is_valid, errors
    assert normalized is not None
    assert [artifact.artifact_id for artifact in normalized.artifacts] == [
        "art_02_01",
        "art_02_02",
        "art_02_03",
    ]
    assert warnings == []


def test_validator_rejects_wrong_node_id(sample_skeleton):
    payload = node_two_payload()
    payload["node_id"] = "node_04"

    is_valid, _, errors, _ = _validate(sample_skeleton, "node_02", payload)

    assert not is_valid
    assert any("se solicitó 'node_02'" in error for error in errors)


def test_validator_rejects_missing_extra_and_changed_artifact_types(sample_skeleton):
    payload = node_two_payload()
    payload["artifacts"][0]["artifact_id"] = "art_02_99"
    payload["artifacts"][1]["artifact_type"] = "FORMATIVE_ASSESSMENT"

    is_valid, _, errors, _ = _validate(sample_skeleton, "node_02", payload)

    assert not is_valid
    assert any("Faltan artefactos planificados" in error for error in errors)
    assert any("no planificados" in error for error in errors)
    assert any("el plan exige PRACTICE_EXERCISE" in error for error in errors)


def test_assessment_requires_exactly_one_correct_option(sample_skeleton):
    payload = assessment_payload()
    options = payload["artifacts"][0]["content_payload"]["assessment_rubric"]["options"]
    options[0]["is_correct"] = True
    options[1]["is_correct"] = True

    is_valid, _, errors, _ = _validate(sample_skeleton, "node_04", payload)

    assert not is_valid
    assert any("exactamente una opción correcta" in error for error in errors)


def test_assessment_distractors_require_misconception_and_explanation(sample_skeleton):
    payload = assessment_payload()
    options = payload["artifacts"][0]["content_payload"]["assessment_rubric"]["options"]
    options[1]["misconception_type"] = "  "
    options[2]["pedagogical_explanation"] = "  "

    is_valid, _, errors, _ = _validate(sample_skeleton, "node_04", payload)

    assert not is_valid
    assert any("todo distractor requiere 'misconception_type'" in error for error in errors)
    assert any("falta la explicación pedagógica" in error for error in errors)


def test_assessment_option_count_is_bounded_by_contract():
    payload = assessment_payload()
    payload["artifacts"][0]["content_payload"]["assessment_rubric"]["options"] = [
        {
            "option_id": "opt_only",
            "text": "x = 5",
            "is_correct": True,
            "pedagogical_explanation": "Correcto.",
        }
    ]

    with pytest.raises(ValidationError):
        NodeArtifactsPayload.model_validate(payload)


def test_practice_and_assessment_require_non_empty_hints(sample_skeleton):
    payload = assessment_payload()
    payload["artifacts"][0]["content_payload"]["hints"] = ["   "]

    is_valid, _, errors, _ = _validate(sample_skeleton, "node_04", payload)

    assert not is_valid
    assert any("requieren al menos una pista no vacía" in error for error in errors)


def test_text_content_must_have_useful_characters(sample_skeleton):
    payload = node_two_payload()
    payload["artifacts"][0]["content_payload"]["text_content"] = " " * 20

    is_valid, _, errors, _ = _validate(sample_skeleton, "node_02", payload)

    assert not is_valid
    assert any("'text_content'" in error for error in errors)


def test_templates_allow_only_known_placeholders_and_exact_variables(sample_skeleton):
    payload = node_two_payload()
    payload["artifacts"][0]["content_payload"]["static_templates"] = [
        _template("tpl_bad", "Usa {unknown_placeholder}.", ["unknown_placeholder"])
    ]

    is_valid, _, errors, _ = _validate(sample_skeleton, "node_02", payload)

    assert not is_valid
    assert any("marcadores no permitidos" in error for error in errors)
    assert any("variables no permitidas" in error for error in errors)


def test_template_variables_must_match_placeholders(sample_skeleton):
    payload = node_two_payload()
    payload["artifacts"][0]["content_payload"]["static_templates"] = [
        _template("tpl_bad", "Recuerda que {rule}.", [])
    ]

    is_valid, _, errors, _ = _validate(sample_skeleton, "node_02", payload)

    assert not is_valid
    assert any("debe coincidir exactamente" in error for error in errors)


def test_validator_scrubs_model_origin_and_video_media(sample_skeleton):
    payload = node_two_payload()
    payload["artifacts"][0]["origin"] = "TEACHER_MANUAL"
    payload["artifacts"][2]["content_payload"]["media_material_id"] = "fake-media"

    is_valid, normalized, errors, warnings = _validate(sample_skeleton, "node_02", payload)

    assert is_valid, errors
    assert normalized is not None
    assert normalized.artifacts[0].origin == ContentOrigin.AI_GENERATED
    assert normalized.artifacts[2].content_payload.media_material_id is None
    assert any("AI_GENERATED" in warning for warning in warnings)
    assert any("media_material_id" in warning for warning in warnings)


def test_node_artifacts_payload_serializes_without_server_side_surprises(sample_skeleton):
    payload = node_two_payload()
    is_valid, normalized, errors, _ = _validate(sample_skeleton, "node_02", payload)

    assert is_valid, errors
    dumped = normalized.model_dump(mode="json")
    assert json.loads(json.dumps(dumped))["node_id"] == "node_02"
    assert all(item["origin"] == "AI_GENERATED" for item in dumped["artifacts"])


def _test_catalog() -> ModelCatalog:
    """Catálogo mínimo y determinista: DeepSeek (defecto) y un nivel BACK no seleccionable."""

    def descriptor(provider, model, model_id):
        return ModelDescriptor(
            model_id=model_id,
            provider=provider,
            model=model,
            base_url="https://ejemplo.invalid/v1",
            api_key="",
            display_name=provider.value,
            input_cost_per_million_usd=0.0,
            output_cost_per_million_usd=0.0,
            supports_reasoning_tokens=False,
            supports_cache_metrics=False,
        )

    return ModelCatalog(
        [
            descriptor(ProviderKind.DEEPSEEK, "deepseek-chat", "deepseek:deepseek-chat"),
            descriptor(ProviderKind.BACK, "qwen2.5:7b", "back:qwen2.5:7b"),
        ],
        "deepseek:deepseek-chat",
    )


def test_unknown_model_preference_is_rejected_before_any_client_is_built(sample_skeleton):
    built = []

    def cloud_factory(model=None):
        built.append(model)
        return FakeClient([node_two_payload()])

    service = TieredGenerationService(
        catalog=_test_catalog(),
        back_client_factory=lambda: FakeClient([node_two_payload()]),
        cloud_client_factory=cloud_factory,
    )

    with pytest.raises(UnknownModelError) as error:
        service.generate_node_artifacts(
            [{"role": "user", "content": "Materializa el nodo."}],
            plan=sample_skeleton,
            node_id="node_02",
            model_preference="openai:gpt-4o-mini",
        )

    assert str(error.value) == "Modelo no registrado en el catálogo: openai:gpt-4o-mini."
    assert built == []


def test_back_tier_is_rejected_as_cloud_model_preference(sample_skeleton):
    service = TieredGenerationService(
        catalog=_test_catalog(),
        back_client_factory=lambda: FakeClient([node_two_payload()]),
        cloud_client_factory=lambda model=None: FakeClient([node_two_payload()]),
    )

    with pytest.raises(UnknownModelError) as error:
        service.generate_node_artifacts(
            [{"role": "user", "content": "Materializa el nodo."}],
            plan=sample_skeleton,
            node_id="node_02",
            model_preference="back:qwen2.5:7b",
        )

    assert str(error.value) == "El nivel BACK no se selecciona como modelo cloud."


def _plot(**overrides):
    payload = {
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
                "La recta corta el eje y en 1 y sube dos unidades por cada unidad que avanza en x."
            ),
        },
    }
    payload.update(overrides)
    return payload


def _payload_with_plot(artifact_index=0, **plot_overrides):
    payload = node_two_payload()
    payload["artifacts"][artifact_index]["content_payload"]["rich_content"] = _plot(
        **plot_overrides
    )
    return payload


def test_generate_node_artifacts_preserves_rich_content(sample_skeleton):
    payload = _payload_with_plot()
    service, _, _ = _service([payload])

    result, metrics = service.generate_node_artifacts(
        [{"role": "user", "content": "Materializa el nodo."}],
        plan=sample_skeleton,
        node_id="node_02",
        max_retries=2,
        prompt_version="node-v2",
    )

    rich = result.artifacts[0].content_payload.rich_content
    assert rich is not None
    assert rich.kind == "CARTESIAN_PLOT"
    assert rich.series[0].slope == 2
    assert result.artifacts[1].content_payload.rich_content is None
    assert metrics["prompt_version"] == "node-v2"


def test_invalid_plot_range_is_repaired_with_explicit_message(sample_skeleton):
    invalid = _payload_with_plot(x_min=10, x_max=10)
    service, back, _ = _service([invalid, _payload_with_plot()])

    # rich_content es el contenido enriquecido de node-v2; desde node-v3 la gráfica va en un bloque VISUAL.
    result, metrics = service.generate_node_artifacts(
        [{"role": "user", "content": "Materializa el nodo."}],
        plan=sample_skeleton,
        node_id="node_02",
        max_retries=2,
        prompt_version="node-v2",
    )

    assert back.calls == 2
    assert metrics["regeneration_attempts"] == 2
    assert "x_min debe ser menor que x_max" in back.messages[1][-1]["content"]
    assert result.artifacts[0].content_payload.rich_content.series[0].intercept == 1


def test_block_prompts_require_blocks_and_the_loop_repairs_a_text_only_node(sample_skeleton):
    """ADR-014, decisión 1: con node-v3 y siguientes, un artefacto sin bloques se rechaza y se repara."""
    service, back, _ = _service([node_two_payload(), _with_blocks(node_two_payload())])

    result, metrics = service.generate_node_artifacts(
        [{"role": "user", "content": "Materializa el nodo."}],
        plan=sample_skeleton,
        node_id="node_02",
        max_retries=3,
    )

    assert back.calls == 2
    assert metrics["regeneration_attempts"] == 2
    assert all(artifact.content_payload.blocks for artifact in result.artifacts)
    repair_message = back.messages[1][-1]["content"]
    assert "content_payload.blocks" in repair_message
    assert "TEXT(PROBLEM) → VISUAL? → STEPS" in repair_message


@pytest.mark.parametrize("version", ["node-v1", "node-v2"])
def test_free_text_prompts_still_accept_artifacts_without_blocks(sample_skeleton, version):
    service, back, _ = _service([node_two_payload()])

    result, metrics = service.generate_node_artifacts(
        [{"role": "user", "content": "Materializa el nodo."}],
        plan=sample_skeleton,
        node_id="node_02",
        max_retries=2,
        prompt_version=version,
    )

    assert back.calls == 1
    assert metrics["prompt_version"] == version
    assert all(artifact.content_payload.blocks is None for artifact in result.artifacts)


def test_block_requirement_follows_the_prompt_version(sample_skeleton):
    from src.cloud_generation_service.llm.node_prompt import BLOCKS_PROMPT_VERSIONS, NODE_PROMPT_VERSIONS

    assert BLOCKS_PROMPT_VERSIONS == {"node-v3", "node-v4", "node-v5"}
    assert BLOCKS_PROMPT_VERSIONS < set(NODE_PROMPT_VERSIONS)
    node = next(node for node in sample_skeleton.nodes if node.node_id == "node_02")
    is_valid, _, errors, _ = NodeArtifactValidator(require_blocks=True).validate(node_two_payload(), node=node)
    assert not is_valid
    assert sum("content_payload.blocks" in error for error in errors) == 3
    # Por defecto (empaquetado de borradores previos) el validador no exige bloques.
    assert NodeArtifactValidator().require_blocks is False
    assert _validate(sample_skeleton, "node_02", node_two_payload())[0]


def test_video_lesson_cannot_carry_rich_content(sample_skeleton):
    payload = _payload_with_plot(artifact_index=2)
    is_valid, normalized, errors, _ = _validate(sample_skeleton, "node_02", payload)

    assert not is_valid
    assert normalized is None
    assert "Artefacto 'art_02_03' es VIDEO_LESSON y no admite rich_content." in errors
