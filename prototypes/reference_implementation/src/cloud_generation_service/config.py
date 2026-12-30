"""
Configuración central del Servicio de Generación Curricular en la Nube.
Carga variables de entorno para API de DeepSeek, almacenamiento RAG y bundles.
"""

import logging
import os
from pathlib import Path
from typing import Mapping, Optional
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

logger = logging.getLogger(__name__)

# Modelo de texto en la nube elegido por la selección de modelos (ADR-016).
SELECTED_CLOUD_MODEL = "openai:gpt-6-luna"
_OPENAI_REQUIRED = (
    "OPENAI_API_KEY",
    "OPENAI_MODEL",
    "OPENAI_INPUT_COST_PER_MILLION_USD",
    "OPENAI_OUTPUT_COST_PER_MILLION_USD",
)


def default_cloud_model(env: Mapping[str, str] = os.environ) -> str:
    """
    Modelo cloud por defecto: `CLOUD_LLM_MODEL` si está definido y no vacío; si no, el modelo elegido en ADR-016
    cuando el grupo de OpenAI lo registra en el catálogo; si no, DeepSeek, con un aviso.

    Un `CLOUD_LLM_MODEL` explícito que no está en el catálogo sigue fallando al construirlo.
    """
    explicit = (env.get("CLOUD_LLM_MODEL") or "").strip()
    if explicit:
        return explicit
    openai_complete = all((env.get(name) or "").strip() for name in _OPENAI_REQUIRED)
    if openai_complete and f"openai:{env['OPENAI_MODEL'].strip()}" == SELECTED_CLOUD_MODEL:
        return SELECTED_CLOUD_MODEL
    fallback = f"deepseek:{env.get('DEEPSEEK_MODEL') or 'deepseek-chat'}"
    missing = [name for name in _OPENAI_REQUIRED if not (env.get(name) or "").strip()]
    logger.warning(
        "CLOUD_LLM_MODEL no está definido y %s no está registrado (%s); se usa %s.",
        SELECTED_CLOUD_MODEL,
        f"faltan {', '.join(missing)}" if missing else f"OPENAI_MODEL={env.get('OPENAI_MODEL')}",
        fallback,
    )
    return fallback


def _env_bool(name: str, default: bool) -> bool:
    """Lee un interruptor booleano del entorno aceptando 1/true/yes/on en cualquier caja."""
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    # DeepSeek API Configuration
    deepseek_api_key: str = os.getenv("DEEPSEEK_API_KEY", "")
    deepseek_base_url: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    deepseek_model: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    # Catálogo de modelos cloud (formato `proveedor:modelo`). Sin CLOUD_LLM_MODEL, GPT6 Luna (ADR-016) si
    # OpenAI está configurado con ese modelo; si no, DeepSeek, para los despliegues que solo lo definen.
    cloud_llm_model: str = default_cloud_model()

    # OpenAI (proveedor compatible OpenAI). Se registra solo con el grupo completo de variables.
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    openai_model: str = os.getenv("OPENAI_MODEL", "")
    openai_input_cost_per_million_usd: Optional[float] = (
        float(os.getenv("OPENAI_INPUT_COST_PER_MILLION_USD"))
        if os.getenv("OPENAI_INPUT_COST_PER_MILLION_USD")
        else None
    )
    openai_output_cost_per_million_usd: Optional[float] = (
        float(os.getenv("OPENAI_OUTPUT_COST_PER_MILLION_USD"))
        if os.getenv("OPENAI_OUTPUT_COST_PER_MILLION_USD")
        else None
    )
    # Opcional (R7): tarifa de la entrada en caché; vacía = se cobra como entrada normal.
    openai_cached_input_cost_per_million_usd: Optional[float] = (
        float(os.getenv("OPENAI_CACHED_INPUT_COST_PER_MILLION_USD"))
        if os.getenv("OPENAI_CACHED_INPUT_COST_PER_MILLION_USD")
        else None
    )

    # Gemini (adaptador nativo). Se registra solo con el grupo completo de variables.
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_base_url: str = os.getenv(
        "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta"
    )
    gemini_model: str = os.getenv("GEMINI_MODEL", "")
    gemini_input_cost_per_million_usd: Optional[float] = (
        float(os.getenv("GEMINI_INPUT_COST_PER_MILLION_USD"))
        if os.getenv("GEMINI_INPUT_COST_PER_MILLION_USD")
        else None
    )
    gemini_output_cost_per_million_usd: Optional[float] = (
        float(os.getenv("GEMINI_OUTPUT_COST_PER_MILLION_USD"))
        if os.getenv("GEMINI_OUTPUT_COST_PER_MILLION_USD")
        else None
    )
    # Opcional (R7): tarifa de la entrada en caché; vacía = se cobra como entrada normal.
    gemini_cached_input_cost_per_million_usd: Optional[float] = (
        float(os.getenv("GEMINI_CACHED_INPUT_COST_PER_MILLION_USD"))
        if os.getenv("GEMINI_CACHED_INPUT_COST_PER_MILLION_USD")
        else None
    )

    # Nivel BACK: backend propio del sistema con modelo auto-hospedado (API compatible OpenAI: Ollama, vLLM, llama.cpp server)
    # Vacío = nivel no configurado; la jerarquía escala directamente a la Nube.
    back_llm_base_url: str = os.getenv("BACK_LLM_BASE_URL", "")
    back_llm_model: str = os.getenv("BACK_LLM_MODEL", "")
    back_llm_api_key: str = os.getenv("BACK_LLM_API_KEY", "not-needed")

    # Storage paths
    curriculum_data_dir: Path = BASE_DIR / "rag" / "curriculum_data"
    # Cada directorio admite su variable de entorno: la revisión con expertos usa uno vacío por sesión.
    bundles_storage_dir: Path = Path(
        os.getenv("BUNDLES_STORAGE_DIR") or str(BASE_DIR / "storage" / "bundles")
    )
    drafts_storage_dir: Path = Path(
        os.getenv("DRAFTS_STORAGE_DIR") or str(BASE_DIR / "storage" / "drafts")
    )
    materials_storage_dir: Path = Path(
        os.getenv("MATERIALS_STORAGE_DIR") or str(BASE_DIR / "storage" / "materials")
    )
    plans_storage_dir: Path = Path(
        os.getenv("PLANS_STORAGE_DIR") or str(BASE_DIR / "storage" / "plans")
    )
    # Imágenes de los espacios MEDIA de un borrador (ADR-015).
    media_storage_dir: Path = Path(
        os.getenv("MEDIA_STORAGE_DIR") or str(BASE_DIR / "storage" / "media")
    )
    # Cursos del docente con su código de clase y caminos asignados (D-03; PLAN-consumo-material.md, CM-D10).
    courses_storage_dir: Path = Path(
        os.getenv("COURSES_STORAGE_DIR") or str(BASE_DIR / "storage" / "courses")
    )

    # Material subido por el docente
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "100"))

    # Imágenes de los espacios MEDIA (ADR-015, B-O4): formatos PNG, JPEG y WebP; el límite por imagen, la
    # arista máxima y el presupuesto de imágenes por bundle caben dentro de los 400 MB de RNF-04.
    media_max_image_mb: int = int(os.getenv("MEDIA_MAX_IMAGE_MB", "5"))
    media_max_image_edge_px: int = int(os.getenv("MEDIA_MAX_IMAGE_EDGE_PX", "2048"))
    media_max_bundle_images_mb: int = int(os.getenv("MEDIA_MAX_BUNDLE_IMAGES_MB", "50"))
    # Generador de imágenes (ADR-015, B-O1). Sin OPENAI_IMAGE_MODEL el portal solo permite subir imágenes.
    # Las tarifas por defecto son las de gpt-image-2.5-sunburst leídas en la página oficial el 2026-11-08.
    openai_image_model: str = os.getenv("OPENAI_IMAGE_MODEL", "")
    openai_image_size: str = os.getenv("OPENAI_IMAGE_SIZE", "1024x1024")
    openai_image_quality: str = os.getenv("OPENAI_IMAGE_QUALITY", "low")
    openai_image_text_input_cost_per_million_usd: float = float(
        os.getenv("OPENAI_IMAGE_TEXT_INPUT_COST_PER_MILLION_USD", "5.0")
    )
    openai_image_output_cost_per_million_usd: float = float(
        os.getenv("OPENAI_IMAGE_OUTPUT_COST_PER_MILLION_USD", "30.0")
    )

    # Recuperación léxica (Nivel A) del material de referencia del docente
    material_rag_enabled: bool = _env_bool("MATERIAL_RAG_ENABLED", True)
    material_rag_top_k: int = int(os.getenv("MATERIAL_RAG_TOP_K", "2"))
    material_rag_chunk_chars: int = int(os.getenv("MATERIAL_RAG_CHUNK_CHARS", "1200"))
    material_rag_chunk_overlap: int = int(os.getenv("MATERIAL_RAG_CHUNK_OVERLAP", "150"))
    material_rag_max_chunks: int = int(os.getenv("MATERIAL_RAG_MAX_CHUNKS", "250"))
    material_rag_max_materials: int = int(os.getenv("MATERIAL_RAG_MAX_MATERIALS", "20"))
    material_rag_min_score_ratio: float = float(os.getenv("MATERIAL_RAG_MIN_SCORE_RATIO", "0.3"))
    material_rag_max_context_chars: int = int(os.getenv("MATERIAL_RAG_MAX_CONTEXT_CHARS", "2400"))
    material_rag_fallback_chars: int = int(os.getenv("MATERIAL_RAG_FALLBACK_CHARS", "6000"))
    material_rag_fallback_full: bool = _env_bool("MATERIAL_RAG_FALLBACK_FULL", True)
    material_rag_backend: str = os.getenv("MATERIAL_RAG_BACKEND", "lexical")

    # Validation & Regeneration settings
    max_regeneration_retries: int = int(os.getenv("MAX_REGENERATION_RETRIES", "3"))
    temperature: float = float(os.getenv("GENERATION_TEMPERATURE", "0.2"))
    # Si es falso, los clientes no envían parámetros de muestreo y rige el valor por defecto de cada
    # proveedor (regla SM-D8 del protocolo de selección de modelos; ADR-012).
    send_sampling_params: bool = _env_bool("SEND_SAMPLING_PARAMS", True)
    # Cota opcional de tokens de salida por llamada (incluye la materialización por nodo).
    # Vacío = se respeta el valor por defecto del proveedor.
    llm_max_tokens: Optional[int] = (
        int(os.getenv("LLM_MAX_TOKENS")) if os.getenv("LLM_MAX_TOKENS") else None
    )
    # Cotas por tipo de llamada (SM-D3 del protocolo de selección de modelos); vacías = `LLM_MAX_TOKENS`.
    llm_max_tokens_skeleton: Optional[int] = (
        int(os.getenv("LLM_MAX_TOKENS_SKELETON")) if os.getenv("LLM_MAX_TOKENS_SKELETON") else None
    )
    llm_max_tokens_node: Optional[int] = (
        int(os.getenv("LLM_MAX_TOKENS_NODE")) if os.getenv("LLM_MAX_TOKENS_NODE") else None
    )
    llm_max_tokens_feedback: Optional[int] = (
        int(os.getenv("LLM_MAX_TOKENS_FEEDBACK")) if os.getenv("LLM_MAX_TOKENS_FEEDBACK") else None
    )
    # Cota de seguridad de cada nivel en la reformulación que la app pide sola (regla 7 de ADR-017). Desde RN-D10
    # (2026-11-30) la llamada no se corta a los 8 s: cortarla paga el modelo sin entregar el texto. La cota solo
    # protege de una conexión colgada; el cliente de OpenAI la aplica a cada fase (conexión, lectura, escritura), no al
    # total de la llamada.
    reformulation_timeout_seconds: float = float(os.getenv("REFORMULATION_TIMEOUT_SECONDS", "30"))
    # La regeneración edita una versión existente: se busca la mínima variación posible.
    regeneration_temperature: float = float(os.getenv("REGENERATION_TEMPERATURE", "0.0"))

    # Contenido enriquecido declarativo (visualizaciones). Si está desactivado, el prompt de
    # materialización pide omitir `rich_content`; la validación sigue aceptándolo.
    rich_content_enabled: bool = _env_bool("RICH_CONTENT_ENABLED", True)
    # Versión del prompt de nodo (ADR-012, ADR-014, ADR-018): node-v5 (valores de los marcadores de las
    # plantillas), node-v4 (bloques con intervalos sin cota, B-D16), node-v3 (bloques; la del banco de la
    # selección de modelos), node-v2 (texto libre) o node-v1 (texto libre; A/B de cec8273).
    node_prompt_version: str = os.getenv("NODE_PROMPT_VERSION", "node-v5")
    # Versión del prompt de esqueleto (ADR-012): skeleton-v2 (regla de nodos de apoyo, FINDINGS-nodos-de-apoyo.md)
    # o skeleton-v1 (la del A/B del 2026-10-22, la selección de modelos y la réplica con Luna).
    skeleton_prompt_version: str = os.getenv("SKELETON_PROMPT_VERSION", "skeleton-v2")
    # Versión del prompt de generación en una sola llamada (ADR-012): bundle-v2 (con el bloque CONTRATO DE SALIDA,
    # adenda C del protocolo de evaluación) o bundle-v1 (sin él; A/B del 2026-10-22, réplica y corrida confirmatoria
    # con GPT6 Luna).
    generation_prompt_version: str = os.getenv("GENERATION_PROMPT_VERSION", "bundle-v2")

    def max_tokens_for(self, call_type: str) -> Optional[int]:
        """Cota de salida de un tipo de llamada (`skeleton`, `node` o `feedback`); sin cota propia rige `LLM_MAX_TOKENS`."""
        specific = {
            "skeleton": self.llm_max_tokens_skeleton,
            "node": self.llm_max_tokens_node,
            "feedback": self.llm_max_tokens_feedback,
        }.get(call_type)
        return specific if specific is not None else self.llm_max_tokens

    def ensure_directories(self):
        self.curriculum_data_dir.mkdir(parents=True, exist_ok=True)
        self.bundles_storage_dir.mkdir(parents=True, exist_ok=True)
        self.drafts_storage_dir.mkdir(parents=True, exist_ok=True)
        self.materials_storage_dir.mkdir(parents=True, exist_ok=True)
        self.plans_storage_dir.mkdir(parents=True, exist_ok=True)
        self.media_storage_dir.mkdir(parents=True, exist_ok=True)
        self.courses_storage_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
