"""
Prompt del diseñador de esqueletos: pide estructura pedagógica, no contenido de artefactos.

Hay dos versiones registradas (ADR-012). ``skeleton-v2`` (vigente) agrega la regla de nodos de apoyo: un
refuerzo por cada nodo estándar de nivel APPLY o superior y por cada concepto con errores documentados, y
aceleración solo cuando tenga sentido (RF-16, FINDINGS-nodos-de-apoyo.md). Su ejemplo aplica esa regla en lugar
de mostrar una cantidad fija. ``skeleton-v1`` (la del A/B del 2026-10-22 y de la selección de modelos) se conserva
byte a byte y se elige con ``prompt_version``.

El prefijo ``system + few-shot`` es constante para favorecer el cache de prefijos del proveedor;
todo lo específico de la solicitud va en el mensaje de usuario y las instrucciones finales al cierre.
"""

from typing import Any, Dict, List, Optional
import json

from .teacher_context import format_teacher_reference

PROMPT_VERSION_SKELETON_V1 = "skeleton-v1"
PROMPT_VERSION_SKELETON_V2 = "skeleton-v2"
PROMPT_VERSION_SKELETON = PROMPT_VERSION_SKELETON_V2
SKELETON_PROMPT_VERSIONS = (PROMPT_VERSION_SKELETON_V1, PROMPT_VERSION_SKELETON_V2)

SYSTEM_SKELETON_DESIGNER_PROMPT_V1 = """Eres un diseñador instruccional experto en didáctica STEM para Educación General Básica Superior (estudiantes de 12 a 15 años en 8vo, 9no y 10mo de básica).

Tu tarea es diseñar ÚNICAMENTE el esqueleto de un camino de aprendizaje: la secuencia de nodos, sus niveles de Bloom, sus destrezas y los tipos de artefacto que se materializarán después. NO escribas el contenido de ningún artefacto.

REGLAS OBLIGATORIAS:
1. ANCLAJE CURRICULAR (RAG): usa los fragmentos curriculares y destrezas oficiales provistos. No inventes conceptos fuera del nivel educativo.
2. CANTIDAD: propone entre 3 y 6 nodos (se aceptan hasta 8). Cada nodo estándar cubre un concepto principal.
3. PROGRESIÓN DE BLOOM: ordena los nodos desde niveles cognitivos iniciales hacia el nivel objetivo de la solicitud. Ningún nodo puede superar el Bloom objetivo.
4. CLAVES CONCEPTUALES: `concept_key` debe ser snake_case estable, en minúsculas y sin espacios. Un nodo de remediación o aceleración puede reutilizar la clave de su nodo estándar; dos nodos estándar no deben compartirla.
5. ARTEFACTOS PLANIFICADOS: cada nodo declara entre 1 y 4 artefactos. Cubre todos los tipos solicitados por el docente e incluye al menos una evaluación formativa en el camino.
6. GRAFO: la cadena principal usa aristas PREREQUISITE. Las aristas REMEDIATION_BRANCH y ACCELERATION_SHORTCUT requieren `trigger_condition` con operador y umbral de maestría. No generes ciclos, auto-lazos ni aristas duplicadas.
7. IDENTIDAD: usa etiquetas locales `node_key` (por ejemplo n1, n2, n3). No inventes `plan_id`, `node_id`, `artifact_id`, `bundle_id` ni versiones: el servidor los asigna.
8. FORMATO: responde ÚNICAMENTE con un objeto JSON válido conforme al contrato SkeletonProposal. No agregues texto introductorio, saludos ni bloques markdown ```json.

CONTRATO DE SALIDA (estructura, no contenido):
{
  "title": "Título del camino",
  "nodes": [
    {
      "node_key": "n1",
      "title": "Título del nodo",
      "node_type": "STANDARD | REMEDIATION | ACCELERATION | CHECKPOINT",
      "bloom_level": "REMEMBER | UNDERSTAND | APPLY | ANALYZE | EVALUATE | CREATE",
      "concept_key": "clave_snake_case",
      "mastery_threshold": 0.7,
      "rationale": "Por qué existe este nodo y qué cubre (mínimo 10 caracteres).",
      "planned_artifacts": [
        {
          "artifact_type": "THEORETICAL_EXPLANATION | CONTEXTUAL_ANALOGY | WORKED_EXAMPLE | PRACTICE_EXERCISE | FORMATIVE_ASSESSMENT | VIDEO_LESSON",
          "purpose": "Para qué sirve este artefacto en el nodo (mínimo 10 caracteres)."
        }
      ]
    }
  ],
  "edges": [
    {
      "source_node_key": "n1",
      "target_node_key": "n2",
      "edge_type": "PREREQUISITE | REMEDIATION_BRANCH | ACCELERATION_SHORTCUT",
      "trigger_condition": {"operator": "LT | LTE | GT | GTE | EQ", "mastery_value": 0.0}
    }
  ]
}
"""

_FEW_SHOT_ASSISTANT_V1 = {
    "title": "Transformaciones de energía en circuitos simples",
    "nodes": [
        {
            "node_key": "n1",
            "title": "Formas de energía y conservación",
            "node_type": "STANDARD",
            "bloom_level": "UNDERSTAND",
            "concept_key": "energy_forms_intro",
            "mastery_threshold": 0.7,
            "rationale": "Introduce las formas de energía y el principio de conservación en fenómenos cotidianos.",
            "planned_artifacts": [
                {
                    "artifact_type": "CONTEXTUAL_ANALOGY",
                    "purpose": "Relacionar la energía con situaciones cotidianas del hogar y la escuela.",
                },
                {
                    "artifact_type": "FORMATIVE_ASSESSMENT",
                    "purpose": "Comprobar si distingue formas de energía y transformaciones básicas.",
                },
            ],
        },
        {
            "node_key": "n2",
            "title": "Análisis de un circuito en serie",
            "node_type": "STANDARD",
            "bloom_level": "APPLY",
            "concept_key": "series_circuit_analysis",
            "mastery_threshold": 0.7,
            "rationale": "Aplica la conservación de la energía y la ley de Ohm en un circuito en serie simple.",
            "planned_artifacts": [
                {
                    "artifact_type": "WORKED_EXAMPLE",
                    "purpose": "Modelar paso a paso el cálculo de corriente y caída de tensión.",
                },
                {
                    "artifact_type": "PRACTICE_EXERCISE",
                    "purpose": "Practicar con un circuito nuevo y retroalimentación inmediata.",
                },
            ],
        },
        {
            "node_key": "n3",
            "title": "Refuerzo: identificar la resistencia equivalente",
            "node_type": "REMEDIATION",
            "bloom_level": "UNDERSTAND",
            "concept_key": "series_circuit_analysis",
            "mastery_threshold": 0.4,
            "rationale": "Refuerza la suma de resistencias cuando el estudiante aún no domina el circuito en serie.",
            "planned_artifacts": [
                {
                    "artifact_type": "THEORETICAL_EXPLANATION",
                    "purpose": "Explicar con una analogía por qué las resistencias en serie se suman.",
                }
            ],
        },
    ],
    "edges": [
        {
            "source_node_key": "n1",
            "target_node_key": "n2",
            "edge_type": "PREREQUISITE",
        },
        {
            "source_node_key": "n2",
            "target_node_key": "n3",
            "edge_type": "REMEDIATION_BRANCH",
            "trigger_condition": {"operator": "LT", "mastery_value": 0.5},
        },
    ],
}

FEW_SHOT_SKELETON_EXAMPLE_V1: List[Dict[str, str]] = [
    {
        "role": "user",
        "content": (
            "Diseña el esqueleto de un camino sobre 'Transformaciones de energía en circuitos simples' "
            "para 8vo EGB Superior, nivel objetivo APPLY. Tipos de artefacto solicitados: "
            "THEORETICAL_EXPLANATION, CONTEXTUAL_ANALOGY, WORKED_EXAMPLE, PRACTICE_EXERCISE, "
            "FORMATIVE_ASSESSMENT."
        ),
    },
    {
        "role": "assistant",
        "content": json.dumps(_FEW_SHOT_ASSISTANT_V1, ensure_ascii=False),
    },
]


# skeleton-v2: se deriva de `skeleton-v1` con reemplazos que fallan si el texto de origen cambia, para que v1 siga
# byte a byte igual (una prueba compara su huella con la registrada en el manifiesto de prompts).
def _replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"El texto de origen de skeleton-v1 cambió: {old[:60]!r}")
    return text.replace(old, new)


_V1_RULE_QUANTITY = (
    "2. CANTIDAD: propone entre 3 y 6 nodos (se aceptan hasta 8). Cada nodo estándar cubre un concepto principal.\n"
)
_V2_RULE_QUANTITY = (
    "2. CANTIDAD: propone entre 3 y 5 nodos estándar, cada uno con un concepto principal, más los nodos de apoyo "
    "de la regla 9. El total no puede superar 8 nodos.\n"
)
_V1_RULES_END = "bloques markdown ```json.\n\nCONTRATO DE SALIDA"
_V2_RULE_SUPPORT_NODES = (
    "9. NODOS DE APOYO: su cantidad depende de la solicitud, no del ejemplo.\n"
    "   - Añade un nodo REMEDIATION por cada nodo estándar de nivel APPLY o superior y por cada concepto con errores "
    "comunes documentados en los fragmentos. Usa la `concept_key` de ese nodo estándar y conéctalo desde él con una "
    "arista REMEDIATION_BRANCH (operador LT).\n"
    "   - Añade un nodo ACCELERATION solo si un estudiante con dominio previo puede saltar nodos; conéctalo con "
    "ACCELERATION_SHORTCUT (operador GTE).\n"
    "   - Si el límite de 8 nodos no alcanza, prioriza el refuerzo de los conceptos con errores documentados.\n"
)

SYSTEM_SKELETON_DESIGNER_PROMPT_V2 = _replace_once(
    _replace_once(SYSTEM_SKELETON_DESIGNER_PROMPT_V1, _V1_RULE_QUANTITY, _V2_RULE_QUANTITY),
    _V1_RULES_END,
    "bloques markdown ```json.\n" + _V2_RULE_SUPPORT_NODES + "\nCONTRATO DE SALIDA",
)

# El ejemplo de v2 aplica la regla 9 (dos nodos APPLY, cada uno con su refuerzo) en lugar de mostrar un único
# refuerzo por camino, que los modelos copiaban como cantidad fija.
_FEW_SHOT_ASSISTANT_V2 = {
    "title": "Transformaciones de energía en circuitos simples",
    "nodes": [
        *_FEW_SHOT_ASSISTANT_V1["nodes"],
        {
            "node_key": "n4",
            "title": "Energía consumida por un aparato eléctrico",
            "node_type": "STANDARD",
            "bloom_level": "APPLY",
            "concept_key": "electric_energy_consumption",
            "mastery_threshold": 0.7,
            "rationale": "Aplica la relación entre potencia, tiempo y energía para estimar el consumo de aparatos del hogar.",
            "planned_artifacts": [
                {
                    "artifact_type": "WORKED_EXAMPLE",
                    "purpose": "Modelar el cálculo de la energía que consume un foco durante una semana.",
                },
                {
                    "artifact_type": "FORMATIVE_ASSESSMENT",
                    "purpose": "Comprobar si calcula el consumo con las unidades correctas.",
                },
            ],
        },
        {
            "node_key": "n5",
            "title": "Refuerzo: potencia frente a energía",
            "node_type": "REMEDIATION",
            "bloom_level": "UNDERSTAND",
            "concept_key": "electric_energy_consumption",
            "mastery_threshold": 0.4,
            "rationale": "Refuerza la diferencia entre potencia y energía cuando el estudiante confunde vatios con kilovatios hora.",
            "planned_artifacts": [
                {
                    "artifact_type": "CONTEXTUAL_ANALOGY",
                    "purpose": "Comparar potencia y energía con la rapidez y la distancia recorrida en un viaje.",
                }
            ],
        },
    ],
    "edges": [
        {"source_node_key": "n1", "target_node_key": "n2", "edge_type": "PREREQUISITE"},
        {"source_node_key": "n2", "target_node_key": "n4", "edge_type": "PREREQUISITE"},
        {
            "source_node_key": "n2",
            "target_node_key": "n3",
            "edge_type": "REMEDIATION_BRANCH",
            "trigger_condition": {"operator": "LT", "mastery_value": 0.5},
        },
        {
            "source_node_key": "n4",
            "target_node_key": "n5",
            "edge_type": "REMEDIATION_BRANCH",
            "trigger_condition": {"operator": "LT", "mastery_value": 0.5},
        },
    ],
}

FEW_SHOT_SKELETON_EXAMPLE_V2: List[Dict[str, str]] = [
    FEW_SHOT_SKELETON_EXAMPLE_V1[0],
    {"role": "assistant", "content": json.dumps(_FEW_SHOT_ASSISTANT_V2, ensure_ascii=False)},
]

# Nombres sin sufijo: la versión vigente.
SYSTEM_SKELETON_DESIGNER_PROMPT = SYSTEM_SKELETON_DESIGNER_PROMPT_V2
FEW_SHOT_SKELETON_EXAMPLE = FEW_SHOT_SKELETON_EXAMPLE_V2

# Recordatorio de la regla 9 al cierre del mensaje de usuario (v1 no lo tiene).
_FINAL_INSTRUCTION_SUPPORT_NODES = {
    PROMPT_VERSION_SKELETON_V1: "",
    PROMPT_VERSION_SKELETON_V2: (
        " Agrega los nodos de apoyo que exige la regla 9 para esta solicitud; su cantidad no tiene que coincidir "
        "con la del ejemplo."
    ),
}

_PROMPTS_BY_VERSION = {
    PROMPT_VERSION_SKELETON_V1: (SYSTEM_SKELETON_DESIGNER_PROMPT_V1, FEW_SHOT_SKELETON_EXAMPLE_V1),
    PROMPT_VERSION_SKELETON_V2: (SYSTEM_SKELETON_DESIGNER_PROMPT_V2, FEW_SHOT_SKELETON_EXAMPLE_V2),
}


def _retrieved_text(rag_context: Dict[str, Any]) -> str:
    return "\n\n".join(
        [
            f"--- Fragmento {index + 1} [{fragment.get('curriculum_standard_code', '')}] "
            f"({fragment.get('official_source', '')}) ---\n"
            f"Contenido: {fragment.get('content_text', '')}\n"
            f"Errores Comunes: {json.dumps(fragment.get('documented_misconceptions', []), ensure_ascii=False)}"
            for index, fragment in enumerate(rag_context.get("retrieved_fragments", []))
        ]
    )


def build_skeleton_messages(
    subject: str,
    grade_level: str,
    learning_objective: str,
    bloom_target: str,
    rag_context: Dict[str, Any],
    teacher_reference_text: str = "",
    requested_artifact_types: Optional[List[str]] = None,
    prompt_version: Optional[str] = None,
) -> List[Dict[str, str]]:
    """
    Construye los mensajes del diseñador de esqueletos.

    El bloque específico de la solicitud va después del prefijo cacheable y las instrucciones
    finales quedan al cierre del mensaje de usuario para maximizar su obediencia.
    `prompt_version` elige una versión registrada; sin ella se usa la vigente.
    """
    version = prompt_version or PROMPT_VERSION_SKELETON
    if version not in _PROMPTS_BY_VERSION:
        raise ValueError(f"Versión de prompt de esqueleto desconocida: '{version}'.")
    system_prompt, few_shot = _PROMPTS_BY_VERSION[version]
    retrieved = _retrieved_text(rag_context)
    teacher_block = format_teacher_reference(teacher_reference_text)

    if requested_artifact_types:
        requested_line = ", ".join(
            getattr(item, "value", str(item)) for item in requested_artifact_types
        )
        coverage_rule = (
            "Cubre al menos una vez cada uno de estos tipos: " + requested_line + "."
        )
    else:
        requested_line = "A criterio del diseñador, manteniendo variedad pedagógica."
        coverage_rule = "Incluye al menos una evaluación formativa y variedad de tipos."

    user_query = f"""OBJETIVO PEDAGÓGICO DE LA SOLICITUD:
Área: {subject}
Nivel: {grade_level}
Nivel de Bloom Objetivo: {bloom_target}
Objetivo de Aprendizaje: {learning_objective}

TIPOS DE ARTEFACTO SOLICITADOS:
{requested_line}

FRAGMENTOS CURRICULARES VERIFICADOS (RAG):
{retrieved if retrieved else "Sin fragmentos específicos; usar el currículo nacional oficial de EGB Superior."}

{teacher_block}REGLAS DE COBERTURA DE ESTA SOLICITUD:
{coverage_rule}

INSTRUCCIONES FINALES:
Diseña solo la estructura del camino, sin escribir el contenido de los artefactos.{_FINAL_INSTRUCTION_SUPPORT_NODES[version]} Devuelve únicamente el objeto JSON completo conforme a SkeletonProposal, sin texto adicional ni bloques markdown."""

    return [
        {"role": "system", "content": system_prompt},
        *few_shot,
        {"role": "user", "content": user_query},
    ]
