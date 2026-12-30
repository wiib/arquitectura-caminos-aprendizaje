"""
Rutas de gobernanza docente: material de referencia/manual, revisión (aprobar, cambios, regenerar, rechazar)
y guías de producción manual de video.
"""

from typing import Any, Dict, List, Optional
import logging
import mimetypes

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel, Field

from src.shared.models import (
    LearningPathBundle,
    MaterialRole,
    ReferenceMaterial,
    ReviewAction,
    ReviewScopeMode,
    ReviewStatus,
)
from src.shared.tiering import AllTiersFailedError
from ..config import settings
from ..governance import (
    AccessDeniedError,
    ApprovalBlockedError,
    DraftNotFoundError,
    InvalidTransitionError,
    MaterialAccessDeniedError,
    MaterialNotFoundError,
    MaterialStore,
    MaterialTooLargeError,
    ReviewService,
    ReviewableDraft,
    ScopeViolationError,
    assert_owner_or_reviewer,
    subgraph_bundle,
)
from ..llm.prompt_templates import build_generation_messages, build_regeneration_messages
from ..llm.model_catalog import UnknownModelError
from ..llm.prompt_registry import PROMPT_ID_REGENERATION, prompt_metadata
from ..llm.tiered_generation import TieredGenerationService
from ..llm.video_brief_prompt import build_video_brief_messages, render_brief_markdown
from ..rag.material_retriever import MaterialRetriever
from ..rag.retriever import CurriculumRetriever
from .dependencies import (
    get_current_user,
    get_generation_service,
    get_material_retriever,
    get_material_store,
    get_retriever,
    get_review_service,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Teacher Governance"])


class ReviewRequest(BaseModel):
    action: ReviewAction
    comment: Optional[str] = Field(None, description="Obligatorio salvo al aprobar.")
    target_node_id: Optional[str] = None
    target_artifact_id: Optional[str] = None
    scope_mode: ReviewScopeMode = Field(
        ReviewScopeMode.FULL_PATH,
        description="FULL_PATH regenera el camino completo; NODES solo los nodos/artefactos indicados.",
    )
    target_node_ids: List[str] = Field(default_factory=list, description="Nodos del ámbito cuando scope_mode=NODES.")
    target_artifact_ids: List[str] = Field(
        default_factory=list, description="Artefactos del ámbito cuando scope_mode=NODES."
    )
    target_block_ids: List[str] = Field(
        default_factory=list,
        description="Bloques de un único artefacto cuando scope_mode=NODES; solo esos bloques cambian.",
    )


class VideoLessonRequest(BaseModel):
    instructions: str = Field("", description="Indicaciones adicionales del docente para el guion.")
    max_duration_seconds: int = Field(120, ge=10, le=600)
    model_preference: Optional[str] = Field(
        None, description="ID del catálogo (`proveedor:modelo`); vacío = modelo por defecto."
    )
    artifact_id: Optional[str] = Field(
        None,
        description="`VIDEO_LESSON` del nodo cuya guía se rehace, sin video final subido; vacío = guía nueva (ADR-021).",
    )


def _handle(exc: Exception) -> HTTPException:
    if isinstance(exc, (DraftNotFoundError, MaterialNotFoundError)):
        return HTTPException(status.HTTP_404_NOT_FOUND, f"No encontrado: {exc}")
    if isinstance(exc, InvalidTransitionError):
        return HTTPException(status.HTTP_409_CONFLICT, str(exc))
    if isinstance(exc, ScopeViolationError):
        return HTTPException(status.HTTP_409_CONFLICT, str(exc))
    if isinstance(exc, ApprovalBlockedError):
        return HTTPException(status.HTTP_409_CONFLICT, {"message": "Aprobación bloqueada.", "reasons": exc.reasons})
    if isinstance(exc, MaterialTooLargeError):
        return HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, str(exc))
    if isinstance(exc, MaterialAccessDeniedError):
        return HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    if isinstance(exc, AllTiersFailedError):
        return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    if isinstance(exc, UnknownModelError):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    raise exc


def _assert_access(draft: ReviewableDraft, user_id: str) -> None:
    """Acceden el docente propietario y los responsables designados al generar el borrador."""
    try:
        assert_owner_or_reviewer(
            draft.owner_id,
            draft.assigned_reviewer_ids,
            user_id,
            resource_label="borrador",
        )
    except AccessDeniedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc


# ------------------------------------------------------------------ material
@router.post("/materials", response_model=ReferenceMaterial, status_code=status.HTTP_201_CREATED,
             summary="Sube material de referencia (contexto IA) o material FINAL manual del docente")
async def upload_material(
    file: UploadFile = File(...),
    role: MaterialRole = Form(...),
    description: Optional[str] = Form(None),
    draft_id: Optional[str] = Form(None),
    target_node_id: Optional[str] = Form(None),
    target_artifact_id: Optional[str] = Form(None),
    user_id: str = Depends(get_current_user),
    store: MaterialStore = Depends(get_material_store),
    reviews: ReviewService = Depends(get_review_service),
):
    try:
        if draft_id:
            _assert_access(reviews.repo.get(draft_id), user_id)
        data = await file.read()
        return store.save(
            data=data, filename=file.filename or "material", role=role, uploaded_by=user_id,
            description=description, draft_id=draft_id,
            target_node_id=target_node_id, target_artifact_id=target_artifact_id,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get("/materials", response_model=List[ReferenceMaterial], summary="Lista el material de un borrador")
async def list_materials(
    draft_id: Optional[str] = Query(None),
    role: Optional[MaterialRole] = Query(None),
    user_id: str = Depends(get_current_user),
    store: MaterialStore = Depends(get_material_store),
):
    return [m for m in store.list(draft_id=draft_id, role=role) if m.uploaded_by == user_id]


# ------------------------------------------------------------------ borradores y revisión
def _last_decision(draft: ReviewableDraft) -> Optional[Dict[str, Any]]:
    if not draft.review_history:
        return None
    record = draft.review_history[-1]
    return {
        "action": record.action,
        "reviewer_id": record.reviewer_id,
        "comment": record.comment,
        "target_node_id": record.target_node_id,
        "target_artifact_id": record.target_artifact_id,
        "scope_mode": record.scope_mode,
        "target_node_ids": record.target_node_ids,
        "target_artifact_ids": record.target_artifact_ids,
        "decided_at": record.decided_at,
    }


def _draft_summary(draft: ReviewableDraft) -> Dict[str, Any]:
    """Resumen para la bandeja de borradores (D-06) y la vista de publicación (D-11)."""
    metadata = draft.bundle.curriculum_metadata
    return {
        "draft_id": draft.draft_id,
        "bundle_id": draft.bundle.bundle_id,
        "status": draft.status,
        "title": metadata.title,
        "subject": metadata.subject,
        "grade_level": metadata.target_level,
        "bloom_target": metadata.bloom_target,
        "rag_source_references": metadata.rag_source_references,
        # Destreza elegida en el asistente (ADR-019); los borradores anteriores no la tienen.
        "curriculum_standard_code": draft.generation_request.get("curriculum_standard_code"),
        "version": draft.bundle.version,
        "revision": draft.revision,
        "node_count": len(draft.bundle.nodes),
        "artifact_count": sum(len(node.artifacts) for node in draft.bundle.nodes),
        "reference_material_count": len(draft.reference_material_ids),
        "source_plan_id": draft.source_plan_id,
        "regeneration_count": draft.regeneration_count,
        "owner_id": draft.owner_id,
        "assigned_reviewer_ids": draft.assigned_reviewer_ids,
        "last_decision": _last_decision(draft),
        "published_sha256": draft.published_sha256,
        "created_at": draft.created_at,
        "updated_at": draft.updated_at,
    }


@router.get("/drafts", summary="Lista los borradores del docente (filtrable por estado)")
async def list_drafts(
    status_filter: Optional[ReviewStatus] = Query(None, alias="status"),
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
):
    return [
        _draft_summary(d)
        for d in reviews.repo.list(status_filter)
        if d.owner_id == user_id or user_id in d.assigned_reviewer_ids
    ]


@router.get("/drafts/{draft_id}", response_model=ReviewableDraft, summary="Obtiene un borrador con su historial")
async def get_draft(
    draft_id: str,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
):
    try:
        draft = reviews.repo.get(draft_id)
        _assert_access(draft, user_id)
        return draft
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post("/drafts/{draft_id}/new-version", status_code=status.HTTP_201_CREATED,
             summary="Crea la versión nueva de un camino aprobado como borrador sucesor (ADR-019, RU-D11)")
async def create_new_version(
    draft_id: str,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
):
    """
    Solo el autor, desde la última versión aprobada y si no hay otra versión nueva abierta (409). El borrador nuevo
    conserva el `bundle_id`, sube la versión y nace pendiente; la aprobada sigue distribuyéndose hasta aprobarlo.
    """
    try:
        return _draft_summary(reviews.create_new_version(draft_id, user_id))
    except AccessDeniedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get("/drafts/{draft_id}/versions", summary="Lista las instantáneas del bundle (historial de revisiones)")
async def list_draft_versions(
    draft_id: str,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
):
    try:
        _assert_access(reviews.repo.get(draft_id), user_id)
        return reviews.list_versions(draft_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get("/drafts/{draft_id}/versions/{revision}", summary="Devuelve el bundle completo de una revisión")
async def get_draft_version(
    draft_id: str,
    revision: int,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
):
    try:
        _assert_access(reviews.repo.get(draft_id), user_id)
        return reviews.get_version(draft_id, revision)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get("/drafts/{draft_id}/diff", summary="Compara dos revisiones del camino (por defecto, la vigente con la anterior)")
async def draft_diff(
    draft_id: str,
    from_revision: Optional[int] = Query(default=None, alias="from", ge=1, description="Revisión inicial."),
    to_revision: Optional[int] = Query(default=None, alias="to", ge=1, description="Revisión final."),
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
):
    try:
        _assert_access(reviews.repo.get(draft_id), user_id)
        return reviews.diff_versions(draft_id, from_revision, to_revision)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post("/drafts/{draft_id}/review", response_model=ReviewableDraft,
             summary="Aprueba, solicita cambios, solicita regeneración o rechaza el material")
async def review_draft(
    draft_id: str,
    body: ReviewRequest,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
):
    try:
        _assert_access(reviews.repo.get(draft_id), user_id)
        return reviews.review(
            draft_id,
            user_id,
            body.action,
            body.comment,
            body.target_node_id,
            body.target_artifact_id,
            body.scope_mode,
            body.target_node_ids,
            body.target_artifact_ids,
            body.target_block_ids,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.put("/drafts/{draft_id}/bundle", response_model=ReviewableDraft,
            summary="Edición manual del material generado (vuelve a PENDING_REVIEW)")
async def edit_draft_bundle(
    draft_id: str,
    bundle: LearningPathBundle,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
):
    try:
        _assert_access(reviews.repo.get(draft_id), user_id)
        return reviews.edit_bundle(draft_id, user_id, bundle)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post("/drafts/{draft_id}/materials/{material_id}/attach", response_model=ReviewableDraft,
             summary="Adjunta material FINAL manual en sustitución del contenido generado")
async def attach_final_material(
    draft_id: str,
    material_id: str,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
):
    try:
        _assert_access(reviews.repo.get(draft_id), user_id)
        return reviews.attach_final_material(draft_id, material_id, user_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get("/drafts/{draft_id}/materials/{material_id}/file", response_class=Response,
            summary="Archivo de un material del borrador, p. ej. el video final del docente (ADR-021)")
async def get_draft_material_file(
    draft_id: str,
    material_id: str,
    user_id: str = Depends(get_current_user),
    store: MaterialStore = Depends(get_material_store),
    reviews: ReviewService = Depends(get_review_service),
):
    try:
        _assert_access(reviews.repo.get(draft_id), user_id)
        material = store.get(material_id)
        # Solo el material asociado a este borrador: lo demás responde 404 sin revelar si existe.
        if material.draft_id != draft_id:
            raise MaterialNotFoundError(material_id)
        media_type = mimetypes.guess_type(material.filename)[0] or "application/octet-stream"
        return Response(content=store.read_bytes(material), media_type=media_type)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post("/drafts/{draft_id}/regenerate", response_model=ReviewableDraft,
             summary="Ejecuta la regeneración solicitada aplicando las instrucciones del revisor")
async def regenerate_draft(
    draft_id: str,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
    generator: TieredGenerationService = Depends(get_generation_service),
    retriever: CurriculumRetriever = Depends(get_retriever),
    material_retriever: MaterialRetriever = Depends(get_material_retriever),
):
    def regenerate_fn(draft: ReviewableDraft, instructions: str, scope):
        req = draft.generation_request
        if scope.retry_note:
            instructions = f"{instructions}\n\n{scope.retry_note}"
        if scope.is_full_path:
            current = draft.bundle
            scope_note = ""
            prompt_mode = "regeneration"
        elif scope.block_ids:
            current = subgraph_bundle(draft.bundle, scope)
            artifact_id = current.nodes[0].artifacts[0].artifact_id
            scope_note = (
                f"ÁMBITO DE ESTA EDICIÓN: solo los bloques {', '.join(scope.block_ids)} del artefacto "
                f"'{artifact_id}'. Los demás bloques y campos son contexto de solo lectura: devuélvelos "
                "idénticos. Cada bloque pedido conserva su block_id, su clase y su rol. Devuelve únicamente "
                "este mismo nodo con este mismo artefacto.\n\n"
            )
            prompt_mode = "regeneration_block"
        else:
            current = subgraph_bundle(draft.bundle, scope)
            node_ids = ", ".join(node.node_id for node in current.nodes)
            scope_note = (
                "ÁMBITO DE ESTA EDICIÓN: solo los nodos incluidos en la versión actual "
                f"({node_ids}). El resto del camino no se edita y no debe aparecer en tu respuesta: "
                "devuelve únicamente este mismo conjunto de nodos con el cambio aplicado.\n\n"
            )
            prompt_mode = "regeneration_unit"

        messages = build_regeneration_messages(
            current_bundle=current.model_dump(mode="json"),
            teacher_instructions=instructions,
            subject=req["subject"],
            grade_level=req["grade_level"],
            learning_objective=req["learning_objective"],
            bloom_target=req["bloom_target"],
            rag_context=retriever.retrieve_context(
                req["learning_objective"],
                top_k=3,
                subject=req["subject"],
                grade_level=req["grade_level"],
            ),
            teacher_reference_text=material_retriever.retrieve_text(
                draft.reference_material_ids,
                req["learning_objective"],
                requester_id=user_id,
                draft_id=draft_id,
                subject=req["subject"],
                grade_level=req["grade_level"],
            ),
            requested_artifact_types=req.get("requested_artifact_types"),
            scope_note=scope_note,
        )
        bundle, metrics = generator.generate_bundle(
            messages,
            req.get("model_preference"),
            temperature=settings.regeneration_temperature,
            previous=draft.bundle,
        )
        metrics = {
            **metrics,
            **prompt_metadata(PROMPT_ID_REGENERATION),
            "prompt_mode": prompt_mode,
            "temperature": settings.regeneration_temperature,
            "scope": scope.as_dict(),
        }
        return bundle, metrics

    try:
        _assert_access(reviews.repo.get(draft_id), user_id)
        return reviews.regenerate(draft_id, regenerate_fn)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


# ------------------------------------------------------------------ guía de video manual
@router.post("/drafts/{draft_id}/nodes/{node_id}/video-lessons", response_model=ReviewableDraft,
             summary="Genera guion, pasos y prompts para que el docente produzca un video manualmente")
async def create_video_lesson(
    draft_id: str,
    node_id: str,
    body: VideoLessonRequest,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
    generator: TieredGenerationService = Depends(get_generation_service),
):
    try:
        draft = reviews.repo.get(draft_id)
        _assert_access(draft, user_id)
        node = next((n for n in draft.bundle.nodes if n.node_id == node_id), None)
        if node is None:
            raise ValueError(f"El nodo '{node_id}' no existe en el borrador.")
        # Al rehacer una guía, su resumen anterior no entra como contexto de la nueva.
        context = [a for a in node.artifacts if a.artifact_id != body.artifact_id]
        messages = build_video_brief_messages(
            node_title=node.title,
            concept_key=node.concept_key,
            bloom_level=node.bloom_level.value,
            learning_objective=draft.bundle.curriculum_metadata.learning_objective,
            context_text="\n".join(a.content_payload.text_content for a in context),
            teacher_instructions=body.instructions,
            max_duration_seconds=body.max_duration_seconds,
        )
        if body.artifact_id is not None:
            # Se comprueba antes de llamar al modelo: rehacer exige una guía existente sin video final.
            reviews.check_video_brief_replaceable(draft, node_id, body.artifact_id)
        brief, _ = generator.generate_video_brief(messages, body.model_preference)
        return reviews.add_video_lesson(
            draft_id, node_id, brief, artifact_id=body.artifact_id, replace=body.artifact_id is not None
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get("/drafts/{draft_id}/artifacts/{artifact_id}/video-brief.md", response_class=PlainTextResponse,
            summary="Descarga la guía de producción de video en Markdown")
async def download_video_brief(
    draft_id: str,
    artifact_id: str,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
):
    try:
        draft = reviews.repo.get(draft_id)
        _assert_access(draft, user_id)
        artifact = reviews._find_artifact(draft.bundle, artifact_id)
        if artifact.content_payload.video_brief is None:
            raise ValueError("El artefacto no tiene guía de producción de video.")
        return render_brief_markdown(artifact.content_payload.video_brief)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)
