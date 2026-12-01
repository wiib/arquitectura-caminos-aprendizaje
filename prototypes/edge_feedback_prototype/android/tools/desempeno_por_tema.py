"""Desempeño de los modelos del teléfono por ítem y tema curricular (corridas exploratorias, fuera de la muestra).

Solo lee evidencia ya guardada en ``data/`` y escribe en la salida estándar dos tablas CSV:

1. ``correccion``: por cada turno con error del banco v9 que recibió una corrección de ``T1-H`` v8, cuántas
   correcciones de cada modelo corrigen el paso (nivel 4 o 5 de la rúbrica) y cuántas dicen algo falso (nivel 1).
   Bonsai 2 2B, Bonsai 2 4B y Gemma 4 E2B: cinco pares de semillas, el par 42/43 una vez, como en
   ``reverificacion_coma_decimal_2026-11-15/analisis/rubrica.py`` (10 correcciones por turno, 170 por modelo).
   Qwen3 1.7B: semillas 28617/28618 en el Realme 7 (2 por turno, 34 en total).
2. ``reformulacion``: por cada ejercicio de ``ejercicios_prueba.json`` (tres opciones), cuántas reformulaciones
   aceptaron las salvaguardas en las corridas de 45 casos del Realme 7, y el reparto por tipo de respuesta y regla.

Uso (desde la raíz del repositorio):
    python -I prototypes/edge_feedback_prototype/android/tools/desempeno_por_tema.py
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
RES = RAIZ / "data" / "results"
REVERIF = RES / "edge_feedback_prototype" / "reverificacion_coma_decimal_2026-11-15"
QWEN3 = RES / "edge_qwen3_1_7b_realme7_2026-11-15"
T2_45 = RES / "edge_t2_v4_realme7_45casos_semilla28617_2026-11-13"
BANCO_V9 = RAIZ / "data" / "prompt_banks" / "json" / "banco_prompts_v9.json"
EJERCICIOS = RAIZ / "prototypes" / "edge_feedback_prototype" / "android" / "app" / "src" / "main" / "assets" / "ejercicios_prueba.json"
MODELOS_T1H = ["Bonsai 2 2B", "Bonsai 2 4B", "Gemma 4 E2B", "Qwen3 1.7B"]


def leer(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def correccion(w) -> None:
    sys.path.insert(0, str(REVERIF / "analisis"))
    from juicio import corridas  # noqa: E402  (misma lista de corridas que la rúbrica)

    items = {i["id"]: i for i in json.loads(BANCO_V9.read_text(encoding="utf-8"))["items"]}
    nivel = {(r["modelo"], r["prompt_id"], r["turno"], r["comentario"].strip()): int(r["nivel"])
             for r in leer(REVERIF / "rubrica_casos.csv")}
    cuenta: dict[tuple, Counter] = defaultdict(Counter)

    def sumar(clave, modelo, x):
        cuenta[clave][modelo, "n"] += 1
        cuenta[clave][modelo, "corrige"] += x >= 4
        cuenta[clave][modelo, "falsa"] += x == 1

    vistos = set()
    for modelo, semillas, _, nombre in corridas():
        if (modelo, semillas) in vistos:
            continue
        vistos.add((modelo, semillas))
        for r in leer(REVERIF / "verificado_coma" / nombre):
            x = nivel[(modelo, r["prompt_id"], r["turno_numero"], r["comentario"].strip())]
            sumar((r["prompt_id"], r["turno_numero"]), modelo, x)
    for r in leer(QWEN3 / "rubrica_casos.csv"):
        sumar((r["prompt_id"], r["turno"]), "Qwen3 1.7B", int(r["nivel"]))

    w.writerow(["tabla", "item", "turno", "eje", "tema"] +
               [f"{m} {c}" for m in MODELOS_T1H for c in ("corrige", "falsa", "n")])
    for clave in sorted(cuenta, key=lambda k: (items[k[0]]["tema_origen"], k)):
        _, eje, tema = items[clave[0]]["tema_origen"].split(" · ")
        c = cuenta[clave]
        w.writerow(["correccion", *clave, eje, tema] +
                   [c[m, k] for m in MODELOS_T1H for k in ("corrige", "falsa", "n")])
    for m in MODELOS_T1H:
        n = sum(c[m, "n"] for c in cuenta.values())
        ok = sum(c[m, "corrige"] for c in cuenta.values())
        mixtos = sum(1 for c in cuenta.values() if 0 < c[m, "corrige"] < c[m, "n"])
        print(f"# {m}: corrige {ok} de {n}; turnos con resultado mixto entre semillas: {mixtos}", file=sys.stderr)


def reformulacion(w) -> None:
    ejercicios = {e["id"]: e for e in json.loads(EJERCICIOS.read_text(encoding="utf-8"))["ejercicios"]}
    archivos = sorted(T2_45.glob("edge_bench_ejercicios_*.csv")) + [QWEN3 / "edge_bench_ejercicios_20261115_141050.csv"]
    cuenta: dict[str, Counter] = defaultdict(Counter)
    modelos = []
    for archivo in archivos:
        filas = [r for r in leer(archivo) if r["es_warmup"] != "true"]
        modelo = filas[0]["modelo"]
        modelos.append(modelo)
        por_tipo = Counter()
        for r in filas:
            ok = r["guardrails_ok"] == "true"
            cuenta[r["prompt_id"]][modelo, "n"] += 1
            cuenta[r["prompt_id"]][modelo, "aceptada"] += ok
            tipo = "correcta" if r["respuesta_estudiante_correcta"] == "true" else "incorrecta"
            por_tipo[tipo, "n"] += 1
            por_tipo[tipo, "aceptada"] += ok
            if not ok:
                por_tipo[tipo, r["regla_guardrail"]] += 1
        print(f"# {modelo}: {dict(sorted(por_tipo.items()))}", file=sys.stderr)
    w.writerow(["tabla", "item", "concepto", "titulo"] + [f"{m} aceptadas/n" for m in modelos])
    for item in sorted(cuenta, key=lambda k: ejercicios[k]["concept_key"]):
        e = ejercicios[item]
        w.writerow(["reformulacion", item, e["concept_key"], e["titulo"]] +
                   [f"{cuenta[item][m, 'aceptada']}/{cuenta[item][m, 'n']}" for m in modelos])


def main() -> int:
    w = csv.writer(sys.stdout)
    correccion(w)
    reformulacion(w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
