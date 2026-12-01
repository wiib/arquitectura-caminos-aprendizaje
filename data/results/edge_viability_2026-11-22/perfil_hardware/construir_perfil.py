"""Perfil de hardware de los tres teléfonos de la muestra formal Edge v1.0 (descriptivo, no es una clasificación).

Une, sin modificarlos, tres orígenes de este repositorio:
  - la ficha VR2 de cada teléfono (`<teléfono>/ficha_<device_id>.txt`): SoC, Android, MemTotal, Features, frecuencias;
  - la calibración VR8 (`<teléfono>/calibracion/*.csv`): prellenado y decodificación medidos con la configuración elegida;
  - los campos de GSMArena extraídos de las páginas guardadas (`gsmarena_2026-11-23.json`): CPU, GPU, variantes de RAM.

Escribe `perfil_hardware.csv` y `perfil_hardware.md` en esta carpeta. Uso: python3 construir_perfil.py
Solo biblioteca estándar.
"""
import csv
import json
import re
import statistics
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
TELEFONOS = [  # (carpeta, device_id, nombre)
    ("galaxy_a21s", "4581751f3ddfc5aa", "Samsung Galaxy A21s (SM-A217M)"),
    ("honor_x7b", "763ad71ebd74783d", "HONOR X7b (CLK-LX3)"),
    ("note20_ultra", "64aeb65c411df2b3", "Samsung Galaxy Note 20 Ultra (SM-N985F)"),
]
MODELOS = {"Ternary-Bonsai-2-2B-Q2_0.gguf": "bonsai", "Qwen3-1.7B-Q4_0.gguf": "qwen3"}


def ficha(carpeta: str, device_id: str) -> dict:
    texto = (RAIZ / carpeta / f"ficha_{device_id}.txt").read_text(encoding="utf-8")
    campo = lambda k: (re.search(rf"^{k}=(.*)$", texto, re.M) or [None, ""])[1].strip()
    features = (re.search(r"^Features\s*:\s*(.*)$", texto, re.M) or [None, ""])[1].split()
    frecuencias = [int(v) for v in re.findall(r"^cpu\d+: (\d+)$", texto, re.M)]
    grupos = {}
    for f in frecuencias:
        grupos[f] = grupos.get(f, 0) + 1
    return {
        "android": f"{campo('release')} (API {campo('sdk')})",
        "soc_ficha": campo("soc"),
        "memtotal_mb": round(int(re.search(r"MemTotal:\s*(\d+) kB", texto)[1]) / 1024, 1),
        "asimddp": "sí" if "asimddp" in features else "no",
        "frecuencias_max_ghz": " + ".join(f"{n}×{f / 1e6:.2f}" for f, n in sorted(grupos.items(), reverse=True)),
    }


def calibracion(carpeta: str) -> dict:
    """Mediana de las corridas de confirmación con la configuración elegida, por modelo."""
    out = {}
    for ruta in sorted((RAIZ / carpeta / "calibracion").glob("*.csv")):
        filas = list(csv.DictReader(ruta.open(encoding="utf-8-sig")))
        elegida = next((f["configuracion"] for f in filas if f["etapa"] == "elegida"), None)
        clave = MODELOS.get(filas[0]["modelo"]) if filas else None
        if not elegida or not clave:
            continue
        conf = [f for f in filas if f["etapa"] == "confirmacion" and f["configuracion"] == elegida and f["prefill_tps"]]
        med = lambda k: round(statistics.median(float(f[k]) for f in conf), 2)
        out[clave] = {"config": elegida, "prefill_tps": med("prefill_tps"), "decode_tps": med("decode_tps"),
                      "ttft_s": round(med("ttft_ms") / 1000, 1), "n": len(conf), "csv": ruta.name}
    return out


def variante_global(texto: str) -> str:
    """GSMArena lista juntas las variantes «Global» y «USA» del Note 20 Ultra; el SM-N985F es la Global (Exynos 990)."""
    return texto.split(" - Global")[0].strip() if texto and " - Global" in texto else texto


def capacidades_ram(variantes: str) -> list[int]:
    return sorted({int(x) for x in re.findall(r"(\d+)GB RAM", variantes.replace("/", "GB RAM, "))})


def variante_ram(memtotal_mb: float, variantes: str) -> str:
    """Menor RAM anunciada (en GiB) que no es menor que MemTotal: la única variante compatible con lo medido."""
    gb = capacidades_ram(variantes)
    compatibles = [g for g in gb if g * 1024 >= memtotal_mb]
    return f"{compatibles[0]} GB" if compatibles else "ninguna"


def main() -> None:
    gsma = json.loads((AQUI / "gsmarena_2026-11-23.json").read_text(encoding="utf-8"))["telefonos"]
    filas = []
    for carpeta, device_id, nombre in TELEFONOS:
        f, c, g = ficha(carpeta, device_id), calibracion(carpeta), gsma[carpeta]
        filas.append({
            "telefono": nombre, "device_id": device_id, "android": f["android"], "soc": f["soc_ficha"],
            "chipset_gsmarena": variante_global(g["chipset"]), "cpu_gsmarena": variante_global(g["cpu"]), "frecuencias_max_ghz": f["frecuencias_max_ghz"],
            "asimddp": f["asimddp"], "gpu_gsmarena": variante_global(g["gpu"]), "memtotal_mb": f["memtotal_mb"],
            "variantes_ram_gsmarena": g["internalmemory"], "variante_ram_compatible": variante_ram(f["memtotal_mb"], g["internalmemory"]),
            "anuncio_gsmarena": g["year"],
            **{f"{m}_{k}": c.get(m, {}).get(k) for m in ("bonsai", "qwen3") for k in ("config", "prefill_tps", "decode_tps", "ttft_s")},
        })
    with (AQUI / "perfil_hardware.csv").open("w", encoding="utf-8", newline="") as out:
        w = csv.DictWriter(out, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    lineas = [
        "# Perfil de hardware (descriptivo)", "",
        "Generado por `construir_perfil.py`. No es una clasificación: la gama de la muestra sigue la regla de `MemTotal`",
        "del protocolo (§2.2, `VE-D1`). Prellenado y decodificación: mediana de las corridas de confirmación de la",
        "calibración `VR8` con la configuración elegida (unos 115 tokens de prellenado y 32 de decodificación).", "",
        "| Teléfono | SoC | CPU (GSMArena) | `asimddp` | GPU (GSMArena) | `MemTotal` | Variante de RAM compatible | Bonsai 2 2B: prellenado / decodificación (tok/s), TTFT | Qwen3 1.7B: prellenado / decodificación (tok/s), TTFT |",
        "| :--- | :--- | :--- | :---: | :--- | ---: | :--- | :--- | :--- |",
    ]
    fmt = lambda x, d=2: f"{x:.{d}f}".replace(".", ",") if isinstance(x, float) else str(x)
    mb = lambda x: f"{round(x):,}".replace(",", "\u202f")
    for r in filas:
        lineas.append(
            f"| {r['telefono']} | {r['soc']} | {r['cpu_gsmarena']} | {r['asimddp']} | {r['gpu_gsmarena']} | "
            f"{mb(r['memtotal_mb'])} MB | {r['variante_ram_compatible']} (anunciadas: {'/'.join(map(str, capacidades_ram(r['variantes_ram_gsmarena'])))} GB) | "
            f"{fmt(r['bonsai_prefill_tps'])} / {fmt(r['bonsai_decode_tps'])}, {fmt(r['bonsai_ttft_s'], 1)} s | "
            f"{fmt(r['qwen3_prefill_tps'])} / {fmt(r['qwen3_decode_tps'])}, {fmt(r['qwen3_ttft_s'], 1)} s |")
    (AQUI / "perfil_hardware.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))


if __name__ == "__main__":
    main()
