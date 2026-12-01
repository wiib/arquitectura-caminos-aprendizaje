#!/usr/bin/env python3
"""Recalcula las métricas de reformulación T2 de Galaxy A21s y HONOR X7b desde los CSV.

Usa la misma definición temporal que las demás filas de la tabla de reformulación
(``timestamp_fin - timestamp_inicio``, EV-P9), sin dependencias externas.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from pathlib import Path

BUDGET_MS = 8_000

RUN_GROUPS: list[tuple[str, str, str, list[str]]] = [
    (
        "Galaxy A21s (3 710 MB)",
        "Bonsai 2 2B",
        "CPU",
        ["data/results/edge_t2_smoke_galaxy_a21s_2026-11-08/edge_bench_ejercicios_20261108_183539.csv"],
    ),
    (
        "Galaxy A21s (3 710 MB)",
        "Gemma 4 E2B",
        "CPU",
        ["data/results/edge_t2_smoke_gemma_galaxy_a21s_2026-11-08/edge_bench_ejercicios_20261108_185450.csv"],
    ),
    (
        "HONOR X7b (7 656 MB)",
        "Bonsai 2 2B",
        "CPU",
        [
            "data/results/edge_t2_v4_honor_x7b_2026-11-08/edge_bench_bundle_20261108_164503.csv",
            "data/results/edge_t2_v4_honor_x7b_2026-11-08/edge_bench_ejercicios_20261108_164759.csv",
        ],
    ),
    (
        "HONOR X7b (7 656 MB)",
        "Gemma 4 E2B",
        "CPU",
        [
            "data/results/edge_t2_v4_honor_x7b_2026-11-08/edge_bench_bundle_20261108_165123.csv",
            "data/results/edge_t2_v4_honor_x7b_2026-11-08/edge_bench_ejercicios_20261108_165642.csv",
        ],
    ),
    (
        "HONOR X7b (7 656 MB)",
        "Gemma 4 E2B, GPU",
        "GPU",
        [
            "data/results/edge_t2_v4_honor_x7b_2026-11-08/edge_bench_bundle_20261108_170152.csv",
            "data/results/edge_t2_v4_honor_x7b_2026-11-08/edge_bench_ejercicios_20261108_170613.csv",
        ],
    ),
]


def summarize_edge_t2(repo_root: Path, budget_ms: int = BUDGET_MS) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for phone, model, backend, rel_files in RUN_GROUPS:
        rows: list[dict[str, str]] = []
        for rel in rel_files:
            with (repo_root / rel).open(encoding="utf-8", newline="") as fh:
                for row in csv.DictReader(fh):
                    if row.get("es_warmup", "").lower() == "true":
                        continue
                    rows.append(row)

        durations_ms = [int(r["timestamp_fin"]) - int(r["timestamp_inicio"]) for r in rows]
        accepted = sum(1 for r in rows if r.get("guardrails_ok", "").lower() == "true")
        within_budget = sum(1 for d in durations_ms if d <= budget_ms)
        has_text = any((r.get("respuesta_generada") or "").strip() for r in rows)
        peak_ram = max(int(r["ram_pico_mb"]) for r in rows if r.get("ram_pico_mb"))
        median_ms = statistics.median(durations_ms)
        out.append(
            {
                "phone": phone,
                "model": model,
                "backend": backend,
                "cases": len(rows),
                "accepted": accepted,
                "within_8s": within_budget if has_text else 0,
                "median_ms": round(median_ms, 1),
                "median_s": round(median_ms / 1000.0, 1) if has_text else None,
                "peak_ram_mb": peak_ram,
            }
        )
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo-root", type=Path, default=Path("."), help="Raíz del repositorio.")
    ap.add_argument("--json", action="store_true", help="Emite la salida en formato JSON.")
    args = ap.parse_args()

    rows = summarize_edge_t2(args.repo_root.resolve())
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    print(f"{'Teléfono':<24} {'Modelo':<18} {'Casos':>5} {'Acept.':>6} {'<=8s':>5} {'Med. (s)':>9} {'RAM (MB)':>9}")
    print("-" * 82)
    for r in rows:
        med = f"{r['median_s']:.1f}" if r["median_s"] is not None else "sin texto"
        print(
            f"{r['phone']:<24} {r['model']:<18} {r['cases']:>5} "
            f"{r['accepted']:>6} {r['within_8s']:>5} {med:>9} {r['peak_ram_mb']:>9}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
