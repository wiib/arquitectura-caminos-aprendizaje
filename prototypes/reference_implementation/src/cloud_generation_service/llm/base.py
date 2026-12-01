"""
Contrato de generación textual estructurada.

La orquestación (`TieredGenerationService`) depende de este protocolo, no de una clase de proveedor:
cualquier adaptador que devuelva un diccionario JSON y sus métricas es válido. Ver ADR-010.
"""

from typing import Any, Dict, List, Optional, Protocol, Tuple
import json


class MalformedStructuredResponseError(ValueError):
    """
    El proveedor respondió, pero el contenido está vacío o no es un objeto JSON.

    Conserva el texto crudo y las métricas de la llamada (los tokens ya se consumieron) para que el
    bucle de reparación pueda contabilizarlas y pedir una corrección en lugar de abortar.
    """

    def __init__(self, message: str, raw_content: str, metrics: Dict[str, Any]):
        super().__init__(message)
        self.raw_content = raw_content
        self.metrics = metrics


# Motivos de cierre que indican que la cota de salida cortó la respuesta (compatible OpenAI y Gemini).
TRUNCATION_FINISH_REASONS = frozenset({"length", "MAX_TOKENS"})


def is_truncated(finish_reason: Optional[str]) -> bool:
    """True si el proveedor cerró la respuesta por la cota de tokens de salida."""
    return (finish_reason or "") in TRUNCATION_FINISH_REASONS


# Campos de parámetros por llamada que el bucle de reparación conserva en sus métricas (ADR-012).
PARAMETER_METRIC_KEYS = (
    "params_sent",
    "params_documented_ignored",
    "reasoning_mode",
    "served_model",
    "max_tokens_param",
)


def parameter_metrics(
    descriptor: Any,
    params_sent: Dict[str, Any],
    served_model: Optional[str],
    *,
    max_tokens_param: str = "max_tokens",
) -> Dict[str, Any]:
    """
    Campos de parámetros de cada llamada (ADR-012, SM-D8): lo enviado, lo que el proveedor documenta como
    ignorado entre lo enviado, la configuración de razonamiento declarada, el modelo que sirvió la respuesta
    y el nombre con que la API recibió la cota de salida (vacío si no se envió cota).
    """
    ignored = set(getattr(descriptor, "ignored_sampling_params", ()))
    return {
        "params_sent": dict(params_sent),
        "params_documented_ignored": sorted(name for name in params_sent if name in ignored),
        "reasoning_mode": getattr(descriptor, "reasoning_mode", ""),
        "served_model": served_model or "",
        "max_tokens_param": max_tokens_param if "max_tokens" in params_sent else "",
    }


def parse_structured_content(
    raw_content: Optional[str],
    metrics: Dict[str, Any],
    *,
    provider_label: str,
    empty_message: Optional[str] = None,
) -> Dict[str, Any]:
    """Convierte el texto del proveedor en un objeto JSON o lanza `MalformedStructuredResponseError`."""
    if not raw_content:
        raise MalformedStructuredResponseError(
            empty_message or f"{provider_label} retornó una respuesta vacía.", "", metrics
        )
    try:
        parsed = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        raise MalformedStructuredResponseError(
            f"{provider_label} retornó JSON malformado: {exc.msg} "
            f"(línea {exc.lineno}, columna {exc.colno}).",
            raw_content,
            metrics,
        ) from exc
    if not isinstance(parsed, dict):
        raise MalformedStructuredResponseError(
            f"{provider_label} retornó JSON que no es un objeto (tipo {type(parsed).__name__}).",
            raw_content,
            metrics,
        )
    return parsed


class TextGenerationClient(Protocol):
    """Cliente de generación textual en modo JSON estructurado."""

    def is_configured(self) -> bool:
        """Indica si el cliente tiene clave y transporte listos para una llamada real."""
        ...

    def invoke_structured_generation(
        self, messages: List[Dict[str, str]]
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Devuelve (payload JSON parseado, métricas de la llamada).

        Si el contenido está vacío o no es un objeto JSON, lanza `MalformedStructuredResponseError`.
        """
        ...


__all__ = [
    "MalformedStructuredResponseError",
    "TRUNCATION_FINISH_REASONS",
    "TextGenerationClient",
    "is_truncated",
    "parameter_metrics",
    "parse_structured_content",
]
