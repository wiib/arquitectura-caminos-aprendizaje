"""
Pruebas de generación del esqueleto con clientes falsos.

No se realizan llamadas reales al LLM. Se verifica el bucle de reparación, la normalización,
la jerarquía de niveles y los metadatos de observabilidad.
"""

from copy import deepcopy

import pytest

from src.cloud_generation_service.llm.base import MalformedStructuredResponseError
from src.cloud_generation_service.llm.tiered_generation import TieredGenerationService
from src.cloud_generation_service.validation.skeleton_validator import SkeletonGenerationExhaustedError


class FakeClient:
    def __init__(self, payloads, *, configured=True):
        self.payloads = list(payloads)
        self.configured = configured
        self.calls = 0

    def is_configured(self):
        return self.configured

    def invoke_structured_generation(self, messages):
        self.calls += 1
        payload = deepcopy(self.payloads[min(self.calls - 1, len(self.payloads) - 1)])
        metrics = {
            "total_tokens": 100,
            "generation_time_ms": 250,
            "model": "fake-model",
        }
        if isinstance(payload, str):
            # Un texto simula una respuesta del proveedor que no es un objeto JSON.
            raise MalformedStructuredResponseError("JSON malformado de prueba.", payload, metrics)
        return payload, metrics


def proposal_payload():
    def node(key, title, bloom, concept, artifacts):
        return {
            "node_key": key,
            "title": title,
            "node_type": "STANDARD" if key != "n3" else "CHECKPOINT",
            "bloom_level": bloom,
            "concept_key": concept,
            "mastery_threshold": 0.7,
            "rationale": "Justificación pedagógica suficientemente detallada para el nodo.",
            "planned_artifacts": artifacts,
        }

    artifacts = {
        "n1": [
            {
                "artifact_type": "FORMATIVE_ASSESSMENT",
                "purpose": "Comprobar si distingue una igualdad válida de una alterada.",
            }
        ],
        "n2": [
            {
                "artifact_type": "WORKED_EXAMPLE",
                "purpose": "Modelar el despeje paso a paso con un ejemplo resuelto.",
            }
        ],
        "n3": [
            {
                "artifact_type": "FORMATIVE_ASSESSMENT",
                "purpose": "Verificar la aplicación autónoma del despeje en un problema nuevo.",
            }
        ],
    }
    return {
        "title": "Ecuaciones lineales en contextos cotidianos",
        "nodes": [
            node("n1", "Igualdad como equilibrio", "UNDERSTAND", "eq_linear_balance", artifacts["n1"]),
            node("n2", "Despeje de la incógnita", "APPLY", "eq_linear_transposition", artifacts["n2"]),
            node("n3", "Punto de control", "APPLY", "eq_linear_checkpoint", artifacts["n3"]),
        ],
        "edges": [
            {"source_node_key": "n1", "target_node_key": "n2", "edge_type": "PREREQUISITE"},
            {"source_node_key": "n2", "target_node_key": "n3", "edge_type": "PREREQUISITE"},
        ],
    }


REQUEST = {
    "subject": "MATHEMATICS",
    "grade_level": "EGB_SUPERIOR_9NO",
    "learning_objective": "Resolver ecuaciones lineales aplicando propiedades de la igualdad.",
    "bloom_target": "APPLY",
    "requested_artifact_types": ["FORMATIVE_ASSESSMENT", "WORKED_EXAMPLE"],
}

RAG = {
    "retrieved_fragments": [
        {
            "curriculum_standard_code": "M.4.1.20",
            "official_source": "Currículo MINEDUC",
            "content_text": "Resolver ecuaciones de primer grado.",
        }
    ]
}

MESSAGES = [{"role": "user", "content": "Diseña el esqueleto."}]


def service_with(back_payloads):
    back = FakeClient(back_payloads)
    cloud = FakeClient([proposal_payload()], configured=False)
    service = TieredGenerationService(
        back_client_factory=lambda: back,
        cloud_client_factory=lambda model=None: cloud,
    )
    return service, back, cloud


def test_generate_skeleton_valid_on_first_attempt():
    service, back, cloud = service_with([proposal_payload()])

    skeleton, metrics = service.generate_skeleton(
        MESSAGES, request=REQUEST, rag_context=RAG, max_retries=2
    )

    assert skeleton.curriculum_metadata.title == "Ecuaciones lineales en contextos cotidianos"
    assert [node.node_id for node in skeleton.nodes] == ["node_01", "node_02", "node_03"]
    assert skeleton.curriculum_metadata.rag_source_references == ["M.4.1.20"]
    assert back.calls == 1
    assert cloud.calls == 0
    assert metrics["regeneration_attempts"] == 1
    assert metrics["validation_passed"] is True
    assert metrics["total_tokens_consumed"] == 100
    assert metrics["total_generation_time_ms"] == 250
    assert metrics["prompt_version"] == "skeleton-v2"
    assert metrics["prompt_id"] == "cloud.skeleton" and len(metrics["prompt_sha256"]) == 64
    assert metrics["tier_used"] == "BACK"


def test_generate_skeleton_records_the_selected_prompt_version():
    from src.cloud_generation_service.llm.prompt_registry import prompt_sha256

    service, _, _ = service_with([proposal_payload()])
    _, metrics = service.generate_skeleton(
        MESSAGES, request=REQUEST, rag_context=RAG, max_retries=2, prompt_version="skeleton-v1"
    )
    assert metrics["prompt_version"] == "skeleton-v1"
    assert metrics["prompt_sha256"] == prompt_sha256("cloud.skeleton", "skeleton-v1")


def test_generate_skeleton_repairs_invalid_proposal_then_succeeds():
    invalid = proposal_payload()
    invalid["edges"][1]["target_node_key"] = "missing"
    service, back, _ = service_with([invalid, proposal_payload()])

    skeleton, metrics = service.generate_skeleton(
        MESSAGES, request=REQUEST, rag_context=RAG, max_retries=3
    )

    assert skeleton is not None
    assert back.calls == 2
    assert metrics["regeneration_attempts"] == 2
    assert metrics["total_tokens_consumed"] == 200


def test_generate_skeleton_repairs_malformed_json_without_escalating_tier():
    service, back, cloud = service_with(['{"title": "truncado', proposal_payload()])

    skeleton, metrics = service.generate_skeleton(
        MESSAGES, request=REQUEST, rag_context=RAG, max_retries=2
    )

    assert [node.node_id for node in skeleton.nodes] == ["node_01", "node_02", "node_03"]
    assert back.calls == 2
    assert cloud.calls == 0
    assert metrics["tier_used"] == "BACK"
    assert metrics["regeneration_attempts"] == 2
    assert metrics["total_tokens_consumed"] == 200
    assert metrics["failed_attempts"][0]["errors"] == ["JSON malformado de prueba."]


def test_generate_skeleton_exhaustion_surfaces_typed_error():
    invalid = proposal_payload()
    invalid["edges"].append(
        {"source_node_key": "n1", "target_node_key": "missing", "edge_type": "PREREQUISITE"}
    )
    service, back, _ = service_with([invalid])

    with pytest.raises(SkeletonGenerationExhaustedError):
        service.generate_skeleton(MESSAGES, request=REQUEST, rag_context=RAG, max_retries=2)
    assert back.calls == 2


def test_generate_skeleton_surfaces_normalization_errors_as_repairs():
    request = {key: value for key, value in REQUEST.items() if key != "bloom_target"}
    service, back, _ = service_with([proposal_payload()])

    with pytest.raises(SkeletonGenerationExhaustedError):
        service.generate_skeleton(MESSAGES, request=request, rag_context=RAG, max_retries=2)
    assert back.calls == 2


def test_generate_skeleton_requires_request_and_rag():
    service, _, _ = service_with([proposal_payload()])
    with pytest.raises(ValueError):
        service.generate_skeleton(MESSAGES)


def test_generate_skeleton_does_not_trust_model_supplied_plan_id():
    payload = proposal_payload()
    payload["plan_id"] = "00000000-0000-0000-0000-000000000000"
    service, _, _ = service_with([payload])

    skeleton, _ = service.generate_skeleton(
        MESSAGES, request=REQUEST, rag_context=RAG, max_retries=1
    )
    assert skeleton.plan_id != "00000000-0000-0000-0000-000000000000"
