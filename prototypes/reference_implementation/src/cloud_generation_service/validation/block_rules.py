"""
Reglas del cuerpo por bloques (ADR-014) compartidas por la materialización, la regeneración y la
edición manual.

* `prepare_model_payload`: antes de validar la salida de un modelo, asigna `block_id` (el modelo no
  decide la identidad) y deriva `text_content` y `assessment_rubric` de los bloques. Sin versión previa
  la numeración es por posición; en la regeneración se aplica la regla de la edición manual (B-O6).
* `restore_media_assets`: en la regeneración, devuelve a cada espacio MEDIA conservado el archivo que
  tenía en la versión previa (el modelo nunca lo recibe).
* `block_errors`: secuencia admitida por tipo de artefacto y prohibiciones del contrato.
* `normalize_teacher_blocks`: en la edición manual conserva los `block_id` conocidos, numera los nuevos,
  vuelve a derivar los campos de compatibilidad e impide cambiar archivos de medios por esta vía.
* `resolve_block_ids`: la regla de identidad que comparten la regeneración y la edición manual.

El servidor nunca reordena ni completa la secuencia del modelo: una violación vuelve al bucle de
reparación con un mensaje que nombra la regla.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Collection, Dict, Iterator, List, Optional, Sequence, Set, Tuple

from pydantic import TypeAdapter, ValidationError

from src.shared.models import (
    ArtifactBlock,
    ArtifactType,
    EducationalArtifact,
    LearningPathBundle,
    MediaBlock,
    StepsBlock,
    TextBlock,
    derive_assessment_rubric,
    derive_text_content,
)

_BLOCKS_ADAPTER = TypeAdapter(List[ArtifactBlock])
_MIN_DERIVED_TEXT = 10
# Marcador para que un error en los bloques no aparezca además como error de `text_content`: el
# artefacto se rechaza por los bloques, así que este texto nunca se conserva.
_PLACEHOLDER_TEXT = "Texto derivado de los bloques."


def block_id_for(artifact_id: str, number: int) -> str:
    return f"{artifact_id}_b{number:02d}"


def resolve_block_ids(
    artifact_id: str, proposed: Sequence[Any], known: Collection[str]
) -> List[str]:
    """
    Identidad de los bloques de un artefacto frente a su versión previa.

    Un `block_id` propuesto se conserva si ya existía en ese artefacto y no aparece antes en la lista;
    cualquier otro (bloque nuevo, identificador repetido, ajeno o inventado) recibe el siguiente número
    libre después del mayor conocido. Sin versión previa (`known` vacío) la numeración es por posición.
    """
    numbers = [_block_number(artifact_id, block_id) for block_id in known]
    next_number = max([number for number in numbers if number is not None], default=0) + 1
    kept: Set[str] = set()
    resolved: List[str] = []
    for block_id in proposed:
        if isinstance(block_id, str) and block_id in known and block_id not in kept:
            kept.add(block_id)
            resolved.append(block_id)
        else:
            resolved.append(block_id_for(artifact_id, next_number))
            next_number += 1
    return resolved


def known_block_ids(bundle: Optional[LearningPathBundle]) -> Dict[str, Set[str]]:
    """`block_id` de cada artefacto de un bundle, por `artifact_id`."""
    if bundle is None:
        return {}
    return {
        artifact.artifact_id: {block.block_id for block in artifact.content_payload.blocks or [] if block.block_id}
        for node in bundle.nodes
        for artifact in node.artifacts
    }


# ---------------------------------------------------------------------------
# Secuencias admitidas por tipo de artefacto (ADR-014, decisión 4)
# ---------------------------------------------------------------------------

def block_token(block: Any) -> str:
    """Clase del bloque tal como la usan las secuencias: `TEXT:<rol>`, `MEDIA:<tipo>` o la clase."""
    if isinstance(block, TextBlock):
        return f"TEXT:{block.role.value}"
    if isinstance(block, MediaBlock):
        return f"MEDIA:{block.media_kind.value}"
    return block.kind


# Cada secuencia se compara contra los tokens unidos por espacios y con un espacio final.
_LAYOUT_RULES: Dict[ArtifactType, Tuple[re.Pattern, str]] = {
    ArtifactType.THEORETICAL_EXPLANATION: (
        re.compile(r"^(TEXT:INTRO )?((TEXT:DEFINITION|TEXT:EXPLANATION|VISUAL|MEDIA:IMAGE) )+(TEXT:SUMMARY )?$"),
        "TEXT(INTRO)? → (TEXT(DEFINITION) | TEXT(EXPLANATION) | VISUAL | MEDIA(IMAGE))+ → TEXT(SUMMARY)?",
    ),
    ArtifactType.CONTEXTUAL_ANALOGY: (
        re.compile(r"^TEXT:CONTEXT ((VISUAL|MEDIA:IMAGE) )?TEXT:EXPLANATION $"),
        "TEXT(CONTEXT) → (VISUAL | MEDIA(IMAGE))? → TEXT(EXPLANATION)",
    ),
    ArtifactType.WORKED_EXAMPLE: (
        re.compile(r"^TEXT:PROBLEM (VISUAL )?STEPS (TEXT:COMMON_MISTAKE )?(TEXT:SUMMARY )?$"),
        "TEXT(PROBLEM) → VISUAL? → STEPS → TEXT(COMMON_MISTAKE)? → TEXT(SUMMARY)?",
    ),
    ArtifactType.PRACTICE_EXERCISE: (
        re.compile(r"^TEXT:PROBLEM (VISUAL )?QUESTION $"),
        "TEXT(PROBLEM) → VISUAL? → QUESTION",
    ),
    ArtifactType.FORMATIVE_ASSESSMENT: (
        re.compile(r"^((TEXT:[A-Z_]+|VISUAL) )*QUESTION $"),
        "(TEXT | VISUAL)* → QUESTION",
    ),
    ArtifactType.VIDEO_LESSON: (
        re.compile(r"^TEXT:[A-Z_]+ MEDIA:VIDEO $"),
        "TEXT → MEDIA(VIDEO)",
    ),
}


def layout_rule(artifact_type: ArtifactType) -> str:
    """Secuencia admitida, en la notación que se muestra al modelo y al docente."""
    return _LAYOUT_RULES[artifact_type][1]


def block_errors(artifact: EducationalArtifact, *, from_model: bool) -> List[str]:
    """Errores del cuerpo por bloques de un artefacto; lista vacía si no tiene bloques."""
    payload = artifact.content_payload
    blocks = payload.blocks
    if not blocks:
        return []

    prefix = f"Artefacto '{artifact.artifact_id}'"
    errors: List[str] = []

    if payload.rich_content is not None:
        errors.append(
            f"{prefix}: no puede traer 'blocks' y 'rich_content' a la vez; la visualización va en un bloque VISUAL."
        )

    tokens = [block_token(block) for block in blocks]
    pattern, rule = _LAYOUT_RULES[artifact.artifact_type]
    if not pattern.match("".join(f"{token} " for token in tokens)):
        sequence = ", ".join(f"{index}:{token}" for index, token in enumerate(tokens))
        errors.append(
            f"{prefix}: la secuencia de bloques [{sequence}] no cumple la regla de "
            f"{artifact.artifact_type.value}: {rule}."
        )

    if artifact.artifact_type == ArtifactType.THEORETICAL_EXPLANATION and not any(
        token in ("TEXT:DEFINITION", "TEXT:EXPLANATION") for token in tokens
    ):
        errors.append(f"{prefix}: una explicación teórica requiere al menos un bloque DEFINITION o EXPLANATION.")

    for index, block in enumerate(blocks):
        label = f"{prefix}, bloque {index}"
        if (
            artifact.artifact_type == ArtifactType.WORKED_EXAMPLE
            and isinstance(block, StepsBlock)
            and not (block.final_answer or "").strip()
        ):
            errors.append(f"{label}: los pasos de un ejemplo resuelto requieren 'final_answer'.")
        if from_model and isinstance(block, MediaBlock) and block.asset is not None:
            errors.append(
                f"{label}: un espacio MEDIA no puede traer 'asset'; el archivo lo agrega el servidor "
                "cuando el docente genera o sube un medio."
            )
    return errors


# ---------------------------------------------------------------------------
# Salida del modelo: identidad y campos derivados
# ---------------------------------------------------------------------------

def _artifact_dicts(payload: Dict[str, Any]) -> Iterator[Dict[str, Any]]:
    """Artefactos de una salida de nodo (`artifacts`) o de un bundle completo (`nodes[].artifacts`)."""
    groups = [payload.get("artifacts")]
    for node in payload.get("nodes") or []:
        if isinstance(node, dict):
            groups.append(node.get("artifacts"))
    for group in groups:
        for artifact in group or []:
            if isinstance(artifact, dict) and isinstance(artifact.get("content_payload"), dict):
                yield artifact


def prepare_model_payload(
    payload: Dict[str, Any], previous: Optional[LearningPathBundle] = None
) -> Tuple[Dict[str, Any], List[str], List[str]]:
    """
    Prepara la salida de un modelo con bloques antes de validarla.

    Devuelve `(payload, advertencias, errores)`. No modifica el diccionario recibido. Sin `previous`, los
    `block_id` del modelo se descartan y se asignan por posición. Con `previous` (regeneración) se aplica
    `resolve_block_ids`: un bloque que conserva su identificador de la versión previa lo mantiene, así el
    diff por bloques muestra solo los cambios reales. Si los bloques son válidos, `text_content` y
    `assessment_rubric` se reemplazan por los derivados.
    """
    prepared = copy.deepcopy(payload)
    known = known_block_ids(previous)
    warnings: List[str] = []
    errors: List[str] = []
    for artifact in _artifact_dicts(prepared):
        content = artifact["content_payload"]
        raw_blocks = content.get("blocks")
        if not isinstance(raw_blocks, list) or not raw_blocks:
            continue
        artifact_id = str(artifact.get("artifact_id") or "artefacto")

        proposed = [block.get("block_id") if isinstance(block, dict) else None for block in raw_blocks]
        resolved = resolve_block_ids(artifact_id, proposed, known.get(artifact_id, set()))
        if any(old is not None and old != new for old, new in zip(proposed, resolved)):
            warnings.append(f"Se reemplazaron los block_id propuestos por el modelo en '{artifact_id}'.")
        for block, block_id in zip(raw_blocks, resolved):
            if isinstance(block, dict):
                block["block_id"] = block_id

        try:
            blocks = _BLOCKS_ADAPTER.validate_python(raw_blocks)
        except ValidationError:
            # Los errores de los bloques los informa la validación completa del payload.
            if len(str(content.get("text_content") or "").strip()) < _MIN_DERIVED_TEXT:
                content["text_content"] = _PLACEHOLDER_TEXT
            continue

        text = derive_text_content(blocks)
        if len(text) < _MIN_DERIVED_TEXT:
            errors.append(
                f"Artefacto '{artifact_id}': el texto de los bloques debe sumar al menos "
                f"{_MIN_DERIVED_TEXT} caracteres útiles."
            )
            content["text_content"] = _PLACEHOLDER_TEXT
        else:
            content["text_content"] = text
        rubric = derive_assessment_rubric(blocks)
        content["assessment_rubric"] = rubric.model_dump(mode="json") if rubric else None
    return prepared, warnings, errors


def bundle_block_errors(bundle: LearningPathBundle, *, from_model: bool) -> List[str]:
    return [
        error
        for node in bundle.nodes
        for artifact in node.artifacts
        for error in block_errors(artifact, from_model=from_model)
    ]


def validate_model_bundle(
    validator: Any, payload: Dict[str, Any], previous: Optional[LearningPathBundle] = None
):
    """
    `validate_fn` para el bucle de generación de bundles completos (camino de un solo paso y
    regeneración): prepara los bloques del modelo y añade las reglas de secuencia. La regeneración pasa
    la versión vigente en `previous` para conservar la identidad de los bloques.
    """
    prepared, _, prep_errors = prepare_model_payload(payload, previous)
    is_valid, bundle, errors = validator.validate_payload(prepared)
    if not is_valid or bundle is None:
        return False, None, prep_errors + errors
    errors = prep_errors + bundle_block_errors(bundle, from_model=True)
    if errors:
        return False, None, errors
    return True, bundle, []


def restore_media_assets(
    candidate: LearningPathBundle,
    previous: LearningPathBundle,
    replaceable_asset_ids: Optional[Collection[str]] = None,
) -> List[str]:
    """
    Devuelve el archivo a los espacios MEDIA que la regeneración conservó.

    El bundle que recibe el modelo no lleva `asset` (el modelo no puede escribirlo); aquí se vuelve a
    unir por `block_id` cuando el espacio sigue en el mismo artefacto con el mismo `media_kind`. Modifica
    `candidate` y devuelve los `block_id` restaurados. Según ADR-015 §7, una imagen generada por IA
    (`replaceable_asset_ids`) no se devuelve: el espacio nuevo empieza vacío; la del docente sí se conserva.
    """
    previous_media: Dict[Tuple[str, str], MediaBlock] = {
        (artifact.artifact_id, block.block_id): block
        for node in previous.nodes
        for artifact in node.artifacts
        for block in artifact.content_payload.blocks or []
        if isinstance(block, MediaBlock)
        and block.asset is not None
        and block.block_id
        and block.asset.asset_id not in (replaceable_asset_ids or ())
    }
    restored: List[str] = []
    if not previous_media:
        return restored
    for node in candidate.nodes:
        for artifact in node.artifacts:
            for block in artifact.content_payload.blocks or []:
                before = previous_media.get((artifact.artifact_id, block.block_id or ""))
                if (
                    isinstance(block, MediaBlock)
                    and before is not None
                    and block.asset is None
                    and block.media_kind == before.media_kind
                ):
                    block.asset = before.asset.model_copy(deep=True)
                    restored.append(block.block_id)
    return restored


# ---------------------------------------------------------------------------
# Edición manual del docente
# ---------------------------------------------------------------------------

def normalize_teacher_blocks(edited: LearningPathBundle, previous: LearningPathBundle) -> LearningPathBundle:
    """
    Devuelve una copia del bundle editado con identidad y campos derivados normalizados.

    Un `block_id` que ya existía en ese artefacto se conserva; cualquier otro (bloque nuevo o
    identificador provisional del cliente) se reemplaza por el siguiente número libre. El `asset` de un
    espacio MEDIA no se puede agregar ni cambiar por la edición manual (lo gestiona ADR-015).
    """
    result = edited.model_copy(deep=True)
    previous_blocks: Dict[str, Dict[str, Any]] = {
        artifact.artifact_id: {block.block_id: block for block in artifact.content_payload.blocks or []}
        for node in previous.nodes
        for artifact in node.artifacts
    }
    for node in result.nodes:
        for artifact in node.artifacts:
            payload = artifact.content_payload
            if not payload.blocks:
                continue
            known = previous_blocks.get(artifact.artifact_id, {})
            resolved = resolve_block_ids(
                artifact.artifact_id, [block.block_id for block in payload.blocks], known.keys()
            )
            for block, block_id in zip(payload.blocks, resolved):
                block.block_id = block_id
                if isinstance(block, MediaBlock):
                    before = known.get(block.block_id)
                    before_asset = before.asset if isinstance(before, MediaBlock) else None
                    if block.asset != before_asset:
                        raise ValueError(
                            f"El archivo del espacio de medio '{block.block_id}' no se puede cambiar con la "
                            "edición manual."
                        )
            payload.text_content = derive_text_content(payload.blocks)
            payload.assessment_rubric = derive_assessment_rubric(payload.blocks)
    return result


def _block_number(artifact_id: str, block_id: Optional[str]) -> Optional[int]:
    prefix = f"{artifact_id}_b"
    if block_id and block_id.startswith(prefix) and block_id[len(prefix):].isdigit():
        return int(block_id[len(prefix):])
    return None


__all__ = [
    "block_errors",
    "block_id_for",
    "block_token",
    "bundle_block_errors",
    "layout_rule",
    "normalize_teacher_blocks",
    "known_block_ids",
    "prepare_model_payload",
    "resolve_block_ids",
    "restore_media_assets",
    "validate_model_bundle",
]
