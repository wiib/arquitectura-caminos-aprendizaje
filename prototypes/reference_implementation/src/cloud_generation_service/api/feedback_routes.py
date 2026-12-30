"""
Rutas de la app del estudiante: retroalimentación del modelo del servidor (BACK -> NUBE).

- `POST /feedback/reformulation`: la app la pide sola, con internet, cuando el modelo local no está disponible o su
  reformulación no se acepta (regla 7 de la enmienda de ADR-017; RF-27, RF-20 (a)).
- `POST /feedback/correction`: la app la pide cuando el estudiante pulsa «Pedir ayuda al modelo» (ADR-020, extensión
  experimental; RF-27, RF-25).

No hay usuario: el código de clase con que se vinculó el teléfono autoriza las llamadas, que gastan tokens del
proveedor.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from src.shared.models import (
    FeedbackCorrectionRequest,
    FeedbackCorrectionResponse,
    FeedbackReformulationRequest,
    FeedbackReformulationResponse,
)

from ..feedback import (
    CorrectionUnavailableError,
    FeedbackCorrectionService,
    FeedbackReformulationService,
    ReformulationUnavailableError,
)
from ..governance import ClassCodeNotFoundError, CourseService
from .dependencies import get_course_service, get_feedback_correction_service, get_feedback_reformulation_service

router = APIRouter(prefix="/api/v1", tags=["Student Feedback"])

_INVALID_CODE = "El código de clase no es válido. Revisa el código con tu docente."


def _require_course(courses: CourseService, class_code: str) -> None:
    try:
        courses.by_code(class_code)
    except (ClassCodeNotFoundError, ValueError):
        raise HTTPException(status.HTTP_403_FORBIDDEN, _INVALID_CODE)


def _unavailable(message: str, trace) -> HTTPException:
    return HTTPException(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={"message": message, "tier_trace": [entry.model_dump(mode="json") for entry in trace]},
    )


@router.post(
    "/feedback/reformulation",
    response_model=FeedbackReformulationResponse,
    summary="Reformula la plantilla del docente con el modelo del servidor (BACK -> NUBE)",
    responses={
        403: {"description": "El código de clase no corresponde a ningún curso."},
        503: {"description": "Ningún nivel produjo una reformulación válida; incluye la traza por nivel."},
    },
)
def reformulate_template(
    payload: FeedbackReformulationRequest,
    courses: CourseService = Depends(get_course_service),
    service: FeedbackReformulationService = Depends(get_feedback_reformulation_service),
):
    _require_course(courses, payload.class_code)
    try:
        return service.reformulate(payload)
    except ReformulationUnavailableError as exc:
        # La app conserva la plantilla del docente: este mensaje no se muestra al estudiante.
        raise _unavailable("No se pudo reformular el mensaje; se mantiene la plantilla del docente.", exc.trace)


@router.post(
    "/feedback/correction",
    response_model=FeedbackCorrectionResponse,
    summary="Corrige la resolución del estudiante con el modelo del servidor (BACK -> NUBE)",
    responses={
        403: {"description": "El código de clase no corresponde a ningún curso."},
        503: {"description": "Ningún nivel produjo una corrección válida; incluye la traza por nivel."},
    },
)
def correct_resolution(
    payload: FeedbackCorrectionRequest,
    courses: CourseService = Depends(get_course_service),
    service: FeedbackCorrectionService = Depends(get_feedback_correction_service),
):
    _require_course(courses, payload.class_code)
    try:
        return service.correct(payload)
    except CorrectionUnavailableError as exc:
        raise _unavailable("No se pudo obtener la ayuda del modelo. Puedes intentarlo de nuevo.", exc.trace)
