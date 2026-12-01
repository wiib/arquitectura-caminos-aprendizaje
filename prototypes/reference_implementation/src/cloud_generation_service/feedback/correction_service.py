"""
Corrección de la resolución del estudiante por el modelo del servidor (ADR-020).

La tarea es `MEDIUM`: por la política de ADR-005 el nivel EDGE no la asume y el enrutador la resuelve en
BACK -> NUBE. Cada nivel pasa por los mismos guardrails; un texto rechazado se trata como fallo del nivel y escala.

Sin límite de tiempo propio (RS-D10, autor, 2026-11-26): el estudiante pidió la ayuda y la espera; rigen la espera y
los reintentos por defecto del cliente del proveedor.
"""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional
import time

from src.shared.models import (
    CorrectionUsage,
    FeedbackCorrectionRequest,
    FeedbackCorrectionResponse,
    InferenceTier,
    TierTraceEntry,
)
from src.shared.tiering import AllTiersFailedError, TaskComplexity, TierHandler, TierRouter

from ..config import settings
from ..llm.client_factory import build_text_client
from ..llm.model_catalog import ModelCatalog
from ..llm.openai_compatible_client import UnavailableTextClient
from . import correction_guardrails
from .correction_prompt import (
    PROMPT_ID_FEEDBACK_CORRECTION,
    PROMPT_VERSION_FEEDBACK_CORRECTION,
    build_correction_messages,
    may_reveal_answer,
)

CORRECTION_TEMPERATURE = 0.2

_SOURCES = {InferenceTier.BACK: "BACK_SERVER", InferenceTier.CLOUD: "CLOUD_FALLBACK"}


class CorrectionUnavailableError(Exception):
    """Ningún nivel produjo una corrección válida o no hay niveles configurados; lleva la traza."""

    def __init__(self, trace: List[TierTraceEntry]):
        self.trace = trace
        super().__init__("Ningún nivel produjo una corrección válida.")


@dataclass
class _Candidate:
    text: str
    passed: bool
    reason: str
    metrics: Dict[str, Any] = field(default_factory=dict)


def _usage(metrics: Dict[str, Any]) -> CorrectionUsage:
    return CorrectionUsage(
        provider=str(metrics.get("provider", "")),
        model=str(metrics.get("model", "")),
        generation_time_ms=int(metrics.get("generation_time_ms", 0) or 0),
        prompt_tokens=int(metrics.get("prompt_tokens", 0) or 0),
        completion_tokens=int(metrics.get("completion_tokens", 0) or 0),
        estimated_cost_usd=metrics.get("estimated_cost_usd"),
    )


class FeedbackCorrectionService:
    def __init__(
        self,
        router: Optional[TierRouter] = None,
        catalog: Optional[ModelCatalog] = None,
        back_client_factory: Optional[Callable[[], Any]] = None,
        cloud_client_factory: Optional[Callable[[], Any]] = None,
        max_tokens: Optional[int] = settings.max_tokens_for("feedback"),
    ):
        self.router = router or TierRouter()
        self._catalog = catalog
        self._max_tokens = max_tokens
        self._back_factory = back_client_factory or self._default_back
        self._cloud_factory = cloud_client_factory or self._default_cloud

    # ------------------------------------------------------------------ clientes por defecto (catálogo)
    @property
    def catalog(self) -> ModelCatalog:
        if self._catalog is None:
            self._catalog = ModelCatalog.from_settings(settings)
        return self._catalog

    def _build(self, descriptor) -> Any:
        return build_text_client(descriptor, temperature=CORRECTION_TEMPERATURE, max_tokens=self._max_tokens)

    def _default_back(self) -> Any:
        descriptor = self.catalog.back_descriptor()
        return UnavailableTextClient() if descriptor is None else self._build(descriptor)

    def _default_cloud(self) -> Any:
        return self._build(self.catalog.resolve_cloud(None))

    # ------------------------------------------------------------------ corrección
    def _runner(self, client: Any, request: FeedbackCorrectionRequest) -> Callable[[], _Candidate]:
        def run() -> _Candidate:
            payload, metrics = client.invoke_structured_generation(build_correction_messages(request))
            message = payload.get("mensaje") if isinstance(payload, dict) else None
            if not isinstance(message, str) or not message.strip():
                return _Candidate("", False, "Respuesta sin el campo «mensaje»", metrics)
            check = correction_guardrails.validate(
                message,
                is_correct=request.is_correct,
                may_reveal_answer=may_reveal_answer(request),
                correct_answer=request.correct_answer,
                teacher_message=request.teacher_message,
                student_work=request.student_work,
            )
            reason = check.reason if check.rule is None else f"{check.rule}: {check.reason}"
            return _Candidate(correction_guardrails.clean(message), check.passed, reason, metrics)

        return run

    def correct(self, request: FeedbackCorrectionRequest) -> FeedbackCorrectionResponse:
        start = time.perf_counter()
        rejections: Dict[InferenceTier, str] = {}
        handlers = []
        for tier, factory in ((InferenceTier.BACK, self._back_factory), (InferenceTier.CLOUD, self._cloud_factory)):
            client = factory()
            run = self._runner(client, request)

            def accept(candidate: _Candidate, tier=tier) -> bool:
                if not candidate.passed:
                    rejections[tier] = candidate.reason
                return candidate.passed

            handlers.append(TierHandler(tier=tier, run=run, is_available=client.is_configured, accept=accept))

        try:
            result = self.router.execute(TaskComplexity.MEDIUM, handlers)
        except AllTiersFailedError as exc:
            raise CorrectionUnavailableError(tier_trace(exc.trace, rejections)) from exc

        candidate: _Candidate = result.value
        return FeedbackCorrectionResponse(
            text=candidate.text,
            tier=result.tier,
            source=_SOURCES[result.tier],
            prompt_id=PROMPT_ID_FEEDBACK_CORRECTION,
            prompt_version=PROMPT_VERSION_FEEDBACK_CORRECTION,
            latency_ms=int((time.perf_counter() - start) * 1000),
            tier_trace=tier_trace(result.trace, rejections),
            usage=_usage(candidate.metrics),
        )


def tier_trace(attempts, rejections: Dict[InferenceTier, str]) -> List[TierTraceEntry]:
    """Traza del enrutador con el motivo del rechazo de los guardrails en lugar de «resultado rechazado»."""
    return [
        TierTraceEntry(
            tier=a.tier,
            outcome=a.outcome.value,
            detail=rejections.get(a.tier, a.detail) if a.detail == "resultado rechazado" else a.detail,
            latency_ms=a.latency_ms,
        )
        for a in attempts
    ]
