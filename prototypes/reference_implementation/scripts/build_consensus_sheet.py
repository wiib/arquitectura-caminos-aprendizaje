#!/usr/bin/env python3
"""
Construye la hoja de conciliación de los dos evaluadores (MODEL_SELECTION_PROTOCOL.md §6.4, v0.10). Sin llamadas
a modelos.

Lee solo las hojas independientes (ni la clave ni los juicios) y escribe un CSV con una fila por ítem y dimensión:
las puntuaciones y comentarios de ambos, ``discutir`` (``no`` si coincidieron, con el consenso ya fijado; ``sí`` si
difieren) y las columnas ``consenso`` y ``motivo`` para la sesión. La salida por consola solo muestra conteos.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/build_consensus_sheet.py --items <items.jsonl> \
        --human-ratings <evaluador_1.csv> <evaluador_2.csv> --output <consenso.csv>
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from judge.analysis import check_human_ratings, consensus_sheet  # noqa: E402
from judge.items import read_items  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--items", type=Path, required=True, help="Solo se usa para revisar que las hojas estén completas.")
    parser.add_argument("--human-ratings", type=Path, nargs=2, required=True, help="Las dos hojas independientes.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    check = check_human_ratings(read_items(args.items), args.human_ratings)
    if check["problems"] or len(check["raters"]) != 2:
        for problem in check["problems"]:
            print(f"  - {problem}")
        print("No se construye la hoja: se necesitan las dos hojas completas.")
        return 1
    if args.output.exists():
        print(f"{args.output} ya existe; no se sobrescribe.")
        return 2

    sheet = consensus_sheet(args.human_ratings)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig: la hoja se abre en un editor de planillas.
    with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=sheet["fields"])
        writer.writeheader()
        writer.writerows(sheet["rows"])

    to_discuss = Counter(row["dimension"] for row in sheet["rows"] if row["discutir"] == "sí")
    print(f"{len(sheet['rows'])} filas; {sum(to_discuss.values())} por discutir.")
    for dimension in sorted(to_discuss, key=int):
        print(f"  Dimensión {dimension}: {to_discuss[dimension]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
