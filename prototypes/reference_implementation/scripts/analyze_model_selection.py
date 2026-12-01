#!/usr/bin/env python3
"""
Análisis de la selección de modelos en la nube (MODEL_SELECTION_PROTOCOL.md §3–§5, prerrequisito R2).

Lee los ``results.json`` del runner (``<objetivo>/run_<n>/<modelo>/results.json``) y calcula:

1. **descriptivo por modelo:** caminos, validez de primera pasada (SM-P1) y final (SM-P2), puerta SM-G1
   (validez final ≥ 0,95) y medianas de costo (SM-P3), latencia (SM-P4), tokens y volumen;
2. **por objetivo:** proporción de las repeticiones en las métricas binarias y mediana en las continuas;
3. **comparaciones pareadas contra la línea base:** diferencia por objetivo, mediana de las diferencias
   (media en las proporciones) e IC 95 % por bootstrap de objetivos con semilla fija (10 000 remuestreos);
4. **prueba de Friedman** por objetivo entre todos los modelos (análisis secundario).

Las métricas se reportan en sus unidades, sin normalización mín-máx (§4.5). Un camino fallido cuenta como
fallo de validez y no aporta valores continuos, porque su costo y su latencia están incompletos. La
calidad semántica (SM-P5), la corrección (SM-P6) y las puertas SM-G2/SM-G3 dependen del juez (R3) y no se
calculan aquí. El análisis no elige el modelo: la decisión se registra en un ADR (§5).

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/analyze_model_selection.py \
        --input-dir ../../data/results/model_selection_<fecha> --baseline deepseek:deepseek-flash \
        --output ../../data/results/model_selection_<fecha>_analysis.json
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

BINARY_METRICS = ("path_first_pass", "path_valid")
CONTINUOUS_METRICS = (
    "cost_usd",
    "wall_ms",
    "tokens",
    "reasoning_tokens",
    "skeleton_wall_ms",
    "slowest_node_ms",
    "words",
    "artifact_count",
    "cost_per_1k_words",
    "cost_per_artifact",
    "cache_hit_rate",
)
GATE_FINAL_VALIDITY = 0.95  # SM-G1
CONFIRMATORY_MIN_OBJECTIVES = 10
DEFAULT_SEED = 20261025
DEFAULT_ITERATIONS = 10000


# ------------------------------------------------------------------ lectura
def _truncated_attempts(failed_attempts: Optional[Sequence[Dict[str, Any]]]) -> int:
    return sum(1 for attempt in failed_attempts or [] if attempt.get("truncated"))


def truncated_calls(results: Dict[str, Any]) -> int:
    """
    Respuestas cortadas por la cota de salida en un camino (SM-D3): esqueleto y nodos.

    Usa el total del bucle cuando la fase terminó y los intentos fallidos registrados cuando el esqueleto
    agotó sus reintentos. Un nodo que agotó los reintentos sin métricas no aporta: el conteo es un mínimo.
    """
    skeleton = results.get("skeleton") or {}
    metrics = skeleton.get("metrics")
    count = (metrics.get("truncated_calls") or 0) if metrics else _truncated_attempts(skeleton.get("failed_attempts"))
    materialization = (results.get("skeleton_first") or {}).get("materialization") or {}
    for node in materialization.get("per_node") or []:
        node_metrics = node.get("metrics") or {}
        count += node_metrics.get("truncated_calls") or _truncated_attempts(node_metrics.get("failed_attempts"))
    return int(count)


def path_metrics(results: Dict[str, Any]) -> Dict[str, Any]:
    """Métricas de un camino a partir de su ``results.json``."""
    config = results.get("config") or {}
    valid = bool((results.get("skeleton_first") or {}).get("ok"))
    comparison = results.get("comparison") or {}
    summary = (comparison.get("skeleton_first") or {}) if comparison.get("available") else {}
    record: Dict[str, Any] = {
        "model": config.get("model"),
        "objective_id": config.get("objective_id"),
        "run_index": config.get("run_index"),
        "cache_state": config.get("cache_state"),
        "path_valid": valid,
        "path_first_pass": bool(valid and summary.get("path_first_pass")),
        "truncated_calls": truncated_calls(results),
    }
    for metric in CONTINUOUS_METRICS:
        record[metric] = None
    if valid and summary:
        for metric in CONTINUOUS_METRICS:
            if metric in summary:
                record[metric] = summary[metric]
        hits, misses = summary.get("cache_hit_tokens") or 0, summary.get("cache_miss_tokens") or 0
        record["cache_hit_rate"] = round(hits / (hits + misses), 6) if hits + misses else None
    return record


def load_paths(paths: Iterable[Path]) -> List[Dict[str, Any]]:
    records = []
    for path in paths:
        record = path_metrics(json.loads(Path(path).read_text(encoding="utf-8")))
        record["path"] = str(path)
        records.append(record)
    return records


# ------------------------------------------------------------------ estadística
def _median(values: Sequence[float]) -> float:
    return float(statistics.median(values))


def _mean(values: Sequence[float]) -> float:
    return float(statistics.fmean(values))


def bootstrap_ci(
    values: Sequence[float],
    statistic: Callable[[Sequence[float]], float],
    *,
    iterations: int = DEFAULT_ITERATIONS,
    seed: int = DEFAULT_SEED,
) -> Tuple[Optional[float], Optional[float]]:
    """IC 95 % percentil del estadístico, remuestreando la lista (un valor por objetivo)."""
    if not values:
        return None, None
    rng = random.Random(seed)
    n = len(values)
    draws = sorted(statistic([values[rng.randrange(n)] for _ in range(n)]) for _ in range(iterations))
    return round(draws[int(0.025 * iterations)], 6), round(draws[int(0.975 * iterations) - 1], 6)


def _regularized_upper_gamma(a: float, x: float) -> float:
    """Q(a, x) por serie (x < a + 1) o fracción continua de Lentz (Numerical Recipes, gammq)."""
    if x <= 0:
        return 1.0
    if x < a + 1:
        term = total = 1.0 / a
        denominator = a
        for _ in range(1000):
            denominator += 1
            term *= x / denominator
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        return 1.0 - total * math.exp(-x + a * math.log(x) - math.lgamma(a))
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_sf(statistic: float, df: int) -> float:
    """P(χ² ≥ statistic) con ``df`` grados de libertad."""
    return _regularized_upper_gamma(df / 2, statistic / 2)


def _average_ranks(values: Sequence[float]) -> List[float]:
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    position = 0
    while position < len(order):
        end = position
        while end + 1 < len(order) and values[order[end + 1]] == values[order[position]]:
            end += 1
        rank = (position + end) / 2 + 1
        for index in order[position : end + 1]:
            ranks[index] = rank
        position = end + 1
    return ranks


def friedman_test(blocks: Sequence[Sequence[float]]) -> Optional[Dict[str, Any]]:
    """
    Prueba de Friedman con corrección por empates: un bloque por objetivo, una columna por modelo.

    Devuelve ``None`` con menos de dos bloques o dos modelos.
    """
    if len(blocks) < 2 or len(blocks[0]) < 2:
        return None
    n, k = len(blocks), len(blocks[0])
    rank_sums = [0.0] * k
    ties = 0.0
    for block in blocks:
        ranks = _average_ranks(block)
        for column, rank in enumerate(ranks):
            rank_sums[column] += rank
        for rank in set(ranks):
            t = ranks.count(rank)
            ties += t**3 - t
    statistic = 12 / (n * k * (k + 1)) * sum(total**2 for total in rank_sums) - 3 * n * (k + 1)
    correction = 1 - ties / (n * (k**3 - k))
    if correction <= 0:
        return {"n_blocks": n, "k": k, "statistic": None, "df": k - 1, "p_value": None, "rank_sums": rank_sums}
    statistic /= correction
    return {
        "n_blocks": n,
        "k": k,
        "statistic": round(statistic, 6),
        "df": k - 1,
        "p_value": round(chi2_sf(statistic, k - 1), 6),
        "rank_sums": rank_sums,
    }


# ------------------------------------------------------------------ agregación
def per_objective(records: Sequence[Dict[str, Any]], metric: str) -> Dict[str, Dict[str, float]]:
    """``{modelo: {objetivo: valor}}``: proporción de repeticiones (binarias) o mediana (continuas)."""
    grouped: Dict[str, Dict[str, List[float]]] = {}
    for record in records:
        value = record.get(metric)
        if value is None:
            continue
        grouped.setdefault(record["model"], {}).setdefault(record["objective_id"], []).append(float(value))
    aggregate = _mean if metric in BINARY_METRICS else _median
    return {
        model: {objective: aggregate(values) for objective, values in objectives.items()}
        for model, objectives in grouped.items()
    }


def paired_against_baseline(
    records: Sequence[Dict[str, Any]],
    metric: str,
    model: str,
    baseline: str,
    *,
    iterations: int = DEFAULT_ITERATIONS,
    seed: int = DEFAULT_SEED,
) -> Dict[str, Any]:
    """Diferencia ``modelo − línea base`` por objetivo y su IC 95 % por bootstrap de objetivos."""
    table = per_objective(records, metric)
    candidate, reference = table.get(model, {}), table.get(baseline, {})
    deltas = {
        objective: round(candidate[objective] - reference[objective], 6)
        for objective in sorted(set(candidate) & set(reference))
    }
    if not deltas:
        return {"available": False, "objective_count": 0}
    statistic = _mean if metric in BINARY_METRICS else _median
    values = list(deltas.values())
    low, high = bootstrap_ci(values, statistic, iterations=iterations, seed=seed)
    return {
        "available": True,
        "statistic": "mean" if metric in BINARY_METRICS else "median",
        "objective_count": len(deltas),
        "estimate": round(statistic(values), 6),
        "ci95_low": low,
        "ci95_high": high,
        "ci_excludes_zero": low is not None and high is not None and (low > 0 or high < 0),
        "deltas_by_objective": deltas,
    }


def describe_models(records: Sequence[Dict[str, Any]], models: Sequence[str]) -> Dict[str, Any]:
    description: Dict[str, Any] = {}
    for model in models:
        own = [record for record in records if record["model"] == model]
        valid = sum(record["path_valid"] for record in own)
        first = sum(record["path_first_pass"] for record in own)
        entry: Dict[str, Any] = {
            "paths": len(own),
            "path_valid": valid,
            "path_first_pass": first,
            "path_valid_rate": round(valid / len(own), 6) if own else None,
            "path_first_pass_rate": round(first / len(own), 6) if own else None,
            "gate_sm_g1": (valid / len(own) >= GATE_FINAL_VALIDITY) if own else None,
            # SM-D3: si una respuesta se cortó, la cota condicionó al modelo; se reporta aparte.
            "truncated_calls": sum(record.get("truncated_calls", 0) for record in own),
            "paths_with_truncation": sum(1 for record in own if record.get("truncated_calls")),
            "medians": {},
        }
        for metric in CONTINUOUS_METRICS:
            values = [float(record[metric]) for record in own if record.get(metric) is not None]
            entry["medians"][metric] = round(_median(values), 6) if values else None
        description[model] = entry
    return description


def summarize(
    records: Sequence[Dict[str, Any]],
    *,
    baseline: Optional[str] = None,
    iterations: int = DEFAULT_ITERATIONS,
    seed: int = DEFAULT_SEED,
) -> Dict[str, Any]:
    models = sorted({record["model"] for record in records})
    baseline = baseline or (models[0] if models else None)
    if baseline not in models:
        raise ValueError(f"La línea base {baseline} no aparece en los resultados.")
    objectives = sorted({record["objective_id"] for record in records})
    summary: Dict[str, Any] = {
        "path_count": len(records),
        "models": models,
        "baseline": baseline,
        "objective_count": len(objectives),
        "confirmatory_ready": len(objectives) >= CONFIRMATORY_MIN_OBJECTIVES,
        "seed": seed,
        "iterations": iterations,
        "descriptive": describe_models(records, models),
        "paired_vs_baseline": {},
        "friedman": {},
        "pending": "SM-P5, SM-P6, SM-G2 y SM-G3 dependen del juez calibrado (R3, R4).",
    }
    for model in models:
        if model == baseline:
            continue
        summary["paired_vs_baseline"][model] = {
            metric: paired_against_baseline(
                records, metric, model, baseline, iterations=iterations, seed=seed
            )
            for metric in BINARY_METRICS + CONTINUOUS_METRICS
        }
    for metric in CONTINUOUS_METRICS:
        table = per_objective(records, metric)
        complete = [
            objective for objective in objectives if all(objective in table.get(model, {}) for model in models)
        ]
        blocks = [[table[model][objective] for model in models] for objective in complete]
        summary["friedman"][metric] = friedman_test(blocks)
    return summary


def render_markdown(summary: Dict[str, Any]) -> str:
    lines = [
        "# Selección de modelos: análisis descriptivo y pareado",
        "",
        f"- Caminos: {summary['path_count']}; objetivos: {summary['objective_count']}; "
        f"línea base: `{summary['baseline']}`",
        f"- ¿Listo para inferencia (≥ {CONFIRMATORY_MIN_OBJECTIVES} objetivos)?: "
        f"{'sí' if summary['confirmatory_ready'] else 'no'}",
        "",
        "| Modelo | Caminos | Validez final | Primera pasada | SM-G1 | Respuestas cortadas | Costo mediano (USD) | Latencia mediana (ms) |",
        "| :--- | ---: | ---: | ---: | :--- | ---: | ---: | ---: |",
    ]
    for model, data in summary["descriptive"].items():
        gate = "pasa" if data["gate_sm_g1"] else "no pasa"
        lines.append(
            f"| `{model}` | {data['paths']} | {data['path_valid']}/{data['paths']} | "
            f"{data['path_first_pass']}/{data['paths']} | {gate} | {data['truncated_calls']} | "
            f"{data['medians']['cost_usd']} | "
            f"{data['medians']['wall_ms']} |"
        )
    for model, metrics in summary["paired_vs_baseline"].items():
        lines += [
            "",
            f"## `{model}` − `{summary['baseline']}`",
            "",
            "| Métrica | Estadístico | n objetivos | Estimación | IC 95 % | ¿Excluye 0? |",
            "| :--- | :--- | ---: | ---: | :--- | :--- |",
        ]
        for metric, data in metrics.items():
            if not data.get("available"):
                lines.append(f"| `{metric}` | — | 0 | — | — | — |")
                continue
            excludes = "sí" if data["ci_excludes_zero"] else "no (no concluyente)"
            lines.append(
                f"| `{metric}` | {data['statistic']} | {data['objective_count']} | {data['estimate']} | "
                f"[{data['ci95_low']}, {data['ci95_high']}] | {excludes} |"
            )
    lines += ["", f"> {summary['pending']}"]
    if not summary["confirmatory_ready"]:
        lines.append("> Resultado descriptivo: con menos de 10 objetivos no se usa para la regla de decisión.")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input-dir", type=Path, required=True, help="Directorio de la corrida del runner.")
    parser.add_argument("--baseline", default=None, help="ID del modelo de referencia.")
    parser.add_argument("--output", type=Path, default=None, help="Archivo JSON de salida (opcional).")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--iterations", type=int, default=DEFAULT_ITERATIONS)
    args = parser.parse_args()

    paths = sorted(args.input_dir.glob("**/results.json"))
    if not paths:
        parser.error(f"No hay results.json bajo {args.input_dir}.")
    summary = summarize(load_paths(paths), baseline=args.baseline, iterations=args.iterations, seed=args.seed)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(render_markdown(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
