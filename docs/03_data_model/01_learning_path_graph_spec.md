# Especificación del Modelo de Datos: Grafo de Caminos de Aprendizaje y Artefactos Educativos (VP-04)

El presente documento especifica formalmente el modelo conceptual, lógico y físico del **Grafo de Caminos de Aprendizaje STEM** y de los **Artefactos Educativos**, integrando los niveles cognitivos de la **Taxonomía de Bloom**, el anclaje curricular y el catálogo de plantillas estáticas previamente validadas, en concordancia con 01_PROPUESTA.md y los requerimientos del sistema.

---

## 1. Modelo Conceptual del Grafo de Aprendizaje (Learning Path DAG)

Un camino de aprendizaje se formaliza matemáticamente como un **Grafo Acíclico Dirigido (DAG)** $G = (V, E)$, donde:
- $V = \{v_1, v_2, \dots, v_n\}$ representa el conjunto finito de **Nodos de Aprendizaje** (*Learning Nodes*).
- $E \subseteq V \times V$ representa el conjunto de **Aristas Dirigidas de Dependencia Pedagógica** (*Prerequisite Edges*), donde un par ordenado $(u, v) \in E$ indica que el nodo $u$ es un prerrequisito obligatorio o recomendado antes de habilitar el nodo $v$.
- La propiedad de aciclicidad ($\nexists$ camino dirigido de $v_i$ a $v_i$) garantiza la progresión pedagógica estructurada sin bucles infinitos no controlados.

### 1.1 Tipología de Nodos ($V$)
Cada nodo $v \in V$ se clasifica en una de las siguientes categorías estructurales:
1. **`STANDARD` (Nodo Curricular Estándar):** Contenido medular correspondiente a la planificación para Educación General Básica Superior (EGB Superior).
2. **`REMEDIATION` (Sub-nodo de Remediación):** Nodo de refuerzo inyectado o desbloqueado cuando el estudiante evidencia un fallo recurrente o falta de dominio en el nodo estándar precedente. Presenta explicaciones alternativas y analogías cotidianas.
3. **`ACCELERATION` (Nodo de Aceleración / Profundización):** Bifurcación optativa para estudiantes que demuestran dominio sobresaliente e inmediato, permitiendo profundizar o avanzar a niveles de abstracción superiores.
4. **`CHECKPOINT` (Hito de Evaluación Sumativa / Consolidación):** Nodo integrador que evalúa de forma holística las competencias adquiridas en un bloque temático.

### 1.2 Niveles Cognitivos de la Taxonomía de Bloom
Cada nodo y artefacto educativo está formalmente etiquetado con un nivel cognitivo de Bloom:
- `REMEMBER` (Recordar): Reconocimiento y memorización de conceptos básicos, fórmulas o definiciones.
- `UNDERSTAND` (Comprender): Explicación de ideas o conceptos, interpretación de fenómenos con palabras propias.
- `APPLY` (Aplicar): Uso de la información en situaciones nuevas, resolución de problemas numéricos o ejercicios guiados.
- `ANALYZE` (Analizar): Descomposición del problema en partes, identificación de causas y relaciones causales.
- `EVALUATE` (Evaluar): Justificación de posturas, detección de errores conceptuales en un procedimiento ajeno.
- `CREATE` (Crear): Combinación de elementos para formular soluciones novedosas o diseñar modelos STEM.

---

## 2. Diagrama del Grafo de Aprendizaje STEM (Ejemplo EGB Superior)

A continuación se ilustra un camino de aprendizaje adaptativo para el área de Ciencias Naturales / Física en EGB Superior (*Fuerza y Leyes del Movimiento*):

```mermaid
flowchart TD
    classDef standard fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef remediation fill:#fff3e0,stroke:#f57c00,stroke-width:2px,stroke-dasharray: 5 5;
    classDef acceleration fill:#e8f5e9,stroke:#388e3c,stroke-width:2px;
    classDef checkpoint fill:#f3e5f5,stroke:#7b1fa2,stroke-width:3px;

    N1["<b>N-01: Concepto de Fuerza</b><br/><i>Bloom: REMEMBER</i>"]:::standard
    N2["<b>N-02: Primera Ley de Newton (Inercia)</b><br/><i>Bloom: UNDERSTAND</i>"]:::standard
    
    R1["<b>R-02A: Remediación Inercia</b><br/><i>Analogía: Frenado en autobús</i><br/><i>Bloom: UNDERSTAND</i>"]:::remediation
    
    N3["<b>N-03: Segunda Ley (F = m · a)</b><br/><i>Bloom: APPLY</i>"]:::standard
    
    R2["<b>R-03A: Remediación F = m · a</b><br/><i>Cálculos con masa constante</i><br/><i>Bloom: APPLY</i>"]:::remediation
    
    A1["<b>A-03B: Aceleración Fricción y Masa</b><br/><i>Problemas combinados</i><br/><i>Bloom: ANALYZE</i>"]:::acceleration
    
    N4["<b>N-04: Checkpoint Leyes de Newton</b><br/><i>Evaluación Formativa Integradora</i><br/><i>Bloom: EVALUATE</i>"]:::checkpoint

    N1 --> N2
    N2 -->|Fallo Dominio < 0.7| R1
    R1 -->|Dominio Aprobado| N3
    N2 -->|Dominio >= 0.7| N3
    N3 -->|Fallo Dominio < 0.7| R2
    R2 -->|Dominio Aprobado| N4
    N3 -->|Dominio >= 0.7| N4
    N3 -->|Dominio >= 0.95| A1
    A1 --> N4
```

---

## 3. Estructura de los Artefactos Educativos

Cada nodo $v \in V$ contiene uno o más **Artefactos Educativos** generados por el LLM en la nube mediante RAG curricular y Few-Shot prompting, estructurados bajo los siguientes tipos:

1. **`THEORETICAL_EXPLANATION` (Explicación Teórica):**
   - Marco conceptual riguroso pero accesible a lenguaje de EGB Superior.
   - Párrafos cortos con énfasis visual, vocabulario clave y conexión con fenómenos del entorno rural o cotidiano.
2. **`CONTEXTUAL_ANALOGY` (Analogía Contextual):**
   - Comparación didáctica que traduce el principio abstracto STEM a una situación práctica (ej. agricultura, transporte local, juegos tradicionales).
3. **`WORKED_EXAMPLE` (Ejemplo Resuelto Paso a Paso):**
   - Planteamiento del problema, desglose en pasos analíticos secuenciales con justificación de cada operación y conclusión clara.
4. **`PRACTICE_EXERCISE` (Ejercicio Práctico Guiado):**
   - Enunciado interactivo con pistas socráticas graduadas (hints) que se revelan solo ante solicitud del estudiante.
5. **`FORMATIVE_ASSESSMENT` (Evaluación Formativa):**
   - Ítem de opción múltiple o respuesta breve estructurada.
   - Opciones con **distractores pedagógicamente justificados**: cada distractor modela un error conceptual o sesgo común (*misconception*), permitiendo al motor de adaptación diagnosticar la raíz del fallo.
6. **`STATIC_TEMPLATE_CATALOG` (Plantillas Estáticas Validadas):**
   - Textos estructurados y parametrizados diseñados por docentes y validados previamente.
   - Utilizados para el modo de **degradación controlada** (offline directo o reformulación restringida con `llama.cpp`).

---

## 4. Esquema Formal JSON Schema (Borrador 2020-12)

A continuación se define el contrato formal completo para la serialización y empaquetado del Grafo de Aprendizaje y sus Artefactos Educativos (`learning_path_bundle.json`).

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://thesis.edu/schemas/learning_path_bundle.json",
  "title": "LearningPathBundle",
  "description": "Esquema formal de un paquete completo de camino de aprendizaje adaptativo STEM con artefactos y plantillas para distribución y consumo offline.",
  "type": "object",
  "required": [
    "bundle_id",
    "version",
    "curriculum_metadata",
    "nodes",
    "edges"
  ],
  "properties": {
    "bundle_id": {
      "type": "string",
      "format": "uuid",
      "description": "Identificador único global del camino de aprendizaje."
    },
    "version": {
      "type": "integer",
      "minimum": 1,
      "description": "Versión secuencial del bundle para control de sincronización."
    },
    "curriculum_metadata": {
      "type": "object",
      "required": ["title", "subject", "target_level", "learning_objective", "bloom_target"],
      "properties": {
        "title": { "type": "string", "minLength": 3 },
        "subject": { "type": "string", "enum": ["MATHEMATICS", "PHYSICS", "CHEMISTRY", "NATURAL_SCIENCES", "TECHNOLOGY"] },
        "target_level": { "type": "string", "enum": ["EGB_SUPERIOR_8VO", "EGB_SUPERIOR_9NO", "EGB_SUPERIOR_10MO"] },
        "learning_objective": { "type": "string", "minLength": 10 },
        "bloom_target": { 
          "type": "string", 
          "enum": ["REMEMBER", "UNDERSTAND", "APPLY", "ANALYZE", "EVALUATE", "CREATE"] 
        },
        "rag_source_references": {
          "type": "array",
          "items": { "type": "string" },
          "description": "Identificadores de fragmentos curriculares utilizados en la nube para anclar la generación."
        }
      }
    },
    "nodes": {
      "type": "array",
      "minItems": 1,
      "items": {
        "$ref": "#/$defs/LearningNode"
      }
    },
    "edges": {
      "type": "array",
      "items": {
        "$ref": "#/$defs/LearningEdge"
      }
    }
  },
  "$defs": {
    "LearningNode": {
      "type": "object",
      "required": ["node_id", "title", "node_type", "bloom_level", "concept_key", "artifacts"],
      "properties": {
        "node_id": { "type": "string", "pattern": "^[A-Za-z0-9_-]+$" },
        "title": { "type": "string" },
        "node_type": { "type": "string", "enum": ["STANDARD", "REMEDIATION", "ACCELERATION", "CHECKPOINT"] },
        "bloom_level": { "type": "string", "enum": ["REMEMBER", "UNDERSTAND", "APPLY", "ANALYZE", "EVALUATE", "CREATE"] },
        "concept_key": { "type": "string", "description": "Clave única del concepto evaluado en la matriz de dominio cognitivo." },
        "mastery_threshold": { 
          "type": "number", 
          "minimum": 0.0, 
          "maximum": 1.0, 
          "default": 0.7,
          "description": "Umbral mínimo de dominio requerido para considerar el nodo aprobado."
        },
        "artifacts": {
          "type": "array",
          "minItems": 1,
          "items": {
            "$ref": "#/$defs/EducationalArtifact"
          }
        }
      }
    },
    "LearningEdge": {
      "type": "object",
      "required": ["source_node_id", "target_node_id", "edge_type"],
      "properties": {
        "source_node_id": { "type": "string" },
        "target_node_id": { "type": "string" },
        "edge_type": { 
          "type": "string", 
          "enum": ["PREREQUISITE", "REMEDIATION_BRANCH", "ACCELERATION_SHORTCUT"] 
        },
        "trigger_condition": {
          "anyOf": [
            {
              "type": "object",
              "properties": {
                "operator": { "type": "string", "enum": ["LT", "LTE", "GT", "GTE", "EQ"] },
                "mastery_value": { "type": "number", "minimum": 0.0, "maximum": 1.0 }
              },
              "required": ["operator", "mastery_value"]
            },
            { "type": "null" }
          ]
        }
      }
    },
    "EducationalArtifact": {
      "type": "object",
      "required": ["artifact_id", "artifact_type", "content_payload"],
      "properties": {
        "artifact_id": { "type": "string", "pattern": "^[A-Za-z0-9_-]+$" },
        "artifact_type": { 
          "type": "string", 
          "enum": [
            "THEORETICAL_EXPLANATION", 
            "CONTEXTUAL_ANALOGY", 
            "WORKED_EXAMPLE", 
            "PRACTICE_EXERCISE", 
            "FORMATIVE_ASSESSMENT",
            "VIDEO_LESSON"
          ] 
        },
        "origin": {
          "type": "string",
          "enum": ["AI_GENERATED", "TEACHER_EDITED", "TEACHER_MANUAL"]
        },
        "content_payload": {
          "type": "object",
          "required": ["text_content"],
          "properties": {
            "text_content": { "type": "string" },
            "hints": {
              "type": "array",
              "items": { "type": "string" }
            },
            "assessment_rubric": {
              "anyOf": [
                { "$ref": "#/$defs/AssessmentRubric" },
                { "type": "null" }
              ]
            },
            "static_templates": {
              "type": "array",
              "items": {
                "$ref": "#/$defs/StaticFeedbackTemplate"
              },
              "description": "Plantillas predefinidas validadas para fallback o reformulación local con llama.cpp."
            },
            "feedback_variables": {
              "anyOf": [
                { "$ref": "#/$defs/FeedbackVariables" },
                { "type": "null" }
              ],
              "description": "Valores de {rule}, {guiding_question} y {concept} para las plantillas de este artefacto (ADR-018)."
            },
            "rich_content": {
              "anyOf": [
                { "$ref": "#/$defs/CartesianPlotSpec" },
                { "type": "null" }
              ],
              "description": "Visualización interactiva declarativa opcional. El texto sigue siendo obligatorio."
            },
            "blocks": {
              "anyOf": [
                {
                  "type": "array",
                  "minItems": 1,
                  "maxItems": 12,
                  "items": { "$ref": "#/$defs/ArtifactBlock" }
                },
                { "type": "null" }
              ],
              "description": "Cuerpo como secuencia ordenada de bloques (ADR-014). Si existe, el servidor deriva de él text_content y assessment_rubric."
            },
            "speech_text": {
              "type": ["string", "null"],
              "minLength": 1,
              "description": "Texto para lectura en voz alta, derivado por el servidor al empaquetar (ADR-014)."
            }
          }
        }
      }
    },
    "AssessmentRubric": {
      "type": "object",
      "required": ["question_prompt", "options"],
      "properties": {
        "question_prompt": { "type": "string" },
        "options": {
          "type": "array",
          "minItems": 2,
          "maxItems": 5,
          "items": {
            "type": "object",
            "required": ["option_id", "text", "is_correct", "pedagogical_explanation"],
            "properties": {
              "option_id": { "type": "string" },
              "text": { "type": "string" },
              "is_correct": { "type": "boolean" },
              "pedagogical_explanation": { "type": "string" },
              "misconception_type": { 
                "type": ["string", "null"],
                "description": "Tipo de error conceptual diagnosticado si el estudiante elige esta opción."
              },
              "error_summary": {
                "type": ["string", "null"],
                "minLength": 1,
                "description": "Frase breve que completa {student_error} en las plantillas (solo en distractores; ADR-018)."
              }
            }
          }
        }
      }
    },
    "FeedbackVariables": {
      "type": "object",
      "additionalProperties": false,
      "description": "Valores aprobados por el docente para los marcadores de las plantillas (ADR-018).",
      "properties": {
        "rule": { "type": ["string", "null"], "minLength": 1 },
        "guiding_question": { "type": ["string", "null"], "minLength": 1 },
        "concept": { "type": ["string", "null"], "minLength": 1 }
      }
    },
    "StaticFeedbackTemplate": {
      "type": "object",
      "required": ["template_id", "feedback_category", "raw_template_text", "variables"],
      "properties": {
        "template_id": { "type": "string" },
        "feedback_category": { 
          "type": "string", 
          "enum": ["CORRECT_REINFORCEMENT", "MISCONCEPTION_REMEDIATION", "SOCRATIC_HINT", "GENERAL_ENCOURAGEMENT"] 
        },
        "raw_template_text": { 
          "type": "string",
          "description": "Texto plantilla validado con marcadores. Ej: 'Has relacionado {concept} con {error}. Recuerda que {rule}. ¿Qué pasaría si {guiding_question}?'"
        },
        "variables": {
          "type": "array",
          "items": { "type": "string" }
        }
      }
    },
    "LinearSeries": {
      "type": "object",
      "additionalProperties": false,
      "required": ["label", "slope", "intercept"],
      "properties": {
        "label": { "type": "string", "minLength": 1, "maxLength": 80 },
        "slope": { "type": "number" },
        "intercept": { "type": "number" }
      },
      "description": "Serie lineal y = slope*x + intercept. No admite expresiones ni código."
    },
    "RichContentAccessibility": {
      "type": "object",
      "additionalProperties": false,
      "required": ["alt_text", "long_description"],
      "properties": {
        "alt_text": { "type": "string", "minLength": 10, "maxLength": 300 },
        "long_description": { "type": "string", "minLength": 20, "maxLength": 1200 }
      }
    },
    "CartesianPlotSpec": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "x_min", "x_max", "y_min", "y_max", "x_label", "y_label", "series", "accessibility"
      ],
      "properties": {
        "kind": { "type": "string", "enum": ["CARTESIAN_PLOT"], "default": "CARTESIAN_PLOT" },
        "spec_version": { "type": "integer", "minimum": 1, "default": 1 },
        "x_min": { "type": "number" },
        "x_max": { "type": "number" },
        "y_min": { "type": "number" },
        "y_max": { "type": "number" },
        "x_label": { "type": "string", "minLength": 1, "maxLength": 40 },
        "y_label": { "type": "string", "minLength": 1, "maxLength": 40 },
        "series": {
          "type": "array",
          "minItems": 1,
          "maxItems": 3,
          "items": { "$ref": "#/$defs/LinearSeries" }
        },
        "interactive": { "type": "boolean", "default": true },
        "accessibility": { "$ref": "#/$defs/RichContentAccessibility" }
      },
      "description": "Gráfica cartesiana declarativa de funciones lineales (RF-28). Las restricciones cruzadas de rango las valida Pydantic."
    },
    "NumberLinePoint": {
      "type": "object",
      "additionalProperties": false,
      "required": ["value", "label"],
      "properties": {
        "value": { "type": "number" },
        "label": { "type": "string", "minLength": 1, "maxLength": 40 },
        "filled": { "type": "boolean", "default": true }
      }
    },
    "NumberLineInterval": {
      "type": "object",
      "additionalProperties": false,
      "required": ["start", "end"],
      "properties": {
        "start": { "type": "number" },
        "end": { "type": "number" },
        "start_open": { "type": "boolean", "default": false },
        "end_open": { "type": "boolean", "default": false },
        "unbounded_start": {
          "type": "boolean",
          "default": false,
          "description": "El intervalo sigue hacia la izquierda más allá de la recta; start es igual a x_min (B-D16)."
        },
        "unbounded_end": {
          "type": "boolean",
          "default": false,
          "description": "El intervalo sigue hacia la derecha más allá de la recta; end es igual a x_max (B-D16)."
        },
        "label": { "type": ["string", "null"], "minLength": 1, "maxLength": 40 }
      }
    },
    "NumberLineJump": {
      "type": "object",
      "additionalProperties": false,
      "required": ["start", "end", "label"],
      "properties": {
        "start": { "type": "number" },
        "end": { "type": "number" },
        "label": { "type": "string", "minLength": 1, "maxLength": 40 }
      }
    },
    "NumberLineSpec": {
      "type": "object",
      "additionalProperties": false,
      "required": ["kind", "x_min", "x_max", "tick_step", "accessibility"],
      "properties": {
        "kind": { "const": "NUMBER_LINE" },
        "spec_version": { "type": "integer", "minimum": 1, "default": 1 },
        "x_min": { "type": "number" },
        "x_max": { "type": "number" },
        "tick_step": { "type": "number", "exclusiveMinimum": 0 },
        "points": { "type": "array", "maxItems": 8, "items": { "$ref": "#/$defs/NumberLinePoint" } },
        "intervals": { "type": "array", "maxItems": 4, "items": { "$ref": "#/$defs/NumberLineInterval" } },
        "jumps": { "type": "array", "maxItems": 4, "items": { "$ref": "#/$defs/NumberLineJump" } },
        "accessibility": { "$ref": "#/$defs/RichContentAccessibility" }
      },
      "description": "Recta numérica (ADR-014 §6). Pydantic valida las restricciones cruzadas: x_min < x_max, a lo sumo 40 marcas, valores dentro de la recta, extremos de intervalo ordenados y al menos un elemento marcado."
    },
    "SimulationParameter": {
      "type": "object",
      "additionalProperties": false,
      "required": ["name", "value"],
      "properties": {
        "name": { "type": "string", "enum": ["mass_kg", "force_n", "object_density_g_cm3", "fluid_density_g_cm3"] },
        "value": { "type": "number" },
        "adjustable": { "type": "boolean", "default": true }
      }
    },
    "SimulationSpec": {
      "type": "object",
      "additionalProperties": false,
      "required": ["kind", "template", "parameters", "accessibility"],
      "properties": {
        "kind": { "const": "SIMULATION" },
        "spec_version": { "type": "integer", "minimum": 1, "default": 1 },
        "template": { "type": "string", "enum": ["NEWTON_SECOND_LAW", "DENSITY_FLOAT_SINK"] },
        "parameters": { "type": "array", "minItems": 2, "maxItems": 2, "items": { "$ref": "#/$defs/SimulationParameter" } },
        "accessibility": { "$ref": "#/$defs/RichContentAccessibility" }
      },
      "description": "Simulación de plantilla cerrada (ADR-014 §6). Rangos físicos: NEWTON_SECOND_LAW mass_kg 0.1–100 y force_n 0–500; DENSITY_FLOAT_SINK object_density_g_cm3 0.1–20 y fluid_density_g_cm3 0.5–14. Pydantic exige los dos parámetros de la plantilla y su rango."
    },
    "DiagramNode": {
      "type": "object",
      "additionalProperties": false,
      "required": ["key", "label", "shape"],
      "properties": {
        "key": { "type": "string", "pattern": "^[A-Za-z0-9_-]{1,20}$" },
        "label": { "type": "string", "minLength": 1, "maxLength": 120 },
        "shape": { "type": "string", "enum": ["START", "STEP", "DECISION", "END"] }
      }
    },
    "DiagramEdge": {
      "type": "object",
      "additionalProperties": false,
      "required": ["source", "target"],
      "properties": {
        "source": { "type": "string" },
        "target": { "type": "string" },
        "label": { "type": ["string", "null"], "minLength": 1, "maxLength": 80 }
      }
    },
    "BlockDiagramSpec": {
      "type": "object",
      "additionalProperties": false,
      "required": ["kind", "layout", "nodes", "edges", "accessibility"],
      "properties": {
        "kind": { "const": "BLOCK_DIAGRAM" },
        "spec_version": { "type": "integer", "minimum": 1, "default": 1 },
        "layout": { "type": "string", "enum": ["CHAIN", "CYCLE", "BRANCH"] },
        "nodes": { "type": "array", "minItems": 2, "maxItems": 10, "items": { "$ref": "#/$defs/DiagramNode" } },
        "edges": { "type": "array", "minItems": 1, "maxItems": 14, "items": { "$ref": "#/$defs/DiagramEdge" } },
        "accessibility": { "$ref": "#/$defs/RichContentAccessibility" }
      },
      "description": "Diagrama de bloques (ADR-014 §6). Pydantic valida claves únicas, flechas resueltas sin lazos ni repetidas, CHAIN en una sola línea, CYCLE como un único ciclo por todos los nodos y BRANCH acíclico con un nodo inicial desde el que se alcanza todo."
    },
    "ArtifactBlock": {
      "oneOf": [
        { "$ref": "#/$defs/TextBlock" },
        { "$ref": "#/$defs/StepsBlock" },
        { "$ref": "#/$defs/VisualBlock" },
        { "$ref": "#/$defs/MediaBlock" },
        { "$ref": "#/$defs/QuestionBlock" }
      ],
      "description": "Bloque del cuerpo del artefacto, discriminado por kind. block_id lo asigna el servidor; el modelo no lo envía y Pydantic exige su unicidad en el camino."
    },
    "TextBlock": {
      "type": "object",
      "additionalProperties": false,
      "required": ["kind", "block_id", "role", "text"],
      "properties": {
        "kind": { "const": "TEXT" },
        "block_id": { "type": "string", "pattern": "^[A-Za-z0-9_-]+$" },
        "role": {
          "type": "string",
          "enum": ["INTRO", "CONTEXT", "DEFINITION", "EXPLANATION", "PROBLEM", "COMMON_MISTAKE", "SUMMARY"]
        },
        "text": { "type": "string", "minLength": 1, "maxLength": 3000 }
      }
    },
    "Step": {
      "type": "object",
      "additionalProperties": false,
      "required": ["label", "text"],
      "properties": {
        "label": { "type": "string", "minLength": 1, "maxLength": 80 },
        "text": { "type": "string", "minLength": 1, "maxLength": 600 },
        "expression": { "type": ["string", "null"], "maxLength": 400 }
      }
    },
    "StepsBlock": {
      "type": "object",
      "additionalProperties": false,
      "required": ["kind", "block_id", "steps"],
      "properties": {
        "kind": { "const": "STEPS" },
        "block_id": { "type": "string", "pattern": "^[A-Za-z0-9_-]+$" },
        "steps": {
          "type": "array",
          "minItems": 1,
          "maxItems": 12,
          "items": { "$ref": "#/$defs/Step" }
        },
        "final_answer": { "type": ["string", "null"], "minLength": 1, "maxLength": 500 }
      }
    },
    "VisualBlock": {
      "type": "object",
      "additionalProperties": false,
      "required": ["kind", "block_id", "spec"],
      "properties": {
        "kind": { "const": "VISUAL" },
        "block_id": { "type": "string", "pattern": "^[A-Za-z0-9_-]+$" },
        "spec": {
          "oneOf": [
            { "$ref": "#/$defs/CartesianPlotSpec" },
            { "$ref": "#/$defs/NumberLineSpec" },
            { "$ref": "#/$defs/SimulationSpec" },
            { "$ref": "#/$defs/BlockDiagramSpec" }
          ],
          "description": "Especificación discriminada por kind; una sin kind es CARTESIAN_PLOT (ADR-011, ADR-014 §6)."
        }
      }
    },
    "MediaRequest": {
      "type": "object",
      "additionalProperties": false,
      "required": ["description", "purpose"],
      "properties": {
        "description": { "type": "string", "minLength": 10, "maxLength": 600 },
        "purpose": { "type": "string", "minLength": 10, "maxLength": 300 }
      }
    },
    "MediaAssetRef": {
      "type": "object",
      "additionalProperties": false,
      "required": ["asset_id"],
      "properties": {
        "asset_id": { "type": "string", "pattern": "^[A-Za-z0-9_-]+$" }
      }
    },
    "MediaBlock": {
      "type": "object",
      "additionalProperties": false,
      "required": ["kind", "block_id", "media_kind", "request", "accessibility"],
      "properties": {
        "kind": { "const": "MEDIA" },
        "block_id": { "type": "string", "pattern": "^[A-Za-z0-9_-]+$" },
        "media_kind": { "type": "string", "enum": ["IMAGE", "VIDEO"] },
        "request": { "$ref": "#/$defs/MediaRequest" },
        "accessibility": { "$ref": "#/$defs/RichContentAccessibility" },
        "asset": {
          "anyOf": [
            { "$ref": "#/$defs/MediaAssetRef" },
            { "type": "null" }
          ],
          "description": "Archivo aceptado (ADR-015); vacío hasta que el docente genera o sube un medio."
        }
      }
    },
    "QuestionBlock": {
      "type": "object",
      "additionalProperties": false,
      "required": ["kind", "block_id", "rubric"],
      "properties": {
        "kind": { "const": "QUESTION" },
        "block_id": { "type": "string", "pattern": "^[A-Za-z0-9_-]+$" },
        "rubric": { "$ref": "#/$defs/AssessmentRubric" }
      }
    }
  }
}
```

### 4.1 Contenido enriquecido del artefacto (`rich_content`)

> **Pasa a legado con ADR-014:** el contrato de bloques ya existe (§4.2). Cuando el prompt de bloques entre en uso
> (fase 3 de PLAN-block-artifacts.md), los
> artefactos nuevos llevarán un `VISUAL` dentro de `blocks`, y `rich_content` solo se leerá en bundles antiguos.

`content_payload.rich_content` es **opcional** y **aditivo**: no sustituye a `text_content`, que sigue siendo
obligatorio y debe ser comprensible sin la visualización (ADR-011). No se añade ningún `ArtifactType` nuevo: el
tipo pedagógico y la modalidad de presentación son ortogonales.

| Campo | Tipo | Regla |
| :--- | :--- | :--- |
| `kind` | literal | `CARTESIAN_PLOT` (única clase en esta versión) |
| `spec_version` | `int` | ≥ 1 |
| `x_min`, `x_max`, `y_min`, `y_max` | `number` | Finitos; `x_min < x_max` y `y_min < y_max` (validado por Pydantic) |
| `x_label`, `y_label` | `str` | 1–40 caracteres |
| `series` | `LinearSeries[]` | 1–3 series; cada una con `label`, `slope` e `intercept` |
| `interactive` | `bool` | Habilita los controles de pendiente e intersección en los clientes |
| `accessibility.alt_text` | `str` | 10–300 caracteres |
| `accessibility.long_description` | `str` | 20–1200 caracteres |

Reglas adicionales: los objetos rechazan propiedades adicionales; el servidor nunca ejecuta HTML/JS ni código
del modelo; el renderizador de cada cliente interpreta la especificación y ofrece respaldo textual (la
descripción larga y una tabla de valores en el portal); un `VIDEO_LESSON` no admite `rich_content` porque su
contenido audiovisual es material manual del docente.

```json
"rich_content": {
  "kind": "CARTESIAN_PLOT",
  "spec_version": 1,
  "x_min": -10,
  "x_max": 10,
  "y_min": -10,
  "y_max": 10,
  "x_label": "x",
  "y_label": "y",
  "series": [{ "label": "recta base", "slope": 2, "intercept": 1 }],
  "interactive": true,
  "accessibility": {
    "alt_text": "Gráfica de la recta y = 2x + 1 en el plano cartesiano.",
    "long_description": "La recta corta el eje y en 1 y sube dos unidades por cada unidad que avanza en x."
  }
}
```

### 4.2 Cuerpo por bloques (`blocks`)

`content_payload.blocks` es una lista **opcional** y **aditiva** de uno a doce bloques (límite fijado en la Fase 6,
`B-O2`, de PLAN-block-artifacts.md). Si existe, el
servidor deriva de ella `text_content` y `assessment_rubric` (ADR-014, decisión 2), de modo que todo lector actual
de esos campos sigue funcionando. Un bundle sin `blocks` sigue siendo válido.

| `kind` | Campos | Reglas |
| :--- | :--- | :--- |
| `TEXT` | `role`, `text` | `role` ∈ {`INTRO`, `CONTEXT`, `DEFINITION`, `EXPLANATION`, `PROBLEM`, `COMMON_MISTAKE`, `SUMMARY`}; `text` de 1–3000 caracteres |
| `STEPS` | `steps[]` {`label`, `text`, `expression?`}, `final_answer?` | 1–12 pasos; `label` 1–80, `text` 1–600, `expression` ≤ 400, `final_answer` 1–500 caracteres; los pasos van antes que el resultado |
| `VISUAL` | `spec` | Unión por `kind` de `CARTESIAN_PLOT` (§4.1; sin `kind` también lo es), `NUMBER_LINE`, `SIMULATION` y `BLOCK_DIAGRAM` (§4.3) |
| `MEDIA` | `media_kind`, `request` {`description`, `purpose`}, `accessibility`, `asset?` | `media_kind` ∈ {`IMAGE`, `VIDEO`}; `description` 10–600 y `purpose` 10–300 caracteres; `asset` {`asset_id`} solo lo agrega el servidor (ADR-015) |
| `QUESTION` | `rubric` | Un `AssessmentRubric` |

### 4.3 Visualizaciones declarativas del bloque `VISUAL` (ADR-014 §6)

Cada especificación lleva `kind`, `spec_version` y `accessibility` (`alt_text` 10–300 y `long_description` 20–1200
caracteres). Los límites numéricos se fijaron con el piloto de la Fase 6 (`B-O2`). El servidor valida
las comprobaciones cruzadas con Pydantic; el JSON Schema declara la forma.

| `kind` | Campos | Comprobación del servidor |
| :--- | :--- | :--- |
| `NUMBER_LINE` | `x_min`, `x_max`, `tick_step`, `points[]` {`value`, `label`, `filled`}, `intervals[]` {`start`, `end`, `start_open`, `end_open`, `unbounded_start?`, `unbounded_end?`, `label?`}, `jumps[]` {`start`, `end`, `label`} | `x_min < x_max`; a lo sumo 40 marcas; ≤ 8 puntos, 4 intervalos y 4 saltos, al menos un elemento; todos los valores dentro de la recta; `start < end` en un intervalo; un lado sin cota coincide con el borde (`start = x_min` o `end = x_max`), se dibuja con flecha y su marca de abierto no se usa (B-D16); un salto avanza |
| `SIMULATION` | `template`, `parameters[]` {`name`, `value`, `adjustable`} | `template` ∈ {`NEWTON_SECOND_LAW`, `DENSITY_FLOAT_SINK`}; exactamente los dos parámetros de la plantilla, cada uno dentro de su rango: `mass_kg` 0.1–100, `force_n` 0–500, `object_density_g_cm3` 0.1–20, `fluid_density_g_cm3` 0.5–14 |
| `BLOCK_DIAGRAM` | `layout` ∈ {`CHAIN`, `CYCLE`, `BRANCH`}, `nodes[]` {`key`, `label`, `shape` ∈ {`START`, `STEP`, `DECISION`, `END`}}, `edges[]` {`source`, `target`, `label?`} | 2–10 nodos con `key` única y `label` ≤ 120 caracteres; ≤ 14 flechas resueltas, sin lazos ni repetidas, con `label` ≤ 80 caracteres; `CHAIN` una sola línea acíclica; `CYCLE` un único ciclo por todos los nodos; `BRANCH` acíclico, un solo nodo inicial y todo alcanzable desde él |

Las ecuaciones de una simulación viven en los renderizadores (`NEWTON_SECOND_LAW`: a = F / m;
`DENSITY_FLOAT_SINK`: flota si ρ_objeto < ρ_líquido); el modelo elige la plantilla y los parámetros. La
especificación de ADR-014 nombra las flechas e intervalos `from`/`to`; el contrato usa `source`/`target` y
`start`/`end` porque `from` es palabra reservada en Python. Los clientes dibujan la misma disposición
(`domain/visualSpecs.ts` en el portal, `VisualMath.kt` en Android) y se prueban con los mismos vectores.

**Identidad.** Cada bloque lleva `block_id` (`^[A-Za-z0-9_-]+$`), obligatorio en el bundle y único en todo el
camino. El modelo no lo envía: en la salida de materialización (`NodeArtifactsPayload`) el campo es opcional y el
servidor lo asigna. JSON Schema exige su presencia; la unicidad la valida Pydantic.

**Otras reglas.** Todos los bloques rechazan propiedades adicionales y clases desconocidas. Las secuencias que admite
cada tipo de artefacto las aplica el validador de nodos, no el esquema (ADR-014, decisión 4). `speech_text` es un
texto opcional para lectura en voz alta que el servidor deriva al empaquetar (ADR-014, decisión 9).

**Derivación de `text_content`** (`src/shared/models/block_derivation.py`): en el orden de los bloques, el texto de
cada `TEXT`; por cada `STEPS`, una línea `etiqueta: texto` por paso, la expresión en la línea siguiente si existe y
`Resultado: …`; la descripción larga de cada `VISUAL`; el enunciado de cada `QUESTION`. Un `MEDIA` no aporta texto.
Los bloques se separan con una línea en blanco. `assessment_rubric` es una copia de la rúbrica del `QUESTION`.
`speech_text` se deriva con `derive_speech_text` del mismo módulo: aplica el verbalizador versionado
(`src/shared/verbalization.py`, reglas versión `3`) al `text_content` derivado y queda vacío si no hay bloques.

```json
"blocks": [
  { "kind": "TEXT", "block_id": "art_02_example_b01", "role": "PROBLEM", "text": "Resuelve 2x + 1 = 7." },
  {
    "kind": "STEPS",
    "block_id": "art_02_example_b02",
    "steps": [
      { "label": "Aislar el término con x", "text": "Restamos 1 en ambos miembros.", "expression": "2x = 6" },
      { "label": "Despejar x", "text": "Dividimos ambos miembros entre 2." }
    ],
    "final_answer": "x = 3"
  },
  { "kind": "TEXT", "block_id": "art_02_example_b03", "role": "COMMON_MISTAKE", "text": "Sumar 1 en lugar de restarlo da x = 4." }
]
```

---

## 5. Modelo Intermedio de Planificación: `PathSkeleton`

La generación esqueleto-primero (ADR-009) introduce un contrato anterior al bundle. El **esqueleto** describe
la estructura pedagógica y los artefactos previstos sin contener todavía su `content_payload`. Esto permite
que el docente revise la secuencia, los niveles de Bloom y la cobertura de tipos de artefacto antes de gastar
llamadas de materialización.

**Invariante de compatibilidad.** `LearningPathBundle` no se relaja: cada `LearningNode` sigue exigiendo al
menos un `EducationalArtifact` (`artifacts.minItems = 1`). Un esqueleto **no** es un bundle con nodos vacíos;
es un tipo distinto (`PathSkeleton`) y una etapa distinta del pipeline. El bundle solo se ensambla cuando todos
los nodos planificados tienen contenido materializado y aprobado.

| Entidad | Campos principales | Identidad |
| :--- | :--- | :--- |
| `PlannedArtifact` | `artifact_id`, `artifact_type`, `purpose` | `artifact_id` lo asigna el servidor (`art_{nodo:02d}_{artefacto:02d}`) |
| `SkeletonNode` | `node_id`, `title`, `node_type`, `bloom_level`, `concept_key`, `mastery_threshold`, `rationale`, `planned_artifacts` (1–4) | `node_id` lo asigna el servidor (`node_{n:02d}`) |
| `PathSkeleton` | `plan_id`, `version`, `curriculum_metadata`, `nodes` (1–8; 3–8 para generados), `edges` | `plan_id` es un UUID asignado por el servidor; `version` se incrementa en cada edición estructural |

```json
{
  "plan_id": "7f3d8a2e-1b4c-4d6f-9a8b-2c5e7f1a3b6d",
  "version": 1,
  "curriculum_metadata": {
    "title": "Resolución de Ecuaciones Lineales en Q",
    "subject": "MATHEMATICS",
    "target_level": "EGB_SUPERIOR_9NO",
    "learning_objective": "Resolver ecuaciones lineales aplicando propiedades de la igualdad.",
    "bloom_target": "APPLY",
    "rag_source_references": ["MINEDUC-M.4.1.20"]
  },
  "nodes": [
    {
      "node_id": "node_01",
      "title": "La igualdad como balanza",
      "node_type": "STANDARD",
      "bloom_level": "UNDERSTAND",
      "concept_key": "eq_linear_balance",
      "mastery_threshold": 0.7,
      "rationale": "Introduce la igualdad y las propiedades que se conservan al operar.",
      "planned_artifacts": [
        {
          "artifact_id": "art_01_01",
          "artifact_type": "CONTEXTUAL_ANALOGY",
          "purpose": "Relacionar la igualdad con una balanza en equilibrio."
        }
      ]
    }
  ],
  "edges": []
}
```

El contrato de salida del modelo es `SkeletonProposal` (en `skeleton_proposal.json`): usa etiquetas locales
`node_key`, no `node_id`/`artifact_id`, y no incluye `curriculum_metadata` ni referencias RAG. El servidor
normaliza esa propuesta, reescribe las aristas y toma la metadata curricular de la solicitud y del recuperador
RAG, nunca del modelo.
