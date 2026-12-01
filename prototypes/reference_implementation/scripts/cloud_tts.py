"""
Cliente REST de Gemini 3.8 Flash TTS para la condición ``N`` (AUDIO_SYNTHESIS_PROTOCOL.md §2.2, §2.6, §2.7 y §8;
prerrequisito ``AR3``; thesis/PLAN-audio-cloud-synthesis.md).

- *Voice Design*: ``POST /v1beta/voices`` con la descripción aprobada de la voz (decisión 3 del plan).
- Síntesis: ``POST /v1beta/interactions`` con el texto verbalizado, el estilo aprobado y WAV a 24 kHz (decisión 4),
  sin guardar la petición en Google (``store: false``, decisión 5).
- Reintentos solo por errores de transporte (HTTP 5xx, 429, tiempo agotado o conexión), como máximo 2; cada
  intento queda registrado (decisión 8).

La clave viaja solo en la cabecera ``x-goog-api-key`` y nunca se escribe en los registros. Las pruebas sustituyen el
transporte con ``httpx.MockTransport``; este módulo no se llama desde el servicio.
"""

from __future__ import annotations

import base64
import hashlib
import io
import math
import time
import wave
from datetime import date, datetime, timezone
from typing import Any, Callable

import httpx

MODEL = "gemini-3.8-flash-tts"
BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

# Textos de la persona aprobados por el autor el 2026-10-28 (§2.2, AU-D2, AR8). Cambiarlos requiere aprobación.
VOICE_DESCRIPTION = "Profesora de matemáticas de unos 30 años, con acento latinoamericano neutro y voz cálida y clara."
DELIVERY_STYLE = "Explica con paciencia y con un entusiasmo moderado."
VOICE_DISPLAY_NAME = "Profesora de matemáticas (AU-D2)"

SAMPLE_RATE = 24000  # AU-D8: WAV a 24 kHz, mono, PCM de 16 bits
MAX_RETRIES = 2  # §2.6: dos reintentos por ítem, solo por transporte
TIMEOUT_S = 300.0  # un ítem largo dura unos 3 min de audio; la generación unaria puede tardar
MAX_RETRY_WAIT_S = 60.0
MAX_OUTPUT_TOKENS = 16384  # [R2] tope de salida del modelo: peor caso por petición
AUDIO_TOKENS_PER_SECOND = 25  # [R3]
CHARS_PER_TOKEN_ESTIMATE = 3.0  # conservador para español, como en scripts/judge/runner.py

# Tarifas de la §7.1 (nivel estándar, USD por millón de tokens), consultadas el 2026-10-27 [R3].
PRICE_SOURCE = "https://ai.google.dev/gemini-api/docs/pricing (consultada el 2026-10-27; revalidar, AU-D9)"
TARIFFS = (
    {"name": "2026", "valid_until": date(2026, 12, 31), "input": 0.50, "output": 9.00},
    {"name": "2027", "valid_until": None, "input": 1.00, "output": 18.00},
)


class AngleBracketError(ValueError):
    """El texto contiene ``<`` o ``>``, que Gemini interpreta como etiquetas de eventos vocales (§2.2)."""


class AudioError(ValueError):
    """La respuesta no trae un WAV válido."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Cuerpos de las peticiones
# ---------------------------------------------------------------------------


def voice_request_body(
    description: str = VOICE_DESCRIPTION, display_name: str = VOICE_DISPLAY_NAME, language_code: str | None = None
) -> dict[str, Any]:
    """Cuerpo de ``voices.create``: solo los campos de la decisión 3 (sin ``gender`` ni ``language_code``).

    Con ``language_code`` se arma la variante ``V2`` de la corrida de humo (decisión 3 de PLAN-audio-smoke-cloud.md,
    recomendación 2 de los hallazgos). El campo va en el nivel de ``voice``, como en la página de *Voice Design* [V1]:
    el 2026-11-05 la API rechazó ``language_code`` dentro de ``prompted`` («Unknown parameter»), aunque la referencia
    lo lista ahí [V2].
    """
    voice: dict[str, Any] = {
        "model": MODEL,
        "type": "prompted",
        "display_name": display_name,
        "prompted": {"input": description},
    }
    if language_code:
        voice["language_code"] = language_code
    return {
        "store": True,  # obligatorio con type="prompted" [V1]
        "voice": voice,
    }


def speech_request_body(text: str, voice_id: str, style: str = DELIVERY_STYLE) -> dict[str, Any]:
    """Cuerpo de ``interactions`` para un ítem; rechaza el texto con ``<`` o ``>`` (decisión 9)."""
    if "<" in text or ">" in text:
        raise AngleBracketError("El texto contiene «<» o «>»; Gemini los leería como etiquetas y no se envía.")
    return {
        "model": MODEL,
        "store": False,
        "input": [{
            "type": "user_input",
            "content": [{
                "type": "text",
                "text": text,
                "annotations": [{"type": "speech_metadata", "style": style}],
            }],
        }],
        "response_format": {"type": "audio", "mime_type": "audio/wav", "sample_rate": SAMPLE_RATE},
        "generation_config": {"speech_config": [{"voice": voice_id}]},
    }


# ---------------------------------------------------------------------------
# Envío con reintentos de transporte
# ---------------------------------------------------------------------------


def _retryable_status(status: int) -> bool:
    return status == 429 or status >= 500


def _retry_wait(response: httpx.Response | None, attempt: int) -> float:
    """Espera antes del reintento: ``Retry-After`` si es numérico, si no 2, 4… segundos; con tope."""
    if response is not None:
        value = response.headers.get("retry-after", "")
        if value.strip().isdigit():
            return min(float(value), MAX_RETRY_WAIT_S)
    return min(2.0 ** attempt, MAX_RETRY_WAIT_S)


def _error_summary(response: httpx.Response) -> dict[str, Any]:
    """Código y mensaje del error de la API, sin cabeceras (la clave nunca se registra)."""
    try:
        payload = response.json()
    except ValueError:
        return {"message": response.text[:500]}
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        return {key: error.get(key) for key in ("code", "status", "message") if key in error}
    return {"message": str(payload)[:500]}


class GeminiTTSClient:
    """Llamadas a *Voice Design* y a Interactions, con el registro de cada intento."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = BASE_URL,
        http_client: httpx.Client | None = None,
        timeout_s: float = TIMEOUT_S,
        max_retries: int = MAX_RETRIES,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not api_key:
            raise ValueError("Falta GEMINI_API_KEY.")
        self._base_url = base_url.rstrip("/")
        self._headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
        self._http = http_client or httpx.Client()
        self._timeout_s = timeout_s
        self._max_retries = max_retries
        self._sleep = sleep

    def create_voice(self, body: dict[str, Any]) -> dict[str, Any]:
        return self._post("/voices", body)

    def interact(self, body: dict[str, Any]) -> dict[str, Any]:
        return self._post("/interactions", body)

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        """Envía con reintentos de transporte. Devuelve ``{"ok", "status_code", "json", "attempts"}``."""
        attempts: list[dict[str, Any]] = []
        for attempt in range(self._max_retries + 1):
            started_at = _now()
            started = time.perf_counter()
            response: httpx.Response | None = None
            record: dict[str, Any] = {"attempt": attempt + 1, "started_at": started_at}
            try:
                response = self._http.post(self._base_url + path, json=body, headers=self._headers, timeout=self._timeout_s)
            except httpx.TransportError as exc:  # incluye el tiempo agotado
                record.update(wall_ms=int((time.perf_counter() - started) * 1000), http_status=None,
                              error={"type": type(exc).__name__, "message": str(exc)[:500]})
                retryable = True
            else:
                record.update(wall_ms=int((time.perf_counter() - started) * 1000), http_status=response.status_code)
                if response.is_success:
                    record["retried"] = False
                    attempts.append(record)
                    try:
                        payload = response.json()
                    except ValueError:
                        record["error"] = {"type": "InvalidJSON", "message": response.text[:500]}
                        return {"ok": False, "status_code": response.status_code, "json": None, "attempts": attempts}
                    return {"ok": True, "status_code": response.status_code, "json": payload, "attempts": attempts}
                record["error"] = _error_summary(response)
                retryable = _retryable_status(response.status_code)
            will_retry = retryable and attempt < self._max_retries
            record["retried"] = will_retry
            attempts.append(record)
            if not will_retry:
                break
            self._sleep(_retry_wait(response, attempt + 1))
        last_status = attempts[-1]["http_status"]
        return {"ok": False, "status_code": last_status, "json": None, "attempts": attempts}


# ---------------------------------------------------------------------------
# Respuestas y audio
# ---------------------------------------------------------------------------


def voice_sample(voice: dict[str, Any]) -> tuple[bytes, str]:
    """Audio de muestra de una voz diseñada (``sample_audio``), decodificado."""
    sample = voice.get("sample_audio") or {}
    if not sample.get("data"):
        raise AudioError("La voz creada no trae «sample_audio».")
    return base64.b64decode(sample["data"]), sample.get("mime_type", "")


def interaction_audio(interaction: dict[str, Any]) -> tuple[bytes, str]:
    """Último audio de los pasos ``model_output``, como en el ejemplo oficial [R1]."""
    audio = [
        content
        for step in interaction.get("steps") or []
        if step.get("type") == "model_output"
        for content in step.get("content") or []
        if content.get("type") == "audio"
    ]
    if not audio or not audio[-1].get("data"):
        raise AudioError("La respuesta no trae audio.")
    return base64.b64decode(audio[-1]["data"]), audio[-1].get("mime_type", "")


def wav_info(data: bytes) -> dict[str, Any]:
    """Frecuencia, canales, ancho de muestra y duración de un WAV con cabecera RIFF (AU-D8)."""
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise AudioError("El audio no tiene cabecera RIFF/WAVE.")
    try:
        with wave.open(io.BytesIO(data)) as wav:
            frames = wav.getnframes()
            rate = wav.getframerate()
            return {
                "sample_rate": rate,
                "channels": wav.getnchannels(),
                "sample_width_bytes": wav.getsampwidth(),
                "frames": frames,
                "duration_s": round(frames / rate, 3) if rate else None,
            }
    except (wave.Error, EOFError) as exc:
        raise AudioError(f"WAV ilegible: {exc}") from exc


# ---------------------------------------------------------------------------
# Costo
# ---------------------------------------------------------------------------


def tariff_for(day: date) -> dict[str, Any]:
    """Tarifa vigente en la fecha UTC de la petición (§7.1, decisión 11)."""
    for tariff in TARIFFS:
        if tariff["valid_until"] is None or day <= tariff["valid_until"]:
            return tariff
    raise AssertionError("TARIFFS debe terminar en una tarifa sin fecha de fin.")


def usage_cost(usage: dict[str, Any], prices: dict[str, float]) -> float:
    """USD de una petición según el ``usage`` devuelto (``total_input_tokens`` y ``total_output_tokens``)."""
    return (
        (usage.get("total_input_tokens") or 0) * prices["input"]
        + (usage.get("total_output_tokens") or 0) * prices["output"]
    ) / 1_000_000


def estimated_input_tokens(text: str) -> int:
    return math.ceil(len(text) / CHARS_PER_TOKEN_ESTIMATE)


def estimated_output_tokens(words: int, words_per_minute: float) -> int:
    """Tokens de audio si la voz lee a ``words_per_minute`` (supuesto de la §7.1 hasta que el humo la mida)."""
    return math.ceil(words / words_per_minute * 60 * AUDIO_TOKENS_PER_SECOND)


def worst_case_cost(text: str, prices: dict[str, float]) -> float:
    """Peor caso de una petición: su entrada estimada más el tope de salida del modelo (decisión 10)."""
    return usage_cost({"total_input_tokens": estimated_input_tokens(text), "total_output_tokens": MAX_OUTPUT_TOKENS}, prices)
