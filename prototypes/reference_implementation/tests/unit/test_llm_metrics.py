"""
Pruebas de las métricas de generación: tokens de entrada/salida, costo, caché de prefijos y
cota opcional de tokens de salida.

El cliente se prueba con un doble de la API compatible OpenAI; nunca se realiza una llamada real.
"""

from types import SimpleNamespace

import pytest

from src.cloud_generation_service.llm.model_catalog import ModelDescriptor, ProviderKind
from src.cloud_generation_service.llm.openai_compatible_client import OpenAICompatibleClient
from src.cloud_generation_service.validation.schema_validator import (
    ArtifactRegenerationExhaustedError,
    generate_with_retry_loop,
)


DEEPSEEK_DESCRIPTOR = ModelDescriptor(
    model_id="deepseek:deepseek-chat",
    provider=ProviderKind.DEEPSEEK,
    model="deepseek-chat",
    base_url="https://api.deepseek.com",
    api_key="clave-de-prueba",
    display_name="DeepSeek",
    input_cost_per_million_usd=0.14,
    output_cost_per_million_usd=0.28,
    supports_reasoning_tokens=True,
    supports_cache_metrics=True,
)


class _FakeCompletions:
    def __init__(self, usage, content='{"ok": true}'):
        self.usage = usage
        self.content = content
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))],
            usage=self.usage,
        )


def _client_with(usage, *, max_tokens=None):
    client = OpenAICompatibleClient(DEEPSEEK_DESCRIPTOR, max_tokens=max_tokens)
    completions = _FakeCompletions(usage)
    client._client = SimpleNamespace(
        chat=SimpleNamespace(completions=completions)
    )
    client._print_messages_to_console = lambda messages: None
    return client, completions


def test_client_reports_prompt_completion_cost_and_cache_tokens():
    usage = SimpleNamespace(
        prompt_tokens=100,
        completion_tokens=20,
        total_tokens=120,
        completion_tokens_details=SimpleNamespace(reasoning_tokens=12),
        prompt_cache_hit_tokens=80,
        prompt_cache_miss_tokens=20,
    )
    client, _ = _client_with(usage)

    payload, metrics = client.invoke_structured_generation(
        [{"role": "user", "content": "genera"}]
    )

    assert payload == {"ok": True}
    assert metrics["provider"] == "deepseek"
    assert metrics["model"] == "deepseek-chat"
    assert metrics["prompt_tokens"] == 100
    assert metrics["completion_tokens"] == 20
    assert metrics["reasoning_tokens"] == 12
    assert metrics["text_completion_tokens"] == 8
    assert metrics["total_tokens"] == 120
    assert metrics["cache_hit_tokens"] == 80
    assert metrics["cache_miss_tokens"] == 20
    assert metrics["estimated_cost_usd"] == 0.00002  # el cliente redondea a 6 decimales


def test_client_reads_openai_cached_tokens_detail_as_fallback():
    usage = SimpleNamespace(
        prompt_tokens=50,
        completion_tokens=10,
        total_tokens=60,
        prompt_tokens_details=SimpleNamespace(cached_tokens=32),
    )
    client, _ = _client_with(usage)

    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "x"}])

    assert metrics["cache_hit_tokens"] == 32
    # OpenAI no informa los tokens nuevos: son la entrada menos los aciertos (R7).
    assert metrics["cache_miss_tokens"] == 18


def test_client_sends_max_tokens_only_when_configured():
    usage = SimpleNamespace(prompt_tokens=1, completion_tokens=1, total_tokens=2)
    client, completions = _client_with(usage, max_tokens=256)
    client.invoke_structured_generation([{"role": "user", "content": "x"}])
    assert completions.kwargs["max_tokens"] == 256

    client, completions = _client_with(usage, max_tokens=None)
    client.invoke_structured_generation([{"role": "user", "content": "x"}])
    assert "max_tokens" not in completions.kwargs


def test_retry_loop_accumulates_tokens_cost_and_cache_across_repairs():
    class FakeClient:
        def __init__(self):
            self.calls = 0

        def invoke_structured_generation(self, messages):
            self.calls += 1
            if self.calls == 1:
                return {"value": 0}, {
                    "model": "fake",
                    "prompt_tokens": 30,
                    "completion_tokens": 5,
                    "reasoning_tokens": 3,
                    "text_completion_tokens": 2,
                    "total_tokens": 35,
                    "generation_time_ms": 10,
                    "estimated_cost_usd": 0.00001,
                    "cache_hit_tokens": 20,
                    "cache_miss_tokens": 10,
                }
            return {"value": 1}, {
                "model": "fake",
                "prompt_tokens": 40,
                "completion_tokens": 7,
                "reasoning_tokens": 4,
                "text_completion_tokens": 3,
                "total_tokens": 47,
                "generation_time_ms": 15,
                "estimated_cost_usd": 0.00002,
                "cache_hit_tokens": 25,
                "cache_miss_tokens": 15,
            }

    def validate(payload):
        if payload.get("value") == 1:
            return True, payload, []
        return False, None, ["valor inválido"]

    result, metrics = generate_with_retry_loop(
        FakeClient(),
        [{"role": "user", "content": "genera"}],
        validate,
        max_retries=3,
    )

    assert result == {"value": 1}
    assert metrics["regeneration_attempts"] == 2
    assert metrics["total_tokens_consumed"] == 82
    assert metrics["prompt_tokens"] == 70
    assert metrics["completion_tokens"] == 12
    assert metrics["reasoning_tokens"] == 7
    assert metrics["text_completion_tokens"] == 5
    assert metrics["total_generation_time_ms"] == 25
    assert metrics["estimated_cost_usd"] == 0.00003
    assert metrics["cache_hit_tokens"] == 45
    assert metrics["cache_miss_tokens"] == 25
    assert metrics["failed_attempts"] == [
        {
            "attempt": 1,
            "errors": ["valor inválido"],
            "total_tokens": 35,
            "generation_time_ms": 10,
            "completion_tokens": 5,
            "finish_reason": "",
            "truncated": False,
        }
    ]
    assert metrics["truncated_calls"] == 0


def test_retry_loop_exposes_failed_attempts_on_exhaustion():
    class AlwaysInvalidClient:
        def __init__(self):
            self.calls = 0

        def invoke_structured_generation(self, messages):
            self.calls += 1
            return {"value": 0}, {
                "model": "fake",
                "total_tokens": 10,
                "generation_time_ms": 5,
            }

    def validate(payload):
        return False, None, [f"error {payload['value']}"]

    with pytest.raises(ArtifactRegenerationExhaustedError) as err:
        generate_with_retry_loop(
            AlwaysInvalidClient(),
            [{"role": "user", "content": "genera"}],
            validate,
            max_retries=2,
        )

    assert [item["attempt"] for item in err.value.failed_attempts] == [1, 2]
    assert err.value.failed_attempts[0]["errors"] == ["error 0"]
    assert err.value.failed_attempts[0]["total_tokens"] == 10
