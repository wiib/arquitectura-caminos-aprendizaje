"""
Pruebas de contrato de los modelos del esqueleto (PathSkeleton/SkeletonProposal) y de sus
esquemas JSON. Verifican que Pydantic y JSON Schema rechacen la misma clase de errores.
"""

import json
from pathlib import Path

import jsonschema
import pytest
from pydantic import ValidationError

from src.shared.models import (
    ArtifactType,
    PathSkeleton,
    PlanStatus,
    PlannedArtifact,
    SkeletonNode,
    SkeletonProposal,
)

SCHEMAS = Path(__file__).resolve().parents[2] / "src" / "shared" / "schemas"


def _load(name: str):
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def _proposal_payload():
    return {
        "title": "Transformaciones de energía en circuitos simples",
        "nodes": [
            {
                "node_key": "n1",
                "title": "Formas de energía",
                "node_type": "STANDARD",
                "bloom_level": "UNDERSTAND",
                "concept_key": "energy_forms_intro",
                "mastery_threshold": 0.7,
                "rationale": "Introduce las formas de energía y su conservación en casos cotidianos.",
                "planned_artifacts": [
                    {
                        "artifact_type": "CONTEXTUAL_ANALOGY",
                        "purpose": "Relacionar la energía con situaciones del hogar y la escuela.",
                    }
                ],
            },
            {
                "node_key": "n2",
                "title": "Circuito en serie",
                "node_type": "STANDARD",
                "bloom_level": "APPLY",
                "concept_key": "series_circuit_analysis",
                "rationale": "Aplica la ley de Ohm en un circuito en serie simple y contextualizado.",
                "planned_artifacts": [
                    {
                        "artifact_type": "WORKED_EXAMPLE",
                        "purpose": "Modelar el cálculo de corriente y caída de tensión paso a paso.",
                    }
                ],
            },
            {
                "node_key": "n3",
                "title": "Punto de control",
                "node_type": "CHECKPOINT",
                "bloom_level": "APPLY",
                "concept_key": "series_circuit_checkpoint",
                "rationale": "Comprueba la transferencia del análisis del circuito a un caso nuevo.",
                "planned_artifacts": [
                    {
                        "artifact_type": "FORMATIVE_ASSESSMENT",
                        "purpose": "Verificar la aplicación autónoma de la ley de Ohm en un circuito nuevo.",
                    }
                ],
            },
        ],
        "edges": [
            {"source_node_key": "n1", "target_node_key": "n2", "edge_type": "PREREQUISITE"},
            {"source_node_key": "n2", "target_node_key": "n3", "edge_type": "PREREQUISITE"},
        ],
    }


def test_sample_skeleton_passes_pydantic_and_json_schema(sample_skeleton):
    payload = sample_skeleton.model_dump(mode="json")
    jsonschema.validate(payload, _load("path_skeleton.json"))
    assert PathSkeleton.model_validate(payload) == sample_skeleton


def test_path_skeleton_rejects_empty_nodes_and_invalid_plan_id(sample_skeleton):
    payload = sample_skeleton.model_dump(mode="json")
    payload["nodes"] = []
    with pytest.raises(ValidationError):
        PathSkeleton.model_validate(payload)

    payload = sample_skeleton.model_dump(mode="json")
    payload["plan_id"] = "no-es-un-uuid"
    with pytest.raises(ValidationError):
        PathSkeleton.model_validate(payload)


def test_skeleton_node_rejects_invalid_concept_key_and_empty_artifacts():
    with pytest.raises(ValidationError):
        SkeletonNode(
            node_id="node_01",
            title="Nodo inválido",
            node_type="STANDARD",
            bloom_level="UNDERSTAND",
            concept_key="Clave Con Espacios",
            rationale="Justificación suficientemente larga para el nodo.",
            planned_artifacts=[],
        )


def test_planned_artifact_requires_purpose_and_valid_id():
    with pytest.raises(ValidationError):
        PlannedArtifact(artifact_id="art con espacios", artifact_type=ArtifactType.WORKED_EXAMPLE, purpose="Corto")
    with pytest.raises(ValidationError):
        PlannedArtifact(artifact_id="art_01", artifact_type=ArtifactType.WORKED_EXAMPLE, purpose="Corto")


def test_path_skeleton_schema_rejects_missing_required_fields_and_too_many_nodes(sample_skeleton):
    schema = _load("path_skeleton.json")
    payload = sample_skeleton.model_dump(mode="json")
    payload.pop("nodes")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(payload, schema)

    payload = sample_skeleton.model_dump(mode="json")
    payload["nodes"] = [payload["nodes"][0]] * 9
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(payload, schema)


def test_proposal_schema_and_model_accept_a_valid_payload():
    payload = _proposal_payload()
    jsonschema.validate(payload, _load("skeleton_proposal.json"))
    proposal = SkeletonProposal.model_validate(payload)
    assert len(proposal.nodes) == 3
    assert proposal.nodes[0].node_key == "n1"


def test_proposal_rejects_server_ids_instead_of_node_keys():
    payload = _proposal_payload()
    payload["nodes"][0]["node_id"] = "node_01"
    payload["nodes"][0].pop("node_key")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(payload, _load("skeleton_proposal.json"))
    with pytest.raises(ValidationError):
        SkeletonProposal.model_validate(payload)


def test_plan_status_contains_the_governance_states():
    assert {status.value for status in PlanStatus} == {
        "PENDING_PLAN_REVIEW",
        "CHANGES_REQUESTED",
        "PLAN_APPROVED",
        "MATERIALIZING",
        "MATERIALIZED",
        "MATERIALIZATION_FAILED",
        "REJECTED",
    }
