"""Pruebas de veredictos_viabilidad.py (VR6, fase 3; PLAN-edge-analysis.md), sin teléfono.

Uso (desde la carpeta del proyecto Android):
    python -m unittest discover -s tools -p "test_*.py"
"""
import re
import sys
import unittest
from pathlib import Path

HERRAMIENTAS = Path(__file__).resolve().parent
sys.path.insert(0, str(HERRAMIENTAS))

import consolidar_viabilidad as cv  # noqa: E402
import veredictos_viabilidad as vv  # noqa: E402
from test_consolidar_viabilidad import RAIZ, _bancos, _bitacora, _fila, _turnos_t1  # noqa: E402
from test_intervalos_viabilidad import R, _verificador  # noqa: E402

U = vv.cargar_umbrales()
CUMPLE, NO_CUMPLE, ND = vv.CUMPLE, vv.NO_CUMPLE, vv.NO_DISPONIBLE


def _m(**metricas):
    base = {"EV-P1": {"disponible": False, "motivo": "x"}, "EV-P2": {"disponible": False, "motivo": "x"},
            "EV-S8": {"disponible": False, "motivo": "x"}, "EV-P3": {}, "EV-P4": {}, "EV-P6": {"disponible": False, "motivo": "x"}}
    base.update(metricas)
    return base


def _p2(pico, pct):
    return {"maximo_mb": pico, "porcentaje_memtotal": pct, "memtotal_mb": 4000}


def _p1(**cierres):
    return {"cierres": {"ninguno": 3, **cierres}}


class Umbrales(unittest.TestCase):
    def test_el_archivo_tiene_los_umbrales_del_protocolo_y_su_huella(self):
        self.assertEqual((U["memoria"]["A_ram_pico_mb_max"], U["memoria"]["B_ram_pico_pct_memtotal_max"]), (1200, 60))
        self.assertEqual((U["EV-G3"]["t2_a_tiempo_min"], U["EV-G3"]["presupuesto_ms"]), (0.90, 8000))
        self.assertEqual((U["EV-G4"]["exactitud_min"], U["EV-G4"]["ic_inferior_min"], U["EV-G5"]["retroalimentacion_aceptada_min"]), (0.80, 0.60, 0.90))
        self.assertEqual((U["EV-G6"]["conmutacion_mediana_ms_max"], U["umbral_hardware"]["margen_ram"]), (200, 1.25))
        self.assertEqual(len(U["_sha256"]), 64)

    def test_el_modulo_no_tiene_umbrales_en_el_codigo(self):
        codigo = (HERRAMIENTAS / "veredictos_viabilidad.py").read_text(encoding="utf-8")
        for valor in ("1200", "1500", "0.90", "0.80", "0.60", "1.25"):
            self.assertNotIn(valor, codigo)


class Memoria(unittest.TestCase):
    def test_lectura_a(self):
        self.assertEqual(vv.memoria(_m(**{"EV-P2": _p2(1100, 30), "EV-S8": {"pesos_mb": 900, "cache_runtime_mb": 10}}), U)["A"]["veredicto"], CUMPLE)
        self.assertEqual(vv.memoria(_m(**{"EV-P2": _p2(1300, 30)}), U)["A"]["veredicto"], NO_CUMPLE)
        self.assertEqual(vv.memoria(_m(**{"EV-P2": _p2(1100, 30)}), U)["A"]["veredicto"], ND)

    def test_lectura_b_necesita_saber_si_hubo_oom(self):
        self.assertEqual(vv.memoria(_m(**{"EV-P2": _p2(1500, 50), "EV-P1": _p1()}), U)["B"]["veredicto"], CUMPLE)
        self.assertEqual(vv.memoria(_m(**{"EV-P2": _p2(1500, 50), "EV-P1": _p1(OOM=1)}), U)["B"]["veredicto"], NO_CUMPLE)
        self.assertEqual(vv.memoria(_m(**{"EV-P2": _p2(1500, 70), "EV-P1": _p1()}), U)["B"]["veredicto"], NO_CUMPLE)
        self.assertEqual(vv.memoria(_m(**{"EV-P2": _p2(1500, 50)}), U)["B"]["veredicto"], ND)

    def test_ev_g2_cumple_con_cualquiera_de_las_dos(self):
        mem = vv.memoria(_m(**{"EV-P2": _p2(1500, 50), "EV-P1": _p1()}), U)
        self.assertEqual(vv.ev_g2(mem), {"veredicto": CUMPLE, "lectura": "B"})


class Puertas(unittest.TestCase):
    def test_ev_g3_y_ev_g5_en_sus_bordes(self):
        ok = _m(**{"EV-P9": {"celda": {"proporcion": 0.9}}})
        self.assertEqual(vv.ev_g3(ok, U)["veredicto"], CUMPLE)
        lento = _m(**{"EV-P9": {"celda": {"proporcion": 0.8889}}})
        self.assertEqual(vv.ev_g3(lento, U)["veredicto"], NO_CUMPLE)
        # El TTFT ya no decide (protocolo v0.9, ADR-017).
        ttft_alto = _m(**{"EV-P9": {"celda": {"proporcion": 1.0}}, "EV-P3": {"T2": {"mediana": 9000}}})
        self.assertEqual(vv.ev_g3(ttft_alto, U)["veredicto"], CUMPLE)
        self.assertEqual(vv.ev_g3(_m(), U)["veredicto"], ND)
        self.assertEqual(vv.ev_g5(_m(**{"EV-P6": {"celda": {"proporcion": 0.9}}}), U)["veredicto"], CUMPLE)
        self.assertEqual(vv.ev_g5(_m(**{"EV-P6": {"celda": {"proporcion": 0.8889}}}), U)["veredicto"], NO_CUMPLE)

    def test_ev_g4_provisional_solo_puede_no_cumplir(self):
        def intervalos(est, bajo, supera, provisional):
            return {"EV-P5": {"ic": {"estimacion": est, "ic95": [bajo, 1.0]}},
                    "EV-G4": {"linea_base": "textual", "provisional": provisional, "supera_la_base": supera, "motivo": "falta --verificador",
                              "diferencia_slm_menos_base": {"ic95": [0.01, 0.2]}}}
        self.assertEqual(vv.ev_g4(intervalos(0.9, 0.7, True, False), U)["veredicto"], CUMPLE)
        self.assertEqual(vv.ev_g4(intervalos(0.9, 0.55, True, False), U)["veredicto"], NO_CUMPLE)
        self.assertEqual(vv.ev_g4(intervalos(0.9, 0.7, True, True), U)["veredicto"], ND)
        self.assertEqual(vv.ev_g4(intervalos(0.7, 0.6, True, True), U)["veredicto"], NO_CUMPLE)

    def test_combinar(self):
        self.assertEqual(vv.combinar({"a": {"veredicto": CUMPLE}, "b": {"veredicto": ND}})["veredicto"], ND)
        self.assertEqual(vv.combinar({"a": {"veredicto": NO_CUMPLE}, "b": {"veredicto": ND}})["veredicto"], NO_CUMPLE)
        self.assertEqual(vv.combinar({"a": {"veredicto": CUMPLE}})["veredicto"], CUMPLE)


def _t2(archivo, aceptados=45, a_tiempo=45, ttft=900, decode=12, **extra):
    return [{**_fila(tipo_inferencia="reformulacion_plantilla", prompt_id=f"e{i // 3}", opcion_id=str(i % 3),
                     guardrails_ok=str(i < aceptados).lower(), timeout=str(i >= a_tiempo).lower(), ttft_motor_ms=ttft,
                     decode_tokens_por_segundo_motor=decode, ram_pico_mb=900, **extra), "_archivo": archivo} for i in range(45)]


def _celda_completa(modelo="Bonsai", runtime="llama.cpp", aceptados=45, a_tiempo=45):
    t1 = [{**f, "modelo": modelo, "ram_pico_mb": "900"} for f in _turnos_t1(36, archivo=f"{modelo}_t1.csv")]
    t2 = [{**f, "modelo": modelo} for f in _t2(f"{modelo}_t2.csv", aceptados=aceptados, a_tiempo=a_tiempo)]
    bitacora = [_bitacora(modelo=modelo, runtime=runtime, csv=f"{modelo}_t1.csv", pesos_mb=800, cache_runtime_mb=50),
                _bitacora(modelo=modelo, runtime=runtime, csv=f"{modelo}_t2.csv", tarea="T2", pesos_mb=800)]
    return t1 + t2, bitacora


class Integracion(unittest.TestCase):
    def setUp(self):
        self.bancos = _bancos()
        self.bancos["verificador"] = _verificador(self.bancos, acierta_forma=28, acierta_numerica=20)

    def test_una_celda_completa_activa_el_modulo_y_la_evaluacion_local(self):
        filas, bitacora = _celda_completa()
        r = cv.consolidar(filas, bitacora, self.bancos, {"tel1": 4000.0}, remuestreos=R)
        v = r["celdas"][0]["veredictos"]
        self.assertEqual({k: v[k]["veredicto"] for k in ("EV-G1", "EV-G2", "EV-G3", "EV-G5", "EV-G4")}, {k: CUMPLE for k in ("EV-G1", "EV-G2", "EV-G3", "EV-G5", "EV-G4")})
        self.assertEqual((v["activacion"]["veredicto"], v["evaluacion_local"]["veredicto"]), (CUMPLE, CUMPLE))
        self.assertEqual(v["memoria"]["A"]["veredicto"], CUMPLE)
        self.assertEqual(r["umbrales"]["sha256"], U["_sha256"])

    def test_propuesta_por_telefono_y_entradas_del_umbral(self):
        filas_a, bit_a = _celda_completa("Bonsai", aceptados=45)
        filas_b, bit_b = _celda_completa("Qwen", aceptados=42)
        r = cv.consolidar(filas_a + filas_b, bit_a + bit_b, self.bancos, {"tel1": 4000.0}, remuestreos=R)
        propuesta = r["telefonos"]["tel1"]["propuesta_modelo"]
        self.assertEqual((propuesta["propuesta"]["modelo"], propuesta["brazo"], propuesta["estado"]), ("Bonsai", "llama.cpp", "propuesta para el equipo"))
        self.assertIsNotNone(propuesta["empate_en_ev_p6"])
        umbral = r["telefonos"]["tel1"]["umbral_hardware"]
        self.assertEqual((umbral["ram_disponible_minima_mb"], umbral["almacenamiento_mb"]), (1125.0, 850.0))

    def test_litert_solo_si_ninguna_celda_de_llama_activa(self):
        filas_a, bit_a = _celda_completa("Bonsai", runtime="llama.cpp", a_tiempo=30)  # no pasa EV-G3
        filas_b, bit_b = _celda_completa("Gemma", runtime="LiteRT-LM")
        propuesta = cv.consolidar(filas_a + filas_b, bit_a + bit_b, self.bancos, {"tel1": 4000.0}, remuestreos=R)["telefonos"]["tel1"]["propuesta_modelo"]
        self.assertEqual(propuesta["brazo"], "LiteRT-LM")
        self.assertIn("desviación", propuesta["desviacion"])

    def test_sin_celdas_que_activen_hay_degradacion_controlada(self):
        filas, bitacora = _celda_completa(a_tiempo=30)
        propuesta = cv.consolidar(filas, bitacora, self.bancos, {"tel1": 4000.0}, remuestreos=R)["telefonos"]["tel1"]["propuesta_modelo"]
        self.assertIsNone(propuesta["propuesta"])
        self.assertIn("degradación controlada", propuesta["estado"])

    def test_una_celda_solo_de_t0_no_tiene_veredictos_del_slm_y_cuenta_para_ev_g6(self):
        t0 = [{**_fila(tipo_inferencia="ninguna", prompt_id=f"e{i // 3}", opcion_id=str(i % 3), fuente_feedback="STATIC_TEMPLATE_OFFLINE",
                       conmutacion_plantilla_ms=120, backend=""), "_archivo": "t0.csv"} for i in range(45)]
        r = cv.consolidar(t0, [_bitacora(csv="t0.csv", tarea="T0", runtime="", backend="")], self.bancos, remuestreos=R)
        self.assertIn("nota", r["celdas"][0]["veredictos"])
        self.assertEqual(r["telefonos"]["tel1"]["EV-G6"]["veredicto"], CUMPLE)


class EvS10(unittest.TestCase):
    def test_el_mapa_coincide_con_la_seccion_9_del_documento_de_cobertura(self):
        doc = (RAIZ / "docs/09_evaluation/03_curriculum_coverage.md").read_text(encoding="utf-8")
        tabla = {item: sorted(re.findall(r"M\.4\.\d+\.\d+", fila)) for item, fila in re.findall(r"^\| `(\w+)` \|([^\n]*Sí \([^\n]*)$", doc, re.M)}
        mapa = vv.cargar_destrezas()
        self.assertEqual(set(mapa), set(tabla))
        for item, codigos in mapa.items():
            self.assertTrue(set(codigos) <= set(tabla[item]), item)

    def test_ev_s10_por_destreza_y_en_conjunto(self):
        celda = cv.consolidar(_turnos_t1(36), [], _bancos(), remuestreos=R)["celdas"][0]
        s10 = celda["metricas"]["EV-S10"]
        self.assertEqual(s10["conjunto"]["n"], 5)
        self.assertEqual(set(s10["por_destreza"]), {"M.4.1.8", "M.4.1.10", "M.4.1.20", "M.4.1.21", "M.4.1.55", "M.4.1.56"})
        self.assertEqual(s10["por_destreza"]["M.4.1.21"]["n"], 2)


if __name__ == "__main__":
    unittest.main()
