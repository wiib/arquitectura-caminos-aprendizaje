#!/usr/bin/env python3
"""
Análisis del piloto de la fase 6 del cuerpo por bloques (PLAN-block-artifacts.md, `B-D15`). Sin llamadas a modelos.

Lee la salida de ``run_model_selection.py`` (un ``results.json`` por camino y, si el camino terminó válido, su
``bundle_skeleton_first.json``) y evalúa los umbrales aprobados antes de la primera llamada:

- **P6-1** validez final por finalista: al menos 11 de 12 caminos válidos tras el bucle de reparación;
- **P6-2** primera pasada por nodo y finalista: al menos 0,65 de los nodos sin ningún intento fallido;
- **P6-3** cobertura en los caminos válidos: cada clase prevista aparece al menos una vez;
- **P6-4** margen de salida: ninguna llamada cortada y ninguna con más de 20 480 tokens de salida (50 % de la
  cota de 40 960 de `SM-D3`);
- **P6-5** costo: gasto del piloto ≤ USD 4 y estimación del banco frente al tope de `SM-D2`;

más los máximos observados de cada límite numérico provisional (`B-O2`) y las categorías de errores de validación
(`SM-S5`), que deciden la regla cuando falla P6-1 o P6-2. El piloto no compara modelos: el reporte no ordena
finalistas.

Un nodo cuenta en primera pasada si terminó ``SUCCEEDED`` sin ningún intento fallido registrado. No se usa
``attempts``, que antes de la corrección `D-16` quedaba en 1 después de una reparación.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/analyze_block_pilot.py --run-dir ../../data/results/<piloto> \
        --output <analisis.json> --markdown <REPORT.md>
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.shared.models.artifact_models import (  # noqa: E402
    MAX_BLOCKS_PER_ARTIFACT,
    MAX_DIAGRAM_EDGES,
    MAX_DIAGRAM_NODES,
    MAX_NUMBER_LINE_INTERVALS,
    MAX_NUMBER_LINE_JUMPS,
    MAX_NUMBER_LINE_POINTS,
    MAX_NUMBER_LINE_TICKS,
    DiagramEdge,
    DiagramNode,
    Step,
    StepsBlock,
    TextBlock,
)
from run_model_selection import recorded_cost_usd  # noqa: E402

# Umbrales aprobados el 2026-11-03 (PLAN-block-artifacts.md, fase 6), antes de cualquier llamada del piloto.
PATHS_PER_FINALIST = 12
MIN_VALID_PATHS = 11
MIN_NODE_FIRST_PASS = 0.65  # 0,70 aprobado y bajado por el autor el mismo día, antes de la corrida
OUTPUT_CAP_TOKENS = 40960
MAX_CALL_FRACTION = 0.5
PILOT_SPEND_CAP_USD = 4.0
BANK_GENERATION_CAP_USD = 11.30
BANK_PATHS_PER_MODEL = 36
REQUIRED_KINDS = ("CARTESIAN_PLOT", "NUMBER_LINE", "SIMULATION", "BLOCK_DIAGRAM", "MEDIA:IMAGE", "STEPS", "QUESTION")
LIMIT_WARNING_FRACTION = 0.9


def _max_length(model, field: str) -> int:
    """``max_length`` declarado en el campo de un modelo Pydantic (una sola fuente para los límites)."""
    for constraint in model.model_fields[field].metadata:
        value = getattr(constraint, "max_length", None)
        if value is not None:
            return int(value)
    raise ValueError(f"{model.__name__}.{field} no declara max_length.")


LIMITS = {
    "blocks_per_artifact": MAX_BLOCKS_PER_ARTIFACT,
    "text_block_chars": _max_length(TextBlock, "text"),
    "step_label_chars": _max_length(Step, "label"),
    "step_text_chars": _max_length(Step, "text"),
    "step_expression_chars": _max_length(Step, "expression"),
    "steps_per_block": _max_length(StepsBlock, "steps"),
    "final_answer_chars": _max_length(StepsBlock, "final_answer"),
    "number_line_ticks": MAX_NUMBER_LINE_TICKS,
    "number_line_points": MAX_NUMBER_LINE_POINTS,
    "number_line_intervals": MAX_NUMBER_LINE_INTERVALS,
    "number_line_jumps": MAX_NUMBER_LINE_JUMPS,
    "diagram_nodes": MAX_DIAGRAM_NODES,
    "diagram_node_label_chars": _max_length(DiagramNode, "label"),
    "diagram_edges": MAX_DIAGRAM_EDGES,
    "diagram_edge_label_chars": _max_length(DiagramEdge, "label"),
}


# ------------------------------------------------------------------ lectura
def load_paths(run_dir: Path) -> List[Dict[str, Any]]:
    """Un registro por camino: ``results.json`` final (no los ``results.attempt_*``) y su bundle si existe."""
    paths = []
    for results_path in sorted(run_dir.rglob("results.json")):
        results = json.loads(results_path.read_text(encoding="utf-8"))
        bundle_path = results_path.parent / "bundle_skeleton_first.json"
        bundle = json.loads(bundle_path.read_text(encoding="utf-8")) if bundle_path.exists() else None
        config = results.get("config") or {}
        paths.append({"dir": str(results_path.parent), "model": config.get("model"), "objective_id": config.get("objective_id"),
                      "results": results, "bundle": bundle})
    return paths


def _nodes(results: Dict[str, Any]) -> List[Dict[str, Any]]:
    return ((results.get("skeleton_first") or {}).get("materialization") or {}).get("per_node") or []


def node_first_pass(results: Dict[str, Any]) -> Dict[str, int]:
    nodes = _nodes(results)
    clean = sum(1 for n in nodes if n.get("status") == "SUCCEEDED" and not (n.get("metrics") or {}).get("failed_attempts"))
    return {"nodes": len(nodes), "first_pass": clean}


def calls(results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Cada llamada con su salida y motivo de cierre: el máximo aceptado de cada fase y cada intento fallido."""
    out = []
    phases = [("esqueleto", (results.get("skeleton") or {}).get("metrics") or {})]
    phases += [(f"nodo {n.get('node_id')}", n.get("metrics") or {}) for n in _nodes(results)]
    for phase, metrics in phases:
        if metrics.get("max_call_completion_tokens") is not None:
            reasons = metrics.get("finish_reasons") or []
            out.append({"phase": phase, "completion_tokens": int(metrics["max_call_completion_tokens"]),
                        "truncated": bool(metrics.get("truncated_calls")), "finish_reasons": reasons})
        for attempt in metrics.get("failed_attempts") or []:
            out.append({"phase": f"{phase} (intento fallido)", "completion_tokens": int(attempt.get("completion_tokens") or 0),
                        "truncated": bool(attempt.get("truncated")), "finish_reasons": [attempt.get("finish_reason")]})
    return out


def error_category(message: str) -> str:
    """Categoría de un error de validación (`SM-S5`), para la regla cuando falla P6-1 o P6-2."""
    text = message.lower()
    if "json" in text:
        return "json"
    if any(key in text for key in ("at most", "como máximo", "el máximo es", "too_long", "too long")):
        return "limite"
    if any(key in text for key in ("bloque", "blocks", "block_id", "secuencia")):
        return "bloques"
    if any(key in text for key in ("field required", "input should", "validation error", "extra inputs", "esquema")):
        return "esquema"
    return "otro"


def validation_errors(results: Dict[str, Any]) -> List[str]:
    errors = []
    for node in _nodes(results):
        for attempt in (node.get("metrics") or {}).get("failed_attempts") or []:
            errors.extend(str(e) for e in attempt.get("errors") or [])
    return errors


# ------------------------------------------------------------------ contenido
def _blocks(bundle: Dict[str, Any]) -> Iterable[tuple]:
    for node in bundle.get("nodes") or []:
        for artifact in node.get("artifacts") or []:
            blocks = (artifact.get("content_payload") or {}).get("blocks") or []
            yield artifact, blocks


def block_kinds(bundle: Dict[str, Any]) -> Counter:
    kinds: Counter = Counter()
    for _, blocks in _blocks(bundle):
        for block in blocks:
            kind = block.get("kind")
            if kind == "VISUAL":
                kinds[(block.get("spec") or {}).get("kind") or "CARTESIAN_PLOT"] += 1
            elif kind == "MEDIA":
                kinds[f"MEDIA:{block.get('media_kind')}"] += 1
            else:
                kinds[kind] += 1
    return kinds


def observed_limits(bundle: Dict[str, Any]) -> Dict[str, int]:
    """Máximo observado de cada límite numérico en un bundle."""
    seen = {name: 0 for name in LIMITS}

    def bump(name: str, value: float) -> None:
        seen[name] = max(seen[name], int(value))

    for _, blocks in _blocks(bundle):
        bump("blocks_per_artifact", len(blocks))
        for block in blocks:
            kind = block.get("kind")
            if kind == "TEXT":
                bump("text_block_chars", len(block.get("text") or ""))
            elif kind == "STEPS":
                steps = block.get("steps") or []
                bump("steps_per_block", len(steps))
                bump("final_answer_chars", len(block.get("final_answer") or ""))
                for step in steps:
                    bump("step_label_chars", len(step.get("label") or ""))
                    bump("step_text_chars", len(step.get("text") or ""))
                    bump("step_expression_chars", len(step.get("expression") or ""))
            elif kind == "VISUAL":
                spec = block.get("spec") or {}
                if spec.get("kind") == "NUMBER_LINE" and spec.get("tick_step"):
                    bump("number_line_ticks", (spec["x_max"] - spec["x_min"]) / spec["tick_step"])
                    for part, name in (("points", "number_line_points"), ("intervals", "number_line_intervals"), ("jumps", "number_line_jumps")):
                        bump(name, len(spec.get(part) or []))
                elif spec.get("kind") == "BLOCK_DIAGRAM":
                    bump("diagram_nodes", len(spec.get("nodes") or []))
                    bump("diagram_edges", len(spec.get("edges") or []))
                    for node in spec.get("nodes") or []:
                        bump("diagram_node_label_chars", len(node.get("label") or ""))
                    for edge in spec.get("edges") or []:
                        bump("diagram_edge_label_chars", len(edge.get("label") or ""))
    return seen


# ------------------------------------------------------------------ resumen
def summarize(paths: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    per_model: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
        "paths": 0, "valid_paths": 0, "path_first_pass": 0, "nodes": 0, "node_first_pass": 0,
        "costs": [], "unknown_cost_paths": 0, "error_categories": Counter(),
    })
    coverage: Counter = Counter()
    kinds_by_model: Dict[str, Counter] = defaultdict(Counter)
    all_calls, limit_max, errors = [], {name: 0 for name in LIMITS}, []
    for path in paths:
        model, results = path["model"], path["results"]
        stats = per_model[model]
        stats["paths"] += 1
        valid = bool((results.get("skeleton_first") or {}).get("ok"))
        stats["valid_paths"] += valid
        fp = node_first_pass(results)
        stats["nodes"] += fp["nodes"]
        stats["node_first_pass"] += fp["first_pass"]
        stats["path_first_pass"] += bool(valid and fp["nodes"] and fp["first_pass"] == fp["nodes"])
        cost = recorded_cost_usd(results)
        if cost is None:
            stats["unknown_cost_paths"] += 1
        else:
            stats["costs"].append(cost)
        for message in validation_errors(results):
            stats["error_categories"][error_category(message)] += 1
            errors.append({"model": model, "category": error_category(message), "message": message[:300]})
        for call in calls(results):
            all_calls.append({"model": model, "objective_id": path["objective_id"], **call})
        if valid and path["bundle"]:
            kinds = block_kinds(path["bundle"])
            coverage.update(kinds)
            kinds_by_model[model].update(kinds)
            for name, value in observed_limits(path["bundle"]).items():
                limit_max[name] = max(limit_max[name], value)

    models = {}
    bank_estimate = 0.0
    for model, stats in sorted(per_model.items(), key=lambda pair: str(pair[0])):
        rate = round(stats["node_first_pass"] / stats["nodes"], 4) if stats["nodes"] else None
        mean_cost = statistics.fmean(stats["costs"]) if stats["costs"] else None
        bank_estimate += (mean_cost or 0.0) * BANK_PATHS_PER_MODEL
        models[model] = {
            "paths": stats["paths"],
            "valid_paths": stats["valid_paths"],
            "p6_1_pass": stats["valid_paths"] >= MIN_VALID_PATHS,
            "nodes": stats["nodes"],
            "node_first_pass": stats["node_first_pass"],
            "node_first_pass_rate": rate,
            "p6_2_pass": rate is not None and rate >= MIN_NODE_FIRST_PASS,
            "path_first_pass_sm_p1": stats["path_first_pass"],
            "mean_cost_per_path_usd": None if mean_cost is None else round(mean_cost, 6),
            "unknown_cost_paths": stats["unknown_cost_paths"],
            "error_categories": dict(stats["error_categories"]),
            "kinds": dict(kinds_by_model[model]),
        }

    limit_tokens = int(OUTPUT_CAP_TOKENS * MAX_CALL_FRACTION)
    largest = max(all_calls, key=lambda c: c["completion_tokens"], default=None)
    truncated = [c for c in all_calls if c["truncated"] or any(str(r).lower() in ("length", "max_tokens") for r in c["finish_reasons"])]
    spend = round(sum(sum(per_model[m]["costs"]) for m in per_model), 6)
    incomplete = {m: d["paths"] for m, d in models.items() if d["paths"] != PATHS_PER_FINALIST}
    failing_models = [m for m, d in models.items() if not (d["p6_1_pass"] and d["p6_2_pass"])]
    if incomplete:
        verdict = (f"piloto incompleto: se esperaban {PATHS_PER_FINALIST} caminos por finalista "
                   f"({', '.join(f'{m}: {n}' for m, n in sorted(incomplete.items(), key=lambda p: str(p[0])))}); P6-1 y P6-2 no se deciden")
    elif len(failing_models) >= 2:
        verdict = "problema de formato: aplicar las alternativas a todos los modelos y repetir el piloto"
    elif failing_models:
        verdict = "revisar los errores de validación del finalista que falla"
    else:
        verdict = "P6-1 y P6-2 se cumplen"
    return {
        "plan": "PLAN-block-artifacts.md, fase 6 (B-D15); umbrales aprobados el 2026-11-03",
        "expected_paths_per_finalist": PATHS_PER_FINALIST,
        "per_model": models,
        "p6_3": {"required": list(REQUIRED_KINDS), "counts": {k: coverage.get(k, 0) for k in REQUIRED_KINDS},
                 "missing": [k for k in REQUIRED_KINDS if not coverage.get(k)], "other_kinds": {k: v for k, v in coverage.items() if k not in REQUIRED_KINDS}},
        "p6_4": {"limit_tokens": limit_tokens, "largest_call": largest, "calls_over_limit": [c for c in all_calls if c["completion_tokens"] > limit_tokens],
                 "truncated_calls": truncated, "pass": bool(all_calls) and not truncated and all(c["completion_tokens"] <= limit_tokens for c in all_calls)},
        "p6_5": {"pilot_spend_usd": spend, "pilot_cap_usd": PILOT_SPEND_CAP_USD, "pass": spend <= PILOT_SPEND_CAP_USD,
                 "bank_estimate_usd": round(bank_estimate, 4), "bank_cap_rule_usd": round(2 * bank_estimate, 4),
                 "bank_cap_agreed_usd": BANK_GENERATION_CAP_USD, "bank_cap_needs_reapproval": 2 * bank_estimate > BANK_GENERATION_CAP_USD},
        "b_o2_limits": {name: {"limit": LIMITS[name], "observed_max": limit_max[name],
                               "near_limit": limit_max[name] >= LIMIT_WARNING_FRACTION * LIMITS[name]} for name in LIMITS},
        "limit_errors": [e for e in errors if e["category"] == "limite"],
        "format_rule": {"complete": not incomplete, "failing_models": failing_models, "verdict": verdict},
    }


def render_markdown(summary: Dict[str, Any]) -> str:
    def mark(ok: bool) -> str:
        return "cumple" if ok else "**no cumple**"

    lines = ["# Piloto de la fase 6: umbrales", "", f"{summary['plan']}. El piloto no compara modelos.", "",
             "| Finalista | Caminos válidos (P6-1) | Primera pasada por nodo (P6-2) | SM-P1 (caminos) | Costo medio por camino |",
             "| :--- | :--- | :--- | ---: | ---: |"]
    for model, d in summary["per_model"].items():
        rate = "—" if d["node_first_pass_rate"] is None else f"{d['node_first_pass_rate']:.2f}"
        cost = "—" if d["mean_cost_per_path_usd"] is None else f"{d['mean_cost_per_path_usd']:.4f}"
        lines.append(f"| {model} | {d['valid_paths']}/{d['paths']} ({mark(d['p6_1_pass'])}) | {d['node_first_pass']}/{d['nodes']} = {rate} "
                     f"({mark(d['p6_2_pass'])}) | {d['path_first_pass_sm_p1']}/{d['paths']} | {cost} |")
    p3, p4, p5 = summary["p6_3"], summary["p6_4"], summary["p6_5"]
    largest = p4["largest_call"] or {}
    lines += ["", f"**Regla de formato:** {summary['format_rule']['verdict']}.", "",
              f"**P6-3 cobertura** ({mark(not p3['missing'])}): " + ", ".join(f"{k} {v}" for k, v in p3["counts"].items())
              + (f". Faltan: {', '.join(p3['missing'])}." if p3["missing"] else "."),
              f"**P6-4 margen** ({mark(p4['pass'])}): mayor salida {largest.get('completion_tokens', '—')} tokens "
              f"({largest.get('model', '—')}, {largest.get('phase', '—')}); límite {p4['limit_tokens']}; "
              f"{len(p4['truncated_calls'])} llamadas cortadas.",
              f"**P6-5 costo** ({mark(p5['pass'])}): gasto del piloto USD {p5['pilot_spend_usd']}; estimación del banco "
              f"USD {p5['bank_estimate_usd']}, tope por regla USD {p5['bank_cap_rule_usd']} frente a USD {p5['bank_cap_agreed_usd']}"
              + (" (requiere nueva aprobación)." if p5["bank_cap_needs_reapproval"] else "."),
              "", "| Límite (B-O2) | Provisional | Máximo observado |", "| :--- | ---: | ---: |"]
    for name, d in summary["b_o2_limits"].items():
        lines.append(f"| {name} | {d['limit']} | {d['observed_max']}{' (≥ 90 %)' if d['near_limit'] else ''} |")
    lines += ["", f"Errores de validación por un límite: {len(summary['limit_errors'])}."]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--markdown", type=Path, default=None)
    args = parser.parse_args()
    paths = load_paths(args.run_dir)
    if not paths:
        print(f"No hay results.json bajo {args.run_dir}.")
        return 1
    summary = summarize(paths)
    report = render_markdown(summary)
    print(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=list), encoding="utf-8")
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(report, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
