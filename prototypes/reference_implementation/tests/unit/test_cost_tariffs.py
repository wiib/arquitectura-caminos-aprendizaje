"""
Costo por llamada con tarifa de caché y franja horaria (R7 de MODEL_SELECTION_PROTOCOL.md, §7.1).

Sin llamadas reales: los clientes reciben dobles y un reloj fijo.
"""

from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from src.cloud_generation_service.llm.gemini_client import GeminiClient
from src.cloud_generation_service.llm.model_catalog import (
    DEEPSEEK_OFF_PEAK,
    ModelDescriptor,
    ProviderKind,
)
from src.cloud_generation_service.llm.openai_compatible_client import OpenAICompatibleClient
from src.cloud_generation_service.llm.pricing import (
    OFF_PEAK,
    PEAK,
    estimate_cost_usd,
    price_period,
    pricing_config,
)
from src.cloud_generation_service.validation.schema_validator import generate_with_retry_loop

# 2026-10-28 es miércoles; 2026-10-31, sábado.
WEDNESDAY_PEAK = datetime(2026, 10, 28, 2, 30, tzinfo=timezone.utc)
WEDNESDAY_OFF_PEAK = datetime(2026, 10, 28, 12, 0, tzinfo=timezone.utc)
SATURDAY_IN_WINDOW = datetime(2026, 10, 31, 2, 30, tzinfo=timezone.utc)

DEEPSEEK = ModelDescriptor(
    model_id="deepseek:deepseek-flash",
    provider=ProviderKind.DEEPSEEK,
    model="deepseek-flash",
    base_url="https://api.deepseek.com",
    api_key="clave-de-prueba",
    display_name="DeepSeek",
    input_cost_per_million_usd=0.30,
    output_cost_per_million_usd=1.20,
    supports_reasoning_tokens=True,
    supports_cache_metrics=True,
    cached_input_cost_per_million_usd=0.006,
    off_peak=DEEPSEEK_OFF_PEAK,
)
OPENAI = replace(
    DEEPSEEK,
    model_id="openai:gpt-6-luna",
    provider=ProviderKind.OPENAI,
    model="gpt-6-luna",
    display_name="OpenAI",
    input_cost_per_million_usd=0.10,
    output_cost_per_million_usd=0.50,
    cached_input_cost_per_million_usd=0.01,
    off_peak=None,
)


# ------------------------------------------------------------------ franja horaria
@pytest.mark.parametrize(
    "at, expected",
    [
        (datetime(2026, 10, 28, 1, 0, tzinfo=timezone.utc), PEAK),  # inicio de la primera ventana
        (datetime(2026, 10, 28, 3, 59, tzinfo=timezone.utc), PEAK),
        (datetime(2026, 10, 28, 4, 0, tzinfo=timezone.utc), OFF_PEAK),  # fin exclusivo
        (datetime(2026, 10, 28, 6, 0, tzinfo=timezone.utc), PEAK),
        (datetime(2026, 10, 28, 9, 59, tzinfo=timezone.utc), PEAK),
        (datetime(2026, 10, 28, 10, 0, tzinfo=timezone.utc), OFF_PEAK),
        (datetime(2026, 10, 28, 0, 59, tzinfo=timezone.utc), OFF_PEAK),
        (SATURDAY_IN_WINDOW, OFF_PEAK),  # fin de semana completo en valle
    ],
)
def test_deepseek_price_period_follows_the_utc_windows(at, expected):
    assert price_period(DEEPSEEK_OFF_PEAK, at) == expected


def test_single_tariff_providers_have_no_period():
    assert price_period(None, WEDNESDAY_PEAK) is None


# ------------------------------------------------------------------ costo
def test_cache_hits_are_billed_at_the_cached_rate_and_off_peak_halves_the_cost():
    # 211 nuevos × 0,30 + 3 072 en caché × 0,006 + 2 373 de salida × 1,20 (primera llamada del humo R5).
    peak_cost, period = estimate_cost_usd(
        DEEPSEEK, prompt_tokens=3283, cache_hit_tokens=3072, completion_tokens=2373, at=WEDNESDAY_PEAK
    )
    assert period == PEAK
    assert peak_cost == pytest.approx(0.002929, abs=1e-6)

    off_cost, period = estimate_cost_usd(
        DEEPSEEK, prompt_tokens=3283, cache_hit_tokens=3072, completion_tokens=2373, at=WEDNESDAY_OFF_PEAK
    )
    assert period == OFF_PEAK
    assert off_cost == pytest.approx(peak_cost / 2, abs=1e-6)


def test_without_a_cached_rate_the_whole_prompt_is_billed_at_the_input_rate():
    flat = replace(OPENAI, cached_input_cost_per_million_usd=None)
    cost, period = estimate_cost_usd(flat, prompt_tokens=1000, cache_hit_tokens=800, completion_tokens=0, at=WEDNESDAY_PEAK)
    assert period is None
    assert cost == pytest.approx(0.0001)


def test_cache_hits_never_exceed_the_prompt():
    cost, _ = estimate_cost_usd(OPENAI, prompt_tokens=100, cache_hit_tokens=500, completion_tokens=0, at=WEDNESDAY_PEAK)
    assert cost == pytest.approx(100 * 0.01 / 1_000_000, abs=1e-9)


def test_pricing_config_records_the_schedule_for_the_manifest():
    config = pricing_config(DEEPSEEK)
    assert config["cached_input_cost_per_million_usd"] == 0.006
    assert config["off_peak"]["peak_windows_utc"] == [[1, 4], [6, 10]]
    assert config["off_peak"]["off_peak_multiplier"] == 0.5
    assert pricing_config(OPENAI)["off_peak"] is None


# ------------------------------------------------------------------ clientes
class _FakeCompletions:
    def __init__(self, usage):
        self.usage = usage

    def create(self, **kwargs):
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok": true}'), finish_reason="stop")],
            usage=self.usage,
        )


def _openai_compatible(descriptor, usage, at):
    client = OpenAICompatibleClient(descriptor)
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=_FakeCompletions(usage)))
    client._print_messages_to_console = lambda messages: None
    client._clock = lambda: at
    return client


def test_deepseek_client_records_cost_period_and_request_time():
    usage = SimpleNamespace(
        prompt_tokens=3283, completion_tokens=2373, total_tokens=5656,
        prompt_cache_hit_tokens=3072, prompt_cache_miss_tokens=211,
    )
    _, metrics = _openai_compatible(DEEPSEEK, usage, WEDNESDAY_OFF_PEAK).invoke_structured_generation(
        [{"role": "user", "content": "x"}]
    )
    assert metrics["price_period"] == OFF_PEAK
    assert metrics["requested_at_utc"] == "2026-10-28T12:00:00+00:00"
    assert metrics["estimated_cost_usd"] == pytest.approx(0.002929 / 2, abs=1e-6)


def test_openai_client_bills_cached_tokens_and_derives_the_misses():
    usage = SimpleNamespace(
        prompt_tokens=19181, completion_tokens=7775, total_tokens=26956,
        prompt_tokens_details=SimpleNamespace(cached_tokens=3477),
    )
    _, metrics = _openai_compatible(OPENAI, usage, WEDNESDAY_PEAK).invoke_structured_generation(
        [{"role": "user", "content": "x"}]
    )
    assert metrics["cache_hit_tokens"] == 3477
    assert metrics["cache_miss_tokens"] == 15704
    assert metrics["price_period"] is None
    # Totales del camino de GPT6 Luna en el humo R5: 0,005805 sin descuento de caché, 0,005493 con él.
    assert metrics["estimated_cost_usd"] == pytest.approx(0.005493, abs=1e-6)


def test_gemini_client_bills_cached_content_at_the_cached_rate():
    gemini = replace(
        OPENAI, model_id="gemini:gemini-3.8-flash", provider=ProviderKind.GEMINI, model="gemini-3.8-flash",
        display_name="Gemini", input_cost_per_million_usd=0.75, output_cost_per_million_usd=3.75,
        cached_input_cost_per_million_usd=0.075,
    )
    data = {
        "candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}, "finishReason": "STOP"}],
        "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 100, "thoughtsTokenCount": 0,
                          "totalTokenCount": 1100, "cachedContentTokenCount": 400},
    }
    http = SimpleNamespace(post=lambda *args, **kwargs: SimpleNamespace(raise_for_status=lambda: None, json=lambda: data))
    client = GeminiClient(gemini, http_client=http)
    client._clock = lambda: WEDNESDAY_PEAK
    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "x"}])
    assert metrics["price_period"] is None
    assert metrics["estimated_cost_usd"] == pytest.approx((600 * 0.75 + 400 * 0.075 + 100 * 3.75) / 1_000_000, abs=1e-9)


def test_retry_loop_keeps_the_price_period_of_every_call():
    calls = iter([("bad", OFF_PEAK), ({"value": 1}, PEAK)])

    class _Client:
        def invoke_structured_generation(self, messages):
            payload, period = next(calls)
            return payload, {"total_tokens": 1, "estimated_cost_usd": 0.0, "price_period": period}

    def validate(payload):
        return (True, payload, []) if isinstance(payload, dict) else (False, None, ["no es un objeto"])

    _, metrics = generate_with_retry_loop(_Client(), [{"role": "user", "content": "x"}], validate, max_retries=2)
    assert metrics["price_periods"] == [OFF_PEAK, PEAK]
