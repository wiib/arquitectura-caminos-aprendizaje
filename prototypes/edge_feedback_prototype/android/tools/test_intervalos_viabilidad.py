"""Pruebas de intervalos_viabilidad.py (VR6, fase 2; PLAN-edge-analysis.md), sin teléfono.

Uso (desde la carpeta del proyecto Android):
    python -m unittest discover -s tools -p "test_*.py"
"""
import sys
import unittest
from pathlib import Path

HERRAMIENTAS = Path(__file__).resolve().parent
sys.path.insert(0, str(HERRAMIENTAS))

import consolidar_viabilidad as cv  # noqa: E402
import intervalos_viabilidad as iv  # noqa: E402
from test_consolidar_viabilidad import RAIZ, _bancos, _fila, _turnos_t1  # noqa: E402

R = 500  # remuestreos en las pruebas: el protocolo usa 10 000; aquí basta para comprobar la lógica


def _verificador(bancos, acierta_forma=36, acierta_numerica=30):
    """Export ficticio de StepVerifierTest: la base con forma acierta los primeros ``acierta_forma`` turnos."""
    salida = {}
    for i, (clave, turno) in enumerate(sorted(bancos["banco"].items())):
        otro = "incorrecto" if turno["esperado"] == "correcto" else "correcto"
        salida[clave] = {"base_forma": (turno["esperado"] if i < acierta_forma else otro, None),
                         "base_numerica": (turno["esperado"] if i < acierta_numerica else otro, None),
                         "verificador": (turno["esperado"], None)}
    return salida


class Bootstrap(unittest.TestCase):
    def test_valores_constantes_dan_un_intervalo_degenerado_y_la_semilla_reproduce(self):
        casos = [(f"i{k}", 1.0) for k in range(10)]
        self.assertEqual(iv.bootstrap_conglomerados(casos, R)["ic95"], [1.0, 1.0])
        variados = [(f"i{k % 5}", float(k % 3 == 0)) for k in range(30)]
        self.assertEqual(iv.bootstrap_conglomerados(variados, R, 7), iv.bootstrap_conglomerados(variados, R, 7))

    def test_se_remuestrean_conglomerados_y_la_estimacion_pondera_por_caso(self):
        casos = [("a", 1.0)] * 3 + [("b", 0.0)]  # un ítem con tres turnos acertados y otro con uno fallado
        r = iv.bootstrap_conglomerados(casos, R)
        self.assertEqual((r["estimacion"], r["conglomerados"], r["casos"]), (0.75, 2, 4))
        self.assertTrue(r["ic95"][0] == 0.0 and r["ic95"][1] == 1.0)  # solo hay cuatro remuestras posibles

    def test_sin_casos(self):
        self.assertIsNone(iv.bootstrap_conglomerados([])["ic95"])


class PorCelda(unittest.TestCase):
    def test_sensibilidad_sin_la_primera_sesion_por_hora_de_inicio(self):
        primera = _turnos_t1(0, archivo="b.csv", timestamp_inicio=100)   # empieza antes aunque el archivo sea «b»
        segunda = _turnos_t1(36, archivo="a.csv", timestamp_inicio=900)
        celda = cv.consolidar(primera + segunda, [], _bancos(), remuestreos=R)["celdas"][0]
        p5 = celda["intervalos"]["EV-P5"]
        self.assertEqual(p5["ic"]["estimacion"], 0.5)
        self.assertEqual(p5["sin_primera_sesion"]["estimacion"], 1.0)

    def test_ev_g4_elige_la_linea_base_mas_fuerte_y_supera_solo_si_el_ic_queda_sobre_cero(self):
        bancos = _bancos()
        bancos["verificador"] = _verificador(bancos, acierta_forma=30, acierta_numerica=20)
        perfecto = cv.consolidar(_turnos_t1(36) + _turnos_t1(36, archivo="s2.csv"), [], bancos, remuestreos=R)["celdas"][0]
        g4 = perfecto["intervalos"]["EV-G4"]
        self.assertEqual(g4["linea_base"], "forma")
        self.assertFalse(g4["provisional"])
        self.assertEqual(g4["exactitud_lineas_base"]["forma"], round(30 / 36, 4))
        self.assertEqual(g4["diferencia_slm_menos_base"]["estimacion"], round(6 / 36, 4))
        self.assertTrue(g4["supera_la_base"])
        igual = cv.consolidar(_turnos_t1(30), [], bancos, remuestreos=R)["celdas"][0]["intervalos"]["EV-G4"]
        self.assertFalse(igual["supera_la_base"])

    def test_sin_verificador_la_comparacion_es_provisional(self):
        g4 = cv.consolidar(_turnos_t1(36), [], _bancos(), remuestreos=R)["celdas"][0]["intervalos"]["EV-G4"]
        self.assertTrue(g4["provisional"])
        self.assertEqual(g4["linea_base"], "textual")
        self.assertIn("--verificador", g4["motivo"])

    def test_t1h_se_reporta_aparte_y_no_entra_en_ev_g4(self):
        filas = _turnos_t1(36, modo_t1="T1-H_sin_slm", tipo_inferencia="ninguna")
        celda = cv.consolidar(filas, [], _bancos(), remuestreos=R)["celdas"][0]
        self.assertEqual(celda["sesiones"], {"T1-H": 1})
        self.assertEqual(celda["metricas"]["EV-P5 (T1-H)"]["celda"]["aciertos"], 36)
        self.assertNotIn("EV-G4", celda["intervalos"])
        self.assertFalse(celda["metricas"]["EV-P5"]["disponible"])


class Comparaciones(unittest.TestCase):
    def test_solo_dentro_de_un_telefono_y_por_caso(self):
        bonsai = _turnos_t1(36, archivo="b.csv")
        gemma = [{**f, "modelo": "Gemma"} for f in _turnos_t1(18, archivo="g.csv")]
        otro_telefono = [{**f, "device_id": "tel2"} for f in _turnos_t1(36, archivo="o.csv")]
        comparaciones = cv.consolidar(bonsai + gemma + otro_telefono, [], _bancos(), remuestreos=R)["comparaciones_en_el_telefono"]
        self.assertEqual(len(comparaciones), 1)
        c = comparaciones[0]
        self.assertEqual((c["metrica"], c["casos_comunes"], c["a"]["telefono"], c["b"]["telefono"]), ("EV-P5", 36, "tel1", "tel1"))
        self.assertEqual(abs(c["diferencia_a_menos_b"]["estimacion"]), 0.5)

    def test_ev_p6_se_compara_por_ejercicio_y_opcion(self):
        def t2(modelo, aceptados):
            return [{**_fila(tipo_inferencia="reformulacion_plantilla", modelo=modelo, prompt_id=f"e{i // 3}", opcion_id=str(i % 3),
                             guardrails_ok=str(i < aceptados).lower(), timeout="false"), "_archivo": f"{modelo}.csv"} for i in range(45)]
        comparaciones = cv.consolidar(t2("A", 45) + t2("B", 36), [], _bancos(), remuestreos=R)["comparaciones_en_el_telefono"]
        c = next(x for x in comparaciones if x["metrica"] == "EV-P6")
        self.assertEqual((c["casos_comunes"], c["diferencia_a_menos_b"]["estimacion"]), (45, 0.2))
        self.assertEqual(c["diferencia_a_menos_b"]["conglomerados"], 15)


HUMO_T1H = RAIZ / "data/results/edge_feedback_prototype/humo_t1h_20261025"


@unittest.skipUnless(HUMO_T1H.exists(), "sin la corrida de humo de T1-H")
class DatosReales(unittest.TestCase):
    def test_la_corrida_de_humo_t1h_da_34_de_36_como_su_readme(self):
        bancos = cv.cargar_bancos(cv.BANCO, None, HUMO_T1H / "verificacion_banco_v9_formas_equivalentes_sin_ejemplo.csv")
        celda = cv.consolidar(cv.cargar_csv([HUMO_T1H / "edge_bench_banco_20261025_152948.csv"]), [], bancos, remuestreos=R)["celdas"][0]
        self.assertEqual(celda["metricas"]["EV-P5 (T1-H)"]["celda"]["aciertos"], 34)
        self.assertEqual(celda["metricas"]["EV-P5 (T1-H)"]["celda"]["n"], 36)


if __name__ == "__main__":
    unittest.main()
