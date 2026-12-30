"""Resumen de la T2 con los 45 casos de ejercicios (solo lectura).

Uso: resumen_t2_45.py <carpeta con los CSV de 45 casos> <carpeta del 2026-11-12 (21 casos)> <carpeta del POCO (semilla 42)>
Mismo cálculo que resumen_t2.py: tiempo = timestamp_fin − timestamp_inicio por fila; «aprobados ante respuesta
incorrecta» = guardrails_ok verdadero y respuesta_estudiante_correcta falsa. Además compara, caso por caso
(prompt_id, opcion_id), el texto generado, guardrails_ok y la regla con las corridas de 10 casos.
"""
import csv, sys, pathlib, statistics, collections

verdad = lambda x: x.strip().lower() in ("true", "1", "si", "sí")

def leer(d):
    out = collections.defaultdict(list)
    for p in sorted(pathlib.Path(d).glob("edge_bench_ejercicios_*.csv")):
        for r in csv.DictReader(open(p, encoding="utf-8", newline="")):
            if verdad(r.get("es_warmup", "")):
                continue
            out[r["modelo"]].append(r)
    return out

def resumen(rows):
    t = sorted(float(r["timestamp_fin"]) - float(r["timestamp_inicio"]) for r in rows)
    ok = [r for r in rows if verdad(r["guardrails_ok"])]
    reglas = collections.Counter(r["regla_guardrail"] for r in rows if not verdad(r["guardrails_ok"]))
    inc = [r for r in rows if not verdad(r["respuesta_estudiante_correcta"])]
    aprob_inc = sum(1 for r in ok if not verdad(r["respuesta_estudiante_correcta"]))
    return dict(casos=len(rows), pasan=len(ok), rechazos=dict(sorted(reglas.items())),
                t_min=round(t[0]), t_max=round(t[-1]), mediana=round(statistics.median(t)),
                a_8s=sum(x <= 8000 for x in t), incorrectas=len(inc), aprob_inc=aprob_inc)

nuevo, previo, poco = leer(sys.argv[1]), leer(sys.argv[2]), leer(sys.argv[3])
clave = lambda r: (r["prompt_id"], r["opcion_id"])
for modelo, rows in nuevo.items():
    temps = [float(r["temp_bateria_c"]) for r in rows if r.get("temp_bateria_c")]
    print(f"== {modelo}")
    print("  45 casos:", resumen(rows))
    print("  primeros 10:", resumen(rows[:10]), "| 35 nuevos:", resumen(rows[10:]))
    print(f"  version={sorted({r['version_prompt'] for r in rows})} semillas={min(int(r['semilla']) for r in rows)}..{max(int(r['semilla']) for r in rows)} "
          f"bateria={min(temps)}->{max(temps)} termico={sorted({r['estado_termico_android'] for r in rows})} "
          f"timeout={dict(collections.Counter(r['timeout'] for r in rows))} ram_pico={max(int(float(r['ram_pico_mb'] or 0)) for r in rows)}")
    for nombre, ref in (("2026-11-12", previo), ("POCO", poco)):
        m = {clave(r): r for r in ref.get(modelo, [])}
        comunes = [r for r in rows if clave(r) in m]
        txt = sum(1 for r in comunes if m[clave(r)]["respuesta_generada"] == r["respuesta_generada"])
        gr = sum(1 for r in comunes if (m[clave(r)]["guardrails_ok"], m[clave(r)]["regla_guardrail"]) == (r["guardrails_ok"], r["regla_guardrail"]))
        sem = sum(1 for r in comunes if m[clave(r)]["semilla"] == r["semilla"])
        print(f"  frente a {nombre}: comunes={len(comunes)} texto_identico={txt} guardrail_identico={gr} misma_semilla={sem}")
