"""
Pruebas de la reparación de respuestas vacías o con JSON malformado (hallazgo F3 de
`PROMPT_ENGINEERING_REVIEW_2026-10-23.md`).

Los clientes convierten esas respuestas en `MalformedStructuredResponseError` con las métricas de la
llamada, y el bucle de reparación las trata como un intento fallido más en lugar de abortar. Se usan
dobles de los proveedores; nunca se realiza una llamada real.
"""

from types import SimpleNamespace

import httpx
import pytest

from src.cloud_generation_service.llm.base import (
    MalformedStructuredResponseError,
    parse_structured_content,
)
from src.cloud_generation_service.llm.gemini_client import GeminiClient
from src.cloud_generation_service.llm.model_catalog import ModelDescriptor, ProviderKind
from src.cloud_generation_service.llm.openai_compatible_client import OpenAICompatibleClient
from src.cloud_generation_service.validation.schema_validator import (
    ArtifactRegenerationExhaustedError,
    RegenerationLoopController,
    generate_with_retry_loop,
)


def _descriptor(provider: ProviderKind, model: str) -> ModelDescriptor:
    return ModelDescriptor(
        model_id=f"{provider.value}:{model}",
        provider=provider,
        model=model,
        base_url="https://proveedor.example",
        api_key="clave-de-prueba",
        display_name=provider.value.capitalize(),
        input_cost_per_million_usd=0.14,
        output_cost_per_million_usd=0.28,
        supports_reasoning_tokens=True,
        supports_cache_metrics=True,
    )


# ------------------------------------------------------------------ parseo compartido
def test_parse_returns_the_object_when_content_is_valid_json():
    assert parse_structured_content('{"ok": true}', {}, provider_label="P") == {"ok": True}


@pytest.mark.parametrize(
    "raw, expected_message, expected_raw",
    [
        (None, "P retornó una respuesta vacía.", ""),
        ("", "P retornó una respuesta vacía.", ""),
        ('{"nodes": [', "P retornó JSON malformado: Expecting value (línea 1, columna 12).", '{"nodes": ['),
        ("[1, 2]", "P retornó JSON que no es un objeto (tipo list).", "[1, 2]"),
    ],
)
def test_parse_raises_typed_error_with_raw_content_and_metrics(raw, expected_message, expected_raw):
    metrics = {"total_tokens": 7}

    with pytest.raises(MalformedStructuredResponseError) as error:
        parse_structured_content(raw, metrics, provider_label="P")

    assert str(error.value) == expected_message
    assert error.value.raw_content == expected_raw
    assert error.value.metrics is metrics
    # Sigue siendo un ValueError para quienes ya capturaban ese tipo.
    assert isinstance(error.value, ValueError)


# ------------------------------------------------------------------ clientes
def test_openai_compatible_client_keeps_usage_metrics_when_json_is_malformed():
    client = OpenAICompatibleClient(_descriptor(ProviderKind.DEEPSEEK, "deepseek-chat"))
    usage = SimpleNamespace(prompt_tokens=100, completion_tokens=50, total_tokens=150)
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='{"title": "truncado'))],
        usage=usage,
    )
    client._client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kwargs: response))
    )
    client._print_messages_to_console = lambda messages: None

    with pytest.raises(MalformedStructuredResponseError) as error:
        client.invoke_structured_generation([{"role": "user", "content": "x"}])

    assert error.value.raw_content == '{"title": "truncado'
    assert error.value.metrics["total_tokens"] == 150
    assert error.value.metrics["estimated_cost_usd"] == 0.000028
    assert str(error.value).startswith("Deepseek retornó JSON malformado:")


def test_gemini_client_keeps_usage_metrics_when_json_is_malformed():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": '{"title": '}]}, "finishReason": "MAX_TOKENS"}
                ],
                "usageMetadata": {
                    "promptTokenCount": 20,
                    "candidatesTokenCount": 30,
                    "totalTokenCount": 50,
                },
            },
        )

    client = GeminiClient(
        _descriptor(ProviderKind.GEMINI, "gemini-2.0-flash"),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(MalformedStructuredResponseError) as error:
        client.invoke_structured_generation([{"role": "user", "content": "hola"}])

    assert error.value.raw_content == '{"title": '
    assert error.value.metrics["total_tokens"] == 50
    assert error.value.metrics["finish_reason"] == "MAX_TOKENS"


# ------------------------------------------------------------------ bucle de reparación
class ScriptedClient:
    """Devuelve, en orden, payloads válidos o lanza los errores de formato programados."""

    def __init__(self, steps):
        self.steps = list(steps)
        self.received = []

    def is_configured(self):
        return True

    def invoke_structured_generation(self, messages):
        self.received.append(list(messages))
        step = self.steps[len(self.received) - 1]
        metrics = {"total_tokens": 10, "generation_time_ms": 4, "estimated_cost_usd": 0.00001, "model": "fake"}
        if isinstance(step, str):
            # Un texto programado simula lo que el proveedor devolvió literalmente.
            parse_structured_content(step, metrics, provider_label="Fake")
        return step, metrics


def _accept_value_one(payload):
    if payload.get("value") == 1:
        return True, payload, []
    return False, None, ["valor inválido"]


def test_retry_loop_repairs_empty_and_malformed_responses_instead_of_aborting():
    client = ScriptedClient(["", '{"value": ', {"value": 1}])

    result, metrics = generate_with_retry_loop(
        client, [{"role": "user", "content": "genera"}], _accept_value_one, max_retries=3
    )

    assert result == {"value": 1}
    assert metrics["regeneration_attempts"] == 3
    # Los tokens de los intentos fallidos también se contabilizan.
    assert metrics["total_tokens_consumed"] == 30
    assert metrics["estimated_cost_usd"] == 0.00003
    assert [item["errors"] for item in metrics["failed_attempts"]] == [
        ["Fake retornó una respuesta vacía."],
        ["Fake retornó JSON malformado: Expecting value (línea 1, columna 11)."],
    ]

    # Tras la respuesta vacía no se reenvía un mensaje de asistente sin contenido.
    second_call = client.received[1]
    assert [m["role"] for m in second_call] == ["user", "user"]
    assert "no pudo interpretarse como un objeto JSON" in second_call[-1]["content"]
    # Tras el JSON malformado se reenvía el texto crudo para que el modelo lo corrija.
    third_call = client.received[2]
    assert third_call[-2] == {"role": "assistant", "content": '{"value": '}
    assert "Fake retornó JSON malformado" in third_call[-1]["content"]


def test_retry_loop_exhaustion_on_malformed_responses_exposes_failed_attempts():
    client = ScriptedClient(["no es json", "tampoco"])

    with pytest.raises(ArtifactRegenerationExhaustedError) as error:
        generate_with_retry_loop(
            client, [{"role": "user", "content": "genera"}], _accept_value_one, max_retries=2
        )

    assert [item["attempt"] for item in error.value.failed_attempts] == [1, 2]
    assert "JSON malformado" in str(error.value)


def test_bundle_controller_recovers_from_a_malformed_first_response(sample_math_bundle):
    client = ScriptedClient(
        ['{"bundle_id": "x", ', sample_math_bundle.model_dump(mode="json")]
    )

    bundle, metrics = RegenerationLoopController().generate_with_retry_loop(
        client, [{"role": "user", "content": "genera"}], max_retries=2
    )

    assert bundle.bundle_id == sample_math_bundle.bundle_id
    assert metrics["regeneration_attempts"] == 2
    assert metrics["validation_passed"] is True
