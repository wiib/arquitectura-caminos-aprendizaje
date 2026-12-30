#!/usr/bin/env python3
"""
Datos y borrador SVG de la figura ``F-14``: recorridos de los tres perfiles en un camino (PLAN-simulacion-perfiles-sinteticos.md).

Lee ``trazas.csv`` de la simulación (solo la configuración por defecto) y el paquete del camino, y escribe:

- ``datos_f14.csv``: por perfil y nodo, porcentaje de estudiantes que lo visitan, que llegan a él por remediación, que
  reciben ahí el ejemplo resuelto y que terminan en él;
- ``f14_recorridos_perfiles.svg``: borrador de 160 mm con un panel por perfil, para pulirlo en VectorCraft y exportarlo
  a ``thesis/manuscript/img/`` como las demás figuras.

No recalcula la simulación ni llama a ningún modelo.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/export_simulation_figure.py \
        --traces ../../data/results/simulacion_perfiles_2026-12-21/trazas.csv \
        --bundle ../../data/results/simulacion_caminos_luna_2026-12-20/math-algebraic-language-8no/run_1/bundle_skeleton_first.json \
        --path-id math-algebraic-language-8no/run_1 --out ../../data/results/simulacion_perfiles_figure_2026-12-21
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple
from xml.sax.saxutils import escape

PROFILE_LABELS = {
    "P1": "P1 · Dominio previo",
    "P2": "P2 · Aprende con práctica",
    "P3": "P3 · Dificultad persistente",
}
DATA_COLUMNS = [
    "profile", "node_id", "node_type", "has_question", "title", "origin_node_id", "students",
    "visited_pct", "sent_by_remediation_pct", "worked_example_pct", "ended_here_pct",
]

# Estilo del taller de figuras (thesis/figures/LEEME.md): un acento, gris para lo demás, texto de 8 pt, sin leyenda.
MM = 72 / 25.4
WIDTH_MM = 160
ACCENT = "#E46C0A"
GREY = "#7F7F7F"
LIGHT = "#D9D9D9"
TEXT = "#262626"
FONT = "Arial, Liberation Sans, sans-serif"


def _has_question(node: Dict[str, Any]) -> bool:
    return any((a.get("content_payload") or {}).get("assessment_rubric") for a in node.get("artifacts", []))


def figure_data(traces_path: Path, bundle: Dict[str, Any], path_id: str) -> List[Dict[str, Any]]:
    nodes = bundle["nodes"]
    origin = {
        e["target_node_id"]: e["source_node_id"] for e in bundle["edges"] if e["edge_type"] == "REMEDIATION_BRANCH"
    }
    visited: Dict[Tuple[str, str], set] = defaultdict(set)
    sent: Dict[Tuple[str, str], set] = defaultdict(set)
    worked: Dict[Tuple[str, str], set] = defaultdict(set)
    last: Dict[Tuple[str, str], str] = {}
    students: Dict[str, set] = defaultdict(set)
    with traces_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["path_id"] != path_id:
                continue
            profile, student, node = row["profile"], row["student"], row["node_id"]
            students[profile].add(student)
            visited[(profile, node)].add(student)
            if row["transition"] == "REMEDIATION_INJECTED" and row["next_node_id"]:
                sent[(profile, row["next_node_id"])].add(student)
            if row["transition"] == "WORKED_EXAMPLE_UNLOCKED":
                worked[(profile, node)].add(student)
            last[(profile, student)] = node
    if not students:
        raise ValueError(f"No hay trazas para {path_id}")
    ended: Dict[Tuple[str, str], int] = defaultdict(int)
    for (profile, _), node in last.items():
        ended[(profile, node)] += 1

    rows = []
    for profile in sorted(students):
        total = len(students[profile])

        def pct(value: int) -> float:
            return round(100 * value / total, 1)

        for node in nodes:
            key = (profile, node["node_id"])
            rows.append({
                "profile": profile,
                "node_id": node["node_id"],
                "node_type": node["node_type"],
                "has_question": int(_has_question(node)),
                "title": node["title"],
                "origin_node_id": origin.get(node["node_id"], ""),
                "students": total,
                "visited_pct": pct(len(visited[key])),
                "sent_by_remediation_pct": pct(len(sent[key])),
                "worked_example_pct": pct(len(worked[key])),
                "ended_here_pct": pct(ended[key]),
            })
    return rows


def _fmt(value: float) -> str:
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return text.replace(".", ",") + " %"


def _text(x: float, y: float, content: str, size: float = 8, anchor: str = "start", color: str = TEXT,
          weight: str = "normal") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(content)}</text>')


def draw_svg(rows: Sequence[Dict[str, Any]], bundle: Dict[str, Any]) -> str:
    """Un panel por perfil: tronco en una fila y refuerzos debajo de su nodo de origen."""
    trunk = [n for n in bundle["nodes"] if n["node_type"] != "REMEDIATION"]
    remediation = [n for n in bundle["nodes"] if n["node_type"] == "REMEDIATION"]
    profiles = sorted({r["profile"] for r in rows})
    by = {(r["profile"], r["node_id"]): r for r in rows}

    width = WIDTH_MM * MM
    margin = 6.0
    label_w = 92.0
    box_w, box_h = 78.0, 30.0
    col_w = (width - margin * 2 - label_w) / max(1, len(trunk))
    panel_h = 112.0
    height = margin * 2 + panel_h * len(profiles) + 14
    x_of = {n["node_id"]: margin + label_w + col_w * i + (col_w - box_w) / 2 for i, n in enumerate(trunk)}
    for node in remediation:
        origin = next((r["origin_node_id"] for r in rows if r["node_id"] == node["node_id"]), "")
        x_of[node["node_id"]] = x_of.get(origin, margin + label_w)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH_MM}mm" height="{height / MM:.1f}mm" '
        f'viewBox="0 0 {width:.1f} {height:.1f}">',
        '<defs><marker id="flecha" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" '
        f'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{GREY}"/></marker>'
        '<marker id="flecha_acento" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" '
        f'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{ACCENT}"/></marker></defs>',
    ]
    for p_index, profile in enumerate(profiles):
        top = margin + p_index * panel_h
        trunk_y = top + 18
        rem_y = top + 70
        parts.append(_text(margin, trunk_y + box_h / 2 + 3, PROFILE_LABELS.get(profile, profile), weight="bold"))
        for i, node in enumerate(trunk):
            r = by[(profile, node["node_id"])]
            x = x_of[node["node_id"]]
            parts.append(f'<rect x="{x:.1f}" y="{trunk_y:.1f}" width="{box_w}" height="{box_h}" rx="3" '
                         f'fill="white" stroke="{GREY}" stroke-width="0.8"/>')
            kind = "pregunta" if r["has_question"] else "lectura"
            parts.append(_text(x + box_w / 2, trunk_y + 12, f"Nodo {i + 1} ({kind})", anchor="middle"))
            parts.append(_text(x + box_w / 2, trunk_y + 23, _fmt(r["visited_pct"]), anchor="middle", size=7))
            if r["worked_example_pct"]:
                parts.append(_text(x + box_w / 2, trunk_y - 4, f"ejemplo resuelto {_fmt(r['worked_example_pct'])}",
                                   anchor="middle", size=7, color=ACCENT))
            if i + 1 < len(trunk):
                x2 = x_of[trunk[i + 1]["node_id"]]
                parts.append(f'<line x1="{x + box_w:.1f}" y1="{trunk_y + box_h / 2:.1f}" x2="{x2 - 1:.1f}" '
                             f'y2="{trunk_y + box_h / 2:.1f}" stroke="{GREY}" stroke-width="0.8" '
                             'marker-end="url(#flecha)"/>')
        for node in remediation:
            r = by[(profile, node["node_id"])]
            x = x_of[node["node_id"]]
            used = r["visited_pct"] > 0
            color = ACCENT if used else LIGHT
            dash = "" if used else ' stroke-dasharray="3,2"'
            parts.append(f'<line x1="{x + box_w / 2:.1f}" y1="{trunk_y + box_h:.1f}" x2="{x + box_w / 2:.1f}" '
                         f'y2="{rem_y - 1:.1f}" stroke="{color}" stroke-width="{1.4 if used else 0.8}"{dash} '
                         f'marker-end="url({"#flecha_acento" if used else "#flecha"})"/>')
            parts.append(_text(x + box_w / 2 + 4, (trunk_y + box_h + rem_y) / 2 + 3,
                               _fmt(r["sent_by_remediation_pct"]), size=7, color=ACCENT if used else GREY))
            parts.append(f'<rect x="{x:.1f}" y="{rem_y:.1f}" width="{box_w}" height="{box_h}" rx="3" '
                         f'fill="white" stroke="{color}" stroke-width="0.8"{dash}/>')
            title = "Refuerzo" if used or _origin_has_question(rows, node["node_id"]) else "Refuerzo (sin uso)"
            parts.append(_text(x + box_w / 2, rem_y + 12, title, anchor="middle", color=TEXT if used else GREY))
            note = (f"ejemplo resuelto {_fmt(r['worked_example_pct'])}" if r["worked_example_pct"]
                    else ("origen sin pregunta" if not _origin_has_question(rows, node["node_id"]) else ""))
            if note:
                parts.append(_text(x + box_w / 2, rem_y + 23, note, anchor="middle", size=7,
                                   color=ACCENT if r["worked_example_pct"] else GREY))
    parts.append(_text(margin, height - margin, "Porcentajes sobre 100 estudiantes simulados por perfil. "
                       "Las flechas naranjas indican el desvío a un refuerzo.", size=7, color=GREY))
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def _origin_has_question(rows: Sequence[Dict[str, Any]], node_id: str) -> bool:
    origin = next((r["origin_node_id"] for r in rows if r["node_id"] == node_id), "")
    return any(r["node_id"] == origin and r["has_question"] for r in rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--traces", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--path-id", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        print(f"El directorio de salida ya tiene contenido; no se sobrescribe: {args.out}", file=sys.stderr)
        return 2
    bundle = json.loads(args.bundle.read_text(encoding="utf-8"))
    try:
        rows = figure_data(args.traces, bundle, args.path_id)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "datos_f14.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=DATA_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (args.out / "f14_recorridos_perfiles.svg").write_text(draw_svg(rows, bundle), encoding="utf-8")
    print(f"Escritos datos_f14.csv y f14_recorridos_perfiles.svg en {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
