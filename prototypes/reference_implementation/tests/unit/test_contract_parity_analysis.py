"""
Pruebas del conteo de errores *one-shot* por campos del contrato (`scripts/analyze_contract_parity.py`, adenda C).

Usan corridas falsas en `tmp_path`; no leen `data/` ni llaman a modelos.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import analyze_contract_parity as acp  # noqa: E402

ENUM = "Campo 'nodes.1.node_type': 'INTRODUCTION' is not one of ['STANDARD', 'REMEDIATION', 'ACCELERATION', 'CHECKPOINT']"
FEEDBACK = (
    "Campo 'nodes.0.artifacts.0.content_payload.static_templates.0.feedback_category': 'CONCEPTUAL_CLARIFICATION' "
    "is not one of ['CORRECT_REINFORCEMENT', 'MISCONCEPTION_REMEDIATION', 'SOCRATIC_HINT', 'GENERAL_ENCOURAGEMENT']"
)
REQUIRED = "Campo 'nodes.2.artifacts.0.content_payload': 'text_content' is a required property"
OTHER = "Campo 'version': '1.0' is not of type 'integer'"


@pytest.mark.parametrize(
    "error, label",
    [
        (ENUM, "node_type:enum"),
        (FEEDBACK, "feedback_category:enum"),
        (REQUIRED, "text_content:required"),
        ("Campo 'nodes.0': 'concept_key' is a required property", "concept_key:required"),
        (OTHER, "otro:version"),
        ("Campo 'curriculum_metadata.rag_source_references.0': {'code': 'M.4.1.20'} is not of type 'string'",
         "otro:curriculum_metadata.rag_source_references.N"),
        ("Error Pydantic en 'nodes': algo", "otro:sin_ruta"),
    ],
)
def test_classify_error(error, label):
    assert acp.classify_error(error) == label


def _write(run_dir, name, metrics):
    path = run_dir / name / "run_1" / "results.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"baseline": {"metrics": metrics}}), encoding="utf-8")


def _failed(errors):
    return {"regeneration_attempts": 2, "failed_attempts": [{"attempt": 1, "errors": errors}]}


def test_analyze_run_counts_first_pass_contract_only_and_truncation(tmp_path):
    _write(tmp_path, "a", {"regeneration_attempts": 1, "failed_attempts": []})
    _write(tmp_path, "b", _failed([ENUM, FEEDBACK]))
    _write(tmp_path, "c", _failed([ENUM, OTHER]))
    _write(tmp_path, "d", _failed([REQUIRED] * acp.ERROR_LIMIT))
    _write(tmp_path, "e", {})  # brazo sin métricas: no cuenta
    result = acp.analyze_run(tmp_path)

    assert result["one_shot_with_metrics"] == 4
    assert result["first_pass"] == 1
    assert result["failed_first_attempt_with_errors"] == 3
    assert result["failed_only_by_contract_fields"] == 2
    assert result["of_which_hit_error_limit"] == 1
    assert result["failed_first_attempts_hitting_error_limit"] == 1
    assert result["error_classes"]["text_content:required"] == acp.ERROR_LIMIT
    assert result["error_classes"]["otro:version"] == 1
    # Métrica diagnóstica de la adenda C: enumerados frente a otros errores.
    assert result["errors_by_kind"] == {"enum": 3, "other": 1 + acp.ERROR_LIMIT}
    assert result["failed_first_attempts_with_an_enum_error"] == 2
    assert result["failed_first_attempts_only_enum_errors"] == 1


def test_main_writes_the_output(tmp_path, capsys):
    run = tmp_path / "corrida"
    _write(run, "a", _failed([ENUM]))
    output = tmp_path / "salida" / "conteo.json"
    assert acp.main([str(run), "--output", str(output)]) == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["runs"][0]["failed_only_by_contract_fields"] == 1
    assert json.loads(capsys.readouterr().out) == data
