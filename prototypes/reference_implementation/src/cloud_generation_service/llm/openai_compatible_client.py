"""
Cliente para APIs compatibles con OpenAI (DeepSeek, OpenAI y el nivel BACK auto-hospedado).

El proveedor concreto se describe en el ``ModelDescriptor`` del catálogo: URL base, clave, modelo,
precios y capacidades. El modo JSON estructurado y las métricas son comunes a todos ellos.
"""

from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple
import time
import json
import logging
import sys
from openai import OpenAI

from ..config import settings
from .base import is_truncated, parameter_metrics, parse_structured_content
from .model_catalog import ModelDescriptor
from .pricing import estimate_cost_usd

logger = logging.getLogger(__name__)


def _usage_value(usage: Any, *names: str) -> int:
    """Lee un contador de ``usage`` aunque el SDK lo exponga como atributo, dict o ``model_extra``."""
    if usage is None:
        return 0
    extra = getattr(usage, "model_extra", None) or {}
    for name in names:
        if isinstance(usage, dict):
            value = usage.get(name)
        else:
            value = getattr(usage, name, None)
            if value is None and isinstance(extra, dict):
                value = extra.get(name)
        if value is not None:
            try:
                return int(value)
            except (TypeError, ValueError):
                return 0
    return 0


def _reasoning_tokens(usage: Any) -> int:
    """
    Tokens de razonamiento del proveedor, facturados como tokens de salida.

    ``deepseek-flash`` es un modelo de razonamiento: ``completion_tokens`` incluye los tokens
    internos y ``completion_tokens_details.reasoning_tokens`` permite separarlos.
    """
    if usage is None:
        return 0
    details = (
        usage.get("completion_tokens_details")
        if isinstance(usage, dict)
        else getattr(usage, "completion_tokens_details", None)
    )
    return _usage_value(details, "reasoning_tokens")


def _cache_tokens(usage: Any) -> Tuple[int, int]:
    """
    Tokens de prefijo servidos desde caché y tokens nuevos.

    DeepSeek los informa como ``prompt_cache_hit_tokens`` / ``prompt_cache_miss_tokens``; OpenAI solo
    informa los aciertos (``prompt_tokens_details.cached_tokens``), así que los tokens nuevos son la
    entrada menos los aciertos (R7). Sin ``usage``, ambos contadores quedan en cero.
    """
    hit = _usage_value(usage, "prompt_cache_hit_tokens")
    miss = _usage_value(usage, "prompt_cache_miss_tokens")
    if not hit:
        details = getattr(usage, "prompt_tokens_details", None)
        hit = _usage_value(details, "cached_tokens")
    if not miss:
        miss = max(_usage_value(usage, "prompt_tokens") - hit, 0)
    return hit, miss


class OpenAICompatibleClient:
    """Cliente de generación para cualquier proveedor con API compatible OpenAI."""

    def __init__(
        self,
        descriptor: ModelDescriptor,
        temperature: float = settings.temperature,
        max_tokens: Optional[int] = settings.llm_max_tokens,
        send_sampling_params: bool = settings.send_sampling_params,
        timeout_seconds: Optional[float] = None,
    ):
        self.descriptor = descriptor
        self.api_key = descriptor.api_key
        self.base_url = descriptor.base_url
        self.model = descriptor.model
        self.temperature = temperature
        # Cota opcional de salida por llamada; None deja que el proveedor use su valor por defecto.
        self.max_tokens = max_tokens
        # Falso: no se envían parámetros de muestreo y rige el valor por defecto del proveedor (SM-D8).
        self.send_sampling_params = send_sampling_params
        # Hora UTC con la que se decide la franja de precio (R7); las pruebas la sustituyen.
        self._clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
        self._client = None
        if self.api_key:
            if timeout_seconds is None:
                self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)
            else:
                # Llamadas con espera acotada (corrección a pedido del estudiante): sin reintentos del SDK, que
                # multiplicarían la espera; el escalamiento lo hace el enrutador de niveles.
                self._client = OpenAI(
                    api_key=self.api_key, base_url=self.base_url, timeout=timeout_seconds, max_retries=0
                )

    @property
    def provider_label(self) -> str:
        return self.descriptor.display_name

    def is_configured(self) -> bool:
        return bool(self.api_key and self._client)

    @staticmethod
    def _format_content(content: str) -> str:
        try:
            parsed = json.loads(content)
            return json.dumps(parsed, indent=2, ensure_ascii=False)
        except Exception:
            return content

    def _print_messages_to_console(self, messages: List[Dict[str, str]]):
        separator = "=" * 80
        parts = [f"\n{separator}", f"[PROMPT ENVIADO A {self.provider_label} - MODELO: {self.model}]", separator]
        for idx, msg in enumerate(messages, 1):
            role = msg.get("role", "unknown").upper()
            content = msg.get("content", "")
            parts += [f"\n--- MENSAJE {idx} [{role}] ---", self._format_content(content)]
        parts.append(f"\n{separator}\n")
        text = "\n".join(parts)
        try:
            print(text, flush=True)
        except UnicodeEncodeError:
            # Una consola de Windows (cp1252) no codifica caracteres como «−» (U+2212): la traza de depuración
            # reemplaza lo que no puede escribir y la llamada al modelo sigue (antes fallaba con UnicodeEncodeError).
            encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
            print(text.encode(encoding, errors="replace").decode(encoding), flush=True)

    def invoke_structured_generation(
        self, 
        messages: List[Dict[str, str]]
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Ejecuta la llamada de inferencia forzando el formato JSON estructurado.
        Retorna: (payload_json_dict, usage_metrics). Una respuesta vacía o que no es un objeto JSON
        lanza `MalformedStructuredResponseError` con las métricas de la llamada.
        """
        # Imprimir el prompt en consola antes de enviarlo
        self._print_messages_to_console(messages)

        if not self.is_configured():
            raise ValueError(
                f"{self.provider_label} no está configurado: falta la clave del proveedor. "
                "Define las variables de entorno en tu archivo .env o en el sistema para "
                "realizar llamadas reales."
            )

        requested_at = self._clock()
        start_time = time.perf_counter()

        params_sent: Dict[str, Any] = {"response_format": "json_object"}
        if self.send_sampling_params and "temperature" not in self.descriptor.unsupported_sampling_params:
            params_sent["temperature"] = self.temperature
        if self.max_tokens is not None:
            params_sent["max_tokens"] = self.max_tokens
        request_kwargs: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "response_format": {"type": "json_object"},
        }
        if "temperature" in params_sent:
            request_kwargs["temperature"] = params_sent["temperature"]
        # `params_sent` conserva el nombre neutral; la API recibe el nombre que declara el descriptor.
        if "max_tokens" in params_sent:
            request_kwargs[self.descriptor.max_tokens_param] = params_sent["max_tokens"]
        response = self._client.chat.completions.create(**request_kwargs)
        
        duration_ms = int((time.perf_counter() - start_time) * 1000)
        
        choice = response.choices[0]
        raw_content = choice.message.content
        finish_reason = getattr(choice, "finish_reason", None) or ""

        usage = response.usage
        cache_hit_tokens, cache_miss_tokens = _cache_tokens(usage)
        reasoning_tokens = _reasoning_tokens(usage)
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0
        cost_usd, period = estimate_cost_usd(
            self.descriptor,
            prompt_tokens=prompt_tokens,
            cache_hit_tokens=cache_hit_tokens,
            completion_tokens=completion_tokens,
            at=requested_at,
        )
        metrics = {
            "provider": self.descriptor.provider.value,
            "model": self.model,
            "generation_time_ms": duration_ms,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "reasoning_tokens": reasoning_tokens,
            "text_completion_tokens": max(completion_tokens - reasoning_tokens, 0),
            "total_tokens": usage.total_tokens if usage else 0,
            "cache_hit_tokens": cache_hit_tokens,
            "cache_miss_tokens": cache_miss_tokens,
            # Costo estimado con las tarifas del descriptor: caché y franja horaria (R7).
            "estimated_cost_usd": cost_usd,
            "price_period": period,
            "requested_at_utc": requested_at.isoformat(),
            **parameter_metrics(
                self.descriptor,
                params_sent,
                getattr(response, "model", None),
                max_tokens_param=self.descriptor.max_tokens_param,
            ),
            "system_fingerprint": getattr(response, "system_fingerprint", None) or "",
            "finish_reason": finish_reason,
            "truncated": is_truncated(finish_reason),
        }

        # Se parsea después de medir: una respuesta vacía o malformada también consumió tokens.
        parsed_payload = parse_structured_content(
            raw_content, metrics, provider_label=self.provider_label
        )
        return parsed_payload, metrics


class UnavailableTextClient:
    """Cliente del nivel BACK cuando el nivel no está configurado: nunca queda disponible."""

    provider_label = "BACK (modelo auto-hospedado)"

    def is_configured(self) -> bool:
        return False

    def invoke_structured_generation(
        self, messages: List[Dict[str, str]]
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        raise RuntimeError("Nivel BACK no configurado.")


__all__ = ["OpenAICompatibleClient", "UnavailableTextClient"]
