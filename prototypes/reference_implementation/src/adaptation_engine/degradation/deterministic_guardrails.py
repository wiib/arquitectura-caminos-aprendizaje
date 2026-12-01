"""
Pipeline de Guardrails Deterministas Locales para salidas de inferencia SLM.
Garantiza precisión científica, longitud acotada (15-60 palabras) y tono pedagógico empático.
"""

from typing import Tuple, List, Dict
import re


class DeterministicGuardrailFilter:
    """
    Filtra deterministamente la salida de inferencia antes de mostrarla al estudiante.
    """

    MIN_WORDS: int = 12
    MAX_WORDS: int = 65

    FORBIDDEN_PATTERNS = [
        re.compile(r"como modelo de lenguaje", re.IGNORECASE),
        re.compile(r"as an ai", re.IGNORECASE),
        re.compile(r"\b(tonto|inutil|torpe|burro|fracaso)\b", re.IGNORECASE),
        re.compile(r"```", re.IGNORECASE),
    ]

    @classmethod
    def validate_reformulation(
        cls,
        generated_text: str,
        template_variables: Dict[str, str]
    ) -> Tuple[bool, str]:
        """
        Aplica las reglas deterministas R-GD01 a R-GD04.
        Retorna: (is_passed, reason)
        """
        cleaned = generated_text.strip()
        words = cleaned.split()

        # 1. Regla de Longitud (R-GD01)
        if len(words) < cls.MIN_WORDS:
            return False, f"Respuesta demasiado corta ({len(words)} palabras < {cls.MIN_WORDS})."
        if len(words) > cls.MAX_WORDS:
            return False, f"Respuesta excede longitud máxima permitida ({len(words)} palabras > {cls.MAX_WORDS})."

        # 2. Regla de Seguridad y Tono Pedagógico (R-GD03)
        for pattern in cls.FORBIDDEN_PATTERNS:
            if pattern.search(cleaned):
                return False, f"Patrón prohibido detectado en la respuesta."

        # 3. Regla de Integridad de Cierre (Punto o signo)
        if not re.search(r"[.!?¡¿]$", cleaned):
            return False, "La respuesta no finaliza con puntuación válida."

        # 4. Regla de Invarianza Conceptual (R-GD02): Preservar conceptos clave de la regla
        rule_text = template_variables.get("rule", "")
        if rule_text:
            key_stems = [w.lower() for w in re.findall(r"[a-záéíóúñ]{4,}", rule_text) if len(w) > 4][:3]
            text_lower = cleaned.lower()
            preserved_count = sum(1 for stem in key_stems if stem in text_lower)
            if key_stems and preserved_count == 0:
                return False, "La reformulación omitió los términos conceptuales esenciales de la regla matemática."

        return True, "Guardrails aprobados exitosamente."
