#!/usr/bin/env python3
"""Recalcula la parte A de la tabla de selección en la nube (cribado formativo).

Lee en solo lectura la hoja «Métricas Técnicas» (filas A001..A030) de los siete
libros Excel en ``data/results/drive_import_2026-10-23/evaluacion_modelos_nube/Texto/``
sin dependencias externas (solo biblioteca estándar de Python).
"""

from __future__ import annotations

import argparse
import json
import statistics
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

NS = {
    "s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

DEFAULT_ROOT = Path("data/results/drive_import_2026-10-23/evaluacion_modelos_nube/Texto")

MODEL_WORKBOOKS: list[tuple[str, str]] = [
    ("DeepSeek V4.1 Flash", "DepSeek-V4.1-Flash/Plantilla_Evaluacion_DeepSeek.xlsx"),
    ("GPT6 Luna", "GPT6-Luna/Plantilla_Evaluacion_GPT6Luna.xlsx"),
    ("Claude Haiku 4.5", "Claude-Haiku-4.5/Plantilla_Evaluacion_Haiku45.xlsx"),
    ("Gemini 3.5 Flash", "Gemini-3.5-flash/Plantilla_Evaluacion_Gemini35Flash.xlsx"),
    ("GPT6 Sol", "GPT6-Sol/Plantilla_Evaluacion_GPT6Sol.xlsx"),
    ("Gemini 3.1 Pro (preview)", "Gemini-3.1-pro-preview/Plantilla_Evaluacion_Gemini.xlsx"),
    ("Claude Sonnet 5", "Claude-Sonnet-5/Plantilla_Evaluacion_Sonnet5.xlsx"),
]


def _read_sheet(xlsx_path: Path, sheet_name: str) -> list[dict[str, str]]:
    with zipfile.ZipFile(xlsx_path) as zf:
        sst: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("s:si", NS):
                sst.append("".join(t.text or "" for t in si.findall(".//s:t", NS)))

        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {el.attrib["Id"]: el.attrib["Target"] for el in rels}
        target: str | None = None
        for sh in wb.findall(".//s:sheet", NS):
            if sh.attrib.get("name") == sheet_name:
                rid = sh.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
                target = "xl/" + rel_map[rid].lstrip("/")
                break
        if target is None:
            raise ValueError(f"Hoja '{sheet_name}' no encontrada en {xlsx_path}")

        sh_root = ET.fromstring(zf.read(target))
        rows: list[dict[str, str]] = []
        headers: dict[str, str] = {}
        for row in sh_root.findall(".//s:sheetData/s:row", NS):
            vals: dict[str, str] = {}
            for cell in row.findall("s:c", NS):
                col = "".join(ch for ch in cell.attrib["r"] if ch.isalpha())
                cell_type = cell.attrib.get("t")
                v = cell.find("s:v", NS)
                if v is None:
                    is_el = cell.find("s:is", NS)
                    val = "".join(t.text or "" for t in is_el.findall(".//s:t", NS)) if is_el is not None else ""
                elif cell_type == "s":
                    val = sst[int(v.text or "0")]
                else:
                    val = v.text or ""
                vals[col] = val.strip()
            if vals.get("B") == "artifact_id":
                headers = {col: name for col, name in vals.items() if name}
                continue
            if headers and vals.get("B", "").startswith("A") and vals["B"][1:].isdigit():
                rows.append({headers[col]: vals.get(col, "") for col in headers})
        return rows


def summarize_screening(root: Path) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for label, rel_path in MODEL_WORKBOOKS:
        xlsx = root / rel_path
        rows = _read_sheet(xlsx, "Métricas Técnicas")
        valid = sum(1 for r in rows if r.get("validation_passed", "").lower() in {"sí", "si", "true", "1"})
        no_regen = sum(1 for r in rows if int(float(r.get("regeneration_attempts", "0") or 0)) == 0)
        latencies_ms = [float(r["generation_time_ms"]) for r in rows if r.get("generation_time_ms")]
        costs = [float(r["total_cost_usd"]) for r in rows if r.get("total_cost_usd")]
        results.append(
            {
                "model": label,
                "workbook": str(rel_path),
                "n": len(rows),
                "valid": valid,
                "without_regeneration": no_regen,
                "median_latency_s": round(statistics.median(latencies_ms) / 1000.0, 1),
                "total_cost_usd": round(sum(costs), 4),
            }
        )
    results.sort(key=lambda item: float(item["total_cost_usd"]))
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="Carpeta Texto del cribado importado.")
    ap.add_argument("--json", action="store_true", help="Emite la salida en formato JSON.")
    args = ap.parse_args()

    rows = summarize_screening(args.root)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    print(f"{'Modelo':<28} {'Válidos':>8} {'Sin reg.':>9} {'Lat. med. (s)':>14} {'Costo 30 (USD)':>15}")
    print("-" * 78)
    for row in rows:
        print(
            f"{row['model']:<28} "
            f"{row['valid']:>2}/{row['n']:<5} "
            f"{row['without_regeneration']:>2}/{row['n']:<6} "
            f"{row['median_latency_s']:>14.1f} "
            f"{row['total_cost_usd']:>15.4f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
