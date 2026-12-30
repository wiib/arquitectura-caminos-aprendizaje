"""
Plantillas de prompts del sistema y ejemplos Few-Shot alineados con la Taxonomía de Bloom.
Conforme a la especificación de contratos en la nube (01_cloud_generation_contracts.md).

El prompt de generación en una sola llamada tiene dos versiones registradas (ADR-012). ``bundle-v2`` (vigente)
agrega a ``bundle-v1`` un bloque ``CONTRATO DE SALIDA`` con los valores enumerados y los campos obligatorios de
``LearningPathBundle``, como los que ya traían ``skeleton-v1`` y ``node-v1``: así los dos flujos de la comparación
reciben la misma información del contrato (adenda C del protocolo de evaluación, §13). ``bundle-v1`` (la del A/B
del 2026-10-22, la réplica y la corrida confirmatoria con GPT6 Luna) se conserva byte a byte y se elige con
``prompt_version``.
"""

from typing import List, Dict, Any, Optional
import copy
import json

from .node_prompt import BLOCK_CATALOG_V4, BLOCK_KIND_RULES_V4, BLOCK_SEQUENCE_RULES
from .teacher_context import format_teacher_reference

# Versiones registradas en `prompt_registry.py`; súbelas al cambiar el texto de su prompt.
PROMPT_VERSION_GENERATION_V1 = "bundle-v1"
PROMPT_VERSION_GENERATION_V2 = "bundle-v2"
PROMPT_VERSION_GENERATION = PROMPT_VERSION_GENERATION_V2
GENERATION_PROMPT_VERSIONS = (PROMPT_VERSION_GENERATION_V1, PROMPT_VERSION_GENERATION_V2)
PROMPT_VERSION_REGENERATION = "regeneration-v3"

SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V1 = """Eres un diseñador instruccional experto y pedagogo en didáctica de la matemática STEM para Educación General Básica Superior (estudiantes de 12 a 15 años en 8vo, 9no y 10mo de básica).

Tu misión es generar caminos de aprendizaje adaptativos estructurados como Grafos Acíclicos Dirigidos (DAG) y artefactos educativos rigurosamente estructurados en formato JSON puro.

REGLAS OBLIGATORIAS:
1. ANCLAJE CURRICULAR (RAG): Basa todo el contenido conceptual, notación y problemas en los fragmentos curriculares y destrezas oficiales provistos. No inventes conceptos fuera del nivel educativo.
2. TAXONOMÍA DE BLOOM: Los nodos y artefactos deben alinearse estrictamente con los niveles cognitivos de Bloom (REMEMBER, UNDERSTAND, APPLY, ANALYZE, EVALUATE, CREATE).
3. EVALUACIÓN Y DISTRACTORES JUSTIFICADOS: En cada artefacto FORMATIVE_ASSESSMENT, debes incluir exactamente 1 respuesta correcta y de 2 a 3 distractores. CADA DISTRACTOR DEBE CONTENER obligatoriamente su 'misconception_type' (error conceptual documentado en la didáctica matemática) y una explicación pedagógica clara del error.
4. PLANTILLAS ESTÁTICAS LOCALES: Cada artefacto debe incluir en 'static_templates' al menos 1 o 2 plantillas estáticas parametrizadas con marcadores como {student_error}, {rule}, {guiding_question} y {concept}, para ser usadas en el cliente móvil desconectado.
5. FORMATO DE SALIDA ESTRICTO: Responde ÚNICAMENTE con un objeto JSON válido que cumpla con la estructura de LearningPathBundle. No agregues texto introductorio, saludos ni bloques markdown ```json fuera del JSON.
"""

# Contrato de salida de bundle-v2: la misma forma que los bloques de skeleton-v1 y node-v1 (valores enumerados con
# «|» y ejemplos de estructura), con los nombres de campo de LearningPathBundle. Una prueba lo compara con el JSON
# Schema, con los modelos Pydantic y con los enumerados de esos dos prompts (test_generation_prompt_contract.py).
BUNDLE_OUTPUT_CONTRACT = """{
  "bundle_id": "UUID del camino",
  "version": 1,
  "curriculum_metadata": {
    "title": "Título del camino",
    "subject": "MATHEMATICS | PHYSICS | CHEMISTRY | NATURAL_SCIENCES | TECHNOLOGY",
    "target_level": "EGB_SUPERIOR_8VO | EGB_SUPERIOR_9NO | EGB_SUPERIOR_10MO",
    "learning_objective": "Objetivo de aprendizaje (mínimo 10 caracteres).",
    "bloom_target": "REMEMBER | UNDERSTAND | APPLY | ANALYZE | EVALUATE | CREATE",
    "rag_source_references": ["CODIGO.DE.DESTREZA"]
  },
  "nodes": [
    {
      "node_id": "node_01",
      "title": "Título del nodo",
      "node_type": "STANDARD | REMEDIATION | ACCELERATION | CHECKPOINT",
      "bloom_level": "REMEMBER | UNDERSTAND | APPLY | ANALYZE | EVALUATE | CREATE",
      "concept_key": "clave_snake_case",
      "mastery_threshold": 0.7,
      "artifacts": [
        {
          "artifact_id": "art_01_01",
          "artifact_type": "THEORETICAL_EXPLANATION | CONTEXTUAL_ANALOGY | WORKED_EXAMPLE | PRACTICE_EXERCISE | FORMATIVE_ASSESSMENT | VIDEO_LESSON",
          "content_payload": {
            "text_content": "Contenido pedagógico completo (mínimo 10 caracteres).",
            "hints": ["Pista socrática no vacía."],
            "assessment_rubric": {
              "question_prompt": "Pregunta de evaluación.",
              "options": [
                {
                  "option_id": "opt_1",
                  "text": "Opción correcta.",
                  "is_correct": true,
                  "pedagogical_explanation": "Por qué es correcta."
                },
                {
                  "option_id": "opt_2",
                  "text": "Distractor.",
                  "is_correct": false,
                  "pedagogical_explanation": "Error conceptual que representa.",
                  "misconception_type": "ETIQUETA_DEL_ERROR"
                }
              ]
            },
            "static_templates": [
              {
                "template_id": "tpl_01",
                "feedback_category": "SOCRATIC_HINT | MISCONCEPTION_REMEDIATION | CORRECT_REINFORCEMENT | GENERAL_ENCOURAGEMENT",
                "raw_template_text": "Texto con {concept} y {guiding_question}.",
                "variables": ["concept", "guiding_question"]
              }
            ]
          }
        }
      ]
    }
  ],
  "edges": [
    {
      "source_node_id": "node_01",
      "target_node_id": "node_02",
      "edge_type": "PREREQUISITE | REMEDIATION_BRANCH | ACCELERATION_SHORTCUT",
      "trigger_condition": {"operator": "LT | LTE | GT | GTE | EQ", "mastery_value": 0.0}
    }
  ]
}"""

SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V2 = (
    SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V1
    + "\nCONTRATO DE SALIDA (estructura, no contenido):\n"
    + BUNDLE_OUTPUT_CONTRACT
    + "\n"
)
SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT = SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V2

_GENERATION_SYSTEM_PROMPTS = {
    PROMPT_VERSION_GENERATION_V1: SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V1,
    PROMPT_VERSION_GENERATION_V2: SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V2,
}

SYSTEM_REGENERATION_EDITOR_PROMPT = (
    """Eres un diseñador instruccional experto y pedagogo en didáctica de la matemática STEM para Educación General Básica Superior (estudiantes de 12 a 15 años en 8vo, 9no y 10mo de básica).

NO estás creando un camino de aprendizaje nuevo: estás corrigiendo la versión existente que se te entrega en <bundle_actual>. Tu única tarea es aplicar lo pedido en <instrucciones> y devolver ese mismo camino con ese cambio aplicado.

REGLAS OBLIGATORIAS DE EDICIÓN:
1. ALCANCE ESTRICTO: aplica únicamente el cambio pedido en <instrucciones>. No agregues nodos, artefactos, bloques, ejemplos, mejoras ni correcciones que nadie solicitó.
2. IDENTIFICADORES INMUTABLES: conserva exactamente los mismos valores de bundle_id, node_id, artifact_id, concept_key y block_id de la versión entregada. Nunca renombres ni reordenes nodos ni artefactos. Un bloque nuevo va sin `block_id`: el servidor lo asigna.
3. PRESERVACIÓN LITERAL: todo nodo, artefacto, bloque, campo o texto no implicado en <instrucciones> debe devolverse carácter por carácter idéntico al de <bundle_actual>.
4. INSTRUCCIÓN AMBIGUA: aplica la interpretación mínima y conservadora; ante la duda, no cambies nada fuera del alcance.
5. TAXONOMÍA DE BLOOM: mantén la coherencia de los niveles cognitivos ya presentes (REMEMBER, UNDERSTAND, APPLY, ANALYZE, EVALUATE, CREATE).
6. PREGUNTAS: si tocas una pregunta (el bloque QUESTION o la `assessment_rubric` de un artefacto sin bloques), usa entre 2 y 5 opciones y exactamente una correcta. En cada opción escribe `pedagogical_explanation` antes de `is_correct`. Cada distractor debe tener `misconception_type` y una explicación del error que representa.
7. PLANTILLAS ESTÁTICAS LOCALES: conserva en cada artefacto sus 'static_templates' parametrizadas con marcadores como {student_error}, {rule}, {guiding_question} y {concept} para el cliente móvil desconectado.
8. ANCLAJE CURRICULAR (RAG): si el cambio introduce contenido conceptual, básalo en los fragmentos curriculares provistos.
9. CUERPO POR BLOQUES: si un artefacto trae `content_payload.blocks`, edita sus bloques y no escribas `text_content`, `assessment_rubric`, `speech_text` ni `asset`: el servidor los deriva o los conserva. Un espacio MEDIA llega sin su archivo; devuélvelo con su `block_id` y el servidor le devuelve el archivo. Si un artefacto no trae `blocks`, edita su `text_content` y no le agregues bloques.
"""
    + BLOCK_KIND_RULES_V4
    + """
10. SECUENCIA POR TIPO: el servidor rechaza cualquier otra secuencia de bloques (`?` = opcional, `+` = una o más, `*` = cero o más).
"""
    + BLOCK_SEQUENCE_RULES
    + """
11. FORMATO DE SALIDA ESTRICTO: responde ÚNICAMENTE con el objeto JSON completo del LearningPathBundle (misma forma que <bundle_actual>), sin texto introductorio, saludos ni bloques markdown ```json.

CLASES DE BLOQUE:
"""
    + BLOCK_CATALOG_V4
    + "\n"
)

# Campos que el servidor deriva de los bloques o conserva por su cuenta: no viajan al editor.
_SERVER_OWNED_FIELDS = ("text_content", "assessment_rubric", "speech_text")


def regeneration_view(bundle: Dict[str, Any]) -> Dict[str, Any]:
    """
    Copia del bundle que recibe el editor en `<bundle_actual>`.

    En los artefactos con bloques quita los campos derivados (el servidor los vuelve a calcular y
    descartaría lo que el modelo escriba en ellos) y el `asset` de los espacios MEDIA (el modelo no puede
    escribirlo; `restore_media_assets` lo devuelve). Los artefactos sin bloques viajan completos.
    """
    view = copy.deepcopy(bundle)
    for node in view.get("nodes") or []:
        for artifact in node.get("artifacts") or []:
            content = artifact.get("content_payload")
            if not isinstance(content, dict) or not content.get("blocks"):
                continue
            for field in _SERVER_OWNED_FIELDS:
                content.pop(field, None)
            for block in content["blocks"]:
                if isinstance(block, dict):
                    block.pop("asset", None)
    return view


def _regeneration_few_shot_example() -> List[Dict[str, str]]:
    """
    Ejemplo Few-Shot de edición: muestra una versión anterior con bloques y su edición mínima, con los
    identificadores intactos y un bloque nuevo sin `block_id`. Se construye por copia para garantizar
    que solo difiere en lo pedido.
    """
    before = {
        "bundle_id": "a1b2c3d4-e5f6-4a5b-8c9d-0e1f2a3b4c5d",
        "version": 1,
        "curriculum_metadata": {
            "title": "Resolución de Ecuaciones Lineales en Q",
            "subject": "MATHEMATICS",
            "target_level": "EGB_SUPERIOR_9NO",
            "learning_objective": "Resolver problemas cotidianos mediante ecuaciones de primer grado con una incógnita en Q.",
            "bloom_target": "APPLY",
            "rag_source_references": ["MINEDUC-M.4.1.20"],
        },
        "nodes": [
            {
                "node_id": "node_01_balanza",
                "title": "La Igualdad como Balanza en Equilibrio",
                "node_type": "STANDARD",
                "bloom_level": "UNDERSTAND",
                "concept_key": "eq_linear_balance_concept",
                "mastery_threshold": 0.7,
                "artifacts": [
                    {
                        "artifact_id": "art_01_explicacion",
                        "artifact_type": "CONTEXTUAL_ANALOGY",
                        "content_payload": {
                            "blocks": [
                                {
                                    "kind": "TEXT",
                                    "block_id": "art_01_explicacion_b01",
                                    "role": "CONTEXT",
                                    "text": "En el mercado, la vendedora pone la fruta en un plato de la balanza y las pesas en el otro hasta que quedan a la misma altura.",
                                },
                                {
                                    "kind": "MEDIA",
                                    "block_id": "art_01_explicacion_b02",
                                    "media_kind": "IMAGE",
                                    "request": {
                                        "description": "Una balanza de dos platos en equilibrio, con fruta en un plato y pesas en el otro.",
                                        "purpose": "Mostrar que el equilibrio representa una igualdad.",
                                    },
                                    "accessibility": {
                                        "alt_text": "Balanza de mercado en equilibrio.",
                                        "long_description": "Un plato tiene fruta y el otro pesas; los dos platos están a la misma altura.",
                                    },
                                },
                                {
                                    "kind": "TEXT",
                                    "block_id": "art_01_explicacion_b03",
                                    "role": "EXPLANATION",
                                    "text": "Una ecuación funciona igual: lo que se quita o se agrega en un miembro debe hacerse también en el otro para conservar la igualdad.",
                                },
                            ],
                            "hints": ["Cualquier operación debe repetirse en ambos lados."],
                            "static_templates": [
                                {
                                    "template_id": "tpl_balanza",
                                    "feedback_category": "SOCRATIC_HINT",
                                    "raw_template_text": "Recuerda la analogía de la balanza: {rule}.",
                                    "variables": ["rule"],
                                }
                            ],
                        },
                    }
                ],
            },
            {
                "node_id": "node_02_despeje",
                "title": "Despeje de Incógnitas con Operaciones Inversas",
                "node_type": "STANDARD",
                "bloom_level": "APPLY",
                "concept_key": "eq_linear_transposition_rules",
                "mastery_threshold": 0.7,
                "artifacts": [
                    {
                        "artifact_id": "art_02_enunciado",
                        "artifact_type": "WORKED_EXAMPLE",
                        "content_payload": {
                            "blocks": [
                                {
                                    "kind": "TEXT",
                                    "block_id": "art_02_enunciado_b01",
                                    "role": "PROBLEM",
                                    "text": "Resuelve 3x - 5 = 16 aplicando primero el inverso aditivo y luego el inverso multiplicativo.",
                                },
                                {
                                    "kind": "STEPS",
                                    "block_id": "art_02_enunciado_b02",
                                    "steps": [
                                        {
                                            "label": "Anular el término independiente",
                                            "text": "Sumamos 5 en ambos miembros para conservar la igualdad.",
                                            "expression": "3x = 21",
                                        },
                                        {
                                            "label": "Despejar x",
                                            "text": "Dividimos ambos miembros entre 3.",
                                            "expression": "x = 7",
                                        },
                                    ],
                                    "final_answer": "x = 7",
                                },
                            ],
                            "hints": ["Anula el término independiente antes de dividir."],
                            "static_templates": [
                                {
                                    "template_id": "tpl_despeje",
                                    "feedback_category": "CORRECT_REINFORCEMENT",
                                    "raw_template_text": "Aplicaste con precisión {rule} para despejar {concept}.",
                                    "variables": ["rule", "concept"],
                                }
                            ],
                        },
                    }
                ],
            },
        ],
        "edges": [
            {"source_node_id": "node_01_balanza", "target_node_id": "node_02_despeje", "edge_type": "PREREQUISITE"}
        ],
    }

    after = json.loads(json.dumps(before))
    blocks = after["nodes"][1]["artifacts"][0]["content_payload"]["blocks"]
    blocks[0]["text"] = (
        "En la feria del pueblo se vendieron 16 fundas de maíz: 3 por cada canasta, menos 5 que se regalaron. "
        "Plantea y resuelve la ecuación 3x - 5 = 16 para hallar cuántas canastas hubo."
    )
    blocks.append(
        {
            "kind": "TEXT",
            "role": "COMMON_MISTAKE",
            "text": "Un error frecuente es restar 5 en ambos miembros: se obtiene 3x = 11 y la igualdad original deja de cumplirse.",
        }
    )

    user = (
        "<bundle_actual>\n"
        f"{json.dumps(before, ensure_ascii=False)}\n"
        "</bundle_actual>\n\n"
        "<instrucciones>\n"
        "En 'art_02_enunciado' cambia el problema por uno del contexto agrario local y agrega al final un error "
        "frecuente. No modifiques ningún otro nodo, artefacto, bloque, identificador ni texto.\n"
        "</instrucciones>"
    )
    return [
        {"role": "user", "content": user},
        {"role": "assistant", "content": json.dumps(after, ensure_ascii=False)},
    ]


FEW_SHOT_MATH_BLOOM_EXAMPLES = [
    {
        "role": "user",
        "content": "Genera un camino de aprendizaje sobre 'Ecuaciones de Primer Grado con una Incógnita en Q' para 9no EGB Superior, nivel objetivo APPLY."
    },
    {
        "role": "assistant",
        "content": json.dumps({
            "bundle_id": "a1b2c3d4-e5f6-4a5b-8c9d-0e1f2a3b4c5d",
            "version": 1,
            "curriculum_metadata": {
                "title": "Resolución de Ecuaciones Lineales en Q",
                "subject": "MATHEMATICS",
                "target_level": "EGB_SUPERIOR_9NO",
                "learning_objective": "Resolver problemas cotidianos mediante ecuaciones de primer grado con una incógnita en Q aplicando propiedades de la igualdad.",
                "bloom_target": "APPLY",
                "rag_source_references": ["MINEDUC-M.4.1.20"]
            },
            "nodes": [
                {
                    "node_id": "node_01_concept",
                    "title": "La Igualdad como Balanza en Equilibrio",
                    "node_type": "STANDARD",
                    "bloom_level": "UNDERSTAND",
                    "concept_key": "eq_linear_balance_concept",
                    "mastery_threshold": 0.7,
                    "artifacts": [
                        {
                            "artifact_id": "art_01_explanation",
                            "artifact_type": "CONTEXTUAL_ANALOGY",
                            "content_payload": {
                                "text_content": "Imagina una balanza antigua de dos platos en perfecto equilibrio. Si en el plato izquierdo tienes una caja misteriosa con x manzanas más 3 manzanas sueltas, y en el plato derecho tienes 8 manzanas, la balanza dice x + 3 = 8. Para saber cuántas manzanas hay en la caja sin desequilibrar la balanza, debes quitar 3 manzanas de ambos platos al mismo tiempo: x + 3 - 3 = 8 - 3, lo que resulta en x = 5.",
                                "hints": [
                                    "Recuerda que una igualdad matemática es como una balanza.",
                                    "Cualquier operación que hagas en el lado izquierdo debes repetirla exactamente en el lado derecho."
                                ],
                                "static_templates": [
                                    {
                                        "template_id": "tpl_balance_01",
                                        "feedback_category": "MISCONCEPTION_REMEDIATION",
                                        "raw_template_text": "Observamos que elegiste {student_error}. Recuerda la analogía de la balanza: {rule}. ¿Qué pasaría con el equilibrio si aplicas {guiding_question}?",
                                        "variables": ["student_error", "rule", "guiding_question"]
                                    }
                                ]
                            }
                        }
                    ]
                },
                {
                    "node_id": "node_02_practice",
                    "title": "Despeje de Incógnitas con Operaciones Inversas",
                    "node_type": "STANDARD",
                    "bloom_level": "APPLY",
                    "concept_key": "eq_linear_transposition_rules",
                    "mastery_threshold": 0.7,
                    "artifacts": [
                        {
                            "artifact_id": "art_02_assessment",
                            "artifact_type": "FORMATIVE_ASSESSMENT",
                            "content_payload": {
                                "text_content": "Resuelve la siguiente ecuación en los números racionales: 3x - 5 = 16. ¿Cuál es el valor de x?",
                                "hints": [
                                    "Primero anula el término independiente (-5) aplicando su inverso aditivo (+5) a ambos lados.",
                                    "Luego despeja la incógnita dividiendo ambos lados para el coeficiente 3."
                                ],
                                "assessment_rubric": {
                                    "question_prompt": "¿Cuál es el valor correcto de x en 3x - 5 = 16?",
                                    "options": [
                                        {
                                            "option_id": "opt_correct",
                                            "text": "x = 7",
                                            "is_correct": True,
                                            "pedagogical_explanation": "Correcto: 3x = 16 + 5 = 21, y dividiendo para 3 obtenemos x = 21 / 3 = 7."
                                        },
                                        {
                                            "option_id": "opt_transp_err",
                                            "text": "x = 11/3",
                                            "is_correct": False,
                                            "pedagogical_explanation": "Restaste 5 en lugar de sumarlo al pasar al otro lado (16 - 5 = 11).",
                                            "misconception_type": "SIGN_CHANGE_TRANSPOSITION_ERROR"
                                        },
                                        {
                                            "option_id": "opt_inv_op_err",
                                            "text": "x = 18",
                                            "is_correct": False,
                                            "pedagogical_explanation": "Sumaste 5 obteniendo 21, pero restaste 3 en lugar de dividir (21 - 3 = 18).",
                                            "misconception_type": "INVERSE_OPERATION_ERROR"
                                        }
                                    ]
                                },
                                "static_templates": [
                                    {
                                        "template_id": "tpl_solve_transp",
                                        "feedback_category": "MISCONCEPTION_REMEDIATION",
                                        "raw_template_text": "Notamos que obtuviste {student_error}. Recuerda la regla fundamental: {rule}. Te sugerimos revisar {guiding_question}.",
                                        "variables": ["student_error", "rule", "guiding_question"]
                                    },
                                    {
                                        "template_id": "tpl_solve_correct",
                                        "feedback_category": "CORRECT_REINFORCEMENT",
                                        "raw_template_text": "¡Excelente deducción! Aplicaste con precisión {rule} y lograste despejar {concept}.",
                                        "variables": ["rule", "concept"]
                                    }
                                ]
                            }
                        }
                    ]
                }
            ],
            "edges": [
                {
                    "source_node_id": "node_01_concept",
                    "target_node_id": "node_02_practice",
                    "edge_type": "PREREQUISITE"
                }
            ]
        })
    }
]


def build_generation_messages(
    subject: str,
    grade_level: str,
    learning_objective: str,
    bloom_target: str,
    rag_context: Dict[str, Any],
    teacher_reference_text: str = "",
    teacher_instructions: str = "",
    requested_artifact_types: Optional[List[str]] = None,
    prompt_version: Optional[str] = None,
) -> List[Dict[str, str]]:
    """
    Construye la lista de mensajes (System, Few-Shot y User) para enviar a la API de DeepSeek.
    `teacher_reference_text` es material de referencia aportado por el docente (contexto de apoyo,
    subordinado al anclaje curricular oficial), `teacher_instructions` son observaciones de una
    revisión previa que solicitó regeneración y `requested_artifact_types` son los tipos de artefacto
    que el docente desea (paso 4 del asistente, D-04). `prompt_version` elige el prompt de sistema registrado
    (`bundle-v2` si no se indica); el ejemplo y el mensaje de usuario son los mismos en las dos versiones.
    """
    version = prompt_version or PROMPT_VERSION_GENERATION
    if version not in _GENERATION_SYSTEM_PROMPTS:
        raise ValueError(
            f"Versión de prompt de generación desconocida: '{version}'. "
            f"Disponibles: {', '.join(GENERATION_PROMPT_VERSIONS)}."
        )

    retrieved_text = "\n\n".join([
        f"--- Fragmento {i+1} [{f['curriculum_standard_code']}] ({f['official_source']}) ---\n"
        f"Contenido: {f['content_text']}\n"
        f"Errores Comunes: {json.dumps(f.get('documented_misconceptions', []))}"
        for i, f in enumerate(rag_context.get("retrieved_fragments", []))
    ])

    teacher_block = format_teacher_reference(teacher_reference_text)
    if teacher_instructions:
        teacher_block += (
            "INSTRUCCIONES DEL DOCENTE TRAS LA REVISIÓN DE LA VERSIÓN ANTERIOR (aplícalas obligatoriamente):\n"
            f"{teacher_instructions}\n\n"
        )

    artifact_types_line = ""
    if requested_artifact_types:
        artifact_types_line = (
            "Tipos de artefacto solicitados por el docente: "
            f"{', '.join(requested_artifact_types)}\n"
        )

    user_query = f"""OBJETIVO PEDAGÓGICO SOLICITADO:
Área: {subject}
Nivel: {grade_level}
Nivel de Bloom Objetivo: {bloom_target}
Objetivo de Aprendizaje: {learning_objective}
{artifact_types_line}
FRAGMENTOS CURRICULARES VERIFICADOS (RAG):
{retrieved_text if retrieved_text else "Sin fragmentos específicos; usar currículo nacional oficial de EGB Superior."}

{teacher_block}Genera un camino de aprendizaje adaptativo completo (de al menos 3 a 5 nodos pedagógicos: explicaciones, analogías, ejemplos y evaluaciones formativas con distractores diagnosticados) en formato JSON conforme al esquema LearningPathBundle."""

    messages = [
        {"role": "system", "content": _GENERATION_SYSTEM_PROMPTS[version]}
    ]
    
    # Inyectar ejemplos Few-Shot
    messages.extend(FEW_SHOT_MATH_BLOOM_EXAMPLES)
    
    # Inyectar solicitud del usuario
    messages.append({"role": "user", "content": user_query})
    
    return messages


def build_regeneration_messages(
    current_bundle: Dict[str, Any],
    teacher_instructions: str,
    subject: str,
    grade_level: str,
    learning_objective: str,
    bloom_target: str,
    rag_context: Dict[str, Any],
    teacher_reference_text: str = "",
    requested_artifact_types: Optional[List[str]] = None,
    scope_note: str = "",
) -> List[Dict[str, str]]:
    """
    Construye los mensajes para **editar** la versión vigente de un camino (D-07), no para crearlo.

    Diferencia clave con `build_generation_messages`: la versión actual viaja en `<bundle_actual>` y las
    instrucciones del docente van **al final** del mensaje de usuario, para maximizar su obediencia; los
    datos largos (RAG, material de referencia y bundle) van primero. `scope_note` describe el ámbito
    cuando la edición se limita a un subgrafo (fase 3): en ese caso `<bundle_actual>` contiene solo los
    nodos del ámbito y la respuesta debe contener únicamente ese mismo conjunto.

    La mitigación es de prompt: no garantiza la invariancia por sí sola; en modo acotado la garantía la
    aporta el empalme determinista del servidor (ver `prototypes/teacher_web_portal/FINDINGS-regeneration.md`).
    """
    retrieved_text = "\n\n".join([
        f"--- Fragmento {i+1} [{f['curriculum_standard_code']}] ({f['official_source']}) ---\n"
        f"Contenido: {f['content_text']}\n"
        f"Errores Comunes: {json.dumps(f.get('documented_misconceptions', []))}"
        for i, f in enumerate(rag_context.get("retrieved_fragments", []))
    ])

    teacher_block = ""
    if teacher_reference_text:
        teacher_block = (
            "MATERIAL DE REFERENCIA DEL DOCENTE (contexto de apoyo; si contradice los fragmentos "
            "curriculares oficiales, prevalecen estos últimos):\n"
            f"{teacher_reference_text[:6000]}\n\n"
        )

    artifact_types_line = ""
    if requested_artifact_types:
        artifact_types_line = (
            "Tipos de artefacto solicitados por el docente: "
            f"{', '.join(requested_artifact_types)}\n"
        )

    # JSON compacto y sin campos derivados (`regeneration_view`): menos tokens en cada regeneración.
    bundle_json = json.dumps(regeneration_view(current_bundle), ensure_ascii=False)

    user_query = f"""OBJETIVO PEDAGÓGICO (contexto del camino que vas a editar):
Área: {subject}
Nivel: {grade_level}
Nivel de Bloom Objetivo: {bloom_target}
Objetivo de Aprendizaje: {learning_objective}
{artifact_types_line}
FRAGMENTOS CURRICULARES VERIFICADOS (RAG):
{retrieved_text if retrieved_text else "Sin fragmentos específicos; usar currículo nacional oficial de EGB Superior."}

{teacher_block}{scope_note}<bundle_actual>
{bundle_json}
</bundle_actual>

<instrucciones>
{teacher_instructions}
</instrucciones>"""

    messages = [
        {"role": "system", "content": SYSTEM_REGENERATION_EDITOR_PROMPT}
    ]
    messages.extend(_regeneration_few_shot_example())
    messages.append({"role": "user", "content": user_query})
    return messages
