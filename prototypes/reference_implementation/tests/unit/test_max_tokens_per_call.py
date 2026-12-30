"""
Pruebas de la cota de salida por tipo de llamada y de las respuestas cortadas (SM-D3 del protocolo de
selección de modelos, v0.4).

Cubren la cota por tipo con respaldo en la global, que llega al cliente de cada nivel, la detección de
cierres por cota en ambos adaptadores y su conteo en el bucle de reparación y en el análisis. No se
realizan llamadas reales.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_model_selection as analysis  # noqa: E402

from src.cloud_generation_service.config import Settings, settings  # noqa: E402
from src.cloud_generation_service.llm.base import MalformedStructuredResponseError, is_truncated  # noqa: E402
from src.cloud_generation_service.llm.gemini_client import GeminiClient  # noqa: E402
from src.cloud_generation_service.llm.model_catalog import ModelDescriptor, ProviderKind  # noqa: E402
from src.cloud_generation_service.llm.openai_compatible_client import OpenAICompatibleClient  # noqa: E402
from src.cloud_generation_service.llm.tiered_generation import TieredGenerationService  # noqa: E402
from src.cloud_generation_service.validation.schema_validator import generate_with_retry_loop  # noqa: E402


def _descriptor(provider=ProviderKind.DEEPSEEK, model="deepseek-flash"):
    return ModelDescriptor(
        model_id=f"{provider.value}:{model}", provider=provider, model=model, base_url="https://ejemplo",
        api_key="clave", display_name="Prueba", input_cost_per_million_usd=0.1,
        output_cost_per_million_usd=0.2, supports_reasoning_tokens=True, supports_cache_metrics=True,
    )


# ------------------------------------------------------------------ configuración
def test_call_type_limits_fall_back_to_the_global_limit():
    unset = {"llm_max_tokens_skeleton": None, "llm_max_tokens_node": None}
    assert Settings(llm_max_tokens=8000, **unset).max_tokens_for("skeleton") == 8000
    configured = Settings(llm_max_tokens=8000, llm_max_tokens_skeleton=32768, llm_max_tokens_node=30000)
    assert configured.max_tokens_for("skeleton") == 32768
    assert configured.max_tokens_for("node") == 30000
    assert configured.max_tokens_for("video") == 8000
    assert Settings(llm_max_tokens=None, **unset).max_tokens_for("node") is None


# ------------------------------------------------------------------ cota por tipo de llamada
class _RecordingClient:
    """Doble con `max_tokens` configurable que registra la cota vigente en cada llamada."""

    def __init__(self):
        self.max_tokens = None
        self.seen = []

    def is_configured(self):
        return True

    def invoke_structured_generation(self, messages):
        self.seen.append(self.max_tokens)
        raise ConnectionError("solo se registra la cota")


def test_skeleton_and_node_calls_receive_their_own_limit(monkeypatch, sample_skeleton):
    monkeypatch.setattr(settings, "llm_max_tokens_skeleton", 32768)
    monkeypatch.setattr(settings, "llm_max_tokens_node", 30000)
    client = _RecordingClient()
    service = TieredGenerationService(back_client_factory=lambda: _RecordingClient(), cloud_client_factory=lambda m=None: client)
    request = SimpleNamespace(curriculum_metadata=None)

    with pytest.raises(Exception):
        service.generate_skeleton([{"role": "user", "content": "x"}], request=request, rag_context={}, max_retries=1)
    with pytest.raises(Exception):
        service.generate_node_artifacts(
            [{"role": "user", "content": "x"}], plan=sample_skeleton, node_id=sample_skeleton.nodes[0].node_id, max_retries=1
        )

    assert client.seen == [32768, 30000]


def test_without_call_type_limits_the_client_keeps_its_own(monkeypatch, sample_skeleton):
    monkeypatch.setattr(settings, "llm_max_tokens_skeleton", None)
    monkeypatch.setattr(settings, "llm_max_tokens_node", None)
    monkeypatch.setattr(settings, "llm_max_tokens", None)
    client = _RecordingClient()
    client.max_tokens = 1234
    service = TieredGenerationService(back_client_factory=lambda: _RecordingClient(), cloud_client_factory=lambda m=None: client)

    with pytest.raises(Exception):
        service.generate_node_artifacts(
            [{"role": "user", "content": "x"}], plan=sample_skeleton, node_id=sample_skeleton.nodes[0].node_id, max_retries=1
        )
    assert client.seen == [1234]


# ------------------------------------------------------------------ detección de respuestas cortadas
@pytest.mark.parametrize("reason, expected", [("length", True), ("MAX_TOKENS", True), ("stop", False), ("STOP", False), ("", False), (None, False)])
def test_truncation_reasons(reason, expected):
    assert is_truncated(reason) is expected


def test_openai_compatible_client_reports_a_truncated_response():
    client = OpenAICompatibleClient(_descriptor(), max_tokens=10)
    completions = SimpleNamespace(
        create=lambda **kwargs: SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"a": 1'), finish_reason="length")],
            usage=SimpleNamespace(prompt_tokens=5, completion_tokens=10, total_tokens=15),
        )
    )
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    client._print_messages_to_console = lambda messages: None

    with pytest.raises(MalformedStructuredResponseError) as error:
        client.invoke_structured_generation([{"role": "user", "content": "x"}])
    assert error.value.metrics["finish_reason"] == "length"
    assert error.value.metrics["truncated"] is True


def test_gemini_client_reports_a_truncated_response():
    def handler(request):
        return httpx.Response(200, json={
            "candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}, "finishReason": "MAX_TOKENS"}],
        })

    client = GeminiClient(
        _descriptor(ProviderKind.GEMINI, "gemini-3.8-flash"), max_tokens=10,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "x"}])
    assert metrics["truncated"] is True


def test_retry_loop_counts_truncated_attempts():
    class _Client:
        def __init__(self):
            self.calls = 0

        def invoke_structured_generation(self, messages):
            self.calls += 1
            metrics = {"total_tokens": 10, "generation_time_ms": 1, "truncated": self.calls == 1}
            if self.calls == 1:
                raise MalformedStructuredResponseError("cortado", '{"a": 1', metrics)
            return {"ok": True}, metrics

    _, metrics = generate_with_retry_loop(_Client(), [{"role": "user", "content": "x"}], lambda payload: (True, payload, []), 3)

    assert metrics["truncated_calls"] == 1
    assert metrics["failed_attempts"][0]["truncated"] is True


def test_retry_loop_keeps_the_per_call_record_of_the_accepted_call():
    """Los parámetros por llamada, los motivos de cierre y la mayor salida llegan a las métricas (R5)."""

    class _Client:
        def __init__(self):
            self.calls = 0

        def invoke_structured_generation(self, messages):
            self.calls += 1
            metrics = {
                "total_tokens": 10,
                "completion_tokens": 900 if self.calls == 1 else 400,
                "generation_time_ms": 1,
                "finish_reason": "length" if self.calls == 1 else "stop",
                "truncated": self.calls == 1,
                "params_sent": {"response_format": "json_object", "max_tokens": 32768},
                "params_documented_ignored": [],
                "reasoning_mode": "valor por defecto del proveedor",
                "served_model": "modelo-servido-001",
                "max_tokens_param": "max_completion_tokens",
            }
            if self.calls == 1:
                raise MalformedStructuredResponseError("cortado", '{"a": 1', metrics)
            return {"ok": True}, metrics

    _, metrics = generate_with_retry_loop(_Client(), [{"role": "user", "content": "x"}], lambda payload: (True, payload, []), 3)

    assert metrics["finish_reasons"] == ["length", "stop"]
    assert metrics["max_call_completion_tokens"] == 900
    assert metrics["params_sent"] == {"response_format": "json_object", "max_tokens": 32768}
    assert metrics["params_documented_ignored"] == []
    assert metrics["reasoning_mode"] == "valor por defecto del proveedor"
    assert metrics["served_model"] == "modelo-servido-001"
    assert metrics["max_tokens_param"] == "max_completion_tokens"
    assert metrics["failed_attempts"][0]["finish_reason"] == "length"
    assert metrics["failed_attempts"][0]["completion_tokens"] == 900


def test_retry_loop_without_parameter_record_adds_no_parameter_fields():
    class _Client:
        def invoke_structured_generation(self, messages):
            return {"ok": True}, {"total_tokens": 10, "generation_time_ms": 1}

    _, metrics = generate_with_retry_loop(_Client(), [{"role": "user", "content": "x"}], lambda payload: (True, payload, []), 3)

    assert "params_sent" not in metrics
    assert metrics["finish_reasons"] == [""]
    assert metrics["max_call_completion_tokens"] == 0


# ------------------------------------------------------------------ análisis
def test_analysis_counts_truncations_in_valid_and_failed_paths():
    valid = {
        "config": {"model": "m", "objective_id": "o", "run_index": 1},
        "skeleton": {"metrics": {"truncated_calls": 1}},
        "skeleton_first": {"ok": True, "materialization": {"per_node": [
            {"metrics": {"truncated_calls": 2}}, {"metrics": {"truncated_calls": 0}},
        ]}},
        "comparison": {"available": True, "skeleton_first": {"path_first_pass": False}},
    }
    failed = {
        "config": {"model": "m", "objective_id": "o", "run_index": 2},
        "skeleton": {"ok": False, "failed_attempts": [{"attempt": 1, "truncated": True}, {"attempt": 2, "truncated": False}]},
        "skeleton_first": {"ok": False},
    }

    assert analysis.truncated_calls(valid) == 3
    assert analysis.truncated_calls(failed) == 1
    summary = analysis.summarize([analysis.path_metrics(valid), analysis.path_metrics(failed)], baseline="m", iterations=50)
    assert summary["descriptive"]["m"]["truncated_calls"] == 4
    assert summary["descriptive"]["m"]["paths_with_truncation"] == 2
    assert "Respuestas cortadas" in analysis.render_markdown(summary)
