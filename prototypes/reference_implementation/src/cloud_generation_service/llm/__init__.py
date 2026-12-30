"""
Módulo de integración con LLMs y plantillas de prompts instruccionales.

La orquestación depende de `TextGenerationClient` y del `ModelCatalog`; los adaptadores concretos se
construyen con `build_text_client` (ADR-010).
"""

from .base import MalformedStructuredResponseError, TextGenerationClient, parse_structured_content
from .client_factory import build_text_client
from .gemini_client import GeminiClient
from .model_catalog import (
    ModelCatalog,
    ModelDescriptor,
    ProviderKind,
    UnknownModelError,
)
from .openai_compatible_client import OpenAICompatibleClient, UnavailableTextClient
from .prompt_templates import (
    PROMPT_VERSION_GENERATION,
    PROMPT_VERSION_REGENERATION,
    SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT,
    build_generation_messages,
)
from .video_brief_prompt import PROMPT_VERSION_VIDEO_BRIEF
from .skeleton_prompt import (
    FEW_SHOT_SKELETON_EXAMPLE,
    PROMPT_VERSION_SKELETON,
    SYSTEM_SKELETON_DESIGNER_PROMPT,
    build_skeleton_messages,
)
from .node_prompt import (
    FEW_SHOT_NODE_EXAMPLE,
    PROMPT_VERSION_NODE,
    SYSTEM_NODE_MATERIALIZER_PROMPT,
    build_node_messages,
)
from .prompt_registry import PROMPTS, PromptSpec, prompt_metadata, prompt_sha256

__all__ = [
    "TextGenerationClient",
    "MalformedStructuredResponseError",
    "parse_structured_content",
    "OpenAICompatibleClient",
    "UnavailableTextClient",
    "GeminiClient",
    "build_text_client",
    "ModelCatalog",
    "ModelDescriptor",
    "ProviderKind",
    "UnknownModelError",
    "build_generation_messages",
    "SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT",
    "build_skeleton_messages",
    "SYSTEM_SKELETON_DESIGNER_PROMPT",
    "FEW_SHOT_SKELETON_EXAMPLE",
    "PROMPT_VERSION_SKELETON",
    "build_node_messages",
    "SYSTEM_NODE_MATERIALIZER_PROMPT",
    "FEW_SHOT_NODE_EXAMPLE",
    "PROMPT_VERSION_NODE",
    "PROMPT_VERSION_GENERATION",
    "PROMPT_VERSION_REGENERATION",
    "PROMPT_VERSION_VIDEO_BRIEF",
    "PROMPTS",
    "PromptSpec",
    "prompt_metadata",
    "prompt_sha256",
]
