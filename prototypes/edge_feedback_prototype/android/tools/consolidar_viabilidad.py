"""Consolidación del estudio de viabilidad Edge (VR6; PLAN-edge-analysis.md, fase 1).

Lee los CSV de la app, la bitácora por sesión (``bitacora.csv``, Anexo A del protocolo) y las fichas de los
teléfonos, y calcula por celda (teléfono × modelo × runtime × backend) las métricas descriptivas de la §3 del
protocolo Edge: EV-P1 a EV-P8 y EV-S1, EV-S2, EV-S4, EV-S6, EV-S8 y EV-S9 (fase 1), y sus IC por bootstrap por
conglomerados, la comparación de EV-G4 con la línea base sin modelo más fuerte, la sensibilidad sin la primera
sesión y las diferencias pareadas dentro de cada teléfono (fase 2, intervalos_viabilidad.py), y los veredictos de la
§5 con los umbrales de umbrales_viabilidad.json (fase 3, veredictos_viabilidad.py).

Reglas (EDGE_VIABILITY_PROTOCOL.md §2.1, §2.6, §3; PLAN-edge-analysis.md EA-D1 a EA-D11):
  - La tarea sale de la columna ``tarea``; en los CSV anteriores, de ``tipo_inferencia``.
  - Una sesión es un CSV × ``repeticion`` (``run_id`` es único por fila); la bitácora se une por esas dos columnas.
  - EV-P5 usa la cuenta estricta de evaluar_veredictos.py (``turno_de_fila``): una salida sin veredicto es un error.
  - Una sesión con interrupción externa documentada en la bitácora se excluye y se reporta.
  - Una métrica sin su entrada se reporta como no disponible, con el motivo; nunca se adivina.

Uso (desde la carpeta del proyecto Android):
    python tools/consolidar_viabilidad.py ../../../data/results/edge_viability_<fecha>/<telefono>/*.csv \\
        --bitacora .../bitacora.csv --ficha .../ficha_<telefono>.txt \\
        --analisis ../../../data/results/edge_viability_<fecha>/analisis   # T-11 y analisis.json (fase 4, EA-O5)
Pruebas: python -m unittest discover -s tools -p "test_*.py"
"""
import argparse
import csv
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERRAMIENTAS = Path(__file__).resolve().parent
sys.path.insert(0, str(HERRAMIENTAS))

from bancos import cargar, cargar_carpeta  # noqa: E402
from evaluar_veredictos import BANCO, cargar_verificador, turno_de_fila, turnos_del_banco  # noqa: E402
import intervalos_viabilidad as iv  # noqa: E402
import veredictos_viabilidad as vv  # noqa: E402
import reporte_viabilidad as rv  # noqa: E402

TAREA_DE_TIPO = {"verificacion_procedimiento": "T1", "reformulacion_plantilla": "T2", "ninguna": "T0"}
COLUMNAS_MINIMAS = ("run_id", "device_id", "modelo", "backend", "prompt_id", "turno_numero", "version_prompt",
                    "es_warmup", "respuesta_generada", "tipo_inferencia")
COLUMNAS_BITACORA = ("fecha_hora", "telefono", "modelo", "runtime", "backend", "tarea", "ultimo_reinicio",
                     "bateria_inicio_pct", "bateria_fin_pct", "modo_avion", "temperatura_ambiente_c",
                     "estado_termico_inicial", "modo_puerta", "carga", "cierre", "interrupcion_externa", "pesos_mb",
                     "cache_runtime_mb", "csv", "repeticion", "incidencias")
CIERRES = ("ninguno", "OOM", "fallo_nativo", "cierre_sistema", "ANR")
CASOS_T0 = 45  # 15 ejercicios × 3 opciones (§6.1)
# Margen sobre el presupuesto de T2 para decidir que una sesión corrió sin tope. Es 0: en la corrida de Qwen3-1.7B del
# 2026-11-15 (sin tope) los dos casos más lentos duraron 8 081 y 8 117 ms, y un margen de 1 s no los detectaba.
MARGEN_SIN_TOPE_MS = 0


class ErrorContrato(ValueError):
    """Entrada que no cumple el contrato de la §3 del plan: se detiene con un mensaje claro."""


# ------------------------------------------------------------------ utilidades
def _bool(valor) -> bool:
    return str(valor).strip().lower() == "true"


def _num(valor):
    try:
        numero = float(str(valor).strip())
    except (TypeError, ValueError):
        return None
    return numero if math.isfinite(numero) else None


def no_disponible(motivo: str) -> dict:
    return {"disponible": False, "motivo": motivo}


def resumen(valores) -> dict | None:
    """Mediana, p95 (rango más cercano) y máximo; None si no hay valores."""
    datos = sorted(v for v in valores if v is not None)
    if not datos:
        return None
    p95 = datos[max(0, math.ceil(0.95 * len(datos)) - 1)]
    return {"n": len(datos), "mediana": round(statistics.median(datos), 3), "p95": round(p95, 3), "maximo": round(datos[-1], 3)}


def proporcion(aciertos: int, n: int) -> dict:
    return {"aciertos": aciertos, "n": n, "proporcion": round(aciertos / n, 4) if n else None}


# ------------------------------------------------------------------ carga
def cargar_csv(rutas) -> list[dict]:
    filas = []
    for ruta in rutas:
        with Path(ruta).open(encoding="utf-8-sig", newline="") as f:
            lector = csv.DictReader(f)
            faltan = [c for c in COLUMNAS_MINIMAS if c not in (lector.fieldnames or [])]
            if faltan:
                raise ErrorContrato(f"{Path(ruta).name}: faltan columnas {', '.join(faltan)}.")
            for fila in lector:
                filas.append({**fila, "_archivo": Path(ruta).name})
    return filas


def cargar_bitacora(ruta) -> list[dict]:
    if ruta is None:
        return []
    with Path(ruta).open(encoding="utf-8-sig", newline="") as f:
        lector = csv.DictReader(f)
        faltan = [c for c in COLUMNAS_BITACORA if c not in (lector.fieldnames or [])]
        if faltan:
            raise ErrorContrato(f"{Path(ruta).name}: la bitácora no sigue el Anexo A; faltan {', '.join(faltan)}.")
        filas = list(lector)
    for fila in filas:
        if fila["cierre"] and fila["cierre"] not in CIERRES:
            raise ErrorContrato(f"Bitácora, {fila['csv']} repetición {fila['repeticion']}: cierre «{fila['cierre']}»; use {', '.join(CIERRES)}.")
    return filas


def memtotal_mb(ficha) -> float | None:
    """MemTotal de la ficha del teléfono (``/proc/meminfo``), en MB."""
    m = re.search(r"MemTotal:\s*(\d+)\s*kB", Path(ficha).read_text(encoding="utf-8", errors="replace"))
    return round(int(m.group(1)) / 1024, 1) if m else None


def tarea(fila: dict) -> str | None:
    """Tarea de la fila. ``T1-H`` (verificador + SLM, ADR-013) se reconoce por ``modo_t1`` y se reporta aparte: sus
    filas llevan ``tipo_inferencia`` de T1 o «ninguna», que de otro modo se confundirían con T1 y T0."""
    explicita = (fila.get("tarea") or "").strip()
    if explicita:
        return explicita
    if (fila.get("modo_t1") or "").startswith("T1-H"):
        return "T1-H"
    return TAREA_DE_TIPO.get(fila.get("tipo_inferencia", ""))


def sesion(fila: dict) -> tuple:
    """Clave de la sesión: el CSV y la repetición dentro de él (``run_id`` es único por fila)."""
    return (fila["_archivo"], (fila.get("repeticion") or "1").strip() or "1")


def sesion_de_bitacora(fila: dict) -> tuple:
    return (fila["csv"].strip(), (fila["repeticion"] or "1").strip() or "1")


def modulo_desactivado(fila: dict) -> bool:
    """Caso de una sesión de T2 servido con el módulo local desactivado: no hubo reformulación."""
    return _bool(fila.get("_modulo_desactivado"))


def reasignar_t2_con_modulo_desactivado(filas: list[dict], bitacora: list[dict]) -> Counter:
    """Si el motor deja de estar listo a mitad de una sesión de T2 (p. ej., no responde a la cancelación tras el tope,
    `LocalSlmEngine`), la app sirve la plantilla sin conexión y la fila lleva `tipo_inferencia` «ninguna», que `tarea`
    leería como T0. Si la bitácora dice que la sesión era de T2, la fila se queda en T2 marcada `_modulo_desactivado`:
    cuenta como no a tiempo (EV-P9) y no aceptada (EV-P6). Devuelve los casos reasignados por sesión."""
    tareas = {sesion_de_bitacora(b): (b.get("tarea") or "").strip() for b in bitacora}
    reasignados = Counter()
    for f in filas:
        if tarea(f) == "T0" and tareas.get(sesion(f)) == "T2":
            f["tarea"], f["_modulo_desactivado"] = "T2", "true"
            reasignados[sesion(f)] += 1
    return reasignados


def runtime(fila: dict, por_sesion: dict) -> str | None:
    return (fila.get("runtime") or "").strip() or (por_sesion.get(sesion(fila)) or {}).get("runtime") or None


def clave_celda(fila: dict, por_sesion: dict) -> tuple:
    return (fila["device_id"], fila["modelo"], runtime(fila, por_sesion) or "desconocido", fila["backend"])


# ------------------------------------------------------------------ métricas
def _ev_p5(sesiones_t1: dict, bancos: dict) -> dict:
    banco, por_banco = bancos["banco"], bancos["por_banco"]
    por_sesion, total, n = {}, 0, 0
    turnos_por_categoria = defaultdict(lambda: [0, 0])
    for clave, filas in sesiones_t1.items():
        turnos = []
        for fila in filas:
            turno = turno_de_fila(fila, banco, por_banco, bancos.get("verificador") or {})
            if turno is not None:
                turnos.append(turno)
                cat = turnos_por_categoria[fila.get("categoria_prompt") or "sin_categoria"]
                cat[0] += turno["modelo"] == turno["esperado"]
                cat[1] += 1
        aciertos = sum(t["modelo"] == t["esperado"] for t in turnos)
        por_sesion[" · ".join(clave)] = proporcion(aciertos, len(turnos))
        total += aciertos
        n += len(turnos)
    return {"celda": proporcion(total, n), "por_sesion": por_sesion,
            "por_categoria": {k: proporcion(*v) for k, v in sorted(turnos_por_categoria.items())}}


def _ttft(filas: list[dict]) -> dict | None:
    motor = [_num(f.get("ttft_motor_ms")) for f in filas]
    if any(v is not None for v in motor):
        return {"fuente": "ttft_motor_ms", **resumen(motor)}
    total = resumen(_num(f.get("ttft_ms")) for f in filas)
    return {"fuente": "ttft_ms", **total} if total else None


def _duraciones(filas: list[dict]):
    for f in filas:
        inicio, fin = _num(f.get("timestamp_inicio")), _num(f.get("timestamp_fin"))
        if inicio is not None and fin is not None and fin >= inicio:
            yield fin - inicio


def _energia(sesiones: dict) -> dict:
    """EV-S4: caída de batería por 100 casos y, con voltaje y corriente, julios por token."""
    caidas, julios, tokens = [], 0.0, 0.0
    con_voltaje = False
    for filas in sesiones.values():
        inicio, fin = _num(filas[0].get("bateria_pct_inicio")), _num(filas[-1].get("bateria_pct_fin"))
        if inicio is not None and fin is not None and filas:
            caidas.append((inicio - fin) / len(filas) * 100)
        for f in filas:
            voltaje, corriente = _num(f.get("bateria_voltaje_mv")), _num(f.get("bateria_corriente_ua"))
            duracion = next(_duraciones([f]), None)
            decode = _num(f.get("tokens_decode_motor"))
            if voltaje is not None and corriente is not None and duracion is not None and decode:
                con_voltaje = True
                julios += (voltaje / 1000) * (abs(corriente) / 1_000_000) * (duracion / 1000)
                tokens += decode
    salida = {"caida_pct_por_100_casos": resumen(caidas)}
    salida["julios_por_token"] = (round(julios / tokens, 5) if con_voltaje and tokens
                                  else no_disponible("sin bateria_voltaje_mv o bateria_corriente_ua (VR5)"))
    return salida


def metricas_celda(sesiones: dict, bitacora_celda: list[dict], bancos: dict, memtotal: float | None) -> dict:
    """Métricas descriptivas de una celda. ``sesiones``: tarea → (CSV, repetición) → filas sin warm-up."""
    todas = [f for por_run in sesiones.values() for filas in por_run.values() for f in filas]
    m: dict = {}

    # EV-P1: estabilidad, con la bitácora.
    if bitacora_celda:
        cierres = Counter(b["cierre"] or "ninguno" for b in bitacora_celda)
        m["EV-P1"] = {**proporcion(cierres["ninguno"], len(bitacora_celda)), "cierres": dict(cierres)}
    else:
        m["EV-P1"] = no_disponible("sin bitácora: los cierres (OOM, ANR, fallo nativo, cierre del sistema) solo están ahí")

    # EV-P2: RAM pico.
    pico = resumen(_num(f.get("ram_pico_mb")) for f in todas if tarea(f) in ("T1", "T2", "T3"))
    pico_carga = resumen(_num(f.get("ram_pico_carga_mb")) for f in todas)
    referencia = memtotal if memtotal else next((_num(f.get("ram_total_mb")) for f in todas if _num(f.get("ram_total_mb"))), None)
    maximo = max([x["maximo"] for x in (pico, pico_carga) if x] or [None]) if (pico or pico_carga) else None
    m["EV-P2"] = ({"ram_pico_mb": pico, "ram_pico_carga_mb": pico_carga, "maximo_mb": maximo,
                   "memtotal_mb": referencia, "fuente_memtotal": "ficha" if memtotal else "ram_total_mb de la app",
                   "porcentaje_memtotal": round(100 * maximo / referencia, 1) if maximo and referencia else None}
                  if maximo is not None else no_disponible("sin ram_pico_mb"))

    # EV-P3 y EV-P4, por tarea.
    m["EV-P3"] = {t: _ttft(list(f for filas in sesiones[t].values() for f in filas)) for t in sorted(sesiones)}
    m["EV-P4"] = {t: resumen(_num(f.get("decode_tokens_por_segundo_motor")) for filas in sesiones[t].values() for f in filas)
                  for t in ("T1", "T2") if t in sesiones}

    # EV-P5 y EV-S6 (por categoría): T1.
    if "T1" in sesiones:
        p5 = _ev_p5(sesiones["T1"], bancos)
        m["EV-P5"] = {"celda": p5["celda"], "por_sesion": p5["por_sesion"]}
        t1 = [f for filas in sesiones["T1"].values() for f in filas]
        categorias = sorted({f.get("categoria_prompt") or "sin_categoria" for f in t1})
        m["EV-S6"] = {c: {"EV-P3": _ttft([f for f in t1 if (f.get("categoria_prompt") or "sin_categoria") == c]),
                          "EV-P4": resumen(_num(f.get("decode_tokens_por_segundo_motor")) for f in t1
                                           if (f.get("categoria_prompt") or "sin_categoria") == c),
                          "EV-P5": p5["por_categoria"].get(c)} for c in categorias}
        m["EV-S1"] = {"json_valido": proporcion(sum(_bool(f.get("json_valido")) for f in t1), len(t1)),
                      "salida_truncada": proporcion(sum(_bool(f.get("salida_truncada")) for f in t1), len(t1))}
    else:
        m["EV-P5"] = m["EV-S6"] = m["EV-S1"] = no_disponible("la celda no tiene sesiones de T1")
    if "T1-H" in sesiones:
        p5h = _ev_p5(sesiones["T1-H"], bancos)
        m["EV-P5 (T1-H)"] = {"celda": p5h["celda"], "por_sesion": p5h["por_sesion"],
                             "nota": "resultado de un sistema (verificador + SLM, ADR-013), no del modelo; no entra en EV-G4"}

    # EV-P6 y EV-S9: T2.
    if "T2" in sesiones:
        t2 = [f for filas in sesiones["T2"].values() for f in filas]
        aceptado = lambda f: _bool(f.get("guardrails_ok")) and not _bool(f.get("timeout")) and not modulo_desactivado(f)
        aceptados = sum(aceptado(f) for f in t2)
        m["EV-P6"] = {"celda": proporcion(aceptados, len(t2)),
                      "por_sesion": {" · ".join(r): proporcion(sum(aceptado(f) for f in filas), len(filas))
                                     for r, filas in sesiones["T2"].items()}}
        m["EV-S9"] = dict(Counter(f["regla_guardrail"] for f in t2 if f.get("regla_guardrail")))
        # EV-P9 (protocolo v0.9, ADR-017): reformulación terminada dentro del presupuesto, sin `timeout`.
        # Los casos con el módulo desactivado no son reformulaciones: no cuentan a tiempo y su duración (la plantilla
        # sin conexión, en milisegundos) no entra en la distribución; se informan aparte.
        desactivados = sum(modulo_desactivado(f) for f in t2)
        duraciones = sorted(_duraciones([f for f in t2 if not modulo_desactivado(f)]))
        duracion = resumen(duraciones)
        if duracion:
            duracion["p90"] = round(duraciones[max(0, math.ceil(0.90 * len(duraciones)) - 1)], 3)
        m["EV-P9"] = {"celda": proporcion(sum(not _bool(f.get("timeout")) and not modulo_desactivado(f) for f in t2), len(t2)),
                      "duracion_ms": duracion}
        if desactivados:
            m["EV-P9"]["casos_modulo_desactivado"] = desactivados
    else:
        m["EV-P6"] = m["EV-S9"] = m["EV-P9"] = no_disponible("la celda no tiene sesiones de T2 (modo de reformulación: VR9)")

    # EV-P7: carga en frío y en caliente, con la bitácora.
    carga = {sesion_de_bitacora(b): b["carga"] for b in bitacora_celda}
    por_tipo = defaultdict(list)
    for por_run in sesiones.values():
        for clave, filas in por_run.items():
            valor = next((_num(f.get("carga_modelo_ms")) for f in filas if _num(f.get("carga_modelo_ms")) is not None), None)
            if valor is not None:
                por_tipo[carga.get(clave) or "sin_distincion"].append(valor)
    m["EV-P7"] = {k: resumen(v) for k, v in sorted(por_tipo.items())} or no_disponible("sin carga_modelo_ms")

    # EV-P8: funcionamiento mínimo en T0.
    if "T0" in sesiones:
        t0 = [f for filas in sesiones["T0"].values() for f in filas]
        resueltos = sum((f.get("fuente_feedback") or "").startswith("STATIC_TEMPLATE") for f in t0)
        conmutacion = resumen(_num(f.get("conmutacion_plantilla_ms")) for f in t0)
        m["EV-P8"] = {"resueltos": proporcion(resueltos, CASOS_T0 * len(sesiones["T0"])),
                      "conmutacion_plantilla_ms": conmutacion or no_disponible("sin conmutacion_plantilla_ms (VR5)")}
    else:
        m["EV-P8"] = no_disponible("la celda no tiene sesiones de T0")

    # EV-S2: lectura del prompt y duración por tarea.
    m["EV-S2"] = {t: {"prefill_tokens_por_segundo": resumen(_num(f.get("prefill_tokens_por_segundo_motor")) for filas in por_run.values() for f in filas),
                      "duracion_ms": resumen(d for filas in por_run.values() for d in _duraciones(filas))}
                  for t, por_run in sorted(sesiones.items())}

    # EV-S4: energía (se reporta sobre T3 si existe; si no, sobre todas las sesiones).
    m["EV-S4"] = _energia(sesiones.get("T3") or {r: f for por_run in sesiones.values() for r, f in por_run.items()})
    m["EV-S4"]["sesiones"] = "T3" if "T3" in sesiones else "todas (no hay T3)"

    # EV-S8: almacenamiento, con la bitácora.
    pesos = next((_num(b["pesos_mb"]) for b in bitacora_celda if _num(b["pesos_mb"]) is not None), None)
    cache = next((_num(b["cache_runtime_mb"]) for b in bitacora_celda if _num(b["cache_runtime_mb"]) is not None), None)
    m["EV-S8"] = {"pesos_mb": pesos, "cache_runtime_mb": cache} if pesos is not None else no_disponible("sin pesos_mb en la bitácora")
    return m


# ------------------------------------------------------------------ consolidación
def marcar_sesiones_sin_tope(filas: list[dict], presupuesto_ms: float) -> list[tuple]:
    """VR9: una sesión de T2 corrida sin el tope de 8 s (diagnóstico, `-e presupuesto no`) nunca marca `timeout`, así
    que EV-P6 y EV-P9 la contarían toda a tiempo. Si algún caso sin `timeout` dura más que el presupuesto más
    MARGEN_SIN_TOPE_MS, la sesión no tuvo tope o tiene casos al límite: en sus filas, `timeout` pasa a ser «duración > presupuesto» (la misma
    medida que EV-P9, timestamp_fin − timestamp_inicio) y la fila queda marcada en `_timeout_por_duracion`. Devuelve
    las sesiones marcadas. Con el tope activo no cambia nada."""
    por_sesion = defaultdict(list)
    for f in filas:
        if tarea(f) == "T2" and not _bool(f.get("es_warmup")):
            por_sesion[sesion(f)].append(f)
    marcadas = []
    for clave, grupo in sorted(por_sesion.items()):
        duraciones = [next(_duraciones([f]), None) for f in grupo]
        if not any(d is not None and d > presupuesto_ms + MARGEN_SIN_TOPE_MS and not _bool(f.get("timeout"))
                   for f, d in zip(grupo, duraciones)):
            continue
        for f, d in zip(grupo, duraciones):
            if d is not None:
                f["timeout"] = str(d > presupuesto_ms).lower()
                f["_timeout_por_duracion"] = True
        marcadas.append(clave)
    return marcadas


def consolidar(filas: list[dict], bitacora: list[dict], bancos: dict, memtotal: dict | None = None,
               remuestreos: int = iv.REMUESTREOS, semilla: int = iv.SEMILLA, umbrales: dict | None = None,
               destrezas: dict | None = None) -> dict:
    """Agrupa por celda, tarea y sesión, aplica las exclusiones de la §2.6 y calcula las métricas de cada celda."""
    memtotal = memtotal or {}
    umbrales = umbrales or vv.cargar_umbrales()
    destrezas = destrezas if destrezas is not None else vv.cargar_destrezas()
    filas = [dict(f) for f in filas]  # marcar_sesiones_sin_tope cambia filas; no se tocan las del llamador
    reasignados = reasignar_t2_con_modulo_desactivado(filas, bitacora)
    sin_tope = marcar_sesiones_sin_tope(filas, umbrales["EV-G3"]["presupuesto_ms"])
    gama = {}
    por_sesion = {sesion_de_bitacora(b): b for b in bitacora}
    excluidas = sorted({sesion_de_bitacora(b) for b in bitacora if b["interrupcion_externa"].strip()})
    celdas: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    sin_tarea = Counter()
    for fila in filas:
        if _bool(fila.get("es_warmup")) or sesion(fila) in excluidas:
            continue
        t = tarea(fila)
        if t is None:
            sin_tarea[fila["_archivo"]] += 1
            continue
        celdas[clave_celda(fila, por_sesion)][t][sesion(fila)].append(fila)
        if fila.get("gama") and fila["device_id"] not in gama:
            gama[fila["device_id"]] = fila["gama"]
    resultado, con_casos = [], []
    for clave, sesiones in sorted(celdas.items()):
        telefono, modelo, rt, backend = clave
        # La bitácora se une por sesión (CSV y repetición), la misma clave que usa el resto del análisis: en T0 la app
        # deja `backend` vacío y la bitácora puede anotar otro, así que la clave completa de la celda no siempre coincide.
        de_la_celda = {s for por in sesiones.values() for s in por}
        bitacora_celda = [b for b in bitacora if sesion_de_bitacora(b) not in excluidas and sesion_de_bitacora(b) in de_la_celda]
        por_tarea = {t: dict(por) for t, por in sesiones.items()}
        casos = {"T1": iv.casos_t1(por_tarea.get("T1") or {}, turno_de_fila, bancos),
                 "T1-H": iv.casos_t1(por_tarea.get("T1-H") or {}, turno_de_fila, bancos),
                 "T2": iv.casos_t2(por_tarea.get("T2") or {}), "T0": iv.casos_t0(por_tarea.get("T0") or {})}
        orden = {t: iv.orden_de_sesiones(por) for t, por in por_tarea.items()}
        celda = {"telefono": telefono, "modelo": modelo, "runtime": rt, "backend": backend}
        metricas = metricas_celda(por_tarea, bitacora_celda, bancos, memtotal.get(telefono))
        metricas["EV-S10"] = vv.ev_s10(casos["T1"], destrezas) if casos["T1"] else no_disponible("la celda no tiene sesiones de T1")
        metricas["EV-S7"] = no_disponible("requiere la decisión de la puerta en modo PRODUCCION frente al resultado (modo_puerta; VR5)")
        entrada = {"celda": celda, "sesiones": {t: len(por) for t, por in sorted(sesiones.items())}, "metricas": metricas,
                   "intervalos": iv.intervalos_celda(casos, orden, remuestreos, semilla)}
        entrada["veredictos"] = (vv.veredictos_celda(entrada, umbrales) if set(sesiones) != {"T0"}
                                 else {"nota": "celda solo de T0 (módulo local desactivado): cuenta para EV-G6, no tiene veredictos del SLM"})
        resultado.append(entrada)
        con_casos.append({"celda": celda, "casos": casos})
    advertencias = [f"{archivo}: {n} filas sin tarea reconocible" for archivo, n in sorted(sin_tarea.items())]
    for csv_, rep in sin_tope:
        advertencias.append(f"{csv_} · {rep}: sesión de T2 con casos sin timeout de más de 8 s (sin el tope o al límite); "
                            "«a tiempo» (EV-P6, EV-P9) se calculó con la duración del caso, no con la columna timeout.")
    for (csv_, rep), n in sorted(reasignados.items()):
        advertencias.append(f"{csv_} · {rep}: {n} casos de T2 con el módulo local desactivado (motor no listo, tipo_inferencia "
                            "«ninguna»); cuentan en T2 como no a tiempo y no aceptados (EV-P6, EV-P9).")
    if any(c["celda"]["runtime"] == "desconocido" for c in resultado):
        advertencias.append("Hay celdas sin runtime (columna runtime o bitácora): llama.cpp y LiteRT-LM no se distinguen.")
    comparaciones = iv.comparaciones_pareadas(con_casos, remuestreos, semilla)
    telefonos = {}
    for tel in sorted({c["celda"]["telefono"] for c in resultado}):
        del_telefono = [c for c in resultado if c["celda"]["telefono"] == tel]
        propuesta = vv.propuesta_modelo([c for c in del_telefono if set(c["sesiones"]) != {"T0"}], comparaciones)
        elegida = next((c for c in del_telefono if propuesta.get("propuesta") and c["celda"] == propuesta["propuesta"]), None)
        telefonos[tel] = {"gama": gama.get(tel), "EV-G6": vv.ev_g6([c for c in del_telefono if "T0" in c["sesiones"]], umbrales),
                          "propuesta_modelo": propuesta,
                          "umbral_hardware": vv.entradas_umbral_hardware(elegida, gama.get(tel), umbrales) if elegida else None}
    return {"plan": "PLAN-edge-analysis.md, fases 1 a 3", "bootstrap": {"remuestreos": remuestreos, "semilla": semilla},
            "umbrales": {"archivo": umbrales.get("_archivo"), "sha256": umbrales.get("_sha256"), "estado": umbrales.get("estado")},
            "celdas": resultado, "telefonos": telefonos, "comparaciones_en_el_telefono": comparaciones,
            "sesiones_excluidas": [{"csv": c, "repeticion": r} for c, r in excluidas],
            "sesiones_t2_sin_tope": [{"csv": c, "repeticion": r} for c, r in sin_tope],
            "advertencias": advertencias}


def cargar_bancos(banco: Path, carpeta: Path | None, verificador: Path | None = None) -> dict:
    return {"banco": turnos_del_banco(cargar(banco)), "por_banco": {k: turnos_del_banco(v) for k, v in cargar_carpeta(carpeta).items()},
            "verificador": cargar_verificador(verificador)}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="+", type=Path)
    ap.add_argument("--bitacora", type=Path)
    ap.add_argument("--ficha", type=Path, nargs="*", default=[], help="ficha_<telefono>.txt; el device_id va en el nombre: ficha_<device_id>.txt")
    ap.add_argument("--banco", type=Path, default=BANCO)
    ap.add_argument("--bancos", type=Path, help="carpeta con banco_prompts_v*.json, para CSV de varias versiones")
    ap.add_argument("--verificador", type=Path, help="CSV de StepVerifierTest con las líneas base numéricas (EV-G4)")
    ap.add_argument("--remuestreos", type=int, default=iv.REMUESTREOS)
    ap.add_argument("--semilla", type=int, default=iv.SEMILLA)
    ap.add_argument("--umbrales", type=Path, default=vv.UMBRALES, help="umbrales de la §3.3 y la §5 (EA-D9)")
    ap.add_argument("--salida", type=Path, help="solo el JSON del resultado (sin procedencia ni T-11)")
    ap.add_argument("--analisis", type=Path, help="carpeta nueva para T-11 (CSV y Markdown) y analisis.json con la "
                    "procedencia; EA-O5: data/results/edge_viability_<fecha>/analisis/. No debe existir.")
    args = ap.parse_args()
    if args.analisis and args.analisis.exists():
        print(f"Error: {args.analisis} ya existe: un análisis nuevo va a una carpeta nueva (EA-O5).")
        return 1
    try:
        filas = cargar_csv(args.csv)
        bitacora = cargar_bitacora(args.bitacora)
    except ErrorContrato as exc:
        print(f"Error: {exc}")
        return 1
    memtotal = {ficha.stem.removeprefix("ficha_"): memtotal_mb(ficha) for ficha in args.ficha}
    resultado = consolidar(filas, bitacora, cargar_bancos(args.banco, args.bancos, args.verificador), memtotal,
                           args.remuestreos, args.semilla, vv.cargar_umbrales(args.umbrales))
    for celda in resultado["celdas"]:
        c, p5 = celda["celda"], celda["metricas"]["EV-P5"]
        exactitud = p5["celda"]["proporcion"] if p5.get("celda") else "—"
        ic = (celda["intervalos"].get("EV-P5") or {}).get("ic") or {}
        g4 = celda["intervalos"].get("EV-G4")
        extra = f" IC {ic['ic95']}" if ic.get("ic95") else ""
        if g4 and g4.get("disponible", True):
            extra += f"; SLM − base {g4['linea_base']}: {g4['diferencia_slm_menos_base']['ic95']}{' (provisional)' if g4['provisional'] else ''}"
        elif g4:
            extra += "; EV-G4 no disponible"
        print(f"{c['telefono']} · {c['modelo']} · {c['runtime']} · {c['backend']}: sesiones {celda['sesiones']}; EV-P5 {exactitud}{extra}")
    for aviso in resultado["advertencias"]:
        print(f"  - {aviso}")
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.analisis:
        otros = [args.bitacora, *args.ficha, args.banco, args.verificador, args.umbrales, vv.DESTREZAS]
        if args.bancos:
            otros += sorted(args.bancos.glob("banco_prompts_v*.json"))
        proc = rv.procedencia(sys.argv, args.csv, otros, HERRAMIENTAS)
        for ruta in rv.escribir(args.analisis, resultado, proc):
            print(f"Escrito: {ruta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
