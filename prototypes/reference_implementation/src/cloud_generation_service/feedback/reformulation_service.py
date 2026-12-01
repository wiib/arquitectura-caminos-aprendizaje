"""
Reformulación de la plantilla en el servidor (regla 7 de la enmienda de ADR-017; PLAN-reformulacion-servidor.md).

La app la pide sola cuando el modelo local no está disponible o su reformulación no se acepta. Es una tarea `LIGHT`
(ADR-005): en el servidor no hay nivel EDGE, así que el enrutador la resuelve en BACK -> NUBE. Cada nivel pasa por
los mismos guardrails que el modelo local; un texto rechazado se trata como fallo del nivel y escala (RNF-16).
"""

import time
from typing import Any, Callable, Dict, Optional

from src.shared.models import FeedbackReformulationRequest, FeedbackReformulationResponse, InferenceTier
from src.shared.tiering import AllTiersFailedError, TaskComplexity, TierHandler, TierRouter

from ..config import settings
from ..llm.client_factory import build_text_client
from ..llm.model_catalog import ModelCatalog
from ..llm.openai_compatible_client import UnavailableTextClient
from . import reformulation_guardrails
from .correction_service import _SOURCES, _Candidate, _usage, tier_trace
from .reformulation_prompt import (
    PROMPT_ID_FEEDBACK_REFORMULATION,
    PROMPT_VERSION_FEEDBACK_REFORMULATION,
    build_reformulation_messages,
)

# La misma temperatura que la reformulación local (TemplateReformulationRequest.TEMPERATURE).
REFORMULATION_TEMPERATURE = 0.2


class ReformulationUnavailableError(Exception):
    """Ningún nivel produjo una reformulación válida o no hay niveles configurados; lleva la traza."""

    def __init__(self, trace):
        self.trace = trace
        super().__init__("Ningún nivel produjo una reformulación válida.")


class FeedbackReformulationService:
    def __init__(
        self,
        router: Optional[TierRouter] = None,
        catalog: Optional[ModelCatalog] = None,
        back_client_factory: Optional[Callable[[], Any]] = None,
        cloud_client_factory: Optional[Callable[[], Any]] = None,
        timeout_seconds: float = settings.reformulation_timeout_seconds,
        max_tokens: Optional[int] = settings.max_tokens_for("feedback"),
    ):
        self.router = router or TierRouter()
        self._catalog = catalog
        self._timeout = timeout_seconds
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
        return build_text_client(
            descriptor,
            temperature=REFORMULATION_TEMPERATURE,
            max_tokens=self._max_tokens,
            timeout_seconds=self._timeout,
        )

    def _default_back(self) -> Any:
        descriptor = self.catalog.back_descriptor()
        return UnavailableTextClient() if descriptor is None else self._build(descriptor)

    def _default_cloud(self) -> Any:
        return self._build(self.catalog.resolve_cloud(None))

    # ------------------------------------------------------------------ reformulación
    def _runner(self, client: Any, request: FeedbackReformulationRequest) -> Callable[[], _Candidate]:
        def run() -> _Candidate:
            payload, metrics = client.invoke_structured_generation(build_reformulation_messages(request))
            message = payload.get("mensaje") if isinstance(payload, dict) else None
            if not isinstance(message, str) or not message.strip():
                return _Candidate("", False, "Respuesta sin el campo «mensaje»", metrics)
            check = reformulation_guardrails.validate(
                message,
                rule=request.rule,
                interpolated_template=request.teacher_message,
                forbidden_answer=None if request.is_correct else request.correct_answer,
                incorrect_attempt=not request.is_correct,
            )
            reason = check.reason if check.rule is None else f"{check.rule}: {check.reason}"
            return _Candidate(reformulation_guardrails.clean(message), check.passed, reason, metrics)

        return run

    def reformulate(self, request: FeedbackReformulationRequest) -> FeedbackReformulationResponse:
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
            result = self.router.execute(TaskComplexity.LIGHT, handlers)
        except AllTiersFailedError as exc:
            raise ReformulationUnavailableError(tier_trace(exc.trace, rejections)) from exc

        candidate: _Candidate = result.value
        return FeedbackReformulationResponse(
            text=candidate.text,
            tier=result.tier,
            source=_SOURCES[result.tier],
            prompt_id=PROMPT_ID_FEEDBACK_REFORMULATION,
            prompt_version=PROMPT_VERSION_FEEDBACK_REFORMULATION,
            latency_ms=int((time.perf_counter() - start) * 1000),
            tier_trace=tier_trace(result.trace, rejections),
            usage=_usage(candidate.metrics),
        )
