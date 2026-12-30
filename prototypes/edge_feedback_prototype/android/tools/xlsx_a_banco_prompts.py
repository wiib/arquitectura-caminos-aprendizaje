"""Convierte Banco_Prompts_Retroalimentacion_v9.xlsx (hoja 'Banco de Prompts') en el asset JSON del prototipo.

Los textos se copian tal cual del Excel: el banco es el mismo que usa LLMBenchCollector, para que las
métricas de ambas apps sean comparables. Vuelve a ejecutarlo cada vez que cambie el Excel.
Las columnas de veredicto esperado y resultado correcto (desde la v3) y de estructura (desde la v5) son opcionales.
Los turnos no deben usar el signo menos tipográfico (U+2212), por eso el Excel v2 se rechaza.
Desde la v7 los desarrollos por pasos terminan en la línea "Respuesta: …" (último elemento de pasos:n).
Las columnas "Cálculo correcto esperado" y "Comentario esperado" (v7) pasan como etiquetas de evaluación
(tools/evaluar_comentarios.py): igual que ground_truth, nunca se envían al modelo.
Las columnas "Tipo de caso", "Forma requerida" y "Pasos con error aceptados" (v9) también son etiquetas de
evaluación: el tipo de caso indica qué atajo rompe el turno, la forma requerida la forma que exige el ejercicio
("—" si no exige ninguna) y los pasos aceptados, los pasos o preguntas donde se acepta ubicar el primer error.

Uso (desde la carpeta del proyecto Android):
    python tools/xlsx_a_banco_prompts.py ../../../data/prompt_banks/Banco_Prompts_Retroalimentacion_v9.xlsx \
        app/src/main/assets/banco_prompts_retroalimentacion.json
Requiere: pip install openpyxl
"""
import json
import re
import sys
from pathlib import Path

import openpyxl

HOJA = "Banco de Prompts"
NIVELES = {"Básico": 1, "Intermedio": 2, "Avanzado": 3}
COLUMNAS = {
    "Categoría": "categoria",
    "Nivel": "nivel",
    "ID": "id",
    "Turno 1 (tarea ya resuelta por el usuario)": "turno_1",
    "Turno 2 (solo multiturno)": "turno_2",
    "Ground truth (veredicto correcto)": "ground_truth",
    "Tema de origen (Banco de Prompts - Nube)": "tema_origen",
}
OPCIONALES = {
    "Veredicto esperado T1": "veredicto_1",
    "Veredicto esperado T2": "veredicto_2",
    "Resultado correcto T1": "resultado_1",
    "Resultado correcto T2": "resultado_2",
    "Estructura T1": "estructura_1",
    "Estructura T2": "estructura_2",
    "Cálculo correcto esperado T1": "calculo_1",
    "Cálculo correcto esperado T2": "calculo_2",
    "Comentario esperado T1": "comentario_1",
    "Comentario esperado T2": "comentario_2",
    "Tipo de caso T1": "tipo_1",
    "Tipo de caso T2": "tipo_2",
    "Forma requerida T1": "forma_1",
    "Forma requerida T2": "forma_2",
    "Pasos con error aceptados T1": "aceptados_1",
    "Pasos con error aceptados T2": "aceptados_2",
}
SIN_ERROR = "— (sin error)"  # celda de cálculo, comentario o pasos aceptados en los turnos correctos
SIN_FORMA = "—"  # el ejercicio no exige una forma
VEREDICTOS = {"correcto", "incorrecto", "parcialmente_correcto"}
TIPOS_CASO = {"estandar", "forma_equivalente_aceptada", "forma_no_aceptada", "metodo_alternativo",
              "respuesta_correcta_paso_erroneo"}
FORMAS = {"decimal", "notacion_cientifica", "denominador_racional", "radical_simplificado", "pendiente_intercepto"}
ESTRUCTURA = re.compile(r"^(pasos|preguntas):[1-9]$")
RESPUESTA = "Respuesta:"  # v7: rótulo de la respuesta final en los ejercicios por pasos
MENOS_TIPOGRAFICO = "−"  # la v3 lo normaliza a "-" en los turnos: el modelo los confundía


def esperado(texto: str) -> str:
    return "" if texto == SIN_ERROR else texto


def convertir(ruta_xlsx: str) -> dict:
    hoja = openpyxl.load_workbook(ruta_xlsx, data_only=True)[HOJA]
    filas = hoja.iter_rows(values_only=True)
    encabezado = [str(c).strip() if c is not None else "" for c in next(filas)]
    faltantes = [c for c in COLUMNAS if c not in encabezado]
    if faltantes:
        raise SystemExit(f"Faltan columnas en '{HOJA}': {faltantes}")
    indice = {COLUMNAS[c]: encabezado.index(c) for c in COLUMNAS}
    indice.update({OPCIONALES[c]: encabezado.index(c) for c in OPCIONALES if c in encabezado})

    items = []
    for fila in filas:
        if not any(fila):
            continue
        valor = lambda k: ("" if k not in indice or fila[indice[k]] is None else str(fila[indice[k]]).strip())
        nivel = valor("nivel")
        if nivel not in NIVELES:
            raise SystemExit(f"Nivel desconocido '{nivel}' en {valor('id')}")
        turnos = [valor("turno_1")] + ([valor("turno_2")] if valor("turno_2") else [])
        if any(MENOS_TIPOGRAFICO in t for t in turnos):
            raise SystemExit(f"{valor('id')}: los turnos usan el signo menos tipográfico (U+2212); usa '-'")
        veredictos = [v for v in (valor("veredicto_1"), valor("veredicto_2")) if v]
        resultados = [r for r in (valor("resultado_1"), valor("resultado_2")) if r]
        if veredictos and (len(veredictos) != len(turnos) or not set(veredictos) <= VEREDICTOS):
            raise SystemExit(f"{valor('id')}: se esperaba un veredicto válido por turno, hay {veredictos}")
        estructuras = [e for e in (valor("estructura_1"), valor("estructura_2")) if e]
        if estructuras and (len(estructuras) != len(turnos) or not all(ESTRUCTURA.match(e) for e in estructuras)):
            raise SystemExit(f"{valor('id')}: se esperaba una estructura 'pasos:n' o 'preguntas:n' por turno, hay {estructuras}")
        for turno, estructura in zip(turnos, estructuras):
            lineas = turno.split("Desarrollo del estudiante:\n", 1)[-1].split("\n")
            tipo, n = estructura.split(":")
            esperados = ([f"{chr(ord('a') + i)})" for i in range(int(n))] if tipo == "preguntas"
                         else [f"{i + 1})" for i in range(int(n) - 1)] + [RESPUESTA])
            if [linea.split(" ")[0] for linea in lineas] != esperados:
                raise SystemExit(f"{valor('id')}: el desarrollo no coincide con {estructura} (se esperaba {esperados})")
        v9 = {}
        if "tipo_1" in indice:
            v9 = etiquetas_v9(valor, turnos, veredictos, estructuras)
        items.append({
            "id": valor("id"),
            # Mismas constantes que PromptBank de LLMBenchCollector: corta, media, extensa, razonamiento, multiturno.
            "categoria": valor("categoria").lower(),
            "nivel": NIVELES[nivel],
            "nivel_etiqueta": nivel,
            "turnos": turnos,
            "ground_truth": valor("ground_truth"),
            "tema_origen": valor("tema_origen"),
            "veredictos_esperados": veredictos,
            "resultados_correctos": resultados,
            "estructuras": estructuras,
            # Etiquetas de evaluación del comentario (una por turno; "" = turno sin error).
            "calculos_esperados": [esperado(valor(f"calculo_{i + 1}")) for i in range(len(turnos))],
            "comentarios_esperados": [esperado(valor(f"comentario_{i + 1}")) for i in range(len(turnos))],
            **v9,
        })
    return {"fuente": f"{Path(ruta_xlsx).name} (hoja '{HOJA}')", "items": items}


def etiquetas_v9(valor, turnos: list, veredictos: list, estructuras: list) -> dict:
    """Tipo de caso, forma requerida y pasos con error aceptados de cada turno (v9), validados."""
    iid = valor("id")
    tipos = [valor(f"tipo_{i + 1}") for i in range(len(turnos))]
    if not set(tipos) <= TIPOS_CASO:
        raise SystemExit(f"{iid}: tipo de caso desconocido en {tipos}")
    formas = [valor(f"forma_{i + 1}") for i in range(len(turnos))]
    if any(f not in FORMAS | {SIN_FORMA} for f in formas):
        raise SystemExit(f"{iid}: forma requerida desconocida en {formas}")
    if any(t == "forma_no_aceptada" and f == SIN_FORMA for t, f in zip(tipos, formas)):
        raise SystemExit(f"{iid}: un turno forma_no_aceptada debe indicar la forma requerida")
    aceptados = []
    for i, (veredicto, estructura) in enumerate(zip(veredictos, estructuras)):
        celda = valor(f"aceptados_{i + 1}")
        pasos = [] if celda == SIN_ERROR else [p.strip() for p in celda.split(",") if p.strip()]
        if (veredicto == "correcto") != (not pasos):
            raise SystemExit(f"{iid} t{i + 1}: hay pasos aceptados solo en los turnos con error, hay {pasos}")
        tipo, n = estructura.split(":")
        validos = [chr(ord("a") + j) for j in range(int(n))] if tipo == "preguntas" else [str(j + 1) for j in range(int(n))]
        if any(p not in validos for p in pasos):
            raise SystemExit(f"{iid} t{i + 1}: pasos aceptados {pasos} fuera de {estructura}")
        aceptados.append(pasos)
    return {
        "tipos_caso": tipos,
        "formas_requeridas": ["" if f == SIN_FORMA else f for f in formas],
        "pasos_error_aceptados": aceptados,
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")  # la consola de Windows usa cp1252
    banco = convertir(sys.argv[1])
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(banco, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"{len(banco['items'])} ítems escritos en {sys.argv[2]}")
