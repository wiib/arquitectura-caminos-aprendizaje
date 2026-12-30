"""
Registro de prompts: identificador, versión y huella SHA-256 de cada superficie de generación.

Cada llamada al modelo registra `prompt_id`, `prompt_version` y `prompt_sha256` en sus métricas, para que
toda corrida sea atribuible a un texto de prompt exacto (PLAN-prompt-registry.md, ADR-012). El manifiesto
`docs/04_llm_contracts/prompt_registry.json` guarda la versión y la huella vigentes de cada prompt; una prueba
falla si el texto cambia sin subir la versión.

La huella se calcula sobre los mensajes que produce cada constructor con entradas canónicas fijas, no sobre
las constantes sueltas: así cubre también el texto de las plantillas del mensaje de usuario y del envoltorio
del material docente. Cada superficie se renderiza en una variante completa (todos los bloques opcionales
presentes) y una mínima (ninguno), y el resultado se serializa como JSON canónico (UTF-8, claves ordenadas,
sin espacios). Un cambio de serialización de los modelos que altere el texto enviado también cambia la huella,
porque cambia el prompt.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Dict, List, Optional, Tuple

from src.shared.models import FeedbackCorrectionRequest, FeedbackReformulationRequest, PathSkeleton

from ..feedback.correction_prompt import (
    PROMPT_ID_FEEDBACK_CORRECTION,
    PROMPT_VERSION_FEEDBACK_CORRECTION,
    build_correction_messages,
)
from ..feedback.reformulation_prompt import (
    PROMPT_ID_FEEDBACK_REFORMULATION,
    PROMPT_VERSION_FEEDBACK_REFORMULATION,
    build_reformulation_messages,
)

from .image_prompt import IMAGE_PROMPT_VERSION, build_image_prompt
from .node_prompt import NODE_PROMPT_VERSIONS, PROMPT_VERSION_NODE, build_node_messages
from .prompt_templates import (
    GENERATION_PROMPT_VERSIONS,
    PROMPT_VERSION_GENERATION,
    PROMPT_VERSION_REGENERATION,
    build_generation_messages,
    build_regeneration_messages,
)
from .skeleton_prompt import PROMPT_VERSION_SKELETON, SKELETON_PROMPT_VERSIONS, build_skeleton_messages
from .video_brief_prompt import PROMPT_VERSION_VIDEO_BRIEF, build_video_brief_messages

Messages = List[Dict[str, str]]

PROMPT_ID_SKELETON = "cloud.skeleton"
PROMPT_ID_NODE = "cloud.node"
PROMPT_ID_GENERATION = "cloud.generation"
PROMPT_ID_REGENERATION = "cloud.regeneration"
PROMPT_ID_VIDEO_BRIEF = "cloud.video_brief"
PROMPT_ID_IMAGE = "cloud.image"


@dataclass(frozen=True)
class PromptSpec:
    """Prompt registrado: identificador estable, versión semántica y renderizado canónico."""

    prompt_id: str
    version: str
    render: Callable[[], List[Messages]]


def fingerprint(renders: List[Messages]) -> str:
    """SHA-256 del JSON canónico de los mensajes renderizados."""
    canonical = json.dumps(renders, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ entradas canónicas
# Valores fijos y neutros: solo existen para producir siempre el mismo texto. Cambiarlos cambia todas las
# huellas, así que se tratan como parte de la definición de la huella y no se editan.

_CANONICAL_RAG = {
    "retrieved_fragments": [
        {
            "curriculum_standard_code": "CANON.1",
            "official_source": "Fuente canónica",
            "content_text": "Contenido curricular canónico.",
            "documented_misconceptions": ["Error canónico"],
        }
    ]
}
_EMPTY_RAG: Dict[str, list] = {"retrieved_fragments": []}

_REQUEST = {
    "subject": "AREA_CANONICA",
    "grade_level": "NIVEL_CANONICO",
    "learning_objective": "Objetivo de aprendizaje canónico.",
    "bloom_target": "BLOOM_CANONICO",
}

_CANONICAL_PLAN = {
    "plan_id": "00000000-0000-4000-8000-000000000000",
    "version": 1,
    "curriculum_metadata": {
        "title": "Plan canónico",
        "subject": "MATHEMATICS",
        "target_level": "EGB_SUPERIOR_9NO",
        "learning_objective": "Objetivo de aprendizaje canónico.",
        "bloom_target": "APPLY",
        "rag_source_references": ["CANON.1"],
    },
    "nodes": [
        {
            "node_id": "node_a",
            "title": "Nodo canónico A",
            "node_type": "STANDARD",
            "bloom_level": "UNDERSTAND",
            "concept_key": "canon_a",
            "mastery_threshold": 0.7,
            "rationale": "Justificación canónica del nodo A.",
            "planned_artifacts": [
                {
                    "artifact_id": "art_a_1",
                    "artifact_type": "THEORETICAL_EXPLANATION",
                    "purpose": "Propósito canónico del artefacto A1.",
                }
            ],
        },
        {
            "node_id": "node_b",
            "title": "Nodo canónico B",
            "node_type": "STANDARD",
            "bloom_level": "APPLY",
            "concept_key": "canon_b",
            "mastery_threshold": 0.7,
            "rationale": "Justificación canónica del nodo B.",
            "planned_artifacts": [
                {
                    "artifact_id": "art_b_1",
                    "artifact_type": "FORMATIVE_ASSESSMENT",
                    "purpose": "Propósito canónico del artefacto B1.",
                }
            ],
        },
    ],
    "edges": [{"source_node_id": "node_a", "target_node_id": "node_b", "edge_type": "PREREQUISITE"}],
}


def _skeleton_renderer(version: str) -> Callable[[], List[Messages]]:
    def render() -> List[Messages]:
        return [
            build_skeleton_messages(
                **_REQUEST,
                rag_context=_CANONICAL_RAG,
                teacher_reference_text="Material docente canónico.",
                requested_artifact_types=["FORMATIVE_ASSESSMENT"],
                prompt_version=version,
            ),
            build_skeleton_messages(**_REQUEST, rag_context=_EMPTY_RAG, prompt_version=version),
        ]

    return render


def _node_renderer(version: str) -> Callable[[], List[Messages]]:
    def render() -> List[Messages]:
        plan = PathSkeleton.model_validate(_CANONICAL_PLAN)
        return [
            build_node_messages(
                plan,
                "node_b",
                _CANONICAL_RAG,
                teacher_instructions="Instrucción docente canónica.",
                teacher_reference_text="Material docente canónico.",
                rich_content_enabled=True,
                prompt_version=version,
            ),
            build_node_messages(plan, "node_a", _EMPTY_RAG, rich_content_enabled=False, prompt_version=version),
        ]

    return render


_render_node = _node_renderer(PROMPT_VERSION_NODE)


def _generation_renderer(version: str) -> Callable[[], List[Messages]]:
    def render() -> List[Messages]:
        return [
            build_generation_messages(
                **_REQUEST,
                rag_context=_CANONICAL_RAG,
                teacher_reference_text="Material docente canónico.",
                teacher_instructions="Instrucción docente canónica.",
                requested_artifact_types=["FORMATIVE_ASSESSMENT"],
                prompt_version=version,
            ),
            build_generation_messages(**_REQUEST, rag_context=_EMPTY_RAG, prompt_version=version),
        ]

    return render


_render_generation = _generation_renderer(PROMPT_VERSION_GENERATION)


def _render_regeneration() -> List[Messages]:
    bundle = {"bundle_id": "canonico", "nodes": []}
    return [
        build_regeneration_messages(
            current_bundle=bundle,
            teacher_instructions="Instrucción docente canónica.",
            **_REQUEST,
            rag_context=_CANONICAL_RAG,
            teacher_reference_text="Material docente canónico.",
            requested_artifact_types=["FORMATIVE_ASSESSMENT"],
            scope_note="Ámbito canónico.\n\n",
        ),
        build_regeneration_messages(
            current_bundle=bundle,
            teacher_instructions="Instrucción docente canónica.",
            **_REQUEST,
            rag_context=_EMPTY_RAG,
        ),
    ]


def _render_video_brief() -> List[Messages]:
    request = {
        "node_title": "Nodo canónico",
        "concept_key": "canon_a",
        "bloom_level": "APPLY",
        "learning_objective": "Objetivo de aprendizaje canónico.",
    }
    return [
        build_video_brief_messages(
            **request,
            context_text="Contenido canónico del nodo.",
            teacher_instructions="Instrucción docente canónica.",
            max_duration_seconds=120,
        ),
        build_video_brief_messages(**request),
    ]


def _render_image() -> List[Messages]:
    """El proveedor de imágenes recibe un solo texto; se registra como un mensaje de usuario."""
    prompt = build_image_prompt(
        "Descripción canónica de la imagen.", "Propósito canónico.", "Nodo canónico", "NIVEL_CANONICO"
    )
    return [[{"role": "user", "content": prompt}]]


def _render_feedback_correction() -> List[Messages]:
    """Variante completa (desarrollo, error diagnosticado, tercer intento) y mínima (sin ellos, primer intento)."""
    common = {
        "class_code": "CANON1",
        "exercise_text": "Ejercicio canónico.",
        "correct_answer": "Respuesta canónica",
        "student_answer": "Respuesta canónica del estudiante",
        "teacher_message": "Mensaje canónico del docente.",
        "is_correct": False,
    }
    full = FeedbackCorrectionRequest(
        **common,
        student_work="Paso canónico 1\nPaso canónico 2",
        diagnosed_error="error canónico",
        attempt_number=3,
        target_tone="DIRECT_GUIDANCE",
    )
    minimal = FeedbackCorrectionRequest(**common, attempt_number=1)
    return [build_correction_messages(full), build_correction_messages(minimal)]


def _render_feedback_reformulation() -> List[Messages]:
    """Variante incorrecta (tercer intento, guía directa) y correcta (primer intento, ánimo)."""
    common = {"class_code": "CANON1", "teacher_message": "Mensaje canónico del docente."}
    incorrect = FeedbackReformulationRequest(
        **common, is_correct=False, attempt_number=3, target_tone="DIRECT_GUIDANCE"
    )
    correct = FeedbackReformulationRequest(**common, is_correct=True, attempt_number=1)
    return [build_reformulation_messages(incorrect), build_reformulation_messages(correct)]


PROMPTS: Dict[str, PromptSpec] = {
    spec.prompt_id: spec
    for spec in (
        PromptSpec(PROMPT_ID_SKELETON, PROMPT_VERSION_SKELETON, _skeleton_renderer(PROMPT_VERSION_SKELETON)),
        PromptSpec(PROMPT_ID_NODE, PROMPT_VERSION_NODE, _render_node),
        PromptSpec(PROMPT_ID_GENERATION, PROMPT_VERSION_GENERATION, _render_generation),
        PromptSpec(PROMPT_ID_REGENERATION, PROMPT_VERSION_REGENERATION, _render_regeneration),
        PromptSpec(PROMPT_ID_VIDEO_BRIEF, PROMPT_VERSION_VIDEO_BRIEF, _render_video_brief),
        PromptSpec(PROMPT_ID_IMAGE, IMAGE_PROMPT_VERSION, _render_image),
        PromptSpec(PROMPT_ID_FEEDBACK_CORRECTION, PROMPT_VERSION_FEEDBACK_CORRECTION, _render_feedback_correction),
        PromptSpec(
            PROMPT_ID_FEEDBACK_REFORMULATION, PROMPT_VERSION_FEEDBACK_REFORMULATION, _render_feedback_reformulation
        ),
    )
}


# Versiones seleccionables además de la vigente: se conservan para reproducir corridas anteriores.
PROMPT_VERSIONS: Dict[Tuple[str, str], PromptSpec] = {
    **{(spec.prompt_id, spec.version): spec for spec in PROMPTS.values()},
    **{
        (PROMPT_ID_NODE, version): PromptSpec(PROMPT_ID_NODE, version, _node_renderer(version))
        for version in NODE_PROMPT_VERSIONS
    },
    **{
        (PROMPT_ID_SKELETON, version): PromptSpec(PROMPT_ID_SKELETON, version, _skeleton_renderer(version))
        for version in SKELETON_PROMPT_VERSIONS
    },
    **{
        (PROMPT_ID_GENERATION, version): PromptSpec(PROMPT_ID_GENERATION, version, _generation_renderer(version))
        for version in GENERATION_PROMPT_VERSIONS
    },
}


def _spec(prompt_id: str, version: Optional[str]) -> PromptSpec:
    if version is None:
        return PROMPTS[prompt_id]
    try:
        return PROMPT_VERSIONS[(prompt_id, version)]
    except KeyError:
        raise KeyError(f"El prompt '{prompt_id}' no tiene registrada la versión '{version}'.") from None


@lru_cache(maxsize=None)
def prompt_sha256(prompt_id: str, version: Optional[str] = None) -> str:
    """Huella del prompt registrado (la versión vigente si no se indica otra); una vez por proceso."""
    return fingerprint(_spec(prompt_id, version).render())


def prompt_metadata(prompt_id: str, version: Optional[str] = None) -> Dict[str, str]:
    """Campos que cada llamada agrega a sus métricas."""
    spec = _spec(prompt_id, version)
    return {
        "prompt_id": spec.prompt_id,
        "prompt_version": spec.version,
        "prompt_sha256": prompt_sha256(prompt_id, spec.version),
    }


__all__ = [
    "PromptSpec",
    "PROMPTS",
    "PROMPT_VERSIONS",
    "PROMPT_ID_SKELETON",
    "PROMPT_ID_NODE",
    "PROMPT_ID_GENERATION",
    "PROMPT_ID_REGENERATION",
    "PROMPT_ID_VIDEO_BRIEF",
    "PROMPT_ID_IMAGE",
    "fingerprint",
    "prompt_metadata",
    "prompt_sha256",
]
