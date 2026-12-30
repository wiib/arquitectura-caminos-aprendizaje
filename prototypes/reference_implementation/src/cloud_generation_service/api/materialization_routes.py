"""
Rutas del trabajo de materialización por nodo: inicio, consulta y reanudación.

El POST responde ``202`` con el trabajo recién creado y lo ejecuta en segundo plano; el portal
consulta ``GET /plans/{plan_id}/materialization`` para seguir el progreso. La generación real
nunca bloquea la respuesta HTTP.
"""

from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ..governance import (
    AccessDeniedError,
    InvalidPlanTransitionError,
    MaterialNotFoundError,
    PlanNotFoundError,
    PlanReviewService,
    assert_plan_access,
)
from ..materialization import (
    MaterializationConflictError,
    MaterializationJob,
    MaterializationJobNotFoundError,
    MaterializationService,
)
from .dependencies import (
    get_current_user,
    get_materialization_service,
    get_plan_service,
)

router = APIRouter(prefix="/api/v1", tags=["Materialization"])


class StartMaterializationRequest(BaseModel):
    model_preference: Optional[str] = Field(
        default=None,
        description="Modelo preferido para el nivel NUBE; si se omite se reutiliza el del plan.",
    )


def _handle(exc: Exception) -> HTTPException:
    if isinstance(
        exc,
        (PlanNotFoundError, MaterialNotFoundError, MaterializationJobNotFoundError),
    ):
        return HTTPException(status.HTTP_404_NOT_FOUND, f"No encontrado: {exc}")
    if isinstance(exc, AccessDeniedError):
        return HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    if isinstance(exc, (InvalidPlanTransitionError, MaterializationConflictError)):
        return HTTPException(status.HTTP_409_CONFLICT, str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    raise exc


@router.post(
    "/plans/{plan_id}/generate-artifacts",
    response_model=MaterializationJob,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Inicia la materialización de los artefactos de un plan aprobado",
)
async def generate_artifacts(
    plan_id: str,
    background_tasks: BackgroundTasks,
    body: Optional[StartMaterializationRequest] = None,
    user_id: str = Depends(get_current_user),
    plans: PlanReviewService = Depends(get_plan_service),
    materialization: MaterializationService = Depends(get_materialization_service),
):
    try:
        assert_plan_access(plans.get(plan_id), user_id)
        job = materialization.start(
            plan_id,
            model_preference=body.model_preference if body else None,
        )
        background_tasks.add_task(materialization.run, plan_id, job.job_id)
        return job
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get(
    "/plans/{plan_id}/materialization",
    response_model=MaterializationJob,
    summary="Consulta el trabajo de materialización actual del plan",
)
async def get_materialization(
    plan_id: str,
    user_id: str = Depends(get_current_user),
    plans: PlanReviewService = Depends(get_plan_service),
    materialization: MaterializationService = Depends(get_materialization_service),
):
    try:
        assert_plan_access(plans.get(plan_id), user_id)
        return materialization.get_current(plan_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post(
    "/plans/{plan_id}/materialization/retry",
    response_model=MaterializationJob,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Reanuda los nodos fallidos sin repetir los exitosos",
)
async def retry_materialization(
    plan_id: str,
    background_tasks: BackgroundTasks,
    body: Optional[StartMaterializationRequest] = None,
    user_id: str = Depends(get_current_user),
    plans: PlanReviewService = Depends(get_plan_service),
    materialization: MaterializationService = Depends(get_materialization_service),
):
    try:
        assert_plan_access(plans.get(plan_id), user_id)
        job = materialization.resume(
            plan_id,
            model_preference=body.model_preference if body else None,
        )
        background_tasks.add_task(materialization.run, plan_id, job.job_id)
        return job
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)
