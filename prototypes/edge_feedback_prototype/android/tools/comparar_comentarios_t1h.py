"""EXPLORATORIO — indicadores mecánicos de los comentarios de T1-H, para comparar versiones (p. ej. motivo v1 y v2).

No reemplaza la rúbrica humana C1–C4 (evaluar_comentarios.py). Por cada fila T1-H_comentario calcula:
  - palabras del comentario (la instrucción pide 40 como máximo);
  - nombra_paso: el comentario menciona el paso o la pregunta del error («paso 2», «pregunta b», «(b)»);
  - eco: repite la última frase de la instrucción («usa solo los números…»);
  - numeros_ajenos: números del comentario que no aparecen en el turno que recibió el modelo (columna turno_enviado).
    Es un indicador aproximado de C4 (afirmaciones falsas): un número ajeno suele ser una cuenta inventada, pero
    también puede ser un resultado intermedio correcto que el modelo calculó.
Agrupa por version_prompt y lista los turnos donde las versiones difieren.

Uso: python tools/comparar_comentarios_t1h.py <csv> [<csv> ...] [--detalle]
"""
import csv
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

NUMERO = re.compile(r"(?<![\w.])-?\d+(?:[.,]\d+)?")
ECO = re.compile(r"usa solo los n[uú]meros", re.IGNORECASE)


def numeros(texto: str) -> set[str]:
    out = set()
    for m in NUMERO.finditer(texto):
        v = m.group().replace(",", ".").lstrip("-")
        out.add(v.rstrip("0").rstrip(".") if "." in v else v)
    return out


def nombra_paso(comentario: str, paso: str) -> bool:
    c = comentario.lower()
    if paso.isdigit():
        return re.search(rf"\bpaso\s*\(?{paso}\b", c) is not None or f"({paso})" in c
    return re.search(rf"\b(pregunta|inciso|literal|apartado|parte)\s*\(?{paso}\b", c) is not None or f"({paso})" in c


def indicadores(fila: dict) -> dict:
    com = fila["comentario"]
    ajenos = numeros(com) - numeros(fila["turno_enviado"])
    return {"palabras": len(com.split()), "nombra_paso": nombra_paso(com, fila["paso_error_verificador"]),
            "eco": bool(ECO.search(com)), "ajenos": sorted(ajenos)}


def main(rutas: list[Path], detalle: bool) -> None:
    por_version = defaultdict(dict)
    for ruta in rutas:
        for f in csv.DictReader(ruta.open(encoding="utf-8")):
            if f.get("modo_t1") == "T1-H_comentario" and f.get("comentario"):
                por_version[f["version_prompt"]][(f["prompt_id"], f["turno_numero"], f["repeticion"])] = (f, indicadores(f))
    for version, filas in por_version.items():
        ind = [i for _, i in filas.values()]
        n = len(ind)
        print(f"{version}: {n} comentarios")
        print(f"  palabras: mediana {statistics.median(i['palabras'] for i in ind)}, > 40: {sum(i['palabras'] > 40 for i in ind)}")
        print(f"  nombra el paso: {sum(i['nombra_paso'] for i in ind)}/{n}")
        print(f"  eco de la instrucción: {sum(i['eco'] for i in ind)}/{n}")
        print(f"  con números ajenos al turno: {sum(bool(i['ajenos']) for i in ind)}/{n}")
    if detalle:
        for version, filas in por_version.items():
            print(f"\n--- {version}")
            for (pid, t, rep), (f, i) in sorted(filas.items()):
                print(f"[{rep}] {pid} t{t} ajenos={i['ajenos']} paso={i['nombra_paso']}: {f['comentario']}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--detalle"]
    if not args:
        sys.exit(__doc__)
    main([Path(a) for a in args], "--detalle" in sys.argv)
