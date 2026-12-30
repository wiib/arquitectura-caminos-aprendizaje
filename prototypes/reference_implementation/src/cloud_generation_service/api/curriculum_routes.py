"""
Rutas de la API REST para generación de caminos de aprendizaje, descarga de bundles y telemetría.
Conforme a la especificación OpenAPI 3.1 (01_cloud_generation_contracts.md).
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, Any, List
import logging
import sqlite3

from ..telemetry import TelemetryConflict, TelemetryStore, get_telemetry_store
import uuid

from src.shared.models import (
    ArtifactType,
    LearningPathBundle,
    SubjectArea,
    TargetGradeLevel,
    BloomLevel,
    ReviewStatus,
    StudentTelemetryPayload,
    DownstreamSyncRequest,
    DownstreamSyncResponse,
    PendingBundle,
)
from src.shared.tiering import AllTiersFailedError
from ..rag.retriever import CurriculumRetriever
from ..llm.prompt_templates import build_generation_messages
from ..llm.model_catalog import UnknownModelError
from ..llm.tiered_generation import TieredGenerationService
from ..validation.schema_validator import ArtifactRegenerationExhaustedError
from ..governance import MaterialAccessDeniedError, MaterialNotFoundError, ReviewService
from ..rag.material_retriever import MaterialRetriever
from ..config import settings
from ..curriculum_codes import normalize_standard_code
from ..governance import ClassCodeNotFoundError, CourseService
from .dependencies import (
    get_course_service,
    get_current_user,
    get_generation_service,
    get_material_retriever,
    get_retriever,
    get_review_service,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Curriculum Generation & Sync"])

class GenerateLearningPathRequest(BaseModel):
    subject: SubjectArea = Field(default=SubjectArea.MATHEMATICS, description="Área STEM")
    grade_level: TargetGradeLevel = Field(default=TargetGradeLevel.EGB_SUPERIOR_9NO, description="Grado EGB Superior")
    learning_objective: str = Field(
        ..., 
        min_length=10, 
        examples=["Resolver ecuaciones de primer grado con una incógnita en Q aplicando propiedades de la igualdad."]
    )
    bloom_target: BloomLevel = Field(default=BloomLevel.APPLY, description="Nivel máximo de Bloom a alcanzar")
    model_preference: Optional[str] = Field(
        default=None,
        description="ID del catálogo (`proveedor:modelo`); vacío = modelo por defecto.",
    )
    reference_material_ids: List[str] = Field(
        default_factory=list, description="IDs de material de referencia subido previamente por el docente."
    )
    reviewer_ids: List[str] = Field(
        default_factory=list, description="Responsables adicionales autorizados a revisar el borrador."
    )
    requested_artifact_types: List[ArtifactType] = Field(
        default_factory=list,
        description="Tipos de artefacto deseados por el docente (paso 4 del asistente); vacío = a criterio del modelo.",
    )
    curriculum_standard_code: Optional[str] = Field(
        default=None,
        description="Código de la destreza elegida en el asistente (p. ej. M.4.1.20); se guarda normalizado en el "
        "borrador para encontrar los caminos de una destreza (ADR-019).",
        examples=["M.4.1.20"],
    )

    @field_validator("curriculum_standard_code")
    @classmethod
    def normalize_skill_code(cls, value: Optional[str]) -> Optional[str]:
        return normalize_standard_code(value)


class GenerationResponse(BaseModel):
    draft_id: str
    bundle_id: str
    version: int
    status: ReviewStatus
    validation_passed: bool
    generation_metrics: Dict[str, Any]
    bundle_payload: LearningPathBundle
    next_step: str = "Revise el borrador y apruebe, solicite cambios, regeneración o rechace en /drafts/{draft_id}/review."


@router.post(
    "/curriculum/generate-learning-path",
    response_model=GenerationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Genera un borrador validado de camino de aprendizaje STEM pendiente de revisión docente"
)
async def generate_learning_path(
    request: GenerateLearningPathRequest,
    user_id: str = Depends(get_current_user),
    reviews: ReviewService = Depends(get_review_service),
    generator: TieredGenerationService = Depends(get_generation_service),
    retriever: CurriculumRetriever = Depends(get_retriever),
    material_retriever: MaterialRetriever = Depends(get_material_retriever),
):
    try:
        # 1. Recuperar contexto curricular oficial mediante RAG
        rag_context = retriever.retrieve_context(
            request.learning_objective,
            top_k=3,
            subject=request.subject.value,
            grade_level=request.grade_level.value,
        )

        # 2. Incorporar los fragmentos pertinentes del material de referencia del docente
        # (contexto de apoyo, subordinado al anclaje curricular oficial).
        teacher_context = material_retriever.retrieve_text(
            request.reference_material_ids,
            request.learning_objective,
            requester_id=user_id,
            subject=request.subject.value,
            grade_level=request.grade_level.value,
        )

        # 3. Ensamblar prompt con Few-Shot alineado a la Taxonomía de Bloom
        messages = build_generation_messages(
            subject=request.subject.value,
            grade_level=request.grade_level.value,
            learning_objective=request.learning_objective,
            bloom_target=request.bloom_target.value,
            rag_context=rag_context,
            teacher_reference_text=teacher_context,
            requested_artifact_types=[t.value for t in request.requested_artifact_types],
            prompt_version=settings.generation_prompt_version,
        )

        # 4. Generación bajo la jerarquía BACK -> NUBE con bucle de regeneración sintáctica
        bundle_obj, metrics = generator.generate_bundle(
            messages, request.model_preference, prompt_version=settings.generation_prompt_version
        )

        # 4.b La identidad del paquete la asigna el servidor: el modelo suele copiar `bundle_id` y
        # `version` del ejemplo few-shot, y dos caminos distintos no pueden compartir identificador
        # (el catálogo publicado deduplica por `bundle_id`).
        bundle_obj.bundle_id = str(uuid.uuid4())
        bundle_obj.version = 1

        # 5. Crear borrador PENDING_REVIEW: nada se empaqueta sin aprobación humana
        draft = reviews.create_draft(
            owner_id=user_id,
            bundle=bundle_obj,
            generation_request=request.model_dump(mode="json"),
            generation_metrics=metrics,
            reference_material_ids=request.reference_material_ids,
            assigned_reviewer_ids=request.reviewer_ids,
        )

        return GenerationResponse(
            draft_id=draft.draft_id,
            bundle_id=bundle_obj.bundle_id,
            version=bundle_obj.version,
            status=draft.status,
            validation_passed=True,
            generation_metrics=metrics,
            bundle_payload=bundle_obj,
        )

    except MaterialNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Material de referencia no encontrado: {e}")
    except MaterialAccessDeniedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except AllTiersFailedError as e:
        logger.error(f"Ningún nivel de la jerarquía pudo generar el material: {e}")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))
    except UnknownModelError as e:
        logger.warning(f"Modelo no permitido en la petición: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )
    except ArtifactRegenerationExhaustedError as e:
        logger.error(f"Fallo de validación tras agotar reintentos: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"No se pudo generar un paquete sintácticamente válido tras múltiples reintentos: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error inesperado en generación de currículo: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en el servicio de generación cloud: {str(e)}"
        )


@router.get(
    "/curriculum/bundles/{bundle_id}/download",
    summary="Descarga el archivo .bundle comprimido (solo existe para borradores aprobados)"
)
async def download_bundle(
    bundle_id: str,
    version: int = Query(default=1, ge=1),
    reviews: ReviewService = Depends(get_review_service),
):
    filename = f"learning_path_{bundle_id}_v{version}.bundle"
    file_path = reviews.bundles_dir / filename

    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bundle con ID {bundle_id} (versión {version}) no encontrado."
        )

    return FileResponse(
        path=file_path,
        media_type="application/zip",
        filename=filename
    )


@router.post(
    "/sync/upstream",
    summary="Confirma los intentos y sesiones guardados en el ensayo local",
    responses={409: {"description": "Identificador en conflicto"},
               503: {"description": "Almacenamiento de telemetría no disponible"}},
)
def sync_upstream_telemetry(
    payload: StudentTelemetryPayload,
    store: TelemetryStore | None = Depends(get_telemetry_store),
):
    if store is None:
        raise HTTPException(503, "La recepción de telemetría está deshabilitada.")
    try:
        store.save(payload)
    except TelemetryConflict as exc:
        raise HTTPException(409, "El identificador ya corresponde a otro registro.") from exc
    except sqlite3.Error as exc:
        raise HTTPException(503, "No se pudo guardar la telemetría.") from exc

    processed_attempt_ids = [att.attempt_id for att in payload.task_attempts]
    processed_session_ids = [sess.session_id for sess in payload.sessions]

    return {
        "status": "success",
        "client_id": payload.client_id,
        "processed_attempt_ids": processed_attempt_ids,
        "processed_session_ids": processed_session_ids,
    }


@router.post(
    "/sync/downstream",
    response_model=DownstreamSyncResponse,
    summary="Devuelve los bundles aprobados que el móvil aún no ha recibido (nuevos o versiones más recientes)"
)
async def sync_downstream_bundles(
    payload: DownstreamSyncRequest,
    reviews: ReviewService = Depends(get_review_service),
    courses: CourseService = Depends(get_course_service),
):
    installed = {ref.bundle_id: ref.version for ref in payload.installed_bundles}
    candidates = reviews.pending_for(installed)
    if payload.class_code is not None:
        # Con código de clase, solo lo que el docente asignó al curso (D-03; PLAN-consumo-material.md, CM-D10).
        try:
            course = courses.by_code(payload.class_code)
        except ClassCodeNotFoundError:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, "No existe un curso con ese código. Revisa el código con tu docente."
            )
        except ValueError as exc:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
        # Los caminos reutilizados llegan en la versión que el docente aceptó (ADR-019, RU-D2).
        candidates = reviews.pending_for_course(course.bundle_ids, course.reused_versions, installed)
    pending = [
        PendingBundle(
            bundle_id=d.bundle.bundle_id,
            version=d.bundle.version,
            payload_sha256=d.published_sha256,
            curriculum_unit=d.bundle.curriculum_metadata.title,
            download_url=f"/api/v1/curriculum/bundles/{d.bundle.bundle_id}/download?version={d.bundle.version}",
        )
        for d in candidates
    ]
    logger.info(f"Sync downstream del cliente {payload.client_id}: {len(pending)} bundles pendientes.")
    return DownstreamSyncResponse(client_id=payload.client_id, pending_bundles=pending)
