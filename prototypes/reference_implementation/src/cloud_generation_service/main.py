"""
Punto de entrada de la aplicación FastAPI: Cloud Curriculum Generation & Telemetry Service.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from .api.catalog_routes import router as catalog_router
from .api.course_routes import router as course_router
from .api.shared_path_routes import router as shared_path_router
from .api.notification_routes import router as notification_router
from .api.curriculum_routes import router as curriculum_router
from .api.feedback_routes import router as feedback_router
from .api.materialization_routes import router as materialization_router
from .api.media_routes import router as media_router
from .api.plan_routes import router as plan_router
from .api.review_routes import router as review_router
from .config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("cloud_generation_service")

app = FastAPI(
    title="Cloud Curriculum Generation & Telemetry API",
    version="1.0.0",
    description="Microservicio para generación asistida de caminos de aprendizaje STEM con DeepSeek y sincronización offline."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(catalog_router)
app.include_router(curriculum_router)
app.include_router(plan_router)
app.include_router(materialization_router)
app.include_router(review_router)
app.include_router(media_router)
app.include_router(course_router)
app.include_router(shared_path_router)
app.include_router(notification_router)
app.include_router(feedback_router)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "service": "cloud_generation_service",
        "deepseek_configured": settings.deepseek_api_key != "",
        "deepseek_model": settings.deepseek_model,
        # Modelo cloud que se usa cuando una solicitud no elige otro (ADR-016; ver config.default_cloud_model).
        "cloud_default_model": settings.cloud_llm_model,
        "back_tier_configured": bool(settings.back_llm_base_url and settings.back_llm_model),
    }
