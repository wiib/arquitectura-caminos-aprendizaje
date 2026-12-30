"""
Cursos del docente y código de clase (D-03 del portal, E-01 de la app; PLAN-consumo-material.md, CM-D10).

Rutas del docente (con `X-User-Id`): crear y listar cursos, regenerar el código y asignar o quitar caminos publicados.
Ruta de la app (sin identidad del docente): validar un código de clase antes de sincronizar.
"""

from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from src.shared.models import ClassLink

from ..governance import (
    AccessDeniedError,
    BundleNotPublishedError,
    ClassCodeNotFoundError,
    Course,
    CourseNotFoundError,
    CourseService,
    ReviewService,
)
from .dependencies import get_course_service, get_current_user, get_review_service

router = APIRouter(prefix="/api/v1", tags=["Courses & Class Codes"])


class CourseCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80, description="Nombre del curso, p. ej. «9no A – Matemática».")


class CourseView(BaseModel):
    """Curso tal como lo ve el docente; `bundle_ids` son los caminos asignados."""
    course_id: str
    name: str
    class_code: str
    bundle_ids: List[str]
    reused_versions: Dict[str, int] = Field(
        default_factory=dict, description="Caminos de otros docentes usados tal como están: bundle_id → versión aceptada."
    )


def _view(course: Course) -> CourseView:
    return CourseView(
        course_id=course.course_id, name=course.name, class_code=course.class_code, bundle_ids=course.bundle_ids,
        reused_versions=course.reused_versions,
    )


def _handle(exc: Exception) -> HTTPException:
    if isinstance(exc, CourseNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, "Curso no encontrado.")
    if isinstance(exc, ClassCodeNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, "No existe un curso con ese código. Revisa el código con tu docente.")
    if isinstance(exc, AccessDeniedError):
        return HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    if isinstance(exc, BundleNotPublishedError):
        return HTTPException(status.HTTP_409_CONFLICT, str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    raise exc


@router.post("/courses", response_model=CourseView, status_code=status.HTTP_201_CREATED, summary="Crea un curso con su código de clase")
def create_course(
    payload: CourseCreateRequest,
    user_id: str = Depends(get_current_user),
    courses: CourseService = Depends(get_course_service),
):
    try:
        return _view(courses.create(payload.name, user_id))
    except Exception as exc:
        raise _handle(exc)


@router.get("/courses", response_model=List[CourseView], summary="Cursos del docente")
def list_courses(
    user_id: str = Depends(get_current_user),
    courses: CourseService = Depends(get_course_service),
):
    return [_view(c) for c in courses.list_for(user_id)]


@router.post("/courses/{course_id}/class-code", response_model=CourseView, summary="Regenera el código de clase; el anterior deja de valer")
def regenerate_class_code(
    course_id: str,
    user_id: str = Depends(get_current_user),
    courses: CourseService = Depends(get_course_service),
):
    try:
        return _view(courses.regenerate_code(course_id, user_id))
    except Exception as exc:
        raise _handle(exc)


@router.put("/courses/{course_id}/bundles/{bundle_id}", response_model=CourseView, summary="Asigna al curso un camino publicado")
def assign_bundle(
    course_id: str,
    bundle_id: str,
    user_id: str = Depends(get_current_user),
    courses: CourseService = Depends(get_course_service),
):
    try:
        return _view(courses.assign(course_id, bundle_id, user_id))
    except Exception as exc:
        raise _handle(exc)


@router.delete("/courses/{course_id}/bundles/{bundle_id}", response_model=CourseView, summary="Quita un camino del curso")
def unassign_bundle(
    course_id: str,
    bundle_id: str,
    user_id: str = Depends(get_current_user),
    courses: CourseService = Depends(get_course_service),
):
    try:
        return _view(courses.unassign(course_id, bundle_id, user_id))
    except Exception as exc:
        raise _handle(exc)


@router.get("/sync/classes/{class_code}", response_model=ClassLink, summary="Valida un código de clase desde la app")
def validate_class_code(
    class_code: str,
    courses: CourseService = Depends(get_course_service),
    reviews: ReviewService = Depends(get_review_service),
):
    """Responde solo el nombre del curso y cuántos caminos publicados tiene asignados; nada del docente."""
    try:
        course = courses.by_code(class_code)
    except Exception as exc:
        raise _handle(exc)
    published = {d.bundle.bundle_id for d in reviews.published_catalog()}
    return ClassLink(
        class_code=course.class_code,
        course_name=course.name,
        assigned_bundles=len([b for b in course.bundle_ids if b in published]),
    )
