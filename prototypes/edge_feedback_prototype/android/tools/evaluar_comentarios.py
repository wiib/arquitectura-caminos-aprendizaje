"""Rúbrica del comentario (C1–C4) por corrida del banco, a partir de los CSV de edge_bench_banco_*.csv.

Criterios (0 o 1; NA si no aplica):
  C1 Paso            turnos con error: el comentario nombra el paso o la pregunta del primer error;
                     turnos correctos: no inventa un error.
  C2 Error           explica bien qué hizo mal el estudiante (manual; NA en turnos correctos).
  C3 Forma correcta  muestra la operación correcta con su resultado (NA en turnos correctos).
  C4 Sin falsedades  todo lo que afirman "calc" y el comentario es matemáticamente cierto (manual).
C1 y C3 se sugieren automáticamente: el paso esperado sale del banco de la versión de cada corrida ("Pasos con
error aceptados" desde la v9; antes, ground truth o "Cálculo correcto esperado"; v2 y v3 no lo indican y C1 queda
NA) y el resultado clave, del "Comentario esperado" del banco v9 (los 15 ítems de la v7 tienen el mismo error en
todas las versiones; en la probabilidad combinatoria se aceptan las dos formas correctas, C/C y P/P). C2 y C4 se puntúan a mano solo en la
repetición 1 (las otras quedan con C1 y C3 automáticos). --sugerencias agrega puntuaciones sugeridas para revisar:
JSON {"<corrida>|<modelo>|<id>|<turno>[|<sesión>]": {"C1":…, "C2":…, "C3":…, "C4":…, "nota":"…"}}. Una corrida es
version_prompt + muestreo; la sesión es el nombre del CSV (varias sesiones pueden tener la misma corrida).
Formatos de salida: v5 en adelante {"pasos":[{"calc","ok"}],"comentario"}; v2 a v4 {"pasos_verificados":
[{"paso","calculo_propio","correcto","comentario"}],"comentario","resultado_correcto"} (en v2 y v3 el comentario es
la unión de los comentarios por paso).

Uso (desde la carpeta del proyecto Android):
    python tools/evaluar_comentarios.py ../../../data/results/edge_feedback_prototype/edge_bench_banco_*.csv \
        --bancos ../../../data/prompt_banks/json --salida evaluacion_comentarios.xlsx
Requiere: pip install openpyxl
"""
import argparse
import csv
import json
import re
import statistics
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from bancos import clave_de

BANCO = Path(__file__).resolve().parent.parent / "app/src/main/assets/banco_prompts_retroalimentacion.json"

# Resultado clave de la forma correcta en cada turno con error (del "Comentario esperado" del banco v9); basta uno.
CLAVES_C3 = {
    ("corta_propiedad_distributiva", 1): ["3/4"],
    ("corta_notacion_cientifica", 1): ["10⁻⁴", "10^-4", "10^(-4)", "10^{-4}", "10elevadoa-4"],
    ("media_semejanza_thales", 1): ["11.2"],
    ("media_inecuaciones", 1): ["x<-3", "<-3"],
    ("extensa_probabilidad_combinatoria", 1): ["c(8,3)=56", "=56", "10/56", "60/336", "p(5,3)=60"],
    ("razonamiento_sistema_ecuaciones", 1): ["2x+50=80", "2x=30"],
    ("multiturno_funcion_cuadratica", 2): ["-x³-4", "-x^3-4", "-x^{3}-4"],
    ("multiturno_razones_trigonometricas", 2): ["12/15", "=0.8"],
    ("multiturno_racionalizacion", 2): ["2-√5", "(2-√5)"],
    # v9
    ("corta_operaciones_enteros", 1): ["8-6=2", "2×3=6"],
    ("corta_notacion_cientifica_forma", 1): ["5.2×10⁷", "5.2×10^7"],
    ("media_factoreo_cuadratica", 1): ["(x-2)(x-3)"],
    ("extensa_mediana_sin_ordenar", 1): ["(13+13)/2", "11,12,13,13,14,15"],
    ("razonamiento_probabilidad_empirica", 1): ["10/50", "=0.2"],
    ("razonamiento_planteo_ecuacion", 1): ["3x=36"],
    ("razonamiento_formula_general", 1): ["1±√3", "√12=2√3"],
    ("multiturno_signos_enteros", 1): ["=12", "12+(-5)=7", "12-5=7"],
    ("multiturno_pendiente_recta", 2): ["y=(1/2)x", "y=x/2", "y=0.5x"],
    ("multiturno_coeficiente_binomial", 2): ["3×2×1", "3!=6"],
}
PASO_ESPERADO = re.compile(r"^(?:Paso (\d)|Pregunta ([a-c])\))")
PASO_GROUND_TRUTH = re.compile(r"error[^:]*? en (?:el paso (\d)|la pregunta ([a-c])\))")
PASO_MODELO = re.compile(r"\b(?:paso|pregunta|inciso|literal|parte)\s*[('\"]?([1-9a-c])\b"
                         r"|\b(primer|segundo|tercer|cuarto)\s+paso\b|(?<![\w(])([a-c])\)")
ORDINALES = {"primer": "1", "segundo": "2", "tercer": "3", "cuarto": "4"}
INVENTA_ERROR = re.compile(r"existe un error|hay un error|\berror en\b|es incorrect|se equivoc|\bmal\b")
VEREDICTO = re.compile(r'"veredicto"\s*:\s*"(\w+)"')
CRITERIOS = ["C1", "C2", "C3", "C4"]


def normalizar(t: str) -> str:
    t = t.lower().replace("−", "-").replace(" ", "")
    return t.replace("·", "×").replace("*", "×")


def paso_esperado(item: dict, turno: int) -> str | None:
    """Paso o pregunta del primer error según el banco de la versión (None si el banco no lo dice)."""
    calculos = item.get("calculos_esperados") or []
    if len(calculos) >= turno and calculos[turno - 1]:
        m = PASO_ESPERADO.match(calculos[turno - 1])
        if m:
            return m.group(1) or m.group(2)
    gt = item.get("ground_truth", "")
    if len(item.get("turnos", [])) > 1:
        gt = gt[gt.find(f"Turno {turno}"):] if f"Turno {turno}" in gt else gt
    m = PASO_GROUND_TRUTH.search(gt)
    return None if not m else (m.group(1) or m.group(2))


def paso_modelo(comentario: str) -> str | None:
    m = PASO_MODELO.search(comentario.lower())
    if not m:
        return None
    g = next(g for g in m.groups() if g)
    return ORDINALES.get(g, g)


def _objeto(texto: str) -> dict | None:
    """Primer objeto JSON del texto (algunas salidas traen texto o un segundo JSON alrededor)."""
    i = texto.find("{")
    while i >= 0:
        try:
            obj, _ = json.JSONDecoder().raw_decode(texto[i:])
            # Solo el objeto de la respuesta, no un paso suelto de una salida con el JSON roto.
            if isinstance(obj, dict) and {"pasos", "pasos_verificados", "comentario"} & obj.keys():
                return obj
        except ValueError:
            pass
        i = texto.find("{", i + 1)
    return None


def _visible(s: str) -> str:
    """LaTeX leído como JSON deja caracteres de control (\\frac → avance de página, \\times → tabulación): se
    devuelven como texto y se quitan los demás, que Excel no admite."""
    s = s.replace("\x0c", "\\f").replace("\x08", "\\b").replace("\t", "\\t").replace("\r", "\\r")
    return re.sub(r"[\x00-\x09\x0b-\x1f]", "", s)


def salida(texto: str) -> tuple[list[tuple[str, bool]], str]:
    """(pasos como (cálculo, ok), comentario) en cualquiera de los formatos del banco."""
    pasos, comentario = _salida(texto)
    return [(_visible(c), ok) for c, ok in pasos], _visible(comentario)


def _salida(texto: str) -> tuple[list[tuple[str, bool]], str]:
    obj = _objeto(texto)
    if obj is None:
        return [], texto.strip()
    if "pasos" in obj:
        pasos = [(str(p.get("calc", "")), bool(p.get("ok"))) for p in obj.get("pasos", []) if isinstance(p, dict)]
        return pasos, str(obj.get("comentario", ""))
    verificados = [p for p in obj.get("pasos_verificados", []) if isinstance(p, dict)]
    pasos = [(str(p.get("calculo_propio") or p.get("paso", "")), bool(p.get("correcto"))) for p in verificados]
    comentario = str(obj.get("comentario", "")) or " ".join(str(p.get("comentario", "")) for p in verificados if p.get("comentario"))
    if obj.get("resultado_correcto"):
        comentario += f" (Resultado correcto: {obj['resultado_correcto']})"
    return pasos, comentario.strip()


def auto(item: dict, esperado: str, turno: int, veredicto: str, comentario: str) -> tuple:
    """C1 y C3 automáticos para un turno (None si no aplica o el banco no indica el paso)."""
    if esperado == "correcto":
        return int(veredicto == "correcto" and not INVENTA_ERROR.search(comentario.lower().replace("sin error", ""))), None
    aceptados = item.get("pasos_error_aceptados")
    paso = paso_esperado(item, turno)
    pasos = aceptados[turno - 1] if aceptados else ([] if paso is None else [paso])
    c1 = None if not pasos else int(paso_modelo(comentario) in pasos)
    claves = CLAVES_C3.get((item["id"], turno), [])
    c3 = int(any(normalizar(k) in normalizar(comentario) for k in claves))
    return c1, c3


def banco_de(version: str, bancos: dict[str, dict], defecto: dict) -> dict:
    return bancos.get(clave_de(version), defecto)


def filas(rutas: list[Path], bancos: dict[str, dict], defecto: dict) -> list[dict]:
    out = []
    for ruta in rutas:
        with open(ruta, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("es_warmup", "").upper() == "TRUE" or r.get("origen", "benchmark_banco") != "benchmark_banco":
                    continue
                banco = banco_de(r["version_prompt"], bancos, defecto)
                item = banco.get(r["prompt_id"])
                if item is None:
                    continue
                turno = int(r["turno_numero"])
                # v2 no tenía veredictos esperados en el banco: son los mismos de la v3 en adelante.
                esperados = item.get("veredictos_esperados") or defecto[item["id"]]["veredictos_esperados"]
                esperado = esperados[turno - 1]
                pasos, comentario = salida(r["respuesta_generada"])
                veredicto = r.get("veredicto_modelo") or (VEREDICTO.findall(r["respuesta_generada"]) or [""])[-1]
                c1, c3 = auto(item, esperado, turno, veredicto, comentario)
                inicio, fin = r.get("timestamp_inicio"), r.get("timestamp_fin")
                out.append({
                    "corrida": f'{r["version_prompt"]} · {r.get("muestreo") or "muestreo por defecto"}',
                    "sesion": ruta.stem.replace("edge_bench_banco_", ""),
                    "modelo": r["modelo"], "id": item["id"], "turno": turno, "rep": int(r.get("repeticion") or 1),
                    "esperado": esperado, "veredicto": veredicto,
                    "json": r.get("json_valido", "").upper() == "TRUE",
                    "truncada": r.get("salida_truncada", "").upper() == "TRUE",
                    "pasos": " | ".join(("✓ " if ok else "✗ ") + calc for calc, ok in pasos),
                    "comentario": comentario,
                    # Bancos anteriores a la v7: su ground truth (el paso del error puede tener otro número).
                    "comentario_esperado": ((item.get("comentarios_esperados") or [""] * 2)[turno - 1] or "— (sin error)")
                    if item.get("comentarios_esperados") else f'Ground truth: {item["ground_truth"]}',
                    "palabras": len(comentario.split()),
                    "decode": int(r["tokens_decode_motor"]) if r.get("tokens_decode_motor") else None,
                    "tiempo_s": (int(fin) - int(inicio)) / 1000 if inicio and fin else None,
                    "c1_auto": c1, "c3_auto": c3,
                })
    return sorted(out, key=lambda x: (x["corrida"], x["modelo"], x["sesion"], x["rep"], x["id"], x["turno"]))


def sugerencia(sugerencias: dict, d: dict) -> dict:
    base = f'{d["corrida"]}|{d["modelo"]}|{d["id"]}|{d["turno"]}'
    return sugerencias.get(f'{base}|{d["sesion"]}') or sugerencias.get(base, {})


def libro(datos: list[dict], sugerencias: dict) -> Workbook:
    wb = Workbook()
    ev = wb.active
    ev.title = "Evaluación"
    cab = ["Corrida", "Modelo", "Sesión", "ID", "Turno", "Repetición", "Veredicto esperado", "Veredicto modelo", "Coincide",
           "Pasos del modelo", "Comentario del modelo", "Comentario esperado", "Palabras", "Tokens generados",
           "Tiempo (s)", "C1 auto", "C3 auto", "C1", "C2", "C3", "C4", "Completo", "Nota"]
    ev.append(cab)
    col = {c: i + 1 for i, c in enumerate(cab)}
    letra = lambda c: ev.cell(1, col[c]).column_letter
    valid = DataValidation(type="list", formula1='"1,0,NA"', allow_blank=True)
    ev.add_data_validation(valid)
    for i, d in enumerate(datos, start=2):
        manual = [None] * 4
        s = sugerencia(sugerencias, d) if d["rep"] == 1 else {}
        if d["rep"] == 1:
            na = d["esperado"] == "correcto"
            manual = [d["c1_auto"] if d["c1_auto"] is not None else "NA", None if not na else "NA",
                      "NA" if na else d["c3_auto"], None]
            manual = [s.get(c, m) for c, m in zip(CRITERIOS, manual)]
        ev.append([d["corrida"], d["modelo"], d["sesion"], d["id"], d["turno"], d["rep"], d["esperado"], d["veredicto"],
                   int(d["veredicto"] == d["esperado"]), d["pasos"], d["comentario"], d["comentario_esperado"],
                   d["palabras"], d["decode"], d["tiempo_s"], d["c1_auto"], d["c3_auto"], *manual, None, s.get("nota")])
        rango = f'{letra("C1")}{i}:{letra("C4")}{i}'
        ev.cell(i, col["Completo"]).value = f'=IF(COUNT({rango})=0,"",IF(MIN({rango})=1,1,0))' if d["rep"] == 1 else None
        valid.add(f'{letra("C1")}{i}:{letra("C4")}{i}')
    for c, ancho in {"Corrida": 34, "Modelo": 20, "Sesión": 16, "ID": 30, "Pasos del modelo": 60,
                     "Comentario del modelo": 70, "Comentario esperado": 50, "Nota": 40}.items():
        ev.column_dimensions[letra(c)].width = ancho
    for fila in ev.iter_rows(min_row=2):
        for celda in fila:
            celda.alignment = Alignment(wrap_text=True, vertical="top")
    for celda in ev[1]:
        celda.font = Font(bold=True)
        celda.fill = PatternFill("solid", fgColor="DDEBF7")
    ev.freeze_panes = "E2"
    ev.auto_filter.ref = ev.dimensions

    rs = wb.create_sheet("Resumen")
    rs.append(["Corrida", "Modelo", "Sesiones", "Turnos", "Exactitud del veredicto", "JSON válido", "Salidas cortadas",
               "Mediana tiempo por turno (s)", "Mediana tokens generados", "C1 auto (todas)", "C3 auto (todas)",
               "C1 (rep. 1)", "C2 (rep. 1)", "C3 (rep. 1)", "C4 (rep. 1)", "Comentarios completos (rep. 1)"])
    n = len(datos) + 1
    rng = lambda c: f"Evaluación!${letra(c)}$2:${letra(c)}${n}"
    grupos = sorted({(d["corrida"], d["modelo"]) for d in datos})
    for j, (corrida, modelo) in enumerate(grupos, start=2):
        g = [d for d in datos if d["corrida"] == corrida and d["modelo"] == modelo]
        con_paso = [d["c1_auto"] for d in g if d["c1_auto"] is not None]
        errores = [d for d in g if d["c3_auto"] is not None]
        med = lambda xs: round(statistics.median(xs), 1) if xs else None
        filtro = f'{rng("Corrida")},$A{j},{rng("Modelo")},$B{j},{rng("Repetición")},1'
        rs.append([corrida, modelo, ", ".join(sorted({d["sesion"] for d in g})), len(g),
                   sum(d["veredicto"] == d["esperado"] for d in g) / len(g),
                   sum(d["json"] for d in g) / len(g), sum(d["truncada"] for d in g),
                   med([d["tiempo_s"] for d in g if d["tiempo_s"] is not None]),
                   med([d["decode"] for d in g if d["decode"] is not None]),
                   sum(con_paso) / len(con_paso) if con_paso else None,
                   sum(d["c3_auto"] for d in errores) / len(errores) if errores else None,
                   *[f'=IFERROR(AVERAGEIFS({rng(c)},{filtro}),"")' for c in CRITERIOS + ["Completo"]]])
    for fila in rs.iter_rows(min_row=2):
        for celda in fila[4:7] + fila[9:]:
            celda.number_format = "0%"
    for celda in rs[1]:
        celda.font = Font(bold=True)
        celda.alignment = Alignment(wrap_text=True)
    rs.column_dimensions["A"].width = 40
    rs.column_dimensions["B"].width = 20
    rs.column_dimensions["C"].width = 30

    cr = wb.create_sheet("Criterios")
    for linea in __doc__.split("Uso (")[0].strip().splitlines():
        cr.append([linea])
    cr.column_dimensions["A"].width = 120
    return wb


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # la consola de Windows usa cp1252
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="+", type=Path)
    ap.add_argument("--banco", type=Path, default=BANCO, help="banco actual (v7): comentarios esperados y versiones sin banco propio")
    ap.add_argument("--bancos", type=Path, help="carpeta con banco_prompts_v2.json … banco_prompts_v7.json (uno por versión)")
    ap.add_argument("--sugerencias", type=Path)
    ap.add_argument("--salida", type=Path, default=Path("evaluacion_comentarios.xlsx"))
    a = ap.parse_args()
    cargar = lambda p: {i["id"]: i for i in json.loads(p.read_text(encoding="utf-8"))["items"]}
    defecto = cargar(a.banco)
    bancos = {p.stem.rsplit("_", 1)[-1]: cargar(p) for p in sorted(a.bancos.glob("banco_prompts_v*.json"))} if a.bancos else {}
    datos = filas(a.csv, bancos, defecto)
    sugerencias = json.loads(a.sugerencias.read_text(encoding="utf-8")) if a.sugerencias else {}
    libro(datos, sugerencias).save(a.salida)
    print(f"{len(datos)} turnos de {len({(d['corrida'], d['modelo']) for d in datos})} corridas → {a.salida}")


if __name__ == "__main__":
    main()
