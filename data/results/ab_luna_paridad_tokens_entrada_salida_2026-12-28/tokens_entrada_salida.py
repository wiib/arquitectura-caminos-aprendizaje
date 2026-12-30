"""Medianas por flujo de los tokens de entrada y de salida en el análisis de sensibilidad (E-31).

Uso: python -I tokens_entrada_salida.py <raíz del repositorio> > salida.txt

Lee, sin modificarlos, los 36 pares de ab_luna_paridad_2026-12-04_paired_selection.json y el bloque
`comparison` de cada results.json. Reproduce primero las medianas por flujo de tokens y costo del REPORT.md.
"""

import json
import statistics
import sys
from pathlib import Path

raiz = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
resultados = raiz / "data" / "results"
seleccion = json.loads((resultados / "ab_luna_paridad_2026-12-04_paired_selection.json").read_text(encoding="utf-8"))

filas = []
for par in seleccion["selected"]:
    # Las rutas de la selección son absolutas de otra máquina; se toma la parte desde data/results.
    relativa = par["results_path"].split("data/results/", 1)[1]
    comparacion = json.loads((resultados / relativa).read_text(encoding="utf-8"))["comparison"]
    filas.append(comparacion)

print(f"Pares: {len(filas)} (esperados: {seleccion['expected_pairs']})")
for brazo, nombre in (("skeleton_first", "Esqueleto-primero"), ("one_shot", "One-shot")):
    datos = [f[brazo] for f in filas]
    med = lambda clave: statistics.median(d[clave] for d in datos)
    print(
        f"{nombre}: tokens {med('tokens'):g}; entrada {med('prompt_tokens'):g}; salida {med('completion_tokens'):g}; "
        f"razonamiento {med('reasoning_tokens'):g}; costo USD {med('cost_usd'):g}"
    )

proporcion = [f["skeleton_first"]["prompt_tokens"] / f["skeleton_first"]["tokens"] for f in filas]
print(f"Esqueleto-primero, mediana de la proporción de tokens de entrada por camino: {statistics.median(proporcion):.3f}")
mas_entrada = sum(f["skeleton_first"]["prompt_tokens"] > f["one_shot"]["prompt_tokens"] for f in filas)
menos_salida = sum(f["skeleton_first"]["completion_tokens"] < f["one_shot"]["completion_tokens"] for f in filas)
print(f"Pares con más tokens de entrada en esqueleto-primero: {mas_entrada} de {len(filas)}")
print(f"Pares con menos tokens de salida en esqueleto-primero: {menos_salida} de {len(filas)}")
