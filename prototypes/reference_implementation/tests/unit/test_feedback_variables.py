"""
ADR-018: valores de los marcadores de las plantillas (`content_payload.feedback_variables` y
`error_summary` de cada distractor). Contrato Pydantic ↔ JSON Schema y reglas del validador de nodos.
"""

from copy import deepcopy

import pytest
from pydantic import ValidationError

from src.cloud_generation_service.validation.node_validator import NodeArtifactValidator
from src.cloud_generation_service.validation.schema_validator import SyntacticValidator
from src.shared.models import ArtifactPayload, AssessmentOption, FeedbackVariables


def _option(option_id, correct, summary=None):
    option = {
        "option_id": option_id,
        "text": "x = 5" if correct else "x = 9",
        "is_correct": correct,
        "pedagogical_explanation": "Explicación pedagógica suficiente del caso.",
    }
    if not correct:
        option["misconception_type"] = "SIGN_CHANGE_TRANSPOSITION_ERROR"
    if summary is not None:
        option["error_summary"] = summary
    return option


def _assessment(templates, variables=None, summaries=("sumaste 4 en lugar de restarlo",)):
    payload = {
        "text_content": "Resuelve 2x + 4 = 14 y elige el valor correcto de x.",
        "hints": ["Separa primero el término independiente."],
        "assessment_rubric": {
            "question_prompt": "¿Cuál es el valor de x?",
            "options": [_option("opt_ok", True)] + [_option(f"opt_{i}", False, s) for i, s in enumerate(summaries)],
        },
        "static_templates": templates,
    }
    if variables is not None:
        payload["feedback_variables"] = variables
    return ArtifactPayload.model_validate(payload)


def _tpl(text, variables):
    return {"template_id": "tpl", "feedback_category": "MISCONCEPTION_REMEDIATION", "raw_template_text": text, "variables": variables}


def _errors(payload):
    return NodeArtifactValidator._template_value_errors("Artefacto 'art'", payload)


# ------------------------------------------------------------------ contrato


def test_fields_are_optional_and_default_to_none():
    payload = ArtifactPayload.model_validate({"text_content": "Contenido suficientemente largo."})
    assert payload.feedback_variables is None
    option = AssessmentOption.model_validate(_option("opt_1", False))
    assert option.error_summary is None


def test_feedback_variables_reject_unknown_keys_and_empty_values():
    with pytest.raises(ValidationError):
        FeedbackVariables.model_validate({"rule": "una regla", "student_error": "no va aquí"})
    with pytest.raises(ValidationError):
        FeedbackVariables.model_validate({"rule": ""})
    with pytest.raises(ValidationError):
        AssessmentOption.model_validate(_option("opt_1", False, summary=""))


def test_bundle_with_values_passes_pydantic_and_jsonschema(sample_math_bundle):
    bundle = sample_math_bundle.model_dump(mode="json")
    payload = bundle["nodes"][0]["artifacts"][0]["content_payload"]
    payload["feedback_variables"] = {"rule": "lo que se hace en un miembro se hace en el otro", "concept": "la igualdad"}
    rubric_artifact = next(
        a for n in bundle["nodes"] for a in n["artifacts"] if a["content_payload"].get("assessment_rubric")
    )
    for option in rubric_artifact["content_payload"]["assessment_rubric"]["options"]:
        if not option["is_correct"]:
            option["error_summary"] = "sumaste en lugar de restar"
    ok, obj, errors = SyntacticValidator().validate_payload(bundle)
    assert ok, errors
    assert obj.nodes[0].artifacts[0].content_payload.feedback_variables.rule.startswith("lo que")


def test_jsonschema_rejects_unknown_variable_like_pydantic(sample_math_bundle):
    bundle = sample_math_bundle.model_dump(mode="json")
    bundle["nodes"][0]["artifacts"][0]["content_payload"]["feedback_variables"] = {"otra": "valor"}
    ok, _, errors = SyntacticValidator().validate_payload(bundle)
    assert not ok
    assert errors


def test_old_bundles_without_values_still_validate(sample_math_bundle):
    ok, _, errors = SyntacticValidator().validate_payload(sample_math_bundle.model_dump(mode="json"))
    assert ok, errors


# ------------------------------------------------------------------ validador


def test_complete_values_pass():
    payload = _assessment(
        [_tpl("Notamos que {student_error}. Recuerda que {rule}; prueba {guiding_question} en {concept}.",
              ["student_error", "rule", "guiding_question", "concept"])],
        {"rule": "una regla", "guiding_question": "restar 4", "concept": "la ecuación"},
    )
    assert _errors(payload) == []


@pytest.mark.parametrize("name", ["rule", "guiding_question", "concept"])
def test_each_used_marker_needs_its_value(name):
    payload = _assessment([_tpl(f"Recuerda {{{name}}} siempre.", [name])], {})
    assert any(f"feedback_variables.{name}" in e for e in _errors(payload))


def test_unused_markers_need_no_value():
    assert _errors(_assessment([_tpl("Recuerda que {rule}.", ["rule"])], {"rule": "una regla"})) == []


def test_student_error_needs_a_summary_on_every_distractor():
    payload = _assessment([_tpl("Notamos que {student_error}.", ["student_error"])], summaries=("sumaste 4", None))
    errors = _errors(payload)
    assert len(errors) == 1 and "opt_1" in errors[0] and "error_summary" in errors[0]


def test_student_error_without_distractors_is_rejected():
    payload = ArtifactPayload.model_validate({
        "text_content": "Contenido suficientemente largo para el artefacto.",
        "static_templates": [_tpl("Notamos que {student_error}.", ["student_error"])],
    })
    assert any("no tiene distractores" in e for e in _errors(payload))


def test_correct_option_carries_no_summary():
    payload = _assessment([_tpl("Recuerda que {rule}.", ["rule"])], {"rule": "una regla"})
    payload.assessment_rubric.options[0].error_summary = "no aplica"
    assert any("la opción correcta no lleva 'error_summary'" in e for e in _errors(payload))


def test_values_cannot_contain_markers():
    payload = _assessment([_tpl("Recuerda que {rule}.", ["rule"])], {"rule": "como dice {concept}"})
    assert any("no puede contener marcadores" in e for e in _errors(payload))


def test_validator_only_requires_values_when_asked():
    assert NodeArtifactValidator().require_template_values is False
    assert NodeArtifactValidator(require_template_values=True).require_template_values is True
