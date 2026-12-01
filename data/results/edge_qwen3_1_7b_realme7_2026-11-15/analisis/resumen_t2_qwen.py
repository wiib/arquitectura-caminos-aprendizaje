"""
Resumen de la reformulación (T2) de Qwen3 1.7B en el Realme 7, con el mismo cálculo que las corridas del 2026-11-12 y
del 2026-11-13 (tabla 6.2): tiempo del caso = timestamp_fin − timestamp_inicio; aceptados = guardrails_ok; RAM pico =
máximo de ram_pico_mb. «21 casos» = los 11 del camino node-v5 más los 10 primeros ejercicios del archivo (los mismos que
el 2026-11-12, con la misma semilla base); «45 casos» = todos los ejercicios. Además vuelca los mensajes aceptados ante
respuestas incorrectas, para leerlos. Solo lectura.

Uso (desde la raíz): python -I data/results/edge_qwen3_1_7b_realme7_2026-11-15/analisis/resumen_t2_qwen.py
"""

from __future__ import annotations

import csv
import statistics
import sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parents[1]


def leer(prefijo: str) -> list[dict]:
    archivos = sorted(CARPETA.glob(f"{prefijo}*.csv"))
    assert len(archivos) == 1, (prefijo, archivos)
    with archivos[0].open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r.get("es_warmup", "").lower() not in ("true", "1")]


def verdad(x: str) -> bool:
    return x.strip().lower() in ("true", "1", "si", "sí")


def resumen(nombre: str, filas: list[dict]) -> None:
    t = [int(float(r["timestamp_fin"]) - float(r["timestamp_inicio"])) for r in filas]
    ok = [r for r in filas if verdad(r["guardrails_ok"])]
    ram = max(float(r["ram_pico_mb"] or 0) for r in filas)
    print(f"{nombre}: casos={len(filas)} aceptados={len(ok)} en_8s={sum(x <= 8000 for x in t)} "
          f"mediana_s={statistics.median(t) / 1000:.1f} min_max_s=({min(t) / 1000:.1f}, {max(t) / 1000:.1f}) "
          f"ram_pico_mb={ram:.0f} version={sorted({r['version_prompt'] for r in filas})} "
          f"semillas={sorted({r['semilla'] for r in filas})} termico={sorted({r['estado_termico_android'] for r in filas})}")


def main() -> int:
    camino, ejercicios = leer("edge_bench_bundle_"), leer("edge_bench_ejercicios_")
    resumen("camino (11)", camino)
    resumen("21 casos (camino + 10 ejercicios)", camino + ejercicios[:10])
    resumen("45 casos", ejercicios)
    print("\nAceptados ante respuesta incorrecta (para leer):")
    for tipo, filas in (("camino", camino), ("ejercicios", ejercicios)):
        for i, r in enumerate(filas, 1):
            if verdad(r["guardrails_ok"]) and not verdad(r["respuesta_estudiante_correcta"]):
                print(f"  [{tipo} {i}] {r['prompt_id']} {r.get('opcion_id', '')}")
                print(f"     plantilla: {r.get('plantilla_interpolada', r.get('texto_plantilla', ''))[:220]}")
                print(f"     modelo:    {r['respuesta_generada'][:220]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
