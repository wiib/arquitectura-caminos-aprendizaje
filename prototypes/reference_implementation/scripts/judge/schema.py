"""
Validación de las respuestas del juez (MODEL_SELECTION_PROTOCOL.md §6.2: «el script valida el JSON y reintenta
ante JSON inválido»). Una respuesta inválida devuelve errores legibles y el runner la reintenta.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from pydantic import BaseModel, Field, ValidationError

from .prompts import NODE_DIMENSIONS, PATH_DIMENSIONS


class DimensionScore(BaseModel):
    dimension: int
    justificacion: str = Field(..., min_length=1)
    puntuacion: Optional[int] = Field(None, ge=1, le=5)


class ArtifactVerification(BaseModel):
    artefacto: str
    verificable: bool
    solucion_propia: str = ""
    error: bool
    detalle: str = ""


class NodeJudgment(BaseModel):
    verificacion: List[ArtifactVerification]
    dimensiones: List[DimensionScore]


class PathJudgment(BaseModel):
    dimensiones: List[DimensionScore]


def _describe(exc: Exception) -> List[str]:
    """Errores legibles: uno por campo en los de Pydantic (máximo cinco), el mensaje en los demás."""
    if isinstance(exc, ValidationError):
        return [f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}" for error in exc.errors()[:5]]
    return [str(exc)]


_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def extract_json(text: str) -> Any:
    """Lee el objeto JSON de la respuesta; tolera un bloque de código alrededor."""
    cleaned = _FENCE.sub("", (text or "").strip())
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("La respuesta no contiene un objeto JSON.")
    return json.loads(cleaned[start : end + 1])


def _check_dimensions(scores: Sequence[DimensionScore], expected: Sequence[int], *, nullable: Sequence[int] = ()) -> List[str]:
    errors = []
    numbers = [score.dimension for score in scores]
    if sorted(numbers) != sorted(expected):
        errors.append(f"Dimensiones esperadas {list(expected)}; recibidas {numbers}.")
    for score in scores:
        if score.puntuacion is None and score.dimension not in nullable:
            errors.append(f"La dimensión {score.dimension} requiere una puntuación de 1 a 5.")
    return errors


def parse_node_judgment(text: str, *, artifact_labels: Sequence[str], has_assessment: bool) -> Tuple[Optional[NodeJudgment], List[str]]:
    """Valida un juicio de nodo; la dimensión 4 es nula solo si el nodo no tiene evaluación formativa."""
    try:
        judgment = NodeJudgment.model_validate(extract_json(text))
    except (ValueError, ValidationError) as exc:
        return None, _describe(exc)
    errors = _check_dimensions(judgment.dimensiones, NODE_DIMENSIONS, nullable=() if has_assessment else (4,))
    if not has_assessment:
        dim4 = next((score for score in judgment.dimensiones if score.dimension == 4), None)
        if dim4 is not None and dim4.puntuacion is not None:
            errors.append("El nodo no tiene evaluación formativa: la dimensión 4 debe ser null.")
    labels = [item.artefacto for item in judgment.verificacion]
    if labels != list(artifact_labels):
        errors.append(f"La verificación debe cubrir {list(artifact_labels)} en orden; recibió {labels}.")
    return (judgment if not errors else None), errors


def parse_path_judgment(text: str) -> Tuple[Optional[PathJudgment], List[str]]:
    try:
        judgment = PathJudgment.model_validate(extract_json(text))
    except (ValueError, ValidationError) as exc:
        return None, _describe(exc)
    errors = _check_dimensions(judgment.dimensiones, PATH_DIMENSIONS)
    return (judgment if not errors else None), errors


def scores_of(judgment: BaseModel) -> Dict[int, Optional[int]]:
    return {score.dimension: score.puntuacion for score in judgment.dimensiones}
