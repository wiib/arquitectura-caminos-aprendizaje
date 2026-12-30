"""
Clientes de los dos jueces (PLAN-model-selection-judge.md, J-D3–J-D6).

- ``ClaudeBatchJudge``: Claude por la API de lotes de Anthropic (50 % de descuento), con el SDK oficial
  (extra ``eval``). Sin parámetros de muestreo (Claude los rechaza desde el 2026-10-21), esfuerzo explícito,
  pensamiento adaptativo y sin respaldo por rechazo (la API de lotes no admite ``fallbacks`` y un juez es un
  único modelo fijado). El prompt completo se marca para caché: las tres muestras de un ítem lo comparten.
- ``OpenRouterJudge``: GLM-5.3 Flash por OpenRouter con el SDK de OpenAI ya instalado, fijado a un único
  proveedor de inferencia (``provider.order`` + ``allow_fallbacks: false``) y con el esfuerzo de razonamiento
  explícito (``reasoning.effort``), sin depender del valor por defecto del catálogo.

Cada juez usa el esfuerzo más alto cuya salida más larga en el piloto queda por debajo de la mitad de la cota:
``high`` para Claude Haiku 5.5 (con ``max`` agotaba la cota pensando) y ``max`` para GLM-5.3 Flash; fijado y
registrado (J-D5).

Ambos devuelven, por solicitud, el texto, el motivo de cierre, el uso de tokens y el modelo que respondió. Los
dobles de prueba sustituyen el cliente subyacente; las pruebas no llaman a ningún proveedor.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, Iterable, List, Optional

CLAUDE_JUDGE_MODEL = "claude-haiku-5-5"
OPENROUTER_JUDGE_MODEL = "z-ai/glm-5.3-flash"
OPENROUTER_JUDGE_PROVIDER = "z-ai"  # Z.AI, el proveedor de primera parte del modelo
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
CLAUDE_JUDGE_EFFORT = "high"  # piloto del 2026-10-27: con max, 255/263 respuestas agotaron la cota sin responder
OPENROUTER_JUDGE_EFFORT = "max"
# Solicitudes en curso a la vez con OpenRouter: una por vez, la calibración tardó ≈ 2,5 min por solicitud (3 h 45 min
# para 91). Según «API Rate Limits» de OpenRouter (consultada el 2026-10-27), los modelos de pago no tienen límite de
# la plataforma; sí aplican la protección DDoS de Cloudflare, los 429 del proveedor cuando está saturado (sin
# respaldo, porque el proveedor está fijado) y un 402 si el gasto en curso supera el presupuesto de la clave. El SDK
# reintenta los 429 con espera; lo que falle se reintenta en la ronda siguiente.
OPENROUTER_JUDGE_WORKERS = 6
DEFAULT_MAX_TOKENS = 32768  # cota de seguridad propia del juez (§6.1); con esfuerzo max el razonamiento no debe cortar la respuesta


class ClaudeBatchJudge:
    """Juez Claude por la API de lotes; ``client`` es un ``anthropic.Anthropic`` o un doble con la misma forma."""

    def __init__(self, *, model: str = CLAUDE_JUDGE_MODEL, effort: str = CLAUDE_JUDGE_EFFORT, max_tokens: int = DEFAULT_MAX_TOKENS, client: Any = None):
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens
        self._client = client

    @property
    def client(self):
        if self._client is None:
            import anthropic  # extra `eval`; solo se importa al ejecutar contra la API real

            self._client = anthropic.Anthropic()
        return self._client

    def params(self, messages: Dict[str, str]) -> Dict[str, Any]:
        """Parámetros de una solicitud: lo que se envía queda registrado tal cual en el manifiesto."""
        return {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": [{"type": "text", "text": messages["system"]}],
            "messages": [
                {"role": "user", "content": [{"type": "text", "text": messages["user"], "cache_control": {"type": "ephemeral"}}]}
            ],
            "thinking": {"type": "adaptive"},
            "output_config": {"effort": self.effort},
        }

    def submit(self, requests: Dict[str, Dict[str, str]]) -> str:
        """Crea un lote con una solicitud por ``custom_id``; devuelve el ID del lote."""
        from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
        from anthropic.types.messages.batch_create_params import Request

        batch = self.client.messages.batches.create(
            requests=[
                Request(custom_id=custom_id, params=MessageCreateParamsNonStreaming(**self.params(messages)))
                for custom_id, messages in requests.items()
            ]
        )
        return batch.id

    def wait(self, batch_id: str, *, poll_seconds: float = 60, sleep: Callable[[float], None] = time.sleep) -> Any:
        while True:
            batch = self.client.messages.batches.retrieve(batch_id)
            if batch.processing_status == "ended":
                return batch
            sleep(poll_seconds)

    def results(self, batch_id: str) -> Dict[str, Dict[str, Any]]:
        """Resultados por ``custom_id``; llegan en cualquier orden y se indexan por su ID, nunca por posición."""
        collected: Dict[str, Dict[str, Any]] = {}
        for result in self.client.messages.batches.results(batch_id):
            outcome = result.result
            if outcome.type == "succeeded":
                message = outcome.message
                text = "".join(block.text for block in message.content if block.type == "text")
                usage = message.usage
                collected[result.custom_id] = {
                    "ok": message.stop_reason not in ("refusal", "max_tokens"),
                    "text": text,
                    "stop_reason": message.stop_reason,
                    "served_model": message.model,
                    "usage": {
                        "input_tokens": usage.input_tokens,
                        "output_tokens": usage.output_tokens,
                        "cache_read_input_tokens": getattr(usage, "cache_read_input_tokens", 0) or 0,
                        "cache_creation_input_tokens": getattr(usage, "cache_creation_input_tokens", 0) or 0,
                    },
                }
            else:
                error = getattr(outcome, "error", None)
                collected[result.custom_id] = {
                    "ok": False,
                    "text": "",
                    "stop_reason": outcome.type,
                    "error": getattr(error, "type", None) or str(error or outcome.type),
                }
        return collected


class OpenRouterJudge:
    """Juez por OpenRouter con un proveedor de inferencia fijo; ``client`` es un ``openai.OpenAI`` o un doble."""

    def __init__(self, *, provider: str, model: str = OPENROUTER_JUDGE_MODEL, effort: str = OPENROUTER_JUDGE_EFFORT, max_tokens: int = DEFAULT_MAX_TOKENS,
                 api_key: Optional[str] = None, client: Any = None):
        if not provider:
            raise ValueError("El juez de OpenRouter exige fijar el proveedor de inferencia (J-D4).")
        self.provider = provider
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens
        self._api_key = api_key
        self._client = client

    @property
    def client(self):
        if self._client is None:
            from openai import OpenAI

            self._client = OpenAI(base_url=OPENROUTER_BASE_URL, api_key=self._api_key)
        return self._client

    def params(self, messages: Dict[str, str]) -> Dict[str, Any]:
        return {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [
                {"role": "system", "content": messages["system"]},
                {"role": "user", "content": messages["user"]},
            ],
            "extra_body": {
                "provider": {"order": [self.provider], "allow_fallbacks": False},
                "reasoning": {"effort": self.effort},
            },
        }

    def complete(self, messages: Dict[str, str]) -> Dict[str, Any]:
        response = self.client.chat.completions.create(**self.params(messages))
        choice = response.choices[0]
        usage = response.usage
        extra = getattr(response, "model_extra", None) or {}
        return {
            "ok": choice.finish_reason not in ("length",),
            "text": choice.message.content or "",
            "stop_reason": choice.finish_reason,
            "served_model": getattr(response, "model", "") or "",
            "served_provider": extra.get("provider") or getattr(response, "provider", None) or "",
            "usage": {
                "input_tokens": getattr(usage, "prompt_tokens", 0) or 0,
                "output_tokens": getattr(usage, "completion_tokens", 0) or 0,
            },
        }

    def complete_or_error(self, messages: Dict[str, str]) -> Dict[str, Any]:
        """Como ``complete``, pero un error de transporte o del proveedor se devuelve como resultado inválido."""
        try:
            return self.complete(messages)
        except Exception as exc:  # se registra y se reintenta en la ronda siguiente
            return {"ok": False, "text": "", "stop_reason": "error", "error": f"{type(exc).__name__}: {exc}"}

    def complete_all(self, requests: Dict[str, Dict[str, str]]) -> Dict[str, Dict[str, Any]]:
        return {custom_id: self.complete_or_error(messages) for custom_id, messages in requests.items()}
