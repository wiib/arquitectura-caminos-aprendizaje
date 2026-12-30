"""
Adaptador nativo de Gemini (`generateContent`) detrás del contrato de generación textual.

Se usa el endpoint REST nativo porque el modo JSON, el mapeo de roles (`assistant` → `model`), el
`systemInstruction` y la contabilidad de tokens de razonamiento y caché no se expresan de forma fiel
a través del cliente compatible OpenAI. No se ejecuta código generado: el modo JSON es solo el sobre
de transporte y la autoridad sigue siendo la validación Pydantic/JSON Schema del servidor.
"""

from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple
import time
import logging

import httpx

from ..config import settings
from .base import is_truncated, parameter_metrics, parse_structured_content
from .model_catalog import ModelDescriptor
from .pricing import estimate_cost_usd

logger = logging.getLogger(__name__)


class GeminiClient:
    """Cliente de generación para la API nativa de Gemini."""

    def __init__(
        self,
        descriptor: ModelDescriptor,
        temperature: float = settings.temperature,
        max_tokens: Optional[int] = settings.llm_max_tokens,
        http_client: Optional[httpx.Client] = None,
        send_sampling_params: bool = settings.send_sampling_params,
        timeout_seconds: Optional[float] = None,
    ):
        self.descriptor = descriptor
        self.api_key = descriptor.api_key
        self.base_url = descriptor.base_url
        self.model = descriptor.model
        self.temperature = temperature
        self.max_tokens = max_tokens
        # Falso: no se envían parámetros de muestreo y rige el valor por defecto del proveedor (SM-D8).
        self.send_sampling_params = send_sampling_params
        self._http = http_client or httpx.Client(timeout=timeout_seconds if timeout_seconds is not None else 180.0)
        # Hora UTC con la que se registra la llamada y se decide la franja de precio (R7).
        self._clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)

    @property
    def provider_label(self) -> str:
        return self.descriptor.display_name

    def is_configured(self) -> bool:
        return bool(self.api_key and self._http)

    @property
    def endpoint(self) -> str:
        """Ruta del endpoint nativo, sin la clave (la clave viaja en la cabecera)."""
        model = self.descriptor.model.removeprefix("models/")
        return f"{self.descriptor.base_url.rstrip('/')}/models/{model}:generateContent"

    @staticmethod
    def _convert_messages(messages: List[Dict[str, str]]) -> Tuple[List[Dict[str, Any]], str]:
        """
        Convierte la conversación al formato de Gemini.

        Los mensajes ``system`` se agrupan en un único ``systemInstruction``; ``user`` y
        ``assistant`` se mapean a ``user`` y ``model``, y los roles consecutivos iguales se fusionan
        para respetar la alternancia que exige el proveedor.
        """
        system_parts: List[str] = []
        contents: List[Dict[str, Any]] = []
        for message in messages:
            role = message.get("role")
            content = message.get("content", "")
            if role == "system":
                system_parts.append(content)
                continue
            if role == "user":
                gemini_role = "user"
            elif role == "assistant":
                gemini_role = "model"
            else:
                raise ValueError(f"Rol de mensaje no soportado para Gemini: {role}")
            if contents and contents[-1]["role"] == gemini_role:
                contents[-1]["parts"].append({"text": content})
            else:
                contents.append({"role": gemini_role, "parts": [{"text": content}]})

        if not contents:
            raise ValueError("Gemini requiere al menos un mensaje de usuario.")
        return contents, "\n\n".join(system_parts)

    def invoke_structured_generation(
        self, messages: List[Dict[str, str]]
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        if not self.is_configured():
            raise ValueError(
                f"{self.provider_label} no está configurado: falta la clave del proveedor. "
                "Define las variables de entorno en tu archivo .env o en el sistema para "
                "realizar llamadas reales."
            )

        contents, system_text = self._convert_messages(messages)
        # `params_sent` usa nombres neutrales del proveedor para cruzarlos con el descriptor.
        params_sent: Dict[str, Any] = {"response_format": "application/json"}
        generation_config: Dict[str, Any] = {"responseMimeType": "application/json"}
        if self.send_sampling_params and "temperature" not in self.descriptor.unsupported_sampling_params:
            generation_config["temperature"] = self.temperature
            params_sent["temperature"] = self.temperature
        if self.max_tokens is not None:
            generation_config["maxOutputTokens"] = self.max_tokens
            params_sent["max_tokens"] = self.max_tokens

        body: Dict[str, Any] = {"contents": contents, "generationConfig": generation_config}
        if system_text:
            body["systemInstruction"] = {"parts": [{"text": system_text}]}

        requested_at = self._clock()
        start_time = time.perf_counter()
        response = self._http.post(
            self.endpoint,
            headers={
                "x-goog-api-key": self.descriptor.api_key,
                "Content-Type": "application/json",
            },
            json=body,
        )
        response.raise_for_status()
        duration_ms = int((time.perf_counter() - start_time) * 1000)

        data = response.json()
        candidates = data.get("candidates") or []
        candidate = candidates[0] if candidates else {}
        finish_reason = candidate.get("finishReason", "")
        parts = (candidate.get("content") or {}).get("parts") or []
        # Los fragmentos con `thought` son el razonamiento interno: no forman parte de la respuesta.
        text = "".join(
            part.get("text", "") for part in parts if part.get("thought") is not True
        )

        usage = data.get("usageMetadata") or {}
        prompt_tokens = usage.get("promptTokenCount", 0) or 0
        # `totalTokenCount` = entrada + razonamiento + candidatos: `candidatesTokenCount` excluye el
        # razonamiento, que Google factura como salida. Se suma para que `completion_tokens` y el costo
        # sigan la misma semántica que los proveedores compatibles OpenAI (salida con razonamiento).
        text_tokens = usage.get("candidatesTokenCount", 0) or 0
        reasoning_tokens = usage.get("thoughtsTokenCount", 0) or 0
        completion_tokens = text_tokens + reasoning_tokens
        total_tokens = usage.get("totalTokenCount", 0) or 0
        cached_tokens = usage.get("cachedContentTokenCount", 0) or 0
        cost_usd, period = estimate_cost_usd(
            self.descriptor,
            prompt_tokens=prompt_tokens,
            cache_hit_tokens=cached_tokens,
            completion_tokens=completion_tokens,
            at=requested_at,
        )
        metrics = {
            "provider": self.descriptor.provider.value,
            "model": self.descriptor.model,
            "generation_time_ms": duration_ms,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "reasoning_tokens": reasoning_tokens,
            "text_completion_tokens": text_tokens,
            "total_tokens": total_tokens,
            "cache_hit_tokens": cached_tokens,
            "cache_miss_tokens": max(prompt_tokens - cached_tokens, 0),
            "estimated_cost_usd": cost_usd,
            "price_period": period,
            "requested_at_utc": requested_at.isoformat(),
            "finish_reason": finish_reason,
            "truncated": is_truncated(finish_reason),
            **parameter_metrics(
                self.descriptor, params_sent, data.get("modelVersion"), max_tokens_param="maxOutputTokens"
            ),
        }

        # Se parsea después de medir: una respuesta vacía o malformada también consumió tokens.
        parsed_payload = parse_structured_content(
            text,
            metrics,
            provider_label=self.provider_label,
            empty_message=(
                f"{self.provider_label} retornó una respuesta vacía "
                f"(finishReason={finish_reason})."
            ),
        )
        return parsed_payload, metrics


__all__ = ["GeminiClient"]
