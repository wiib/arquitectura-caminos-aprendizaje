"""
Avisos del docente: versiones nuevas de los caminos que usa tal como están (ADR-019; PLAN-reutilizar-caminos.md, F4).
"""

from datetime import datetime
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ..governance import CourseService, ReviewService
from ..governance.path_updates import PathUpdateNotFoundError, PathUpdateService
from .course_routes import CourseView, _view
from .dependencies import get_course_service, get_current_user, get_review_service
from .review_routes import _draft_summary

router = APIRouter(prefix="/api/v1", tags=["Notifications"])


class CourseRef(BaseModel):
    course_id: str
    name: str


class PathUpdateNotice(BaseModel):
    """Un camino reutilizado tiene una versión aprobada más nueva que la que usan los cursos del docente."""

    kind: str = Field("PATH_UPDATE", description="Tipo de aviso; por ahora solo PATH_UPDATE.")
    bundle_id: str
    title: str
    current_version: int = Field(..., description="Versión que usan hoy los cursos del docente.")
    new_version: int = Field(..., description="Última versión aprobada por el autor.")
    courses: List[CourseRef]
    changes: Dict[str, Any] = Field(..., description="Cambios entre ambas versiones (mismo formato que /drafts/{id}/diff).")
    published_at: datetime


def get_path_updates(
    reviews: ReviewService = Depends(get_review_service),
    courses: CourseService = Depends(get_course_service),
) -> PathUpdateService:
    return PathUpdateService(reviews, courses)


@router.get("/notifications", response_model=List[PathUpdateNotice],
            summary="Versiones nuevas de los caminos que el docente usa tal como están")
async def list_notifications(
    user_id: str = Depends(get_current_user),
    updates: PathUpdateService = Depends(get_path_updates),
):
    return [PathUpdateNotice(**u.view()) for u in updates.pending_for(user_id)]


@router.post("/notifications/{bundle_id}/accept", response_model=List[CourseView],
             summary="Acepta la versión nueva: los cursos del docente pasan a ella")
async def accept_update(
    bundle_id: str,
    user_id: str = Depends(get_current_user),
    updates: PathUpdateService = Depends(get_path_updates),
):
    try:
        return [_view(c) for c in updates.accept(user_id, bundle_id)]
    except PathUpdateNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))


@router.post("/notifications/{bundle_id}/reject", status_code=status.HTTP_201_CREATED,
             summary="Rechaza la versión nueva: crea una copia en borrador desde la versión que se usaba")
async def reject_update(
    bundle_id: str,
    user_id: str = Depends(get_current_user),
    updates: PathUpdateService = Depends(get_path_updates),
):
    """Los cursos siguen en la versión que tenían hasta que el docente asigne la copia aprobada (RU-D10)."""
    try:
        return _draft_summary(updates.reject(user_id, bundle_id))
    except PathUpdateNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
