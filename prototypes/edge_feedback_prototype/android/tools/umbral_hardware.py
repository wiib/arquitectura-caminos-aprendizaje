"""Umbral mínimo de hardware de la muestra formal (protocolo del teléfono v1.0, §5.2 y §5.3).

Aplica a un análisis consolidado ya generado (`consolidar_viabilidad.py --analisis`) las reglas de la §5.3, fijadas
antes de recolectar, y separa dos resultados:

1. **Umbral de activación (RF-19).** La §5.3 lo deriva «para cada modelo elegido» en la §5.2. Si ninguna celda activa
   el módulo, no hay modelo elegido ni umbral suficiente: el módulo queda desactivado en todos los teléfonos medidos.
2. **Condiciones necesarias.** Las reglas de la §5.3 que no dependen de que una celda active el módulo:
   CPU (si ninguna celda `armv80` de llama.cpp pasa `EV-G3`, el umbral de CPU queda en ARMv8.2 con *dotprod*),
   RAM (RAM disponible al cargar ≥ RAM pico × margen de `VE-D5`), almacenamiento (pesos + caché del runtime) y
   versión de Android con la que el runtime funcionó sin cierres. Son cotas inferiores medidas, no un umbral que
   garantice la activación.

Compara además esas condiciones con la puerta de diseño de la app (`HardwareProfiler.kt`, ADR-003), que es la que hoy
decide RF-19. Descriptivo y por teléfono (`EA-D4`); no hace inferencia entre teléfonos. Solo biblioteca estándar.

Uso (desde la carpeta del proyecto Android):
    python3 tools/umbral_hardware.py \\
        --analisis ../../../data/results/edge_viability_2026-11-22/analisis_consolidado_con_gpu/analisis.json \\
        --perfil ../../../data/results/edge_viability_2026-11-22/perfil_hardware/perfil_hardware.csv \\
        --salida ../../../data/results/edge_viability_2026-11-22/umbral_hardware
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

HERRAMIENTAS = Path(__file__).resolve().parent
UMBRALES = HERRAMIENTAS / "umbrales_viabilidad.json"

# Regla de clasificación del protocolo (§2.2, `VE-D1`, v0.17): una sola gama de ≤ 6 GB de `MemTotal`.
GAMA_MAX_MB = 6 * 1024

# Puerta de diseño vigente en la app (HardwareProfiler.kt, SlmThresholds.forModel). GGUF: valores de ADR-003; la
# comprobación de `asimddp` solo existe en la compilación que exige dotprod (armv82), no en `-PedgeCpu=armv80`.
PUERTA_APP = {
    "llama.cpp": {"ram_total_min_mb": 3072, "ram_disponible_min_mb": 1536, "exige_asimddp": "solo en la compilación armv82"},
    "LiteRT-LM": {"ram_total_min_mb": 4096, "ram_disponible_min_mb": 2048, "exige_asimddp": "no"},
}


def _sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def leer_perfil(ruta: Path) -> dict[str, dict]:
    """Teléfonos del perfil de hardware: nombre, Android, `asimddp` y `MemTotal`."""
    telefonos = {}
    with ruta.open(encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            memtotal = float(fila["memtotal_mb"])
            telefonos[fila["device_id"]] = {
                "telefono": fila["telefono"],
                "android": fila["android"],
                "asimddp": fila["asimddp"].strip().lower() in ("sí", "si", "true", "1"),
                "memtotal_mb": memtotal,
                "fija_el_umbral": memtotal <= GAMA_MAX_MB,
            }
    return telefonos


def _api(android: str) -> int:
    """«12 (API 31)» → 31."""
    return int(android.split("API")[1].strip(" )"))


def resumir_celda(celda: dict) -> dict:
    m, v = celda["metricas"], celda["veredictos"]
    p9 = m.get("EV-P9", {}).get("celda") or {}
    p6 = m.get("EV-P6", {}).get("celda") or {}
    p2 = m.get("EV-P2", {})
    s8 = m.get("EV-S8", {})
    ttft = m.get("EV-P3", {}).get("T2")
    return {
        **celda["celda"],
        "a_tiempo": f"{p9.get('aciertos')}/{p9.get('n')}",
        "aceptadas": f"{p6.get('aciertos')}/{p6.get('n')}",
        "EV-G1": v["EV-G1"]["veredicto"],
        "EV-G3": v["EV-G3"]["veredicto"],
        "EV-G5": v["EV-G5"]["veredicto"],
        "activacion": v["activacion"]["veredicto"],
        "ram_pico_mb": p2.get("maximo_mb"),
        # Sin TTFT en T2 no hubo primer token: la RAM pico no incluye la decodificación y subestima la necesaria.
        "hubo_primer_token": bool(ttft),
        "almacenamiento_mb": (s8.get("pesos_mb") or 0) + (s8.get("cache_runtime_mb") or 0) if s8.get("pesos_mb") else None,
    }


def derivar(analisis: dict, telefonos: dict, umbrales: dict) -> dict:
    margen = umbrales["umbral_hardware"]["margen_ram"]
    celdas = [resumir_celda(c) for c in analisis["celdas"] if c["celda"].get("runtime") not in (None, "ninguno")]
    for c in celdas:
        c.update({k: telefonos[c["telefono"]][k] for k in ("telefono", "asimddp", "fija_el_umbral")} | {"device_id": c["telefono"]})

    activas = [c for c in celdas if c["activacion"] == "cumple"]

    # CPU, llama.cpp: celdas en teléfonos sin asimddp (compilación armv80).
    armv80 = [c for c in celdas if c["runtime"] == "llama.cpp" and not c["asimddp"]]
    armv80_pasa = [c for c in armv80 if c["EV-G3"] == "cumple"]
    con_dotprod = [c for c in celdas if c["runtime"] == "llama.cpp" and c["asimddp"]]
    cpu_llama = {
        "regla": "§5.3: si ninguna celda armv80 pasa EV-G3, el umbral de CPU queda en ARMv8.2 con dotprod (asimddp)",
        "celdas_armv80": [{k: c[k] for k in ("telefono", "modelo", "a_tiempo", "EV-G3", "fija_el_umbral")} for c in armv80],
        "se_aplica": bool(armv80) and not armv80_pasa,
        "condicion": "ARMv8.2 con dotprod (asimddp)" if armv80 and not armv80_pasa else "sin condición de CPU por la regla",
        "suficiente": [{k: c[k] for k in ("telefono", "modelo", "a_tiempo", "EV-G3", "aceptadas", "EV-G5", "activacion")}
                       for c in con_dotprod],
    }
    litert = [c for c in celdas if c["runtime"] == "LiteRT-LM"]
    cpu_litert = {
        "regla": "la §5.3 no fija una regla de CPU para LiteRT-LM; se informa EV-G3 por celda",
        "celdas": [{k: c[k] for k in ("telefono", "backend", "a_tiempo", "EV-G3", "aceptadas")} for c in litert],
        "alguna_pasa_EV-G3": any(c["EV-G3"] == "cumple" for c in litert),
    }

    ram, almacenamiento = [], []
    for clave in sorted({(c["modelo"], c["runtime"], c["backend"]) for c in celdas}):
        grupo = [c for c in celdas if (c["modelo"], c["runtime"], c["backend"]) == clave]
        fijan = [c for c in grupo if c["fija_el_umbral"] and c["ram_pico_mb"]]
        con_token = [c for c in grupo if c["hubo_primer_token"] and c["ram_pico_mb"]]
        pico_max = max(c["ram_pico_mb"] for c in grupo if c["ram_pico_mb"])
        ram.append({
            "modelo": clave[0], "runtime": clave[1], "backend": clave[2],
            "pico_telefono_que_fija_mb": [c["ram_pico_mb"] for c in fijan],
            "pico_telefono_que_fija_sin_primer_token": any(not c["hubo_primer_token"] for c in fijan),
            "disponible_min_por_telefono_que_fija_mb": [round(c["ram_pico_mb"] * margen, 1) for c in fijan],
            "pico_maximo_mb": pico_max,
            "disponible_min_por_pico_maximo_mb": round(pico_max * margen, 1),
            "pico_con_primer_token_mb": max((c["ram_pico_mb"] for c in con_token), default=None),
        })
        almacenamiento.append({"modelo": clave[0], "runtime": clave[1], "backend": clave[2],
                               "pesos_mas_cache_mb": max((c["almacenamiento_mb"] or 0) for c in grupo) or None})

    sin_cierres = {}
    for c in celdas:
        sin_cierres.setdefault(c["runtime"], set())
        if c["EV-G1"] == "cumple":
            sin_cierres[c["runtime"]].add(telefonos[c["device_id"]]["android"])
    android = {rt: min(vs, key=_api) if vs else None for rt, vs in sin_cierres.items()}

    puerta = []
    for device_id, t in sorted(telefonos.items(), key=lambda kv: kv[1]["memtotal_mb"]):
        for runtime, p in PUERTA_APP.items():
            admite_ram = t["memtotal_mb"] >= p["ram_total_min_mb"]
            puerta.append({
                "telefono": t["telefono"], "runtime": runtime, "memtotal_mb": t["memtotal_mb"], "asimddp": t["asimddp"],
                "puerta_app_admite_por_ram_total": admite_ram,
                "condicion_cpu_necesaria": (t["asimddp"] if runtime == "llama.cpp" and cpu_llama["se_aplica"] else None),
                "alguna_celda_activa": any(c["device_id"] == device_id and c["runtime"] == runtime for c in activas),
            })

    return {
        "umbral_de_activacion": {
            "celdas_que_activan": len(activas),
            "resultado": ("ninguna celda activa el módulo: no hay modelo elegido (§5.2) ni umbral suficiente (§5.3); "
                          "RF-19 deja el módulo desactivado en todos los teléfonos medidos") if not activas else
                         "hay celdas que activan: derivar el umbral con entradas_umbral_hardware (§5.3)",
        },
        "condiciones_necesarias": {
            "cpu_llama_cpp": cpu_llama,
            "cpu_litert_lm": cpu_litert,
            "ram": {"regla": f"RAM disponible al cargar ≥ RAM pico × {str(margen).replace('.', ',')} (VE-D5)", "por_modelo": ram,
                    "ram_total": "no aplicable: la regla usa el teléfono más pequeño donde la celda activó el módulo"},
            "almacenamiento": {"regla": "pesos + caché del runtime (EV-S8); el margen no se fijó en VE-D5",
                               "por_modelo": almacenamiento},
            "android_minimo_sin_cierres": {"regla": "versión mínima de Android con la que el runtime funcionó (EV-G1)",
                                           "por_runtime": android},
        },
        "puerta_de_la_app": {"fuente": "HardwareProfiler.kt (SlmThresholds.forModel), valores de ADR-003",
                             "valores": PUERTA_APP, "por_telefono": puerta},
        "celdas": celdas,
    }


def _mb(x) -> str:
    return "—" if x is None else f"{x:,.0f}".replace(",", " ")


def a_markdown(r: dict, procedencia: dict) -> str:
    cn = r["condiciones_necesarias"]
    cpu = cn["cpu_llama_cpp"]
    l = ["# Umbral mínimo de hardware (protocolo del teléfono v1.0, §5.2 y §5.3)", "",
         "Generado por `tools/umbral_hardware.py`. No se transcribe a mano. Descriptivo y por teléfono (`EA-D4`).", "",
         "## Procedencia", ""]
    l += [f"- {k}: `{v}`" for k, v in procedencia.items()]
    l += ["", "## 1. Umbral de activación (RF-19)", "", f"- Celdas que activan el módulo: {r['umbral_de_activacion']['celdas_que_activan']}",
          f"- Resultado: {r['umbral_de_activacion']['resultado']}.", "",
          "## 2. Condiciones necesarias (cotas inferiores medidas; no garantizan la activación)", "",
          "### CPU con llama.cpp", "", f"Regla: {cpu['regla']}.", "",
          "| Teléfono sin `asimddp` | Modelo | En ≤ 8 s | EV-G3 | Fija el umbral (≤ 6 GB) |", "| :--- | :--- | ---: | :---: | :---: |"]
    l += [f"| {c['telefono']} | {c['modelo']} | {c['a_tiempo']} | {c['EV-G3']} | {'sí' if c['fija_el_umbral'] else 'no (se reporta)'} |"
          for c in cpu["celdas_armv80"]]
    l += ["", f"**Condición:** {cpu['condicion']}.", "",
          "Con `asimddp` la condición no basta:", "",
          "| Teléfono con `asimddp` | Modelo | En ≤ 8 s | EV-G3 | Aceptadas | EV-G5 | Activación |", "| :--- | :--- | ---: | :---: | ---: | :---: | :---: |"]
    l += [f"| {c['telefono']} | {c['modelo']} | {c['a_tiempo']} | {c['EV-G3']} | {c['aceptadas']} | {c['EV-G5']} | {c['activacion']} |"
          for c in cpu["suficiente"]]
    lt = cn["cpu_litert_lm"]
    l += ["", "### CPU y GPU con LiteRT-LM", "", f"{lt['regla'][0].upper() + lt['regla'][1:]}.", "",
          "| Teléfono | Backend | En ≤ 8 s | EV-G3 | Aceptadas |", "| :--- | :--- | ---: | :---: | ---: |"]
    l += [f"| {c['telefono']} | {c['backend']} | {c['a_tiempo']} | {c['EV-G3']} | {c['aceptadas']} |" for c in lt["celdas"]]
    l += ["", f"Alguna celda pasa `EV-G3`: {'sí' if lt['alguna_pasa_EV-G3'] else 'no'}; no se deriva condición de CPU ni de GPU.", "",
          "### RAM", "", f"Regla: {cn['ram']['regla']}. RAM total: {cn['ram']['ram_total']}.", "",
          "| Modelo | Runtime | Backend | Pico en el teléfono ≤ 6 GB (MB) | Disponible mínima por ese pico (MB) | Pico máximo de la muestra (MB) | Disponible mínima por el pico máximo (MB) |",
          "| :--- | :--- | :--- | ---: | ---: | ---: | ---: |"]
    for x in cn["ram"]["por_modelo"]:
        nota = " ¹" if x["pico_telefono_que_fija_sin_primer_token"] else ""
        l.append(f"| {x['modelo']} | {x['runtime']} | {x['backend']} | {', '.join(_mb(v) for v in x['pico_telefono_que_fija_mb'])}{nota} | "
                 f"{', '.join(_mb(v) for v in x['disponible_min_por_telefono_que_fija_mb'])} | {_mb(x['pico_maximo_mb'])} | {_mb(x['disponible_min_por_pico_maximo_mb'])} |")
    l += ["", "¹ En esa celda no hubo primer token en `T2`: la RAM pico no incluye la decodificación y subestima la necesaria.", "",
          "### Almacenamiento", "", f"Regla: {cn['almacenamiento']['regla']}.", "",
          "| Modelo | Runtime | Backend | Pesos + caché (MB) |", "| :--- | :--- | :--- | ---: |"]
    l += [f"| {x['modelo']} | {x['runtime']} | {x['backend']} | {_mb(x['pesos_mas_cache_mb'])} |" for x in cn["almacenamiento"]["por_modelo"]]
    l += ["", "### Android", "", f"Regla: {cn['android_minimo_sin_cierres']['regla']}.", ""]
    l += [f"- {rt}: Android {v} (la más baja de la muestra; no se probó por debajo)" for rt, v in cn["android_minimo_sin_cierres"]["por_runtime"].items()]
    p = r["puerta_de_la_app"]
    l += ["", "## 3. Puerta de diseño de la app frente a la muestra", "", f"Fuente: {p['fuente']}.", "",
          "| Teléfono | Runtime | `MemTotal` (MB) | `asimddp` | La puerta de la app lo admite por RAM total | Cumple la condición de CPU | Alguna celda activa |",
          "| :--- | :--- | ---: | :---: | :---: | :---: | :---: |"]
    for x in p["por_telefono"]:
        cpu_ok = "—" if x["condicion_cpu_necesaria"] is None else ("sí" if x["condicion_cpu_necesaria"] else "no")
        l.append(f"| {x['telefono']} | {x['runtime']} | {_mb(x['memtotal_mb'])} | {'sí' if x['asimddp'] else 'no'} | "
                 f"{'sí' if x['puerta_app_admite_por_ram_total'] else 'no'} | {cpu_ok} | {'sí' if x['alguna_celda_activa'] else 'no'} |")
    l += ["", "La puerta de la app usa la RAM disponible en el momento de cargar, que aquí no se evalúa; la tabla compara solo la RAM total.", ""]
    return "\n".join(l)


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERRAMIENTAS, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "desconocido"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--analisis", type=Path, required=True)
    ap.add_argument("--perfil", type=Path, required=True)
    ap.add_argument("--umbrales", type=Path, default=UMBRALES)
    ap.add_argument("--salida", type=Path, required=True)
    a = ap.parse_args()
    umbrales = json.loads(a.umbrales.read_text(encoding="utf-8"))
    r = derivar(json.loads(a.analisis.read_text(encoding="utf-8")), leer_perfil(a.perfil), umbrales)
    procedencia = {
        "fecha_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": _commit(),
        "analisis": f"{a.analisis.parent.name}/{a.analisis.name} (SHA-256 {_sha256(a.analisis)})",
        "perfil": f"{a.perfil.parent.name}/{a.perfil.name} (SHA-256 {_sha256(a.perfil)})",
        "umbrales": f"{a.umbrales.name} (SHA-256 {_sha256(a.umbrales)}, {umbrales.get('estado')})",
    }
    a.salida.mkdir(parents=True, exist_ok=True)
    (a.salida / "umbral_hardware.json").write_text(
        json.dumps({"procedencia": procedencia, **r}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (a.salida / "umbral_hardware.md").write_text(a_markdown(r, procedencia), encoding="utf-8")
    print(f"Escrito: {a.salida / 'umbral_hardware.md'}")


if __name__ == "__main__":
    main()
