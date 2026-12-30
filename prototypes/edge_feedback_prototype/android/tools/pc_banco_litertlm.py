"""EXPLORATORIO — corre el banco v9 con un modelo .litertlm en el PC (LiteRT-LM de escritorio), sin teléfono.

No es una corrida del protocolo de viabilidad Edge: el PC no es un dispositivo de la muestra, LiteRT-LM de escritorio
(0.17) no es la versión de la app (0.18) y los tiempos no se comparan con los del teléfono. Sirve para comparar
condiciones entre sí con el mismo modelo, el mismo banco, la misma gramática y las mismas semillas que la app.

La lógica de la app no se reimplementa: el plan de corrida (turnos, gramáticas, modo de T1-H, respuesta del
verificador y turnos del comentario v1, v2, v4, v5, v6 y v7) lo exporta StepVerifierTest.exportsTheRunPlanForThePcHarness en
app/build/pc/plan_banco_<version>.jsonl. Aquí solo se llama al modelo como lo hace LocalSlmEngine:
  - una conversación nueva por turno, con la instrucción de sistema del modo;
  - muestreo de Gemma de la app (temperatura 1.0, top-k 64, top-p 0.95) con semilla 42 + repetición − 1;
  - salida restringida con la regex de la gramática (T1: 768 tokens como máximo; comentario: 256);
  - en T1 se agrega el veredicto que se deduce de los "ok" (OutputGrammar.completeVerdict).
Modos: t1 (el SLM evalúa solo), t1h_v1 (verificador + comentario con motivo e instrucción v1), t1h_v2 (motivo con
valores e instrucción v2), t1h_v4 (corrección: lo que tenía y obtuvo el estudiante, el ancla del verificador e
instrucción de dos frases), t1h_v5 (el turno de la v4 con la instrucción de tres frases), t1h_v6 (instrucción y anclas más cortas), t1h_v7 (primera persona y pista) y t1h_v8 (la de la app: el turno y la
instrucción de la v5 con la gramática sin LaTeX, 50 tokens y el muestreo del contrato, que el arnés toma del plan). La v3 está en el commit a89f8ad. Variantes para comparar: --instruccion <archivo> (otra
instrucción del comentario), --temperatura o --muestreo, --tokens (tope del comentario) y --gramatica sin_latex,
siempre con --etiqueta. El CSV usa las columnas que leen
evaluar_veredictos.py y evaluar_comentarios.py; StepVerifierTest.checksPcHarnessCorrections comprueba las correcciones.

Requiere el paquete litert-lm (no es una dependencia del proyecto; está instalado aparte en el PC).

Uso (desde la carpeta del proyecto Android):
    python tools/pc_banco_litertlm.py --plan app/build/pc/plan_banco_v9_formas_equivalentes_sin_ejemplo.jsonl \
        --modelo <ruta>/gemma-4-E2B-it.litertlm --modo t1h_v2 --repeticiones 2 --salida <carpeta nueva>
"""
import argparse
import csv
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

MARCADOR = '"@@COMENTARIO@@"'
OK = re.compile(r'"ok":(true|false)')
CONTEXT_TOKENS = 1536  # LocalSlmEngine.CONTEXT_TOKENS
MAX_OUTPUT_TOKENS = 768  # LocalSlmEngine.MAX_OUTPUT_TOKENS
COMMENT_MAX_TOKENS = 256  # LocalSlmEngine.COMMENT_MAX_TOKENS
SEMILLA_BASE = 42  # Seeds.BASE

COLUMNAS = [
    "run_id", "entorno", "modelo", "runtime", "backend", "version_prompt", "modo", "prompt_id", "turno_numero",
    "repeticion", "semilla", "es_warmup", "modo_t1", "estado_verificador", "paso_error_verificador",
    "respuesta_generada", "comentario", "turno_enviado", "ttft_ms", "total_ms", "tokens_prefill_motor",
    "prefill_tokens_por_segundo_motor", "tokens_decode_motor", "decode_tokens_por_segundo_motor", "error",
    "timestamp_inicio",
]


def veredicto(estructura: str, oks: list[bool]) -> str:
    """OutputGrammar.veredicto."""
    if all(oks):
        return "correcto"
    if not estructura.startswith("preguntas") or not any(oks):
        return "incorrecto"
    return "parcialmente_correcto"


def completar_veredicto(estructura: str, texto: str) -> str:
    """OutputGrammar.completeVerdict."""
    t = texto.rstrip()
    if not t.endswith("}") or '"veredicto"' in t:
        return texto
    oks = [m.group(1) == "true" for m in OK.finditer(t)]
    if not oks:
        return texto
    return t[:-1] + f',"veredicto":"{veredicto(estructura, oks)}"}}'


def texto_de(respuesta) -> str:
    partes = respuesta.get("content", []) if isinstance(respuesta, dict) else []
    return "".join(p.get("text", "") for p in partes if isinstance(p, dict))


class Motor:
    def __init__(self, modelo: Path, temperatura: float = 1.0, top_k: int = 64, top_p: float = 0.95):
        import litert_lm as L
        self.L = L
        self.temperatura = temperatura
        self.top_k = top_k
        self.top_p = top_p
        self.engine = L.Engine(str(modelo), backend=L.Backend.CPU(), max_num_tokens=CONTEXT_TOKENS, enable_benchmark=True)

    def enviar(self, sistema: str, turno: str, regex: str | None, max_tokens: int, semilla: int) -> dict:
        L = self.L
        conv = self.engine.create_conversation(
            system_message=sistema,
            sampler_config=L.SamplerConfig(top_k=self.top_k, top_p=self.top_p, temperature=self.temperatura, seed=semilla),
            constrained_decoding_config=L.ConstrainedDecodingConfig(provider=L.LiteRtLmConstraintProviderType.LL_GUIDANCE)
            if regex else None,
            max_output_tokens=max_tokens,
        )
        inicio = time.perf_counter()
        try:
            r = conv.send_message(turno, response_format=L.ResponseFormat.regex(regex) if regex else None)
            total = (time.perf_counter() - inicio) * 1000
            b = conv.get_benchmark_info()
            return {
                "texto": texto_de(r), "total_ms": round(total), "ttft_ms": round(b.time_to_first_token_in_second * 1000),
                "tokens_prefill_motor": b.last_prefill_token_count,
                "prefill_tokens_por_segundo_motor": round(b.last_prefill_tokens_per_second, 2),
                "tokens_decode_motor": b.last_decode_token_count,
                "decode_tokens_por_segundo_motor": round(b.last_decode_tokens_per_second, 2), "error": "",
            }
        except Exception as e:  # el error queda en la fila, como en la app
            return {"texto": "", "total_ms": round((time.perf_counter() - inicio) * 1000), "error": str(e)}
        finally:
            conv.close()


VERSIONES_T1H = ("t1h_v1", "t1h_v2", "t1h_v4", "t1h_v5", "t1h_v6", "t1h_v7", "t1h_v8")


def claves(cab: dict, modo: str) -> tuple[str, str | None, str | None]:
    """version_prompt, instrucción del comentario y clave del turno del comentario del modo (None en t1)."""
    if modo == "t1":
        return cab["version_prompt_t1"], None, None
    v = modo.removeprefix("t1h_")
    return cab[f"version_prompt_t1h_{v}"], cab[f"instruccion_comentario_{v}"], f"turno_comentario_{v}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--modelo", type=Path, required=True)
    ap.add_argument("--modo", choices=["t1", *VERSIONES_T1H], required=True)
    ap.add_argument("--repeticiones", type=int, default=2)
    ap.add_argument("--salida", type=Path, required=True, help="carpeta donde se escribe el CSV (se crea si no existe)")
    ap.add_argument("--instruccion", type=Path, help="variante: archivo con otra instrucción del comentario (requiere --etiqueta)")
    ap.add_argument("--temperatura", type=float, default=1.0, help="variante: temperatura de Gemma (la app usa 1.0)")
    ap.add_argument("--muestreo", help="variante: «temperatura,top_k,top_p» (p. ej. 0.2,40,0.95, el del contrato de T2)")
    ap.add_argument("--tokens", type=int, default=COMMENT_MAX_TOKENS, help="variante: tope de tokens del comentario")
    ap.add_argument("--gramatica", choices=["sin_latex"], help="variante: gramática del comentario sin LaTeX ni llaves")
    ap.add_argument("--etiqueta", default="", help="sufijo de version_prompt y del nombre del CSV para las variantes")
    args = ap.parse_args()
    variante = args.instruccion or args.temperatura != 1.0 or args.muestreo or args.tokens != COMMENT_MAX_TOKENS or args.gramatica
    if variante and not args.etiqueta:
        ap.error("las variantes (--instruccion, --temperatura, --muestreo, --tokens, --gramatica) requieren --etiqueta")
    filas = [json.loads(l) for l in args.plan.read_text(encoding="utf-8").splitlines() if l.strip()]
    cab = filas[0]
    # Ajustes propios de la versión (v8: gramática sin LaTeX, 50 tokens y muestreo del contrato), si no se dan otros.
    # En el PC el muestreo vale para todas las llamadas, también el respaldo T1; en la app, solo para el comentario.
    v = args.modo.removeprefix("t1h_")
    if not args.muestreo and args.temperatura == 1.0:
        args.muestreo = cab.get(f"muestreo_comentario_{v}")
    if args.tokens == COMMENT_MAX_TOKENS and cab.get(f"tokens_comentario_{v}"):
        args.tokens = int(cab[f"tokens_comentario_{v}"])
    if not args.gramatica:
        args.gramatica = cab.get(f"gramatica_comentario_{v}")
    temperatura, top_k, top_p = args.temperatura, 64, 0.95
    if args.muestreo:
        t, k, pp = args.muestreo.split(",")
        temperatura, top_k, top_p = float(t), int(k), float(pp)
    turnos = [f for f in filas if f.get("tipo") == "turno"]
    version, instr_com, clave_com = claves(cab, args.modo)
    if args.instruccion:
        instr_com = args.instruccion.read_text(encoding="utf-8").strip()
    version += (f"+{args.etiqueta}" if args.etiqueta else "") + "+pc_litertlm"

    args.salida.mkdir(parents=True, exist_ok=True)
    sello = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = args.salida / f"pc_banco_{args.modo}{'_' + args.etiqueta if args.etiqueta else ''}_{sello}.csv"
    if destino.exists():
        print(f"Ya existe {destino}", file=sys.stderr)
        return 1

    motor = Motor(args.modelo, temperatura, top_k, top_p)
    import litert_lm
    base = {"entorno": "pc", "modelo": args.modelo.stem, "runtime": f"litert-lm {getattr(litert_lm, '__version__', '0.17')}",
            "backend": "CPU", "version_prompt": version, "modo": args.modo}
    with destino.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS)
        w.writeheader()
        n = 0

        def escribir(fila):
            nonlocal n
            n += 1
            fila = {**base, "run_id": f"{sello}_{n:03d}", **fila}
            fila.pop("texto", None)
            w.writerow({k: fila.get(k, "") for k in COLUMNAS})
            fh.flush()

        # Calentamiento: como BenchmarkRunner, el prompt de LLMBenchCollector sin restricción.
        r = motor.enviar(cab["instruccion_t1"], cab["warmup"], None, MAX_OUTPUT_TOKENS, SEMILLA_BASE)
        escribir({**r, "prompt_id": "warmup", "turno_numero": 1, "repeticion": 0, "semilla": SEMILLA_BASE,
                  "es_warmup": "true", "respuesta_generada": r["texto"], "timestamp_inicio": int(time.time() * 1000)})

        for rep in range(1, args.repeticiones + 1):
            semilla = SEMILLA_BASE + rep - 1
            for t in turnos:
                comun = {"prompt_id": t["prompt_id"], "turno_numero": t["turno_numero"], "repeticion": rep,
                         "semilla": semilla, "es_warmup": "false", "timestamp_inicio": int(time.time() * 1000)}
                modo_t1h = t["modo_t1h"]
                if args.modo != "t1" and modo_t1h == "T1-H_sin_slm":
                    escribir({**comun, "modo_t1": modo_t1h, "estado_verificador": t["veredicto_verificador"],
                              "paso_error_verificador": t["paso_error_verificador"], "respuesta_generada": t["respuesta_t1h"],
                              "total_ms": 0})
                elif args.modo != "t1" and modo_t1h == "T1-H_comentario":
                    regex = cab["regex_comentario_sin_latex" if args.gramatica == "sin_latex" else "regex_comentario"]
                    r = motor.enviar(instr_com, t[clave_com], regex, args.tokens, semilla)
                    comentario = r["texto"].strip()
                    respuesta = t["respuesta_t1h"].replace(MARCADOR, json.dumps(comentario, ensure_ascii=False)) \
                        if not r["error"] else ""
                    escribir({**comun, **r, "modo_t1": modo_t1h, "estado_verificador": t["veredicto_verificador"],
                              "paso_error_verificador": t["paso_error_verificador"], "respuesta_generada": respuesta,
                              "comentario": comentario, "turno_enviado": t[clave_com]})
                else:
                    r = motor.enviar(cab["instruccion_t1"], t["turno"], t["regex_t1"], MAX_OUTPUT_TOKENS, semilla)
                    escribir({**comun, **r, "modo_t1": "T1" if args.modo == "t1" else "T1-H_respaldo_T1",
                              "estado_verificador": "" if args.modo == "t1" else "no_verificable",
                              "respuesta_generada": completar_veredicto(t["estructura"], r["texto"]),
                              "turno_enviado": t["turno"]})
                print(f"[{rep}] {t['prompt_id']} t{t['turno_numero']} {modo_t1h if args.modo != 't1' else 'T1'}", flush=True)
    print(f"CSV: {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
