#!/usr/bin/env python3
"""
Construye los ítems de juicio de una corrida (MODEL_SELECTION_PROTOCOL.md §6.1–§6.2). Sin llamadas a modelos.

Lee los caminos con contenido persistido (``bundle_*.json`` y ``rag_context.json`` junto a cada
``results.json``), elige una repetición por objetivo, modelo y brazo con semilla fija y escribe
``items.jsonl``: un ítem por nodo y uno por camino. Comprueba que el texto visible para el juez no contenga el
modelo ni el brazo.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/build_judge_items.py \
        --run-dir ../../data/results/model_selection_<fecha> --output ../../data/results/judge_<fecha>/items.jsonl
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from judge.items import build_items, discover_paths, leaked_metadata, select_one_repetition, write_items  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--arms", nargs="+", default=["skeleton_first"], choices=["skeleton_first", "one_shot"])
    parser.add_argument("--seed", type=int, default=20261025, help="Semilla de la repetición elegida por objetivo y modelo.")
    parser.add_argument("--all-repetitions", action="store_true", help="Incluye todas las repeticiones (no es el diseño §6.1).")
    args = parser.parse_args()

    if args.output.exists():
        print(f"Ya existe {args.output}; use un archivo nuevo.", file=sys.stderr)
        return 2
    paths = discover_paths(args.run_dir, args.arms)
    if not paths:
        print(f"No hay caminos con contenido persistido bajo {args.run_dir}.", file=sys.stderr)
        return 2
    selected = paths if args.all_repetitions else select_one_repetition(paths, seed=args.seed)
    items = build_items(selected, root=args.run_dir)
    leaks = {item["item_id"]: leaked_metadata(item) for item in items if leaked_metadata(item)}
    if leaks:
        print(f"El texto visible filtra metadatos: {leaks}", file=sys.stderr)
        return 1
    write_items(items, args.output)
    print(
        f"{len(selected)} caminos, {sum(i['kind'] == 'node' for i in items)} ítems de nodo y "
        f"{sum(i['kind'] == 'path' for i in items)} de camino → {args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
