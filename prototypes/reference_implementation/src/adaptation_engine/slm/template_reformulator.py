"""
Adaptador de reformulación de plantillas estáticas para el cliente móvil.
Acota estrictamente la generación del modelo local a reexpresar plantillas pedagógicas pre-aprobadas.
"""

from typing import Dict, Any, Tuple
import time

from ..degradation.deterministic_guardrails import DeterministicGuardrailFilter


class TemplateReformulator:
    """
    Ejecuta la reformulación adaptativa de plantillas estáticas.
    """

    def __init__(self, use_simulated_slm: bool = True):
        self.use_simulated_slm = use_simulated_slm

    def reformulate(
        self,
        raw_template_text: str,
        variables: Dict[str, str],
        student_tone: str = "ENCOURAGING"
    ) -> Tuple[str, bool, str, int]:
        """
        Retorna: (final_text, guardrails_passed, source, latency_ms)
        """
        start = time.perf_counter()

        # Si no se usa SLM o como base, interpolar la plantilla cruda
        interpolated_static = raw_template_text
        for k, v in variables.items():
            interpolated_static = interpolated_static.replace(f"{{{k}}}", str(v))

        if not self.use_simulated_slm:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return interpolated_static, True, "STATIC_TEMPLATE_OFFLINE", max(1, latency_ms)

        # Generación simulada de reformulación con tono empático para EGB Superior
        simulated_output = (
            f"¡Ánimo! Al resolver observamos que {variables.get('student_error', 'hubo un detalle en tu cálculo')}. "
            f"Ten presente que {variables.get('rule', 'en una igualdad matemática aplicamos la misma operación a ambos lados')}. "
            f"¿Qué resultado obtienes si revisas {variables.get('guiding_question', 'el paso anterior')}?"
        )

        # Validar mediante Guardrails Deterministas
        passed, reason = DeterministicGuardrailFilter.validate_reformulation(
            generated_text=simulated_output,
            template_variables=variables
        )

        latency_ms = int((time.perf_counter() - start) * 1000)

        if passed:
            return simulated_output, True, "ON_DEVICE_SLM", latency_ms
        else:
            # Fallback inmediato a plantilla estática directa
            return interpolated_static, False, "STATIC_TEMPLATE_FALLBACK", latency_ms
