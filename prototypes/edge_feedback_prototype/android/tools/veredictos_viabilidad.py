"""Veredictos del estudio de viabilidad Edge (VR6; PLAN-edge-analysis.md, fase 3; EDGE_VIABILITY_PROTOCOL.md §5).

Por celda: memoria A y B, puertas EV-G1 a EV-G5, activación del módulo local y evaluación local; por teléfono,
EV-G6 y la propuesta de modelo (§5.2) con las entradas del umbral mínimo de hardware (§5.3); y EV-S10 sobre los
ítems del banco que cubren las destrezas de la nube. Los umbrales vienen de ``umbrales_viabilidad.json`` (EA-D9);
ninguno está en el código.

Cada veredicto es «cumple», «no cumple» o «no disponible» (con el motivo). Una combinación cumple solo si todas sus
partes cumplen; si alguna no cumple, no cumple; si no, queda no disponible. La propuesta de modelo y el umbral de
hardware son propuestas para el equipo: no se registran sin el autor.
"""
import hashlib
import json
from pathlib import Path

UMBRALES = Path(__file__).resolve().parent / "umbrales_viabilidad.json"
DESTREZAS = Path(__file__).resolve().parent / "destrezas_banco_v9.json"
CUMPLE, NO_CUMPLE, NO_DISPONIBLE = "cumple", "no cumple", "no disponible"


def cargar_umbrales(ruta: Path = UMBRALES) -> dict:
    texto = Path(ruta).read_bytes()
    return {**json.loads(texto), "_archivo": Path(ruta).name, "_sha256": hashlib.sha256(texto).hexdigest()}


def _v(estado: str, **detalle) -> dict:
    return {"veredicto": estado, **detalle}


def _nd(motivo: str) -> dict:
    return _v(NO_DISPONIBLE, motivo=motivo)


def combinar(partes: dict) -> dict:
    estados = [p["veredicto"] for p in partes.values()]
    if NO_CUMPLE in estados:
        estado = NO_CUMPLE
    elif NO_DISPONIBLE in estados:
        estado = NO_DISPONIBLE
    else:
        estado = CUMPLE
    return _v(estado, partes={k: p["veredicto"] for k, p in partes.items()})


def _disponible(metrica) -> bool:
    return isinstance(metrica, dict) and metrica.get("disponible", True)


# ------------------------------------------------------------------ por celda
def memoria(m: dict, u: dict) -> dict:
    p2, p1, s8 = m.get("EV-P2"), m.get("EV-P1"), m.get("EV-S8")
    if not _disponible(p2):
        return {"A": _nd("sin RAM pico"), "B": _nd("sin RAM pico")}
    pico = p2["maximo_mb"]
    lim = u["memoria"]
    if _disponible(s8):
        a = _v(CUMPLE if pico <= lim["A_ram_pico_mb_max"] and s8["pesos_mb"] <= lim["A_pesos_mb_max"] else NO_CUMPLE,
               ram_pico_mb=pico, pesos_mb=s8["pesos_mb"])
    else:
        a = _nd("sin el tamaño de los pesos (bitácora)") if pico <= lim["A_ram_pico_mb_max"] else _v(NO_CUMPLE, ram_pico_mb=pico)
    porcentaje = p2.get("porcentaje_memtotal")
    if porcentaje is None:
        b = _nd("sin MemTotal")
    elif porcentaje > lim["B_ram_pico_pct_memtotal_max"]:
        b = _v(NO_CUMPLE, porcentaje_memtotal=porcentaje)
    elif not _disponible(p1):
        b = _nd("sin bitácora: no se sabe si hubo OOM")
    else:
        b = _v(CUMPLE if not p1["cierres"].get("OOM") else NO_CUMPLE, porcentaje_memtotal=porcentaje, oom=p1["cierres"].get("OOM", 0))
    return {"A": a, "B": b}


def ev_g1(m: dict, u: dict) -> dict:
    p1 = m.get("EV-P1")
    if not _disponible(p1):
        return _nd("sin bitácora")
    cierres = sum(n for tipo, n in p1["cierres"].items() if tipo != "ninguno")
    return _v(CUMPLE if cierres <= u["EV-G1"]["cierres_max"] else NO_CUMPLE, cierres=cierres)


def ev_g2(mem: dict) -> dict:
    estados = [mem["A"]["veredicto"], mem["B"]["veredicto"]]
    if CUMPLE in estados:
        return _v(CUMPLE, lectura="A" if mem["A"]["veredicto"] == CUMPLE else "B")
    return _v(NO_DISPONIBLE if NO_DISPONIBLE in estados else NO_CUMPLE, lectura=None)


def ev_g3(m: dict, u: dict) -> dict:
    """Latencia (protocolo v0.9, ADR-017): proporción de casos de T2 terminados dentro del presupuesto."""
    p9 = m.get("EV-P9")
    if not _disponible(p9) or p9["celda"]["proporcion"] is None:
        return _nd("sin sesiones de T2 (EV-P9)")
    a_tiempo = p9["celda"]["proporcion"]
    ok = a_tiempo >= u["EV-G3"]["t2_a_tiempo_min"]
    return _v(CUMPLE if ok else NO_CUMPLE, a_tiempo=a_tiempo, presupuesto_ms=u["EV-G3"]["presupuesto_ms"])


def ev_g5(m: dict, u: dict) -> dict:
    p6 = m.get("EV-P6")
    if not _disponible(p6) or p6["celda"]["proporcion"] is None:
        return _nd("sin sesiones de T2")
    valor = p6["celda"]["proporcion"]
    return _v(CUMPLE if valor >= u["EV-G5"]["retroalimentacion_aceptada_min"] else NO_CUMPLE, retroalimentacion_aceptada=valor)


def ev_g4(intervalos: dict, u: dict) -> dict:
    p5, g4 = intervalos.get("EV-P5"), intervalos.get("EV-G4")
    if not p5 or not g4:
        return _nd("sin sesiones de T1")
    if not g4.get("disponible", True):
        return _nd(g4["motivo"])
    lim = u["EV-G4"]
    estimacion, ic = p5["ic"]["estimacion"], p5["ic"]["ic95"]
    ok = estimacion >= lim["exactitud_min"] and ic[0] >= lim["ic_inferior_min"] and (g4["supera_la_base"] or not lim["superar_linea_base"])
    if g4["provisional"] and ok:
        return _nd("la línea base más fuerte no se pudo calcular (falta --verificador): " + (g4.get("motivo") or ""))
    return _v(CUMPLE if ok else NO_CUMPLE, exactitud=estimacion, ic95=ic, linea_base=g4["linea_base"],
              diferencia_ic95=g4["diferencia_slm_menos_base"]["ic95"], provisional=g4["provisional"])


def veredictos_celda(celda: dict, u: dict) -> dict:
    m, intervalos = celda["metricas"], celda["intervalos"]
    mem = memoria(m, u)
    g = {"EV-G1": ev_g1(m, u), "EV-G2": ev_g2(mem), "EV-G3": ev_g3(m, u), "EV-G5": ev_g5(m, u), "EV-G4": ev_g4(intervalos, u)}
    activacion = combinar({k: g[k] for k in ("EV-G1", "EV-G2", "EV-G3", "EV-G5")})
    evaluacion = combinar({"activacion": activacion, "EV-G4": g["EV-G4"]})
    return {"memoria": mem, **g, "activacion": activacion, "evaluacion_local": evaluacion}


# ------------------------------------------------------------------ por teléfono
def ev_g6(celdas_t0: list[dict], u: dict) -> dict:
    """Funcionamiento mínimo (§5.4) con las celdas de T0 del teléfono."""
    if not celdas_t0:
        return _nd("el teléfono no tiene sesiones de T0")
    lim = u["EV-G6"]
    resueltos = sum(c["metricas"]["EV-P8"]["resueltos"]["aciertos"] for c in celdas_t0)
    sesiones = sum(c["sesiones"].get("T0", 0) for c in celdas_t0)
    esperados = lim["casos_t0"] * sesiones
    conmutacion = [c["metricas"]["EV-P8"]["conmutacion_plantilla_ms"] for c in celdas_t0]
    p1 = [c["metricas"]["EV-P1"] for c in celdas_t0]
    partes = {"casos": _v(CUMPLE if resueltos == esperados else NO_CUMPLE, resueltos=resueltos, esperados=esperados)}
    partes["cierres"] = (_v(CUMPLE if sum(sum(n for t, n in x["cierres"].items() if t != "ninguno") for x in p1) <= lim["cierres_max"] else NO_CUMPLE)
                         if all(_disponible(x) for x in p1) else _nd("sin bitácora"))
    partes["conmutacion"] = (_v(CUMPLE if max(x["mediana"] for x in conmutacion) <= lim["conmutacion_mediana_ms_max"] else NO_CUMPLE)
                             if all(_disponible(x) and "mediana" in x for x in conmutacion) else _nd("sin conmutacion_plantilla_ms (VR5)"))
    return combinar(partes)


def _diferencia_ev_p6(comparaciones: list[dict], a: dict, b: dict):
    for c in comparaciones:
        if c["metrica"] == "EV-P6" and {tuple(c["a"].values()), tuple(c["b"].values())} == {tuple(a.values()), tuple(b.values())}:
            return c["diferencia_a_menos_b"]
    return None


def propuesta_modelo(celdas: list[dict], comparaciones: list[dict]) -> dict:
    """§5.2: primero llama.cpp (mayor EV-P6; empate si el IC de la diferencia cruza cero: EV-P5, menor RAM, menor TTFT
    en T2); LiteRT-LM solo si ninguna celda de llama.cpp activa el módulo. Es una propuesta para el equipo."""
    def activa(c):
        return c["veredictos"]["activacion"]["veredicto"] == CUMPLE

    def clave(c):
        m = c["metricas"]
        p6 = m["EV-P6"]["celda"]["proporcion"] if _disponible(m.get("EV-P6")) else -1
        p5 = m["EV-P5"]["celda"]["proporcion"] if _disponible(m.get("EV-P5")) and m["EV-P5"]["celda"]["proporcion"] is not None else -1
        ram = m["EV-P2"]["maximo_mb"] if _disponible(m.get("EV-P2")) else float("inf")
        ttft = ((m.get("EV-P3") or {}).get("T2") or {}).get("mediana", float("inf"))
        return (-p6, -p5, ram, ttft)

    for brazo, desviacion in (("llama.cpp", None), ("LiteRT-LM", "se elige LiteRT-LM porque ninguna celda de llama.cpp activa el módulo: desviación de la propuesta (ADR-008)")):
        candidatas = sorted([c for c in celdas if c["celda"]["runtime"] == brazo and activa(c)], key=clave)
        if not candidatas:
            continue
        elegida = candidatas[0]
        empate = None
        if len(candidatas) > 1:
            dif = _diferencia_ev_p6(comparaciones, elegida["celda"], candidatas[1]["celda"])
            empate = bool(dif and dif["ic95"] and dif["ic95"][0] <= 0 <= dif["ic95"][1])
        return {"propuesta": elegida["celda"], "brazo": brazo, "desviacion": desviacion,
                "empate_en_ev_p6": empate, "orden": [c["celda"] for c in candidatas], "estado": "propuesta para el equipo"}
    sin_runtime = [c for c in celdas if c["celda"]["runtime"] not in ("llama.cpp", "LiteRT-LM")]
    if sin_runtime:
        return _nd("hay celdas sin runtime: la regla del brazo principal no se puede aplicar")
    return {"propuesta": None, "estado": "ninguna celda activa el módulo: degradación controlada (§5.4)"}


def entradas_umbral_hardware(celda: dict, filas_gama: str | None, u: dict) -> dict:
    """§5.3: entradas del umbral de la celda propuesta; el umbral lo fija el equipo con los teléfonos de gama baja y media."""
    m = celda["metricas"]
    pico = m["EV-P2"]["maximo_mb"] if _disponible(m.get("EV-P2")) else None
    s8 = m.get("EV-S8")
    return {"gama_del_telefono": filas_gama,
            "ram_disponible_minima_mb": round(pico * u["umbral_hardware"]["margen_ram"], 1) if pico else None,
            "ram_total_del_telefono_mb": m["EV-P2"].get("memtotal_mb") if _disponible(m.get("EV-P2")) else None,
            "almacenamiento_mb": (s8["pesos_mb"] + (s8["cache_runtime_mb"] or 0)) if _disponible(s8) else None,
            "nota": "fija el mínimo solo un teléfono de gama baja o media; el de gama alta se reporta"}


# ------------------------------------------------------------------ EV-S10
def ev_s10(casos_t1: list[dict], mapa: dict) -> dict:
    """EV-P5 en los ítems del banco que cubren las destrezas de la nube, por destreza y en conjunto; descriptivo."""
    por_destreza, conjunto = {}, [0, 0]
    for c in casos_t1:
        destrezas = mapa.get(c["conglomerado"])
        if not destrezas:
            continue
        conjunto[0] += int(c["valor"])
        conjunto[1] += 1
        for d in destrezas:
            a = por_destreza.setdefault(d, [0, 0])
            a[0] += int(c["valor"])
            a[1] += 1
    if not conjunto[1]:
        return _nd("los turnos de T1 no incluyen los ítems alineados (¿banco anterior a la v9?)")
    def p(a, n):
        return {"aciertos": a, "n": n, "proporcion": round(a / n, 4)}
    return {"conjunto": p(*conjunto), "por_destreza": {d: p(*v) for d, v in sorted(por_destreza.items())},
            "nota": "solo descriptivo: uno o dos ítems por destreza, sin inferencia"}


def cargar_destrezas(ruta: Path = DESTREZAS) -> dict:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))["items"]
