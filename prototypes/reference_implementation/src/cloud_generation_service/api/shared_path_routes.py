"""
Catálogo compartido de caminos entre docentes, de solo lectura (ADR-019; PLAN-reutilizar-caminos.md, F2).

Antes de generar, el portal pregunta qué caminos de otros docentes existen para la destreza elegida. Las respuestas no
identifican al autor (RU-D4).
"""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from src.shared.models import BloomLevel, LearningPathBundle, SubjectArea, TargetGradeLevel

from ..governance import ReviewService
from ..governance.shared_catalog import (
    SharedCatalog,
    SharedPathNotFoundError,
    SharedPathStatus,
    SkillMatch,
    summary_fields,
)
from .dependencies import get_current_user, get_review_service
from .review_routes import _draft_summary

router = APIRouter(prefix="/api/v1", tags=["Shared Paths"])


class SharedPathSummary(BaseModel):
    """Un camino de otro docente, sin datos que lo identifiquen."""

    bundle_id: str
    title: str
    learning_objective: str
    subject: SubjectArea
    grade_level: TargetGradeLevel
    bloom_target: BloomLevel
    status: SharedPathStatus = Field(..., description="APPROVED o IN_REVIEW (pendiente, con cambios o en regeneración).")
    has_approved_version: bool = Field(..., description="Tiene al menos una versión aprobada (puede usarse tal como está).")
    version: int
    node_count: int
    artifact_count: int
    curriculum_standard_code: Optional[str] = Field(None, description="Destreza registrada al generar; null si es anterior.")
    match: Optional[SkillMatch] = Field(
        None, description="SKILL: generado para la destreza; RELATED: el RAG recuperó su código. Null sin filtro."
    )
    updated_at: datetime


class SharedPathPreview(SharedPathSummary):
    bundle: LearningPathBundle = Field(..., description="Contenido actual del camino, de solo lectura.")


def get_shared_catalog(reviews: ReviewService = Depends(get_review_service)) -> SharedCatalog:
    return SharedCatalog(reviews)


@router.get("/shared-paths", response_model=List[SharedPathSummary],
            summary="Caminos de otros docentes, aprobados y en revisión, filtrables por destreza")
async def list_shared_paths(
    skill_code: Optional[str] = Query(None, description="Código de la destreza (p. ej. M.4.1.20)."),
    status_filter: Optional[SharedPathStatus] = Query(None, alias="status"),
    subject: Optional[SubjectArea] = Query(None),
    grade_level: Optional[TargetGradeLevel] = Query(None),
    user_id: str = Depends(get_current_user),
    catalog: SharedCatalog = Depends(get_shared_catalog),
):
    try:
        paths = catalog.list_for(user_id, skill_code, status_filter, subject, grade_level)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    return [SharedPathSummary(**summary_fields(p)) for p in paths]


@router.get("/shared-paths/{bundle_id}", response_model=SharedPathPreview,
            summary="Vista previa de solo lectura de un camino compartido")
async def preview_shared_path(
    bundle_id: str,
    user_id: str = Depends(get_current_user),
    catalog: SharedCatalog = Depends(get_shared_catalog),
):
    try:
        path = catalog.preview(bundle_id)
    except SharedPathNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    return SharedPathPreview(**summary_fields(path), bundle=path.draft.bundle)


@router.post("/shared-paths/{bundle_id}/fork", status_code=status.HTTP_201_CREATED,
             summary="Crea mi versión de un camino compartido: otro camino, en borrador, a mi nombre (ADR-019)")
async def fork_shared_path(
    bundle_id: str,
    user_id: str = Depends(get_current_user),
    catalog: SharedCatalog = Depends(get_shared_catalog),
):
    """
    Copia la versión que muestra el catálogo (última aprobada o, si nunca se aprobó, la que está en revisión) con
    identidad nueva y la procedencia en `derived_from`; las imágenes copiadas se protegen y el material de referencia
    del autor se comparte. Responde el resumen del borrador nuevo (`404` si el camino no existe o está rechazado).
    """
    try:
        return _draft_summary(catalog.fork(bundle_id, user_id))
    except SharedPathNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
