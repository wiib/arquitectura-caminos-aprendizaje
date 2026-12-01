"""
Pruebas de los parámetros enviados frente a efectivos (PLAN-prompt-registry.md, fase 2; ADR-012; SM-D8).

Cubren los parámetros que el catálogo declara como ignorados por cada proveedor, la opción de no enviar
parámetros de muestreo, que un parámetro rechazado nunca se envía y que cada llamada registra lo enviado,
lo ignorado, la configuración de razonamiento y el modelo servido. No se realizan llamadas reales.
"""

import json
from dataclasses import replace
from types import SimpleNamespace

import httpx
import pytest

from src.cloud_generation_service.config import Settings, _env_bool
from src.cloud_generation_service.llm.client_factory import build_text_client
from src.cloud_generation_service.llm.gemini_client import GeminiClient
from src.cloud_generation_service.llm.model_catalog import (
    DEEPSEEK_THINKING_IGNORED_PARAMS,
    GEMINI_IGNORED_SAMPLING_PARAMS,
    REASONING_DEEPSEEK_DEFAULT,
    REASONING_NOT_DECLARED,
    REASONING_PROVIDER_DEFAULT,
    ModelCatalog,
    gemini_ignores_sampling,
)
from src.cloud_generation_service.llm.openai_compatible_client import OpenAICompatibleClient


def _catalog(gemini_model="gemini-3.8-flash", openai_model="gpt-modelo"):
    return ModelCatalog.from_settings(
        Settings(
            deepseek_api_key="clave",
            deepseek_model="deepseek-flash",
            cloud_llm_model="deepseek:deepseek-flash",
            openai_api_key="clave-openai",
            openai_model=openai_model,
            openai_input_cost_per_million_usd=1.0,
            openai_output_cost_per_million_usd=2.0,
            gemini_api_key="clave-gemini",
            gemini_model=gemini_model,
            gemini_input_cost_per_million_usd=0.1,
            gemini_output_cost_per_million_usd=0.4,
            back_llm_base_url="http://localhost:11434/v1",
            back_llm_model="qwen2.5:7b",
        )
    )


# ------------------------------------------------------------------ catálogo
def test_catalog_declares_documented_parameters_per_provider():
    catalog = _catalog()
    deepseek = catalog.resolve("deepseek:deepseek-flash")
    gemini = catalog.resolve("gemini:gemini-3.8-flash")
    openai = catalog.resolve("openai:gpt-modelo")
    back = catalog.back_descriptor()

    assert deepseek.ignored_sampling_params == DEEPSEEK_THINKING_IGNORED_PARAMS
    assert deepseek.reasoning_mode == REASONING_DEEPSEEK_DEFAULT
    assert gemini.ignored_sampling_params == GEMINI_IGNORED_SAMPLING_PARAMS
    assert gemini.reasoning_mode == REASONING_PROVIDER_DEFAULT
    # Un modelo de OpenAI sin rechazo observado queda sin declarar.
    assert openai.ignored_sampling_params == () and openai.unsupported_sampling_params == ()
    assert openai.reasoning_mode == REASONING_PROVIDER_DEFAULT
    assert back.ignored_sampling_params == () and back.reasoning_mode == REASONING_NOT_DECLARED
    assert openai.max_tokens_param == "max_completion_tokens"
    assert deepseek.max_tokens_param == back.max_tokens_param == "max_tokens"


def test_older_gemini_models_do_not_declare_ignored_sampling():
    gemini = _catalog("gemini-2.0-flash").resolve("gemini:gemini-2.0-flash")
    assert gemini.ignored_sampling_params == ()


@pytest.mark.parametrize(
    "model, ignores",
    [
        ("gemini-3.8-flash", True),
        ("gemini-3.6-pro", True),
        ("models/gemini-4-flash", True),
        ("gemini-3.5-flash", False),
        ("gemini-3.1-pro", False),
        ("gemini-2.0-flash", False),
        ("modelo-sin-version", False),
    ],
)
def test_gemini_version_rule(model, ignores):
    assert gemini_ignores_sampling(model) is ignores


@pytest.mark.parametrize("raw, expected", [(None, True), ("false", False), ("0", False), ("true", True)])
def test_send_sampling_params_env_parsing(monkeypatch, raw, expected):
    """SEND_SAMPLING_PARAMS ausente conserva el envío (comportamiento previo); `false` lo desactiva (SM-D8)."""
    if raw is None:
        monkeypatch.delenv("SEND_SAMPLING_PARAMS", raising=False)
    else:
        monkeypatch.setenv("SEND_SAMPLING_PARAMS", raw)
    assert _env_bool("SEND_SAMPLING_PARAMS", True) is expected


# ------------------------------------------------------------------ cliente compatible OpenAI
class _FakeCompletions:
    def __init__(self, served_model="deepseek-v4.1-flash-1017", fingerprint="fp_123"):
        self.kwargs = None
        self.served_model = served_model
        self.fingerprint = fingerprint

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok": true}'))],
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=15),
            model=self.served_model,
            system_fingerprint=self.fingerprint,
        )


def _openai_client(descriptor, **kwargs):
    client = OpenAICompatibleClient(descriptor, temperature=0.2, max_tokens=None, **kwargs)
    completions = _FakeCompletions()
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    client._print_messages_to_console = lambda messages: None
    return client, completions


def test_openai_client_records_sent_ignored_reasoning_and_served_model():
    client, completions = _openai_client(_catalog().resolve("deepseek:deepseek-flash"))

    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "genera"}])

    assert completions.kwargs["temperature"] == 0.2
    assert metrics["params_sent"] == {"response_format": "json_object", "temperature": 0.2}
    assert metrics["params_documented_ignored"] == ["temperature"]
    assert metrics["reasoning_mode"] == REASONING_DEEPSEEK_DEFAULT
    assert metrics["model"] == "deepseek-flash"
    assert metrics["served_model"] == "deepseek-v4.1-flash-1017"
    assert metrics["system_fingerprint"] == "fp_123"


def test_openai_client_omits_sampling_when_disabled():
    client, completions = _openai_client(
        _catalog().resolve("deepseek:deepseek-flash"), send_sampling_params=False
    )

    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "genera"}])

    assert "temperature" not in completions.kwargs
    assert completions.kwargs["response_format"] == {"type": "json_object"}
    assert metrics["params_sent"] == {"response_format": "json_object"}
    assert metrics["params_documented_ignored"] == []


def test_luna_never_receives_temperature_even_with_sampling_enabled():
    descriptor = _catalog(openai_model="gpt-6-luna").resolve("openai:gpt-6-luna")
    assert descriptor.unsupported_sampling_params == ("temperature",)

    client, completions = _openai_client(descriptor, send_sampling_params=True)
    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "genera"}])

    assert "temperature" not in completions.kwargs
    assert "temperature" not in metrics["params_sent"]


def test_unsupported_parameter_is_never_sent():
    descriptor = replace(_catalog().resolve("openai:gpt-modelo"), unsupported_sampling_params=("temperature",))
    client, completions = _openai_client(descriptor, send_sampling_params=True)

    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "genera"}])

    assert "temperature" not in completions.kwargs
    assert "temperature" not in metrics["params_sent"]


@pytest.mark.parametrize(
    "model_id, wire_name",
    [("openai:gpt-modelo", "max_completion_tokens"), ("deepseek:deepseek-flash", "max_tokens")],
)
def test_output_limit_uses_the_parameter_name_of_each_api(model_id, wire_name):
    """OpenAI rechaza `max_tokens` en sus modelos actuales (humo R5); DeepSeek lo conserva."""
    client, completions = _openai_client(_catalog().resolve(model_id), send_sampling_params=False)
    client.max_tokens = 32768

    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "genera"}])

    assert completions.kwargs[wire_name] == 32768
    other = {"max_tokens", "max_completion_tokens"} - {wire_name}
    assert not other & set(completions.kwargs)
    # El registro conserva el nombre neutral y anota el nombre que recibió la API.
    assert metrics["params_sent"] == {"response_format": "json_object", "max_tokens": 32768}
    assert metrics["max_tokens_param"] == wire_name


def test_without_output_limit_no_limit_name_is_recorded():
    client, completions = _openai_client(_catalog().resolve("openai:gpt-modelo"))

    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "genera"}])

    assert not {"max_tokens", "max_completion_tokens"} & set(completions.kwargs)
    assert metrics["max_tokens_param"] == ""


def test_missing_served_model_is_recorded_as_empty():
    client, completions = _openai_client(_catalog().resolve("deepseek:deepseek-flash"))
    completions.served_model = None
    completions.fingerprint = None

    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "genera"}])

    assert metrics["served_model"] == "" and metrics["system_fingerprint"] == ""


# ------------------------------------------------------------------ cliente Gemini
def _gemini_client(descriptor, captured, **kwargs):
    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}, "finishReason": "STOP"}],
                "modelVersion": "gemini-3.8-flash-001",
            },
        )

    return GeminiClient(
        descriptor,
        temperature=0.2,
        max_tokens=None,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        **kwargs,
    )


def test_gemini_client_records_sent_ignored_and_model_version():
    captured = {}
    client = _gemini_client(_catalog().resolve("gemini:gemini-3.8-flash"), captured)

    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "hola"}])

    assert captured["body"]["generationConfig"]["temperature"] == 0.2
    assert metrics["params_sent"] == {"response_format": "application/json", "temperature": 0.2}
    assert metrics["params_documented_ignored"] == ["temperature"]
    assert metrics["served_model"] == "gemini-3.8-flash-001"


def test_gemini_client_omits_sampling_when_disabled():
    captured = {}
    client = _gemini_client(_catalog().resolve("gemini:gemini-3.8-flash"), captured, send_sampling_params=False)

    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "hola"}])

    assert captured["body"]["generationConfig"] == {"responseMimeType": "application/json"}
    assert metrics["params_sent"] == {"response_format": "application/json"}
    assert metrics["params_documented_ignored"] == []


def test_gemini_client_records_its_output_limit_name():
    captured = {}
    client = _gemini_client(_catalog().resolve("gemini:gemini-3.8-flash"), captured, send_sampling_params=False)
    client.max_tokens = 32768

    _, metrics = client.invoke_structured_generation([{"role": "user", "content": "hola"}])

    assert captured["body"]["generationConfig"]["maxOutputTokens"] == 32768
    assert metrics["max_tokens_param"] == "maxOutputTokens"


# ------------------------------------------------------------------ fábrica
def test_factory_passes_the_sampling_flag_to_both_adapters():
    catalog = _catalog()
    openai_client = build_text_client(catalog.resolve("openai:gpt-modelo"), send_sampling_params=False)
    gemini_client = build_text_client(
        catalog.resolve("gemini:gemini-3.8-flash"),
        send_sampling_params=False,
        http_client=httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200))),
    )
    assert openai_client.send_sampling_params is False
    assert gemini_client.send_sampling_params is False
