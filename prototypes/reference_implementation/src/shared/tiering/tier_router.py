"""
Enrutador jerárquico de ejecución: intenta siempre primero el nivel más cercano al usuario
y más barato (EDGE), luego el backend propio del sistema (BACK) y, como último recurso, la nube (CLOUD).
Es agnóstico del dominio: se usa tanto para retroalimentación (móvil) como para generación (servidor).
"""

from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Callable, Dict, Generic, List, Optional, Sequence, TypeVar
import logging
import time

from ..models.governance_models import InferenceTier

logger = logging.getLogger(__name__)

T = TypeVar("T")

# Orden de prioridad inmutable de la jerarquía (ADR-005).
TIER_ORDER: Sequence[InferenceTier] = (InferenceTier.EDGE, InferenceTier.BACK, InferenceTier.CLOUD)


class TaskComplexity(IntEnum):
    LIGHT = 1   # Reformulación de plantillas, mensajes cortos
    MEDIUM = 2  # Artefactos individuales, guiones de video
    HEAVY = 3   # Caminos de aprendizaje (DAG) completos


@dataclass(frozen=True)
class TierPolicy:
    """Complejidad máxima que cada nivel está autorizado a asumir."""
    max_complexity: Dict[InferenceTier, TaskComplexity] = field(default_factory=lambda: {
        InferenceTier.EDGE: TaskComplexity.LIGHT,
        InferenceTier.BACK: TaskComplexity.HEAVY,
        InferenceTier.CLOUD: TaskComplexity.HEAVY,
    })

    def allows(self, tier: InferenceTier, complexity: TaskComplexity) -> bool:
        return complexity <= self.max_complexity.get(tier, TaskComplexity.LIGHT)


class TierOutcome(str, Enum):
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    SKIPPED_INELIGIBLE = "SKIPPED_INELIGIBLE"    # La política no permite esta complejidad en este nivel
    SKIPPED_UNAVAILABLE = "SKIPPED_UNAVAILABLE"  # Nivel no configurado / sin hardware / sin red


@dataclass
class TierHandler(Generic[T]):
    tier: InferenceTier
    run: Callable[[], T]
    is_available: Callable[[], bool] = lambda: True
    # Validador opcional: un resultado rechazado se trata como fallo y escala al siguiente nivel.
    accept: Callable[[T], bool] = lambda _result: True


@dataclass
class TierAttempt:
    tier: InferenceTier
    outcome: TierOutcome
    detail: str = ""
    latency_ms: int = 0


@dataclass
class TierResult(Generic[T]):
    value: T
    tier: InferenceTier
    trace: List[TierAttempt]

    def trace_as_dicts(self) -> List[Dict[str, object]]:
        return [
            {"tier": a.tier.value, "outcome": a.outcome.value, "detail": a.detail, "latency_ms": a.latency_ms}
            for a in self.trace
        ]


class AllTiersFailedError(Exception):
    def __init__(self, trace: List[TierAttempt]):
        self.trace = trace
        summary = "; ".join(f"{a.tier.value}={a.outcome.value}({a.detail})" for a in trace)
        super().__init__(f"Ningún nivel de la jerarquía pudo resolver la tarea: {summary}")


class TierRouter:
    def __init__(self, policy: Optional[TierPolicy] = None):
        self.policy = policy or TierPolicy()

    def execute(self, complexity: TaskComplexity, handlers: Sequence[TierHandler[T]]) -> TierResult[T]:
        """
        Recorre los manejadores en el orden Edge -> Back -> Nube (sin importar el orden recibido)
        y retorna el primer resultado aceptado junto con la traza completa de decisiones.
        """
        by_tier = {h.tier: h for h in handlers}
        trace: List[TierAttempt] = []

        for tier in TIER_ORDER:
            handler = by_tier.get(tier)
            if handler is None:
                continue
            if not self.policy.allows(tier, complexity):
                trace.append(TierAttempt(tier, TierOutcome.SKIPPED_INELIGIBLE, f"complejidad {complexity.name}"))
                continue
            try:
                available = handler.is_available()
            except Exception as exc:  # una sonda defectuosa nunca debe tumbar la jerarquía
                available, _ = False, exc
            if not available:
                trace.append(TierAttempt(tier, TierOutcome.SKIPPED_UNAVAILABLE))
                continue

            start = time.perf_counter()
            try:
                value = handler.run()
                latency = int((time.perf_counter() - start) * 1000)
                if handler.accept(value):
                    trace.append(TierAttempt(tier, TierOutcome.SUCCEEDED, latency_ms=latency))
                    return TierResult(value=value, tier=tier, trace=trace)
                trace.append(TierAttempt(tier, TierOutcome.FAILED, "resultado rechazado", latency))
            except Exception as exc:
                latency = int((time.perf_counter() - start) * 1000)
                logger.warning("Nivel %s falló (%s). Escalando al siguiente.", tier.value, exc)
                trace.append(TierAttempt(tier, TierOutcome.FAILED, type(exc).__name__, latency))

        raise AllTiersFailedError(trace)
