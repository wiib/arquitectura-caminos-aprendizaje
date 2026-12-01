"""
Pruebas del registro de uso de un brazo fallido en el arnés de evaluación (adenda B, §12.6).

Sin llamadas reales: el generador del servicio corre con clientes falsos envueltos en ``RecordingTextClient``.
Cubren un brazo one-shot fallido, un esqueleto fallido, un nodo fallido con materialización parcial, ambos brazos
fallidos, la transparencia del envoltorio y que un ``results.json`` exitoso no cambia.
"""

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import manual_skeleton_first_eval as harness  # noqa: E402
from src.cloud_generation_service.llm.base import MalformedStructuredResponseError  # noqa: E402
from src.cloud_generation_service.llm.openai_compatible_client import UnavailableTextClient  # noqa: E402
from src.cloud_generation_service.llm.tiered_generation import TieredGenerationService  # noqa: E402
from src.cloud_generation_service.validation.node_validator import NodeGenerationExhaustedError  # noqa: E402
from src.cloud_generation_service.validation.skeleton_validator import (  # noqa: E402
    SkeletonGenerationExhaustedError,
)
from src.shared.tiering import AllTiersFailedError  # noqa: E402
from test_node_generation import _with_blocks, node_two_payload  # noqa: E402
from test_skeleton_generation import RAG, REQUEST, proposal_payload  # noqa: E402

REPLICA_RESULTS = (
    ROOT.parents[1] / "data" / "results" / "ab_luna_2026-11-12_corrida2" / "science-cells-8no" / "run_1"
    / "results.json"
)


def _metrics(prompt, completion, *, cache_hit=0, cost=None):
    return {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": prompt + completion,
        "reasoning_tokens": 0,
        "cache_hit_tokens": cache_hit,
        "cache_miss_tokens": prompt - cache_hit,
        "estimated_cost_usd": cost if cost is not None else round((prompt * 0.1 + completion * 0.5) / 1e6, 6),
        "generation_time_ms": 10,
        "model": "fake-model",
    }


class ScriptedClient:
    """Cliente falso: cada llamada consume la siguiente entrada (carga, métricas) o lanza la excepción dada."""

    def __init__(self, script):
        self.script = list(script)
        self.calls = 0
        self.temperature = None
        self.max_tokens = None

    def is_configured(self):
        return True

    def invoke_structured_generation(self, messages):
        step = self.script[min(self.calls, len(self.script) - 1)]
        self.calls += 1
        if isinstance(step, Exception):
            raise step
        payload, metrics = step
        if isinstance(payload, str):
            raise MalformedStructuredResponseError("JSON malformado de prueba.", payload, metrics)
        return copy.deepcopy(payload), dict(metrics)


def _service(client, ledger):
    return TieredGenerationService(
        back_client_factory=lambda: UnavailableTextClient(),
        cloud_client_factory=lambda model=None: harness.RecordingTextClient(client, ledger),
    )


MESSAGES = [{"role": "user", "content": "Genera."}]


def test_failed_one_shot_arm_records_every_attempt():
    ledger = harness.UsageLedger()
    client = ScriptedClient([({}, _metrics(1000, 300)), ({}, _metrics(1200, 280)), ({}, _metrics(1400, 260))])
    service = _service(client, ledger)
    ledger.arm = "one_shot"

    with pytest.raises(AllTiersFailedError):
        service.generate_bundle(MESSAGES, max_retries=3)

    results = {"skeleton_first": {"ok": True}, "baseline": {"ok": False, "error": "AllTiersFailedError: ..."}}
    harness.attach_failed_arm_usage(results, ledger)

    usage = results["baseline"]["failed_arm_usage"]
    assert usage["calls"] == 3 == client.calls
    assert (usage["prompt_tokens"], usage["completion_tokens"]) == (3600, 840)
    assert usage["estimated_cost_usd"] == round(sum((p * 0.1 + c * 0.5) / 1e6 for p, c in
                                                    ((1000, 300), (1200, 280), (1400, 260))), 6)
    assert usage["call_errors"] == []
    assert "failed_arm_usage" not in results["skeleton_first"]


def test_failed_skeleton_records_the_skeleton_attempts_including_malformed_ones():
    ledger = harness.UsageLedger()
    client = ScriptedClient([("no es JSON", _metrics(500, 50)), ({}, _metrics(600, 60))])
    service = _service(client, ledger)
    ledger.arm = "skeleton_first"

    with pytest.raises(SkeletonGenerationExhaustedError):
        service.generate_skeleton(MESSAGES, request=REQUEST, rag_context=RAG, max_retries=2)

    results = {"skeleton": {"ok": False, "error": "SkeletonGenerationExhaustedError: ..."},
               "skeleton_first": {"ok": False}, "baseline": {"ok": True}}
    harness.attach_failed_arm_usage(results, ledger)

    usage = results["skeleton_first"]["failed_arm_usage"]
    assert usage["calls"] == 2
    assert (usage["prompt_tokens"], usage["completion_tokens"]) == (1100, 110)
    assert usage["malformed_responses"] == 1
    assert usage["call_errors"] == []


def test_failed_node_counts_the_skeleton_the_completed_node_and_every_failed_attempt(sample_skeleton):
    ledger = harness.UsageLedger()
    client = ScriptedClient(
        [
            (proposal_payload(), _metrics(800, 200)),  # esqueleto válido
            (_with_blocks(node_two_payload()), _metrics(900, 400)),  # nodo 2 válido (node-v5 pide bloques)
            ({}, _metrics(950, 100)),  # nodo 3: tres intentos inválidos
            ({}, _metrics(1000, 100)),
            ({}, _metrics(1050, 100)),
        ]
    )
    service = _service(client, ledger)
    ledger.arm = "skeleton_first"

    _, skeleton_metrics = service.generate_skeleton(MESSAGES, request=REQUEST, rag_context=RAG, max_retries=2)
    _, node_metrics = service.generate_node_artifacts(
        MESSAGES, plan=sample_skeleton, node_id="node_02", max_retries=3
    )
    with pytest.raises(NodeGenerationExhaustedError):
        service.generate_node_artifacts(MESSAGES, plan=sample_skeleton, node_id="node_03", max_retries=3)

    results = {"skeleton_first": {"ok": False, "materialization": {"ok": False}}, "baseline": {"ok": True}}
    harness.attach_failed_arm_usage(results, ledger)

    usage = results["skeleton_first"]["failed_arm_usage"]
    assert usage["calls"] == 5
    assert usage["prompt_tokens"] == 800 + 900 + 950 + 1000 + 1050
    assert usage["completion_tokens"] == 200 + 400 + 300
    # Las métricas que devuelve el servicio solo cubren las llamadas que terminaron bien.
    assert skeleton_metrics["prompt_tokens"] + node_metrics["prompt_tokens"] == 1700


def test_both_failed_arms_keep_their_own_calls():
    ledger = harness.UsageLedger()
    client = ScriptedClient([({}, _metrics(100, 10))])
    service = _service(client, ledger)

    ledger.arm = "skeleton_first"
    with pytest.raises(SkeletonGenerationExhaustedError):
        service.generate_skeleton(MESSAGES, request=REQUEST, rag_context=RAG, max_retries=2)
    ledger.arm = "one_shot"
    with pytest.raises(AllTiersFailedError):
        service.generate_bundle(MESSAGES, max_retries=3)

    results = {"skeleton_first": {"ok": False}, "baseline": {"ok": False}}
    harness.attach_failed_arm_usage(results, ledger)

    assert results["skeleton_first"]["failed_arm_usage"]["calls"] == 2
    assert results["baseline"]["failed_arm_usage"]["calls"] == 3
    assert results["baseline"]["failed_arm_usage"]["prompt_tokens"] == 300


def test_transport_error_is_recorded_with_its_message():
    ledger = harness.UsageLedger()
    error = RuntimeError("Error code: 429 - límite de tasa")
    service = _service(ScriptedClient([error]), ledger)
    ledger.arm = "one_shot"

    with pytest.raises(AllTiersFailedError):
        service.generate_bundle(MESSAGES, max_retries=3)

    usage = ledger.usage("one_shot")
    assert usage["calls"] == 1 and usage["prompt_tokens"] == 0
    assert usage["call_errors"] == ["RuntimeError: Error code: 429 - límite de tasa"]


def test_recording_client_is_transparent():
    ledger = harness.UsageLedger()
    payload, metrics = {"a": 1}, _metrics(10, 5)
    inner = ScriptedClient([(payload, metrics)])
    client = harness.RecordingTextClient(inner, ledger)

    client.temperature = 0.7
    client.max_tokens = 123

    assert (inner.temperature, inner.max_tokens) == (0.7, 123)
    assert client.is_configured() is True
    assert client.invoke_structured_generation(MESSAGES) == (payload, metrics)
    assert len(ledger.calls) == 1


def test_build_generator_wraps_clients_only_with_a_ledger(monkeypatch):
    inner = ScriptedClient([({}, _metrics(1, 1))])
    monkeypatch.setattr(harness, "build_text_client", lambda descriptor: inner)

    plain = harness._build_generator()._cloud_factory(None)
    recorded = harness._build_generator(ledger=harness.UsageLedger())._cloud_factory(None)

    assert plain is inner
    assert isinstance(recorded, harness.RecordingTextClient)


@pytest.mark.parametrize("skipped", [True, False])
def test_successful_or_skipped_arms_are_left_untouched(skipped):
    ledger = harness.UsageLedger()
    ledger.arm = "one_shot"
    ledger.record(_metrics(10, 5))
    results = {
        "skeleton_first": {"ok": True, "materialization": {"ok": True}},
        "baseline": {"ok": None, "skipped": True} if skipped else {"ok": True, "metrics": {}},
    }
    before = json.dumps(results, sort_keys=False)

    harness.attach_failed_arm_usage(results, ledger)

    assert json.dumps(results, sort_keys=False) == before


@pytest.mark.skipif(not REPLICA_RESULTS.is_file(), reason="datos de la réplica no disponibles")
def test_successful_replica_results_are_byte_for_byte_unchanged():
    text = REPLICA_RESULTS.read_text(encoding="utf-8")
    results = json.loads(text)
    ledger = harness.UsageLedger()
    for arm in ("skeleton_first", "one_shot"):
        ledger.arm = arm
        ledger.record(_metrics(100, 10))

    harness.attach_failed_arm_usage(results, ledger)

    # El arnés escribe results.json con json.dumps(..., ensure_ascii=False, indent=2).
    assert json.dumps(results, ensure_ascii=False, indent=2) == text
