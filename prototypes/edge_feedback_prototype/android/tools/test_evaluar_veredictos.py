"""Pruebas de evaluar_veredictos.py, bancos.py y la rúbrica automática de evaluar_comentarios.py (sin teléfono).

Uso (desde la carpeta del proyecto Android):
    python -m unittest discover -s tools -p "test_*.py"
"""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

HERRAMIENTAS = Path(__file__).resolve().parent
sys.path.insert(0, str(HERRAMIENTAS))

import evaluar_veredictos as ev  # noqa: E402
from bancos import cargar, clave_de  # noqa: E402

RAIZ = HERRAMIENTAS.parents[3]
BANCO_V9 = RAIZ / "data/prompt_banks/json/banco_prompts_v9.json"
BANCO_V7 = RAIZ / "data/prompt_banks/json/banco_prompts_v7.json"


def salida(oks: list[bool], comentario: str = "c") -> str:
    pasos = ",".join(f'{{"calc":"x","ok":{str(ok).lower()}}}' for ok in oks)
    return f'{{"pasos":[{pasos}],"comentario":"{comentario}"}}'


class LineaBaseTextual(unittest.TestCase):
    def test_v7_se_resuelve_comparando_la_respuesta_final(self):
        turnos = ev.turnos_del_banco(cargar(BANCO_V7))
        self.assertEqual(18, len(turnos))
        self.assertTrue(all(t["base"][0] == t["esperado"] for t in turnos.values()))

    def test_v9_rompe_el_atajo_justo_en_los_tipos_previstos(self):
        turnos = ev.turnos_del_banco(cargar(BANCO_V9)).values()
        aciertos = Counter(t["tipo"] for t in turnos if t["base"][0] == t["esperado"])
        totales = Counter(t["tipo"] for t in turnos)
        self.assertEqual(36, sum(totales.values()))
        self.assertEqual(0, aciertos["forma_equivalente_aceptada"])
        self.assertEqual(0, aciertos["respuesta_correcta_paso_erroneo"])
        for tipo in ("estandar", "forma_no_aceptada", "metodo_alternativo"):
            self.assertEqual(totales[tipo], aciertos[tipo], tipo)

    def test_compara_por_pregunta_y_quita_aclaraciones(self):
        turno = ("Ejercicio: e\nRespuesta correcta: a) 13; b) $24\nDesarrollo del estudiante:\n"
                 "a) moda = 13 (aparece 2 veces)\nb) 120 × 2/10 = 25")
        self.assertEqual(("parcialmente_correcto", "b"), ev.linea_base_textual(turno, "preguntas:2"))

    def test_en_pasos_solo_ve_la_linea_respuesta(self):
        turno = "Ejercicio: e\nRespuesta correcta: x = 7/2\nDesarrollo del estudiante:\n1) 2x = 7\nRespuesta: x = 3.5"
        self.assertEqual(("incorrecto", "2"), ev.linea_base_textual(turno, "pasos:2"))


class Localizacion(unittest.TestCase):
    def test_primer_ok_false_en_pasos_y_en_preguntas(self):
        self.assertEqual("2", ev.primer_error_modelo(salida([True, False]), preguntas=False))
        self.assertEqual("b", ev.primer_error_modelo(salida([True, False, False]), preguntas=True))
        self.assertIsNone(ev.primer_error_modelo(salida([True, True]), preguntas=False))

    def test_salida_sin_pasos_legibles_no_localiza(self):
        self.assertIsNone(ev.primer_error_modelo("El paso 2 está mal.", preguntas=False))
        self.assertEqual("1", ev.primer_error_modelo("```json\n" + salida([False]) + "\n```", preguntas=False))

    def test_pasos_aceptados_del_banco_v9_y_de_los_anteriores(self):
        v9 = {i["id"]: i for i in cargar(BANCO_V9)}
        self.assertEqual(["1", "2"], ev.pasos_aceptados(v9["extensa_probabilidad_combinatoria"], 1))
        self.assertEqual([], ev.pasos_aceptados(v9["corta_racionales_decimal"], 1))
        v7 = {i["id"]: i for i in cargar(BANCO_V7)}
        self.assertEqual(["2"], ev.pasos_aceptados(v7["media_inecuaciones"], 1))
        self.assertEqual(["b"], ev.pasos_aceptados(v7["multiturno_razones_trigonometricas"], 2))

    def test_bancos_por_version(self):
        self.assertEqual("v9", clave_de("v9_formas_equivalentes_sin_ejemplo"))
        self.assertEqual("v7", clave_de("v8_calc_operacion_comentario_plantilla"))
        self.assertEqual("v6", clave_de("v6_instruccion_banco_v6"))


class Reporte(unittest.TestCase):
    def test_csv_de_ejemplo(self):
        version = "v9_formas_equivalentes_sin_ejemplo"
        filas = [
            # Veredicto y paso correctos.
            ("corta_propiedad_distributiva", 1, salida([False])),
            # Veredicto correcto, pero marca la línea "Respuesta" y no el paso 1: no localiza.
            ("media_factoreo_cuadratica", 1, salida([True, True, False])),
            # Correcto y sin errores marcados.
            ("corta_racionales_decimal", 1, salida([True, True])),
            ("warmup", 1, "Hola"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "edge_bench_banco_prueba.csv"
            with ruta.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["prompt_id", "turno_numero", "version_prompt", "respuesta_generada", "es_warmup"])
                for pid, turno, texto in filas:
                    veredicto = "correcto" if "false" not in texto else "incorrecto"
                    texto = texto if pid == "warmup" else texto[:-1] + f',"veredicto":"{veredicto}"}}'
                    w.writerow([pid, turno, version, texto, str(pid == "warmup").lower()])
            out = subprocess.run([sys.executable, str(HERRAMIENTAS / "evaluar_veredictos.py"), str(ruta),
                                  "--banco", str(BANCO_V9)], capture_output=True, text=True, encoding="utf-8", check=True)
        self.assertIn(f"== {version}: 3 turnos", out.stdout)
        self.assertIn("exactitud del veredicto: 3/3", out.stdout)
        self.assertIn("localización del 1.er error: 1/2 = 50.0%", out.stdout)
        self.assertIn("línea base textual:      veredicto 2/3", out.stdout)


class Verificador(unittest.TestCase):
    def test_lineas_base_sin_slm_desde_el_csv_del_verificador(self):
        filas = ev.turnos_del_banco(cargar(BANCO_V9))
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "verificacion.csv"
            with ruta.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["prompt_id", "turno_numero"] + [f"{k}_{c}" for k in ev.SIN_SLM for c in ("veredicto", "primer_error")])
                for (pid, turno), t in filas.items():
                    paso = (t["aceptados"] or [""])[0]
                    # Verificador perfecto; líneas base que nunca deciden.
                    w.writerow([pid, turno, "", "", "", "", t["esperado"], paso])
            out = subprocess.run([sys.executable, str(HERRAMIENTAS / "evaluar_veredictos.py"), "--linea-base",
                                  "--banco", str(BANCO_V9), "--verificador", str(ruta)],
                                 capture_output=True, text=True, encoding="utf-8", check=True)
        self.assertIn("verificador (T1-H):      veredicto 36/36 = 100.0%; localización 19/19 = 100.0%; decide 36/36", out.stdout)
        self.assertIn("línea base numérica:     veredicto 0/36 = 0.0%", out.stdout)


class RubricaAutomatica(unittest.TestCase):
    def test_c1_y_c3_aceptan_las_dos_formas_de_contar(self):
        try:
            import evaluar_comentarios as ec
        except ImportError as e:  # openpyxl
            self.skipTest(str(e))
        item = {i["id"]: i for i in cargar(BANCO_V9)}["extensa_probabilidad_combinatoria"]
        comentario = "Existe un error en el paso 2: los favorables también se cuentan con orden, P(5,3) = 60; 60/336."
        self.assertEqual((1, 1), ec.auto(item, "incorrecto", 1, "incorrecto", comentario))
        self.assertEqual((0, 0), ec.auto(item, "incorrecto", 1, "incorrecto", "Existe un error en el paso 3."))


if __name__ == "__main__":
    unittest.main()
