"""
Rutas del plan estructural: generar, consultar, editar y revisar un esqueleto antes de
materializar sus artefactos. La generación one-shot existente no se modifica.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, field_validator

from src.shared.models import (
    ArtifactType,
    BloomLevel,
    PathSkeleton,
    PlanStatus,
    ReviewAction,
    SubjectArea,
    TargetGradeLevel,
)
from src.shared.tiering import AllTiersFailedError
from ..config import settings
from ..curriculum_codes import normalize_standard_code
from ..governance import (
    AccessDeniedError,
    InvalidPlanTransitionError,
    MaterialAccessDeniedError,
    MaterialNotFoundError,
    PlanApprovalBlockedError,
    PlanDraft,
    PlanNotFoundError,
    PlanReviewService,
    PlanValidationError,
    assert_plan_access,
)
from ..llm.skeleton_prompt import build_skeleton_messages
from ..llm.model_catalog import UnknownModelError
from ..llm.tiered_generation import TieredGenerationService
from ..rag.material_retriever import MaterialRetriever
from ..rag.retriever import CurriculumRetriever
from ..validation.skeleton_validator import SkeletonGenerationExhaustedError
from .dependencies import (
    get_current_user,
    get_generation_service,
    get_material_retriever,
    get_plan_service,
    get_retriever,
)

router = APIRouter(prefix="/api/v1", tags=["Plan Review"])


class CreatePlanRequest(BaseModel):
    subject: SubjectArea = Field(default=SubjectArea.MATHEMATICS, description="Área STEM.")
    grade_level: TargetGradeLevel = Field(
        default=TargetGradeLevel.EGB_SUPERIOR_9NO, description="Grado de EGB Superior."
    )
    learning_objective: str = Field(
        ...,
        min_length=10,
        examples=["Resolver ecuaciones de primer grado con una incógnita en Q aplicando propiedades de la igualdad."],
    )
    bloom_target: BloomLevel = Field(default=BloomLevel.APPLY, description="Nivel máximo de Bloom.")
    model_preference: Optional[str] = Field(
        default=None,
        description="ID del catálogo (`proveedor:modelo`); vacío = modelo por defecto.",
    )
    reference_material_ids: List[str] = Field(
        default_factory=list, description="Material de referencia subido previamente por el docente."
    )
    reviewer_ids: List[str] = Field(
        default_factory=list, description="Responsables adicionales autorizados a revisar el plan."
    )
    requested_artifact_types: List[ArtifactType] = Field(
        default_factory=list,
        description="Tipos de artefacto que el docente desea planificar; vacío = a criterio del modelo.",
    )
    curriculum_standard_code: Optional[str] = Field(
        default=None,
        description="Código de la destreza elegida en el asistente (p. ej. M.4.1.20); pasa del plan al borrador "
        "para encontrar los caminos de una destreza (ADR-019).",
        examples=["M.4.1.20"],
    )

    @field_validator("curriculum_standard_code")
    @classmethod
    def normalize_skill_code(cls, value: Optional[str]) -> Optional[str]:
        return normalize_standard_code(value)


class PlanReviewRequest(BaseModel):
    action: ReviewAction
    comment: Optional[str] = Field(None, description="Obligatorio al solicitar cambios o rechazar.")


class PlanResponse(BaseModel):
    plan_id: str
    status: PlanStatus
    plan: PathSkeleton
    generation_metrics: Dict[str, Any]
    validation_warnings: List[str] = Field(default_factory=list)
    next_step: str


class PlanSummary(BaseModel):
    plan_id: str
    status: PlanStatus
    title: str
    subject: SubjectArea
    grade_level: TargetGradeLevel
    bloom_target: BloomLevel
    node_count: int
    artifact_count: int
    owner_id: str
    assigned_reviewer_ids: List[str]
    revision: int
    last_decision: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime


def _last_decision(plan: PlanDraft) -> Optional[Dict[str, Any]]:
    if not plan.review_history:
        return None
    record = plan.review_history[-1]
    return {
        "action": record.action,
        "reviewer_id": record.reviewer_id,
        "comment": record.comment,
        "decided_at": record.decided_at,
    }


def _summary(plan: PlanDraft) -> PlanSummary:
    metadata = plan.plan.curriculum_metadata
    return PlanSummary(
        plan_id=plan.plan_id,
        status=plan.status,
        title=metadata.title,
        subject=metadata.subject,
        grade_level=metadata.target_level,
        bloom_target=metadata.bloom_target,
        node_count=len(plan.plan.nodes),
        artifact_count=sum(len(node.planned_artifacts) for node in plan.plan.nodes),
        owner_id=plan.owner_id,
        assigned_reviewer_ids=plan.assigned_reviewer_ids,
        revision=plan.revision,
        last_decision=_last_decision(plan),
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


def _next_step(plan_status: PlanStatus) -> str:
    if plan_status == PlanStatus.PENDING_PLAN_REVIEW:
        return "Revise la estructura y apruebe, solicite cambios o rechace el plan."
    if plan_status == PlanStatus.CHANGES_REQUESTED:
        return "Aplique los cambios solicitados y vuelva a enviar el plan a revisión."
    if plan_status == PlanStatus.PLAN_APPROVED:
        return "Plan aprobado. La materialización por nodo se habilitará en la fase 2."
    if plan_status == PlanStatus.MATERIALIZING:
        return "La materialización está en curso."
    if plan_status == PlanStatus.MATERIALIZED:
        return "El plan fue materializado; revise el borrador de contenido."
    if plan_status == PlanStatus.MATERIALIZATION_FAILED:
        return "La materialización falló; revise el error y reintente o solicite cambios."
    return "El plan fue rechazado; cree uno nuevo con otro objetivo."


def _handle(exc: Exception) -> HTTPException:
    if isinstance(exc, (PlanNotFoundError, MaterialNotFoundError)):
        return HTTPException(status.HTTP_404_NOT_FOUND, f"No encontrado: {exc}")
    if isinstance(exc, (AccessDeniedError, MaterialAccessDeniedError)):
        return HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    if isinstance(exc, InvalidPlanTransitionError):
        return HTTPException(status.HTTP_409_CONFLICT, str(exc))
    if isinstance(exc, PlanValidationError):
        return HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            {"message": "El plan no cumple las reglas estructurales.", "errors": exc.errors},
        )
    if isinstance(exc, PlanApprovalBlockedError):
        return HTTPException(
            status.HTTP_409_CONFLICT,
            {"message": "Aprobación del plan bloqueada.", "reasons": exc.reasons},
        )
    if isinstance(exc, AllTiersFailedError):
        return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    if isinstance(exc, SkeletonGenerationExhaustedError):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    if isinstance(exc, UnknownModelError):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    raise exc


@router.post(
    "/plans",
    response_model=PlanResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Genera un esqueleto de camino pendiente de revisión estructural",
)
async def create_plan(
    request: CreatePlanRequest,
    user_id: str = Depends(get_current_user),
    plans: PlanReviewService = Depends(get_plan_service),
    generator: TieredGenerationService = Depends(get_generation_service),
    retriever: CurriculumRetriever = Depends(get_retriever),
    material_retriever: MaterialRetriever = Depends(get_material_retriever),
):
    try:
        rag_context = retriever.retrieve_context(
            request.learning_objective,
            top_k=3,
            subject=request.subject.value,
            grade_level=request.grade_level.value,
        )
        teacher_context = material_retriever.retrieve_text(
            request.reference_material_ids,
            request.learning_objective,
            requester_id=user_id,
            subject=request.subject.value,
            grade_level=request.grade_level.value,
        )
        messages = build_skeleton_messages(
            subject=request.subject.value,
            grade_level=request.grade_level.value,
            learning_objective=request.learning_objective,
            bloom_target=request.bloom_target.value,
            rag_context=rag_context,
            teacher_reference_text=teacher_context,
            requested_artifact_types=[item.value for item in request.requested_artifact_types],
            prompt_version=settings.skeleton_prompt_version,
        )
        plan, metrics = generator.generate_skeleton(
            messages,
            request.model_preference,
            request=request.model_dump(mode="json"),
            rag_context=rag_context,
            max_retries=settings.max_regeneration_retries,
            prompt_version=settings.skeleton_prompt_version,
        )
        draft = plans.create_plan_draft(
            owner_id=user_id,
            plan=plan,
            generation_request=request.model_dump(mode="json"),
            generation_metrics=metrics,
            reference_material_ids=request.reference_material_ids,
            assigned_reviewer_ids=request.reviewer_ids,
        )
        return PlanResponse(
            plan_id=draft.plan_id,
            status=draft.status,
            plan=draft.plan,
            generation_metrics=draft.generation_metrics,
            validation_warnings=list(metrics.get("validation_warnings", [])),
            next_step=_next_step(draft.status),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get("/plans", response_model=List[PlanSummary], summary="Lista los planes visibles al usuario")
async def list_plans(
    status_filter: Optional[PlanStatus] = Query(None, alias="status"),
    user_id: str = Depends(get_current_user),
    plans: PlanReviewService = Depends(get_plan_service),
):
    return [_summary(plan) for plan in plans.list_visible(user_id, status_filter)]


@router.get("/plans/{plan_id}", response_model=PlanDraft, summary="Obtiene un plan y su historial")
async def get_plan(
    plan_id: str,
    user_id: str = Depends(get_current_user),
    plans: PlanReviewService = Depends(get_plan_service),
):
    try:
        plan = plans.get(plan_id)
        assert_plan_access(plan, user_id)
        return plan
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.put("/plans/{plan_id}", response_model=PlanDraft,
            summary="Edita la estructura de un plan editable y lo devuelve a revisión")
async def edit_plan(
    plan_id: str,
    plan: PathSkeleton,
    user_id: str = Depends(get_current_user),
    plans: PlanReviewService = Depends(get_plan_service),
):
    try:
        return plans.edit_plan(plan_id, user_id, plan)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post("/plans/{plan_id}/review", response_model=PlanDraft,
             summary="Aprueba, solicita cambios o rechaza el esqueleto")
async def review_plan(
    plan_id: str,
    body: PlanReviewRequest,
    user_id: str = Depends(get_current_user),
    plans: PlanReviewService = Depends(get_plan_service),
):
    try:
        return plans.review(plan_id, user_id, body.action, body.comment)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get("/plans/{plan_id}/versions", summary="Lista las instantáneas del plan")
async def list_plan_versions(
    plan_id: str,
    user_id: str = Depends(get_current_user),
    plans: PlanReviewService = Depends(get_plan_service),
):
    try:
        assert_plan_access(plans.get(plan_id), user_id)
        return plans.list_versions(plan_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get("/plans/{plan_id}/versions/{revision}", summary="Devuelve el esqueleto de una revisión")
async def get_plan_version(
    plan_id: str,
    revision: int,
    user_id: str = Depends(get_current_user),
    plans: PlanReviewService = Depends(get_plan_service),
):
    try:
        assert_plan_access(plans.get(plan_id), user_id)
        return plans.get_version(plan_id, revision)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)
