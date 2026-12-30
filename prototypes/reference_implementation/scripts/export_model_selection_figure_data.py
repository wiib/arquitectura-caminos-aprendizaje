#!/usr/bin/env python3
"""
Exporta los datos de las figuras de la selección de modelos (MODEL_SELECTION_PROTOCOL.md §3–§4) a CSV.

Lee el ``analysis.json`` de ``scripts/analyze_model_selection.py`` y los ``results.json`` del banco, y escribe
una fila por modelo con los valores que dibuja ``thesis/figures/graficas_modelos.R``. La latencia, la primera
pasada y la validez se copian del análisis sin recalcular, para que las figuras y ``REPORT.md`` no puedan
divergir. El costo es ``SM-P3`` (§3.1): la tarifa pública de la §7.1 aplicada a todos los tokens de entrada y de
salida del camino, sin descuento de caché. No se toma de ``config`` porque el catálogo del arnés cobra DeepSeek
con otra tarifa (§7.1, «Discrepancia del arnés»).

Columnas:

- ``modelo``: nombre para mostrar; ``modelo_id``: identificador del runner;
- ``costo_camino_usd``: mediana de ``SM-P3`` por camino; en DeepSeek, con la tarifa de valle;
- ``costo_camino_punta_usd``: lo mismo con la tarifa de punta de DeepSeek; vacío en los demás modelos;
- ``costo_cache_usd``: mediana de ``cost_usd`` del arnés (con descuento de caché), solo como referencia;
- ``latencia_camino_s``: mediana de ``wall_ms`` por camino (``SM-P4``), en segundos;
- ``primera_pasada``: proporción de caminos válidos sin reparación (``SM-P1``) y ``primera_pasada_txt``,
  el conteo ``k/n``;
- ``validez_final_txt``: conteo de caminos válidos tras el bucle de reparación (``SM-P2``);
- ``caminos``: caminos del modelo; ``linea_base``: 1 si es la línea base del análisis.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/export_model_selection_figure_data.py \\
        --analysis ../../data/results/model_selection_<fecha>_analysis/analysis.json \\
        --bank ../../data/results/model_selection_<fecha> \\
        --output ../../data/results/model_selection_<fecha>_figures/datos_modelos.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Nombres para mostrar de los finalistas (versiones declaradas en SM-D2).
DISPLAY_NAMES: Dict[str, str] = {
    "deepseek:deepseek-flash": "DeepSeek V4.1 Flash",
    "openai:gpt-6-luna": "GPT6 Luna",
    "gemini:gemini-3.8-flash": "Gemini 3.8 Flash",
}

# Tarifas de MODEL_SELECTION_PROTOCOL.md §7.1 (USD por millón de tokens): (entrada, salida) en valle y, si el
# proveedor tiene franja horaria, en punta. La salida incluye el razonamiento.
TARIFFS: Dict[str, Dict[str, Tuple[float, float]]] = {
    "deepseek:deepseek-flash": {"valle": (0.15, 0.60), "punta": (0.30, 1.20)},
    "openai:gpt-6-luna": {"valle": (0.10, 0.50)},
    "gemini:gemini-3.8-flash": {"valle": (0.75, 3.75)},
}

COLUMNS: Sequence[str] = (
    "modelo",
    "modelo_id",
    "costo_camino_usd",
    "costo_camino_punta_usd",
    "costo_cache_usd",
    "latencia_camino_s",
    "primera_pasada",
    "primera_pasada_txt",
    "validez_final_txt",
    "caminos",
    "linea_base",
)


def load_path_tokens(bank: Path) -> Dict[str, List[Tuple[int, int]]]:
    """Tokens de entrada y de salida de cada camino esqueleto-primero del banco, por modelo."""
    tokens: Dict[str, List[Tuple[int, int]]] = {}
    for results in sorted(bank.glob("*/run_*/*/results.json")):
        data = json.loads(results.read_text(encoding="utf-8"))
        path = data["comparison"]["skeleton_first"]
        tokens.setdefault(data["config"]["model"], []).append(
            (int(path["prompt_tokens"]), int(path["completion_tokens"]))
        )
    return tokens


def median_sm_p3(paths: Sequence[Tuple[int, int]], tariff: Tuple[float, float]) -> float:
    """Mediana de SM-P3 por camino: todos los tokens a tarifa completa, sin descuento de caché."""
    price_in, price_out = tariff
    return round(statistics.median((p * price_in + c * price_out) / 1_000_000 for p, c in paths), 6)


def build_rows(analysis: Dict[str, Any], tokens: Dict[str, List[Tuple[int, int]]]) -> List[Dict[str, Any]]:
    """Una fila por modelo, en el orden del análisis."""
    rows: List[Dict[str, Any]] = []
    baseline = analysis.get("baseline")
    for model in analysis["models"]:
        entry = analysis["descriptive"][model]
        medians = entry["medians"]
        if medians.get("cost_usd") is None or medians.get("wall_ms") is None:
            raise ValueError(f"El modelo {model} no tiene caminos válidos con costo y latencia.")
        if model not in TARIFFS:
            raise ValueError(f"El modelo {model} no tiene tarifa en la §7.1 del protocolo.")
        paths = int(entry["paths"])
        model_tokens = tokens.get(model, [])
        if len(model_tokens) != paths:
            raise ValueError(
                f"El banco tiene {len(model_tokens)} caminos de {model} y el análisis {paths}."
            )
        peak: Optional[float] = (
            median_sm_p3(model_tokens, TARIFFS[model]["punta"]) if "punta" in TARIFFS[model] else None
        )
        rows.append(
            {
                "modelo": DISPLAY_NAMES.get(model, model),
                "modelo_id": model,
                "costo_camino_usd": median_sm_p3(model_tokens, TARIFFS[model]["valle"]),
                "costo_camino_punta_usd": "" if peak is None else peak,
                "costo_cache_usd": round(float(medians["cost_usd"]), 6),
                "latencia_camino_s": round(float(medians["wall_ms"]) / 1000.0, 1),
                "primera_pasada": round(entry["path_first_pass"] / paths, 6),
                "primera_pasada_txt": f"{entry['path_first_pass']}/{paths}",
                "validez_final_txt": f"{entry['path_valid']}/{paths}",
                "caminos": paths,
                "linea_base": int(model == baseline),
            }
        )
    return rows


def write_csv(rows: Sequence[Dict[str, Any]], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(COLUMNS), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--analysis", type=Path, required=True, help="analysis.json del análisis del banco")
    parser.add_argument("--bank", type=Path, required=True, help="carpeta del banco (results.json por camino)")
    parser.add_argument("--output", type=Path, required=True, help="CSV de salida")
    args = parser.parse_args(argv)

    analysis = json.loads(args.analysis.read_text(encoding="utf-8"))
    rows = build_rows(analysis, load_path_tokens(args.bank))
    write_csv(rows, args.output)
    print(f"{len(rows)} modelos escritos en {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
