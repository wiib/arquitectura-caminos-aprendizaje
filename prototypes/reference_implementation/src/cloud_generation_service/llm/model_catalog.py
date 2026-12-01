"""
Catálogo de modelos cloud y descriptores de proveedor.

El catálogo es una lista blanca: la orquestación pide un identificador ``proveedor:modelo`` y recibe
un ``ModelDescriptor`` inmutable con la URL base, la clave, los precios y las capacidades declaradas.
Un identificador ausente se rechaza con ``UnknownModelError`` en lugar de intentar una llamada.

Ver ADR-010 (catálogo de modelos y adaptadores de proveedor).
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Sequence, Tuple
import logging
import re

from ..config import Settings
from .pricing import OffPeakSchedule

logger = logging.getLogger(__name__)

# Precios de la línea base en USD por millón de tokens, tarifa de punta: DeepSeek, «Models & Pricing»
# (https://api-docs.deepseek.com/quick_start/pricing), consultada el 2026-10-27 para `deepseek-flash`
# (DeepSeek-V4.1-Flash-1017). Antes de esa fecha el catálogo usaba 0,14 / 0,28 sin tarifa de caché (R7).
DEEPSEEK_INPUT_COST_PER_MILLION_USD = 0.30
DEEPSEEK_CACHED_INPUT_COST_PER_MILLION_USD = 0.006
DEEPSEEK_OUTPUT_COST_PER_MILLION_USD = 1.20
# Punta 01:00–04:00 y 06:00–10:00 UTC, de lunes a viernes; el resto es valle, a mitad de precio.
DEEPSEEK_OFF_PEAK = OffPeakSchedule(peak_windows_utc=((1, 4), (6, 10)), off_peak_multiplier=0.5)

# Parámetros que el proveedor documenta como aceptados pero sin efecto (ADR-012, hallazgos N1 y N2 de
# FINDINGS-prompt-engineering.md). Fuentes leídas el 2026-10-25:
# - DeepSeek, guía «Thinking Mode»: el modo de razonamiento está activo por defecto (esfuerzo high) y no
#   admite `temperature`, `presence_penalty` ni `frequency_penalty`; enviarlos no da error ni tiene efecto.
# - Google, «Prompt design strategies»: Gemini 4 y Gemini 3.6+ ignoran `temperature`, `top_p` y `top_k`.
# OpenAI: `gpt-6-luna` responde 400 a una `temperature` distinta de 1 («'temperature' does not support 0.2 with this
# model. Only the default (1) value is supported.»; piloto `block_pilot_2026-11-03_r2`). Solo se declara ese modelo:
# es el único en que se observó, y el servicio envía la temperatura por defecto (`SEND_SAMPLING_PARAMS=true`).
# Nombre del parámetro de cota de salida. La API de OpenAI rechaza `max_tokens` en `gpt-6-luna` con
# «Unsupported parameter: 'max_tokens' is not supported with this model. Use 'max_completion_tokens'
# instead.» (error 400 observado en la corrida de humo R5 del 2026-10-26). DeepSeek y el nivel BACK
# (servidores compatibles OpenAI) conservan `max_tokens`.
DEFAULT_MAX_TOKENS_PARAM = "max_tokens"
OPENAI_MAX_TOKENS_PARAM = "max_completion_tokens"
DEEPSEEK_THINKING_IGNORED_PARAMS: Tuple[str, ...] = ("temperature", "presence_penalty", "frequency_penalty")
GEMINI_IGNORED_SAMPLING_PARAMS: Tuple[str, ...] = ("temperature", "top_p", "top_k")
OPENAI_FIXED_TEMPERATURE_MODELS: Tuple[str, ...] = ("gpt-6-luna",)
OPENAI_UNSUPPORTED_SAMPLING_PARAMS: Tuple[str, ...] = ("temperature",)
REASONING_DEEPSEEK_DEFAULT = "thinking activo por defecto del proveedor (esfuerzo high)"
REASONING_PROVIDER_DEFAULT = "valor por defecto del proveedor"
REASONING_NOT_DECLARED = "no declarado"


def gemini_ignores_sampling(model: str) -> bool:
    """True si la versión del nombre del modelo es Gemini 4+ o Gemini 3.6+ (ignoran el muestreo propio)."""
    match = re.search(r"gemini-(\d+)(?:\.(\d+))?", model)
    if match is None:
        return False
    major, minor = int(match.group(1)), int(match.group(2) or 0)
    return major >= 4 or (major == 3 and minor >= 6)


class ProviderKind(str, Enum):
    """Familias de proveedor que el catálogo puede registrar."""

    DEEPSEEK = "deepseek"
    OPENAI = "openai"
    GEMINI = "gemini"
    BACK = "back"


@dataclass(frozen=True)
class ModelDescriptor:
    """Descripción inmutable de un modelo permitido, identificado como ``proveedor:modelo``."""

    model_id: str
    provider: ProviderKind
    model: str
    base_url: str
    api_key: str
    display_name: str
    input_cost_per_million_usd: float
    output_cost_per_million_usd: float
    supports_reasoning_tokens: bool
    supports_cache_metrics: bool
    supports_image_generation: bool = False
    # Parámetros que el proveedor documenta como aceptados sin efecto; se registran como enviados, no aplicados.
    ignored_sampling_params: Tuple[str, ...] = ()
    # Parámetros que el proveedor rechaza; el cliente nunca los envía.
    unsupported_sampling_params: Tuple[str, ...] = ()
    # Configuración de razonamiento declarada para el registro de cada llamada (SM-D8).
    reasoning_mode: str = REASONING_NOT_DECLARED
    # Nombre con el que el cliente compatible OpenAI envía la cota de salida por llamada (SM-D3).
    max_tokens_param: str = DEFAULT_MAX_TOKENS_PARAM
    # Tarifa de la entrada servida desde caché; None = se cobra como entrada normal (R7).
    cached_input_cost_per_million_usd: Optional[float] = None
    # Franja horaria de precios del proveedor; None = una sola tarifa (R7).
    off_peak: Optional[OffPeakSchedule] = None


class UnknownModelError(ValueError):
    """El ID no pertenece al catálogo o no es un modelo cloud."""


class ModelCatalog:
    """Catálogo de descriptores permitidos con un modelo cloud por defecto."""

    def __init__(self, descriptors: Sequence[ModelDescriptor], default_id: str):
        self._descriptors = tuple(descriptors)
        self._by_id = {descriptor.model_id: descriptor for descriptor in self._descriptors}
        if default_id not in self._by_id:
            raise UnknownModelError(f"Modelo no registrado en el catálogo: {default_id}.")
        self._default_id = default_id

    @classmethod
    def from_settings(cls, settings: Settings) -> "ModelCatalog":
        """Construye el catálogo desde la configuración, omitiendo los grupos de variables incompletos."""
        descriptors = [
            ModelDescriptor(
                model_id=f"deepseek:{settings.deepseek_model}",
                provider=ProviderKind.DEEPSEEK,
                model=settings.deepseek_model,
                base_url=settings.deepseek_base_url,
                api_key=settings.deepseek_api_key,
                display_name="DeepSeek",
                input_cost_per_million_usd=DEEPSEEK_INPUT_COST_PER_MILLION_USD,
                output_cost_per_million_usd=DEEPSEEK_OUTPUT_COST_PER_MILLION_USD,
                supports_reasoning_tokens=True,
                supports_cache_metrics=True,
                ignored_sampling_params=DEEPSEEK_THINKING_IGNORED_PARAMS,
                reasoning_mode=REASONING_DEEPSEEK_DEFAULT,
                cached_input_cost_per_million_usd=DEEPSEEK_CACHED_INPUT_COST_PER_MILLION_USD,
                off_peak=DEEPSEEK_OFF_PEAK,
            )
        ]

        openai_cost_present = (
            settings.openai_input_cost_per_million_usd is not None
            and settings.openai_output_cost_per_million_usd is not None
        )
        openai_any_present = any(
            [
                settings.openai_api_key,
                settings.openai_model,
                settings.openai_input_cost_per_million_usd is not None,
                settings.openai_output_cost_per_million_usd is not None,
            ]
        )
        openai_complete = bool(settings.openai_api_key and settings.openai_model and openai_cost_present)
        if openai_complete:
            descriptors.append(
                ModelDescriptor(
                    model_id=f"openai:{settings.openai_model}",
                    provider=ProviderKind.OPENAI,
                    model=settings.openai_model,
                    base_url=settings.openai_base_url,
                    api_key=settings.openai_api_key,
                    display_name="OpenAI",
                    input_cost_per_million_usd=settings.openai_input_cost_per_million_usd,
                    output_cost_per_million_usd=settings.openai_output_cost_per_million_usd,
                    supports_reasoning_tokens=False,
                    supports_cache_metrics=True,
                    unsupported_sampling_params=(
                        OPENAI_UNSUPPORTED_SAMPLING_PARAMS
                        if settings.openai_model in OPENAI_FIXED_TEMPERATURE_MODELS
                        else ()
                    ),
                    reasoning_mode=REASONING_PROVIDER_DEFAULT,
                    max_tokens_param=OPENAI_MAX_TOKENS_PARAM,
                    cached_input_cost_per_million_usd=settings.openai_cached_input_cost_per_million_usd,
                )
            )
        elif openai_any_present:
            logger.warning(
                "Configuración de OpenAI incompleta: se requiere OPENAI_API_KEY, OPENAI_MODEL, "
                "OPENAI_INPUT_COST_PER_MILLION_USD y OPENAI_OUTPUT_COST_PER_MILLION_USD. "
                "El proveedor se omite del catálogo."
            )

        gemini_cost_present = (
            settings.gemini_input_cost_per_million_usd is not None
            and settings.gemini_output_cost_per_million_usd is not None
        )
        gemini_any_present = any(
            [
                settings.gemini_api_key,
                settings.gemini_model,
                settings.gemini_input_cost_per_million_usd is not None,
                settings.gemini_output_cost_per_million_usd is not None,
            ]
        )
        gemini_complete = bool(settings.gemini_api_key and settings.gemini_model and gemini_cost_present)
        if gemini_complete:
            descriptors.append(
                ModelDescriptor(
                    model_id=f"gemini:{settings.gemini_model}",
                    provider=ProviderKind.GEMINI,
                    model=settings.gemini_model,
                    base_url=settings.gemini_base_url,
                    api_key=settings.gemini_api_key,
                    display_name="Gemini",
                    input_cost_per_million_usd=settings.gemini_input_cost_per_million_usd,
                    output_cost_per_million_usd=settings.gemini_output_cost_per_million_usd,
                    supports_reasoning_tokens=True,
                    supports_cache_metrics=True,
                    ignored_sampling_params=(
                        GEMINI_IGNORED_SAMPLING_PARAMS if gemini_ignores_sampling(settings.gemini_model) else ()
                    ),
                    reasoning_mode=REASONING_PROVIDER_DEFAULT,
                    cached_input_cost_per_million_usd=settings.gemini_cached_input_cost_per_million_usd,
                )
            )
        elif gemini_any_present:
            logger.warning(
                "Configuración de Gemini incompleta: se requiere GEMINI_API_KEY, GEMINI_MODEL, "
                "GEMINI_INPUT_COST_PER_MILLION_USD y GEMINI_OUTPUT_COST_PER_MILLION_USD. "
                "El proveedor se omite del catálogo."
            )

        if settings.back_llm_base_url and settings.back_llm_model:
            descriptors.append(
                ModelDescriptor(
                    model_id=f"back:{settings.back_llm_model}",
                    provider=ProviderKind.BACK,
                    model=settings.back_llm_model,
                    base_url=settings.back_llm_base_url,
                    api_key=settings.back_llm_api_key,
                    display_name="BACK (modelo auto-hospedado)",
                    input_cost_per_million_usd=0.0,
                    output_cost_per_million_usd=0.0,
                    supports_reasoning_tokens=False,
                    supports_cache_metrics=False,
                )
            )

        return cls(descriptors, settings.cloud_llm_model)

    @property
    def default_id(self) -> str:
        return self._default_id

    def resolve(self, model_id: Optional[str]) -> ModelDescriptor:
        """Resuelve un ID del catálogo; ``None`` devuelve el modelo por defecto."""
        if model_id is None:
            return self._by_id[self._default_id]
        descriptor = self._by_id.get(model_id)
        if descriptor is None:
            raise UnknownModelError(f"Modelo no registrado en el catálogo: {model_id}.")
        return descriptor

    def resolve_cloud(self, model_id: Optional[str]) -> ModelDescriptor:
        """Resuelve un modelo cloud; el nivel BACK no es seleccionable como modelo de nube."""
        descriptor = self.resolve(model_id)
        if descriptor.provider == ProviderKind.BACK:
            raise UnknownModelError("El nivel BACK no se selecciona como modelo cloud.")
        return descriptor

    def back_descriptor(self) -> Optional[ModelDescriptor]:
        """Descriptor del nivel BACK, o ``None`` si el nivel no está configurado."""
        return next(
            (item for item in self._descriptors if item.provider == ProviderKind.BACK),
            None,
        )

    def list(self) -> tuple[ModelDescriptor, ...]:
        return self._descriptors


__all__ = [
    "DEEPSEEK_THINKING_IGNORED_PARAMS",
    "GEMINI_IGNORED_SAMPLING_PARAMS",
    "REASONING_DEEPSEEK_DEFAULT",
    "REASONING_NOT_DECLARED",
    "REASONING_PROVIDER_DEFAULT",
    "gemini_ignores_sampling",
    "DEEPSEEK_INPUT_COST_PER_MILLION_USD",
    "DEEPSEEK_OUTPUT_COST_PER_MILLION_USD",
    "ModelCatalog",
    "ModelDescriptor",
    "ProviderKind",
    "UnknownModelError",
]
