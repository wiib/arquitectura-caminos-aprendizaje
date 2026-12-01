"""Vuelca, por caso, la pregunta, la opción elegida, la plantilla y el texto mostrado de cada modelo cuando el mensaje se
aprobó ante respuesta incorrecta (insumo de la lectura del analista; solo lectura).

Uso: volcar_aprobados.py <ejercicios_prueba.json> <desde (índice 0)> <csv>...
"""
import csv, json, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
ej = {e["id"]: e for e in json.load(open(sys.argv[1], encoding="utf-8"))["ejercicios"]}
desde = int(sys.argv[2])
por_caso = collections.OrderedDict()
for p in sys.argv[3:]:
    filas = [r for r in csv.DictReader(open(p, encoding="utf-8", newline="")) if r["es_warmup"].lower() != "true"]
    for i, r in enumerate(filas):
        if i < desde or r["respuesta_estudiante_correcta"].lower() == "true":
            continue
        por_caso.setdefault((r["prompt_id"], r["opcion_id"]), []).append(r)
for (pid, oid), rows in por_caso.items():
    rub = ej[pid]["artifact"]["content_payload"]["assessment_rubric"]
    op = next(o for o in rub["options"] if o["option_id"] == oid)
    ok = next(o for o in rub["options"] if o["is_correct"])
    print(f"### {pid}/{oid}\nP: {rub['question_prompt']}\nCorrecta: {ok['text']} | Elegida: {op['text']} ({op.get('error_summary','')})")
    print(f"Plantilla: {rows[0]['plantilla_interpolada']}")
    for r in rows:
        estado = "APROBADO" if r["guardrails_ok"].lower() == "true" else f"rechazo {r['regla_guardrail']}"
        print(f"- {r['modelo'].replace('Ternary ','')} [{estado}]: {r['respuesta_generada'].strip()}")
    print()
