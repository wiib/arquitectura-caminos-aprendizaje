"""
Runner de la selección de modelos en la nube (MODEL_SELECTION_PROTOCOL.md, prerrequisito R2).

Diseño del protocolo: 12 objetivos del conjunto dorado × 3 repeticiones × los modelos indicados, sobre
el pipeline esqueleto-primero (SM-D1). La unidad es la terna (objetivo × repetición): todos los modelos
generan el mismo objetivo, en un orden aleatorio con semilla fija y balanceado por posición. Cada camino
se ejecuta con el arnés manual (``manual_skeleton_first_eval.py --arms skeleton_first --model <id>``).

Por defecto **no** hace llamadas reales: sin ``--execute`` valida el conjunto dorado y los modelos del
catálogo y escribe un manifiesto de simulación.

Reglas del protocolo que aplica el runner:

- fuera del bucle de reparación solo se reintentan fallos de transporte (conexión, tiempo agotado, límite
  de tasa o error 5xx del SDK compatible OpenAI), con un máximo de dos reintentos por camino (§2.4); los
  intentos fallidos se conservan como ``results.attempt_<n>.json``;
- un camino que sigue fallando cuenta como fallo de validez y no se excluye;
- el tope de gasto (SM-D2) es obligatorio en modo real y corta la corrida al alcanzarlo.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/run_model_selection.py --dry-run \
        --models deepseek:deepseek-flash openai:<modelo> gemini:<modelo>
    SEND_SAMPLING_PARAMS=false LLM_MAX_TOKENS_SKELETON=40960 LLM_MAX_TOKENS_NODE=40960 \
        ../../.venv/bin/python scripts/run_model_selection.py --execute \
        --models deepseek:deepseek-flash openai:<modelo> gemini:<modelo> \
        --spend-cap-usd 5 --output-dir ../../data/results/model_selection_<fecha>

``SEND_SAMPLING_PARAMS=false`` aplica la regla SM-D8 (muestreo por defecto de cada proveedor); el modo
real se niega a correr sin él, porque el valor por defecto del servicio es ``true``. Tampoco corre si la cota de
esqueleto o de nodo no es la de SM-D3 (``SM_D3_OUTPUT_CAP_TOKENS``): sin ella, cada proveedor usa su propio
límite, como ocurrió en las corridas ``v1`` y ``r3`` del piloto de la fase 6.
"""

from __future__ import annotations

import argparse
import collections
import itertools
import json
import random
import re
import subprocess
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.cloud_generation_service.config import settings  # noqa: E402
from src.cloud_generation_service.llm.model_catalog import ModelCatalog, UnknownModelError  # noqa: E402
from src.cloud_generation_service.llm.pricing import pricing_config  # noqa: E402
from src.cloud_generation_service.llm.prompt_registry import PROMPTS, prompt_metadata  # noqa: E402
from manual_skeleton_first_eval import _git_state, _now  # noqa: E402
from run_ab_evaluation import (  # noqa: E402
    DEFAULT_GOLDEN_SET,
    _seed_fragments,
    _sha256,
    _write_json,
    validate_golden_set,
)

RUNS_PER_OBJECTIVE = 3
MAX_TRANSPORT_RETRIES = 2
PROTOCOL = "MODEL_SELECTION_PROTOCOL.md v1.0"
# SM-D3: cota de salida por tipo de llamada, igual para los tres modelos (v0.12 del protocolo).
SM_D3_OUTPUT_CAP_TOKENS = 40960

# Tipos de excepción de transporte que el protocolo permite reintentar (§2.4). El error del SDK
# compatible OpenAI para 5xx es `InternalServerError`; `httpx.HTTPStatusError` (Gemini) no distingue
# 4xx de 5xx en la traza y por eso no se reintenta de forma automática.
TRANSPORT_ERROR_TYPES = frozenset(
    {
        "APIConnectionError",
        "APITimeoutError",
        "RateLimitError",
        "InternalServerError",
        "ConnectError",
        "ConnectTimeout",
        "ReadTimeout",
        "WriteTimeout",
        "PoolTimeout",
        "TimeoutException",
        "RemoteProtocolError",
    }
)
_ERROR_TYPE_PATTERNS = (
    re.compile(r"FAILED\((\w+)\)"),
    re.compile(r'"error": "(\w+):'),
)


def model_slug(model_id: str) -> str:
    """Nombre de directorio estable para un ID del catálogo (``proveedor:modelo``)."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", model_id.replace(":", "__"))


def resolve_models(catalog: ModelCatalog, model_ids: Sequence[str], *, min_models: int = 2) -> List[Any]:
    """
    Resuelve los modelos en el catálogo; rechaza IDs repetidos, desconocidos o del nivel BACK.

    La selección compara modelos, así que pide al menos dos; una corrida exploratoria (``--exploratory``) puede usar
    uno solo (``min_models=1``).
    """
    if len(set(model_ids)) != len(model_ids):
        raise UnknownModelError("Los modelos de la selección no pueden repetirse.")
    if len(model_ids) < min_models:
        raise UnknownModelError(
            "La selección necesita al menos dos modelos." if min_models == 2 else f"Se necesitan al menos {min_models} modelos."
        )
    return [catalog.resolve_cloud(model_id) for model_id in model_ids]


def build_selection_schedule(
    golden: Dict[str, Any],
    model_ids: Sequence[str],
    output_dir: Path,
    *,
    seed: int,
    runs_per_objective: int = RUNS_PER_OBJECTIVE,
) -> List[Dict[str, Any]]:
    """
    Calendario por ternas: objetivo × repetición, con todos los modelos en un orden balanceado.

    Las órdenes son las permutaciones de los modelos, repetidas y barajadas con la semilla; si el número de
    ternas es múltiplo del número de permutaciones (36 ternas y 6 órdenes con 3 modelos), cada modelo ocupa
    cada posición el mismo número de veces. Las ternas se barajan para separar los objetivos en el tiempo y
    los caminos de una terna se ejecutan seguidos. ``runs_per_objective`` es 3 en el banco y 1 en el piloto de la
    fase 6 de PLAN-block-artifacts.md (`B-D15`: 12 ternas, también múltiplo de 6).
    """
    if not 1 <= runs_per_objective <= RUNS_PER_OBJECTIVE:
        raise ValueError(f"runs_per_objective debe estar entre 1 y {RUNS_PER_OBJECTIVE}.")
    rng = random.Random(seed)
    triplets = [
        (objective, run_index)
        for objective in golden["objectives"]
        for run_index in range(1, runs_per_objective + 1)
    ]
    rng.shuffle(triplets)
    permutations = list(itertools.permutations(model_ids))
    orders = [permutations[index % len(permutations)] for index in range(len(triplets))]
    rng.shuffle(orders)

    schedule: List[Dict[str, Any]] = []
    for triplet_index, ((objective, run_index), order) in enumerate(zip(triplets, orders), start=1):
        for position, model_id in enumerate(order, start=1):
            schedule.append(
                {
                    "triplet": triplet_index,
                    "position": position,
                    "model": model_id,
                    "objective_id": objective["objective_id"],
                    "subject": objective["subject"],
                    "grade_level": objective["grade_level"],
                    "bloom_target": objective["bloom_target"],
                    "learning_objective": objective["learning_objective"],
                    "run_index": run_index,
                    # La primera repetición de cada objetivo y modelo es la que puede encontrar la caché fría.
                    "cache_state": "cold_expected" if run_index == 1 else "warm_expected",
                    "output_dir": str(
                        output_dir / objective["objective_id"] / f"run_{run_index}" / model_slug(model_id)
                    ),
                }
            )
    return schedule


def position_balance(schedule: Sequence[Dict[str, Any]]) -> Dict[str, Dict[str, int]]:
    """Veces que cada modelo ocupa cada posición dentro de su terna."""
    balance: Dict[str, Dict[str, int]] = collections.defaultdict(dict)
    for path in schedule:
        counts = balance[path["model"]]
        key = str(path["position"])
        counts[key] = counts.get(key, 0) + 1
    return {model: dict(sorted(counts.items())) for model, counts in balance.items()}


def error_types(results: Dict[str, Any]) -> List[str]:
    """Tipos de excepción que aparecen en un ``results.json`` (trazas de niveles y errores de fase)."""
    text = json.dumps(results, ensure_ascii=False)
    found = set()
    for pattern in _ERROR_TYPE_PATTERNS:
        found.update(pattern.findall(text))
    return sorted(found)


def is_transport_failure(results: Optional[Dict[str, Any]]) -> bool:
    """El camino falló y la causa registrada es un error de transporte reintentable (§2.4)."""
    if not results or (results.get("skeleton_first") or {}).get("ok"):
        return False
    return any(name in TRANSPORT_ERROR_TYPES for name in error_types(results))


def recorded_cost_usd(results: Optional[Dict[str, Any]]) -> Optional[float]:
    """
    Costo registrado de un camino: esqueleto más materialización.

    ``None`` si el esqueleto falló sin métricas: el tope de gasto cuenta lo registrado y el manifiesto
    informa cuántos caminos tienen costo desconocido.
    """
    if not results:
        return None
    skeleton = results.get("skeleton") or {}
    metrics = skeleton.get("metrics")
    if not metrics:
        return None
    materialization = (results.get("skeleton_first") or {}).get("materialization") or {}
    totals = materialization.get("totals") or {}
    return round(
        float(metrics.get("estimated_cost_usd") or 0) + float(totals.get("estimated_cost_usd") or 0), 6
    )


def run_path(path: Dict[str, Any]) -> Dict[str, Any]:
    """Ejecuta un camino con el arnés manual en un proceso aparte; hereda el entorno (SM-D8)."""
    output_dir = Path(path["output_dir"])
    command = [
        sys.executable,
        str(ROOT / "scripts" / "manual_skeleton_first_eval.py"),
        "--output-dir",
        str(output_dir),
        "--objective-id",
        path["objective_id"],
        "--objective",
        path["learning_objective"],
        "--subject",
        path["subject"],
        "--grade",
        path["grade_level"],
        "--bloom",
        path["bloom_target"],
        "--cache-state",
        path["cache_state"],
        "--run-index",
        str(path["run_index"]),
        "--model",
        path["model"],
        "--arms",
        "skeleton_first",
    ]
    started = time.perf_counter()
    completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    return {
        "exit_code": completed.returncode,
        "wall_ms": int((time.perf_counter() - started) * 1000),
        "stdout_tail": completed.stdout[-2000:],
        "stderr_tail": completed.stderr[-2000:],
    }


def _read_results(output_dir: Path) -> Optional[Dict[str, Any]]:
    path = output_dir / "results.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def run_path_with_retries(
    path: Dict[str, Any],
    *,
    runner: Callable[[Dict[str, Any]], Dict[str, Any]] = run_path,
    max_retries: int = MAX_TRANSPORT_RETRIES,
) -> Dict[str, Any]:
    """
    Ejecuta un camino y lo reintenta solo ante fallos de transporte, hasta ``max_retries`` veces.

    Cada intento fallido se conserva como ``results.attempt_<n>.json`` antes de reintentar.
    """
    output_dir = Path(path["output_dir"])
    attempts: List[Dict[str, Any]] = []
    for attempt in range(1, max_retries + 2):
        execution = runner(path)
        results = _read_results(output_dir)
        transport = is_transport_failure(results)
        attempts.append(
            {
                "attempt": attempt,
                **execution,
                "results_exists": results is not None,
                "path_ok": bool((results or {}).get("skeleton_first", {}).get("ok")),
                "error_types": error_types(results) if results else [],
                "transport_failure": transport,
                "recorded_cost_usd": recorded_cost_usd(results),
            }
        )
        if not transport or attempt > max_retries:
            break
        (output_dir / "results.json").replace(output_dir / f"results.attempt_{attempt}.json")

    final = attempts[-1]
    known_costs = [item["recorded_cost_usd"] for item in attempts if item["recorded_cost_usd"] is not None]
    return {
        **path,
        "attempts": attempts,
        "transport_retries": len(attempts) - 1,
        "path_ok": final["path_ok"],
        "results_path": str(output_dir / "results.json"),
        "results_exists": final["results_exists"],
        "spend_usd": round(sum(known_costs), 6),
        "spend_unknown_attempts": sum(1 for item in attempts if item["recorded_cost_usd"] is None),
    }


def execute_schedule(
    schedule: Sequence[Dict[str, Any]],
    manifest: Dict[str, Any],
    manifest_path: Path,
    *,
    spend_cap_usd: float,
    runner: Callable[[Dict[str, Any]], Dict[str, Any]] = run_path,
    max_retries: int = MAX_TRANSPORT_RETRIES,
    log: Callable[[str], None] = print,
) -> Dict[str, Any]:
    """Ejecuta el calendario en orden y corta la corrida en cuanto el gasto registrado alcanza el tope."""
    for index, path in enumerate(schedule, start=1):
        if manifest["spend_usd"] >= spend_cap_usd:
            manifest["stopped_by_spend_cap"] = True
            log(f"Tope de gasto alcanzado (USD {manifest['spend_usd']:.6f} ≥ {spend_cap_usd}); se detiene.")
            break
        log(
            f"[{index}/{len(schedule)}] terna {path['triplet']} pos {path['position']}: "
            f"{path['objective_id']} r{path['run_index']} con {path['model']}..."
        )
        run = run_path_with_retries(path, runner=runner, max_retries=max_retries)
        manifest["runs"].append(run)
        manifest["spend_usd"] = round(manifest["spend_usd"] + run["spend_usd"], 6)
        manifest["spend_unknown_attempts"] += run["spend_unknown_attempts"]
        if not run["path_ok"]:
            manifest["validity_failures"] += 1
        _write_json(manifest_path, manifest)
    manifest["finished_at"] = _now()
    _write_json(manifest_path, manifest)
    return manifest


def _model_config(descriptor) -> Dict[str, Any]:
    return {
        "model": descriptor.model_id,
        "provider": descriptor.provider.value,
        "base_url": descriptor.base_url,
        "input_cost_per_million_usd": descriptor.input_cost_per_million_usd,
        "output_cost_per_million_usd": descriptor.output_cost_per_million_usd,
        **pricing_config(descriptor),
        "ignored_sampling_params": list(descriptor.ignored_sampling_params),
        "unsupported_sampling_params": list(descriptor.unsupported_sampling_params),
        "reasoning_mode": descriptor.reasoning_mode,
    }


def build_manifest(
    *,
    mode: str,
    golden_path: Path,
    golden: Dict[str, Any],
    descriptors: Sequence[Any],
    baseline: str,
    schedule: List[Dict[str, Any]],
    seed: int,
    spend_cap_usd: Optional[float],
    exploratory: bool = False,
) -> Dict[str, Any]:
    objective_ids = {path["objective_id"] for path in schedule}
    return {
        "schema_version": 1,
        "mode": mode,
        "protocol": PROTOCOL,
        "started_at": _now(),
        "finished_at": None,
        "golden_set": {"path": str(golden_path), "sha256": _sha256(golden_path), "protocol": golden.get("protocol")},
        "seed": seed,
        "models": [_model_config(descriptor) for descriptor in descriptors],
        "baseline": baseline,
        "schedule": schedule,
        "position_balance": position_balance(schedule),
        "path_count": len(schedule),
        "objective_count": len(objective_ids),
        "runs_per_objective": max((path["run_index"] for path in schedule), default=0),
        # Muestra completa del banco: el piloto de la fase 6 (1 repetición) no es confirmatorio, ni un conjunto
        # exploratorio (--exploratory, PLAN-curriculum-expansion.md fase 4).
        "exploratory": exploratory,
        "confirmatory_ready": not exploratory
        and len(objective_ids) >= 10
        and len(schedule) == len(objective_ids) * RUNS_PER_OBJECTIVE * len(descriptors),
        "spend_cap_usd": spend_cap_usd,
        "spend_usd": 0.0,
        "spend_unknown_attempts": 0,
        "stopped_by_spend_cap": False,
        "validity_failures": 0,
        "runs": [],
        "config": {
            "code": _git_state(),
            "pipeline": "skeleton_first",
            "send_sampling_params": settings.send_sampling_params,
            "temperature_if_sent": settings.temperature,
            "max_tokens": settings.llm_max_tokens,
            "max_tokens_by_call": {
                "skeleton": settings.max_tokens_for("skeleton"),
                "node": settings.max_tokens_for("node"),
            },
            "max_regeneration_retries": settings.max_regeneration_retries,
            "max_transport_retries": MAX_TRANSPORT_RETRIES,
            "back_tier_used": False,
            "prompt_registry": {prompt_id: prompt_metadata(prompt_id) for prompt_id in PROMPTS},
            "python": sys.version,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--models", nargs="+", required=True, help="IDs del catálogo (proveedor:modelo).")
    parser.add_argument(
        "--baseline", default=None, help="Modelo de referencia de las comparaciones (por defecto, el primero)."
    )
    parser.add_argument("--golden-set", type=Path, default=DEFAULT_GOLDEN_SET)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / "data" / "results" / f"model_selection_{date.today():%Y-%m-%d}",
    )
    parser.add_argument("--seed", type=int, default=20261025, help="Semilla del calendario de ternas.")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--execute", action="store_true", help="Ejecuta llamadas reales (cuesta dinero).")
    mode_group.add_argument("--dry-run", action="store_true", help="Valida y simula sin llamadas (predeterminado).")
    parser.add_argument("--spend-cap-usd", type=float, default=None, help="Tope de gasto; obligatorio con --execute.")
    parser.add_argument("--max-paths", type=int, default=None, help="Limita los caminos (humo R5; no confirmatorio).")
    parser.add_argument(
        "--runs-per-objective",
        type=int,
        default=RUNS_PER_OBJECTIVE,
        help="Repeticiones por objetivo y modelo: 3 en el banco; 1 en el piloto de la fase 6 (B-D15; no confirmatorio).",
    )
    parser.add_argument("--only-objective", default=None, help="Un solo objective_id (humo R5; no confirmatorio).")
    parser.add_argument(
        "--exploratory",
        action="store_true",
        help=(
            "Conjunto dorado exploratorio: omite el tamaño y el balance del diseño congelado (12 objetivos, 6 + 6, "
            "2 por grado) y marca la corrida como no confirmatoria (PLAN-curriculum-expansion.md, fase 4)."
        ),
    )
    args = parser.parse_args()

    golden_path = args.golden_set.resolve()
    output_dir = args.output_dir.resolve()
    if not golden_path.exists():
        print(f"No existe el conjunto dorado: {golden_path}", file=sys.stderr)
        return 2
    golden = json.loads(golden_path.read_text(encoding="utf-8"))
    errors = validate_golden_set(golden, _seed_fragments(), fixed_design=not args.exploratory)
    if errors:
        print("El conjunto dorado no es válido:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 2

    catalog = ModelCatalog.from_settings(settings)
    try:
        descriptors = resolve_models(catalog, args.models, min_models=1 if args.exploratory else 2)
    except UnknownModelError as exc:
        print(f"Modelos no válidos: {exc}", file=sys.stderr)
        return 2
    model_ids = [descriptor.model_id for descriptor in descriptors]
    baseline = args.baseline or model_ids[0]
    if baseline not in model_ids:
        print(f"El modelo de referencia {baseline} no está entre los modelos de la selección.", file=sys.stderr)
        return 2

    if not 1 <= args.runs_per_objective <= RUNS_PER_OBJECTIVE:
        print(f"--runs-per-objective debe estar entre 1 y {RUNS_PER_OBJECTIVE}.", file=sys.stderr)
        return 2
    schedule = build_selection_schedule(golden, model_ids, output_dir, seed=args.seed, runs_per_objective=args.runs_per_objective)
    if args.only_objective:
        schedule = [path for path in schedule if path["objective_id"] == args.only_objective]
        if not schedule:
            print(f"No hay caminos para {args.only_objective}", file=sys.stderr)
            return 2
    if args.max_paths is not None:
        schedule = schedule[: max(0, args.max_paths)]

    mode = "execute" if args.execute else "dry_run"
    manifest = build_manifest(
        mode=mode,
        golden_path=golden_path,
        golden=golden,
        descriptors=descriptors,
        baseline=baseline,
        schedule=schedule,
        seed=args.seed,
        spend_cap_usd=args.spend_cap_usd,
        exploratory=args.exploratory,
    )
    print(
        f"Conjunto dorado válido; {len(model_ids)} modelos, {len(schedule)} caminos (modo {mode}). "
        f"Balance de posiciones: {manifest['position_balance']}"
    )

    if not args.execute:
        manifest["finished_at"] = _now()
        manifest_path = output_dir / "manifest_dry_run.json"
        _write_json(manifest_path, manifest)
        print(f"Simulación guardada en {manifest_path}. No se realizaron llamadas reales.")
        return 0

    if args.spend_cap_usd is None or args.spend_cap_usd <= 0:
        print("El modo real exige --spend-cap-usd > 0 (SM-D2).", file=sys.stderr)
        return 2
    if settings.send_sampling_params:
        print(
            "El modo real exige SEND_SAMPLING_PARAMS=false (SM-D8: muestreo por defecto de cada proveedor). "
            "Antepóngalo al comando o fíjelo en .env.",
            file=sys.stderr,
        )
        return 2
    caps = {call: settings.max_tokens_for(call) for call in ("skeleton", "node")}
    if any(cap != SM_D3_OUTPUT_CAP_TOKENS for cap in caps.values()):
        print(
            f"El modo real exige LLM_MAX_TOKENS_SKELETON={SM_D3_OUTPUT_CAP_TOKENS} y "
            f"LLM_MAX_TOKENS_NODE={SM_D3_OUTPUT_CAP_TOKENS} (SM-D3); ahora: esqueleto {caps['skeleton']}, "
            f"nodo {caps['node']}.",
            file=sys.stderr,
        )
        return 2
    missing =[descriptor.model_id for descriptor in descriptors if not descriptor.api_key]
    if missing:
        print(f"Modelos sin clave configurada: {', '.join(missing)}.", file=sys.stderr)
        return 2
    manifest_path = output_dir / "manifest.json"
    if manifest_path.exists():
        print(f"Ya existe {manifest_path}; use un directorio nuevo (la evidencia no se sobrescribe).", file=sys.stderr)
        return 2

    output_dir.mkdir(parents=True, exist_ok=True)
    _write_json(manifest_path, manifest)
    execute_schedule(schedule, manifest, manifest_path, spend_cap_usd=args.spend_cap_usd)
    print(
        f"Manifiesto final: {manifest_path}\nCaminos ejecutados: {len(manifest['runs'])}; "
        f"fallos de validez: {manifest['validity_failures']}; gasto registrado: USD {manifest['spend_usd']}"
    )
    if manifest["objective_count"] < 10:
        print("AVISO: menos de 10 objetivos; el análisis no será confirmatorio.", file=sys.stderr)
    return 0 if manifest["validity_failures"] == 0 and not manifest["stopped_by_spend_cap"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
