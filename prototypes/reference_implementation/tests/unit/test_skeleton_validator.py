"""
Pruebas de las reglas estructurales del esqueleto: DAG, Bloom, cobertura de artefactos,
claves conceptuales, conectividad y camino de prerrequisitos.
"""

import pytest

from src.cloud_generation_service.graph_utils import GraphCycleError, topological_sort
from src.cloud_generation_service.validation.skeleton_validator import SkeletonValidator
from src.shared.models import (
    ArtifactType,
    BloomLevel,
    EdgeType,
    LearningEdge,
    NodeType,
    PlannedArtifact,
)

ALL_TYPES = [artifact.value for artifact in ArtifactType]


@pytest.fixture
def validator():
    return SkeletonValidator()


def _validate(validator, plan, *, strict=True, requested=None):
    return validator.validate(
        plan,
        mode="canonical",
        strict=strict,
        bloom_target=BloomLevel.APPLY,
        requested_artifact_types=requested if requested is not None else ALL_TYPES,
    )


def test_valid_skeleton_passes_without_errors_or_warnings(validator, sample_skeleton):
    is_valid, obj, errors, warnings = _validate(validator, sample_skeleton)
    assert is_valid is True
    assert obj is not None
    assert errors == []
    assert warnings == []


def test_cycle_is_rejected(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.edges.append(
        LearningEdge(
            source_node_id="node_04",
            target_node_id="node_01",
            edge_type=EdgeType.PREREQUISITE,
        )
    )
    is_valid, obj, errors, _ = _validate(validator, plan)
    assert is_valid is False
    assert obj is None
    assert any("ciclo" in error for error in errors)


def test_self_loop_is_rejected(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.edges.append(
        LearningEdge(
            source_node_id="node_02",
            target_node_id="node_02",
            edge_type=EdgeType.PREREQUISITE,
        )
    )
    is_valid, _, errors, _ = _validate(validator, plan)
    assert is_valid is False
    assert any("auto-lazo" in error for error in errors)


def test_unknown_edge_reference_is_rejected(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.edges.append(
        LearningEdge(
            source_node_id="node_02",
            target_node_id="node_99",
            edge_type=EdgeType.PREREQUISITE,
        )
    )
    is_valid, _, errors, _ = _validate(validator, plan)
    assert is_valid is False
    assert any("node_99" in error for error in errors)


def test_branch_edge_requires_trigger_condition(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.edges[1].trigger_condition = None
    is_valid, _, errors, _ = _validate(validator, plan)
    assert is_valid is False
    assert any("trigger_condition" in error for error in errors)


def test_duplicate_artifact_ids_are_rejected(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.nodes[1].planned_artifacts[0].artifact_id = "art_01_01"
    is_valid, _, errors, _ = _validate(validator, plan)
    assert is_valid is False
    assert any("artefacto duplicados" in error for error in errors)


def test_bloom_ceiling_is_rejected(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.nodes[3].bloom_level = BloomLevel.EVALUATE
    is_valid, _, errors, _ = _validate(validator, plan)
    assert is_valid is False
    assert any("superan el nivel de Bloom" in error for error in errors)


def test_bloom_target_must_be_reached(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    for node in plan.nodes:
        if node.bloom_level == BloomLevel.APPLY:
            node.bloom_level = BloomLevel.UNDERSTAND
    is_valid, _, errors, _ = _validate(validator, plan)
    assert is_valid is False
    assert any("Ningún nodo alcanza" in error for error in errors)


def test_invalid_bloom_target_returns_an_error(validator, sample_skeleton):
    is_valid, obj, errors, _ = validator.validate(
        sample_skeleton,
        mode="canonical",
        strict=True,
        bloom_target="BANANA",
        requested_artifact_types=ALL_TYPES,
    )
    assert is_valid is False
    assert obj is None
    assert any("nivel de Bloom objetivo no es válido" in error for error in errors)


def test_requested_artifact_missing_is_error_when_strict_and_warning_when_editing(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.nodes[1].planned_artifacts = [
        artifact
        for artifact in plan.nodes[1].planned_artifacts
        if artifact.artifact_type != ArtifactType.VIDEO_LESSON
    ]

    is_valid, _, errors, _ = _validate(validator, plan, strict=True, requested=["VIDEO_LESSON"])
    assert is_valid is False
    assert any("VIDEO_LESSON" in error for error in errors)

    is_valid, _, errors, warnings = _validate(validator, plan, strict=False, requested=["VIDEO_LESSON"])
    assert is_valid is True
    assert errors == []
    assert any("VIDEO_LESSON" in warning for warning in warnings)


def test_formative_assessment_is_required_when_no_types_were_requested(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    for node in plan.nodes:
        node.planned_artifacts = [
            artifact
            for artifact in node.planned_artifacts
            if artifact.artifact_type != ArtifactType.FORMATIVE_ASSESSMENT
        ]
        if not node.planned_artifacts:
            node.planned_artifacts = [
                PlannedArtifact(
                    artifact_id=f"art_extra_{node.node_id}",
                    artifact_type=ArtifactType.PRACTICE_EXERCISE,
                    purpose="Mantener el nodo con al menos un artefacto para validar la regla de evaluación.",
                )
            ]
    is_valid, _, errors, _ = _validate(validator, plan, requested=[])
    assert is_valid is False
    assert any("evaluación formativa" in error for error in errors)


def test_two_nodes_are_error_in_generation_and_warning_in_editing(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.nodes = plan.nodes[:2]
    plan.edges = [edge for edge in plan.edges if edge.target_node_id == "node_02"]

    is_valid, _, errors, _ = _validate(validator, plan, strict=True, requested=ALL_TYPES)
    assert is_valid is False
    assert any("al menos 3 nodos" in error for error in errors)

    is_valid, _, errors, warnings = _validate(validator, plan, strict=False, requested=ALL_TYPES)
    assert is_valid is True
    assert any("al menos 3 nodos" in warning for warning in warnings)


def test_standard_nodes_sharing_concept_key_produce_warning(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.nodes[3].node_type = NodeType.STANDARD
    plan.nodes[3].concept_key = "eq_linear_transposition"
    is_valid, _, errors, warnings = _validate(validator, plan, requested=[])
    assert is_valid is True
    assert any("comparten la clave conceptual" in warning for warning in warnings)


def test_standard_and_remediation_may_share_concept_key_without_warning(validator, sample_skeleton):
    _, _, _, warnings = _validate(validator, sample_skeleton, requested=ALL_TYPES)
    assert not any("comparten la clave conceptual" in warning for warning in warnings)


def test_disconnected_components_and_missing_prerequisite_path_are_warnings(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.edges = [edge for edge in plan.edges if edge.target_node_id != "node_04"]
    is_valid, _, errors, warnings = _validate(validator, plan, requested=ALL_TYPES)
    assert is_valid is True
    assert errors == []
    assert any("componentes desconectados" in warning for warning in warnings)
    assert any("camino de prerrequisitos" in warning for warning in warnings)


def test_apply_node_without_remediation_produces_warning(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    plan.nodes = [node for node in plan.nodes if node.node_id != "node_03"]
    plan.edges = [edge for edge in plan.edges if edge.target_node_id != "node_03"]
    is_valid, _, errors, warnings = _validate(validator, plan, requested=[])
    assert is_valid is True
    assert errors == []
    support = [warning for warning in warnings if "no tiene un nodo de refuerzo" in warning]
    assert len(support) == 1
    assert "node_02" in support[0]


def test_remediation_with_same_concept_key_counts_without_branch(validator, sample_skeleton):
    # El motor también encuentra el refuerzo por clave conceptual (graph_traversal.py).
    plan = sample_skeleton.model_copy(deep=True)
    plan.edges = [edge for edge in plan.edges if edge.edge_type != EdgeType.REMEDIATION_BRANCH]
    _, _, _, warnings = _validate(validator, plan, requested=[])
    assert not any("no tiene un nodo de refuerzo" in warning for warning in warnings)


def test_understand_and_checkpoint_nodes_do_not_need_remediation(validator, sample_skeleton):
    _, _, _, warnings = _validate(validator, sample_skeleton, requested=ALL_TYPES)
    assert not any("no tiene un nodo de refuerzo" in warning for warning in warnings)


def test_support_node_listed_last_does_not_break_the_prerequisite_path(validator, sample_skeleton):
    plan = sample_skeleton.model_copy(deep=True)
    remediation = next(node for node in plan.nodes if node.node_type == NodeType.REMEDIATION)
    plan.nodes = [node for node in plan.nodes if node is not remediation] + [remediation]
    is_valid, _, errors, warnings = _validate(validator, plan, requested=ALL_TYPES)
    assert is_valid is True
    assert errors == []
    assert not any("camino de prerrequisitos" in warning for warning in warnings)


def test_topological_sort_is_stable_and_rejects_cycles():
    edges = [
        LearningEdge(source_node_id="node_01", target_node_id="node_02", edge_type=EdgeType.PREREQUISITE),
        LearningEdge(source_node_id="node_01", target_node_id="node_03", edge_type=EdgeType.PREREQUISITE),
    ]
    assert topological_sort(["node_01", "node_02", "node_03"], edges) == [
        "node_01",
        "node_02",
        "node_03",
    ]

    cycle = edges + [
        LearningEdge(source_node_id="node_03", target_node_id="node_01", edge_type=EdgeType.PREREQUISITE)
    ]
    with pytest.raises(GraphCycleError):
        topological_sort(["node_01", "node_02", "node_03"], cycle)


def test_proposal_mode_validates_structure_and_contract(validator):
    proposal = {
        "title": "Ecuaciones lineales",
        "nodes": [
            {
                "node_key": "n1",
                "title": "Igualdad",
                "node_type": "STANDARD",
                "bloom_level": "UNDERSTAND",
                "concept_key": "eq_linear_balance",
                "rationale": "Introduce la igualdad y las propiedades que se conservan al operar.",
                "planned_artifacts": [
                    {
                        "artifact_type": "FORMATIVE_ASSESSMENT",
                        "purpose": "Comprobar si distingue una igualdad válida de una alterada.",
                    }
                ],
            },
            {
                "node_key": "n2",
                "title": "Despeje",
                "node_type": "STANDARD",
                "bloom_level": "APPLY",
                "concept_key": "eq_linear_transposition",
                "rationale": "Aplica operaciones inversas para despejar la incógnita en problemas.",
                "planned_artifacts": [
                    {
                        "artifact_type": "WORKED_EXAMPLE",
                        "purpose": "Modelar el despeje paso a paso con un ejemplo resuelto.",
                    }
                ],
            },
            {
                "node_key": "n3",
                "title": "Control",
                "node_type": "CHECKPOINT",
                "bloom_level": "APPLY",
                "concept_key": "eq_linear_checkpoint",
                "rationale": "Comprueba la transferencia del despeje a un problema contextualizado.",
                "planned_artifacts": [
                    {
                        "artifact_type": "FORMATIVE_ASSESSMENT",
                        "purpose": "Verificar la aplicación autónoma del despeje en un problema nuevo.",
                    }
                ],
            },
        ],
        "edges": [
            {"source_node_key": "n1", "target_node_key": "n2", "edge_type": "PREREQUISITE"},
            {"source_node_key": "n2", "target_node_key": "n3", "edge_type": "PREREQUISITE"},
        ],
    }
    is_valid, obj, errors, _ = validator.validate(
        proposal,
        mode="proposal",
        strict=True,
        bloom_target="APPLY",
        requested_artifact_types=["FORMATIVE_ASSESSMENT", "WORKED_EXAMPLE"],
    )
    assert is_valid is True
    assert obj is not None
    assert errors == []
