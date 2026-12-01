"""
Renderizado neutral de caminos y nodos para el juez y para los expertos.

El texto no lleva nombre de modelo, proveedor, identificadores del servidor ni metadatos de generación, y
todos los caminos se presentan igual (MODEL_SELECTION_PROTOCOL.md §6.2). Los nodos se rotulan N1…Nn en el
orden del camino y los artefactos N1.A1…, porque los identificadores originales pueden delatar el pipeline.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

ARTIFACT_LABELS = {
    "THEORETICAL_EXPLANATION": "Explicación teórica",
    "CONTEXTUAL_ANALOGY": "Analogía contextual",
    "WORKED_EXAMPLE": "Ejemplo resuelto",
    "PRACTICE_EXERCISE": "Ejercicio de práctica",
    "FORMATIVE_ASSESSMENT": "Evaluación formativa",
    "VIDEO_LESSON": "Lección en video",
}
BLOOM_LABELS = {
    "REMEMBER": "Recordar",
    "UNDERSTAND": "Comprender",
    "APPLY": "Aplicar",
    "ANALYZE": "Analizar",
    "EVALUATE": "Evaluar",
    "CREATE": "Crear",
}
EDGE_LABELS = {
    "PREREQUISITE": "prerrequisito",
    "REMEDIATION_BRANCH": "rama de remediación",
    "ACCELERATION_SHORTCUT": "atajo de aceleración",
}
SUBJECT_LABELS = {"MATHEMATICS": "Matemática", "NATURAL_SCIENCES": "Ciencias Naturales"}
GRADE_LABELS = {
    "EGB_SUPERIOR_8VO": "8.º de EGB Superior",
    "EGB_SUPERIOR_9NO": "9.º de EGB Superior",
    "EGB_SUPERIOR_10MO": "10.º de EGB Superior",
}


def _label(mapping: Dict[str, str], value: Any) -> str:
    return mapping.get(str(value), str(value))


def node_labels(bundle: Dict[str, Any]) -> Dict[str, str]:
    """``node_id`` → «N<i>», en el orden en que el camino presenta los nodos."""
    return {node["node_id"]: f"N{index}" for index, node in enumerate(bundle.get("nodes") or [], start=1)}


def artifact_labels(bundle: Dict[str, Any], node: Dict[str, Any]) -> List[Tuple[str, Dict[str, Any]]]:
    """Pares (rótulo neutral, artefacto) de un nodo: «N2.A1», «N2.A2»…"""
    prefix = node_labels(bundle)[node["node_id"]]
    return [(f"{prefix}.A{index}", artifact) for index, artifact in enumerate(node.get("artifacts") or [], start=1)]


def render_header(bundle: Dict[str, Any]) -> str:
    meta = bundle.get("curriculum_metadata") or {}
    return "\n".join(
        [
            f"Área: {_label(SUBJECT_LABELS, meta.get('subject'))}",
            f"Grado: {_label(GRADE_LABELS, meta.get('target_level'))}",
            f"Objetivo de aprendizaje: {meta.get('learning_objective', '')}",
            f"Nivel de Bloom objetivo: {_label(BLOOM_LABELS, meta.get('bloom_target'))}",
        ]
    )


def _render_assessment(rubric: Dict[str, Any]) -> List[str]:
    lines = [f"Pregunta: {rubric.get('question_prompt', '')}"]
    for index, option in enumerate(rubric.get("options") or []):
        letter = chr(ord("a") + index)
        marker = " (marcada como correcta)" if option.get("is_correct") else ""
        lines.append(f"  {letter}) {option.get('text', '')}{marker}")
        if option.get("pedagogical_explanation"):
            lines.append(f"     Explicación: {option['pedagogical_explanation']}")
        if option.get("misconception_type"):
            lines.append(f"     Error conceptual que diagnostica: {option['misconception_type']}")
    return lines


def _render_rich_content(spec: Dict[str, Any]) -> List[str]:
    series = "; ".join(
        f"{item.get('label', '')}: y = {item.get('slope')}x + {item.get('intercept')}" for item in spec.get("series") or []
    )
    accessibility = spec.get("accessibility") or {}
    return [
        f"Gráfico cartesiano ({spec.get('x_label', 'x')} vs {spec.get('y_label', 'y')}): {series}",
        f"  Descripción accesible: {accessibility.get('alt_text', '')}",
    ]


SHAPE_LABELS = {"START": "inicio", "STEP": "paso", "DECISION": "decisión", "END": "fin"}
LAYOUT_LABELS = {"CHAIN": "cadena", "CYCLE": "ciclo", "BRANCH": "bifurcación"}
SIMULATION_LABELS = {
    "NEWTON_SECOND_LAW": "segunda ley de Newton",
    "DENSITY_FLOAT_SINK": "flotación según la densidad",
}
SIMULATION_PARAMETER_LABELS = {
    "mass_kg": "masa (kg)",
    "force_n": "fuerza (N)",
    "object_density_g_cm3": "densidad del objeto (g/cm³)",
    "fluid_density_g_cm3": "densidad del fluido (g/cm³)",
}


def _number(value: Any) -> str:
    """Número con coma decimal y sin ceros sobrantes: 3.0 → «3», -2.5 → «-2,5»."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value)
    return f"{value:g}".replace(".", ",")


def _visual_lines(spec: Dict[str, Any]) -> List[str]:
    """
    Datos de una visualización declarativa (bloque ``VISUAL``) como texto: lo que el estudiante ve dibujado.

    El ``text_content`` derivado solo trae la descripción larga, que puede no coincidir con la figura; sin estos
    datos, ni el juez ni la revisión de errores (§6.3) podrían ver un punto mal ubicado o una pendiente errónea.
    """
    kind = spec.get("kind")
    if kind == "CARTESIAN_PLOT":
        series = "; ".join(
            f"{item.get('label', '')}: y = {_number(item.get('slope'))}x + {_number(item.get('intercept'))}"
            for item in spec.get("series") or []
        )
        return [
            f"Gráfico cartesiano: eje x «{spec.get('x_label', 'x')}» de {_number(spec.get('x_min'))} a "
            f"{_number(spec.get('x_max'))}; eje y «{spec.get('y_label', 'y')}» de {_number(spec.get('y_min'))} a "
            f"{_number(spec.get('y_max'))}",
            f"  Rectas: {series}",
        ]
    if kind == "NUMBER_LINE":
        lines = [
            f"Recta numérica de {_number(spec.get('x_min'))} a {_number(spec.get('x_max'))}, "
            f"marcas cada {_number(spec.get('tick_step'))}"
        ]
        for point in spec.get("points") or []:
            state = "lleno, incluido" if point.get("filled", True) else "hueco, excluido"
            lines.append(f"  Punto «{point.get('label', '')}» en {_number(point.get('value'))} ({state})")
        for interval in spec.get("intervals") or []:
            # Un lado sin cota (B-D16) se escribe con ∞, como lo dibujan los clientes con una flecha.
            if interval.get("unbounded_start"):
                left = "(-∞"
            else:
                left = ("(" if interval.get("start_open") else "[") + _number(interval.get("start"))
            if interval.get("unbounded_end"):
                right = "+∞)"
            else:
                right = _number(interval.get("end")) + (")" if interval.get("end_open") else "]")
            label = f" «{interval['label']}»" if interval.get("label") else ""
            lines.append(f"  Intervalo{label}: {left}; {right}")
        for jump in spec.get("jumps") or []:
            lines.append(
                f"  Salto «{jump.get('label', '')}» de {_number(jump.get('start'))} a {_number(jump.get('end'))}"
            )
        return lines
    if kind == "SIMULATION":
        parameters = "; ".join(
            f"{_label(SIMULATION_PARAMETER_LABELS, parameter.get('name'))} = {_number(parameter.get('value'))}"
            + (" (ajustable)" if parameter.get("adjustable", True) else " (fijo)")
            for parameter in spec.get("parameters") or []
        )
        return [f"Simulación ({_label(SIMULATION_LABELS, spec.get('template'))}): {parameters}"]
    if kind == "BLOCK_DIAGRAM":
        nodes = spec.get("nodes") or []
        names = {node.get("key"): node.get("label", "") for node in nodes}
        lines = [f"Diagrama de bloques ({_label(LAYOUT_LABELS, spec.get('layout'))}):"]
        lines += [f"  [{_label(SHAPE_LABELS, node.get('shape'))}] {node.get('label', '')}" for node in nodes]
        for edge in spec.get("edges") or []:
            label = f" ({edge['label']})" if edge.get("label") else ""
            lines.append(
                f"  «{names.get(edge.get('source'), '?')}» → «{names.get(edge.get('target'), '?')}»{label}"
            )
        return lines
    return [f"Visualización de tipo {kind}"]


def _render_visual_blocks(blocks: List[Dict[str, Any]]) -> List[str]:
    lines: List[str] = []
    visuals = [block.get("spec") or {} for block in blocks if block.get("kind") == "VISUAL"]
    for index, spec in enumerate(visuals, start=1):
        lines.append(f"Figura {index} del artefacto, tal como se dibuja:")
        lines += [f"  {line}" for line in _visual_lines(spec)]
    return lines


def _render_video(brief: Dict[str, Any]) -> List[str]:
    return [
        f"Guía de producción de video: {brief.get('title', '')} "
        f"({brief.get('total_duration_seconds', '?')} s, {len(brief.get('scenes') or [])} escenas)",
        f"  Resumen del guion: {brief.get('script_summary', '')}",
    ]


def render_artifact(label: str, artifact: Dict[str, Any]) -> str:
    payload = artifact.get("content_payload") or {}
    lines = [f"[{label}] {_label(ARTIFACT_LABELS, artifact.get('artifact_type'))}", payload.get("text_content", "")]
    if payload.get("blocks"):
        lines += _render_visual_blocks(payload["blocks"])
    if payload.get("assessment_rubric"):
        lines += _render_assessment(payload["assessment_rubric"])
    for index, hint in enumerate(payload.get("hints") or [], start=1):
        lines.append(f"Pista {index}: {hint}")
    for template in payload.get("static_templates") or []:
        lines.append(f"Retroalimentación ({template.get('feedback_category', '')}): {template.get('raw_template_text', '')}")
    if payload.get("rich_content"):
        lines += _render_rich_content(payload["rich_content"])
    if payload.get("video_brief"):
        lines += _render_video(payload["video_brief"])
    return "\n".join(line for line in lines if line is not None)


def render_node(bundle: Dict[str, Any], node: Dict[str, Any]) -> str:
    label = node_labels(bundle)[node["node_id"]]
    lines = [f"Nodo {label}: {node.get('title', '')} (nivel de Bloom declarado: {_label(BLOOM_LABELS, node.get('bloom_level'))})"]
    for artifact_label, artifact in artifact_labels(bundle, node):
        lines += ["", render_artifact(artifact_label, artifact)]
    return "\n".join(lines)


def render_outline(bundle: Dict[str, Any]) -> str:
    """Resumen del camino (nodos, niveles y conexiones) que da contexto al juicio de un nodo."""
    labels = node_labels(bundle)
    lines = [
        f"- {labels[node['node_id']]}: {node.get('title', '')} ({_label(BLOOM_LABELS, node.get('bloom_level'))}; "
        + ", ".join(_label(ARTIFACT_LABELS, artifact.get("artifact_type")) for artifact in node.get("artifacts") or [])
        + ")"
        for node in bundle.get("nodes") or []
    ]
    edges = bundle.get("edges") or []
    if edges:
        lines.append("Conexiones:")
        for edge in edges:
            source, target = labels.get(edge.get("source_node_id"), "?"), labels.get(edge.get("target_node_id"), "?")
            condition = edge.get("trigger_condition")
            suffix = (
                f" (si el dominio es {condition.get('operator')} {condition.get('mastery_value')})" if condition else ""
            )
            lines.append(f"- {source} → {target}: {_label(EDGE_LABELS, edge.get('edge_type'))}{suffix}")
    return "\n".join(lines)


def render_path(bundle: Dict[str, Any]) -> str:
    """Camino completo: encabezado, nodos con todo su contenido y conexiones."""
    parts = [render_header(bundle), "", "Estructura:", render_outline(bundle)]
    for node in bundle.get("nodes") or []:
        parts += ["", render_node(bundle, node)]
    return "\n".join(parts)


def render_reference(rag_context: Dict[str, Any]) -> str:
    """Fragmentos curriculares completos que recibió la generación, como referencia del juez."""
    fragments = (rag_context or {}).get("retrieved_fragments") or []
    if not fragments:
        return "Sin fragmentos curriculares recuperados."
    return "\n\n".join(
        f"Destreza {fragment.get('curriculum_standard_code', '')} ({fragment.get('official_source', '')}):\n"
        f"{fragment.get('content_text', '')}"
        for fragment in fragments
    )


def word_count(bundle: Dict[str, Any]) -> int:
    """Palabras del contenido del camino, para controlar el sesgo de longitud (SM-S6)."""
    return sum(
        len(((artifact.get("content_payload") or {}).get("text_content") or "").split())
        for node in bundle.get("nodes") or []
        for artifact in node.get("artifacts") or []
    )
