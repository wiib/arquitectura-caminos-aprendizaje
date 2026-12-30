"""Pruebas de umbral_hardware.py (protocolo del teléfono v1.0, §5.2 y §5.3), sin teléfono.

Uso (desde la carpeta del proyecto Android):
    python -m unittest discover -s tools -p "test_*.py"
"""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERRAMIENTAS = Path(__file__).resolve().parent
sys.path.insert(0, str(HERRAMIENTAS))

import umbral_hardware as uh  # noqa: E402

UMBRALES = json.loads((HERRAMIENTAS / "umbrales_viabilidad.json").read_text(encoding="utf-8"))


def _celda(tel, modelo, runtime, a_tiempo, aceptadas=0, pico=800.0, ttft=1500.0, activa=False, backend="CPU",
           pesos=500.0, cierres_ok=True):
    def v(ok):
        return {"veredicto": "cumple" if ok else "no cumple"}
    return {
        "celda": {"telefono": tel, "modelo": modelo, "runtime": runtime, "backend": backend},
        "metricas": {
            "EV-P9": {"celda": {"aciertos": a_tiempo, "n": 90}},
            "EV-P6": {"celda": {"aciertos": aceptadas, "n": 90}},
            "EV-P2": {"maximo_mb": pico},
            "EV-P3": {"T2": ttft},
            "EV-S8": {"pesos_mb": pesos, "cache_runtime_mb": 0.0},
        },
        "veredictos": {"EV-G1": v(cierres_ok), "EV-G3": v(a_tiempo >= 81), "EV-G5": v(aceptadas >= 81),
                       "activacion": v(activa)},
    }


def _telefonos():
    return {
        "chico": {"telefono": "Chico", "android": "12 (API 31)", "asimddp": False, "memtotal_mb": 3711.0, "fija_el_umbral": True},
        "grande": {"telefono": "Grande", "android": "13 (API 33)", "asimddp": True, "memtotal_mb": 7444.0, "fija_el_umbral": False},
    }


class UmbralDeActivacion(unittest.TestCase):
    def test_sin_celdas_activas_no_hay_umbral_suficiente(self):
        r = uh.derivar({"celdas": [_celda("chico", "Bonsai", "llama.cpp", 0, ttft=None),
                                   _celda("grande", "Bonsai", "llama.cpp", 90, aceptadas=20)]}, _telefonos(), UMBRALES)
        self.assertEqual(r["umbral_de_activacion"]["celdas_que_activan"], 0)
        self.assertIn("desactivado en todos", r["umbral_de_activacion"]["resultado"])

    def test_con_una_celda_activa_remite_a_la_derivacion_de_la_celda(self):
        r = uh.derivar({"celdas": [_celda("grande", "Bonsai", "llama.cpp", 90, aceptadas=88, activa=True)]},
                       _telefonos(), UMBRALES)
        self.assertEqual(r["umbral_de_activacion"]["celdas_que_activan"], 1)
        self.assertIn("entradas_umbral_hardware", r["umbral_de_activacion"]["resultado"])


class CondicionDeCpu(unittest.TestCase):
    def test_se_aplica_si_ninguna_celda_armv80_pasa_ev_g3(self):
        r = uh.derivar({"celdas": [_celda("chico", "Bonsai", "llama.cpp", 0, ttft=None),
                                   _celda("grande", "Bonsai", "llama.cpp", 90, aceptadas=20)]}, _telefonos(), UMBRALES)
        cpu = r["condiciones_necesarias"]["cpu_llama_cpp"]
        self.assertTrue(cpu["se_aplica"])
        self.assertEqual(cpu["condicion"], "ARMv8.2 con dotprod (asimddp)")
        self.assertEqual([c["telefono"] for c in cpu["suficiente"]], ["Grande"])

    def test_no_se_aplica_si_una_celda_armv80_pasa_ev_g3(self):
        r = uh.derivar({"celdas": [_celda("chico", "Bonsai", "llama.cpp", 85)]}, _telefonos(), UMBRALES)
        self.assertFalse(r["condiciones_necesarias"]["cpu_llama_cpp"]["se_aplica"])

    def test_litert_no_deriva_regla_de_cpu(self):
        r = uh.derivar({"celdas": [_celda("grande", "Gemma", "LiteRT-LM", 31, backend="GPU")]}, _telefonos(), UMBRALES)
        lt = r["condiciones_necesarias"]["cpu_litert_lm"]
        self.assertFalse(lt["alguna_pasa_EV-G3"])
        self.assertEqual(lt["celdas"][0]["backend"], "GPU")


class RamAlmacenamientoYAndroid(unittest.TestCase):
    def setUp(self):
        self.r = uh.derivar({"celdas": [
            _celda("chico", "Qwen3", "llama.cpp", 0, pico=1327.0, ttft=None, pesos=1008.0),
            _celda("grande", "Qwen3", "llama.cpp", 90, pico=2411.0, pesos=1008.0),
        ]}, _telefonos(), UMBRALES)

    def test_ram_aplica_el_margen_de_ve_d5_y_marca_el_pico_sin_primer_token(self):
        ram = self.r["condiciones_necesarias"]["ram"]["por_modelo"][0]
        margen = UMBRALES["umbral_hardware"]["margen_ram"]
        self.assertEqual(ram["pico_telefono_que_fija_mb"], [1327.0])
        self.assertEqual(ram["disponible_min_por_telefono_que_fija_mb"], [round(1327.0 * margen, 1)])
        self.assertTrue(ram["pico_telefono_que_fija_sin_primer_token"])
        self.assertEqual(ram["disponible_min_por_pico_maximo_mb"], round(2411.0 * margen, 1))
        self.assertIn("1,25", self.r["condiciones_necesarias"]["ram"]["regla"])

    def test_almacenamiento_y_android_minimo(self):
        self.assertEqual(self.r["condiciones_necesarias"]["almacenamiento"]["por_modelo"][0]["pesos_mas_cache_mb"], 1008.0)
        self.assertEqual(self.r["condiciones_necesarias"]["android_minimo_sin_cierres"]["por_runtime"]["llama.cpp"], "12 (API 31)")

    def test_la_puerta_de_la_app_admite_por_ram_un_telefono_que_no_cumple_la_cpu(self):
        fila = next(x for x in self.r["puerta_de_la_app"]["por_telefono"]
                    if x["telefono"] == "Chico" and x["runtime"] == "llama.cpp")
        self.assertTrue(fila["puerta_app_admite_por_ram_total"])
        self.assertFalse(fila["condicion_cpu_necesaria"])


class PerfilYSalida(unittest.TestCase):
    def test_leer_perfil_clasifica_por_memtotal(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "perfil.csv"
            with ruta.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["telefono", "device_id", "android", "asimddp", "memtotal_mb"])
                w.writeheader()
                w.writerow({"telefono": "A", "device_id": "a", "android": "12 (API 31)", "asimddp": "no", "memtotal_mb": "3710.7"})
                w.writerow({"telefono": "B", "device_id": "b", "android": "13 (API 33)", "asimddp": "sí", "memtotal_mb": "7443.9"})
            t = uh.leer_perfil(ruta)
        self.assertTrue(t["a"]["fija_el_umbral"])
        self.assertFalse(t["b"]["fija_el_umbral"])
        self.assertTrue(t["b"]["asimddp"])

    def test_markdown_lleva_las_tres_secciones(self):
        r = uh.derivar({"celdas": [_celda("chico", "Bonsai", "llama.cpp", 0, ttft=None)]}, _telefonos(), UMBRALES)
        md = uh.a_markdown(r, {"commit": "x"})
        for titulo in ("## 1. Umbral de activación", "## 2. Condiciones necesarias", "## 3. Puerta de diseño"):
            self.assertIn(titulo, md)


if __name__ == "__main__":
    unittest.main()
