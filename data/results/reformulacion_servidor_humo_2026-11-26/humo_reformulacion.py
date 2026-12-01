"""Prueba manual de POST /api/v1/feedback/reformulation (F4 de PLAN-reformulacion-servidor.md)."""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8001/api/v1"
REAL = "--real" in sys.argv


def post(path, body, headers=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", **(headers or {})})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8")), int((time.perf_counter() - start) * 1000)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8")), int((time.perf_counter() - start) * 1000)


code = post("/courses", {"name": "Humo reformulación"}, {"X-User-Id": "doc_humo"})[1]["class_code"]

CASES = [
    {"teacher_message": "Revisemos algo: escribiste juntas las cifras 7 y 8. Recuerda que una fracción es una división. ¿Qué cambia si revisas qué operación indica la raya de la fracción?",
     "rule": "una fracción es una división", "correct_answer": "0.875", "is_correct": False, "attempt_number": 1, "target_tone": "ENCOURAGING"},
    {"teacher_message": "Piensa en qué pasa con el signo de la desigualdad. Recuerda que al multiplicar o dividir por un número negativo se invierte el signo de la desigualdad. ¿Qué paso darías primero?",
     "rule": "al multiplicar o dividir por un número negativo se invierte el signo de la desigualdad", "correct_answer": "x < -3", "is_correct": False, "attempt_number": 2, "target_tone": "SOCRATIC_CHALLENGE"},
    {"teacher_message": "Revisemos algo: sumaste los denominadores. Recuerda que para sumar fracciones con distinto denominador primero buscas un denominador común. ¿Qué cambia si revisas el mínimo común múltiplo?",
     "rule": "para sumar fracciones con distinto denominador primero buscas un denominador común", "correct_answer": "7/12", "is_correct": False, "attempt_number": 3, "target_tone": "DIRECT_GUIDANCE"},
    {"teacher_message": "¡Muy bien! Aplicaste correctamente la conversión de fracciones a decimales. Sigue con el siguiente reto.",
     "rule": None, "correct_answer": None, "is_correct": True, "attempt_number": 1, "target_tone": "ENCOURAGING"},
]

base = {"class_code": code, "template_id": "tpl_humo"}
status, body, _ = post("/feedback/reformulation", {**base, **CASES[0], "class_code": "ZZZZZZ"})
print("403 sin código válido:", status, body.get("detail"))
status, body, _ = post("/feedback/reformulation", {**base, **CASES[0], "client_id": "telefono-1"})
print("422 con identificador:", status)

if REAL:
    for i, case in enumerate(CASES, 1):
        status, body, ms = post("/feedback/reformulation", {**base, **case})
        if status == 200:
            u = body["usage"]
            print(json.dumps({"caso": i, "http": status, "ida_y_vuelta_ms": ms, "latencia_servidor_ms": body["latency_ms"],
                              "nivel": body["tier"], "modelo": u["model"], "tokens_entrada": u["prompt_tokens"],
                              "tokens_salida": u["completion_tokens"], "costo_usd": u["estimated_cost_usd"],
                              "palabras": len(body["text"].split()), "texto": body["text"],
                              "traza": [(t["tier"], t["outcome"], t["detail"]) for t in body["tier_trace"]]},
                             ensure_ascii=False))
        else:
            print(json.dumps({"caso": i, "http": status, "ida_y_vuelta_ms": ms, "detalle": body.get("detail")}, ensure_ascii=False))
