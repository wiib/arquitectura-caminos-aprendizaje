"""
Derivación determinista de los campos de compatibilidad a partir del cuerpo por bloques (ADR-014).

Cuando un artefacto tiene `blocks`, el servidor reconstruye `text_content` y `assessment_rubric` con
estas funciones puras y descarta lo que el modelo haya escrito en esos campos. Así, todos los lectores
actuales de ambos campos (validador, continuidad, auditoría, portal, Android, evaluación) siguen
funcionando sin cambios.
"""

from typing import List, Optional, Sequence

from ..verbalization import verbalize
from .artifact_models import (
    ArtifactBlock,
    AssessmentRubric,
    MediaBlock,
    QuestionBlock,
    StepsBlock,
    TextBlock,
    VisualBlock,
)

BLOCK_SEPARATOR = "\n\n"
FINAL_ANSWER_LABEL = "Resultado"


def _steps_text(block: StepsBlock) -> str:
    lines: List[str] = []
    for step in block.steps:
        lines.append(f"{step.label}: {step.text}")
        if step.expression:
            lines.append(step.expression)
    if block.final_answer:
        lines.append(f"{FINAL_ANSWER_LABEL}: {block.final_answer}")
    return "\n".join(lines)


def _block_text(block: ArtifactBlock) -> Optional[str]:
    if isinstance(block, TextBlock):
        return block.text
    if isinstance(block, StepsBlock):
        return _steps_text(block)
    if isinstance(block, VisualBlock):
        return block.spec.accessibility.long_description
    if isinstance(block, QuestionBlock):
        return block.rubric.question_prompt
    if isinstance(block, MediaBlock):
        # El texto debe sostenerse sin la imagen: un espacio de medio no aporta texto.
        return None
    raise TypeError(f"Clase de bloque no soportada: {type(block).__name__}")


def derive_text_content(blocks: Sequence[ArtifactBlock]) -> str:
    """
    Construye `text_content` en el orden de los bloques: el texto de cada `TEXT`, una línea por paso y
    el resultado de cada `STEPS`, la descripción larga de cada `VISUAL` y el enunciado de cada
    `QUESTION`, separados por una línea en blanco. Los `MEDIA` no aportan texto.
    """
    parts = [text.strip() for text in (_block_text(block) for block in blocks) if text and text.strip()]
    return BLOCK_SEPARATOR.join(parts)


def derive_speech_text(blocks: Sequence[ArtifactBlock]) -> Optional[str]:
    """
    Deriva el texto para voz de los bloques aprobados: el mismo orden y contenido que `text_content`, con
    la notación escrita como palabras por las reglas versionadas de `src/shared/verbalization.py`
    (ADR-014 §9, `AU-D13`). Devuelve `None` si los bloques no aportan texto.
    """
    text = derive_text_content(blocks).strip()
    return verbalize(text) if text else None


def derive_assessment_rubric(blocks: Sequence[ArtifactBlock]) -> Optional[AssessmentRubric]:
    """
    Devuelve una copia de la rúbrica del bloque `QUESTION`, o `None` si no hay ninguno. Las reglas de
    orden (una sola pregunta, al final) las aplica el validador de nodos; aquí se toma la última.
    """
    questions = [block for block in blocks if isinstance(block, QuestionBlock)]
    if not questions:
        return None
    return questions[-1].rubric.model_copy(deep=True)
