"""
Puntuación de las 34 correcciones de T1-H v8 de Qwen3 1.7B (Realme 7, semillas 28617/28618) con la rúbrica de
../edge_feedback_prototype/reverificacion_coma_decimal_2026-11-15/RUBRICA.md, sobre la comprobación con el verificador
que lee la coma decimal (verificado_coma/). Propuesta por el asistente de IA a pedido del autor (2026-11-15); el autor aceptó
la rúbrica el mismo día. Las dos repeticiones dieron los mismos 17 textos.

Uso (desde la raíz): python -I data/results/edge_qwen3_1_7b_realme7_2026-11-15/analisis/rubrica_qwen.py
"""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

CARPETA = Path(__file__).resolve().parents[1]
CSV = "edge_bench_banco_20261115_131343.csv"

# (prompt_id, inicio del texto) → (nivel, motivo)
NIVELES = {
    ("corta_propiedad_distributiva", "3 × (2/5 + 1/4) = 3 × (12/20"): (1, "2/5 no es 12/20; resultado errado"),
    ("corta_notacion_cientifica", "Tenía: 0.000452 × 10⁻³"): (1, "expresión falsa marcada como «correcto»"),
    ("media_semejanza_thales", "7 × 1.6 = 11.2"): (4, "7 × 1.6 = 11.2"),
    ("media_inecuaciones", "Obtuvo x > -3"): (1, "repite el error: x > -3"),
    ("extensa_probabilidad_combinatoria", "La probabilidad correcta es 5/28"): (4, "5/28"),
    ("razonamiento_sistema_ecuaciones", "Obtuvo: 6x = 30"): (1, "repite el error: 6x = 30, x = 5"),
    ("multiturno_funcion_cuadratica", "La expresión es incorrecta."): (1, "paso intermedio falso: -(-x)³ no es -x³"),
    ("multiturno_razones_trigonometricas", "cos θ = 15/12 = 1.25"): (1, "repite el error: cos θ = 1.25"),
    ("multiturno_racionalizacion", "(8 + 4√5)/(9 + 4√5) = (8 + 4√5)(9 - 4√5)"): (3, "racionaliza bien; se corta"),
    ("corta_operaciones_enteros", "Tenía: 8 - 2 = 6"): (3, "da 2, pero repite el orden de operaciones erróneo sin marcarlo"),
    ("corta_notacion_cientifica_forma", "5,2 × 10⁶"): (1, "exponente equivocado: 10⁶"),
    ("media_factoreo_cuadratica", "La fórmula es correcta."): (1, "dice que el factoreo erróneo es correcto"),
    ("razonamiento_probabilidad_empirica", "Obtuvo 0.17, pero"): (3, "da 0.2, sin explicar la probabilidad empírica"),
    ("razonamiento_planteo_ecuacion", "Luis = x, Ana = 2x; x + 2x = 3x"): (4, "corrige a 3x = 36"),
    ("razonamiento_formula_general", "x = (2 ± √12)/2"): (1, "repite la respuesta sin simplificar, que era el error"),
    ("multiturno_signos_enteros", "(-3) × (-4) = 12"): (4, "(-3) × (-4) = 12"),
    ("multiturno_pendiente_recta", "y - 1 = (1/2)x - 1"): (2, "cierto, pero no está en la forma y = mx + b"),
}


def main() -> int:
    with (CARPETA / "verificado_coma" / CSV).open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    salida, cuenta = [], Counter()
    for r in filas:
        texto = r["comentario"].strip()
        claves = [k for k in NIVELES if k[0] == r["prompt_id"] and texto.startswith(k[1])]
        assert len(claves) == 1, (r["prompt_id"], texto)
        nivel, motivo = NIVELES[claves[0]]
        cuenta[nivel] += 1
        salida.append([r["prompt_id"], r["turno_numero"], r["repeticion"], r["correccion"], r["guardrail"], nivel, motivo, texto])
    with (CARPETA / "rubrica_casos.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["prompt_id", "turno", "repeticion", "estado_verificador", "guardrail", "nivel", "motivo", "comentario"])
        w.writerows(salida)
    print(dict(sorted(cuenta.items())), "nivel 4-5:", cuenta[4] + cuenta[5], "de", len(filas))
    return 0


if __name__ == "__main__":
    sys.exit(main())
