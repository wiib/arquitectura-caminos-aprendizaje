"""Banco de prompts de cada version_prompt, compartido por evaluar_veredictos.py y evaluar_comentarios.py.

Cada corrida se evalúa con el banco de su versión: los números de paso cambiaron entre versiones (v7 renumeró
dos ítems). La carpeta tiene banco_prompts_v2.json … banco_prompts_vN.json, uno por versión.
"""
import json
from pathlib import Path

# Banco de cada version_prompt cuando no es el de su prefijo (corridas de diagnóstico del 18 de octubre).
BANCO_DE_VERSION = {
    "v6_instruccion_banco_v7": "v7",
    "v6_instruccion_calc140": "v7",
    "v6_instruccion_banco_v6": "v6",
    "v8_calc_operacion_comentario_plantilla": "v7",
}


def cargar(ruta: Path) -> list[dict]:
    return json.loads(ruta.read_text(encoding="utf-8"))["items"]


def cargar_carpeta(carpeta: Path | None) -> dict[str, list[dict]]:
    """{"v7": ítems, …} a partir de banco_prompts_v*.json; vacío si no hay carpeta."""
    if carpeta is None:
        return {}
    return {p.stem.rsplit("_", 1)[-1]: cargar(p) for p in sorted(carpeta.glob("banco_prompts_v*.json"))}


def clave_de(version: str) -> str:
    """Clave del banco ("v7", …) que corresponde a una version_prompt."""
    return BANCO_DE_VERSION.get(version, version[:2])
