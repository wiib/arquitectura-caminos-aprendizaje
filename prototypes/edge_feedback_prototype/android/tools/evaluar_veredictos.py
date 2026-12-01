"""Compara el veredicto del modelo con el veredicto esperado del banco, por version_prompt.

Sirve para los CSV del prototipo (edge_bench_banco_*.csv) y de LLMBenchCollector (llmbench_*.csv): solo usa
columnas comunes (prompt_id, turno_numero, version_prompt, respuesta_generada, es_warmup). El veredicto se lee
del texto de la respuesta, aunque el JSON no sea válido (p. ej. por LaTeX), para separar calidad de formato.

Desde la v9 reporta además:
  - Localización del primer error: en los turnos con error, el primer elemento de "pasos" con ok=false debe estar
    entre los pasos aceptados del banco ("pasos_error_aceptados"; en bancos anteriores, el paso del "Cálculo
    correcto esperado"). Una salida sin "pasos" legibles cuenta como fallo.
  - Línea base textual sobre los mismos turnos: compara la respuesta final del estudiante con la respuesta correcta
    del turno, como texto (por pregunta en los ejercicios a), b)…). No usa el modelo; mide cuánto del banco resuelve
    ese atajo (FINDINGS-banco-v9-verificador.md §1.1).
  - Exactitud del modelo y de la línea base por tipo de caso, si el banco lo indica.
  - Con --verificador (CSV que exporta StepVerifierTest en app/build/verificador/): las líneas base numérica y
    numérica con forma y el verificador determinista de T1-H (ADR-013) sobre los mismos turnos, sin SLM.

Uso (desde la carpeta del proyecto Android):
    python tools/evaluar_veredictos.py ../../../data/results/edge_feedback_prototype/edge_bench_banco_*.csv [--detalle]
    python tools/evaluar_veredictos.py llmbench_*.csv --banco app/src/main/assets/banco_prompts_retroalimentacion.json
    python tools/evaluar_veredictos.py --linea-base   # solo la línea base textual sobre el banco, sin CSV
Usa el banco de la versión de los CSV (p. ej. --banco ../../../data/prompt_banks/json/banco_prompts_v7.json para
corridas v7): los números de paso cambiaron entre versiones.
Pruebas: python -m unittest discover -s tools -p "test_*.py"
"""
import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from bancos import cargar, cargar_carpeta, clave_de

BANCO = Path(__file__).resolve().parent.parent / "app/src/main/assets/banco_prompts_retroalimentacion.json"
VEREDICTO = re.compile(r'"veredicto"\s*:\s*"(\w+)"')
VALIDOS = {"correcto", "incorrecto", "parcialmente_correcto"}
# Topes de la gramática (calc, comentario) en caracteres: un campo que llega al tope quedó cortado.
TOPES = {"v5": (80, 180), "v6": (140, 300), "v7": (240, 500), "v9": (240, 500)}  # v9: misma gramática que la v7


def truncada(texto: str, version: str) -> bool:
    """Algún campo llegó al tope de la gramática de su versión (la frase quedó cortada a la mitad)."""
    tope = TOPES.get(version[:2])
    try:
        obj = json.loads(texto.strip())
    except ValueError:
        return False
    if tope is None or not isinstance(obj, dict):
        return False
    calcs = [p.get("calc", "") for p in obj.get("pasos", []) if isinstance(p, dict)]
    return any(len(c) >= tope[0] for c in calcs if isinstance(c, str)) or len(str(obj.get("comentario", ""))) >= tope[1]


def json_estricto(texto: str, version: str) -> bool:
    """Mismo criterio que VerdictParser del prototipo para cada versión del formato."""
    try:
        obj = json.loads(texto.strip())
    except ValueError:
        return False
    if not isinstance(obj, dict) or obj.get("veredicto") not in VALIDOS:
        return False
    if version.startswith(("v1", "v2", "v3", "v4")):
        # v2: pasos_verificados + veredicto; v3 y v4 exigen además resultado_correcto.
        return isinstance(obj.get("pasos_verificados"), list) and (
            version.startswith(("v1", "v2")) or isinstance(obj.get("resultado_correcto"), str))
    # v5: {"pasos":[{"calc":texto,"ok":booleano}],"comentario":texto,"veredicto":…}
    pasos = obj.get("pasos")
    return (isinstance(pasos, list) and len(pasos) > 0 and isinstance(obj.get("comentario"), str) and
            all(isinstance(p, dict) and isinstance(p.get("calc"), str) and isinstance(p.get("ok"), bool) for p in pasos))


# ---------------------------------------------------------------- localización del primer error
PASO_CALCULO = re.compile(r"^(?:Paso (\d)|Pregunta ([a-c])\))")


def pasos_aceptados(item: dict, turno: int) -> list[str]:
    """Pasos ("1"…) o preguntas ("a"…) donde se acepta el primer error; [] en los turnos correctos."""
    if item.get("pasos_error_aceptados"):
        return item["pasos_error_aceptados"][turno - 1]
    calculos = item.get("calculos_esperados") or []
    m = PASO_CALCULO.match(calculos[turno - 1]) if len(calculos) >= turno and calculos[turno - 1] else None
    return [m.group(1) or m.group(2)] if m else []


def primer_error_modelo(texto: str, preguntas: bool) -> str | None:
    """Paso o pregunta del primer ok=false de la salida; None si no marca errores o no hay "pasos" legibles."""
    i = texto.find("{")
    while i >= 0:
        try:
            obj, _ = json.JSONDecoder().raw_decode(texto[i:])
        except ValueError:
            i = texto.find("{", i + 1)
            continue
        pasos = obj.get("pasos") if isinstance(obj, dict) else None
        if isinstance(pasos, list):
            oks = [isinstance(p, dict) and p.get("ok") is True for p in pasos]
            if False not in oks:
                return None
            k = oks.index(False)
            return chr(ord("a") + k) if preguntas else str(k + 1)
        i = texto.find("{", i + 1)
    return None


# ---------------------------------------------------------------- línea base textual
ROTULO = re.compile(r";\s*(?=[a-c]\)\s)")
SEPARADOR = re.compile(r"[=≈:]")
ACLARACION = re.compile(r"\s+\([^()]*\)\s*$")  # "13 (aparece 2 veces)" → "13"


def _valor_final(texto: str) -> str:
    """Lo que queda tras el último =, ≈ o :, sin aclaraciones entre paréntesis, espacios, mayúsculas ni '$'."""
    valor = SEPARADOR.split(ACLARACION.sub("", texto.strip()))[-1]
    return ACLARACION.sub("", valor.strip()).lower().replace(" ", "").replace("$", "").replace("−", "-")


def _partes(turno: str) -> tuple[str, list[str]]:
    cuerpo = turno.split("\n", 1)[1] if turno.startswith("Contexto: ") else turno
    correcta = cuerpo.split("\nRespuesta correcta: ", 1)[1].split("\nDesarrollo del estudiante:\n", 1)[0]
    return correcta, cuerpo.split("Desarrollo del estudiante:\n", 1)[1].split("\n")


def linea_base_textual(turno: str, estructura: str) -> tuple[str, str | None]:
    """(veredicto, primer error) de comparar como texto la respuesta final del estudiante con la correcta."""
    correcta, lineas = _partes(turno)
    if estructura.startswith("preguntas"):
        esperadas = [re.sub(r"^[a-c]\)\s*", "", p) for p in ROTULO.split(correcta)]
        iguales = [_valor_final(re.sub(r"^[a-c]\)\s*", "", l)) == _valor_final(e) for l, e in zip(lineas, esperadas)]
        if len(esperadas) != len(lineas):
            iguales = [False] * len(lineas)
        veredicto = "correcto" if all(iguales) else "incorrecto" if not any(iguales) else "parcialmente_correcto"
        return veredicto, None if all(iguales) else chr(ord("a") + iguales.index(False))
    final = lineas[-1].removeprefix("Respuesta:").strip()
    if _valor_final(final) == _valor_final(correcta):
        return "correcto", None
    return "incorrecto", str(len(lineas))  # el atajo solo ve la línea "Respuesta", el último elemento de pasos


# ---------------------------------------------------------------- reporte
def turnos_del_banco(items: list[dict]) -> dict:
    """(id, turno) → datos del turno necesarios para evaluar."""
    out = {}
    for item in items:
        for t, v in enumerate(item.get("veredictos_esperados", []), start=1):
            estructura = (item.get("estructuras") or [""] * t)[t - 1]
            out[(item["id"], t)] = {
                "esperado": v, "estructura": estructura, "aceptados": pasos_aceptados(item, t),
                "tipo": (item.get("tipos_caso") or [""] * t)[t - 1],
                "base": linea_base_textual(item["turnos"][t - 1], estructura) if estructura else ("", None),
            }
    return out


SIN_SLM = {"base_numerica": "línea base numérica", "base_forma": "línea base con forma", "verificador": "verificador (T1-H)"}


def cargar_verificador(ruta: Path | None) -> dict:
    """(id, turno) → {"base_numerica": (veredicto, primer error), "base_forma": …, "verificador": …}."""
    if ruta is None:
        return {}
    with ruta.open(encoding="utf-8", newline="") as f:
        return {(r["prompt_id"], int(r["turno_numero"])): {k: (r[f"{k}_veredicto"], r[f"{k}_primer_error"] or None) for k in SIN_SLM}
                for r in csv.DictReader(f)}


def evaluar(filas: list[dict]) -> dict:
    """Totales de un grupo de filas (cada una con esperado, modelo, loc_modelo, aceptados, base, tipo)."""
    con_error = [f for f in filas if f["esperado"] != "correcto"]
    sin_slm = {}
    if filas and all(f.get("sin_slm") for f in filas):
        for k in SIN_SLM:
            sin_slm[k] = {
                "aciertos": sum(f["sin_slm"][k][0] == f["esperado"] for f in filas),
                "decididos": sum(bool(f["sin_slm"][k][0]) for f in filas),
                "localizados": sum(f["sin_slm"][k][1] in f["aceptados"] for f in con_error if f["aceptados"]),
            }
    tipos = defaultdict(lambda: [0, 0, 0])  # aciertos del modelo, aciertos de la línea base, turnos
    for f in filas:
        if f["tipo"]:
            tipos[f["tipo"]][0] += f["modelo"] == f["esperado"]
            tipos[f["tipo"]][1] += f["base"][0] == f["esperado"]
            tipos[f["tipo"]][2] += 1
    return {
        "n": len(filas), "aciertos": sum(f["modelo"] == f["esperado"] for f in filas),
        "con_error": len(con_error),
        "localizados": sum(f["loc_modelo"] in f["aceptados"] for f in con_error if f["aceptados"]),
        "con_paso": sum(bool(f["aceptados"]) for f in con_error),
        "base_aciertos": sum(f["base"][0] == f["esperado"] for f in filas),
        "base_localizados": sum(f["base"][1] in f["aceptados"] for f in con_error if f["aceptados"]),
        "tipos": dict(tipos),
        "sin_slm": sin_slm,
    }


def turno_de_fila(fila: dict, banco: dict, por_banco: dict, verificador: dict) -> dict | None:
    """Turno evaluable de una fila del CSV, o None para el warm-up, las filas de fallo y los ítems de otro banco.

    Lo usan este script y consolidar_viabilidad.py (VR6), para que la cuenta estricta de EV-P5 sea una sola.
    """
    clave = (fila["prompt_id"], int(fila["turno_numero"] or 0))
    del_banco = por_banco.get(clave_de(fila["version_prompt"]), banco)
    if fila["es_warmup"].lower() == "true" or clave not in del_banco:
        return None
    t = del_banco[clave]
    m = VEREDICTO.search(fila["respuesta_generada"])
    return {
        **t, "id": clave[0], "turno": clave[1], "sin_slm": verificador.get(clave),
        "modelo": m.group(1) if m else "",
        "loc_modelo": primer_error_modelo(fila["respuesta_generada"], t["estructura"].startswith("preguntas")),
        "json": json_estricto(fila["respuesta_generada"], fila["version_prompt"]),
        "cortada": truncada(fila["respuesta_generada"], fila["version_prompt"]),
    }


def _pct(a: int, n: int) -> str:
    return f"{a}/{n} = {a / n:.1%}" if n else "—"


def imprimir(r: dict, con_modelo: bool = True):
    if con_modelo:
        print(f"   localización del 1.er error: {_pct(r['localizados'], r['con_paso'])} (turnos con error)")
    print(f"   línea base textual:      veredicto {_pct(r['base_aciertos'], r['n'])}; "
          f"localización {_pct(r['base_localizados'], r['con_paso'])}")
    for k, s in r["sin_slm"].items():
        print(f"   {SIN_SLM[k] + ':':24} veredicto {_pct(s['aciertos'], r['n'])}; "
              f"localización {_pct(s['localizados'], r['con_paso'])}; decide {s['decididos']}/{r['n']}")
    if r["tipos"]:
        print("   por tipo de caso" + (" (modelo | línea base textual):" if con_modelo else " (línea base textual):"))
        for tipo, (m, b, n) in sorted(r["tipos"].items()):
            print(f"     {tipo:32} " + (f"{_pct(m, n):>14} | " if con_modelo else "") + _pct(b, n))


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # la consola de Windows usa cp1252
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="*", type=Path)
    ap.add_argument("--banco", type=Path, default=BANCO, help="asset JSON generado desde el Excel (v3 o posterior)")
    ap.add_argument("--bancos", type=Path, help="carpeta con banco_prompts_v*.json: cada versión con su banco "
                                                "(--banco para las que no tienen)")
    ap.add_argument("--detalle", action="store_true", help="imprime cada turno")
    ap.add_argument("--linea-base", action="store_true", help="solo las líneas base sobre todo el banco")
    ap.add_argument("--verificador", type=Path, help="CSV del verificador y las líneas base numéricas (StepVerifierTest)")
    args = ap.parse_args()
    verificador = cargar_verificador(args.verificador)

    banco = turnos_del_banco(cargar(args.banco))
    if not banco:
        raise SystemExit(f"{args.banco} no tiene veredictos_esperados: regenera el asset desde el Excel v3")
    por_banco = {k: turnos_del_banco(items) for k, items in cargar_carpeta(args.bancos).items()}
    if args.linea_base or not args.csv:
        filas = [{**t, "id": k[0], "turno": k[1], "modelo": "", "loc_modelo": None, "sin_slm": verificador.get(k)}
                 for k, t in banco.items()]
        print(f"\n== Líneas base sobre {args.banco.name}: {len(filas)} turnos")
        imprimir(evaluar(filas), con_modelo=False)
        return

    por_version = defaultdict(list)
    for ruta in args.csv:
        with ruta.open(encoding="utf-8-sig", newline="") as f:
            for fila in csv.DictReader(f):
                turno = turno_de_fila(fila, banco, por_banco, verificador)
                if turno is not None:
                    por_version[fila["version_prompt"]].append(turno)

    if not por_version:
        raise SystemExit("Ninguna fila del CSV coincide con los ítems del banco.")
    for version, filas in sorted(por_version.items()):
        n = len(filas)
        aciertos = sum(f["modelo"] == f["esperado"] for f in filas)
        print(f"\n== {version}: {n} turnos")
        print(f"   exactitud del veredicto: {aciertos}/{n} = {aciertos / n:.1%}")
        print(f"   JSON válido:             {sum(f['json'] for f in filas)}/{n} = {sum(f['json'] for f in filas) / n:.1%}")
        print(f"   salida cortada (tope):   {sum(f['cortada'] for f in filas)}/{n}")
        print(f"   parcialmente_correcto:   {sum(f['modelo'] == 'parcialmente_correcto' for f in filas)} emitidos, "
              f"{sum(f['esperado'] == 'parcialmente_correcto' for f in filas)} esperados")
        imprimir(evaluar(filas))
        if args.detalle:
            for f in filas:
                marca = "✓" if f["modelo"] == f["esperado"] else "✗"
                loc = "" if not f["aceptados"] else f"  1.er error={f['loc_modelo'] or '—'} (acepta {', '.join(f['aceptados'])})"
                print(f"   {marca} {f['id']} t{f['turno']}: esperado={f['esperado']} modelo={f['modelo'] or '(sin veredicto)'}"
                      f"{loc}{'' if f['json'] else '  [JSON inválido]'}")


if __name__ == "__main__":
    main()
