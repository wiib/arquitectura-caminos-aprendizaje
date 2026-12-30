"""Resumen de T2 por configuración (camino + ejercicios) y textos idénticos frente a la referencia (solo lectura).

Uso: resumen_t2.py <carpeta nueva> <carpeta de referencia (POCO, semilla 42)>
Mismo cálculo que el README del POCO: tiempo = timestamp_fin − timestamp_inicio por fila; «aprobados ante respuesta
incorrecta» = guardrails_ok verdadero y respuesta_estudiante_correcta falsa.
"""
import csv, sys, pathlib, statistics, collections

def leer(d):
    out = collections.defaultdict(list)
    for p in sorted(pathlib.Path(d).glob("edge_bench_*.csv")):
        if not (p.name.startswith("edge_bench_bundle_") or p.name.startswith("edge_bench_ejercicios_")):
            continue
        for r in csv.DictReader(open(p, encoding="utf-8", newline="")):
            if r.get("es_warmup", "").lower() in ("true", "1"):
                continue
            r["_tipo"] = "camino" if "bundle" in p.name else "ejercicios"
            out[r["modelo"]].append(r)
    return out

verdad = lambda x: x.strip().lower() in ("true", "1", "si", "sí")
nuevo, ref = leer(sys.argv[1]), leer(sys.argv[2])
for modelo, rows in nuevo.items():
    t = sorted(float(r["timestamp_fin"]) - float(r["timestamp_inicio"]) for r in rows)
    ok = [r for r in rows if verdad(r["guardrails_ok"])]
    reglas = collections.Counter(r["regla_guardrail"] for r in rows if not verdad(r["guardrails_ok"]))
    aprob_inc = sum(1 for r in ok if not verdad(r["respuesta_estudiante_correcta"]))
    temps = [float(r["temp_bateria_c"]) for r in rows if r.get("temp_bateria_c")]
    clave = lambda r: (r["_tipo"], r["prompt_id"], r["opcion_id"])
    refm = {clave(r): r["respuesta_generada"] for r in ref.get(modelo, [])}
    ig = sum(1 for r in rows if refm.get(clave(r)) == r["respuesta_generada"])
    print(f"{modelo}: casos={len(rows)} pasan={len(ok)} rechazos={dict(reglas)} "
          f"t_min_max=({t[0]:.0f}, {t[-1]:.0f}) mediana={statistics.median(t):.0f} a_tiempo={sum(x <= 8000 for x in t)} "
          f"aprobados_ante_incorrecta={aprob_inc} timeout={collections.Counter(r['timeout'] for r in rows)} "
          f"version={sorted({r['version_prompt'] for r in rows})} semillas={sorted({r['semilla'] for r in rows})} "
          f"bateria={min(temps) if temps else '-'}->{max(temps) if temps else '-'} "
          f"termico={sorted({r['estado_termico_android'] for r in rows})} identicos_ref={ig}/{len(rows)} (ref {len(refm)})")
