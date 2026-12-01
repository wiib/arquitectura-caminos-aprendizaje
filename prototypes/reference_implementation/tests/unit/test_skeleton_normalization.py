"""
Pruebas de normalización de la propuesta del LLM al esqueleto canónico.

La garantía central: el servidor asigna plan_id/node_id/artifact_id, reescribe las aristas
desde node_key y toma la metadata curricular de la solicitud y del RAG, no del modelo.
"""

import uuid

import pytest

from src.cloud_generation_service.validation.skeleton_validator import (
    SkeletonNormalizationError,
    normalize_proposal,
)
from src.shared.models import ArtifactType, EdgeType


def proposal_payload():
    return {
        "title": "Ecuaciones lineales en contextos cotidianos",
        "nodes": [
            {
                "node_key": "intro",
                "title": "Igualdad como equilibrio",
                "node_type": "STANDARD",
                "bloom_level": "UNDERSTAND",
                "concept_key": "eq_linear_balance",
                "mastery_threshold": 0.7,
                "rationale": "Introduce la igualdad y las propiedades que se conservan al operar.",
                "planned_artifacts": [
                    {
                        "artifact_type": "CONTEXTUAL_ANALOGY",
                        "purpose": "Relacionar la igualdad con una balanza en equilibrio.",
                    },
                    {
                        "artifact_type": "FORMATIVE_ASSESSMENT",
                        "purpose": "Comprobar si distingue una igualdad válida de una alterada.",
                    },
                ],
            },
            {
                "node_key": "apply",
                "title": "Despeje de la incógnita",
                "node_type": "STANDARD",
                "bloom_level": "APPLY",
                "concept_key": "eq_linear_transposition",
                "mastery_threshold": 0.7,
                "rationale": "Aplica operaciones inversas para despejar la incógnita en problemas.",
                "planned_artifacts": [
                    {
                        "artifact_type": "WORKED_EXAMPLE",
                        "purpose": "Modelar el despeje paso a paso con un ejemplo resuelto.",
                    },
                    {
                        "artifact_type": "PRACTICE_EXERCISE",
                        "purpose": "Practicar con ejercicios nuevos y retroalimentación inmediata.",
                    },
                ],
            },
            {
                "node_key": "remed",
                "title": "Refuerzo de operaciones inversas",
                "node_type": "REMEDIATION",
                "bloom_level": "UNDERSTAND",
                "concept_key": "eq_linear_transposition",
                "mastery_threshold": 0.4,
                "rationale": "Refuerza la operación inversa cuando el estudiante aún no domina el despeje.",
                "planned_artifacts": [
                    {
                        "artifact_type": "THEORETICAL_EXPLANATION",
                        "purpose": "Explicar por qué la suma se cancela con la resta en una igualdad.",
                    }
                ],
            },
        ],
        "edges": [
            {"source_node_key": "intro", "target_node_key": "apply", "edge_type": "PREREQUISITE"},
            {
                "source_node_key": "apply",
                "target_node_key": "remed",
                "edge_type": "REMEDIATION_BRANCH",
                "trigger_condition": {"operator": "LT", "mastery_value": 0.5},
            },
        ],
    }


@pytest.fixture
def request_payload():
    return {
        "subject": "MATHEMATICS",
        "grade_level": "EGB_SUPERIOR_9NO",
        "learning_objective": "Resolver ecuaciones lineales aplicando propiedades de la igualdad.",
        "bloom_target": "APPLY",
        "requested_artifact_types": ["FORMATIVE_ASSESSMENT", "WORKED_EXAMPLE"],
    }


@pytest.fixture
def rag_context():
    return {
        "retrieved_fragments": [
            {
                "curriculum_standard_code": "M.4.1.20",
                "official_source": "Currículo MINEDUC",
                "content_text": "Resolver ecuaciones de primer grado.",
            },
            {
                "curriculum_standard_code": "M.4.1.20",
                "official_source": "Currículo MINEDUC",
                "content_text": "Aplicar propiedades de la igualdad.",
            },
            {
                "curriculum_standard_code": "M.4.1.21",
                "official_source": "Currículo MINEDUC",
                "content_text": "Plantear ecuaciones a partir de enunciados.",
            },
        ]
    }


def test_normalization_assigns_canonical_ids_and_rewrites_edges(request_payload, rag_context):
    skeleton = normalize_proposal(proposal_payload(), request_payload, rag_context)

    assert uuid.UUID(skeleton.plan_id)
    assert skeleton.version == 1
    assert [node.node_id for node in skeleton.nodes] == ["node_01", "node_02", "node_03"]
    assert [artifact.artifact_id for artifact in skeleton.nodes[1].planned_artifacts] == [
        "art_02_01",
        "art_02_02",
    ]
    assert [(edge.source_node_id, edge.target_node_id) for edge in skeleton.edges] == [
        ("node_01", "node_02"),
        ("node_02", "node_03"),
    ]
    assert skeleton.edges[1].edge_type == EdgeType.REMEDIATION_BRANCH
    assert skeleton.edges[1].trigger_condition.mastery_value == 0.5


def test_normalization_uses_request_and_rag_metadata(request_payload, rag_context):
    skeleton = normalize_proposal(proposal_payload(), request_payload, rag_context)
    metadata = skeleton.curriculum_metadata

    assert metadata.title == "Ecuaciones lineales en contextos cotidianos"
    assert metadata.subject.value == "MATHEMATICS"
    assert metadata.target_level.value == "EGB_SUPERIOR_9NO"
    assert metadata.bloom_target.value == "APPLY"
    assert metadata.learning_objective == request_payload["learning_objective"]
    assert metadata.rag_source_references == ["M.4.1.20", "M.4.1.21"]


def test_normalization_ignores_server_ids_proposed_by_the_model(request_payload, rag_context):
    payload = proposal_payload()
    payload["plan_id"] = "00000000-0000-0000-0000-000000000000"
    payload["nodes"][0]["node_id"] = "node_hijacked"
    payload["nodes"][0]["planned_artifacts"][0]["artifact_id"] = "art_hijacked"

    skeleton = normalize_proposal(payload, request_payload, rag_context)

    assert skeleton.plan_id != "00000000-0000-0000-0000-000000000000"
    assert skeleton.nodes[0].node_id == "node_01"
    assert skeleton.nodes[0].planned_artifacts[0].artifact_id == "art_01_01"


def test_normalization_preserves_model_concept_key(request_payload, rag_context):
    skeleton = normalize_proposal(proposal_payload(), request_payload, rag_context)
    assert skeleton.nodes[1].concept_key == "eq_linear_transposition"
    assert skeleton.nodes[2].concept_key == "eq_linear_transposition"


def test_normalization_rejects_duplicate_node_keys(request_payload, rag_context):
    payload = proposal_payload()
    payload["nodes"][2]["node_key"] = "apply"
    with pytest.raises(SkeletonNormalizationError) as exc:
        normalize_proposal(payload, request_payload, rag_context)
    assert "apply" in str(exc.value)


def test_normalization_rejects_unknown_edge_labels(request_payload, rag_context):
    payload = proposal_payload()
    payload["edges"][0]["target_node_key"] = "missing"
    with pytest.raises(SkeletonNormalizationError) as exc:
        normalize_proposal(payload, request_payload, rag_context)
    assert "missing" in str(exc.value)


def test_normalization_requires_request_metadata(rag_context):
    payload = proposal_payload()
    with pytest.raises(SkeletonNormalizationError) as exc:
        normalize_proposal(payload, {"subject": "MATHEMATICS"}, rag_context)
    assert "target_level/grade_level" in str(exc.value)


def test_normalization_requires_subject(rag_context):
    payload = proposal_payload()
    request = {
        "grade_level": "EGB_SUPERIOR_9NO",
        "learning_objective": "Resolver ecuaciones lineales aplicando propiedades de la igualdad.",
        "bloom_target": "APPLY",
    }
    with pytest.raises(SkeletonNormalizationError) as exc:
        normalize_proposal(payload, request, rag_context)
    assert "subject" in str(exc.value)


def test_normalization_accepts_enum_values_in_request(rag_context):
    from src.shared.models import BloomLevel, SubjectArea, TargetGradeLevel

    request = {
        "subject": SubjectArea.MATHEMATICS,
        "grade_level": TargetGradeLevel.EGB_SUPERIOR_10MO,
        "learning_objective": "Resolver ecuaciones lineales en problemas de la vida cotidiana.",
        "bloom_target": BloomLevel.APPLY,
        "requested_artifact_types": [ArtifactType.WORKED_EXAMPLE],
    }
    skeleton = normalize_proposal(proposal_payload(), request, rag_context)
    assert skeleton.curriculum_metadata.target_level.value == "EGB_SUPERIOR_10MO"
    assert skeleton.curriculum_metadata.bloom_target == BloomLevel.APPLY
