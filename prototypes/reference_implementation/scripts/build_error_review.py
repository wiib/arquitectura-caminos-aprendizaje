#!/usr/bin/env python3
"""
Revisión de errores de corrección de la selección de modelos (MODEL_SELECTION_PROTOCOL.md §6.3, v0.11; R8). Sin
llamadas a modelos.

1. ``build``: con los ítems y las salidas de los dos jueces, escribe en ``--output-dir`` la hoja de revisión
   (``hoja_revision.csv``), el cuadernillo con cada caso (``cuadernillo.md``) y la clave privada (``clave.json``). La
   hoja y el cuadernillo usan códigos neutros (R001…) sin modelo, brazo ni ruta; la clave no se abre hasta puntuar.
2. Un integrante revisa cada caso y completa ``decision`` (error, sin_error o dudoso), ``motivo`` y ``revisor``; los
   dudosos los deciden ambos integrantes.
3. ``score``: comprueba la hoja y calcula `SM-P6` por camino y por modelo solo con los errores confirmados, más los
   casos revisados, confirmados y descartados por modelo y por fuente (juez o verificación determinista).

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/build_error_review.py build --items <items.jsonl> \
        --judge-dirs <salida_juez_1> <salida_juez_2> --seed 42 --output-dir <carpeta nueva>

    ../../.venv/bin/python scripts/build_error_review.py score --items <items.jsonl> \
        --judge-dirs <salida_juez_1> <salida_juez_2> --review-dir <carpeta> --output <sm_p6.json>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from judge.error_review import ReviewError, build_review, check_sheet, read_sheet, score, write_sheet  # noqa: E402
from judge.items import read_items  # noqa: E402

SHEET, BOOKLET, KEY = "hoja_revision.csv", "cuadernillo.md", "clave.json"


def load_judges(dirs: List[Path]) -> Dict[str, list]:
    """Juicios por juez; el nombre sale del manifiesto de ``run_judge.py`` (o de la carpeta, si falta)."""
    judges: Dict[str, list] = {}
    for directory in dirs:
        manifest_path = directory / "manifest.json"
        name = directory.name
        if manifest_path.exists():
            name = json.loads(manifest_path.read_text(encoding="utf-8")).get("judge") or name
        if name in judges:
            raise ReviewError(f"Dos carpetas son del mismo juez ({name}).")
        lines = (directory / "judgments.jsonl").read_text(encoding="utf-8").splitlines()
        judges[name] = [json.loads(line) for line in lines if line.strip()]
    return judges


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="Escribe la hoja, el cuadernillo y la clave.")
    build.add_argument("--items", type=Path, required=True)
    build.add_argument("--judge-dirs", type=Path, nargs="+", required=True)
    build.add_argument("--seed", type=int, required=True, help="Semilla del orden de los casos (se registra en la clave).")
    build.add_argument("--output-dir", type=Path, required=True)
    scoring = sub.add_parser("score", help="Comprueba la hoja completada y calcula SM-P6.")
    scoring.add_argument("--items", type=Path, required=True)
    scoring.add_argument("--judge-dirs", type=Path, nargs="+", required=True)
    scoring.add_argument("--review-dir", type=Path, required=True)
    scoring.add_argument("--check-only", action="store_true", help="Solo revisa la hoja, sin abrir la clave para puntuar.")
    scoring.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    try:
        items = read_items(args.items)
        judges = load_judges(args.judge_dirs)
        if args.command == "build":
            if args.output_dir.exists() and any(args.output_dir.iterdir()):
                print(f"{args.output_dir} ya tiene archivos; no se sobrescribe.")
                return 2
            review = build_review(items, judges, seed=args.seed)
            args.output_dir.mkdir(parents=True, exist_ok=True)
            write_sheet(review["rows"], args.output_dir / SHEET)
            (args.output_dir / BOOKLET).write_text(review["booklet"], encoding="utf-8")
            key = {"seed": args.seed, "judges": sorted(judges), "cases": review["key"]}
            (args.output_dir / KEY).write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")
            counts = review["counts"]
            print(f"{counts['verifiable']} artefactos verificables; {counts['to_review']} casos a revisión "
                  f"({counts['by_deterministic_only']} solo por la verificación determinista).")
            return 0

        key = json.loads((args.review_dir / KEY).read_text(encoding="utf-8"))
        rows = read_sheet(args.review_dir / SHEET)
        problems = check_sheet(rows, key["cases"])
        print(f"{len(rows)} filas; {'sin problemas' if not problems else f'{len(problems)} problemas'}.")
        for problem in problems:
            print(f"  - {problem}")
        if args.check_only or problems:
            return 0 if not problems else 1
        report = {"seed": key["seed"], "judges": key["judges"], **score(items, judges, key["cases"], rows)}
        for model, data in report["per_model"].items():
            print(f"{model}: SM-P6 {data['sm_p6']} ({data['confirmed_errors']} errores confirmados de {data['verifiable']} verificables; "
                  f"{data['reviewed']} revisados, {data['discarded']} descartados)")
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0
    except ReviewError as exc:
        print(f"Error: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
