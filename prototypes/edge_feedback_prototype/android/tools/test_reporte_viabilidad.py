"""Pruebas de reporte_viabilidad.py (VR6, fase 4; PLAN-edge-analysis.md), sin teléfono.

Uso (desde la carpeta del proyecto Android):
    python -m unittest discover -s tools -p "test_*.py"
"""
import csv
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERRAMIENTAS = Path(__file__).resolve().parent
sys.path.insert(0, str(HERRAMIENTAS))

import consolidar_viabilidad as cv  # noqa: E402
import reporte_viabilidad as rv  # noqa: E402
from test_consolidar_viabilidad import DATOS_E08, RAIZ, _bancos, _bitacora, _turnos_t1  # noqa: E402

AHORA = datetime(2026, 11, 7, 12, 0, tzinfo=timezone.utc)


def _resultado():
    """Dos celdas del mismo teléfono (30/36 y 24/36 en T1), una con bitácora y otra sin ella."""
    filas = _turnos_t1(30, archivo="s1.csv") + [
        {**f, "modelo": "Gemma"} for f in _turnos_t1(24, archivo="s2.csv")]
    return cv.consolidar(filas, [_bitacora(csv="s1.csv")], _bancos(), remuestreos=200)


class FilasT11(unittest.TestCase):
    def test_una_fila_por_celda_con_las_columnas_de_t11(self):
        filas = rv.filas_t11(_resultado())
        self.assertEqual(len(filas), 2)
        for fila in filas:
            self.assertEqual(set(fila), set(rv.COLUMNAS_T11))
        bonsai = next(f for f in filas if f["modelo"] == "Bonsai")
        self.assertEqual((bonsai["ev_p5_aciertos"], bonsai["ev_p5_n"], bonsai["ev_p5"]), (30, 36, round(30 / 36, 4)))
        self.assertEqual(bonsai["runtime"], "llama.cpp")
        self.assertLessEqual(bonsai["ev_p5_ic95_inf"], bonsai["ev_p5"])
        self.assertGreaterEqual(bonsai["ev_p5_ic95_sup"], bonsai["ev_p5"])

    def test_lo_que_no_se_puede_calcular_queda_vacio_y_con_motivo(self):
        resultado = _resultado()
        gemma = next(f for f in rv.filas_t11(resultado) if f["modelo"] == "Gemma")
        self.assertIsNone(gemma["ev_p6"])            # sin T2
        self.assertEqual(gemma["runtime"], "desconocido")
        motivos = {(n["metrica"], n["celdas"]) for n in rv.no_disponibles(resultado)}
        self.assertIn(("EV-P6", 2), motivos)
        self.assertIn(("EV-S7", 2), motivos)

    def test_el_csv_tiene_el_encabezado_fijo_y_celdas_vacias_para_none(self):
        texto = rv.a_csv(rv.filas_t11(_resultado()))
        lector = csv.DictReader(io.StringIO(texto))
        self.assertEqual(tuple(lector.fieldnames), rv.COLUMNAS_T11)
        filas = list(lector)
        self.assertEqual(len(filas), 2)
        self.assertTrue(all(f["ev_p6"] == "" for f in filas))


class Escritura(unittest.TestCase):
    def test_escribe_los_tres_archivos_con_procedencia(self):
        resultado = _resultado()
        with tempfile.TemporaryDirectory() as tmp:
            entrada = Path(tmp) / "s1.csv"
            entrada.write_text("a,b\n1,2\n", encoding="utf-8")
            proc = rv.procedencia(["consolidar"], [entrada], [None], HERRAMIENTAS, AHORA)
            carpeta = Path(tmp) / "edge_viability_2026-11-07" / "analisis"
            rutas = rv.escribir(carpeta, resultado, proc)
            self.assertEqual(sorted(r.name for r in rutas), sorted([rv.ARCHIVO_JSON, rv.ARCHIVO_CSV, rv.ARCHIVO_MD]))
            datos = json.loads((carpeta / rv.ARCHIVO_JSON).read_text(encoding="utf-8"))
            self.assertEqual(datos["procedencia"]["fecha_utc"], "2026-11-07T12:00:00Z")
            self.assertEqual(datos["procedencia"]["csv"][0]["sha256"], rv.sha256(entrada))
            self.assertEqual(datos["umbrales"]["sha256"], resultado["umbrales"]["sha256"])
            self.assertEqual(len(datos["t11"]), 2)
            md = (carpeta / rv.ARCHIVO_MD).read_text(encoding="utf-8")
            self.assertIn(resultado["umbrales"]["sha256"], md)
            self.assertIn("30/36", md)
            self.assertIn("propuestas para el equipo", md)

    def test_no_sobrescribe_una_carpeta_existente(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(rv.CarpetaExistente):
                rv.escribir(Path(tmp), _resultado(), rv.procedencia([], [], [], HERRAMIENTAS, AHORA))

    def test_la_comparacion_pareada_nombra_el_telefono(self):
        resultado = _resultado()
        md = rv.a_markdown(resultado, rv.filas_t11(resultado), rv.procedencia([], [], [], HERRAMIENTAS, AHORA))
        self.assertRegex(md, r"\| `tel1` \| EV-P5 \| Bonsai")


@unittest.skipUnless(DATOS_E08.exists(), "sin los CSV de E-08")
class EstadoGit(unittest.TestCase):
    """`arbol_sucio` refleja solo la carpeta del código, no los archivos sin rastrear del resto del repositorio."""

    def _repo(self, raiz: Path) -> Path:
        git = ["git", "-c", "user.name=prueba", "-c", "user.email=prueba@example.invalid"]
        codigo = raiz / "tools"
        codigo.mkdir()
        (codigo / "umbrales.json").write_text("{}\n")
        subprocess.run(["git", "init", "-q"], cwd=raiz, check=True)
        subprocess.run(["git", "add", "."], cwd=raiz, check=True)
        subprocess.run([*git, "commit", "-q", "-m", "inicial"], cwd=raiz, check=True)
        return codigo

    def test_limpio_aunque_haya_archivos_sin_rastrear_fuera_del_codigo(self):
        with tempfile.TemporaryDirectory() as tmp:
            codigo = self._repo(Path(tmp))
            (Path(tmp) / "corrida.csv").write_text("a\n")
            estado = rv.estado_git(codigo)
            self.assertFalse(estado["arbol_sucio"])
            self.assertRegex(estado["commit"], r"^[0-9a-f]{40}$")

    def test_sucio_si_cambia_un_archivo_del_codigo(self):
        with tempfile.TemporaryDirectory() as tmp:
            codigo = self._repo(Path(tmp))
            (codigo / "umbrales.json").write_text('{"cambio": 1}\n')
            self.assertTrue(rv.estado_git(codigo)["arbol_sucio"])

    def test_sucio_si_hay_un_archivo_sin_rastrear_en_el_codigo(self):
        with tempfile.TemporaryDirectory() as tmp:
            codigo = self._repo(Path(tmp))
            (codigo / "nuevo.py").write_text("\n")
            self.assertTrue(rv.estado_git(codigo)["arbol_sucio"])


class DatosReales(unittest.TestCase):
    def test_t11_cuadra_con_evaluar_veredictos_y_no_escribe_en_data(self):
        csvs = sorted(DATOS_E08.glob("edge_bench_banco_*.csv"))
        bancos_dir = RAIZ / "data/prompt_banks/json"
        verificador = subprocess.run([sys.executable, str(HERRAMIENTAS / "evaluar_veredictos.py"), *map(str, csvs), "--bancos", str(bancos_dir)],
                                     capture_output=True, text=True, encoding="utf-8")
        pares = [tuple(map(int, m)) for m in re.findall(r"exactitud del veredicto: (\d+)/(\d+)", verificador.stdout)]
        antes = sorted(p.name for p in DATOS_E08.iterdir())
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp) / "analisis"
            hecho = subprocess.run([sys.executable, str(HERRAMIENTAS / "consolidar_viabilidad.py"), *map(str, csvs),
                                    "--bancos", str(bancos_dir), "--remuestreos", "200", "--analisis", str(carpeta)],
                                   capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(hecho.returncode, 0, hecho.stdout + hecho.stderr)
            with (carpeta / rv.ARCHIVO_CSV).open(encoding="utf-8") as f:
                filas = [r for r in csv.DictReader(f) if r["ev_p5_n"]]
            t11 = (sum(int(r["ev_p5_aciertos"]) for r in filas), sum(int(r["ev_p5_n"]) for r in filas))
            self.assertEqual(t11, (sum(a for a, _ in pares), sum(n for _, n in pares)))
            procedencia = json.loads((carpeta / rv.ARCHIVO_JSON).read_text(encoding="utf-8"))["procedencia"]
            self.assertEqual(len(procedencia["csv"]), len(csvs))
            otra = subprocess.run([sys.executable, str(HERRAMIENTAS / "consolidar_viabilidad.py"), str(csvs[0]), "--analisis", str(carpeta)],
                                  capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(otra.returncode, 1)
        self.assertEqual(sorted(p.name for p in DATOS_E08.iterdir()), antes)


if __name__ == "__main__":
    unittest.main()
