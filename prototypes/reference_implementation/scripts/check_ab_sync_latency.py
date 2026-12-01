#!/usr/bin/env python3
"""Comprueba la latencia por petición síncrona frente al límite de 60 s en la comparación A/B.

Lee en solo lectura ``data/results/ab_2026-10-22_paired_selection.json`` y los
``results.json`` de cada par seleccionado, resolviendo rutas relativas a la raíz
del repositorio aunque el manifiesto registre rutas absolutas del equipo original.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

DEFAULT_SELECTION = Path("data/results/ab_2026-10-22_paired_selection.json")
LIMIT_MS = 60_000


def _resolve_result_path(raw_path: str, repo_root: Path) -> Path:
    candidate = Path(raw_path)
    if candidate.exists():
        return candidate
    marker = "data/results/"
    if marker in raw_path:
        rel = raw_path[raw_path.index(marker) :]
        resolved = repo_root / rel
        if resolved.exists():
            return resolved
    raise FileNotFoundError(f"No se encontró el archivo de resultados: {raw_path}")


def check_sync_latencies(selection_path: Path, repo_root: Path, limit_ms: int = LIMIT_MS) -> dict[str, object]:
    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    pairs = selection.get("selected", selection.get("pairs", []))

    skeleton_wall: list[tuple[int, str]] = []
    skeleton_gen: list[tuple[int, str]] = []
    node_wall: list[tuple[int, str]] = []
    node_gen: list[tuple[int, str]] = []

    for entry in pairs:
        raw = entry["results_path"] if isinstance(entry, dict) else str(entry)
        path = _resolve_result_path(raw, repo_root)
        data = json.loads(path.read_text(encoding="utf-8"))
        tag = f"{data['config']['objective_id']}/{data['run_id']}"

        sf = data["skeleton_first"]
        skel = sf["skeleton"]
        skeleton_wall.append((int(skel["wall_ms"]), tag))
        skeleton_gen.append((int(skel["metrics"]["total_generation_time_ms"]), tag))

        for node in sf["materialization"]["per_node"]:
            node_tag = f"{tag}/{node['node_id']}"
            node_wall.append((int(node["wall_ms"]), node_tag))
            node_gen.append((int(node["metrics"]["total_generation_time_ms"]), node_tag))

    max_skel_wall = max(skeleton_wall)
    max_skel_gen = max(skeleton_gen)
    max_node_wall = max(node_wall)
    max_node_gen = max(node_gen)

    return {
        "pairs_checked": len(pairs),
        "nodes_checked": len(node_wall),
        "limit_ms": limit_ms,
        "skeleton_max_wall_ms": max_skel_wall[0],
        "skeleton_max_wall_case": max_skel_wall[1],
        "skeleton_max_gen_ms": max_skel_gen[0],
        "node_max_wall_ms": max_node_wall[0],
        "node_max_wall_case": max_node_wall[1],
        "node_max_gen_ms": max_node_gen[0],
        "all_under_limit": max_skel_wall[0] <= limit_ms and max_node_wall[0] <= limit_ms,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selection", type=Path, default=DEFAULT_SELECTION, help="JSON de pares seleccionados.")
    ap.add_argument("--repo-root", type=Path, default=Path("."), help="Raíz del repositorio.")
    ap.add_argument("--limit-ms", type=int, default=LIMIT_MS, help="Umbral en milisegundos (por defecto 60 000).")
    ap.add_argument("--json", action="store_true", help="Emite la salida en formato JSON.")
    args = ap.parse_args()

    summary = check_sync_latencies(args.selection, args.repo_root.resolve(), args.limit_ms)
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    print(f"Pares comprobados: {summary['pairs_checked']} ({summary['nodes_checked']} nodos)")
    print(
        f"Esqueleto máx.: {summary['skeleton_max_wall_ms']} ms "
        f"(gen={summary['skeleton_max_gen_ms']} ms, caso={summary['skeleton_max_wall_case']})"
    )
    print(
        f"Nodo máx.:      {summary['node_max_wall_ms']} ms "
        f"(gen={summary['node_max_gen_ms']} ms, caso={summary['node_max_wall_case']})"
    )
    print(f"Todas las peticiones <= {summary['limit_ms']} ms: {summary['all_under_limit']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
