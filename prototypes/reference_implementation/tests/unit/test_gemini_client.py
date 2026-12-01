"""
Pruebas del adaptador nativo de Gemini: forma de la petición, conversión de roles, modo JSON,
parseo de la respuesta y métricas de tokens/costo.

El transporte HTTP se sustituye con ``httpx.MockTransport``; nunca se realiza una llamada real.
"""

import json

import httpx
import pytest

from src.cloud_generation_service.llm.client_factory import build_text_client
from src.cloud_generation_service.llm.gemini_client import GeminiClient
from src.cloud_generation_service.llm.model_catalog import ModelDescriptor, ProviderKind
from src.cloud_generation_service.llm.openai_compatible_client import OpenAICompatibleClient


def _descriptor(provider: ProviderKind, model: str = "gemini-2.0-flash") -> ModelDescriptor:
    return ModelDescriptor(
        model_id=f"{provider.value}:{model}",
        provider=provider,
        model=model,
        base_url="https://generativelanguage.googleapis.com/v1beta",
        api_key="clave-de-prueba",
        display_name=provider.value.capitalize(),
        input_cost_per_million_usd=0.1,
        output_cost_per_million_usd=0.4,
        supports_reasoning_tokens=provider is ProviderKind.GEMINI,
        supports_cache_metrics=True,
    )


def _client(handler, *, max_tokens=4096) -> GeminiClient:
    transport = httpx.MockTransport(handler)
    return GeminiClient(
        _descriptor(ProviderKind.GEMINI),
        max_tokens=max_tokens,
        http_client=httpx.Client(transport=transport),
    )


def test_request_uses_native_endpoint_and_maps_roles():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["headers"] = dict(request.headers)
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "razonamiento interno", "thought": True},
                                {"text": '{"ok": true}'},
                            ]
                        },
                        "finishReason": "STOP",
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 100,
                    "candidatesTokenCount": 40,
                    "thoughtsTokenCount": 25,
                    "totalTokenCount": 165,
                    "cachedContentTokenCount": 80,
                },
            },
        )

    client = _client(handler)
    payload, metrics = client.invoke_structured_generation(
        [
            {"role": "system", "content": "sos un diseñador instruccional"},
            {"role": "system", "content": "respondé solo JSON"},
            {"role": "user", "content": "primer turno"},
            {"role": "user", "content": "segundo turno"},
            {"role": "assistant", "content": "respuesta previa"},
        ]
    )

    assert captured["url"].endswith("/v1beta/models/gemini-2.0-flash:generateContent")
    assert captured["headers"]["x-goog-api-key"] == "clave-de-prueba"
    assert "clave-de-prueba" not in captured["url"]
    assert captured["body"]["systemInstruction"] == {
        "parts": [{"text": "sos un diseñador instruccional\n\nrespondé solo JSON"}]
    }
    assert captured["body"]["contents"] == [
        {"role": "user", "parts": [{"text": "primer turno"}, {"text": "segundo turno"}]},
        {"role": "model", "parts": [{"text": "respuesta previa"}]},
    ]
    assert captured["body"]["generationConfig"] == {
        "responseMimeType": "application/json",
        "temperature": client.temperature,
        "maxOutputTokens": 4096,
    }

    assert payload == {"ok": True}
    assert metrics["provider"] == "gemini"
    assert metrics["model"] == "gemini-2.0-flash"
    assert metrics["prompt_tokens"] == 100
    # totalTokenCount = 100 + 40 + 25: los candidatos excluyen el razonamiento, que se factura como salida.
    assert metrics["completion_tokens"] == 65
    assert metrics["reasoning_tokens"] == 25
    assert metrics["text_completion_tokens"] == 40
    assert metrics["total_tokens"] == 165
    assert metrics["prompt_tokens"] + metrics["completion_tokens"] == metrics["total_tokens"]
    assert metrics["cache_hit_tokens"] == 80
    assert metrics["cache_miss_tokens"] == 20
    assert metrics["estimated_cost_usd"] == 0.000036
    assert metrics["finish_reason"] == "STOP"


def test_request_omits_system_instruction_and_max_tokens_when_absent():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": '{"ok": true}'}]}, "finishReason": "STOP"}
                ]
            },
        )

    client = _client(handler, max_tokens=None)
    client.invoke_structured_generation([{"role": "user", "content": "hola"}])

    assert "systemInstruction" not in captured["body"]
    assert "maxOutputTokens" not in captured["body"]["generationConfig"]


def test_empty_candidate_raises_with_provider_and_finish_reason():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": []}, "finishReason": "MAX_TOKENS"}]},
        )

    client = _client(handler)

    with pytest.raises(ValueError) as error:
        client.invoke_structured_generation([{"role": "user", "content": "hola"}])

    assert str(error.value) == "Gemini retornó una respuesta vacía (finishReason=MAX_TOKENS)."


def test_unsupported_role_and_missing_user_message_are_rejected():
    def handler(request: httpx.Request) -> httpx.Response:  # pragma: no cover - no se invoca
        raise AssertionError("no debería realizar una petición")

    client = _client(handler)

    with pytest.raises(ValueError) as error:
        client.invoke_structured_generation([{"role": "tool", "content": "x"}])
    assert str(error.value) == "Rol de mensaje no soportado para Gemini: tool"

    with pytest.raises(ValueError) as error:
        client.invoke_structured_generation([{"role": "system", "content": "solo sistema"}])
    assert str(error.value) == "Gemini requiere al menos un mensaje de usuario."


def test_client_factory_selects_adapter_by_provider():
    assert isinstance(build_text_client(_descriptor(ProviderKind.GEMINI)), GeminiClient)
    for provider, model in (
        (ProviderKind.DEEPSEEK, "deepseek-chat"),
        (ProviderKind.OPENAI, "gpt-4o-mini"),
        (ProviderKind.BACK, "qwen2.5:7b"),
    ):
        assert isinstance(
            build_text_client(_descriptor(provider, model)), OpenAICompatibleClient
        )
