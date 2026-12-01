"""
Estadísticos de la puerta de calibración (MODEL_SELECTION_PROTOCOL.md §6.4).

- ICC(2,1) de acuerdo absoluto (McGraw y Wong, 1996: ICC(A,1); Shrout y Fleiss, 1979: ICC(2,1)): modelo de dos
  vías con efectos aleatorios, acuerdo absoluto, evaluador único. El IC 95 % usa la aproximación de grados de
  libertad de McGraw y Wong, la misma que implementa ``psych::ICC`` de R.
- Cuantil de la distribución F por bisección sobre la beta incompleta regularizada, para no depender de scipy.
- Tasa de detección de errores sembrados.
"""

from __future__ import annotations

import math
from typing import Callable, Dict, Iterable, List, Optional, Sequence


def _betacf(a: float, b: float, x: float) -> float:
    """Fracción continua de la beta incompleta (Numerical Recipes, betacf)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (tiny if abs(d) < tiny else d)
    h = d
    for m in range(1, 1000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (tiny if abs(d) < tiny else d)
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (tiny if abs(d) < tiny else d)
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Beta incompleta regularizada I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1 - x) / b


def f_cdf(value: float, d1: float, d2: float) -> float:
    if value <= 0:
        return 0.0
    return betainc(d1 / 2, d2 / 2, d1 * value / (d1 * value + d2))


def f_ppf(probability: float, d1: float, d2: float) -> float:
    """Cuantil de F(d1, d2) por bisección; admite grados de libertad no enteros."""
    low, high = 0.0, 1.0
    while f_cdf(high, d1, d2) < probability:
        high *= 2
        if high > 1e12:
            raise ValueError("Cuantil F fuera de rango.")
    for _ in range(200):
        middle = (low + high) / 2
        if f_cdf(middle, d1, d2) < probability:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def icc_a1(ratings: Sequence[Sequence[float]], *, alpha: float = 0.05) -> Optional[Dict[str, float]]:
    """
    ICC(A,1) con su IC: ``ratings`` es una matriz ítems × evaluadores sin valores faltantes.

    Devuelve ``None`` con menos de dos ítems o dos evaluadores, o si no hay varianza.
    """
    n = len(ratings)
    if n < 2 or len(ratings[0]) < 2 or any(len(row) != len(ratings[0]) for row in ratings):
        return None
    k = len(ratings[0])
    grand = sum(sum(row) for row in ratings) / (n * k)
    row_means = [sum(row) / k for row in ratings]
    col_means = [sum(ratings[i][j] for i in range(n)) / n for j in range(k)]
    ss_rows = k * sum((mean - grand) ** 2 for mean in row_means)
    ss_cols = n * sum((mean - grand) ** 2 for mean in col_means)
    ss_total = sum((value - grand) ** 2 for row in ratings for value in row)
    ss_error = ss_total - ss_rows - ss_cols
    msr, msc = ss_rows / (n - 1), ss_cols / (k - 1)
    mse = ss_error / ((n - 1) * (k - 1))
    denominator = msr + (k - 1) * mse + k * (msc - mse) / n
    if denominator <= 0 or mse <= 0:
        return None
    icc = (msr - mse) / denominator

    fj = msc / mse
    vn = (k - 1) * (n - 1) * (k * icc * fj + n * (1 + (k - 1) * icc) - k * icc) ** 2
    vd = (n - 1) * k**2 * icc**2 * fj**2 + (n * (1 + (k - 1) * icc) - k * icc) ** 2
    v = vn / vd
    f_upper = f_ppf(1 - alpha / 2, n - 1, v)
    f_lower = f_ppf(1 - alpha / 2, v, n - 1)
    shared = k * msc + (k * n - k - n) * mse
    lower = n * (msr - f_upper * mse) / (f_upper * shared + n * msr)
    upper = n * (f_lower * msr - mse) / (shared + n * f_lower * msr)
    return {
        "icc": round(icc, 6),
        "ci95_low": round(lower, 6),
        "ci95_high": round(upper, 6),
        "n_items": n,
        "n_raters": k,
        "model": "two-way random effects, absolute agreement, single rater (ICC(A,1) / ICC(2,1))",
    }


def detection_rate(items: Iterable[Dict[str, object]], detected: Callable[[Dict[str, object]], bool]) -> Optional[Dict[str, float]]:
    """Proporción de ítems con error sembrado que el juez detecta según ``detected``."""
    seeded = [item for item in items if item.get("seeded_error")]
    if not seeded:
        return None
    hits = sum(1 for item in seeded if detected(item))
    return {"seeded": len(seeded), "detected": hits, "rate": round(hits / len(seeded), 6)}


def calibration_gate(icc: Optional[Dict[str, float]], *, threshold: float = 0.50) -> Optional[bool]:
    """SM-D6: pasa si el límite inferior del IC 95 % del ICC juez–humanos es ≥ 0,50."""
    if icc is None:
        return None
    return icc["ci95_low"] >= threshold


def complete_rows(columns: Sequence[Dict[str, Optional[float]]]) -> List[List[float]]:
    """Matriz ítems × evaluadores con los ítems que todos puntuaron (las claves son ``item_id``)."""
    shared = set(columns[0])
    for column in columns[1:]:
        shared &= set(column)
    rows = []
    for item in sorted(shared):
        values = [column[item] for column in columns]
        if all(value is not None for value in values):
            rows.append([float(value) for value in values])
    return rows
