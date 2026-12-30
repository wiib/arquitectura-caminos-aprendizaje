"""Análisis de la reformulación en el servidor desde el teléfono (thesis/SERVER_REFORMULATION_PROTOCOL.md, §3 y §6).

Lee los CSV de `ServerReformulationDeviceTest` (uno por sesión) y calcula RS-P1 a RS-S4 por sesión y en total, con
intervalos de Wilson al 95 % y la sensibilidad sin el primer caso de cada sesión. Solo biblioteca estándar.

    python analizar_reformulacion_servidor.py sesion_42.csv sesion_28617.csv --salida analisis/
"""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

VENTANA_MS = 8_000
REFERENCIA = 0.90
Z95 = 1.959963984540054


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + Z95**2 / n
    centro = (p + Z95**2 / (2 * n)) / den
    margen = Z95 * math.sqrt(p * (1 - p) / n + Z95**2 / (4 * n * n)) / den
    return (max(0.0, centro - margen), min(1.0, centro + margen))


def percentil(valores: list[int], q: float) -> int | None:
    """Percentil por rango más cercano (sin interpolar)."""
    if not valores:
        return None
    orden = sorted(valores)
    return orden[max(0, math.ceil(q * len(orden)) - 1)]


def mediana(valores: list[int]) -> float | None:
    if not valores:
        return None
    o = sorted(valores)
    m = len(o) // 2
    return float(o[m]) if len(o) % 2 else (o[m - 1] + o[m]) / 2


def leer(ruta: Path) -> list[dict]:
    with ruta.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _int(v: str) -> int | None:
    return int(v) if v not in ("", None) else None


def resumir(filas: list[dict]) -> dict:
    n = len(filas)
    aceptadas = [f for f in filas if f["resultado"] == "OK"]
    en8 = [f for f in aceptadas if int(f["latencia_total_ms"]) <= VENTANA_MS]
    totales = [int(f["latencia_total_ms"]) for f in filas]
    totales_ok = [int(f["latencia_total_ms"]) for f in aceptadas]
    servidor = [int(f["latencia_servidor_ms"]) for f in aceptadas if f["latencia_servidor_ms"]]
    red_app = [int(f["latencia_total_ms"]) - int(f["latencia_servidor_ms"]) for f in aceptadas if f["latencia_servidor_ms"]]
    plantilla = [int(f["plantilla_ms"]) for f in filas]
    fallos = Counter()
    for f in filas:
        if f["resultado"] == "OK":
            continue
        if f["http"]:
            fallos[f"HTTP {f['http']}"] += 1
        elif f["detalle"].startswith("Guardrails del teléfono"):
            fallos["Salvaguardas del teléfono: " + f["detalle"].split(":", 1)[1].strip().split(" ")[0]] += 1
        else:
            fallos["Red u otro: " + f["detalle"].split(":", 1)[0]] += 1
    costo = sum(float(f["costo_usd"]) for f in aceptadas if f["costo_usd"])
    return {
        "casos": n,
        "RS-P1_aceptadas": {"k": len(aceptadas), "n": n, "proporcion": len(aceptadas) / n if n else None,
                            "ic95": wilson(len(aceptadas), n)},
        "RS-P2_aceptadas_en_8s": {"k": len(en8), "n": n, "proporcion": len(en8) / n if n else None,
                                  "ic95": wilson(len(en8), n), "alcanza_referencia_0_90": (len(en8) / n >= REFERENCIA) if n else None},
        "RS-P3_latencia_total_ms": {"mediana": mediana(totales), "p90": percentil(totales, 0.9), "max": max(totales, default=None),
                                    "mediana_aceptadas": mediana(totales_ok)},
        "RS-S1_latencia_servidor_ms": {"mediana": mediana(servidor), "p90": percentil(servidor, 0.9), "max": max(servidor, default=None),
                                       "mediana_red_y_app": mediana(red_app), "max_red_y_app": max(red_app, default=None)},
        "RS-S2_plantilla_ms": {"mediana": mediana(plantilla), "max": max(plantilla, default=None),
                               "max_dentro_de_200": (max(plantilla) <= 200) if plantilla else None},
        "RS-S3_fallos": dict(fallos),
        "RS-S4": {
            "tokens_entrada_mediana": mediana([_int(f["tokens_entrada"]) for f in aceptadas if f["tokens_entrada"]]),
            "tokens_salida_mediana": mediana([_int(f["tokens_salida"]) for f in aceptadas if f["tokens_salida"]]),
            "costo_total_usd": round(costo, 6),
            "palabras_min_max": [min((int(f["palabras"]) for f in aceptadas), default=None),
                                 max((int(f["palabras"]) for f in aceptadas), default=None)],
        },
        "modelos": dict(Counter(f["modelo"] for f in aceptadas)),
        "niveles": dict(Counter(f["nivel"] for f in aceptadas)),
    }


def analizar(rutas: list[Path]) -> dict:
    sesiones = {}
    todas, sin_primero = [], []
    for ruta in rutas:
        filas = leer(ruta)
        semilla = filas[0]["semilla_sesion"] if filas else ruta.stem
        sesiones[semilla] = {"archivo": ruta.name, **resumir(filas)}
        todas += filas
        sin_primero += [f for f in filas if f["posicion"] != "1"]
    p2 = [s["RS-P2_aceptadas_en_8s"]["proporcion"] for s in sesiones.values()]
    p1 = [s["RS-P1_aceptadas"]["proporcion"] for s in sesiones.values()]
    return {
        "protocolo": "thesis/SERVER_REFORMULATION_PROTOCOL.md v1.0",
        "sesiones": sesiones,
        "rango_entre_sesiones": {"RS-P1": [min(p1), max(p1)] if p1 else None, "RS-P2": [min(p2), max(p2)] if p2 else None},
        "RS-P2_en_ambas_sesiones_alcanza_0_90": all(s["RS-P2_aceptadas_en_8s"]["alcanza_referencia_0_90"] for s in sesiones.values()),
        "total": resumir(todas),
        "sensibilidad_sin_primer_caso": resumir(sin_primero),
    }


def _pct(d: dict) -> str:
    lo, hi = d["ic95"]
    return f"{d['k']}/{d['n']} ({100 * d['proporcion']:.1f} %; IC 95 % {100 * lo:.1f}–{100 * hi:.1f} %)"


def markdown(r: dict) -> str:
    lineas = ["# Resumen de la reformulación en el servidor desde el teléfono", "",
              f"Protocolo: `{r['protocolo']}`. Generado por `analizar_reformulacion_servidor.py`.", "",
              "| Bloque | RS-P1 aceptadas | RS-P2 aceptadas en 8 s | RS-P3 total (mediana / p90 / máx, ms) | RS-S1 servidor (mediana / máx, ms) | Red y app (mediana, ms) | Plantilla máx (ms) | Costo (USD) |",
              "| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: |"]
    bloques = [(f"Semilla {k}", v) for k, v in r["sesiones"].items()] + [("Total", r["total"]),
               ("Sin el primer caso", r["sensibilidad_sin_primer_caso"])]
    for nombre, s in bloques:
        t, sv = s["RS-P3_latencia_total_ms"], s["RS-S1_latencia_servidor_ms"]
        lineas.append(f"| {nombre} | {_pct(s['RS-P1_aceptadas'])} | {_pct(s['RS-P2_aceptadas_en_8s'])} | "
                      f"{t['mediana']} / {t['p90']} / {t['max']} | {sv['mediana']} / {sv['max']} | {sv['mediana_red_y_app']} | "
                      f"{s['RS-S2_plantilla_ms']['max']} | {s['RS-S4']['costo_total_usd']:.6f} |")
    lineas += ["", f"`RS-P2` alcanza 0,90 en ambas sesiones: **{'sí' if r['RS-P2_en_ambas_sesiones_alcanza_0_90'] else 'no'}**.", "",
               f"Fallos (total): {r['total']['RS-S3_fallos'] or 'ninguno'}.", "",
               f"Modelos: {r['total']['modelos']}; niveles: {r['total']['niveles']}; palabras (mín–máx): "
               f"{r['total']['RS-S4']['palabras_min_max']}.", ""]
    return "\n".join(lineas)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", nargs="+", type=Path)
    ap.add_argument("--salida", type=Path, required=True)
    a = ap.parse_args()
    r = analizar(a.csv)
    a.salida.mkdir(parents=True, exist_ok=True)
    (a.salida / "resumen.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    (a.salida / "resumen.md").write_text(markdown(r), encoding="utf-8")
    print(markdown(r))


if __name__ == "__main__":
    main()
