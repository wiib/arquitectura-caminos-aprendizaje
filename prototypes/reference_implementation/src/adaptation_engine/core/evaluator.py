"""
Evaluador determinista de respuestas a tareas y cuestionarios contra rúbricas pedagógicas.
Extrae diagnósticos de errores conceptuales (misconceptions) sin invocar LLMs.
"""

from typing import Optional
from dataclasses import dataclass

from src.shared.models import AssessmentRubric


@dataclass
class EvaluationScore:
    is_correct: bool
    raw_score: float
    pedagogical_explanation: str
    diagnosed_misconception: Optional[str]


class AssessmentEvaluator:
    """
    Evalúa la opción seleccionada por el estudiante frente a la rúbrica formal del artefacto.
    """

    @staticmethod
    def evaluate(rubric: AssessmentRubric, selected_option_id: str) -> EvaluationScore:
        matching_option = next((opt for opt in rubric.options if opt.option_id == selected_option_id), None)
        
        if not matching_option:
            return EvaluationScore(
                is_correct=False,
                raw_score=0.0,
                pedagogical_explanation="Opción no válida o no encontrada en la rúbrica de evaluación.",
                diagnosed_misconception="INVALID_OPTION_SELECTION"
            )

        return EvaluationScore(
            is_correct=matching_option.is_correct,
            raw_score=1.0 if matching_option.is_correct else 0.0,
            pedagogical_explanation=matching_option.pedagogical_explanation,
            diagnosed_misconception=matching_option.misconception_type if not matching_option.is_correct else None
        )
