"""Reportes del estudio de viabilidad Edge (VR6; PLAN-edge-analysis.md, fase 4; EDGE_VIABILITY_PROTOCOL.md §8).

Escribe, en una carpeta de análisis nueva (EA-O5: ``data/results/edge_viability_<fecha>/analisis/``):

- ``analisis.json``: el resultado completo de consolidar_viabilidad.py (métricas, intervalos, veredictos) con la
  procedencia: fecha, comando, commit y estado del árbol, y el SHA-256 de cada entrada y del archivo de umbrales.
- ``t11_viabilidad.csv``: una fila por celda (teléfono × modelo × runtime × backend) con las columnas de ``T-11``.
- ``t11_viabilidad.md``: la misma tabla, las propuestas por teléfono, las comparaciones pareadas dentro de cada
  teléfono, las métricas no disponibles con su motivo, las sesiones excluidas y las advertencias.

La carpeta no debe existir: un análisis nuevo nunca sobrescribe otro (``data/`` es de solo lectura). No hay
inferencia entre teléfonos ni redacción por gama (EA-D4): cada fila nombra su teléfono. Las propuestas de modelo y de
umbral de hardware son propuestas para el equipo (§5.2 y §5.3). Solo biblioteca estándar.
"""
import csv
import hashlib
import io
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ARCHIVO_JSON = "analisis.json"
ARCHIVO_CSV = "t11_viabilidad.csv"
ARCHIVO_MD = "t11_viabilidad.md"
VEREDICTOS = ("EV-G1", "EV-G2", "EV-G3", "EV-G4", "EV-G5")

COLUMNAS_T11 = (
    "telefono", "gama", "memtotal_mb", "modelo", "runtime", "backend", "sesiones_t1", "sesiones_t2", "sesiones_t0",
    "ev_p5_aciertos", "ev_p5_n", "ev_p5", "ev_p5_ic95_inf", "ev_p5_ic95_sup", "ev_p5_conglomerados",
    "ev_p5_sin_primera", "ev_g4_linea_base", "ev_g4_provisional", "ev_g4_slm_menos_base", "ev_g4_ic95_inf",
    "ev_g4_ic95_sup", "ev_p3_ttft_mediana_ms", "ev_p3_fuente", "ev_p4_decode_mediana_tps", "ev_p2_ram_pico_max_mb",
    "ev_p2_pct_memtotal", "ev_s1_json_valido", "ev_p6", "ev_p9", "ev_p9_duracion_mediana_ms", "memoria_a", "memoria_b", "ev_g1", "ev_g2", "ev_g3", "ev_g4",
    "ev_g5", "activacion", "evaluacion_local",
)


class CarpetaExistente(FileExistsError):
    """La carpeta de análisis ya existe: no se sobrescribe un análisis anterior."""


# ------------------------------------------------------------------ procedencia
def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with Path(ruta).open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def estado_git(carpeta: Path) -> dict:
    """Commit y estado de la carpeta del código; None si no hay git o la carpeta no está en un repositorio.

    `arbol_sucio` mira solo `carpeta` (scripts y `umbrales_viabilidad.json`): cambios sin commit o archivos
    sin rastrear dentro de ella. Los archivos sin rastrear del resto del repositorio, como los CSV de una
    corrida que aún no se commitea, no cuentan; las entradas se identifican por su SHA-256 en la procedencia.
    """
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=carpeta, capture_output=True, text=True, check=True).stdout.strip()
        sucio = subprocess.run(["git", "status", "--porcelain", "--", "."], cwd=carpeta, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "arbol_sucio": None}
    return {"commit": commit, "arbol_sucio": bool(sucio)}


def entradas(rutas) -> list[dict]:
    return [{"archivo": str(r), "sha256": sha256(r)} for r in rutas if r is not None and Path(r).is_file()]


def procedencia(comando: list[str], csvs, otros, carpeta_codigo: Path, ahora: datetime | None = None) -> dict:
    ahora = ahora or datetime.now(timezone.utc)
    return {"fecha_utc": ahora.strftime("%Y-%m-%dT%H:%M:%SZ"), "comando": comando, **estado_git(carpeta_codigo),
            "csv": entradas(csvs), "otras_entradas": entradas(otros)}


# ------------------------------------------------------------------ celdas
def _num(x, nd=4):
    return None if x is None else round(x, nd)


def _get(d, *claves):
    for c in claves:
        if not isinstance(d, dict):
            return None
        d = d.get(c)
    return d


def _ic(intervalo, i):
    ic = _get(intervalo, "ic95")
    return ic[i] if ic else None


def _ttft(p3):
    for t in ("T1", "T2", "T1-H"):
        if isinstance(_get(p3, t), dict) and _get(p3, t, "mediana") is not None:
            return _get(p3, t, "mediana"), _get(p3, t, "fuente")
    return None, None


def _decode(p4):
    for t in ("T1", "T2", "T1-H"):
        if _get(p4, t, "mediana") is not None:
            return _get(p4, t, "mediana")
    return None


def _veredicto(v):
    return _get(v, "veredicto")


def fila_t11(celda: dict, telefono: dict) -> dict:
    """Una fila de T-11 a partir de una celda de consolidar(); los valores ausentes quedan vacíos."""
    c, m, iv, v = celda["celda"], celda["metricas"], celda["intervalos"], celda.get("veredictos") or {}
    p5, g4 = _get(m, "EV-P5", "celda") or {}, _get(iv, "EV-G4") or {}
    g4_disponible = bool(g4) and g4.get("disponible", True)
    ttft, fuente = _ttft(m.get("EV-P3"))
    p6 = m.get("EV-P6") or {}
    p9 = m.get("EV-P9") or {}
    return {
        "telefono": c["telefono"], "gama": telefono.get("gama"), "memtotal_mb": _get(m, "EV-P2", "memtotal_mb"),
        "modelo": c["modelo"], "runtime": c["runtime"], "backend": c["backend"],
        "sesiones_t1": celda["sesiones"].get("T1", 0), "sesiones_t2": celda["sesiones"].get("T2", 0),
        "sesiones_t0": celda["sesiones"].get("T0", 0),
        "ev_p5_aciertos": p5.get("aciertos"), "ev_p5_n": p5.get("n"), "ev_p5": p5.get("proporcion"),
        "ev_p5_ic95_inf": _ic(_get(iv, "EV-P5", "ic"), 0), "ev_p5_ic95_sup": _ic(_get(iv, "EV-P5", "ic"), 1),
        "ev_p5_conglomerados": _get(iv, "EV-P5", "ic", "conglomerados"),
        "ev_p5_sin_primera": _get(iv, "EV-P5", "sin_primera_sesion", "estimacion"),
        "ev_g4_linea_base": g4.get("linea_base") if g4_disponible else None,
        "ev_g4_provisional": g4.get("provisional") if g4_disponible else None,
        "ev_g4_slm_menos_base": _get(g4, "diferencia_slm_menos_base", "estimacion") if g4_disponible else None,
        "ev_g4_ic95_inf": _ic(g4.get("diferencia_slm_menos_base"), 0) if g4_disponible else None,
        "ev_g4_ic95_sup": _ic(g4.get("diferencia_slm_menos_base"), 1) if g4_disponible else None,
        "ev_p3_ttft_mediana_ms": ttft, "ev_p3_fuente": fuente, "ev_p4_decode_mediana_tps": _decode(m.get("EV-P4")),
        "ev_p2_ram_pico_max_mb": _get(m, "EV-P2", "maximo_mb"), "ev_p2_pct_memtotal": _get(m, "EV-P2", "porcentaje_memtotal"),
        "ev_s1_json_valido": _get(m, "EV-S1", "json_valido", "proporcion"),
        "ev_p6": _get(p6, "celda", "proporcion") if p6.get("disponible", True) else None,
        "ev_p9": _get(p9, "celda", "proporcion") if p9.get("disponible", True) else None,
        "ev_p9_duracion_mediana_ms": _get(p9, "duracion_ms", "mediana") if p9.get("disponible", True) else None,
        "memoria_a": _veredicto(_get(v, "memoria", "A")), "memoria_b": _veredicto(_get(v, "memoria", "B")),
        **{k.lower().replace("-", "_"): _veredicto(v.get(k)) for k in VEREDICTOS},
        "activacion": _veredicto(v.get("activacion")), "evaluacion_local": _veredicto(v.get("evaluacion_local")),
    }


def filas_t11(resultado: dict) -> list[dict]:
    return [fila_t11(c, resultado["telefonos"].get(c["celda"]["telefono"], {})) for c in resultado["celdas"]]


def no_disponibles(resultado: dict) -> list[dict]:
    """Métrica → motivo → número de celdas, para que cada métrica sin entrada quede reportada con su razón."""
    cuenta: dict = {}
    for celda in resultado["celdas"]:
        for metrica, valor in celda["metricas"].items():
            if isinstance(valor, dict) and valor.get("disponible") is False:
                clave = (metrica, valor.get("motivo", ""))
                cuenta[clave] = cuenta.get(clave, 0) + 1
    return [{"metrica": m, "motivo": mo, "celdas": n} for (m, mo), n in sorted(cuenta.items())]


# ------------------------------------------------------------------ formatos
def a_csv(filas: list[dict]) -> str:
    salida = io.StringIO()
    escritor = csv.DictWriter(salida, fieldnames=COLUMNAS_T11, lineterminator="\n")
    escritor.writeheader()
    for fila in filas:
        escritor.writerow({k: ("" if fila.get(k) is None else fila[k]) for k in COLUMNAS_T11})
    return salida.getvalue()


def _f(x, nd=3):
    if x is None:
        return "—"
    if isinstance(x, bool):
        return "sí" if x else "no"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def _intervalo(inf, sup, nd=3):
    return "—" if inf is None or sup is None else f"[{inf:.{nd}f}, {sup:.{nd}f}]"


def _telefono(fila):
    gb = f" ({fila['memtotal_mb'] / 1024:.1f} GB)" if fila.get("memtotal_mb") else ""
    return f"`{fila['telefono']}`{gb}"


def _propuesta(prop: dict) -> str:
    if prop.get("veredicto"):
        return prop["veredicto"] + (f" ({prop['motivo']})" if prop.get("motivo") else "")
    if not prop.get("propuesta"):
        return prop.get("estado") or "—"
    c = prop["propuesta"]
    texto = f"{c['modelo']} · {c['runtime']} · {c['backend']} ({prop.get('estado')}; brazo {prop.get('brazo')})"
    if prop.get("empate_en_ev_p6"):
        texto += "; empate en EV-P6 con la siguiente celda"
    return texto + (f"; {prop['desviacion']}" if prop.get("desviacion") else "")


def _tabla(encabezado, filas, izquierda=1):
    """Tabla Markdown; las primeras ``izquierda`` columnas (texto) se alinean a la izquierda y el resto a la derecha."""
    lineas = ["| " + " | ".join(encabezado) + " |", "| " + " | ".join(":---" if i < izquierda else "---:" for i in range(len(encabezado))) + " |"]
    lineas += ["| " + " | ".join(f) + " |" for f in filas]
    return lineas


def a_markdown(resultado: dict, filas: list[dict], proc: dict) -> str:
    u, b = resultado["umbrales"], resultado["bootstrap"]
    md = ["# T-11 — Viabilidad del SLM en el teléfono", "",
          "Generado por `tools/consolidar_viabilidad.py --analisis` (VR6, `PLAN-edge-analysis.md` fase 4). "
          "No se transcribe a mano (protocolo §8).", "",
          "## Procedencia", "",
          f"- Fecha (UTC): {proc['fecha_utc']}",
          f"- Commit: `{proc.get('commit') or 'desconocido'}`" + (" (árbol con cambios)" if proc.get("arbol_sucio") else ""),
          f"- Umbrales: `{u.get('archivo')}`, SHA-256 `{u.get('sha256')}`, estado {u.get('estado') or '—'}",
          f"- Bootstrap por conglomerados: {b['remuestreos']} remuestreos, semilla {b['semilla']}",
          f"- CSV de entrada: {len(proc['csv'])} (SHA-256 en `{ARCHIVO_JSON}`, clave `procedencia`)", "",
          "Lectura: los resultados son por teléfono; no hay inferencia entre teléfonos ni por gama (EA-D4). "
          "«no disponible» significa que falta la entrada de la métrica, no que la celda falle.", "",
          "## Tabla por celda", ""]
    md += _tabla(
        ["Teléfono", "Modelo", "Runtime", "Backend", "Sesiones T1/T2/T0", "EV-P5", "IC 95 %", "SLM − base (EV-G4)",
         "TTFT mediana, ms", "Decode, tok/s", "RAM pico, MB", "Memoria A/B", "EV-G4", "Activación", "Evaluación local"],
        [[_telefono(f), f["modelo"], f["runtime"], f["backend"], f"{f['sesiones_t1']}/{f['sesiones_t2']}/{f['sesiones_t0']}",
          "—" if f["ev_p5"] is None else f"{f['ev_p5_aciertos']}/{f['ev_p5_n']} = {f['ev_p5']:.3f}",
          _intervalo(f["ev_p5_ic95_inf"], f["ev_p5_ic95_sup"]),
          "—" if f["ev_g4_slm_menos_base"] is None else
          f"{f['ev_g4_slm_menos_base']:+.3f} {_intervalo(f['ev_g4_ic95_inf'], f['ev_g4_ic95_sup'])} ({f['ev_g4_linea_base']}"
          + (", provisional)" if f["ev_g4_provisional"] else ")"),
          _f(f["ev_p3_ttft_mediana_ms"], 0), _f(f["ev_p4_decode_mediana_tps"], 2), _f(f["ev_p2_ram_pico_max_mb"], 0),
          f"{f['memoria_a'] or '—'} / {f['memoria_b'] or '—'}", f["ev_g4"] or "—", f["activacion"] or "—",
          f["evaluacion_local"] or "—"] for f in filas], izquierda=5)
    md += ["", "EV-G4 provisional: sin las líneas base numéricas (`--verificador`), solo se compara con la textual.", "",
           "## Por teléfono (propuestas para el equipo, §5.2 y §5.3)", ""]
    for tel, datos in resultado["telefonos"].items():
        prop = datos.get("propuesta_modelo") or {}
        md += [f"### `{tel}`", "", f"- Gama declarada en el CSV: {datos.get('gama') or '—'}",
               f"- EV-G6: {_veredicto(datos.get('EV-G6')) or '—'}" + (f" ({datos['EV-G6']['motivo']})" if _get(datos, "EV-G6", "motivo") else ""),
               "- Propuesta de modelo: " + _propuesta(prop),
               f"- Entradas del umbral de hardware: {json.dumps(datos['umbral_hardware'], ensure_ascii=False) if datos.get('umbral_hardware') else '—'}", ""]
    comps = resultado.get("comparaciones_en_el_telefono") or []
    md += ["## Comparaciones pareadas dentro de cada teléfono (§4.4)", ""]
    if comps:
        md += _tabla(["Teléfono", "Métrica", "A", "B", "Casos comunes", "A − B", "IC 95 %"],
                     [[f"`{c['a']['telefono']}`", c["metrica"], f"{c['a']['modelo']} · {c['a']['runtime']} · {c['a']['backend']}",
                       f"{c['b']['modelo']} · {c['b']['runtime']} · {c['b']['backend']}", str(c["casos_comunes"]),
                       _f(_get(c, "diferencia_a_menos_b", "estimacion")),
                       _intervalo(_ic(c.get("diferencia_a_menos_b"), 0), _ic(c.get("diferencia_a_menos_b"), 1))]
                      for c in comps], izquierda=4)
    else:
        md += ["Ninguna: no hay dos celdas del mismo teléfono con casos comunes."]
    nd = no_disponibles(resultado)
    md += ["", "## Métricas no disponibles", ""]
    md += _tabla(["Métrica", "Motivo", "Celdas"], [[n["metrica"], n["motivo"], str(n["celdas"])] for n in nd], izquierda=2) if nd else ["Ninguna."]
    excl = resultado.get("sesiones_excluidas") or []
    md += ["", "## Sesiones excluidas (§2.6)", ""]
    md += [f"- `{e['csv']}` · repetición {e['repeticion']}" for e in excl] or ["Ninguna."]
    md += ["", "## Advertencias", ""]
    md += [f"- {a}" for a in resultado.get("advertencias") or []] or ["Ninguna."]
    return "\n".join(md) + "\n"


# ------------------------------------------------------------------ escritura
def escribir(carpeta: Path, resultado: dict, proc: dict) -> list[Path]:
    """Crea la carpeta (no debe existir) y escribe el JSON, el CSV y el Markdown de T-11."""
    carpeta = Path(carpeta)
    if carpeta.exists():
        raise CarpetaExistente(f"{carpeta} ya existe: un análisis nuevo va a una carpeta nueva (EA-O5).")
    filas = filas_t11(resultado)
    contenido = {
        ARCHIVO_JSON: json.dumps({"procedencia": proc, **resultado, "t11": filas, "no_disponibles": no_disponibles(resultado)},
                                 ensure_ascii=False, indent=2) + "\n",
        ARCHIVO_CSV: a_csv(filas),
        ARCHIVO_MD: a_markdown(resultado, filas, proc),
    }
    carpeta.mkdir(parents=True)
    rutas = []
    for nombre, texto in contenido.items():
        ruta = carpeta / nombre
        ruta.write_text(texto, encoding="utf-8")
        rutas.append(ruta)
    return rutas
