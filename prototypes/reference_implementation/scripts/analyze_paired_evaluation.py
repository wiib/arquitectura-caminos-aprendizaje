#!/usr/bin/env python3
"""
Análisis pareado de la evaluación esqueleto-primero vs one-shot.

Lee los ``results.json`` del arnés manual (uno por corrida), empareja ambos brazos dentro de
cada objetivo, calcula diferencias por objetivo y un intervalo bootstrap por conglomerados
(remuestreo de objetivos). No inventa datos: si hay pocos objetivos, marca el resultado como
no listo para inferencia.

Uso:

    ../../.venv/bin/python scripts/analyze_paired_evaluation.py \
        --input-dir ../../data/results/skeleton_first_manual_2026-10-20_run3 \
        --output ../../data/results/paired_analysis.json

Lectura de la adenda B del protocolo de evaluación (§12), opcional: ``--run-dir`` selecciona los pares desde el
manifiesto del runner (con los reintentos de la política del 2026-10-22) y ``--addendum-b`` añade el costo por camino
sin descuento por caché, el intervalo al 97,5 % y el veredicto de ``HB1`` y ``HB2``:

    ../../.venv/bin/python scripts/analyze_paired_evaluation.py \
        --run-dir ../../data/results/ab_luna_confirmatoria_<fecha> --addendum-b \
        --selection-output ../../data/results/ab_luna_confirmatoria_<fecha>_paired_selection.json \
        --output ../../data/results/ab_luna_confirmatoria_<fecha>_paired_analysis.json

Sin esas opciones, la salida es la misma que antes de la adenda B.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from manual_skeleton_first_eval import path_first_pass as _skeleton_first_path_first_pass  # noqa: E402

CONTINUOUS_METRICS = (
    "tokens",
    "cost_usd",
    "generation_ms",
    "wall_ms",
    "cost_per_1k_words",
    "cost_per_artifact",
)
BINARY_METRICS = ("path_first_pass",)
# Costo por camino sin descuento por caché (adenda B, §12.2): todos los tokens de entrada al precio de entrada del
# catálogo. No entra en CONTINUOUS_METRICS para que la salida predeterminada no cambie; se pide con
# ``extra_metrics`` o con la lectura de la adenda B.
NO_CACHE_COST_METRIC = "cost_usd_no_cache"
# Volumen por camino (adenda C, §13.2): palabras y artefactos. Fuera de la salida predeterminada; se piden con
# ``--volume-metrics`` (descriptivos, IC 95 %).
VOLUME_METRICS = ("words", "artifact_count")
DEFAULT_CI_LEVEL = 0.95
ADDENDUM_B_CI_LEVEL = 0.975
# Hipótesis confirmatorias de la adenda B (§12.1): métrica y dirección prevista de la diferencia
# esqueleto-primero − one-shot (+1: mayor; −1: menor).
ADDENDUM_B_HYPOTHESES = {
    "HB1": {"metric": "path_first_pass", "direction": 1},
    "HB2": {"metric": NO_CACHE_COST_METRIC, "direction": -1},
}
VERDICT_CONFIRMED = "confirmada"
VERDICT_NOT_CONFIRMED = "no confirmada"
VERDICT_CONTRARY = "no confirmada, contraria a la prevista"
VERDICT_INCONCLUSIVE = "no concluyente"
# Política de reintentos por par del 2026-10-22 (§9 del protocolo): como máximo dos, solo por fallos de transporte
# o de decodificación JSON.
MAX_PAIR_RETRIES = 2
# Fallos que la política permite reintentar: excepciones de red, tiempo de espera, límite de tasa (429), 5xx del
# proveedor y JSON que no se pudo decodificar fuera del bucle del sistema. Formas en que llegan: el SDK de OpenAI
# lanza ``RateLimitError``/``InternalServerError`` con «Error code: 429/5xx» (tras sus propios reintentos); el cliente
# de Gemini lanza ``httpx.HTTPStatusError`` con «Client error '429 Too Many Requests'» o «Server error '5xx …'».
TRANSPORT_ERROR_PATTERN = re.compile(
    r"\b(JSONDecodeError|APIConnectionError|APITimeoutError|ConnectError|ConnectTimeout|ReadTimeout|WriteTimeout|"
    r"PoolTimeout|TimeoutException|ReadError|RemoteProtocolError|ConnectionError|ConnectionResetError|"
    r"InternalServerError|ServiceUnavailableError|BadGatewayError|RateLimitError)\b|Error code: (429|5\d\d)|"
    r"HTTP/1\.1 (429|5\d\d)|429 Too Many Requests|Server error '5\d\d"
)
# Fallos de validez: el bucle del sistema agotó sus reparaciones. §2.4: no se reintentan fuera del bucle, aunque la
# causa de los intentos fuera un JSON mal formado.
VALIDITY_ERROR_PATTERN = re.compile(r"ExhaustedError|Se excedió el número máximo de reintentos")
# La validez de primera pasada se recalcula siempre desde los datos por llamada, sin leer la marca guardada
# en ``comparison``: hasta el 2026-10-26 el arnés marcaba como primera pasada los nodos reparados dentro del
# bucle (ver data/results/ab_2026-10-22_first_pass_correction.md).
FIRST_PASS_DEFINITION = (
    "esqueleto-primero: regeneration_attempts == 1 en el esqueleto y en cada nodo, attempts == 1 en cada nodo "
    "y materialización completa; one-shot: regeneration_attempts == 1 y validation_passed"
)


def _bundle_of(results: Dict[str, Any]) -> Dict[str, Any]:
    materialization = (results.get("skeleton_first") or {}).get("materialization") or {}
    return (materialization.get("draft") or {}).get("bundle") or {}


def _path_first_pass(results: Dict[str, Any]) -> bool:
    skeleton_first = results.get("skeleton_first") or {}
    # El esqueleto se guarda también en el nivel superior del results.json.
    skeleton = skeleton_first.get("skeleton") or results.get("skeleton") or {}
    return _skeleton_first_path_first_pass({**skeleton_first, "skeleton": skeleton})


def _baseline_path_first_pass(results: Dict[str, Any]) -> bool:
    metrics = (results.get("baseline") or {}).get("metrics") or {}
    return (metrics.get("regeneration_attempts") or 0) == 1 and bool(metrics.get("validation_passed"))


def _arm_block(results: Dict[str, Any], arm: str) -> Dict[str, Any]:
    """Bloque del brazo en ``results.json`` (``skeleton_first`` o ``baseline``)."""
    return results.get("skeleton_first" if arm == "skeleton_first" else "baseline") or {}


def failed_arm_usage(results: Dict[str, Any], arm: str) -> Optional[Dict[str, Any]]:
    """
    Uso registrado por el arnés para un brazo que terminó en fallo (``failed_arm_usage``: todas sus llamadas,
    reparaciones incluidas). ``None`` si el brazo no falló o si el archivo es anterior a ese registro.
    """
    block = _arm_block(results, arm)
    if block.get("ok") is False and isinstance(block.get("failed_arm_usage"), dict):
        return block["failed_arm_usage"]
    return None


def _arm_prompt_completion(results: Dict[str, Any], arm: str) -> Tuple[Optional[int], Optional[int]]:
    """Tokens de entrada y de salida de todas las llamadas del brazo (reparaciones incluidas)."""
    block = (results.get("comparison") or {}).get(arm) or {}
    if block.get("prompt_tokens") is not None and block.get("completion_tokens") is not None:
        return int(block["prompt_tokens"]), int(block["completion_tokens"])
    usage = failed_arm_usage(results, arm)
    if usage is not None:
        return int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0)
    if arm == "skeleton_first":
        skeleton = (results.get("skeleton") or {}).get("metrics") or {}
        materialization = (results.get("skeleton_first") or {}).get("materialization") or {}
        totals = materialization.get("totals") or {}
        if "prompt_tokens" not in skeleton or "prompt_tokens" not in totals:
            return None, None
        return (
            int(skeleton.get("prompt_tokens") or 0) + int(totals.get("prompt_tokens") or 0),
            int(skeleton.get("completion_tokens") or 0) + int(totals.get("completion_tokens") or 0),
        )
    metrics = (results.get("baseline") or {}).get("metrics") or {}
    if "prompt_tokens" not in metrics:
        return None, None
    return int(metrics.get("prompt_tokens") or 0), int(metrics.get("completion_tokens") or 0)


def no_cache_cost(results: Dict[str, Any], arm: str) -> Optional[float]:
    """
    Costo por camino sin descuento por caché (adenda B, §12.2): tokens de entrada × precio de entrada + tokens de
    salida (razonamiento incluido) × precio de salida, entre 10⁶, con los precios del catálogo que registra
    ``config``. No se redondea por camino, como en la nota de costo de la réplica. ``None`` si faltan precios o
    tokens.
    """
    config = results.get("config") or {}
    input_price = config.get("input_cost_per_million_usd")
    output_price = config.get("output_cost_per_million_usd")
    if input_price is None or output_price is None:
        return None
    prompt_tokens, completion_tokens = _arm_prompt_completion(results, arm)
    if prompt_tokens is None or completion_tokens is None:
        return None
    return (prompt_tokens * float(input_price) + completion_tokens * float(output_price)) / 1_000_000


def _normalized(results: Dict[str, Any], arm: str) -> Dict[str, Any]:
    """Extrae las métricas del brazo; completa el bloque de comparación con lo reconstruible."""
    block = (results.get("comparison") or {}).get(arm) or {}

    if arm == "skeleton_first":
        skeleton = results.get("skeleton") or {}
        materialization = (results.get("skeleton_first") or {}).get("materialization") or {}
        totals = materialization.get("totals") or {}
        metrics = skeleton.get("metrics") or {}
        bundle = _bundle_of(results)
        words = bundle.get("word_count", 0)
        artifacts = bundle.get("artifact_count", 0)
        cost = round(metrics.get("estimated_cost_usd", 0) + totals.get("estimated_cost_usd", 0), 6)
        fallback = {
            "tokens": metrics.get("total_tokens_consumed", 0) + totals.get("total_tokens", 0),
            "cost_usd": cost,
            "generation_ms": metrics.get("total_generation_time_ms", 0)
            + totals.get("total_generation_time_ms", 0),
            "wall_ms": (skeleton.get("wall_ms") or 0) + (materialization.get("wall_ms") or 0),
            "path_first_pass": _path_first_pass(results),
            "words": words,
            "artifact_count": artifacts,
            "cost_per_1k_words": round(cost / words * 1000, 6) if words else None,
            "cost_per_artifact": round(cost / artifacts, 6) if artifacts else None,
        }
    else:
        baseline = results.get("baseline") or {}
        metrics = baseline.get("metrics") or {}
        bundle = baseline.get("bundle") or {}
        words = bundle.get("word_count", 0)
        artifacts = bundle.get("artifact_count", 0)
        cost = metrics.get("estimated_cost_usd", 0)
        fallback = {
            "tokens": metrics.get("total_tokens_consumed", 0),
            "cost_usd": cost,
            "generation_ms": metrics.get("total_generation_time_ms", 0),
            "wall_ms": baseline.get("wall_ms", 0),
            "path_first_pass": _baseline_path_first_pass(results),
            "words": words,
            "artifact_count": artifacts,
            "cost_per_1k_words": round(cost / words * 1000, 6) if words else None,
            "cost_per_artifact": round(cost / artifacts, 6) if artifacts else None,
        }

    if block:
        fallback.update({key: value for key, value in block.items() if value is not None})
        # La marca guardada no se usa: se recalcula con la definición vigente si hay datos por llamada.
        first_pass = _path_first_pass(results) if arm == "skeleton_first" else _baseline_path_first_pass(results)
        has_raw = bool(
            (results.get("skeleton_first") or {}).get("materialization")
            if arm == "skeleton_first"
            else (results.get("baseline") or {}).get("metrics")
        )
        if has_raw:
            fallback["path_first_pass"] = first_pass
    fallback[NO_CACHE_COST_METRIC] = no_cache_cost(results, arm)
    fallback["failed_arm"] = _arm_block(results, arm).get("ok") is False
    usage = failed_arm_usage(results, arm)
    fallback["failed_arm_cost_usd"] = (
        float(usage.get("estimated_cost_usd") or 0) if usage is not None else None
    )
    return fallback


def load_runs(
    paths: Iterable[Path], *, objective_override: Optional[str] = None
) -> List[Dict[str, Any]]:
    runs: List[Dict[str, Any]] = []
    for path in paths:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        config = data.get("config") or {}
        runs.append(
            {
                "path": str(path),
                "objective_id": objective_override
                or config.get("objective_id")
                or data.get("run_id")
                or path.parent.name,
                "run_index": config.get("run_index"),
                "cache_state": config.get("cache_state", "unknown"),
                "skeleton_first": _normalized(data, "skeleton_first"),
                "one_shot": _normalized(data, "one_shot"),
            }
        )
    return runs


def _median(values: Sequence[float]) -> float:
    return float(statistics.median(values))


def group_by_objective(runs: Sequence[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for run in runs:
        groups.setdefault(run["objective_id"], []).append(run)
    return groups


def paired_deltas(runs: Sequence[Dict[str, Any]], metric: str) -> Dict[str, Any]:
    """
    Diferencia pareada por objetivo: mediana de las repeticiones de cada brazo y resta. Para las métricas
    binarias se usa la proporción de repeticiones (media), como fija el protocolo para `P1` («proporción
    por objetivo»); la mediana de valores 0/1 sería un voto de mayoría.
    Devuelve los deltas por objetivo y el resumen agregado.
    """
    per_arm = statistics.mean if metric in BINARY_METRICS else _median
    groups = group_by_objective(runs)
    deltas: Dict[str, float] = {}
    for objective_id, objective_runs in groups.items():
        sf_values = []
        one_values = []
        for run in objective_runs:
            sf_value = run["skeleton_first"].get(metric)
            one_value = run["one_shot"].get(metric)
            if sf_value is None or one_value is None:
                continue
            sf_values.append(float(sf_value))
            one_values.append(float(one_value))
        if not sf_values:
            continue
        delta = per_arm(sf_values) - per_arm(one_values)
        deltas[objective_id] = round(delta, 6) if metric in BINARY_METRICS else delta
    return {
        "metric": metric,
        "objective_count": len(deltas),
        "deltas": deltas,
        "median_delta": round(_median(list(deltas.values())), 6) if deltas else None,
    }


def _bootstrap_medians(values: Sequence[float], *, iterations: int, seed: int) -> List[float]:
    """Medianas ordenadas de ``iterations`` remuestreos con reemplazo de la lista recibida."""
    rng = random.Random(seed)
    n = len(values)
    return sorted(_median([values[rng.randrange(n)] for _ in range(n)]) for _ in range(iterations))


def _percentile_bounds(medians: Sequence[float], level: float) -> Tuple[float, float]:
    """
    Límites del intervalo percentil bilateral al ``level``. Misma convención de índices que la versión al 95 %:
    inferior ``medianas[int(α·B)]`` y superior ``medianas[int((1 − α)·B) − 1]``, con α = (1 − level)/2. Los productos
    se redondean antes de truncar para que 0,95 dé exactamente las posiciones de siempre (250 y 9 749 con B = 10 000).
    """
    if not 0 < level < 1:
        raise ValueError("El nivel del intervalo debe estar entre 0 y 1.")
    iterations = len(medians)
    alpha = (1 - level) / 2
    lower = medians[int(round(alpha * iterations, 6))]
    upper = medians[int(round((1 - alpha) * iterations, 6)) - 1]
    return lower, upper


def _level_label(level: float) -> str:
    """Etiqueta del nivel para las claves de salida: 0,95 → ``95``; 0,975 → ``975``."""
    return f"{level * 100:g}".replace(".", "")


def bootstrap_median_ci(
    values: Sequence[float],
    *,
    iterations: int = 10000,
    seed: int = 20261020,
    level: float = DEFAULT_CI_LEVEL,
) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """IC del mediano por bootstrap percentil (95 % por defecto); remuestrea la lista recibida."""
    if not values:
        return None, None, None
    medians = _bootstrap_medians(values, iterations=iterations, seed=seed)
    lower, upper = _percentile_bounds(medians, level)
    return round(lower, 6), round(upper, 6), round(_median(list(values)), 6)


def summarize(
    runs: Sequence[Dict[str, Any]],
    *,
    seed: int = 20261020,
    extra_metrics: Sequence[str] = (),
    extra_levels: Sequence[float] = (),
) -> Dict[str, Any]:
    """
    Resumen pareado. ``extra_metrics`` añade métricas continuas fuera de las predeterminadas (p. ej. el costo sin
    descuento por caché) y ``extra_levels`` añade intervalos con otros niveles (claves ``ci975_low``/``ci975_high``),
    calculados sobre los mismos remuestreos que el de 95 %. Sin ellos, la salida no cambia.
    """
    groups = group_by_objective(runs)
    summary: Dict[str, Any] = {
        "run_count": len(runs),
        "objective_count": len(groups),
        "repetitions_per_objective": sorted({len(items) for items in groups.values()}),
        "confirmatory_ready": len(groups) >= 10,
        "first_pass_definition": FIRST_PASS_DEFINITION,
        "first_pass_counts": {
            arm: sum(1 for run in runs if (run.get(arm) or {}).get("path_first_pass"))
            for arm in ("skeleton_first", "one_shot")
        },
        "metrics": {},
    }
    if extra_levels:
        summary["extra_ci_levels"] = list(extra_levels)
    for metric in BINARY_METRICS + CONTINUOUS_METRICS + tuple(extra_metrics):
        paired = paired_deltas(runs, metric)
        if not paired["deltas"]:
            summary["metrics"][metric] = {"available": False}
            continue
        values = list(paired["deltas"].values())
        lower, upper, median = bootstrap_median_ci(values, seed=seed)
        summary["metrics"][metric] = {
            "available": True,
            "objective_count": paired["objective_count"],
            "median_delta": paired["median_delta"],
            "ci95_low": lower,
            "ci95_high": upper,
            "deltas_by_objective": paired["deltas"],
            "ci_excludes_zero": (lower is not None and upper is not None and (lower > 0 or upper < 0)),
        }
        if extra_levels:
            medians = _bootstrap_medians(values, iterations=10000, seed=seed)
            for level in extra_levels:
                extra_low, extra_high = _percentile_bounds(medians, level)
                label = _level_label(level)
                summary["metrics"][metric][f"ci{label}_low"] = round(extra_low, 6)
                summary["metrics"][metric][f"ci{label}_high"] = round(extra_high, 6)
    return summary


# ---------------------------------------------------------------------------- adenda B: veredicto


def hypothesis_verdict(
    low: Optional[float], high: Optional[float], direction: int, *, incomplete: bool = False
) -> Dict[str, Any]:
    """
    Veredicto de una hipótesis de la adenda B (§12.2) a partir de su intervalo al 97,5 %.

    - ``incomplete`` (algún objetivo sin ningún par completo, §12.6) o intervalo no disponible: «no concluyente».
    - Excluye el cero en la dirección prevista: «confirmada».
    - Excluye el cero en sentido contrario: «no confirmada, contraria a la prevista».
    - Incluye el cero: «no confirmada».

    Un intervalo degenerado (límites iguales) sigue la misma regla y se marca con ``degenerate`` para informarlo con
    los conteos por brazo (§12.2, caso degenerado).
    """
    if direction not in (1, -1):
        raise ValueError("La dirección prevista debe ser 1 o -1.")
    degenerate = low is not None and high is not None and low == high
    if incomplete or low is None or high is None:
        verdict = VERDICT_INCONCLUSIVE
    elif (direction == 1 and low > 0) or (direction == -1 and high < 0):
        verdict = VERDICT_CONFIRMED
    elif (direction == 1 and high < 0) or (direction == -1 and low > 0):
        verdict = VERDICT_CONTRARY
    else:
        verdict = VERDICT_NOT_CONFIRMED
    return {"verdict": verdict, "degenerate": degenerate}


def addendum_b_reading(
    runs: Sequence[Dict[str, Any]],
    *,
    expected_objectives: Sequence[str],
    seed: int = 20261020,
    extra_metrics: Sequence[str] = (),
) -> Dict[str, Any]:
    """
    Resumen con la lectura de la adenda B: añade el costo sin descuento por caché, el intervalo al 97,5 % y el
    veredicto de ``HB1`` y ``HB2``. ``expected_objectives`` son los objetivos del calendario; si alguno no tiene
    ningún par completo, ambas hipótesis son «no concluyente» (§12.6). ``extra_metrics`` añade métricas
    descriptivas (p. ej. el volumen de la adenda C) sin cambiar los veredictos.
    """
    summary = summarize(
        runs,
        seed=seed,
        extra_metrics=(NO_CACHE_COST_METRIC,) + tuple(extra_metrics),
        extra_levels=(ADDENDUM_B_CI_LEVEL,),
    )
    present = set(group_by_objective(runs))
    expected = set(expected_objectives)
    missing = sorted(expected - present)
    label = _level_label(ADDENDUM_B_CI_LEVEL)
    verdicts: Dict[str, Any] = {}
    for hypothesis, spec in ADDENDUM_B_HYPOTHESES.items():
        data = summary["metrics"].get(spec["metric"]) or {}
        low = data.get(f"ci{label}_low") if data.get("available") else None
        high = data.get(f"ci{label}_high") if data.get("available") else None
        if hypothesis == "HB2":
            # §12.6: HB2 es «no concluyente» si menos objetivos que los del calendario tienen costo en ambos brazos.
            incomplete = data.get("objective_count", 0) < len(expected)
        else:
            # HB1 usa todos los objetivos con al menos un par completo; un objetivo sin ninguno la deja sin concluir.
            incomplete = bool(missing)
        verdicts[hypothesis] = {
            "metric": spec["metric"],
            "direction": spec["direction"],
            "objective_count": data.get("objective_count", 0),
            "median_delta": data.get("median_delta"),
            f"ci{label}_low": low,
            f"ci{label}_high": high,
            "ci95_low": data.get("ci95_low"),
            "ci95_high": data.get("ci95_high"),
            **hypothesis_verdict(low, high, spec["direction"], incomplete=incomplete),
        }
    summary["addendum_b"] = {
        "protocol": "thesis/EVALUATION_PROTOCOL.md §12 (adenda B)",
        "decision_level": ADDENDUM_B_CI_LEVEL,
        "expected_objectives": len(set(expected_objectives)),
        "objectives_without_complete_pair": missing,
        "failed_arm_pairs": sum(1 for run in runs if run.get("failed_arm")),
        "failed_arm_pairs_with_cost": sum(1 for run in runs if run.get("failed_arm") and run.get("failed_arm_cost")),
        "hypotheses": verdicts,
    }
    return summary


# ---------------------------------------------------------------------------- selección de pares


def _pair_key(record: Dict[str, Any]) -> Tuple[str, int]:
    return record["objective_id"], int(record["run_index"])


def _local_results_path(run_dir: Path, record: Dict[str, Any]) -> Path:
    """
    Ruta del ``results.json`` dentro de ``run_dir``. El manifiesto guarda rutas absolutas de la máquina que corrió;
    se usan solo sus dos últimos componentes (``<objetivo>/run_<n>`` o ``run_<n>_retry_<k>``).
    """
    output_dir = Path(record["output_dir"])
    return run_dir / output_dir.parent.name / output_dir.name / "results.json"


def _arm_failures(results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Errores de cada brazo fallido: los mensajes de sus fases (``wrapper``), los errores que propagaron desde el
    cliente según ``failed_arm_usage.call_errors`` y si el brazo produjo una salida que no pasó la validación.
    """
    phases = {"skeleton_first": ("skeleton", "skeleton_first"), "one_shot": ("baseline",)}
    arms: List[Dict[str, Any]] = []
    for arm, keys in phases.items():
        wrapper: List[str] = []
        invalid_output = False
        for key in keys:
            block = results.get(key) or {}
            if block.get("error"):
                wrapper.append(str(block["error"]))
            if key == "baseline" and block.get("ok") is False and block.get("schema_errors"):
                invalid_output = True
            materialization = block.get("materialization") or {}
            if materialization.get("error"):
                wrapper.append(str(materialization["error"]))
            for node in materialization.get("per_node") or []:
                if node.get("error"):
                    wrapper.append(str(node["error"]))
        usage = failed_arm_usage(results, arm) or {}
        call_errors = [str(error) for error in usage.get("call_errors") or []]
        if wrapper or call_errors or invalid_output:
            arms.append({"wrapper": wrapper, "call_errors": call_errors, "invalid_output": invalid_output})
    return arms


def _arm_kind(arm: Dict[str, Any]) -> str:
    """``validity`` si el bucle agotó sus reparaciones o la salida no validó; ``transport`` si todos los errores
    que propagaron (o, sin ese registro, todos los mensajes) son de transporte; si no, ``other``."""
    if arm["invalid_output"] or any(VALIDITY_ERROR_PATTERN.search(text) for text in arm["wrapper"]):
        return "validity"
    texts = arm["call_errors"] or arm["wrapper"]
    if texts and all(TRANSPORT_ERROR_PATTERN.search(text) for text in texts):
        return "transport"
    return "other"


def classify_attempt(record: Dict[str, Any], run_dir: Path) -> str:
    """
    Clasifica un intento de par del manifiesto:

    - ``ok``: código de salida 0 y ``results.json`` presente;
    - ``validity``: algún brazo agotó sus reparaciones o produjo una salida inválida y existe ``results.json``
      (fallo de validez, §2.4; el par cuenta como completo y no se reintenta);
    - ``transport``: todos los brazos fallidos fallaron por transporte, límite de tasa (429) o decodificación JSON
      (reintentables, política del 2026-10-22);
    - ``other``: cualquier otro fallo (no se reintenta).

    Si el ``results.json`` no existe o no trae errores, se usa la cola de stderr del manifiesto.
    """
    results_path = _local_results_path(run_dir, record)
    if record.get("exit_code") == 0 and results_path.is_file():
        return "ok"
    arms: List[Dict[str, Any]] = []
    if results_path.is_file():
        try:
            arms = _arm_failures(json.loads(results_path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            arms = []
    if arms:
        kinds = [_arm_kind(arm) for arm in arms]
        if "validity" in kinds:
            return "validity"
        return "transport" if all(kind == "transport" for kind in kinds) else "other"
    tail = str(record.get("stderr_tail") or "")
    if not tail:
        return "other"
    if VALIDITY_ERROR_PATTERN.search(tail):
        return "validity" if results_path.is_file() else "other"
    return "transport" if TRANSPORT_ERROR_PATTERN.search(tail) else "other"


def pair_attempts(manifest: Dict[str, Any]) -> Dict[Tuple[str, int], List[Dict[str, Any]]]:
    """Intentos de cada par en orden: la corrida original (``runs``) y después sus reintentos (``retries``)."""
    attempts: Dict[Tuple[str, int], List[Dict[str, Any]]] = {}
    for record in manifest.get("runs") or []:
        attempts.setdefault(_pair_key(record), []).append({**record, "attempt": 0})
    for record in sorted(manifest.get("retries") or [], key=lambda item: int(item.get("attempt") or 0)):
        attempts.setdefault(_pair_key(record), []).append(record)
    return attempts


def select_pairs(run_dir: Path) -> Dict[str, Any]:
    """
    Selección determinista de pares desde ``<run_dir>/manifest.json`` (adenda B, §12.6; política del 2026-10-22).

    Por cada par del calendario, en su orden: se usa el primer intento completo (la corrida original o el reintento
    que la completó); los intentos fallidos se conservan en ``failures``. Un par cuyo último intento es un fallo de
    validez entra con ``validity_failure`` (cuenta para `P1`; sin métricas de costo, porque el arnés no las registra
    para un brazo fallido). Un par sin intento completo ni fallo de validez queda en ``missing_pairs`` y no se
    reemplaza.
    """
    run_dir = Path(run_dir)
    manifest_path = run_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    attempts = pair_attempts(manifest)
    selected: List[Dict[str, Any]] = []
    failures: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []
    for pair in manifest.get("schedule") or []:
        key = _pair_key(pair)
        chosen: Optional[Dict[str, Any]] = None
        validity = False
        for record in attempts.get(key, []):
            kind = classify_attempt(record, run_dir)
            if kind == "ok":
                chosen = record
                break
            failures.append(
                {
                    "objective_id": key[0],
                    "run_index": key[1],
                    "attempt": record.get("attempt", 0),
                    "kind": kind,
                    "exit_code": record.get("exit_code"),
                    "results_path": str(_local_results_path(run_dir, record)),
                }
            )
            chosen, validity = (record, True) if kind == "validity" else (None, False)
        if chosen is None:
            missing.append({"objective_id": key[0], "run_index": key[1]})
            continue
        entry = {
            "objective_id": key[0],
            "run_index": key[1],
            "arm_order": pair.get("arm_order"),
            "cache_state": pair.get("cache_state"),
            "results_path": str(_local_results_path(run_dir, chosen)),
            "source_manifest": str(manifest_path),
            "attempt": chosen.get("attempt", 0),
        }
        if validity:
            entry["validity_failure"] = True
        selected.append(entry)
    return {
        "source_manifests": [str(manifest_path)],
        "expected_pairs": len(manifest.get("schedule") or []),
        "selected_pairs": len(selected),
        "missing_pairs": missing,
        "expected_objectives": sorted({pair["objective_id"] for pair in manifest.get("schedule") or []}),
        "failures": failures,
        "selected": selected,
    }


COST_METRICS = ("cost_usd", NO_CACHE_COST_METRIC)


def load_selection(selection: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Corridas de una selección. Un par con un brazo fallido (fallo de validez, §12.6) cuenta como completo:

    - `P1` se calcula como siempre (0 en el brazo fallido);
    - si el arnés registró el uso de cada brazo fallido (``failed_arm_usage``), el costo de ese brazo es lo gastado en
      todas sus llamadas, con y sin descuento por caché, y el del brazo exitoso, el suyo; el par entra en las dos
      métricas de costo;
    - si no (archivos anteriores a ese registro), el costo queda sin valor, como antes;
    - las demás métricas continuas (*tokens*, tiempos, palabras) quedan sin valor en ambos brazos.
    """
    entries = selection.get("selected") or []
    runs = load_runs([Path(entry["results_path"]) for entry in entries])
    for run, entry in zip(runs, entries):
        run["objective_id"] = entry["objective_id"]
        run["run_index"] = entry["run_index"]
        failed_arms = [arm for arm in ("skeleton_first", "one_shot") if run[arm].get("failed_arm")]
        if not (entry.get("validity_failure") or failed_arms):
            continue
        run["validity_failure"] = bool(entry.get("validity_failure"))
        run["failed_arm"] = True
        has_cost = bool(failed_arms) and all(run[arm].get("failed_arm_cost_usd") is not None for arm in failed_arms)
        run["failed_arm_cost"] = has_cost
        for arm in ("skeleton_first", "one_shot"):
            if has_cost and arm in failed_arms:
                run[arm]["cost_usd"] = run[arm]["failed_arm_cost_usd"]
            for metric in CONTINUOUS_METRICS + (NO_CACHE_COST_METRIC,) + VOLUME_METRICS:
                if has_cost and metric in COST_METRICS:
                    continue
                run[arm][metric] = None
    return runs


def render_markdown(summary: Dict[str, Any]) -> str:
    lines = [
        "# Análisis pareado (esqueleto-primero − one-shot)",
        "",
        f"- Corridas: {summary['run_count']}",
        f"- Objetivos: {summary['objective_count']}",
        f"- Repeticiones por objetivo: {summary['repetitions_per_objective']}",
        f"- ¿Listo para inferencia confirmatoria (≥10 objetivos)?: "
        f"{'sí' if summary['confirmatory_ready'] else 'no'}",
        "",
        "| Métrica | n objetivos | Mediana Δ | IC 95 % | ¿Excluye 0? |",
        "| :--- | ---: | ---: | :--- | :--- |",
    ]
    extra_levels = summary.get("extra_ci_levels") or []
    if extra_levels:
        lines[-2] = lines[-2] + "".join(f" IC {level * 100:g} % |" for level in extra_levels)
        lines[-1] = lines[-1] + " :--- |" * len(extra_levels)
    for metric, data in summary["metrics"].items():
        if not data.get("available"):
            lines.append(f"| `{metric}` | — | — | — | — |" + " — |" * len(extra_levels))
            continue
        ci = f"[{data['ci95_low']}, {data['ci95_high']}]"
        excludes = "sí" if data["ci_excludes_zero"] else "no"
        extra = "".join(
            f" [{data[f'ci{_level_label(level)}_low']}, {data[f'ci{_level_label(level)}_high']}] |"
            for level in extra_levels
        )
        lines.append(
            f"| `{metric}` | {data['objective_count']} | {data['median_delta']} | {ci} | {excludes} |" + extra
        )
    lines.append("")
    reading = summary.get("addendum_b")
    if reading:
        label = _level_label(reading["decision_level"])
        lines += [
            f"## Lectura de la adenda B (IC {reading['decision_level'] * 100:g} %)",
            "",
            f"- Objetivos del calendario: {reading['expected_objectives']}; sin ningún par completo: "
            f"{', '.join(reading['objectives_without_complete_pair']) or 'ninguno'}",
            f"- Pares con un brazo fallido: {reading['failed_arm_pairs']} "
            f"({reading['failed_arm_pairs_with_cost']} con costo registrado; sin él, quedan fuera del costo)",
            "",
            "| Hipótesis | Métrica | Dirección | n objetivos | Mediana Δ | IC decisión | IC 95 % | Veredicto |",
            "| :--- | :--- | :---: | ---: | ---: | :--- | :--- | :--- |",
        ]
        for hypothesis, data in reading["hypotheses"].items():
            direction = "> 0" if data["direction"] > 0 else "< 0"
            verdict = data["verdict"] + (" (intervalo degenerado)" if data["degenerate"] else "")
            lines.append(
                f"| `{hypothesis}` | `{data['metric']}` | {direction} | {data['objective_count']} | "
                f"{data['median_delta']} | [{data[f'ci{label}_low']}, {data[f'ci{label}_high']}] | "
                f"[{data['ci95_low']}, {data['ci95_high']}] | {verdict} |"
            )
        lines.append("")
    if not summary["confirmatory_ready"]:
        lines.append(
            "> Resultado descriptivo: con menos de 10 objetivos no se usa para afirmaciones "
            "confirmatorias."
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", nargs="*", type=Path, help="Archivos results.json.")
    parser.add_argument("--input-dir", type=Path, help="Directorio con */results.json.")
    parser.add_argument("--output", type=Path, help="Archivo JSON de salida (opcional).")
    parser.add_argument("--seed", type=int, default=20261020)
    parser.add_argument(
        "--objective-id",
        help="Fuerza el mismo objetivo para todas las corridas (útil en el piloto).",
    )
    parser.add_argument(
        "--run-dir",
        type=Path,
        help=(
            "Directorio de una corrida del runner A/B (manifest.json y <objetivo>/run_<n>/results.json): selecciona "
            "los pares con la política de reintentos del 2026-10-22."
        ),
    )
    parser.add_argument("--selection-output", type=Path, help="Guarda la selección de pares de --run-dir (JSON).")
    parser.add_argument(
        "--addendum-b",
        action="store_true",
        help=(
            "Lectura de la adenda B (§12): costo sin descuento por caché, IC 97,5 %% y veredicto de HB1 y HB2. "
            "Exige --run-dir."
        ),
    )
    parser.add_argument(
        "--extra-ci-level",
        type=float,
        action="append",
        default=[],
        help="Nivel adicional del intervalo (p. ej. 0.975); se informa junto al de 95 %%.",
    )
    parser.add_argument(
        "--no-cache-cost",
        action="store_true",
        help="Añade el costo por camino sin descuento por caché (cost_usd_no_cache).",
    )
    parser.add_argument(
        "--volume-metrics",
        action="store_true",
        help="Añade palabras y artefactos por camino (words, artifact_count), descriptivos (adenda C).",
    )
    args = parser.parse_args()

    if args.addendum_b and not args.run_dir:
        parser.error("--addendum-b exige --run-dir (los objetivos esperados salen del manifiesto).")
    if args.run_dir and (args.runs or args.input_dir or args.objective_id):
        parser.error("--run-dir no se combina con --runs, --input-dir ni --objective-id.")
    if args.selection_output and not args.run_dir:
        parser.error("--selection-output exige --run-dir.")
    for level in args.extra_ci_level:
        if not 0 < level < 1:
            parser.error("--extra-ci-level debe estar entre 0 y 1.")

    if args.run_dir:
        if not (args.run_dir / "manifest.json").is_file():
            parser.error(f"No existe {args.run_dir / 'manifest.json'}.")
        selection = select_pairs(args.run_dir)
        if args.selection_output:
            args.selection_output.parent.mkdir(parents=True, exist_ok=True)
            args.selection_output.write_text(json.dumps(selection, ensure_ascii=False, indent=2), encoding="utf-8")
        if not selection["selected"]:
            print("La selección no tiene pares completos.", file=sys.stderr)
            return 2
        runs = load_selection(selection)
        failed_arm_pairs = sum(1 for run in runs if run.get("failed_arm"))
        print(
            f"Selección: {selection['selected_pairs']}/{selection['expected_pairs']} pares; "
            f"faltantes: {len(selection['missing_pairs'])}; "
            f"intentos fallidos conservados: {len(selection['failures'])}; "
            f"pares con un brazo fallido: {failed_arm_pairs} "
            f"({sum(1 for run in runs if run.get('failed_arm_cost'))} con costo registrado)."
        )
    else:
        paths: List[Path] = list(args.runs or [])
        if args.input_dir:
            paths.extend(sorted(args.input_dir.glob("*/results.json")))
            if (args.input_dir / "results.json").is_file():
                paths.append(args.input_dir / "results.json")
        if not paths:
            parser.error("Indique --runs, --input-dir o --run-dir con al menos un results.json.")
        runs = load_runs(paths, objective_override=args.objective_id)

    volume = VOLUME_METRICS if args.volume_metrics else ()
    if args.addendum_b:
        summary = addendum_b_reading(
            runs, expected_objectives=selection["expected_objectives"], seed=args.seed, extra_metrics=volume
        )
    else:
        summary = summarize(
            runs,
            seed=args.seed,
            extra_metrics=((NO_CACHE_COST_METRIC,) if args.no_cache_cost else ()) + volume,
            extra_levels=tuple(args.extra_ci_level),
        )
    markdown = render_markdown(summary)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
