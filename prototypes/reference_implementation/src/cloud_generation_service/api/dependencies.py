"""
Proveedores de dependencias compartidas (inyectables y sustituibles en pruebas con app.dependency_overrides).
"""

from functools import lru_cache
from typing import Optional

from fastapi import Depends, Header, HTTPException, status

from ..governance import (
    CourseRepository,
    CourseService,
    DraftRepository,
    MaterialStore,
    MediaService,
    MediaStore,
    PlanDraftRepository,
    PlanReviewService,
    ReviewService,
    published_bundle_access,
)
from ..feedback import FeedbackCorrectionService, FeedbackReformulationService
from ..llm.client_factory import build_image_generator
from ..llm.image_base import ImageGenerator
from ..llm.tiered_generation import TieredGenerationService
from ..materialization import MaterializationJobRepository, MaterializationService
from ..rag.material_retriever import MaterialRetriever
from ..rag.retriever import CurriculumRetriever


@lru_cache
def get_retriever() -> CurriculumRetriever:
    return CurriculumRetriever()


@lru_cache
def get_material_store() -> MaterialStore:
    return MaterialStore()


def get_material_retriever(
    store: MaterialStore = Depends(get_material_store),
) -> MaterialRetriever:
    """Recuperador de fragmentos del material del docente; sin caché para poder sustituir el almacén."""
    return MaterialRetriever(store)


@lru_cache
def get_media_store() -> MediaStore:
    return MediaStore()


@lru_cache
def get_review_service() -> ReviewService:
    return ReviewService(repository=DraftRepository(), materials=get_material_store(), media=get_media_store())


def get_course_service(reviews: ReviewService = Depends(get_review_service)) -> CourseService:
    """Cursos con código de clase (D-03); sin caché para poder sustituir el servicio de revisión en las pruebas."""
    return CourseService(
        repository=CourseRepository(),
        published_bundle_ids=lambda: {d.bundle.bundle_id for d in reviews.published_catalog()},
        bundle_access=published_bundle_access(reviews),
        latest_published_version=reviews.latest_published_version,  # «tal como está» (ADR-019)
    )


@lru_cache
def get_image_generator() -> Optional[ImageGenerator]:
    """Adaptador de imágenes; sin uno configurado se puede subir una imagen pero no generarla."""
    return build_image_generator()


def get_media_service(
    reviews: ReviewService = Depends(get_review_service),
    store: MediaStore = Depends(get_media_store),
    generator: Optional[ImageGenerator] = Depends(get_image_generator),
) -> MediaService:
    return MediaService(reviews, store, generator)


@lru_cache
def get_plan_service() -> PlanReviewService:
    return PlanReviewService(repository=PlanDraftRepository())


@lru_cache
def get_generation_service() -> TieredGenerationService:
    return TieredGenerationService()


@lru_cache
def get_feedback_correction_service() -> FeedbackCorrectionService:
    """Corrección de la resolución que pide la app (ADR-020, extensión experimental); sustituible en pruebas."""
    return FeedbackCorrectionService()


@lru_cache
def get_feedback_reformulation_service() -> FeedbackReformulationService:
    """Reformulación de la plantilla que la app pide sola (regla 7 de ADR-017); sustituible en pruebas."""
    return FeedbackReformulationService()


@lru_cache
def get_materialization_service() -> MaterializationService:
    return MaterializationService(
        plan_service=get_plan_service(),
        review_service=get_review_service(),
        generator=get_generation_service(),
        job_repository=MaterializationJobRepository(),
        retriever=get_retriever(),
        materials=get_material_store(),
        material_retriever=MaterialRetriever(get_material_store()),
    )


def get_current_user(x_user_id: Optional[str] = Header(default=None, alias="X-User-Id")) -> str:
    """
    Identidad seudonimizada del docente/responsable, inyectada por el API Gateway tras la autenticación.
    El servicio no gestiona credenciales: solo exige que el Gateway haya identificado al actor.
    """
    if not x_user_id or not x_user_id.strip():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta la identidad del usuario (X-User-Id).")
    return x_user_id.strip()
