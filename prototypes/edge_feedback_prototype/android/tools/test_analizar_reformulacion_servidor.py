"""Pruebas de analizar_reformulacion_servidor.py con CSV sintéticos (sin llamadas a modelos)."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import analizar_reformulacion_servidor as a  # noqa: E402

CABECERA = ("fecha_utc,semilla_sesion,posicion,ejercicio_id,opcion_id,respuesta_estudiante_correcta,intento,tono,categoria,"
            "plantilla_id,plantilla_ms,fuente_local,cota_ms,resultado,aceptada_en_8s,http,nivel,fuente_feedback,"
            "latencia_servidor_ms,llamada_ms,latencia_total_ms,modelo,tokens_entrada,tokens_salida,costo_usd,palabras,detalle,"
            "texto,plantilla_interpolada").split(",")


def _fila(pos, resultado="OK", total=2500, servidor=2000, http="200", detalle="", semilla="42"):
    ok = resultado == "OK"
    return {
        "fecha_utc": "2026-11-30T00:00:00Z", "semilla_sesion": semilla, "posicion": str(pos), "ejercicio_id": "e1",
        "opcion_id": "a", "respuesta_estudiante_correcta": "false", "intento": "1", "tono": "ENCOURAGING",
        "categoria": "HINT", "plantilla_id": "t1", "plantilla_ms": "3", "fuente_local": "STATIC_TEMPLATE_OFFLINE",
        "cota_ms": "70000", "resultado": resultado, "aceptada_en_8s": str(ok and total <= 8000).lower(),
        "http": http, "nivel": "CLOUD" if ok else "", "fuente_feedback": "CLOUD_FALLBACK" if ok else "",
        "latencia_servidor_ms": str(servidor) if ok else "", "llamada_ms": str(total - 3), "latencia_total_ms": str(total),
        "modelo": "openai:gpt-6-luna" if ok else "", "tokens_entrada": "170" if ok else "", "tokens_salida": "190" if ok else "",
        "costo_usd": "0.000110" if ok else "", "palabras": "24" if ok else "", "detalle": detalle, "texto": "x", "plantilla_interpolada": "y",
    }


def _csv(tmp_path, nombre, filas):
    ruta = tmp_path / nombre
    with ruta.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CABECERA)
        w.writeheader()
        w.writerows(filas)
    return ruta


def test_wilson_y_percentil():
    lo, hi = a.wilson(45, 45)
    assert hi == 1.0 and 0.92 < lo < 0.93
    assert a.wilson(0, 10)[0] == 0.0
    assert a.percentil([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 0.9) == 9
    assert a.mediana([1, 3, 2, 4]) == 2.5


def test_cuenta_aceptadas_en_8s_fallos_y_sensibilidad(tmp_path):
    s1 = _csv(tmp_path, "s42.csv", [
        _fila(1, total=9000, servidor=8500),
        _fila(2),
        _fila(3, resultado="FALLO", http="503", detalle="HTTP 503: x"),
        _fila(4, resultado="FALLO", http="", detalle="Guardrails del teléfono: R-GD02b cifras nuevas"),
    ])
    s2 = _csv(tmp_path, "s28617.csv", [_fila(1, semilla="28617"), _fila(2, semilla="28617", resultado="FALLO", http="",
                                                                      detalle="SocketTimeoutException: timeout")])
    r = a.analizar([s1, s2])
    s = r["sesiones"]["42"]
    assert s["RS-P1_aceptadas"]["k"] == 2 and s["RS-P2_aceptadas_en_8s"]["k"] == 1
    assert s["RS-S3_fallos"] == {"HTTP 503": 1, "Salvaguardas del teléfono: R-GD02b": 1}
    assert r["sesiones"]["28617"]["RS-S3_fallos"] == {"Red u otro: SocketTimeoutException": 1}
    assert r["total"]["casos"] == 6 and r["total"]["RS-P2_aceptadas_en_8s"]["k"] == 2
    assert r["sensibilidad_sin_primer_caso"]["casos"] == 4
    assert r["RS-P2_en_ambas_sesiones_alcanza_0_90"] is False
    assert "Total" in a.markdown(r)
