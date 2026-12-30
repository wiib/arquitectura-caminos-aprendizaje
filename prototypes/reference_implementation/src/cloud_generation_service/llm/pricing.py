"""
Costo estimado por llamada con las tarifas del descriptor (R7 de MODEL_SELECTION_PROTOCOL.md, §7.1).

- La entrada servida desde caché se cobra a su tarifa propia; sin tarifa de caché declarada se cobra como
  entrada normal (comportamiento anterior).
- Un proveedor con franja horaria (DeepSeek) cobra la tarifa de punta dentro de sus ventanas y la multiplica en
  valle. La franja se decide con la hora UTC de inicio de la solicitud, porque el proveedor no documenta si cuenta
  el inicio o el fin. Los feriados chinos, que el proveedor cobra como valle, no se modelan: en esos días la
  estimación queda por encima de la factura.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional, Tuple

PEAK = "peak"
OFF_PEAK = "off_peak"


@dataclass(frozen=True)
class OffPeakSchedule:
    """Ventanas de punta en horas UTC ``[inicio, fin)`` y multiplicador de la tarifa fuera de ellas."""

    peak_windows_utc: Tuple[Tuple[int, int], ...]
    off_peak_multiplier: float
    weekdays_only: bool = True


def price_period(schedule: Optional[OffPeakSchedule], at: datetime) -> Optional[str]:
    """``peak`` u ``off_peak`` según la hora UTC; ``None`` si el proveedor tiene una sola tarifa."""
    if schedule is None:
        return None
    if schedule.weekdays_only and at.weekday() >= 5:
        return OFF_PEAK
    in_window = any(start <= at.hour < end for start, end in schedule.peak_windows_utc)
    return PEAK if in_window else OFF_PEAK


def pricing_config(descriptor: Any) -> Dict[str, Any]:
    """Tarifas de caché y franja horaria del descriptor, para el manifiesto de cada corrida."""
    schedule = descriptor.off_peak
    return {
        "cached_input_cost_per_million_usd": descriptor.cached_input_cost_per_million_usd,
        "off_peak": None
        if schedule is None
        else {
            "peak_windows_utc": [list(window) for window in schedule.peak_windows_utc],
            "off_peak_multiplier": schedule.off_peak_multiplier,
            "weekdays_only": schedule.weekdays_only,
            "period_decided_by": "hora UTC de inicio de la solicitud",
        },
    }


def estimate_cost_usd(
    descriptor: Any, *, prompt_tokens: int, cache_hit_tokens: int, completion_tokens: int, at: datetime
) -> Tuple[float, Optional[str]]:
    """Costo de una llamada en USD (6 decimales) y la franja de precio aplicada."""
    hit = min(max(cache_hit_tokens, 0), prompt_tokens)
    cached_price = descriptor.cached_input_cost_per_million_usd
    if cached_price is None:
        cached_price = descriptor.input_cost_per_million_usd
    cost = (
        (prompt_tokens - hit) * descriptor.input_cost_per_million_usd
        + hit * cached_price
        + completion_tokens * descriptor.output_cost_per_million_usd
    ) / 1_000_000
    period = price_period(descriptor.off_peak, at)
    if period == OFF_PEAK:
        cost *= descriptor.off_peak.off_peak_multiplier
    return round(cost, 6), period
