"""
Prompt y utilidades para la guía de producción manual de video (p. ej. Google Flow).
El sistema NO genera el video: produce el guion, los pasos y las indicaciones para que el docente lo elabore.
"""

from typing import Dict, List

from src.shared.models import VideoProductionBrief

# Versión registrada en `prompt_registry.py`; súbela al cambiar el texto del prompt.
PROMPT_VERSION_VIDEO_BRIEF = "video-brief-v1"

SYSTEM_VIDEO_BRIEF_PROMPT = """Eres un guionista instruccional especializado en micro-videos educativos STEM para Educación General Básica Superior (12 a 15 años).

El docente producirá el video MANUALMENTE con una herramienta de generación de video (por ejemplo Google Flow). Tu trabajo es entregarle un paquete de producción completo, NO el video.

REGLAS OBLIGATORIAS:
1. Divide el guion en escenas cortas (5 a 20 segundos cada una) con narración en español claro y vocabulario apropiado a la edad.
2. Para cada escena escribe un 'generation_prompt' autosuficiente, en un solo párrafo, que el docente pueda copiar tal cual en la herramienta de video (describe sujeto, acción, entorno, estilo visual y cámara; sin texto incrustado complejo).
3. Mantén coherencia visual entre escenas (mismo estilo, personajes y paleta) e indícalo en los pasos de producción.
4. Incluye 'production_steps' ordenados (preparación, generación escena por escena, edición/montaje, locución, subtítulos, exportación).
5. Incluye 'technical_recommendations' pensadas para dispositivos de gama baja y zonas rurales (peso máximo del archivo, resolución 720p, MP4/H.264, subtítulos incrustados).
6. Incluye 'review_checklist' pedagógica para que el docente verifique rigor conceptual antes de subir el video.
7. No inventes conceptos fuera del objetivo y del contexto curricular provistos.
8. Responde ÚNICAMENTE con un objeto JSON válido con los campos: title, learning_objective, target_audience, recommended_tool, total_duration_seconds, script_summary, scenes[{scene_number, duration_seconds, narration, visual_description, generation_prompt, on_screen_text}], production_steps[], technical_recommendations[], review_checklist[], upload_instructions.
"""


def build_video_brief_messages(
    node_title: str,
    concept_key: str,
    bloom_level: str,
    learning_objective: str,
    context_text: str = "",
    teacher_instructions: str = "",
    max_duration_seconds: int = 120,
) -> List[Dict[str, str]]:
    user = (
        f"Nodo: {node_title}\n"
        f"Concepto: {concept_key}\n"
        f"Nivel de Bloom: {bloom_level}\n"
        f"Objetivo de aprendizaje: {learning_objective}\n"
        f"Duración máxima total: {max_duration_seconds} segundos.\n"
    )
    if context_text:
        user += f"\nCONTENIDO DEL NODO (para mantener coherencia conceptual):\n{context_text[:4000]}\n"
    if teacher_instructions:
        user += f"\nINDICACIONES ADICIONALES DEL DOCENTE:\n{teacher_instructions}\n"
    user += "\nGenera el paquete de producción de video en JSON."
    return [
        {"role": "system", "content": SYSTEM_VIDEO_BRIEF_PROMPT},
        {"role": "user", "content": user},
    ]


def render_brief_markdown(brief: VideoProductionBrief) -> str:
    """Convierte la guía en un documento imprimible/copiable para el docente."""
    lines = [
        f"# Guía de producción de video: {brief.title}",
        "",
        f"- **Objetivo:** {brief.learning_objective}",
        f"- **Audiencia:** {brief.target_audience}",
        f"- **Herramienta sugerida:** {brief.recommended_tool}",
        f"- **Duración total:** {brief.total_duration_seconds} s",
        "",
        "## Resumen del guion",
        brief.script_summary,
        "",
        "## Escenas",
    ]
    for sc in brief.scenes:
        lines += [
            f"### Escena {sc.scene_number} ({sc.duration_seconds} s)",
            f"- **Narración:** {sc.narration}",
            f"- **Visual:** {sc.visual_description}",
            f"- **Prompt para la herramienta:** {sc.generation_prompt}",
        ]
        if sc.on_screen_text:
            lines.append(f"- **Texto en pantalla:** {sc.on_screen_text}")
        lines.append("")
    lines.append("## Pasos de producción")
    lines += [f"{i}. {step}" for i, step in enumerate(brief.production_steps, 1)]
    if brief.technical_recommendations:
        lines += ["", "## Recomendaciones técnicas"]
        lines += [f"- {r}" for r in brief.technical_recommendations]
    if brief.review_checklist:
        lines += ["", "## Lista de verificación antes de subir"]
        lines += [f"- [ ] {c}" for c in brief.review_checklist]
    lines += ["", "## Entrega", brief.upload_instructions, ""]
    return "\n".join(lines)
