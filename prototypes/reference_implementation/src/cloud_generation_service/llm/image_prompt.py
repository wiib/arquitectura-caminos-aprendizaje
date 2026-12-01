"""
Plantilla determinista del prompt de imagen (ADR-015 §3). Se arma a partir de la petición del espacio
`MEDIA`, el título del nodo y el nivel, más reglas fijas de estilo. No lleva datos del estudiante (RNF-14).
La plantilla se registra en el registro de prompts (ADR-012) junto con el adaptador del proveedor (M2).
"""

import hashlib

IMAGE_PROMPT_VERSION = "image-v1"

_STYLE_RULES = (
    "Estilo: ilustración escolar clara, colores planos y fondo sencillo. "
    "No incluyas texto, números, letras ni rótulos dentro de la imagen. "
    "No incluyas personas reales ni identificables."
)


def build_image_prompt(description: str, purpose: str, node_title: str, grade_level: str) -> str:
    return (
        f"Ilustración educativa para estudiantes de {grade_level}. "
        f"Tema del recurso: {node_title}. "
        f"La imagen debe mostrar: {description.strip()} "
        f"Sirve para: {purpose.strip()} "
        f"{_STYLE_RULES}"
    )


def prompt_sha256(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()
