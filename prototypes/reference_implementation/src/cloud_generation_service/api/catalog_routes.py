"""
Catálogo curricular para el Portal Web Docente (D-04 paso 1 y D-08 selector de errores conceptuales).

Expone las destrezas curriculares indexadas por el módulo RAG, de modo que el docente pueda buscarlas
por área, grado o texto libre sin conocer códigos ni prompts (RF-02, RF-05).
"""

from typing import Any, Dict, List, Optional
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from src.shared.models import SubjectArea, TargetGradeLevel
from ..rag.retriever import CurriculumRetriever
from .dependencies import get_current_user, get_retriever

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Curriculum Catalog"])


class CurriculumSkill(BaseModel):
    """Destreza con criterio de desempeño del currículo oficial indexado (MINEDUC EGB Superior)."""

    fragment_id: str
    curriculum_standard_code: str = Field(..., description="Código oficial de la destreza, p. ej. M.4.1.20.")
    topic: str = Field(..., description="Tema pedagógico de la destreza.")
    subject: Optional[str] = Field(None, description="Área STEM a la que pertenece.")
    grade_level: Optional[str] = Field(None, description="Grado de EGB Superior de la destreza.")
    official_source: str = Field("", description="Fuente oficial del fragmento curricular.")
    content_text: str = Field(..., description="Texto oficial de la destreza.")
    key_concepts: List[str] = Field(default_factory=list)
    documented_misconceptions: List[Dict[str, Any]] = Field(
        default_factory=list, description="Errores conceptuales documentados para la destreza."
    )


@router.get(
    "/curriculum/skills",
    response_model=List[CurriculumSkill],
    summary="Lista y busca las destrezas curriculares indexadas (buscador del asistente docente)",
)
async def list_curriculum_skills(
    subject: Optional[SubjectArea] = Query(None, description="Filtra por área STEM."),
    grade_level: Optional[TargetGradeLevel] = Query(None, description="Filtra por grado de EGB Superior."),
    q: str = Query("", description="Texto libre para búsqueda semántica sobre las destrezas."),
    limit: int = Query(50, ge=1, le=200, description="Número máximo de destrezas devueltas."),
    user_id: str = Depends(get_current_user),
    retriever: CurriculumRetriever = Depends(get_retriever),
):
    return retriever.list_skills(
        subject=subject.value if subject else None,
        grade_level=grade_level.value if grade_level else None,
        query=q,
        limit=limit,
    )


@router.get(
    "/curriculum/skills/{code}",
    response_model=CurriculumSkill,
    summary="Obtiene una destreza curricular por su código oficial (incluye errores conceptuales)",
)
async def get_curriculum_skill(
    code: str,
    user_id: str = Depends(get_current_user),
    retriever: CurriculumRetriever = Depends(get_retriever),
):
    skill = retriever.get_skill(code)
    if skill is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f"No se encontró la destreza '{code}' en el catálogo curricular indexado.",
        )
    return skill
