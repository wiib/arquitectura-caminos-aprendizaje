"""Pruebas de consolidar_viabilidad.py (VR6, fase 1; PLAN-edge-analysis.md), sin teléfono.

Uso (desde la carpeta del proyecto Android):
    python -m unittest discover -s tools -p "test_*.py"
"""
import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERRAMIENTAS = Path(__file__).resolve().parent
sys.path.insert(0, str(HERRAMIENTAS))

import consolidar_viabilidad as cv  # noqa: E402
from bancos import cargar  # noqa: E402

RAIZ = HERRAMIENTAS.parents[3]
BANCO_V9 = RAIZ / "data/prompt_banks/json/banco_prompts_v9.json"
DATOS_E08 = RAIZ / "data/results/edge_feedback_prototype"
VERSION = "v9_x"


def _fila(**campos) -> dict:
    base = {c: "" for c in cv.COLUMNAS_MINIMAS}
    base.update({"device_id": "tel1", "modelo": "Bonsai", "backend": "CPU", "version_prompt": VERSION, "es_warmup": "false",
                 "tipo_inferencia": "verificacion_procedimiento", "repeticion": "1", "run_id": "r"})
    base.update({k: str(v) for k, v in campos.items()})
    return base


def _turnos_t1(aciertos_hasta: int, archivo="s1.csv", repeticion="1", **extra) -> list[dict]:
    """Las 36 filas de una sesión de T1 con el banco v9; las primeras ``aciertos_hasta`` aciertan el veredicto."""
    filas, i = [], 0
    for item in cargar(BANCO_V9):
        for turno, esperado in enumerate(item["veredictos_esperados"], start=1):
            veredicto = esperado if i < aciertos_hasta else ("correcto" if esperado != "correcto" else "incorrecto")
            filas.append({**_fila(prompt_id=item["id"], turno_numero=turno, categoria_prompt=item["categoria"], repeticion=repeticion,
                                  respuesta_generada=json.dumps({"veredicto": veredicto}), **extra), "_archivo": archivo})
            i += 1
    return filas


def _bancos():
    return {"banco": cv.turnos_del_banco(cargar(BANCO_V9)), "por_banco": {"v9": cv.turnos_del_banco(cargar(BANCO_V9))}}


def _bitacora(**campos) -> dict:
    fila = {c: "" for c in cv.COLUMNAS_BITACORA}
    fila.update({"telefono": "tel1", "modelo": "Bonsai", "runtime": "llama.cpp", "backend": "CPU", "tarea": "T1",
                 "csv": "s1.csv", "repeticion": "1", "cierre": "ninguno", "carga": "fria"})
    fila.update({k: str(v) for k, v in campos.items()})
    return fila


def _celda(resultado, **filtro):
    return next(c for c in resultado["celdas"] if all(c["celda"][k] == v for k, v in filtro.items()))


class TareaYSesion(unittest.TestCase):
    def test_la_tarea_sale_de_la_columna_o_de_tipo_inferencia(self):
        self.assertEqual(cv.tarea({"tarea": "T3", "tipo_inferencia": "verificacion_procedimiento"}), "T3")
        self.assertEqual(cv.tarea({"tipo_inferencia": "reformulacion_plantilla"}), "T2")
        self.assertEqual(cv.tarea({"tipo_inferencia": "ninguna"}), "T0")
        self.assertIsNone(cv.tarea({"tipo_inferencia": ""}))

    def test_una_sesion_es_un_csv_por_repeticion_y_el_warmup_no_cuenta(self):
        filas = _turnos_t1(36, repeticion="1") + _turnos_t1(36, repeticion="2") + [{**_fila(es_warmup="true", repeticion="0"), "_archivo": "s1.csv"}]
        celda = cv.consolidar(filas, [], _bancos())["celdas"][0]
        self.assertEqual(celda["sesiones"], {"T1": 2})

    def test_faltan_columnas_del_csv_o_de_la_bitacora(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "malo.csv"
            ruta.write_text("run_id,device_id\n1,a\n", encoding="utf-8")
            with self.assertRaisesRegex(cv.ErrorContrato, "faltan columnas"):
                cv.cargar_csv([ruta])
            bitacora = Path(tmp) / "bitacora.csv"
            bitacora.write_text("fecha_hora,telefono\n", encoding="utf-8")
            with self.assertRaisesRegex(cv.ErrorContrato, "Anexo A"):
                cv.cargar_bitacora(bitacora)


class Metricas(unittest.TestCase):
    def test_ev_p5_estricto_por_sesion_y_por_categoria(self):
        filas = _turnos_t1(30)
        filas[0]["respuesta_generada"] = "texto sin JSON"  # sin veredicto: error
        p5 = cv.consolidar(filas, [], _bancos())["celdas"][0]["metricas"]
        self.assertEqual(p5["EV-P5"]["celda"], {"aciertos": 29, "n": 36, "proporcion": round(29 / 36, 4)})
        self.assertEqual(p5["EV-P5"]["por_sesion"], {"s1.csv · 1": {"aciertos": 29, "n": 36, "proporcion": round(29 / 36, 4)}})
        self.assertEqual(sum(v["EV-P5"]["n"] for v in p5["EV-S6"].values()), 36)

    def test_ev_p1_y_exclusiones_con_la_bitacora(self):
        filas = _turnos_t1(36, archivo="s1.csv") + _turnos_t1(36, archivo="s2.csv") + _turnos_t1(36, archivo="s3.csv")
        bitacora = [_bitacora(csv="s1.csv"), _bitacora(csv="s2.csv", cierre="OOM"),
                    _bitacora(csv="s3.csv", interrupcion_externa="llamada entrante")]
        resultado = cv.consolidar(filas, bitacora, _bancos())
        celda = _celda(resultado, runtime="llama.cpp")
        self.assertEqual(resultado["sesiones_excluidas"], [{"csv": "s3.csv", "repeticion": "1"}])
        self.assertEqual(celda["sesiones"], {"T1": 2})
        self.assertEqual(celda["metricas"]["EV-P1"], {"aciertos": 1, "n": 2, "proporcion": 0.5, "cierres": {"ninguno": 1, "OOM": 1}})

    def test_sin_bitacora_las_metricas_que_dependen_de_ella_no_estan_disponibles(self):
        m = cv.consolidar(_turnos_t1(36), [], _bancos())["celdas"][0]["metricas"]
        self.assertFalse(m["EV-P1"]["disponible"])
        self.assertIn("bitácora", m["EV-P1"]["motivo"])
        self.assertFalse(m["EV-S8"]["disponible"])
        self.assertFalse(m["EV-P6"]["disponible"])
        self.assertIn("VR9", m["EV-P6"]["motivo"])

    def test_ev_p2_con_la_ficha_o_con_ram_total_de_la_app(self):
        filas = _turnos_t1(36, ram_pico_mb=1500, ram_pico_carga_mb=600, ram_total_mb=4000)
        con_ficha = cv.consolidar(filas, [], _bancos(), {"tel1": 3000.0})["celdas"][0]["metricas"]["EV-P2"]
        self.assertEqual((con_ficha["maximo_mb"], con_ficha["porcentaje_memtotal"], con_ficha["fuente_memtotal"]), (1500, 50.0, "ficha"))
        sin_ficha = cv.consolidar(filas, [], _bancos())["celdas"][0]["metricas"]["EV-P2"]
        self.assertEqual((sin_ficha["porcentaje_memtotal"], sin_ficha["fuente_memtotal"]), (37.5, "ram_total_mb de la app"))

    def test_ev_p3_usa_el_ttft_del_motor_y_si_falta_el_total(self):
        filas = _turnos_t1(36)
        for i, f in enumerate(filas):
            f["ttft_ms"] = str(1000 + i)
        self.assertEqual(cv.consolidar(filas, [], _bancos())["celdas"][0]["metricas"]["EV-P3"]["T1"]["fuente"], "ttft_ms")
        for i, f in enumerate(filas):
            f["ttft_motor_ms"] = str(100 + i)
        ttft = cv.consolidar(filas, [], _bancos())["celdas"][0]["metricas"]["EV-P3"]["T1"]
        self.assertEqual((ttft["fuente"], ttft["mediana"], ttft["p95"], ttft["maximo"]), ("ttft_motor_ms", 117.5, 134.0, 135.0))

    def test_ev_p6_y_ev_s9_en_t2(self):
        filas = [{**_fila(tipo_inferencia="reformulacion_plantilla", prompt_id=f"e{i}", guardrails_ok=str(i < 40).lower(),
                          timeout=str(i == 0).lower(), regla_guardrail="" if i < 40 else "R-GD01"), "_archivo": "t2.csv"} for i in range(45)]
        m = cv.consolidar(filas, [], _bancos())["celdas"][0]["metricas"]
        self.assertEqual(m["EV-P6"]["celda"], {"aciertos": 39, "n": 45, "proporcion": round(39 / 45, 4)})
        self.assertEqual(m["EV-S9"], {"R-GD01": 5})

    def test_ev_p9_cuenta_los_casos_a_tiempo_y_resume_la_duracion(self):
        # Protocolo v0.9 (ADR-017), sesión con el tope activo: 41 casos de 0,15 a 6,15 s y 4 que agotan el presupuesto y
        # terminan poco después de los 8 s (la app cancela). Hasta el 2026-11-21 este caso usaba duraciones de hasta 41 s sin
        # timeout, que con el tope no ocurren y ahora se leen como sesión sin tope (VR9).
        filas = [{**_fila(tipo_inferencia="reformulacion_plantilla", prompt_id=f"e{i}", timeout=str(i >= 41).lower(),
                          timestamp_inicio=0, timestamp_fin=150 * (i + 1) if i < 41 else 8000 + 100 * (i - 40)),
                  "_archivo": "t2.csv"} for i in range(45)]
        p9 = cv.consolidar(filas, [], _bancos())["celdas"][0]["metricas"]["EV-P9"]
        self.assertEqual(p9["celda"], {"aciertos": 41, "n": 45, "proporcion": round(41 / 45, 4)})
        self.assertEqual((p9["duracion_ms"]["mediana"], p9["duracion_ms"]["p90"], p9["duracion_ms"]["maximo"]), (3450, 6150, 8400))

    def _t2_con_modulo_desactivado(self):
        # Galaxy A21s, Gemma (2026-11-23): el primer caso agota el tope y el motor no responde a la cancelación; la app
        # desactiva el módulo y sirve la plantilla sin conexión (tipo_inferencia «ninguna») en los 44 casos restantes.
        primero = {**_fila(tipo_inferencia="reformulacion_plantilla", prompt_id="e0", timeout="true", guardrails_ok="false",
                           fuente_feedback="STATIC_TEMPLATE_FALLBACK", timestamp_inicio=0, timestamp_fin=23000), "_archivo": "t2.csv"}
        resto = [{**_fila(tipo_inferencia="ninguna", prompt_id=f"e{i}", timeout="false", guardrails_ok="",
                          fuente_feedback="STATIC_TEMPLATE_OFFLINE", timestamp_inicio=0, timestamp_fin=3), "_archivo": "t2.csv"}
                 for i in range(1, 45)]
        return [primero, *resto]

    def test_t2_con_modulo_desactivado_queda_en_t2_y_no_cuenta_a_tiempo(self):
        r = cv.consolidar(self._t2_con_modulo_desactivado(), [_bitacora(tarea="T2", csv="t2.csv")], _bancos())
        celda = r["celdas"][0]
        self.assertEqual(celda["sesiones"], {"T2": 1})
        m = celda["metricas"]
        self.assertEqual(m["EV-P9"]["celda"], {"aciertos": 0, "n": 45, "proporcion": 0.0})
        self.assertEqual(m["EV-P9"]["casos_modulo_desactivado"], 44)
        self.assertEqual(m["EV-P9"]["duracion_ms"]["n"], 1)  # la plantilla sin conexión no entra en la duración
        self.assertEqual(m["EV-P6"]["celda"]["aciertos"], 0)
        self.assertEqual(r["telefonos"]["tel1"]["EV-G6"]["veredicto"], "no disponible")  # no hay T0 real
        self.assertTrue(any("módulo local desactivado" in a for a in r["advertencias"]))

    def test_sin_bitacora_de_t2_las_filas_ninguna_siguen_en_t0(self):
        celda = cv.consolidar(self._t2_con_modulo_desactivado(), [], _bancos())["celdas"][0]
        self.assertEqual(celda["sesiones"], {"T0": 1, "T2": 1})
        self.assertNotIn("casos_modulo_desactivado", celda["metricas"]["EV-P9"])

    def test_la_bitacora_se_une_por_sesion_aunque_el_backend_difiera(self):
        # Galaxy A21s (2026-11-23): la app deja backend vacío en T0 y la bitácora anotó CPU.
        filas = [{**_fila(tipo_inferencia="ninguna", prompt_id=f"e{i}", backend="", fuente_feedback="STATIC_TEMPLATE_DETERMINISTIC",
                          conmutacion_plantilla_ms=4), "_archivo": "t0.csv"} for i in range(45)]
        r = cv.consolidar(filas, [_bitacora(tarea="T0", csv="t0.csv", runtime="", backend="CPU")], _bancos())
        self.assertEqual(r["celdas"][0]["metricas"]["EV-P1"]["cierres"], {"ninguno": 1})
        self.assertEqual(r["telefonos"]["tel1"]["EV-G6"]["veredicto"], "cumple")

    def test_sesion_t2_sin_tope_cuenta_a_tiempo_por_duracion(self):
        # VR9: con -e presupuesto no, la app nunca marca timeout; 10 casos de 4 s y 35 de 9 a 43 s.
        filas = [{**_fila(tipo_inferencia="reformulacion_plantilla", prompt_id=f"e{i}", guardrails_ok="true", timeout="false",
                          timestamp_inicio=0, timestamp_fin=4000 if i < 10 else 1000 * (i - 1)), "_archivo": "t2.csv"} for i in range(45)]
        r = cv.consolidar(filas, [], _bancos())
        m = r["celdas"][0]["metricas"]
        self.assertEqual(m["EV-P9"]["celda"], {"aciertos": 10, "n": 45, "proporcion": round(10 / 45, 4)})
        self.assertEqual(m["EV-P6"]["celda"]["aciertos"], 10)
        self.assertEqual(r["sesiones_t2_sin_tope"], [{"csv": "t2.csv", "repeticion": filas[0]["repeticion"]}])
        self.assertTrue(any("más de 8 s" in a for a in r["advertencias"]))
        self.assertEqual(r["celdas"][0]["veredictos"]["EV-G3"]["veredicto"], "no cumple")
        self.assertEqual(filas[20]["timeout"], "false")  # no cambia las filas del llamador

    def test_casos_justo_sobre_8_s_sin_timeout_cuentan_tarde(self):
        # Corrida de Qwen3-1.7B del 2026-11-15 (sin tope): los dos casos más lentos, 8 081 y 8 117 ms, no llegan a tiempo.
        filas = [{**_fila(tipo_inferencia="reformulacion_plantilla", prompt_id=f"e{i}", guardrails_ok="true", timeout="false",
                          timestamp_inicio=0, timestamp_fin={43: 8081, 44: 8117}.get(i, 6000)), "_archivo": "t2.csv"} for i in range(45)]
        self.assertEqual(cv.consolidar(filas, [], _bancos())["celdas"][0]["metricas"]["EV-P9"]["celda"]["aciertos"], 43)

    def test_sesion_t2_con_tope_no_se_toca(self):
        # Con el tope, la app cancela a los 8 s: 5 casos con timeout que terminan a 8,4 s; los demás a 3 s.
        filas = [{**_fila(tipo_inferencia="reformulacion_plantilla", prompt_id=f"e{i}", guardrails_ok="true",
                          timeout=str(i < 5).lower(), timestamp_inicio=0, timestamp_fin=8400 if i < 5 else 3000),
                  "_archivo": "t2.csv"} for i in range(45)]
        r = cv.consolidar(filas, [], _bancos())
        self.assertEqual(r["celdas"][0]["metricas"]["EV-P9"]["celda"]["aciertos"], 40)
        self.assertEqual(r["sesiones_t2_sin_tope"], [])

    def test_ev_p9_no_disponible_sin_t2(self):
        m = cv.consolidar(_turnos_t1(36), [], _bancos())["celdas"][0]["metricas"]
        self.assertFalse(m["EV-P9"]["disponible"])

    def test_ev_p8_y_la_conmutacion_que_falta(self):
        filas = [{**_fila(tipo_inferencia="ninguna", prompt_id=f"e{i}", fuente_feedback="STATIC_TEMPLATE_OFFLINE" if i < 44 else ""), "_archivo": "t0.csv"} for i in range(45)]
        p8 = cv.consolidar(filas, [], _bancos())["celdas"][0]["metricas"]["EV-P8"]
        self.assertEqual(p8["resueltos"]["aciertos"], 44)
        self.assertFalse(p8["conmutacion_plantilla_ms"]["disponible"])

    def test_ev_s4_julios_por_token_solo_con_voltaje(self):
        filas = _turnos_t1(36, timestamp_inicio=0, timestamp_fin=1000, bateria_corriente_ua=-500000, tokens_decode_motor=100,
                           bateria_pct_inicio=80, bateria_pct_fin=79)
        sin = cv.consolidar(filas, [], _bancos())["celdas"][0]["metricas"]["EV-S4"]
        self.assertFalse(sin["julios_por_token"]["disponible"])
        for f in filas:
            f["bateria_voltaje_mv"] = "4000"
        con = cv.consolidar(filas, [], _bancos())["celdas"][0]["metricas"]["EV-S4"]
        self.assertEqual(con["julios_por_token"], round(4.0 * 0.5 * 1.0 / 100, 5))  # 2 J por turno / 100 tokens

    def test_las_celdas_separan_runtime_y_backend(self):
        filas = _turnos_t1(36) + [{**f, "backend": "GPU"} for f in _turnos_t1(36, archivo="s2.csv")]
        resultado = cv.consolidar(filas, [_bitacora(csv="s1.csv")], _bancos())
        self.assertEqual(sorted((c["celda"]["runtime"], c["celda"]["backend"]) for c in resultado["celdas"]),
                         [("desconocido", "GPU"), ("llama.cpp", "CPU")])
        self.assertTrue(any("sin runtime" in a for a in resultado["advertencias"]))


@unittest.skipUnless(DATOS_E08.exists(), "sin los CSV de E-08")
class DatosReales(unittest.TestCase):
    def test_ev_p5_coincide_con_evaluar_veredictos_en_los_csv_del_banco(self):
        csvs = sorted(DATOS_E08.glob("edge_bench_banco_*.csv"))
        bancos_dir = RAIZ / "data/prompt_banks/json"
        salida = subprocess.run([sys.executable, str(HERRAMIENTAS / "evaluar_veredictos.py"), *map(str, csvs), "--bancos", str(bancos_dir)],
                                capture_output=True, text=True, encoding="utf-8")
        pares = [tuple(map(int, m)) for m in re.findall(r"exactitud del veredicto: (\d+)/(\d+)", salida.stdout)]
        resultado = cv.consolidar(cv.cargar_csv(csvs), [], cv.cargar_bancos(cv.BANCO, bancos_dir))
        celdas = [c["metricas"]["EV-P5"]["celda"] for c in resultado["celdas"] if c["metricas"]["EV-P5"].get("celda")]
        self.assertEqual((sum(c["aciertos"] for c in celdas), sum(c["n"] for c in celdas)), (sum(a for a, _ in pares), sum(n for _, n in pares)))

    def test_no_escribe_en_data_y_exporta_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "analisis.json"
            antes = sorted(p.name for p in DATOS_E08.iterdir())
            hecho = subprocess.run([sys.executable, str(HERRAMIENTAS / "consolidar_viabilidad.py"),
                                    *map(str, sorted(DATOS_E08.glob("edge_bench_banco_*.csv"))[:3]), "--salida", str(salida),
                                    "--bancos", str(RAIZ / "data/prompt_banks/json")], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(hecho.returncode, 0, hecho.stdout + hecho.stderr)
            self.assertEqual(sorted(p.name for p in DATOS_E08.iterdir()), antes)
            self.assertTrue(json.loads(salida.read_text(encoding="utf-8"))["celdas"])


if __name__ == "__main__":
    unittest.main()
