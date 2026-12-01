"""
Pruebas del contrato de contenido enriquecido (ADR-011): modelo Pydantic, acuerdo con JSON Schema
y compatibilidad hacia atrás del bundle sin visualización.
"""

import json

import jsonschema
import pytest
from pydantic import ValidationError

from src.cloud_generation_service.validation.schema_validator import SCHEMA_PATH, SyntacticValidator
from src.shared.models import ArtifactPayload, CartesianPlotSpec, RichContentAccessibility


def plot_payload(**overrides):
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
                "La recta corta el eje y en 1 y sube dos unidades por cada unidad que avanza en x; "
                "es una función lineal creciente."
            ),
        },
    }
    payload.update(overrides)
    return payload


def test_valid_plot_round_trips():
    spec = CartesianPlotSpec.model_validate(plot_payload())

    dumped = spec.model_dump(mode="json")
    assert dumped["kind"] == "CARTESIAN_PLOT"
    assert dumped["spec_version"] == 1
    assert dumped["series"][0]["slope"] == 2
    assert CartesianPlotSpec.model_validate(dumped) == spec
    assert json.loads(spec.model_dump_json())["accessibility"]["alt_text"]


def test_inverted_x_range_is_rejected():
    with pytest.raises(ValidationError) as error:
        CartesianPlotSpec.model_validate(plot_payload(x_min=10, x_max=10))

    assert "x_min debe ser menor que x_max." in error.value.errors()[0]["msg"]


def test_inverted_y_range_is_rejected():
    with pytest.raises(ValidationError) as error:
        CartesianPlotSpec.model_validate(plot_payload(y_min=5, y_max=-5))

    assert "y_min debe ser menor que y_max." in error.value.errors()[0]["msg"]


def test_unknown_kind_and_extra_properties_are_rejected():
    with pytest.raises(ValidationError):
        CartesianPlotSpec.model_validate(plot_payload(kind="SCATTER_PLOT"))

    with pytest.raises(ValidationError):
        CartesianPlotSpec.model_validate(plot_payload(html="<div>no permitido</div>"))

    with pytest.raises(ValidationError):
        CartesianPlotSpec.model_validate(
            plot_payload(series=[{"label": "recta", "slope": 1, "intercept": 0, "expression": "x+1"}])
        )


def test_series_and_accessibility_limits_are_enforced():
    with pytest.raises(ValidationError):
        CartesianPlotSpec.model_validate(plot_payload(series=[]))

    with pytest.raises(ValidationError):
        CartesianPlotSpec.model_validate(
            plot_payload(
                series=[{"label": f"recta {i}", "slope": 1, "intercept": 0} for i in range(4)]
            )
        )

    with pytest.raises(ValidationError):
        RichContentAccessibility(alt_text="corto", long_description="x" * 30)


def test_bundle_with_rich_content_passes_pydantic_and_json_schema(sample_math_bundle):
    sample_math_bundle.nodes[0].artifacts[0].content_payload.rich_content = (
        CartesianPlotSpec.model_validate(plot_payload())
    )

    payload = sample_math_bundle.model_dump(mode="json")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(instance=payload, schema=schema)

    is_valid, bundle, errors = SyntacticValidator().validate_payload(payload)

    assert is_valid, errors
    assert bundle.nodes[0].artifacts[0].content_payload.rich_content.kind == "CARTESIAN_PLOT"


def test_bundle_without_rich_content_remains_valid(sample_math_bundle):
    payload = sample_math_bundle.model_dump(mode="json")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(instance=payload, schema=schema)

    is_valid, bundle, errors = SyntacticValidator().validate_payload(payload)

    assert is_valid, errors
    assert bundle.nodes[0].artifacts[0].content_payload.rich_content is None
    assert ArtifactPayload.model_validate(
        {"text_content": "Texto suficiente para el artefacto."}
    ).rich_content is None


def test_json_schema_rejects_plot_with_extra_property(sample_math_bundle):
    sample_math_bundle.nodes[0].artifacts[0].content_payload.rich_content = (
        CartesianPlotSpec.model_validate(plot_payload())
    )
    payload = sample_math_bundle.model_dump(mode="json")
    payload["nodes"][0]["artifacts"][0]["content_payload"]["rich_content"]["script"] = "alert(1)"
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=payload, schema=schema)
