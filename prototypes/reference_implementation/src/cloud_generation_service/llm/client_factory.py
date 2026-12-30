"""
Selección del adaptador de generación textual según el proveedor del descriptor.

Es el único punto que conoce la diferencia entre un proveedor compatible OpenAI y Gemini; el resto
de la orquestación depende de `TextGenerationClient` (ADR-010).
"""

from typing import Any, Optional

import httpx
from openai import OpenAI

from ..config import settings
from .base import TextGenerationClient
from .gemini_client import GeminiClient
from .image_base import ImageGenerator
from .model_catalog import ModelDescriptor, ProviderKind
from .openai_compatible_client import OpenAICompatibleClient
from .openai_image_client import OpenAIImageGenerator

_IMAGE_TIMEOUT_SECONDS = 180.0


def build_text_client(
    descriptor: ModelDescriptor,
    *,
    temperature: float = settings.temperature,
    max_tokens: Optional[int] = settings.llm_max_tokens,
    http_client: Optional[httpx.Client] = None,
    send_sampling_params: bool = settings.send_sampling_params,
    timeout_seconds: Optional[float] = None,
) -> TextGenerationClient:
    """Construye el cliente del proveedor declarado por el descriptor."""
    if descriptor.provider == ProviderKind.GEMINI:
        return GeminiClient(
            descriptor,
            temperature=temperature,
            max_tokens=max_tokens,
            http_client=http_client,
            send_sampling_params=send_sampling_params,
            timeout_seconds=timeout_seconds,
        )
    return OpenAICompatibleClient(
        descriptor,
        temperature=temperature,
        max_tokens=max_tokens,
        send_sampling_params=send_sampling_params,
        timeout_seconds=timeout_seconds,
    )


def build_image_generator(config: Any = settings, client: Any = None) -> Optional[ImageGenerator]:
    """Adaptador de imágenes (ADR-015 §3); `None` si falta el modelo o la clave, y entonces solo se puede subir."""
    if not (config.openai_image_model and config.openai_api_key):
        return None
    return OpenAIImageGenerator(
        client
        or OpenAI(
            api_key=config.openai_api_key,
            base_url=config.openai_base_url,
            timeout=_IMAGE_TIMEOUT_SECONDS,
            max_retries=0,
        ),
        model=config.openai_image_model,
        size=config.openai_image_size,
        quality=config.openai_image_quality,
        text_input_cost_per_million_usd=config.openai_image_text_input_cost_per_million_usd,
        image_output_cost_per_million_usd=config.openai_image_output_cost_per_million_usd,
    )


__all__ = ["build_image_generator", "build_text_client"]
