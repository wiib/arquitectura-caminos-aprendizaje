#!/usr/bin/env python3
"""
Agrega los juicios de un juez y, si se dan puntuaciones humanas, calcula la puerta de calibración
(MODEL_SELECTION_PROTOCOL.md §6.1, §6.3, §6.4). Sin llamadas a modelos.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/analyze_judgments.py --items <items.jsonl> --judge-dir <salida de run_judge> \
        [--human-ratings <evaluador_1.csv> <evaluador_2.csv>] --output <análisis.json>

    # Solo revisar las hojas, sin leer al juez ni mostrar puntuaciones:
    ../../.venv/bin/python scripts/analyze_judgments.py --items <items.jsonl> --check-ratings \
        --human-ratings <evaluador_1.csv> [<evaluador_2.csv>]

    # Puerta contra el consenso de la conciliación (v0.10; hoja de ``build_consensus_sheet.py``):
    ../../.venv/bin/python scripts/analyze_judgments.py --items <items.jsonl> --judge-dir <salida de run_judge> \
        --human-ratings <evaluador_1.csv> <evaluador_2.csv> --consensus <consenso.csv> --output <análisis.json>

Cada hoja humana tiene columnas ``item_id, rater, dimension, score`` (una por evaluador, sin combinarlas). La
puerta solo se calcula si las hojas de al menos dos evaluadores están completas. Cada juez se analiza por
separado; la combinación de dos jueces depende de qué dimensiones pasó cada uno (§6.1) y se hace al reportar.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from judge.analysis import calibration, check_consensus, check_human_ratings, read_consensus, read_human_ratings, summarize  # noqa: E402
from judge.items import read_items  # noqa: E402


def _report_ratings_check(check: dict) -> bool:
    """Imprime la revisión de las hojas; ``True`` si no hay problemas."""
    for rater in check["raters"]:
        print(f"{rater}: {check['complete'].get(rater, 0)}/{check['expected']} filas completas")
    for problem in check["problems"]:
        print(f"  - {problem}")
    return not check["problems"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument("--judge-dir", type=Path, default=None)
    parser.add_argument("--human-ratings", type=Path, nargs="+", default=None, help="Una hoja por evaluador.")
    parser.add_argument("--check-ratings", action="store_true", help="Solo revisa las hojas humanas y termina.")
    parser.add_argument("--consensus", type=Path, default=None, help="Hoja de conciliación; la puerta se decide contra el consenso.")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    if args.check_ratings and not args.human_ratings:
        parser.error("--check-ratings exige --human-ratings")
    if not args.check_ratings and args.judge_dir is None:
        parser.error("--judge-dir es obligatorio salvo con --check-ratings")
    if args.consensus and not args.human_ratings:
        parser.error("--consensus exige --human-ratings")

    items = read_items(args.items)
    if args.human_ratings:
        check = check_human_ratings(items, args.human_ratings)
        ok = _report_ratings_check(check)
        if args.consensus:
            problems = check_consensus(items, args.consensus, args.human_ratings)
            print(f"{args.consensus.name}: {'sin problemas' if not problems else f'{len(problems)} problemas'}")
            for problem in problems:
                print(f"  - {problem}")
            ok = ok and not problems
        if args.check_ratings:
            return 0 if ok else 1
        if not ok or len(check["raters"]) < 2:
            print("No se calcula la puerta: se necesitan las hojas completas de al menos dos evaluadores"
                  + (" y la hoja de conciliación completa." if args.consensus else "."))
            return 1

    judgments = [json.loads(line) for line in (args.judge_dir / "judgments.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    manifest = json.loads((args.judge_dir / "manifest.json").read_text(encoding="utf-8"))
    report = {
        "judge": manifest.get("judge"),
        "model": (manifest.get("config") or {}).get("model"),
        "prompts": manifest.get("prompts"),
        "unresolved": len(manifest.get("unresolved") or []),
        **summarize(items, judgments),
    }
    if args.human_ratings:
        consensus = read_consensus(args.consensus) if args.consensus else None
        report["calibration"] = calibration(items, judgments, read_human_ratings(args.human_ratings), consensus)
        for dimension, data in report["calibration"]["dimensions"].items():
            icc = data["judge_consensus"] if consensus is not None else data["judge_human_mean"]
            shown = f"{icc['icc']} [{icc['ci95_low']}, {icc['ci95_high']}]" if icc else "sin datos"
            label = "juez–consenso" if consensus is not None else "juez–humanos"
            print(f"Dimensión {dimension}: ICC {label} {shown}; puerta: {data['gate_icc']}")
        print(f"Detección de errores sembrados: {report['calibration']['seeded_detection']}; puerta: {report['calibration']['gate_detection']}")
    print(f"Caminos: {len(report['paths'])}; desacuerdos determinista–juez: {len(report['correctness']['disagreements'])}; "
          f"sesgo de longitud (Spearman): {report['length_bias_spearman']}")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
