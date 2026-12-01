#!/usr/bin/env python3
"""
Construye el conjunto de calibración del juez con errores sembrados (MODEL_SELECTION_PROTOCOL.md §6.4; R4).
Sin llamadas a modelos.

Lee la muestra regenerada (``bundle_*.json`` y ``rag_context.json`` junto a cada ``results.json``), elige 6
caminos y 24 nodos, siembra 7 errores con semilla fija y escribe:

- ``hojas/``: un cuadernillo en Markdown y un CSV por evaluador, con códigos neutros y orden propio;
- ``privado/``: ``items.jsonl`` para el juez y el análisis, ``clave.json`` y los bundles sembrados;
- ``manifest.json`` y ``README.md`` sin información de las semillas.

La salida por consola solo muestra conteos: los evaluadores son los autores y no deben conocer las semillas.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/build_calibration_set.py \
        --run-dir ../../data/results/regenerated_sample_2026-10-26 --output-dir ../../data/results/calibration_<fecha>
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from judge.calibration import RATERS, CalibrationError, build_calibration, load_paths, rating_booklet, verify_calibration  # noqa: E402
from judge.items import discover_paths, write_items  # noqa: E402
from judge.prompts import judge_prompt_fingerprints  # noqa: E402
from manual_skeleton_first_eval import _git_state, _now  # noqa: E402

README = """# Conjunto de calibración del juez

Instrumento de la puerta de calibración de `MODEL_SELECTION_PROTOCOL.md` §6.4 (`R4`), construido con
`scripts/build_calibration_set.py` a partir de `{run_dir}`.

- **Evaluadores:** abra solo `hojas/`. Cada evaluador puntúa su cuadernillo (`{rater_files}`) y completa su CSV
  por separado, sin ver al juez ni las puntuaciones del otro.
- **No abra `privado/`** hasta que ambos CSV estén completos: contiene la clave de los errores sembrados y los
  ítems con metadatos.
- **Contenido:** {paths} ítems de camino y {nodes} de nodo con códigos neutros `CAL-xx`. Algunos nodos llevan
  errores sembrados por el script; su número y ubicación están solo en la clave.
- **Análisis:** `scripts/analyze_judgments.py --items privado/items.jsonl --judge-dir <salida del juez>
  --human-ratings <CSV combinado>`.
"""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261026, help="Semilla de la selección y de las semillas de error.")
    args = parser.parse_args()

    run_dir, output_dir = args.run_dir.resolve(), args.output_dir.resolve()
    if output_dir.exists():
        print(f"Ya existe {output_dir}; use un directorio nuevo.", file=sys.stderr)
        return 2
    discovered = discover_paths(run_dir, ("skeleton_first", "one_shot"))
    if not discovered:
        print(f"No hay caminos con contenido persistido bajo {run_dir}.", file=sys.stderr)
        return 2
    try:
        result = build_calibration(load_paths(discovered), root=run_dir, seed=args.seed)
    except CalibrationError as error:
        print(f"No se pudo construir el conjunto: {error}", file=sys.stderr)
        return 1
    problems = verify_calibration(result)
    if problems:
        print("La autocomprobación falló:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    private = output_dir / "privado"
    write_items(result["items"], private / "items.jsonl")
    _write_json(private / "clave.json", {"seed": args.seed, "items": result["key"]})
    for code, bundle in result["seeded_bundles"].items():
        _write_json(private / "bundles" / f"{code}.json", bundle)

    for rater in RATERS:
        booklet, rows = rating_booklet(result["items"], rater=rater, seed=args.seed)
        (output_dir / "hojas").mkdir(parents=True, exist_ok=True)
        (output_dir / "hojas" / f"{rater}.md").write_text(booklet, encoding="utf-8")
        with (output_dir / "hojas" / f"{rater}.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["item_id", "rater", "dimension", "score", "comentario"])
            writer.writeheader()
            writer.writerows(rows)

    sources = sorted({path["bundle_path"] for path in discovered} | {path["rag_path"] for path in discovered})
    counts = {kind: sum(item["kind"] == kind for item in result["items"]) for kind in ("node", "path")}
    _write_json(
        output_dir / "manifest.json",
        {
            "schema_version": 1,
            "created_at": _now(),
            "code": _git_state(),
            "seed": args.seed,
            "run_dir": str(run_dir),
            "source_files": {path.relative_to(run_dir).as_posix(): _sha256(path) for path in sources},
            "prompts": judge_prompt_fingerprints(),
            "raters": list(RATERS),
            "counts": counts,
            "private_files": {
                path.relative_to(output_dir).as_posix(): _sha256(path) for path in sorted(private.rglob("*.json*"))
            },
        },
    )
    (output_dir / "README.md").write_text(
        README.format(
            run_dir=run_dir.relative_to(ROOT.parents[1]).as_posix() if run_dir.is_relative_to(ROOT.parents[1]) else run_dir,
            rater_files="`, `".join(f"hojas/{rater}.md" for rater in RATERS),
            paths=counts["path"],
            nodes=counts["node"],
        ),
        encoding="utf-8",
    )
    print(
        f"Conjunto de calibración: {counts['path']} ítems de camino y {counts['node']} de nodo; "
        f"autocomprobación superada; cuadernillos para {len(RATERS)} evaluadores → {output_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
