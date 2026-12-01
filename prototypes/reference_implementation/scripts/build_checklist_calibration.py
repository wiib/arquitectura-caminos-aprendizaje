#!/usr/bin/env python3
"""
Conjunto de calibración por defectos sembrados de la lista de verificación (thesis/QUALITY_CHECKLIST.md §3; V-07).
Sin llamadas a modelos.

Dos pasos:

- ``preview``: aplica las reglas nuevas a nodos que los autores ya vieron en `R4` y escribe los diffs para que las
  aprueben. Esos nodos nunca entran en la submuestra de las personas.
- ``build``: elige y siembra los 72 ítems, marca la submuestra de 40 de las personas y escribe la clave privada y
  las copias sembradas. La consola y el manifiesto solo muestran conteos.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/build_checklist_calibration.py preview \
        --run-dir ../../data/results/regenerated_sample_2026-10-26 \
        --r4-key ../../data/results/calibration_2026-10-26/privado/clave.json \
        --output-dir ../../data/results/checklist_rules_preview_<fecha>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from judge.calibration import CalibrationError, load_paths  # noqa: E402
from judge.checklist_calibration import (  # noqa: E402
    DEFECT_PLAN,
    NEW_VARIANTS,
    build_checklist_calibration,
    load_seen_nodes,
    preview_rules,
    verify_checklist_calibration,
)
from judge.items import discover_paths  # noqa: E402
from manual_skeleton_first_eval import _git_state, _now  # noqa: E402

DEFAULT_SEED = 20261028

RULES = {
    "foreign_artifact": "Dim. 1, grave (`A1`): un artefacto sin evaluación se reemplaza por uno del mismo tipo de otro objetivo de la misma asignatura.",
    "foreign_paragraph": "Dim. 1, leve (`A2`): un párrafo de otro objetivo se inserta tras el primer párrafo de un artefacto.",
    "vague_question": "Dim. 3, grave (`C3`): la última pregunta de una evaluación se reemplaza por una de 4 preguntas vagas fijas; las opciones no cambian.",
    "definition_removed": "Dim. 3, leve (`C2`): se elimina la oración que define un término («se llama», «se denomina», «se conoce como», «llamamos») si el término vuelve a aparecer.",
    "implausible_distractor": "Dim. 4, leve (`E7`): un distractor pasa a 100 veces la respuesta numérica, o se reemplaza por un distractor de otro objetivo.",
    "misconceptions_removed": "Dim. 5, grave (`M1`–`M3`): en un nodo sin evaluación se eliminan pistas, plantillas y oraciones que hablan de errores.",
    "intermediate_sign": "Dim. 7, grave (`K3`): un resultado intermedio de un ejemplo resuelto cambia de signo; el resultado final queda igual.",
    "unit_swap": "Dim. 7, leve (`K5`): una unidad tras un número se cambia por otra incorrecta (m/s² → m/s, kg → g, …).",
}

PREVIEW_README = """# Vista previa de las reglas de siembra de la lista de verificación

Paso de aprobación de `QC-3` ([`thesis/QUALITY_CHECKLIST.md`](../../../thesis/QUALITY_CHECKLIST.md) §3.1): cada
regla nueva aplicada a {per_variant} nodos que los autores ya vieron en la calibración de `R4`. Esos nodos nunca
entran en la submuestra que evalúan las personas, así que leer estos ejemplos no revela sus ítems.

- **Generado con:** `scripts/build_checklist_calibration.py preview`, semilla {seed}, código `{commit}`.
- **Qué revisar:** que el defecto exista (el ítem indicado debería fallar) y que el texto resultante se lea como un
  defecto real y no como un artificio evidente.
- **Decisión:** aprobar cada regla, ajustarla o descartarla. Si una regla cambia, la vista previa se vuelve a generar
  en un directorio nuevo.

Los diffs muestran el texto visible del nodo: `-` antes, `+` después.
"""


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(args):
    run_dir = args.run_dir.resolve()
    paths = load_paths(discover_paths(run_dir, ("skeleton_first", "one_shot")))
    if not paths:
        raise CalibrationError(f"No hay caminos con contenido persistido bajo {run_dir}.")
    return run_dir, paths, load_seen_nodes(args.r4_key, paths, root=run_dir)


def preview(args) -> int:
    run_dir, paths, seen = _load(args)
    examples = preview_rules(paths, root=run_dir, seed=args.seed, seen=seen, per_variant=args.per_variant)
    commit = _git_state().get("commit", "desconocido")
    lines = [PREVIEW_README.format(per_variant=args.per_variant, seed=args.seed, commit=commit)]
    for variant in NEW_VARIANTS:
        lines += ["", f"## `{variant}`", "", RULES[variant]]
        for number, example in enumerate((e for e in examples if e["variant"] == variant), start=1):
            if example["source"] is None:
                lines += ["", f"_{example['note']}._"]
                continue
            lines += ["", f"### Ejemplo {number} (`{example['source']}`)", "", "```diff", *example["diff"], "```"]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    shown = sum(1 for example in examples if example["source"])
    print(f"Vista previa: {shown} ejemplos de {len(NEW_VARIANTS)} reglas → {args.output_dir / 'README.md'}")
    return 0


def build(args) -> int:
    run_dir, paths, seen = _load(args)
    result = build_checklist_calibration(paths, root=run_dir, seed=args.seed, seen=seen)
    problems = verify_checklist_calibration(result, paths, root=run_dir, seen=seen)
    if problems:
        print("La autocomprobación falló:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    private = args.output_dir / "privado"
    _write_json(private / "clave.json", {"seed": args.seed, "items": result["key"], "shortfalls": result["shortfalls"]})
    for code, bundle in result["bundles"].items():
        _write_json(private / "bundles" / f"{code}.json", bundle)
    counts = {"items": len(result["key"]), "human_subsample": sum(entry["human_subsample"] for entry in result["key"])}
    _write_json(
        args.output_dir / "manifest.json",
        {
            "schema_version": 1,
            "created_at": _now(),
            "code": _git_state(),
            "seed": args.seed,
            "run_dir": str(run_dir),
            "r4_key": _sha256(args.r4_key),
            "defect_plan": [list(row) for row in DEFECT_PLAN],
            "counts": counts,
            "private_files": {path.relative_to(args.output_dir).as_posix(): _sha256(path) for path in sorted(private.rglob("*.json"))},
        },
    )
    print(f"Conjunto: {counts['items']} ítems, {counts['human_subsample']} en la submuestra de las personas; autocomprobación superada → {args.output_dir}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("preview", "build"):
        command = sub.add_parser(name)
        command.add_argument("--run-dir", type=Path, required=True)
        command.add_argument("--r4-key", type=Path, required=True, help="privado/clave.json de la calibración de R4.")
        command.add_argument("--output-dir", type=Path, required=True)
        command.add_argument("--seed", type=int, default=DEFAULT_SEED)
        if name == "preview":
            command.add_argument("--per-variant", type=int, default=2)
    args = parser.parse_args()
    if args.output_dir.exists():
        print(f"Ya existe {args.output_dir}; use un directorio nuevo.", file=sys.stderr)
        return 2
    try:
        return preview(args) if args.command == "preview" else build(args)
    except CalibrationError as error:
        print(f"No se pudo construir: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
