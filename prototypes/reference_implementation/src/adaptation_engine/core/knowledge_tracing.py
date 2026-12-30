"""
Servicio de rastreo de conocimiento (Knowledge Tracing) adaptativo ligero.
Implementa el modelo de suavizado exponencial con penalización por pistas para ejecución en dispositivos móviles.
"""

class KnowledgeTracingService:
    """
    Computa el nivel de dominio conceptual M_c in [0.0, 1.0] basado en el historial y el intento actual.
    """

    ALPHA_BASE: float = 0.35
    HINT_PENALTY_FACTOR: float = 0.75

    @classmethod
    def calculate_new_mastery(
        cls,
        current_mastery: float,
        score: float,
        hints_used: int = 0
    ) -> float:
        """
        Calcula la nueva maestría:
        M_c^(t) = M_c^(t-1) + alpha_efectivo * (S_t - M_c^(t-1))
        """
        effective_alpha = cls.ALPHA_BASE * (cls.HINT_PENALTY_FACTOR if hints_used > 0 else 1.0)
        
        new_mastery = current_mastery + effective_alpha * (score - current_mastery)
        
        # Acotar estrictamente entre 0.0 y 1.0
        return round(max(0.0, min(1.0, new_mastery)), 4)
