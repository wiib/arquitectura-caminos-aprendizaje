"""
Pruebas del adaptador de imágenes de OpenAI y de su construcción (ADR-015 §3, fase M2).

Usan un cliente falso con la forma del SDK; ninguna prueba llama al proveedor (invariante 10).
"""

import base64
from types import SimpleNamespace

import httpx
import openai
import pytest

from src.cloud_generation_service.llm.client_factory import build_image_generator
from src.cloud_generation_service.llm.image_base import ImageGenerationError, ImageProviderTransientError
from src.cloud_generation_service.llm.openai_image_client import OpenAIImageGenerator

REQUEST = httpx.Request("POST", "https://api.example/v1/images/generations")
PNG = b"\x89PNG\r\n\x1a\nimagen"


def usage(text=156, image=439):
    return SimpleNamespace(
        input_tokens=text,
        output_tokens=image,
        input_tokens_details=SimpleNamespace(text_tokens=text, image_tokens=0),
        output_tokens_details=SimpleNamespace(image_tokens=image, text_tokens=0),
    )


class FakeSdk:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []
        self.images = self

    def generate(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.response


def response(data=PNG, usage_value=None):
    return SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(data).decode())], usage=usage_value)


def adapter(sdk):
    return OpenAIImageGenerator(
        sdk,
        model="gpt-image-prueba",
        size="1024x1024",
        quality="low",
        text_input_cost_per_million_usd=5.0,
        image_output_cost_per_million_usd=30.0,
    )


def status_error(cls, status, code=None):
    return cls("fallo", response=httpx.Response(status, request=REQUEST), body={"code": code} if code else None)


def test_generate_sends_the_configured_request_and_decodes_the_image():
    sdk = FakeSdk(response(usage_value=usage()))

    image = adapter(sdk).generate("una balanza")

    assert sdk.calls == [{"model": "gpt-image-prueba", "prompt": "una balanza", "n": 1, "size": "1024x1024", "quality": "low"}]
    assert image.data == PNG and image.provider == "openai" and image.model == "gpt-image-prueba"
    assert image.latency_seconds is not None


def test_cost_reproduces_a_screening_row():
    """Fila IMG001 del cribado E-17: 156 tokens de texto y 439 de imagen costaron USD 0,01395."""
    image = adapter(FakeSdk(response(usage_value=usage()))).generate("x")

    assert image.estimated_cost_usd == pytest.approx(0.01395)
    assert (image.input_tokens, image.output_tokens) == (156, 439)


def test_usage_without_details_falls_back_to_the_totals():
    plain = SimpleNamespace(input_tokens=100, output_tokens=200)

    image = adapter(FakeSdk(response(usage_value=plain))).generate("x")

    assert image.estimated_cost_usd == pytest.approx((100 * 5 + 200 * 30) / 1_000_000)


def test_missing_usage_leaves_the_cost_unknown():
    image = adapter(FakeSdk(response())).generate("x")

    assert image.estimated_cost_usd is None and image.input_tokens is None


@pytest.mark.parametrize("bad", [SimpleNamespace(data=[], usage=None), SimpleNamespace(data=[SimpleNamespace(b64_json=None)], usage=None)])
def test_a_response_without_an_image_is_an_error(bad):
    with pytest.raises(ImageGenerationError, match="sin imagen"):
        adapter(FakeSdk(bad)).generate("x")


def test_unreadable_base64_is_an_error():
    bad = SimpleNamespace(data=[SimpleNamespace(b64_json="no-es-base64!")], usage=None)

    with pytest.raises(ImageGenerationError, match="ilegible"):
        adapter(FakeSdk(bad)).generate("x")


@pytest.mark.parametrize(
    "error",
    [
        openai.APIConnectionError(request=REQUEST),
        openai.APITimeoutError(request=REQUEST),
        status_error(openai.InternalServerError, 500),
        status_error(openai.RateLimitError, 429),
    ],
)
def test_transport_and_availability_failures_are_transient(error):
    with pytest.raises(ImageProviderTransientError):
        adapter(FakeSdk(error=error)).generate("x")


def test_a_rejected_request_is_not_transient_and_keeps_the_provider_code():
    error = status_error(openai.BadRequestError, 400, "moderation_blocked")

    with pytest.raises(ImageGenerationError, match="moderation_blocked") as caught:
        adapter(FakeSdk(error=error)).generate("x")

    assert not isinstance(caught.value, ImageProviderTransientError)


def config(**overrides):
    values = dict(
        openai_image_model="gpt-image-prueba",
        openai_api_key="clave",
        openai_base_url="https://api.example/v1",
        openai_image_size="1024x1024",
        openai_image_quality="low",
        openai_image_text_input_cost_per_million_usd=5.0,
        openai_image_output_cost_per_million_usd=30.0,
    )
    return SimpleNamespace(**{**values, **overrides})


@pytest.mark.parametrize("missing", ["openai_image_model", "openai_api_key"])
def test_without_model_or_key_there_is_no_generator(missing):
    assert build_image_generator(config(**{missing: ""})) is None


def test_the_factory_applies_the_settings():
    sdk = FakeSdk(response(usage_value=usage()))

    generator = build_image_generator(config(openai_image_quality="medium"), client=sdk)
    generator.generate("x")

    assert sdk.calls[0]["quality"] == "medium" and generator.model == "gpt-image-prueba"


def test_the_real_sdk_client_does_not_retry_on_its_own():
    generator = build_image_generator(config())

    assert generator.client.max_retries == 0
