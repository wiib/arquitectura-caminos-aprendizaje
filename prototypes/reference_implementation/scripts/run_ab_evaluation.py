"""
Runner A/B de Fase 4: 12 objetivos × 3 repeticiones × 2 brazos.

Lee el conjunto dorado (JSON), valida su estructura contra los seeds curriculares,
construye un calendario contrabalanceado y ejecuta cada par con el arnés manual
(``manual_skeleton_first_eval.py``). Por defecto **no** hace llamadas reales: sin
``--execute`` solo valida el conjunto y escribe un manifiesto de simulación.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/run_ab_evaluation.py --dry-run
    ../../.venv/bin/python scripts/run_ab_evaluation.py --execute \
        --output-dir ../../data/results/ab_2026-10-21 --seed 20261020
    ../../.venv/bin/python scripts/run_ab_evaluation.py --execute --repetitions 1 \
        --output-dir ../../data/results/regenerated_sample_<fecha>

``--model`` elige el modelo por ID del catálogo (``proveedor:modelo``) y se pasa al arnés de cada par; sin
él se usa el modelo por defecto del catálogo (la réplica de la adenda A del protocolo usa
``--model openai:gpt-6-luna``). ``--arms skeleton_first`` genera solo el camino esqueleto-primero de cada par, sin el
brazo de una sola llamada (conjunto de la simulación con perfiles sintéticos, ``PLAN-simulacion-perfiles-sinteticos.md``);
el valor por defecto, ``both``, conserva el A/B. El modo real cuesta dinero y requiere la clave del proveedor del modelo. Cada par escribe
``<output-dir>/<objective_id>/run_<n>/results.json``; el runner conserva el
manifiesto con el orden, el estado de caché y el código de salida de cada par.

``--retry-failed <directorio>`` aplica la política de reintentos por par del 2026-10-22 a una corrida existente:
repite solo los pares cuyo último intento falló por transporte o por decodificación JSON, como máximo dos veces por
par, en ``<objective_id>/run_<n>_retry_<k>/`` dentro del mismo directorio, sin tocar los resultados ni las entradas
originales del manifiesto (los reintentos se añaden en ``retries``). Sin ``--execute`` solo muestra qué repetiría.
Cada invocación hace una ronda; la segunda ronda es otra invocación.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.cloud_generation_service.config import settings  # noqa: E402
from src.cloud_generation_service.llm.model_catalog import ModelCatalog  # noqa: E402
from src.shared.models import ArtifactType, BloomLevel, SubjectArea, TargetGradeLevel  # noqa: E402
from manual_skeleton_first_eval import _git_state, _now  # noqa: E402
from analyze_paired_evaluation import MAX_PAIR_RETRIES, classify_attempt, pair_attempts  # noqa: E402


def _cloud_descriptor(model: Optional[str] = None):
    """Descriptor del modelo cloud por defecto, resuelto desde el catálogo configurado."""
    return ModelCatalog.from_settings(settings).resolve_cloud(model)

DEFAULT_GOLDEN_SET = REPO_ROOT / "data" / "results" / "golden_set_2026-10-21.json"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "data" / "results" / "ab_2026-10-21"
CURRICULUM_DIR = ROOT / "src" / "cloud_generation_service" / "rag" / "curriculum_data"
VALID_SUBJECTS = {SubjectArea.MATHEMATICS.value, SubjectArea.NATURAL_SCIENCES.value}
VALID_GRADES = {grade.value for grade in TargetGradeLevel}
VALID_BLOOM = {level.value for level in BloomLevel}
VALID_ARTIFACT_TYPES = {artifact.value for artifact in ArtifactType}
ARMS = ("skeleton_first", "baseline_first")
RUNS_PER_OBJECTIVE = 3
EXPECTED_OBJECTIVES = 12


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _seed_fragments() -> Dict[str, Dict[str, Any]]:
    fragments: Dict[str, Dict[str, Any]] = {}
    for path in sorted(CURRICULUM_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            continue
        for fragment in data:
            code = fragment.get("curriculum_standard_code")
            if code:
                fragments[code] = fragment
    return fragments


def validate_golden_set(
    golden: Dict[str, Any], fragments: Dict[str, Dict[str, Any]], *, fixed_design: bool = True
) -> List[str]:
    """
    Errores del conjunto dorado frente a las semillas indexadas.

    ``fixed_design`` (por defecto) exige el diseño congelado: 12 objetivos, 6 por asignatura y 2 por asignatura y
    grado. Con ``False`` solo se omiten esas tres comprobaciones de tamaño y balance, para conjuntos exploratorios
    (PLAN-curriculum-expansion.md, fase 4); todas las demás se mantienen.
    """
    errors: List[str] = []
    objectives = golden.get("objectives") or []
    design = golden.get("design") or {}

    if golden.get("schema_version") != 1:
        errors.append("schema_version debe ser 1.")
    if fixed_design and len(objectives) != EXPECTED_OBJECTIVES:
        errors.append(f"Se esperaban {EXPECTED_OBJECTIVES} objetivos; hay {len(objectives)}.")
    if not fixed_design and not objectives:
        errors.append("El conjunto no tiene objetivos.")

    ids = [objective.get("objective_id") for objective in objectives]
    if len(set(ids)) != len(ids):
        errors.append("Los objective_id deben ser únicos.")

    if fixed_design:
        by_subject = collections.Counter(objective.get("subject") for objective in objectives)
        if by_subject.get("MATHEMATICS") != 6 or by_subject.get("NATURAL_SCIENCES") != 6:
            errors.append("El conjunto debe tener 6 objetivos de Matemática y 6 de Ciencias Naturales.")

        by_grade = collections.Counter(
            (objective.get("subject"), objective.get("grade_level")) for objective in objectives
        )
        for subject in VALID_SUBJECTS:
            for grade in VALID_GRADES:
                if by_grade.get((subject, grade)) != 2:
                    errors.append(f"{subject}/{grade} debe tener 2 objetivos; hay {by_grade.get((subject, grade), 0)}.")

    requested_types = design.get("requested_artifact_types") or []
    if not requested_types or any(item not in VALID_ARTIFACT_TYPES for item in requested_types):
        errors.append("design.requested_artifact_types contiene valores desconocidos.")

    for objective in objectives:
        oid = objective.get("objective_id", "<sin id>")
        subject = objective.get("subject")
        grade = objective.get("grade_level")
        code = objective.get("curriculum_standard_code")
        if subject not in VALID_SUBJECTS:
            errors.append(f"{oid}: subject inválido ({subject}).")
        if grade not in VALID_GRADES:
            errors.append(f"{oid}: grade_level inválido ({grade}).")
        if objective.get("bloom_target") not in VALID_BLOOM:
            errors.append(f"{oid}: bloom_target inválido ({objective.get('bloom_target')}).")
        if len((objective.get("learning_objective") or "").strip()) < 10:
            errors.append(f"{oid}: learning_objective demasiado corto.")
        if objective.get("requested_artifact_types") != requested_types:
            errors.append(f"{oid}: requested_artifact_types no coincide con el diseño común.")
        if code not in fragments:
            errors.append(f"{oid}: el código {code} no está indexado en los seeds.")
            continue

        fragment = fragments[code]
        if (fragment.get("subject") or "").upper() != (subject or "").upper():
            errors.append(f"{oid}: el seed de {code} pertenece a otra asignatura.")
        if (fragment.get("grade_level") or "").upper() != (grade or "").upper():
            errors.append(f"{oid}: el seed de {code} pertenece a otro grado.")

        expectations = objective.get("rag_expectations") or {}
        expected = expectations.get("expected_codes") or []
        allowed = expectations.get("allowed_codes") or []
        if expectations.get("status") != "indexed":
            errors.append(f"{oid}: rag_expectations.status debe ser 'indexed'.")
        if not expected:
            errors.append(f"{oid}: rag_expectations.expected_codes está vacío.")
        if not set(expected) <= set(allowed):
            errors.append(f"{oid}: expected_codes no está contenido en allowed_codes.")
        for allowed_code in allowed:
            if allowed_code not in fragments:
                errors.append(f"{oid}: allowed_code {allowed_code} no está indexado.")
            elif (fragments[allowed_code].get("subject") or "").upper() != (subject or "").upper():
                errors.append(f"{oid}: allowed_code {allowed_code} pertenece a otra asignatura.")

    return errors


def build_schedule(
    golden: Dict[str, Any],
    output_dir: Path,
    *,
    seed: int,
    repetitions: int = RUNS_PER_OBJECTIVE,
) -> List[Dict[str, Any]]:
    """
    Construye el calendario contrabalanceado.

    Cada objetivo recibe dos pares con ``skeleton_first`` y uno con ``baseline_first``
    (o al revés), alternando por objetivo; en total quedan 18 pares por orden. Los
    pares se barajan con una semilla fija para separar los objetivos en el tiempo.

    Con ``repetitions`` menor que 3 se conservan las primeras repeticiones de cada
    objetivo. Con una sola, la alternancia por objetivo deja 6 pares por orden: es la
    muestra regenerada de 24 caminos (J-D2), no el diseño confirmatorio.
    """
    if not 1 <= repetitions <= RUNS_PER_OBJECTIVE:
        raise ValueError(f"repetitions debe estar entre 1 y {RUNS_PER_OBJECTIVE}.")
    rng = random.Random(seed)
    objectives = list(golden["objectives"])
    rng.shuffle(objectives)
    pairs: List[Dict[str, Any]] = []

    for index, objective in enumerate(objectives):
        if index % 2 == 0:
            orders = ["skeleton_first", "baseline_first", "skeleton_first"]
        else:
            orders = ["baseline_first", "skeleton_first", "baseline_first"]
        for run_index, arm_order in enumerate(orders[:repetitions], start=1):
            pairs.append(
                {
                    "objective_id": objective["objective_id"],
                    "subject": objective["subject"],
                    "grade_level": objective["grade_level"],
                    "bloom_target": objective["bloom_target"],
                    "learning_objective": objective["learning_objective"],
                    "run_index": run_index,
                    "arm_order": arm_order,
                    "cache_state": "cold_expected" if run_index == 1 else "warm_expected",
                    "output_dir": str(output_dir / objective["objective_id"] / f"run_{run_index}"),
                }
            )

    rng.shuffle(pairs)
    return pairs


def _manifest_base(
    *,
    mode: str,
    golden_path: Path,
    golden: Dict[str, Any],
    schedule: List[Dict[str, Any]],
    seed: int,
    repetitions: int = RUNS_PER_OBJECTIVE,
    model: Optional[str] = None,
    arms: str = "both",
) -> Dict[str, Any]:
    objective_ids = {pair["objective_id"] for pair in schedule}
    descriptor = _cloud_descriptor(model)
    return {
        "schema_version": 1,
        "mode": mode,
        "protocol": golden.get("protocol"),
        "started_at": _now(),
        "finished_at": None,
        "golden_set": {"path": str(golden_path), "sha256": _sha256(golden_path)},
        "seed": seed,
        "repetitions": repetitions,
        "arms": arms,
        "schedule": schedule,
        "runs": [],
        "pair_count": len(schedule),
        "objective_count": len(objective_ids),
        "confirmatory_ready": len(objective_ids) >= 10,
        "partial": len(objective_ids) < EXPECTED_OBJECTIVES,
        "config": {
            "code": _git_state(),
            "model": descriptor.model_id,
            "provider": descriptor.provider.value,
            "base_url": descriptor.base_url,
            "temperature": settings.temperature,
            "send_sampling_params": settings.send_sampling_params,
            "ignored_sampling_params": list(descriptor.ignored_sampling_params),
            "reasoning_mode": descriptor.reasoning_mode,
            "max_regeneration_retries": settings.max_regeneration_retries,
            "max_tokens": settings.llm_max_tokens,
            "max_tokens_skeleton": settings.max_tokens_for("skeleton"),
            "max_tokens_node": settings.max_tokens_for("node"),
            "node_prompt_version": settings.node_prompt_version,
            "skeleton_prompt_version": settings.skeleton_prompt_version,
            "generation_prompt_version": settings.generation_prompt_version,
            "rich_content_enabled": settings.rich_content_enabled,
            "back_tier_configured": bool(settings.back_llm_base_url and settings.back_llm_model),
            "python": sys.version,
        },
    }


def _write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def run_pair(pair: Dict[str, Any], model: Optional[str] = None, arms: str = "both") -> Dict[str, Any]:
    output_dir = Path(pair["output_dir"])
    command = [
        sys.executable,
        str(ROOT / "scripts" / "manual_skeleton_first_eval.py"),
        "--output-dir",
        str(output_dir),
        "--objective-id",
        pair["objective_id"],
        "--objective",
        pair["learning_objective"],
        "--subject",
        pair["subject"],
        "--grade",
        pair["grade_level"],
        "--bloom",
        pair["bloom_target"],
        "--cache-state",
        pair["cache_state"],
        "--run-index",
        str(pair["run_index"]),
        "--arm-order",
        pair["arm_order"],
    ]
    if model:
        command += ["--model", model]
    if arms != "both":
        command += ["--arms", arms]
    started = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    wall_ms = int((time.perf_counter() - started) * 1000)
    results_path = output_dir / "results.json"
    return {
        **pair,
        "exit_code": completed.returncode,
        "wall_ms": wall_ms,
        "results_path": str(results_path),
        "results_exists": results_path.exists(),
        "stdout_tail": completed.stdout[-2000:],
        "stderr_tail": completed.stderr[-2000:],
    }


# Configuración que un reintento debe compartir con la corrida original (manifiesto ``config``).
# Incluye la versión del esqueleto (adenda B, §12.3): desde `skeleton-v2` el valor por defecto ya no es el del A/B.
# Incluye la del prompt one-shot (adenda C, §13): desde `bundle-v2` el valor por defecto ya no es el de las corridas
# anteriores.
RETRY_CONFIG_KEYS = (
    "model",
    "send_sampling_params",
    "max_tokens",
    "node_prompt_version",
    "skeleton_prompt_version",
    "generation_prompt_version",
    "rich_content_enabled",
)
# Valor de una clave en un manifiesto anterior a que se registrara: todas esas corridas usaron `bundle-v1`.
RETRY_CONFIG_DEFAULTS = {"generation_prompt_version": "bundle-v1"}


def retry_plan(manifest: Dict[str, Any], run_dir: Path) -> Dict[str, List[Dict[str, Any]]]:
    """
    Pares de una corrida que la política del 2026-10-22 permite repetir.

    Por cada par del calendario se mira su último intento (original o reintento): si es un fallo de transporte o
    de decodificación y el par lleva menos de ``MAX_PAIR_RETRIES`` reintentos, entra en ``retry`` con su número de
    reintento y su directorio nuevo; un fallo de otro tipo va a ``not_retried``; si ya agotó los reintentos, a
    ``exhausted``.
    """
    attempts = pair_attempts(manifest)
    plan: Dict[str, List[Dict[str, Any]]] = {"retry": [], "not_retried": [], "exhausted": []}
    for pair in manifest.get("schedule") or []:
        key = (pair["objective_id"], int(pair["run_index"]))
        history = attempts.get(key, [])
        if not history:
            continue
        last = history[-1]
        kind = classify_attempt(last, run_dir)
        if kind == "ok":
            continue
        retries_done = len(history) - 1
        entry = {"objective_id": key[0], "run_index": key[1], "kind": kind, "retries_done": retries_done}
        if kind != "transport":
            plan["not_retried"].append(entry)
        elif retries_done >= MAX_PAIR_RETRIES:
            plan["exhausted"].append(entry)
        else:
            attempt = retries_done + 1
            output_dir = run_dir / key[0] / f"run_{key[1]}_retry_{attempt}"
            plan["retry"].append(
                {
                    **entry,
                    "attempt": attempt,
                    "pair": {**pair, "output_dir": str(output_dir)},
                    "retry_of": str(last.get("output_dir")),
                }
            )
    return plan


def _retry_config_mismatches(manifest: Dict[str, Any], current: Dict[str, Any]) -> List[str]:
    original = {**RETRY_CONFIG_DEFAULTS, **(manifest.get("config") or {})}
    return [
        f"{key}: corrida {original.get(key)!r}, ahora {current.get(key)!r}"
        for key in RETRY_CONFIG_KEYS
        if original.get(key) != current.get(key)
    ]


def retry_failed(run_dir: Path, *, model: Optional[str], execute: bool) -> int:
    """Una ronda de reintentos sobre ``<run_dir>/manifest.json`` (ver el docstring del módulo)."""
    run_dir = run_dir.resolve()
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.is_file():
        print(f"No existe el manifiesto de la corrida: {manifest_path}", file=sys.stderr)
        return 2
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("mode") != "execute":
        print("El manifiesto no es de una corrida real (mode != execute); no hay nada que reintentar.", file=sys.stderr)
        return 2
    try:
        descriptor = _cloud_descriptor(model)
    except (KeyError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    current = {
        "model": descriptor.model_id,
        "send_sampling_params": settings.send_sampling_params,
        "max_tokens": settings.llm_max_tokens,
        "node_prompt_version": settings.node_prompt_version,
        "skeleton_prompt_version": settings.skeleton_prompt_version,
        "generation_prompt_version": settings.generation_prompt_version,
        "rich_content_enabled": settings.rich_content_enabled,
    }
    mismatches = _retry_config_mismatches(manifest, current)
    if mismatches:
        print("La configuración actual no coincide con la de la corrida:", file=sys.stderr)
        for mismatch in mismatches:
            print(f"  - {mismatch}", file=sys.stderr)
        return 2

    plan = retry_plan(manifest, run_dir)
    for item in plan["retry"]:
        output_dir = Path(item["pair"]["output_dir"])
        if output_dir.exists() and any(output_dir.iterdir()):
            print(f"El directorio del reintento ya tiene contenido; no se sobrescribe: {output_dir}", file=sys.stderr)
            return 2
    print(
        f"Reintentos: {len(plan['retry'])} pares; sin reintento por tipo de fallo: {len(plan['not_retried'])}; "
        f"con los {MAX_PAIR_RETRIES} reintentos agotados: {len(plan['exhausted'])}."
    )
    for item in plan["retry"]:
        print(f"  reintento {item['attempt']}: {item['objective_id']} r{item['run_index']}")
    for item in plan["not_retried"]:
        print(f"  no se reintenta ({item['kind']}): {item['objective_id']} r{item['run_index']}")
    for item in plan["exhausted"]:
        print(f"  reintentos agotados: {item['objective_id']} r{item['run_index']}")
    if not execute:
        print("Simulación: no se realizaron llamadas reales ni se modificó el manifiesto.")
        return 0
    if not plan["retry"]:
        return 0
    if not descriptor.api_key:
        print(
            f"El proveedor del modelo {descriptor.model_id} no tiene clave configurada; no se puede reintentar.",
            file=sys.stderr,
        )
        return 2

    manifest.setdefault("retries", [])
    failures = 0
    for item in plan["retry"]:
        started_at = _now()
        run = run_pair(item["pair"], model, manifest.get("arms", "both"))
        manifest["retries"].append(
            {
                **run,
                "attempt": item["attempt"],
                "retry_of": item["retry_of"],
                "started_at": started_at,
                "code": _git_state(),
            }
        )
        _write_json(manifest_path, manifest)
        if run["exit_code"] != 0 or not run["results_exists"]:
            failures += 1
            print(f"      FALLO (exit {run['exit_code']}); se conserva en el manifiesto.", file=sys.stderr)
        else:
            print(f"      ok en {run['wall_ms']} ms", flush=True)
    print(f"Reintentos ejecutados: {len(plan['retry'])}; fallos: {failures}")
    return 0 if failures == 0 else 1


def _print_schedule(schedule: List[Dict[str, Any]]) -> None:
    by_objective: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for pair in schedule:
        by_objective[pair["objective_id"]].append(pair)
    for objective_id, pairs in by_objective.items():
        orders = ", ".join(
            f"r{pair['run_index']}:{pair['arm_order']}/{pair['cache_state']}" for pair in pairs
        )
        print(f"  {objective_id}: {orders}")
    print(f"  pares: {len(schedule)}; brazos: {collections.Counter(p['arm_order'] for p in schedule)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--golden-set", type=Path, default=DEFAULT_GOLDEN_SET)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument(
        "--seed",
        type=int,
        default=20261020,
        help="Semilla del orden de pares (el análisis usa su propia semilla fija).",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--execute",
        action="store_true",
        help="Ejecuta llamadas reales. Sin esta bandera solo valida y simula.",
    )
    mode_group.add_argument(
        "--dry-run",
        action="store_true",
        help="Valida y escribe el manifiesto de simulación sin llamadas reales (predeterminado).",
    )
    parser.add_argument(
        "--max-pairs",
        type=int,
        default=None,
        help="Limita el número de pares (solo para humo; no es confirmatorio).",
    )
    parser.add_argument(
        "--repetitions",
        type=int,
        choices=range(1, RUNS_PER_OBJECTIVE + 1),
        default=RUNS_PER_OBJECTIVE,
        help="Repeticiones por objetivo. 1 genera la muestra de 24 caminos (J-D2); no es confirmatorio.",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="ID del catálogo del modelo evaluado (proveedor:modelo); por defecto, el modelo del catálogo.",
    )
    parser.add_argument(
        "--arms",
        choices=["both", "skeleton_first"],
        default="both",
        help="«both» ejecuta el par A/B; «skeleton_first» solo el camino esqueleto-primero de cada par.",
    )
    parser.add_argument(
        "--start-pair",
        type=int,
        default=1,
        help=(
            "Retoma el calendario desde el par N (base 1), sin cambiarlo; para continuar una corrida "
            "interrumpida en un directorio de salida nuevo."
        ),
    )
    parser.add_argument(
        "--only-objective",
        default=None,
        help="Ejecuta un solo objective_id (solo para humo; no es confirmatorio).",
    )
    parser.add_argument(
        "--retry-failed",
        type=Path,
        default=None,
        help=(
            "Directorio de una corrida existente: repite solo los pares fallidos por transporte o decodificación "
            "(máximo dos reintentos por par, política del 2026-10-22). Sin --execute solo lo muestra."
        ),
    )
    args = parser.parse_args()

    if args.retry_failed is not None:
        return retry_failed(args.retry_failed, model=args.model, execute=args.execute)

    golden_path = args.golden_set.resolve()
    output_dir = args.output_dir.resolve()
    if not golden_path.exists():
        print(f"No existe el conjunto dorado: {golden_path}", file=sys.stderr)
        return 2

    golden = json.loads(golden_path.read_text(encoding="utf-8"))
    fragments = _seed_fragments()
    errors = validate_golden_set(golden, fragments)
    if errors:
        print("El conjunto dorado no es válido:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 2

    schedule = build_schedule(golden, output_dir, seed=args.seed, repetitions=args.repetitions)
    if not 1 <= args.start_pair <= len(schedule):
        print(f"--start-pair debe estar entre 1 y {len(schedule)}", file=sys.stderr)
        return 2
    for position, pair in enumerate(schedule, start=1):
        pair["schedule_position"] = position
    schedule = schedule[args.start_pair - 1 :]
    if args.only_objective:
        schedule = [pair for pair in schedule if pair["objective_id"] == args.only_objective]
        if not schedule:
            print(f"No hay pares para {args.only_objective}", file=sys.stderr)
            return 2
    if args.max_pairs is not None:
        schedule = schedule[: max(0, args.max_pairs)]

    mode = "execute" if args.execute else "dry_run"
    try:
        descriptor = _cloud_descriptor(args.model)
    except (KeyError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    manifest = _manifest_base(
        mode=mode,
        golden_path=golden_path,
        golden=golden,
        schedule=schedule,
        seed=args.seed,
        repetitions=args.repetitions,
        model=args.model,
        arms=args.arms,
    )
    manifest["start_pair"] = args.start_pair

    print(
        f"Conjunto dorado válido: {len(golden['objectives'])} objetivos, "
        f"{len(schedule)} pares programados (modo {mode})."
    )
    _print_schedule(schedule)

    if not args.execute:
        manifest["finished_at"] = _now()
        manifest_path = output_dir / "manifest_dry_run.json"
        _write_json(manifest_path, manifest)
        print(f"Simulación guardada en {manifest_path}. No se realizaron llamadas reales.")
        return 0

    if not descriptor.api_key:
        print(
            f"El proveedor del modelo {descriptor.model_id} no tiene clave configurada; "
            "no se puede ejecutar el A/B.",
            file=sys.stderr,
        )
        return 2

    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "manifest.json"
    _write_json(manifest_path, manifest)

    failures = 0
    for index, pair in enumerate(schedule, start=1):
        print(
            f"[{index}/{len(schedule)}] {pair['objective_id']} r{pair['run_index']} "
            f"({pair['arm_order']}, {pair['cache_state']})...",
            flush=True,
        )
        run = run_pair(pair, args.model, args.arms)
        manifest["runs"].append(run)
        _write_json(manifest_path, manifest)
        if run["exit_code"] != 0 or not run["results_exists"]:
            failures += 1
            print(f"      FALLO (exit {run['exit_code']}); se conserva en el manifiesto.", file=sys.stderr)
        else:
            print(f"      ok en {run['wall_ms']} ms", flush=True)

    manifest["finished_at"] = _now()
    manifest["failures"] = failures
    _write_json(manifest_path, manifest)
    print(f"Manifiesto final: {manifest_path}")
    print(f"Pares ejecutados: {len(manifest['runs'])}; fallos: {failures}")
    if len({pair["objective_id"] for pair in schedule}) < 10:
        print("AVISO: menos de 10 objetivos; el análisis no será confirmatorio.", file=sys.stderr)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
