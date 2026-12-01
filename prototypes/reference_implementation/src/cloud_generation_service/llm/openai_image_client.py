"""
Adaptador de imágenes para la API de OpenAI (ADR-015 §3, fase M2).

Traduce el prompt `image-v1` a `POST /v1/images/generations`. Los modelos GPT Image siempre devuelven la imagen
en base64 y cobran por tokens, así que el costo se estima con el `usage` de la respuesta y las tarifas de la
configuración. El cliente no reintenta por su cuenta: cada llamada cuesta y cada reintento debe quedar a la vista
de quien lo decide (el docente con «Generar otra», o el arnés de evaluación).
"""

import base64
import binascii
import time
from typing import Any, Optional, Tuple

from openai import APIConnectionError, InternalServerError, OpenAIError, RateLimitError

from .image_base import GeneratedImage, ImageGenerationError, ImageProviderTransientError

PROVIDER = "openai"
_TRANSIENT_ERRORS = (APIConnectionError, InternalServerError, RateLimitError)


def _usage_tokens(usage: Any) -> Tuple[Optional[int], Optional[int]]:
    """Tokens de texto de entrada y de imagen de salida; sin desglose, se usan los totales."""
    if usage is None:
        return None, None
    input_details = getattr(usage, "input_tokens_details", None)
    output_details = getattr(usage, "output_tokens_details", None)
    text_tokens = getattr(input_details, "text_tokens", None)
    image_tokens = getattr(output_details, "image_tokens", None)
    return (
        getattr(usage, "input_tokens", None) if text_tokens is None else text_tokens,
        getattr(usage, "output_tokens", None) if image_tokens is None else image_tokens,
    )


class OpenAIImageGenerator:
    """Implementa `ImageGenerator` sobre un cliente del SDK inyectado."""

    def __init__(
        self,
        client: Any,
        *,
        model: str,
        size: str,
        quality: str,
        text_input_cost_per_million_usd: float,
        image_output_cost_per_million_usd: float,
    ):
        self.client = client
        self.model = model
        self.size = size
        self.quality = quality
        self.text_input_cost_per_million_usd = text_input_cost_per_million_usd
        self.image_output_cost_per_million_usd = image_output_cost_per_million_usd

    def _estimate_cost(self, input_tokens: Optional[int], output_tokens: Optional[int]) -> Optional[float]:
        if input_tokens is None or output_tokens is None:
            return None
        cost = (
            input_tokens * self.text_input_cost_per_million_usd
            + output_tokens * self.image_output_cost_per_million_usd
        ) / 1_000_000
        return round(cost, 6)

    def generate(self, prompt: str) -> GeneratedImage:
        started = time.perf_counter()
        try:
            response = self.client.images.generate(
                model=self.model, prompt=prompt, n=1, size=self.size, quality=self.quality
            )
        except _TRANSIENT_ERRORS as exc:
            raise ImageProviderTransientError(f"El proveedor no respondió ({type(exc).__name__}).") from exc
        except OpenAIError as exc:
            code = getattr(exc, "code", None) or type(exc).__name__
            raise ImageGenerationError(f"El proveedor rechazó la solicitud ({code}).") from exc
        latency = time.perf_counter() - started

        items = getattr(response, "data", None) or []
        encoded = getattr(items[0], "b64_json", None) if items else None
        if not encoded:
            raise ImageGenerationError("El proveedor respondió sin imagen.")
        try:
            data = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ImageGenerationError("El proveedor devolvió una imagen ilegible.") from exc

        input_tokens, output_tokens = _usage_tokens(getattr(response, "usage", None))
        return GeneratedImage(
            data=data,
            provider=PROVIDER,
            model=self.model,
            estimated_cost_usd=self._estimate_cost(input_tokens, output_tokens),
            latency_seconds=round(latency, 3),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )


__all__ = ["OpenAIImageGenerator", "PROVIDER"]
