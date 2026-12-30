"""
Capa de validación sintáctica estricta (JSON Schema Draft 2020-12 y Pydantic)
y controlador del bucle de regeneración automática para el servicio de generación en la nube.
"""

from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar
import json
from pathlib import Path
import logging
import jsonschema
from pydantic import ValidationError

from src.shared.models import LearningPathBundle
from ..config import settings
from ..llm.base import PARAMETER_METRIC_KEYS, MalformedStructuredResponseError
from .block_rules import validate_model_bundle

logger = logging.getLogger(__name__)

SCHEMA_PATH = Path(__file__).resolve().parent.parent.parent / "shared" / "schemas" / "learning_path_bundle.json"

T = TypeVar("T")
ValidationResult = Tuple[bool, Optional[T], List[str]]


class ArtifactRegenerationExhaustedError(Exception):
    """Excepción lanzada cuando el modelo agota los reintentos sin generar un JSON válido."""
    pass


def generate_with_retry_loop(
    llm_client,
    initial_messages: List[Dict[str, str]],
    validate_fn: Callable[[Dict[str, Any]], ValidationResult],
    max_retries: int = settings.max_regeneration_retries,
    *,
    exhausted_error: Callable[[str], Exception] = ArtifactRegenerationExhaustedError,
    repair_label: str = "artefacto",
    repair_header: Optional[str] = None,
    repair_intro: str = "El JSON generado incumplió las siguientes restricciones obligatorias:",
    exhausted_label: Optional[str] = None,
) -> Tuple[T, Dict[str, Any]]:
    """
    Bucle genérico de generación estructurada con reparación guiada por errores.

    ``validate_fn`` recibe el payload crudo y devuelve ``(is_valid, objeto, errores)``. El
    bucle acumula tokens y latencia, adjunta la respuesta fallida y pide una corrección.
    Una respuesta vacía o con JSON malformado (`MalformedStructuredResponseError`) cuenta como un
    intento fallido más y también se repara. Es la base compartida por la generación de bundles,
    esqueletos y nodos.
    """
    current_messages = list(initial_messages)
    attempts = 0
    cumulative_tokens = 0
    cumulative_prompt_tokens = 0
    cumulative_completion_tokens = 0
    cumulative_reasoning_tokens = 0
    cumulative_text_completion_tokens = 0
    cumulative_time_ms = 0
    cumulative_cost = 0.0
    cumulative_cache_hit = 0
    cumulative_cache_miss = 0
    # Respuestas cortadas por la cota de salida (SM-D3): se informan aparte como señal de configuración.
    truncated_calls = 0
    # Motivo de cierre de cada llamada y mayor salida de una sola llamada, para verificar la cota (R5).
    finish_reasons: List[str] = []
    # Franja de precio de cada llamada (R7): `peak`/`off_peak` en DeepSeek, None con tarifa única.
    price_periods: List[Optional[str]] = []
    max_call_completion_tokens = 0
    last_errors: List[str] = []
    failed_attempts: List[Dict[str, Any]] = []

    while attempts < max_retries:
        attempts += 1
        logger.info("Iniciando intento de generación de %s %s/%s con LLM...", repair_label, attempts, max_retries)
        malformed: Optional[MalformedStructuredResponseError] = None
        try:
            raw_payload, metrics = llm_client.invoke_structured_generation(current_messages)
        except MalformedStructuredResponseError as exc:
            # Respuesta vacía o JSON inválido: se repara como cualquier otro fallo de validación.
            raw_payload, metrics, malformed = None, exc.metrics, exc
        cumulative_tokens += metrics.get("total_tokens", 0)
        cumulative_prompt_tokens += int(metrics.get("prompt_tokens", 0) or 0)
        cumulative_completion_tokens += int(metrics.get("completion_tokens", 0) or 0)
        cumulative_reasoning_tokens += int(metrics.get("reasoning_tokens", 0) or 0)
        cumulative_text_completion_tokens += int(metrics.get("text_completion_tokens", 0) or 0)
        cumulative_time_ms += metrics.get("generation_time_ms", 0)
        cumulative_cost += float(metrics.get("estimated_cost_usd", 0) or 0)
        cumulative_cache_hit += int(metrics.get("cache_hit_tokens", 0) or 0)
        cumulative_cache_miss += int(metrics.get("cache_miss_tokens", 0) or 0)
        truncated = bool(metrics.get("truncated"))
        truncated_calls += int(truncated)
        call_completion_tokens = int(metrics.get("completion_tokens", 0) or 0)
        max_call_completion_tokens = max(max_call_completion_tokens, call_completion_tokens)
        finish_reasons.append(str(metrics.get("finish_reason") or ""))
        price_periods.append(metrics.get("price_period"))

        if malformed is not None:
            is_valid, generated_obj, errors = False, None, [str(malformed)]
        else:
            is_valid, generated_obj, errors = validate_fn(raw_payload)
        if is_valid and generated_obj is not None:
            logger.info("Generación de %s exitosa y validada en el intento %s.", repair_label, attempts)
            return generated_obj, {
                "regeneration_attempts": attempts,
                "validation_passed": True,
                "total_generation_time_ms": cumulative_time_ms,
                "total_tokens_consumed": cumulative_tokens,
                "prompt_tokens": cumulative_prompt_tokens,
                "completion_tokens": cumulative_completion_tokens,
                "reasoning_tokens": cumulative_reasoning_tokens,
                "text_completion_tokens": cumulative_text_completion_tokens,
                "estimated_cost_usd": round(cumulative_cost, 6),
                "cache_hit_tokens": cumulative_cache_hit,
                "cache_miss_tokens": cumulative_cache_miss,
                "truncated_calls": truncated_calls,
                "finish_reasons": finish_reasons,
                "price_periods": price_periods,
                "max_call_completion_tokens": max_call_completion_tokens,
                "failed_attempts": failed_attempts,
                # Parámetros de la llamada aceptada (ADR-012); los intentos fallidos no los cambian.
                **{key: metrics[key] for key in PARAMETER_METRIC_KEYS if key in metrics},
                "model_used": metrics.get("model", ""),
                "provider": metrics.get("provider", ""),
                "provider_used": metrics.get("provider", ""),
            }

        last_errors = errors
        failed_attempts.append(
            {
                "attempt": attempts,
                "errors": list(errors[:10]),
                "total_tokens": int(metrics.get("total_tokens", 0) or 0),
                "generation_time_ms": int(metrics.get("generation_time_ms", 0) or 0),
                "completion_tokens": call_completion_tokens,
                "finish_reason": finish_reasons[-1],
                "truncated": truncated,
            }
        )
        error_bullet_list = "\n".join(f"- {error}" for error in errors[:5])
        logger.warning(
            "Intento %s de %s falló la validación: %s errores detectados.",
            attempts,
            repair_label,
            len(errors),
        )
        header = repair_header or (
            f"[ERROR DE VALIDACIÓN DEL {repair_label.upper()} EN TU RESPUESTA ANTERIOR]:"
        )
        if malformed is not None:
            # Una respuesta vacía no se reenvía: algunos proveedores rechazan mensajes sin contenido.
            if malformed.raw_content:
                current_messages.append({"role": "assistant", "content": malformed.raw_content})
            repair_content = (
                f"{header}\n"
                "La respuesta anterior no pudo interpretarse como un objeto JSON:\n"
                f"{error_bullet_list}\n\n"
                "Genera ÚNICAMENTE el JSON completo y válido, sin texto adicional y sin cortarlo."
            )
        else:
            current_messages.append({"role": "assistant", "content": json.dumps(raw_payload)})
            repair_content = (
                f"{header}\n"
                f"{repair_intro}\n"
                f"{error_bullet_list}\n\n"
                "Corrige estos errores de estructura, campos requeridos y tipos. "
                "Genera ÚNICAMENTE el JSON corregido y completo."
            )
        current_messages.append({"role": "user", "content": repair_content})

    exc = exhausted_error(
        f"Se excedió el número máximo de reintentos ({max_retries}) sin lograr "
        f"{exhausted_label or f'un {repair_label} válido'}. "
        f"Errores remanentes: {'; '.join(last_errors[:3])}"
    )
    # Los errores por intento quedan disponibles para la observabilidad y la evaluación.
    exc.failed_attempts = failed_attempts
    raise exc


class SyntacticValidator:
    """
    Valida sintáctica y estructuralmente los artefactos y paquetes generados.
    """

    def __init__(self, schema_file: Path = SCHEMA_PATH):
        self.schema_file = schema_file
        with open(self.schema_file, "r", encoding="utf-8") as f:
            self.schema_json = json.load(f)
        
        # Instanciar validador Draft202012
        self.validator_cls = jsonschema.validators.validator_for(self.schema_json)
        self.validator = self.validator_cls(self.schema_json)

    def validate_payload(self, payload: Dict[str, Any]) -> Tuple[bool, Optional[LearningPathBundle], List[str]]:
        """
        Valida el diccionario contra el JSON Schema formal y construye la instancia Pydantic tipada.
        Retorna: (is_valid, LearningPathBundle_instance, list_of_error_strings)
        """
        errors = []

        # 1. Validación contra JSON Schema formal
        schema_errors = sorted(self.validator.iter_errors(payload), key=lambda e: e.path)
        for err in schema_errors:
            field_path = ".".join(str(p) for p in err.path) if err.path else "root"
            errors.append(f"Campo '{field_path}': {err.message}")

        if errors:
            return False, None, errors

        # 2. Validación de tipos y restricciones con Pydantic v2
        try:
            bundle_obj = LearningPathBundle.model_validate(payload)
            return True, bundle_obj, []
        except ValidationError as val_err:
            for err_item in val_err.errors():
                loc = ".".join(str(l) for l in err_item["loc"])
                errors.append(f"Error Pydantic en '{loc}': {err_item['msg']}")
            return False, None, errors


class RegenerationLoopController:
    """
    Controla el pipeline de generación asistida ejecutando reintentos con realimentación
    de errores sintácticos en caso de fallos de formato.
    """

    def __init__(self, validator: Optional[SyntacticValidator] = None):
        self.validator = validator or SyntacticValidator()

    def generate_with_retry_loop(
        self,
        llm_client,
        initial_messages: List[Dict[str, str]],
        max_retries: int = settings.max_regeneration_retries,
        previous: Optional[LearningPathBundle] = None,
    ) -> Tuple[LearningPathBundle, Dict[str, Any]]:
        """
        Orquesta el bucle de generación sintáctica con reintentos guiados por feedback de esquema.

        `previous` es la versión vigente cuando se regenera: conserva la identidad de sus bloques (B-O6).
        """
        return generate_with_retry_loop(
            llm_client,
            initial_messages,
            validate_fn=lambda payload: validate_model_bundle(self.validator, payload, previous),
            max_retries=max_retries,
            exhausted_error=ArtifactRegenerationExhaustedError,
            repair_label="artefacto",
            repair_header="[ERROR DE VALIDACIÓN SINTÁCTICA EN TU RESPUESTA ANTERIOR]:",
            repair_intro=(
                "El JSON generado incumplió las siguientes restricciones obligatorias del esquema:"
            ),
            exhausted_label="un artefacto sintácticamente válido",
        )
