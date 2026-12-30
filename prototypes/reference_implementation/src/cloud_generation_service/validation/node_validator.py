"""
Validación semántica de la materialización de un nodo.

El modelo solo aporta contenido. El servidor comprueba que el nodo y el conjunto exacto de
artefactos coincidan con el esqueleto aprobado, aplica las reglas pedagógicas del contrato y
normaliza los campos que nunca puede decidir el modelo (origen, media de video e identidad de los
bloques, cuyo `text_content` y `assessment_rubric` se derivan en el servidor; ADR-014).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import re

from pydantic import BaseModel, ValidationError

from src.shared.models import (
    ArtifactType,
    ContentOrigin,
    EducationalArtifact,
    NodeArtifactsPayload,
    QuestionBlock,
    SkeletonNode,
)

from .block_rules import block_errors, layout_rule, prepare_model_payload

ALLOWED_TEMPLATE_PLACEHOLDERS = frozenset(
    {"student_error", "rule", "guiding_question", "concept"}
)
_HINTS_REQUIRED_TYPES = frozenset(
    {ArtifactType.PRACTICE_EXERCISE, ArtifactType.FORMATIVE_ASSESSMENT}
)
_PLACEHOLDER_PATTERN = re.compile(r"\{([^{}]+)\}")
# Marcadores cuyo valor va en content_payload.feedback_variables; {student_error} sale de cada distractor.
_PAYLOAD_VARIABLES = frozenset({"rule", "guiding_question", "concept"})
_MIN_TEXT_LENGTH = 10
_MIN_TEMPLATE_LENGTH = 10


class NodeGenerationExhaustedError(Exception):
    """El modelo agotó los reintentos sin materializar un nodo válido."""


def _as_payload(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, BaseModel):
        return payload.model_dump(mode="json")
    if isinstance(payload, dict):
        return payload
    raise TypeError("El payload del nodo debe ser un diccionario o un modelo Pydantic.")


def _pydantic_errors(exc: ValidationError) -> List[str]:
    return [
        f"Error Pydantic en '{'.'.join(str(part) for part in item['loc'])}': {item['msg']}"
        for item in exc.errors()
    ]


def _clean(value: Optional[str]) -> str:
    return (value or "").strip()


class NodeArtifactValidator:
    """
    Valida la salida de un nodo contra su especificación del esqueleto.

    Devuelve ``(is_valid, payload_normalizado, errores, advertencias)``. El payload normalizado
    conserva el orden de los artefactos planificados, fuerza ``origin = AI_GENERATED`` y elimina
    cualquier media inventada de un ``VIDEO_LESSON``.

    ``require_template_values`` (prompts desde ``node-v5``, ADR-018) exige además que cada marcador de las
    plantillas tenga su valor: ``{rule}``, ``{guiding_question}`` y ``{concept}`` en
    ``content_payload.feedback_variables`` y ``{student_error}`` en ``error_summary`` de cada distractor. Queda
    apagado para las versiones anteriores, cuyos prompts no piden esos valores, y al empaquetar borradores previos.

    ``require_blocks`` (prompts desde ``node-v3``, ADR-014, decisión 1) rechaza un artefacto sin
    ``content_payload.blocks``: el esquema los deja opcionales para los paquetes anteriores, pero la
    materialización por nodo los exige. Queda apagado para ``node-v1`` y ``node-v2``, que piden texto libre, y
    al empaquetar borradores previos.
    """

    def __init__(self, *, require_template_values: bool = False, require_blocks: bool = False):
        self.require_template_values = require_template_values
        self.require_blocks = require_blocks

    def validate(
        self,
        payload: Any,
        *,
        node: SkeletonNode,
    ) -> Tuple[bool, Optional[NodeArtifactsPayload], List[str], List[str]]:
        try:
            prepared, warnings, prep_errors = prepare_model_payload(_as_payload(payload))
            obj = NodeArtifactsPayload.model_validate(prepared)
        except ValidationError as exc:
            return False, None, _pydantic_errors(exc), []
        except (TypeError, ValueError) as exc:
            return False, None, [str(exc) or "La salida del nodo no es válida."], []

        errors: List[str] = list(prep_errors)
        if obj.node_id != node.node_id:
            errors.append(
                f"El nodo devuelto es '{obj.node_id}', pero se solicitó '{node.node_id}'."
            )

        expected = {artifact.artifact_id: artifact for artifact in node.planned_artifacts}
        actual: Dict[str, EducationalArtifact] = {}
        for artifact in obj.artifacts:
            if artifact.artifact_id in actual:
                errors.append(f"El artefacto '{artifact.artifact_id}' está repetido.")
                continue
            actual[artifact.artifact_id] = artifact

        missing = [artifact_id for artifact_id in expected if artifact_id not in actual]
        extra = [artifact_id for artifact_id in actual if artifact_id not in expected]
        if missing:
            errors.append(
                "Faltan artefactos planificados: " + ", ".join(missing) + "."
            )
        if extra:
            errors.append(
                "Se devolvieron artefactos no planificados: " + ", ".join(extra) + "."
            )
        if len(obj.artifacts) != len(expected):
            errors.append(
                f"Se esperaban {len(expected)} artefactos y se devolvieron {len(obj.artifacts)}."
            )

        for artifact_id, artifact in actual.items():
            planned = expected.get(artifact_id)
            if planned is None:
                continue
            if artifact.artifact_type != planned.artifact_type:
                errors.append(
                    f"El artefacto '{artifact_id}' es de tipo "
                    f"{artifact.artifact_type.value} y el plan exige {planned.artifact_type.value}."
                )

        normalized_artifacts: List[EducationalArtifact] = []
        for planned in node.planned_artifacts:
            artifact = actual.get(planned.artifact_id)
            if artifact is None:
                continue
            normalized_artifacts.append(self._normalize_artifact(artifact, warnings))
            errors.extend(self._artifact_errors(artifact))

        if errors:
            return False, None, errors, warnings

        normalized = NodeArtifactsPayload(
            node_id=node.node_id,
            artifacts=normalized_artifacts,
        )
        return True, normalized, [], warnings

    @staticmethod
    def _normalize_artifact(
        artifact: EducationalArtifact,
        warnings: List[str],
    ) -> EducationalArtifact:
        """El servidor decide el origen y la ausencia de media en un video planificado."""
        if artifact.origin != ContentOrigin.AI_GENERATED:
            warnings.append(
                f"El origen de '{artifact.artifact_id}' se reemplazó por AI_GENERATED."
            )

        payload = artifact.content_payload
        update: Dict[str, Any] = {}
        if artifact.artifact_type == ArtifactType.VIDEO_LESSON:
            if payload.media_material_id is not None:
                warnings.append(
                    f"Se descartó el media_material_id inventado de '{artifact.artifact_id}'."
                )
            if payload.video_brief is not None:
                warnings.append(
                    f"Se descartó la guía de video generada durante la materialización de "
                    f"'{artifact.artifact_id}'."
                )
            update["media_material_id"] = None
            update["video_brief"] = None

        content_payload = payload.model_copy(update=update) if update else payload
        return artifact.model_copy(
            update={
                "origin": ContentOrigin.AI_GENERATED,
                "content_payload": content_payload,
            }
        )

    def _artifact_errors(self, artifact: EducationalArtifact) -> List[str]:
        errors: List[str] = []
        payload = artifact.content_payload
        prefix = f"Artefacto '{artifact.artifact_id}'"

        if len(_clean(payload.text_content)) < _MIN_TEXT_LENGTH:
            errors.append(
                f"{prefix}: 'text_content' debe tener al menos {_MIN_TEXT_LENGTH} caracteres útiles."
            )

        if artifact.artifact_type in _HINTS_REQUIRED_TYPES and not any(
            _clean(hint) for hint in payload.hints
        ):
            errors.append(
                f"{prefix}: los artefactos {artifact.artifact_type.value} requieren al menos "
                "una pista no vacía."
            )

        if any(not _clean(hint) for hint in payload.hints):
            errors.append(f"{prefix}: las pistas no pueden estar vacías.")

        rubric = payload.assessment_rubric
        has_question = any(isinstance(block, QuestionBlock) for block in payload.blocks or [])
        if artifact.artifact_type == ArtifactType.FORMATIVE_ASSESSMENT:
            if rubric is None:
                errors.append(f"{prefix}: una evaluación formativa requiere 'assessment_rubric'.")
            else:
                errors.extend(self._assessment_errors(prefix, rubric))
        elif has_question and rubric is not None:
            # La pregunta de un ejercicio práctico la corrige la app (RF-11): mismas reglas.
            errors.extend(self._assessment_errors(prefix, rubric))

        for template in payload.static_templates:
            errors.extend(self._template_errors(prefix, template))
        if self.require_template_values:
            errors.extend(self._template_value_errors(prefix, payload))

        if payload.rich_content is not None and artifact.artifact_type == ArtifactType.VIDEO_LESSON:
            errors.append(
                f"{prefix} es VIDEO_LESSON y no admite rich_content."
            )

        if self.require_blocks and not payload.blocks:
            errors.append(
                f"{prefix}: escribe el cuerpo en 'content_payload.blocks', con la secuencia de su tipo: "
                f"{layout_rule(artifact.artifact_type)}."
            )

        errors.extend(block_errors(artifact, from_model=True))
        return errors

    @staticmethod
    def _assessment_errors(prefix: str, rubric: Any) -> List[str]:
        errors: List[str] = []
        if not _clean(rubric.question_prompt):
            errors.append(f"{prefix}: 'question_prompt' no puede estar vacío.")

        options = list(rubric.options)
        if not 2 <= len(options) <= 5:
            errors.append(f"{prefix}: la evaluación debe tener entre 2 y 5 opciones.")

        option_ids = [option.option_id for option in options]
        if len(option_ids) != len(set(option_ids)):
            errors.append(f"{prefix}: las opciones tienen identificadores repetidos.")

        correct = [option for option in options if option.is_correct]
        if len(correct) != 1:
            errors.append(
                f"{prefix}: debe haber exactamente una opción correcta; hay {len(correct)}."
            )

        for option in options:
            label = f"{prefix}, opción '{option.option_id}'"
            if not _clean(option.text):
                errors.append(f"{label}: el texto no puede estar vacío.")
            if not _clean(option.pedagogical_explanation):
                errors.append(f"{label}: falta la explicación pedagógica.")
            if not option.is_correct:
                if not _clean(option.misconception_type):
                    errors.append(f"{label}: todo distractor requiere 'misconception_type'.")
                if len(_clean(option.pedagogical_explanation)) < _MIN_TEXT_LENGTH:
                    errors.append(
                        f"{label}: la explicación del distractor debe tener al menos "
                        f"{_MIN_TEXT_LENGTH} caracteres útiles."
                    )
        return errors

    @staticmethod
    def _template_errors(prefix: str, template: Any) -> List[str]:
        errors: List[str] = []
        label = f"{prefix}, plantilla '{template.template_id}'"
        raw_text = template.raw_template_text
        if not _clean(template.template_id):
            errors.append(f"{prefix}: una plantilla estática no tiene 'template_id'.")
        if len(_clean(raw_text)) < _MIN_TEMPLATE_LENGTH:
            errors.append(
                f"{label}: 'raw_template_text' debe tener al menos {_MIN_TEMPLATE_LENGTH} "
                "caracteres útiles."
            )

        placeholders = set(_PLACEHOLDER_PATTERN.findall(raw_text))
        unknown = sorted(placeholders - ALLOWED_TEMPLATE_PLACEHOLDERS)
        if unknown:
            errors.append(
                f"{label}: usa marcadores no permitidos: {', '.join(unknown)}. "
                f"Permitidos: {', '.join(sorted(ALLOWED_TEMPLATE_PLACEHOLDERS))}."
            )

        variables = [_clean(variable) for variable in template.variables]
        if any(not variable for variable in variables):
            errors.append(f"{label}: 'variables' contiene un nombre vacío.")
        if len(variables) != len(set(variables)):
            errors.append(f"{label}: 'variables' contiene nombres repetidos.")

        unknown_variables = sorted(set(variables) - ALLOWED_TEMPLATE_PLACEHOLDERS)
        if unknown_variables:
            errors.append(
                f"{label}: declara variables no permitidas: {', '.join(unknown_variables)}."
            )
        if set(variables) != placeholders:
            errors.append(
                f"{label}: 'variables' debe coincidir exactamente con los marcadores usados "
                f"en el texto (declaradas: {sorted(set(variables))}, usadas: {sorted(placeholders)})."
            )
        return errors


    @staticmethod
    def _template_value_errors(prefix: str, payload: Any) -> List[str]:
        """ADR-018: cada marcador usado en las plantillas del artefacto tiene un valor que lo completa."""
        errors: List[str] = []
        used = {p for template in payload.static_templates for p in _PLACEHOLDER_PATTERN.findall(template.raw_template_text)}
        values = payload.feedback_variables
        for name in sorted(used & _PAYLOAD_VARIABLES):
            value = _clean(getattr(values, name, None) if values is not None else None)
            if not value:
                errors.append(
                    f"{prefix}: las plantillas usan {{{name}}}, pero falta "
                    f"'content_payload.feedback_variables.{name}'."
                )
            elif _PLACEHOLDER_PATTERN.search(value):
                errors.append(f"{prefix}: 'feedback_variables.{name}' no puede contener marcadores.")
        rubric = payload.assessment_rubric
        options = list(rubric.options) if rubric is not None else []
        if "student_error" in used:
            distractors = [option for option in options if not option.is_correct]
            if not distractors:
                errors.append(
                    f"{prefix}: las plantillas usan {{student_error}}, pero el artefacto no tiene distractores."
                )
            for option in distractors:
                if not _clean(option.error_summary):
                    errors.append(
                        f"{prefix}, opción '{option.option_id}': las plantillas usan {{student_error}}; "
                        "todo distractor requiere 'error_summary'."
                    )
        for option in options:
            if option.is_correct and _clean(option.error_summary):
                errors.append(
                    f"{prefix}, opción '{option.option_id}': la opción correcta no lleva 'error_summary'."
                )
        return errors


class NodeArtifactLoopController:
    """Ejecuta el bucle de materialización con reparación guiada por validación."""

    def __init__(self, validator: Optional[NodeArtifactValidator] = None):
        self.validator = validator or NodeArtifactValidator()

    def generate_with_retry_loop(
        self,
        llm_client: Any,
        initial_messages: List[Dict[str, str]],
        *,
        node: SkeletonNode,
        max_retries: int,
    ) -> Tuple[NodeArtifactsPayload, Dict[str, Any]]:
        warnings_out: List[str] = []

        def validate(raw_payload: Dict[str, Any]):
            is_valid, payload, errors, warnings = self.validator.validate(raw_payload, node=node)
            if is_valid:
                warnings_out[:] = warnings
            return is_valid, payload, errors

        # Importación local para mantener la validación sintáctica independiente del dominio.
        from .schema_validator import generate_with_retry_loop

        payload, metrics = generate_with_retry_loop(
            llm_client,
            list(initial_messages),
            validate_fn=validate,
            max_retries=max_retries,
            exhausted_error=NodeGenerationExhaustedError,
            repair_label="nodo",
            repair_intro=(
                "El JSON del nodo incumplió las siguientes restricciones obligatorias:"
            ),
            exhausted_label="un nodo materializado válido",
        )
        return payload, {**metrics, "validation_warnings": list(warnings_out)}
