#!/usr/bin/env python3
"""
Simulación del motor de adaptación con perfiles sintéticos de estudiante (PLAN-simulacion-perfiles-sinteticos.md).

Recorre cada camino elegible con estudiantes simulados de tres perfiles y registra qué decide el motor de
referencia en cada paso. Las respuestas se generan con *Bayesian Knowledge Tracing* (BKT), un modelo del estudiante
independiente del motor (FINDINGS-perfiles-sinteticos.md): una habilidad por ``concept_key``; en cada pregunta el
estudiante acierta con probabilidad 1 − P(S) si conoce el concepto y 1/k si no (k = opciones de la pregunta); después
de responder pasa a conocerlo con probabilidad P(T); sin olvido. Los nodos sin pregunta se marcan como leídos.

No llama a ningún modelo: el árbitro de degradación no tiene modelo local ni conexión, así que la retroalimentación sale
siempre de la plantilla y el resultado no depende de la máquina. La corrida es determinista: la semilla de cada
estudiante se deriva de la semilla base, el camino, el perfil y su número.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/simulate_student_profiles.py \
        --bundles-dir ../../data/results/simulacion_caminos_luna_2026-12-20 \
        --out ../../data/results/simulacion_perfiles_<AAAA-MM-DD> [--students 100] [--seed 20261221] [--sensitivity]

Escribe ``trazas.csv`` (un paso por fila; con ``--sensitivity``, solo de la configuración por defecto salvo que se pida
``--sensitivity-traces``), ``resumen.json`` (por configuración, camino y perfil, y por configuración y
perfil) y ``manifest.json`` (código, argumentos, perfiles, parámetros del motor y SHA-256 de cada camino).
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import json
import logging
import platform
import random
import statistics
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.adaptation_engine import AdaptationCoordinator, SQLiteAdaptationRepository  # noqa: E402
from src.adaptation_engine.core.graph_traversal import GraphTraversalService, TransitionType  # noqa: E402
from src.adaptation_engine.core.knowledge_tracing import KnowledgeTracingService  # noqa: E402
from src.adaptation_engine.core.remediation_stack import RemediationManager  # noqa: E402
from src.adaptation_engine.degradation.degradation_arbiter import DegradationArbiter  # noqa: E402
from src.adaptation_engine.degradation.hardware_profiler import HardwareProfiler, HardwareSpecs  # noqa: E402
from src.adaptation_engine.feedback import FeedbackService  # noqa: E402
from src.shared.models import EdgeType, LearningPathBundle, NodeType  # noqa: E402

BUNDLE_FILE = "bundle_skeleton_first.json"
DEFAULT_STUDENTS = 100
DEFAULT_SEED = 20261221
DEFAULT_MAX_ATTEMPTS = 40
SENSITIVITY_ALPHAS = (0.20, 0.35, 0.50)
SENSITIVITY_THRESHOLDS = (0.60, 0.70, 0.80)

TRACE_COLUMNS = [
    "config", "path_id", "profile", "student", "student_seed", "step", "node_id", "node_type", "action",
    "knows_before", "option_id", "options", "is_correct", "hints_used", "mastery_before", "mastery_after",
    "attempt_in_node", "transition", "next_node_id", "remediation_depth", "feedback_mode", "feedback_source",
]


@dataclass(frozen=True)
class Profile:
    """Perfil BKT congelado en el plan (SP-D7). ``guess`` = None significa 1/k por pregunta."""

    name: str
    p_l0: float
    p_t: float
    p_s: float
    error_mode: str  # "random": un distractor al azar; "fixed": siempre el mismo distractor con error conceptual
    hints_on_retry: bool
    time_seconds: int
    guess: Optional[float] = None


PROFILES: Tuple[Profile, ...] = (
    Profile("P1", p_l0=0.90, p_t=0.30, p_s=0.05, error_mode="random", hints_on_retry=False, time_seconds=20),
    Profile("P2", p_l0=0.08, p_t=0.30, p_s=0.05, error_mode="random", hints_on_retry=True, time_seconds=45),
    Profile("P3", p_l0=0.05, p_t=0.02, p_s=0.05, error_mode="fixed", hints_on_retry=True, time_seconds=60),
)


@dataclass(frozen=True)
class EngineConfig:
    alpha: float
    threshold: Optional[float]  # None: el umbral de cada nodo tal como lo generó el modelo

    @property
    def label(self) -> str:
        threshold = "nodo" if self.threshold is None else f"{self.threshold:.2f}"
        return f"alpha={self.alpha:.2f};umbral={threshold}"


# ----------------------------------------------------------------------------------------------- caminos


def is_eligible(bundle: Dict[str, Any]) -> bool:
    """Regla fijada antes de generar: un refuerzo alcanzable por REMEDIATION_BRANCH o una arista de aceleración."""
    remediation_ids = {n["node_id"] for n in bundle.get("nodes", []) if n.get("node_type") == "REMEDIATION"}
    for edge in bundle.get("edges", []):
        if edge.get("edge_type") == "REMEDIATION_BRANCH" and edge.get("target_node_id") in remediation_ids:
            return True
        if edge.get("edge_type") == "ACCELERATION_SHORTCUT":
            return True
    return False


def entry_node_id(bundle: LearningPathBundle) -> str:
    """Nodo de entrada con la regla de Android (``GraphNavigator.entryNodeId``): el primero, en el orden del paquete,
    que no es de refuerzo y no recibe aristas desde otro nodo que no sea de refuerzo."""
    remediation = {n.node_id for n in bundle.nodes if n.node_type == NodeType.REMEDIATION}
    reached = {e.target_node_id for e in bundle.edges if e.source_node_id not in remediation}
    main = [n for n in bundle.nodes if n.node_id not in remediation]
    for node in main:
        if node.node_id not in reached:
            return node.node_id
    return (main[0] if main else bundle.nodes[0]).node_id


def load_paths(bundles_dir: Path) -> List[Tuple[str, Path, Dict[str, Any]]]:
    """Caminos ``<objetivo>/run_<n>/bundle_skeleton_first.json``, ordenados por objetivo y repetición."""
    found = []
    for bundle_path in bundles_dir.glob(f"*/run_*/{BUNDLE_FILE}"):
        objective, run = bundle_path.parent.parent.name, bundle_path.parent.name
        run_index = int(run.split("_", 1)[1]) if run.split("_", 1)[1].isdigit() else 0
        found.append(((objective, run_index), f"{objective}/{run}", bundle_path))
    found.sort()
    return [(path_id, path, json.loads(path.read_text(encoding="utf-8"))) for _, path_id, path in found]


def with_threshold(bundle: LearningPathBundle, threshold: Optional[float]) -> LearningPathBundle:
    """Copia del camino con el umbral dado en los nodos que no son de refuerzo (sensibilidad)."""
    if threshold is None:
        return bundle
    copy = bundle.model_copy(deep=True)
    for node in copy.nodes:
        if node.node_type != NodeType.REMEDIATION:
            node.mastery_threshold = threshold
    return copy


@contextlib.contextmanager
def engine_alpha(alpha: float) -> Iterator[None]:
    """Cambia α del motor solo durante la simulación de una configuración."""
    original = KnowledgeTracingService.ALPHA_BASE
    KnowledgeTracingService.ALPHA_BASE = alpha
    try:
        yield
    finally:
        KnowledgeTracingService.ALPHA_BASE = original


# ----------------------------------------------------------------------------------------------- estudiante


def student_seed(base_seed: int, path_id: str, profile: str, student: int) -> int:
    digest = hashlib.sha256(f"{base_seed}|{path_id}|{profile}|{student}".encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


class BKTStudent:
    """Estudiante simulado con BKT. El estado (conoce o no) es por ``concept_key``."""

    def __init__(self, profile: Profile, rng: random.Random):
        self.profile = profile
        self.rng = rng
        self.knows: Dict[str, bool] = {}

    def knows_concept(self, concept_key: str) -> bool:
        if concept_key not in self.knows:
            self.knows[concept_key] = self.rng.random() < self.profile.p_l0
        return self.knows[concept_key]

    def answer(self, concept_key: str, options: Sequence[Any]) -> Tuple[Any, bool]:
        """Elige una opción y después aplica la transición de aprendizaje. Devuelve (opción, conocía antes)."""
        knew = self.knows_concept(concept_key)
        guess = self.profile.guess if self.profile.guess is not None else 1.0 / max(1, len(options))
        p_correct = (1.0 - self.profile.p_s) if knew else guess
        correct = self.rng.random() < p_correct
        option = self._pick(options, correct)
        if not knew and self.rng.random() < self.profile.p_t:
            self.knows[concept_key] = True
        return option, knew

    def _pick(self, options: Sequence[Any], correct: bool) -> Any:
        if correct:
            return next(o for o in options if o.is_correct)
        wrong = [o for o in options if not o.is_correct]
        if self.profile.error_mode == "fixed":
            with_misconception = [o for o in wrong if o.misconception_type]
            return (with_misconception or wrong)[0]
        return self.rng.choice(wrong)


# ----------------------------------------------------------------------------------------------- recorrido


def offline_coordinator() -> AdaptationCoordinator:
    """Coordinador sin modelo local ni conexión: la retroalimentación sale siempre de la plantilla."""
    no_slm = HardwareProfiler(HardwareSpecs(total_ram_mb=0, available_ram_mb=0, is_arm64=False, free_storage_mb=0))
    arbiter = DegradationArbiter(profiler=no_slm, is_online=False)
    return AdaptationCoordinator(
        repository=SQLiteAdaptationRepository(db_path=":memory:"),
        arbiter=arbiter,
        feedback_service=FeedbackService(arbiter=arbiter),
    )


def simulate_student(
    coordinator: AdaptationCoordinator,
    bundle: LearningPathBundle,
    student: BKTStudent,
    student_uuid: str,
    max_attempts: int,
) -> Tuple[List[Dict[str, Any]], bool]:
    """Recorre el camino con un estudiante. Devuelve las filas de traza y si el recorrido terminó."""
    nodes = {n.node_id: n for n in bundle.nodes}
    node_id = entry_node_id(bundle)
    rows: List[Dict[str, Any]] = []
    attempts_in_node: Dict[str, int] = {}
    answered = 0
    step = 0
    while answered < max_attempts:
        step += 1
        node = nodes[node_id]
        artifact = next((a for a in node.artifacts if a.content_payload.assessment_rubric), None)
        row: Dict[str, Any] = {"step": step, "node_id": node_id, "node_type": node.node_type.value}
        if artifact is None:
            decision = coordinator.advance_without_assessment(student_uuid, bundle, node_id)
            transition, next_node, depth = decision.transition_type, decision.next_node_id, decision.remediation_depth
            row.update(action="lectura", transition=transition.value, next_node_id=next_node, remediation_depth=depth)
        else:
            answered += 1
            attempts_in_node[node_id] = attempts_in_node.get(node_id, 0) + 1
            attempt = attempts_in_node[node_id]
            hints = 1 if (student.profile.hints_on_retry and attempt >= 2) else 0
            options = artifact.content_payload.assessment_rubric.options
            option, knew = student.answer(node.concept_key, options)
            mastery_before = coordinator.repository.get_mastery(student_uuid, node.concept_key)
            result = coordinator.process_attempt(
                student_uuid=student_uuid,
                session_id=f"{student_uuid}-s",
                bundle=bundle,
                node_id=node_id,
                artifact_id=artifact.artifact_id,
                selected_option_id=option.option_id,
                hints_used=hints,
                time_spent_seconds=student.profile.time_seconds,
            )
            transition, next_node = result.transition_type, result.next_node_id
            row.update(
                action="respuesta", knows_before=int(knew), option_id=option.option_id, options=len(options),
                is_correct=int(result.is_correct), hints_used=hints, mastery_before=round(mastery_before, 4),
                mastery_after=result.updated_mastery, attempt_in_node=attempt, transition=transition.value,
                next_node_id=next_node, remediation_depth=result.remediation_depth,
                feedback_mode=result.feedback_mode, feedback_source=result.feedback_source,
            )
        rows.append(row)
        if transition == TransitionType.UNIT_COMPLETED or next_node is None:
            return rows, True
        node_id = next_node
    return rows, False


# ----------------------------------------------------------------------------------------------- resumen


def _median(values: List[float]) -> Optional[float]:
    return statistics.median(values) if values else None


def summarize(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Resumen de un grupo de estudiantes (``records``: uno por estudiante)."""
    n = len(records)

    def share(key: str) -> float:
        return round(sum(1 for r in records if r[key]) / n, 4) if n else 0.0

    return {
        "students": n,
        "finished": sum(1 for r in records if r["finished"]),
        "unfinished": sum(1 for r in records if not r["finished"]),
        "share_with_remediation": share("remediation"),
        "share_with_worked_example": share("worked_example"),
        "share_with_acceleration": share("acceleration"),
        "share_completed_unit": share("completed_unit"),
        "median_answers": _median([r["answers"] for r in records]),
        "median_steps": _median([r["steps"] for r in records]),
        "median_nodes_visited": _median([r["nodes_visited"] for r in records]),
        "median_remediations": _median([r["remediations"] for r in records]),
        # Proporción de respuestas en las que el modelo de decisión (ADR-007) elige personalizar la retroalimentación
        # (modo INTELLIGENT). Es la decisión, no el texto: en la simulación la entrega siempre sale de la plantilla.
        "share_personalized_feedback": (
            round(sum(r["personalized"] for r in records) / sum(r["answers"] for r in records), 4)
            if sum(r["answers"] for r in records) else 0.0
        ),
    }


def student_record(rows: List[Dict[str, Any]], finished: bool) -> Dict[str, Any]:
    transitions = [r["transition"] for r in rows]
    return {
        "finished": finished,
        "remediation": TransitionType.REMEDIATION_INJECTED.value in transitions,
        "worked_example": TransitionType.WORKED_EXAMPLE_UNLOCKED.value in transitions,
        "acceleration": TransitionType.ACCELERATION_JUMP.value in transitions,
        "completed_unit": transitions[-1] == TransitionType.UNIT_COMPLETED.value if transitions else False,
        "remediations": transitions.count(TransitionType.REMEDIATION_INJECTED.value),
        "answers": sum(1 for r in rows if r["action"] == "respuesta"),
        "personalized": sum(1 for r in rows if r.get("feedback_mode") == "INTELLIGENT"),
        "steps": len(rows),
        "nodes_visited": len({r["node_id"] for r in rows}),
    }


# ----------------------------------------------------------------------------------------------- corrida


def _git_state() -> Dict[str, Any]:
    def run(*args: str) -> str:
        try:
            return subprocess.run(["git", *args], cwd=ROOT, text=True, capture_output=True).stdout.strip()
        except OSError:
            return ""

    return {"commit": run("rev-parse", "HEAD") or None, "dirty": bool(run("status", "--porcelain"))}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_simulation(
    bundles_dir: Path,
    out_dir: Path,
    *,
    students: int = DEFAULT_STUDENTS,
    seed: int = DEFAULT_SEED,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    sensitivity: bool = False,
    sensitivity_traces: bool = False,
    profiles: Sequence[Profile] = PROFILES,
) -> Dict[str, Any]:
    paths = load_paths(bundles_dir)
    eligible = [(pid, p, raw) for pid, p, raw in paths if is_eligible(raw)]
    if not eligible:
        raise ValueError(f"No hay caminos elegibles en {bundles_dir}")
    configs = [EngineConfig(KnowledgeTracingService.ALPHA_BASE, None)]
    if sensitivity:
        configs += [
            EngineConfig(a, t) for a in SENSITIVITY_ALPHAS for t in SENSITIVITY_THRESHOLDS
        ]

    out_dir.mkdir(parents=True, exist_ok=True)
    groups: Dict[Tuple[str, str, str], List[Dict[str, Any]]] = {}
    with (out_dir / "trazas.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=TRACE_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for position, config in enumerate(configs):
            write_traces = position == 0 or sensitivity_traces
            with engine_alpha(config.alpha):
                for path_id, _, raw in eligible:
                    bundle = with_threshold(LearningPathBundle.model_validate(raw), config.threshold)
                    for profile in profiles:
                        coordinator = offline_coordinator()
                        for index in range(1, students + 1):
                            s_seed = student_seed(seed, path_id, profile.name, index)
                            student = BKTStudent(profile, random.Random(s_seed))
                            uuid = f"{path_id}|{profile.name}|{index}"
                            rows, finished = simulate_student(coordinator, bundle, student, uuid, max_attempts)
                            for row in rows if write_traces else ():
                                writer.writerow({
                                    "config": config.label, "path_id": path_id, "profile": profile.name,
                                    "student": index, "student_seed": s_seed, **row,
                                })
                            groups.setdefault((config.label, path_id, profile.name), []).append(
                                student_record(rows, finished)
                            )

    by_path = [
        {"config": c, "path_id": p, "profile": pr, **summarize(records)}
        for (c, p, pr), records in sorted(groups.items())
    ]
    by_profile = []
    for config in configs:
        for profile in profiles:
            records = [r for (c, _, pr), recs in groups.items() if c == config.label and pr == profile.name for r in recs]
            by_profile.append({"config": config.label, "profile": profile.name, "paths": len(eligible),
                               **summarize(records)})
    summary = {"by_config_and_profile": by_profile, "by_config_path_and_profile": by_path}
    (out_dir / "resumen.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "code": _git_state(),
        "python": sys.version,
        "platform": platform.platform(),
        "bundles_dir": str(bundles_dir),
        "students_per_profile_and_path": students,
        "seed": seed,
        "max_attempts": max_attempts,
        "sensitivity": sensitivity,
        "traces": "todas las configuraciones" if sensitivity_traces or not sensitivity else "solo la configuración por defecto",
        "profiles": [asdict(p) for p in profiles],
        "engine_defaults": {
            "alpha": KnowledgeTracingService.ALPHA_BASE,
            "hint_penalty_factor": KnowledgeTracingService.HINT_PENALTY_FACTOR,
            "theta_pass_default": GraphTraversalService.THETA_PASS,
            "theta_accel": GraphTraversalService.THETA_ACCEL,
            "max_remediation_depth": RemediationManager.MAX_DEPTH,
        },
        "configs": [asdict(c) | {"label": c.label} for c in configs],
        "paths_found": len(paths),
        "paths_eligible": [{"path_id": pid, "sha256": _sha256(p)} for pid, p, _ in eligible],
        "paths_not_eligible": [pid for pid, _, raw in paths if not is_eligible(raw)],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bundles-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--students", type=int, default=DEFAULT_STUDENTS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS)
    parser.add_argument("--sensitivity", action="store_true", help="Agrega las 9 configuraciones de α y umbral.")
    parser.add_argument(
        "--sensitivity-traces",
        action="store_true",
        help="Con --sensitivity, escribe también las trazas de las 9 configuraciones (por defecto, solo el resumen).",
    )
    args = parser.parse_args()

    if args.out.exists() and any(args.out.iterdir()):
        print(f"El directorio de salida ya tiene contenido; no se sobrescribe: {args.out}", file=sys.stderr)
        return 2
    logging.disable(logging.WARNING)
    try:
        summary = run_simulation(
            args.bundles_dir.resolve(), args.out.resolve(), students=args.students, seed=args.seed,
            max_attempts=args.max_attempts, sensitivity=args.sensitivity,
            sensitivity_traces=args.sensitivity_traces,
        )
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    for row in summary["by_config_and_profile"]:
        print(
            f"{row['config']} {row['profile']}: {row['students']} estudiantes, sin terminar {row['unfinished']}, "
            f"remediación {row['share_with_remediation']:.2%}, ejemplo resuelto {row['share_with_worked_example']:.2%}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
