"""Intervalos y comparaciones del estudio de viabilidad Edge (VR6; PLAN-edge-analysis.md, fase 2).

- IC 95 % por bootstrap por conglomerados con percentiles (EDGE_VIABILITY_PROTOCOL.md §4.3): se remuestrean ítems en
  T1 y ejercicios en T0 y T2, con reemplazo, y se recalcula la proporción sobre los casos de los conglomerados elegidos.
- Diferencias pareadas por caso dentro de un teléfono (§4.4): cada celda se promedia sobre sus sesiones por caso y se
  restan los casos comunes; el conglomerado es el mismo.
- EV-G4 (§5.1): por turno, el SLM (promedio de las sesiones de la celda) menos la línea base sin modelo más fuerte de
  las tres (textual, numérica y numérica con forma) sobre los mismos turnos.
- Sensibilidad sin la primera sesión de cada celda (§2.6).

Solo biblioteca estándar. Lo usa consolidar_viabilidad.py.
"""
import random
from collections import defaultdict

REMUESTREOS = 10_000
SEMILLA = 42
BASES = ("forma", "numerica", "textual")  # orden de desempate: la más exigente primero
VERIFICADOR_A_BASE = {"base_forma": "forma", "base_numerica": "numerica"}


def bootstrap_conglomerados(casos: list[tuple], remuestreos: int = REMUESTREOS, semilla: int = SEMILLA) -> dict:
    """Media de los valores de ``casos`` (pares conglomerado, valor) y su IC 95 % por percentiles.

    Cada remuestreo elige tantos conglomerados como hay, con reemplazo, y promedia todos los casos de los elegidos.
    """
    if not casos:
        return {"estimacion": None, "ic95": None, "conglomerados": 0, "casos": 0}
    grupos: dict = defaultdict(list)
    for conglomerado, valor in casos:
        grupos[conglomerado].append(float(valor))
    sumas = [(sum(v), len(v)) for v in grupos.values()]
    estimacion = sum(s for s, _ in sumas) / sum(n for _, n in sumas)
    rng = random.Random(semilla)
    estadisticos = []
    for _ in range(remuestreos):
        elegidos = [sumas[rng.randrange(len(sumas))] for _ in sumas]
        estadisticos.append(sum(s for s, _ in elegidos) / sum(n for _, n in elegidos))
    estadisticos.sort()
    bajo = estadisticos[int(0.025 * (remuestreos - 1))]
    alto = estadisticos[int(round(0.975 * (remuestreos - 1)))]
    return {"estimacion": round(estimacion, 4), "ic95": [round(bajo, 4), round(alto, 4)],
            "conglomerados": len(sumas), "casos": len(casos)}


# ------------------------------------------------------------------ casos
def orden_de_sesiones(sesiones: dict) -> list:
    """Claves de sesión en orden de inicio (``timestamp_inicio`` mínimo); si falta, por la clave."""
    def inicio(clave):
        marcas = [float(f["timestamp_inicio"]) for f in sesiones[clave] if (f.get("timestamp_inicio") or "").strip()]
        return (min(marcas) if marcas else float("inf"), clave)
    return sorted(sesiones, key=inicio)


def casos_t1(sesiones_t1: dict, turno_de_fila, bancos: dict) -> list[dict]:
    """Un caso por turno evaluable: acierto del SLM y de cada línea base sin modelo (None si no está calculada)."""
    casos = []
    verificador = bancos.get("verificador") or {}
    for clave, filas in sesiones_t1.items():
        for fila in filas:
            turno = turno_de_fila(fila, bancos["banco"], bancos["por_banco"], verificador)
            if turno is None:
                continue
            # Sin «estructuras» en el banco (versiones anteriores) la línea base textual no está definida: None, no un
            # fallo. Con estructura, una línea base que no decide sí cuenta como fallo.
            bases = {"textual": (turno["base"][0] == turno["esperado"]) if turno.get("estructura") else None}
            for columna, nombre in VERIFICADOR_A_BASE.items():
                sin_slm = turno.get("sin_slm")
                bases[nombre] = (sin_slm[columna][0] == turno["esperado"]) if sin_slm else None
            casos.append({"sesion": clave, "conglomerado": turno["id"], "caso": (turno["id"], turno["turno"]),
                          "valor": float(turno["modelo"] == turno["esperado"]), "bases": bases,
                          "categoria": fila.get("categoria_prompt") or "sin_categoria"})
    return casos


def _bool(valor) -> bool:
    return str(valor).strip().lower() == "true"


def casos_t2(sesiones_t2: dict) -> list[dict]:
    return [{"sesion": clave, "conglomerado": f.get("prompt_id"), "caso": (f.get("prompt_id"), f.get("opcion_id")),
             "valor": float(_bool(f.get("guardrails_ok")) and not _bool(f.get("timeout")) and not _bool(f.get("_modulo_desactivado")))}
            for clave, filas in sesiones_t2.items() for f in filas]


def casos_t0(sesiones_t0: dict) -> list[dict]:
    return [{"sesion": clave, "conglomerado": f.get("prompt_id"), "caso": (f.get("prompt_id"), f.get("opcion_id")),
             "valor": float((f.get("fuente_feedback") or "").startswith("STATIC_TEMPLATE"))}
            for clave, filas in sesiones_t0.items() for f in filas]


# ------------------------------------------------------------------ por celda
def _ic(casos, remuestreos, semilla):
    return bootstrap_conglomerados([(c["conglomerado"], c["valor"]) for c in casos], remuestreos, semilla)


def promedio_por_caso(casos: list[dict]) -> dict:
    """caso → (conglomerado, media del valor sobre las sesiones)."""
    acumulado: dict = defaultdict(lambda: [None, 0.0, 0])
    for c in casos:
        a = acumulado[c["caso"]]
        a[0], a[1], a[2] = c["conglomerado"], a[1] + c["valor"], a[2] + 1
    return {caso: (conglomerado, suma / n) for caso, (conglomerado, suma, n) in acumulado.items()}


def comparacion_ev_g4(casos: list[dict], remuestreos: int, semilla: int) -> dict:
    """SLM − línea base más fuerte, por turno, con el IC por ítem (§5.1)."""
    por_caso = promedio_por_caso(casos)
    base_de_caso = {}
    for c in casos:
        base_de_caso[c["caso"]] = c["bases"]
    exactitud = {}
    for nombre in BASES:
        valores = [b[nombre] for b in base_de_caso.values()]
        exactitud[nombre] = None if any(v is None for v in valores) or not valores else round(sum(valores) / len(valores), 4)
    disponibles = [n for n in BASES if exactitud[n] is not None]
    if not disponibles:
        return {"disponible": False, "exactitud_lineas_base": exactitud,
                "motivo": "ninguna línea base está definida en todos los turnos de la celda (bancos sin «estructuras» o sin --verificador)"}
    mas_fuerte = max(disponibles, key=lambda n: (exactitud[n], -BASES.index(n)))
    diferencias = [(conglomerado, media - float(base_de_caso[caso][mas_fuerte])) for caso, (conglomerado, media) in por_caso.items()]
    ic = bootstrap_conglomerados(diferencias, remuestreos, semilla)
    return {"linea_base": mas_fuerte, "exactitud_lineas_base": exactitud,
            "provisional": len(disponibles) < len(BASES),
            "motivo": None if len(disponibles) == len(BASES) else "faltan las líneas base numéricas: use --verificador (StepVerifierTest)",
            "diferencia_slm_menos_base": ic,
            "supera_la_base": bool(ic["ic95"] and ic["ic95"][0] > 0)}


def intervalos_celda(casos: dict, orden: dict, remuestreos: int = REMUESTREOS, semilla: int = SEMILLA) -> dict:
    """IC de EV-P5, EV-P6 y EV-P8, la comparación de EV-G4 y la sensibilidad sin la primera sesión."""
    salida = {}
    for metrica, tarea_ in (("EV-P5", "T1"), ("EV-P5 (T1-H)", "T1-H"), ("EV-P6", "T2"), ("EV-P8", "T0")):
        lista = casos.get(tarea_) or []
        if not lista:
            continue
        sesiones = orden.get(tarea_) or []
        sin_primera = [c for c in lista if sesiones and c["sesion"] != sesiones[0]]
        salida[metrica] = {"ic": _ic(lista, remuestreos, semilla),
                           "sin_primera_sesion": _ic(sin_primera, remuestreos, semilla) if len(sesiones) > 1 else None}
    if casos.get("T1"):
        salida["EV-G4"] = comparacion_ev_g4(casos["T1"], remuestreos, semilla)
    return salida


def comparaciones_pareadas(celdas: list[dict], remuestreos: int = REMUESTREOS, semilla: int = SEMILLA) -> list[dict]:
    """Diferencias pareadas por caso entre celdas del mismo teléfono, en EV-P5 (T1) y EV-P6 (T2). Sin inferencia entre
    teléfonos (§4.5). ``celdas``: lista de {"celda": {...}, "casos": {"T1": [...], "T2": [...]}}."""
    salida = []
    for i, a in enumerate(celdas):
        for b in celdas[i + 1:]:
            if a["celda"]["telefono"] != b["celda"]["telefono"]:
                continue
            for metrica, tarea_ in (("EV-P5", "T1"), ("EV-P6", "T2")):
                pa, pb = promedio_por_caso(a["casos"].get(tarea_) or []), promedio_por_caso(b["casos"].get(tarea_) or [])
                comunes = sorted(set(pa) & set(pb), key=str)
                if not comunes:
                    continue
                diferencias = [(pa[c][0], pa[c][1] - pb[c][1]) for c in comunes]
                salida.append({"metrica": metrica, "a": a["celda"], "b": b["celda"], "casos_comunes": len(comunes),
                               "diferencia_a_menos_b": bootstrap_conglomerados(diferencias, remuestreos, semilla)})
    return salida
