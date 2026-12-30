"""
Árbitro de Degradación Controlada para la entrega de retroalimentación pedagógica.
Aplica la jerarquía de ejecución EDGE -> BACK -> NUBE (ADR-005) y, como último recurso,
la plantilla estática determinista (100% offline, sin IA generativa).
"""

from typing import Callable, Dict, List, Optional
from dataclasses import dataclass, field
import time

from src.shared.models import InferenceTier
from src.shared.tiering import AllTiersFailedError, TaskComplexity, TierHandler, TierRouter

from .hardware_profiler import HardwareProfiler
from .deterministic_guardrails import DeterministicGuardrailFilter
from ..slm.template_reformulator import TemplateReformulator

# Firma del cliente de un nivel remoto: (plantilla_cruda, variables, tono) -> texto reformulado
RemoteFeedbackFn = Callable[[str, Dict[str, str], str], str]


@dataclass
class FeedbackResult:
    text: str
    source: str  # 'ON_DEVICE_SLM', 'BACK_SERVER', 'CLOUD_FALLBACK', 'STATIC_TEMPLATE_OFFLINE', 'STATIC_TEMPLATE_FALLBACK'
    latency_ms: int
    guardrails_passed: bool
    tier: Optional[InferenceTier] = None          # None = plantilla estática (sin modelo)
    tier_trace: List[Dict[str, object]] = field(default_factory=list)


def interpolate(template: str, variables: Dict[str, str]) -> str:
    out = template
    for k, v in variables.items():
        out = out.replace(f"{{{k}}}", str(v))
    return out


class DegradationArbiter:
    """
    Decide la estrategia de retroalimentación generativa según hardware y conectividad:
        1. EDGE  - SLM local (llama.cpp) si el hardware califica. Único nivel generativo sin internet.
        2. BACK  - backend propio del sistema (modelo auto-hospedado), solo con internet.
        3. CLOUD - LLM comercial, solo con internet.
        4. Plantilla estática determinista si ningún nivel responde o supera los guardrails.
    Sin internet solo intervienen EDGE y la plantilla estática: no existe un servidor en red local.
    Todo texto generado por cualquier nivel pasa por los mismos guardrails deterministas.
    """

    def __init__(
        self,
        profiler: HardwareProfiler = None,
        reformulator: TemplateReformulator = None,
        is_online: bool = False,
        back_feedback_fn: Optional[RemoteFeedbackFn] = None,
        is_back_reachable: Callable[[], bool] = lambda: False,
        cloud_feedback_fn: Optional[RemoteFeedbackFn] = None,
        router: Optional[TierRouter] = None,
    ):
        self.profiler = profiler or HardwareProfiler()
        self.reformulator = reformulator or TemplateReformulator()
        self.is_online = is_online
        self.back_feedback_fn = back_feedback_fn
        self.is_back_reachable = is_back_reachable
        self.cloud_feedback_fn = cloud_feedback_fn
        self.router = router or TierRouter()

    # ------------------------------------------------------------------ manejadores por nivel
    def _edge_handler(self, raw_template_text, variables, tone) -> TierHandler:
        def run() -> FeedbackResult:
            text, passed, source, latency = self.reformulator.reformulate(raw_template_text, variables, tone)
            return FeedbackResult(text, source, latency, passed, tier=InferenceTier.EDGE)

        return TierHandler(
            tier=InferenceTier.EDGE,
            run=run,
            is_available=self.profiler.is_slm_eligible,
            accept=lambda r: r.guardrails_passed,
        )

    def _remote_handler(
        self, tier, source, fn, available, raw_template_text, variables, tone, apply_guardrails=True
    ) -> TierHandler:
        def run() -> FeedbackResult:
            start = time.perf_counter()
            text = fn(raw_template_text, variables, tone)
            passed = True
            if apply_guardrails:
                passed, _reason = DeterministicGuardrailFilter.validate_reformulation(text, variables)
            return FeedbackResult(text, source, int((time.perf_counter() - start) * 1000), passed, tier=tier)

        return TierHandler(tier=tier, run=run, is_available=available, accept=lambda r: r.guardrails_passed)

    def resolve_feedback(
        self,
        raw_template_text: str,
        variables: Dict[str, str],
        student_tone: str = "ENCOURAGING"
    ) -> FeedbackResult:
        start_time = time.perf_counter()
        handlers = [self._edge_handler(raw_template_text, variables, student_tone)]

        if self.back_feedback_fn is not None:
            # El backend se alcanza por internet: sin conexión el nivel BACK no está disponible.
            handlers.append(self._remote_handler(
                InferenceTier.BACK, "BACK_SERVER", self.back_feedback_fn,
                lambda: self.is_online and self.is_back_reachable(), raw_template_text, variables, student_tone,
            ))

        cloud_fn = self.cloud_feedback_fn or self._legacy_cloud_stub
        handlers.append(self._remote_handler(
            InferenceTier.CLOUD, "CLOUD_FALLBACK", cloud_fn,
            lambda: self.is_online, raw_template_text, variables, student_tone,
            apply_guardrails=self.cloud_feedback_fn is not None,  # el stub heredado no genera texto libre
        ))

        try:
            result = self.router.execute(TaskComplexity.LIGHT, handlers)
            result.value.tier_trace = result.trace_as_dicts()
            return result.value
        except AllTiersFailedError as exc:
            # Plantilla estática determinista: continuidad pedagógica garantizada sin IA generativa.
            elapsed = int((time.perf_counter() - start_time) * 1000)
            return FeedbackResult(
                text=interpolate(raw_template_text, variables),
                source="STATIC_TEMPLATE_OFFLINE",
                latency_ms=max(1, elapsed),
                guardrails_passed=True,
                tier=None,
                tier_trace=[
                    {"tier": a.tier.value, "outcome": a.outcome.value, "detail": a.detail, "latency_ms": a.latency_ms}
                    for a in exc.trace
                ],
            )

    @staticmethod
    def _legacy_cloud_stub(raw_template_text: str, variables: Dict[str, str], tone: str) -> str:
        """Marcador de posición hasta integrar el CloudAPIClient real (RF-20a)."""
        return f"[Cloud Feedback]: {interpolate(raw_template_text, variables)}"
