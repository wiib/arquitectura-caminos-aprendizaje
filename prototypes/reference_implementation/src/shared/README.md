# Módulo de Contratos y Modelos Compartidos (`src/shared`)

Este módulo centraliza las definiciones formales, los esquemas **JSON Schema (Draft 2020-12)** y los modelos tipados de **Pydantic v2** que rigen la serialización, validación e intercambio de datos entre el **Servicio de Generación en la Nube** y el **Motor de Adaptación Móvil**, conforme al Punto de Vista de Información y Datos (**VP-04**) y la especificación [01_learning_path_graph_spec.md](../../../../docs/03_data_model/01_learning_path_graph_spec.md).

---

## 1. Estructura del Módulo

```
src/shared/
├── README.md               # Documentación técnica del módulo
├── schemas/                # Esquemas JSON Schema estándar
│   ├── feedback_correction_request.json   # Petición de la corrección a pedido del estudiante (ADR-020)
│   ├── feedback_correction_response.json  # Corrección validada, nivel y traza (ADR-020)
│   ├── feedback_reformulation_request.json   # Reformulación que la app pide sola (regla 7 de ADR-017)
│   ├── feedback_reformulation_response.json  # Reformulación validada, nivel y traza (regla 7 de ADR-017)
│   ├── learning_path_bundle.json   # Esquema formal del bundle de curso STEM
│   ├── path_skeleton.json          # Esqueleto canónico previo a la materialización
│   ├── skeleton_proposal.json      # Contrato de salida del LLM (node_key locales)
│   └── student_telemetry.json      # Esquema de deltas y telemetría de aprendizaje
├── verbalization.py        # Reglas versionadas de verbalización de la notación (speech_text)
└── models/                 # Clases Pydantic v2 tipadas
    ├── artifact_models.py  # Artefactos educativos, bloques del cuerpo, rúbricas y plantillas estáticas
    ├── block_derivation.py # Derivación determinista de text_content y assessment_rubric desde los bloques
    ├── feedback_models.py  # FeedbackReformulation* (regla 7 de ADR-017), FeedbackCorrection* (ADR-020), TargetTone y traza por nivel
    ├── graph_models.py     # Grafo DAG, nodos, aristas y metadatos curriculares
    ├── plan_models.py      # PathSkeleton, PlannedArtifact y SkeletonProposal
    └── profile_models.py   # Perfil del alumno, knowledge tracing e intentos
```

---

## 2. Modelado del Grafo de Caminos de Aprendizaje (DAG)

Un camino de aprendizaje se formaliza como un Grafo Acíclico Dirigido $G = (V, E)$.

### 2.1 Enumeraciones Fundamentales
- **`BloomLevel`:** Representa los 6 niveles cognitivos de la Taxonomía de Bloom adaptados a Educación General Básica Superior:
  - `REMEMBER`: Recordar definiciones o fórmulas.
  - `UNDERSTAND`: Comprender conceptos o interpretar expresiones algebraicas.
  - `APPLY`: Aplicar procedimientos para resolver ecuaciones de primer grado.
  - `ANALYZE`: Descomponer problemas y distinguir términos semejantes.
  - `EVALUATE`: Evaluar un procedimiento ajeno y detectar errores.
  - `CREATE`: Formular problemas matemáticos basados en el entorno cotidiano.
- **`NodeType`:**
  - `STANDARD`: Nodo del tronco curricular obligatorio.
  - `REMEDIATION`: Sub-nodo de refuerzo pedagógico inyectado ante fallas recurrentes.
  - `ACCELERATION`: Bifurcación optativa ante maestría sobresaliente ($M_c \ge 0.95$).
  - `CHECKPOINT`: Hito de evaluación integradora.
- **`EdgeType`:**
  - `PREREQUISITE`: Conexión secuencial obligatoria entre nodos.
  - `REMEDIATION_BRANCH`: Transición condicional hacia un nodo remedial.
  - `ACCELERATION_SHORTCUT`: Salto directo hacia un nodo avanzado.

### 2.2 Diagrama de Clases de Modelos Pydantic

```mermaid
classDiagram
    direction TB
    class LearningPathBundle {
        +UUID bundle_id
        +int version
        +CurriculumMetadata curriculum_metadata
        +List~LearningNode~ nodes
        +List~LearningEdge~ edges
    }

    class CurriculumMetadata {
        +str title
        +SubjectArea subject
        +TargetGradeLevel target_level
        +str learning_objective
        +BloomLevel bloom_target
        +List~str~ rag_source_references
    }

    class LearningNode {
        +str node_id
        +str title
        +NodeType node_type
        +BloomLevel bloom_level
        +str concept_key
        +float mastery_threshold
        +List~EducationalArtifact~ artifacts
    }

    class LearningEdge {
        +str source_node_id
        +str target_node_id
        +EdgeType edge_type
        +TriggerCondition trigger_condition
    }

    class EducationalArtifact {
        +str artifact_id
        +ArtifactType artifact_type
        +ArtifactPayload content_payload
    }

    class ArtifactPayload {
        +str text_content
        +List~str~ hints
        +AssessmentRubric assessment_rubric
        +List~StaticFeedbackTemplate~ static_templates
        +FeedbackVariables feedback_variables
        +CartesianPlotSpec rich_content
        +List~ArtifactBlock~ blocks
        +str speech_text
    }

    class CartesianPlotSpec {
        +str kind
        +int spec_version
        +float x_min
        +float x_max
        +float y_min
        +float y_max
        +str x_label
        +str y_label
        +List~LinearSeries~ series
        +bool interactive
        +RichContentAccessibility accessibility
    }

    class LinearSeries {
        +str label
        +float slope
        +float intercept
    }

    class RichContentAccessibility {
        +str alt_text
        +str long_description
    }

    class AssessmentRubric {
        +str question_prompt
        +List~AssessmentOption~ options
    }

    class AssessmentOption {
        +str option_id
        +str text
        +bool is_correct
        +str pedagogical_explanation
        +str misconception_type
        +str error_summary
    }

    class FeedbackVariables {
        +str rule
        +str guiding_question
        +str concept
    }

    class StaticFeedbackTemplate {
        +str template_id
        +FeedbackCategory feedback_category
        +str raw_template_text
        +List~str~ variables
    }

    LearningPathBundle *-- CurriculumMetadata
    LearningPathBundle *-- LearningNode
    LearningPathBundle *-- LearningEdge
    LearningNode *-- EducationalArtifact
    EducationalArtifact *-- ArtifactPayload
    ArtifactPayload *-- AssessmentRubric
    ArtifactPayload *-- StaticFeedbackTemplate
    ArtifactPayload *-- FeedbackVariables
    ArtifactPayload *-- CartesianPlotSpec
    CartesianPlotSpec *-- LinearSeries
    CartesianPlotSpec *-- RichContentAccessibility
    ArtifactPayload *-- ArtifactBlock
    AssessmentRubric *-- AssessmentOption
```

### 2.3 Contenido enriquecido del artefacto

`ArtifactPayload.rich_content` es opcional y versionado (`CartesianPlotSpec`, con `spec_version`). Su única
clase en esta versión es `CARTESIAN_PLOT`: rango de ejes, etiquetas, entre una y tres series lineales
(`LinearSeries`: `label`, `slope`, `intercept`), la bandera `interactive` y los textos obligatorios de
`RichContentAccessibility` (`alt_text`, `long_description`). El modelo declara números y el cliente los dibuja
con un renderizador confiable: nunca se ejecuta HTML/JS generado (ADR-011). `text_content` sigue siendo
obligatorio y debe funcionar sin la visualización; un `VIDEO_LESSON` no admite `rich_content`.

Exportes nuevos en `src/shared/models/__init__.py`: `CartesianPlotSpec`, `LinearSeries` y
`RichContentAccessibility`. El esquema `schemas/learning_path_bundle.json` incorpora las mismas definiciones en
`$defs` con `additionalProperties: false`.

### 2.4 Cuerpo por bloques del artefacto (ADR-014)

`ArtifactPayload.blocks` es una lista opcional de 1 a 12 bloques (`ArtifactBlock`, unión discriminada por `kind`):
`TextBlock` (`role`, `text`), `StepsBlock` (`steps` de `Step` y `final_answer`), `VisualBlock` (`spec`, unión por `kind` de
`CartesianPlotSpec`, `NumberLineSpec`, `SimulationSpec` y `BlockDiagramSpec`), `MediaBlock` (`media_kind`, `MediaRequest`, accesibilidad y `MediaAssetRef` opcional) y
`QuestionBlock` (`rubric`). Todos usan `extra="forbid"`. `ArtifactPayload.speech_text` es el texto para voz que el
servidor deriva al empaquetar con `derive_speech_text` (`block_derivation.py`): el mismo contenido que
`text_content`, verbalizado por las reglas versionadas de `src/shared/verbalization.py` (ADR-014 §9).

`media_models.py` (ADR-015) define los modelos del servidor para las imágenes de los espacios `MEDIA`: `MediaAsset` (con `MediaProvenance`, `MediaAssetStatus`, `origin` y, en un camino copiado de otro docente, `copied_from_asset_id`, que la protege de la regeneración; ADR-019) y `MediaEvent`. No forman parte del bundle: este solo lleva `MediaAssetRef`.

Las tres visualizaciones nuevas de ADR-014 §6 (`NumberLineSpec`, `SimulationSpec` con sus rangos físicos en
`SIMULATION_PARAMETER_RANGES`, y `BlockDiagramSpec`) comprueban en Pydantic lo que el JSON Schema no expresa (valores
dentro de la recta, parámetros de la plantilla, ciclos del diagrama). Un intervalo de la recta puede marcar un lado sin
cota (`unbounded_start`, `unbounded_end`, B-D16): ese lado coincide con el borde de la recta y se dibuja con una flecha. `VisualSpec` elige la clase por `kind`; una
especificación sin `kind` sigue siendo la gráfica cartesiana. Campos y límites en
[`01_learning_path_graph_spec.md`](../../../../docs/03_data_model/01_learning_path_graph_spec.md) §4.3.

`block_id` es **opcional en cada bloque** porque la salida del modelo (`NodeArtifactsPayload`) no lo trae, y
**obligatorio en el bundle**: `LearningPathBundle` rechaza un bloque sin `block_id` o con uno repetido en el camino, y
el JSON Schema lo marca como requerido. Esa es la única diferencia intencional entre el modelo de un bloque suelto y
su definición en `$defs`; `tests/unit/test_block_contract.py` la fija.

`block_derivation.py` expone `derive_text_content(blocks)`, `derive_assessment_rubric(blocks)` y
`derive_speech_text(blocks)`, funciones puras que el servidor usa para reconstruir los campos de compatibilidad y
el texto para voz (regla en
[01_learning_path_graph_spec.md](../../../../docs/03_data_model/01_learning_path_graph_spec.md) §4.2). Las reglas de
orden por tipo de artefacto viven en el validador de nodos, no en estos modelos.

---

## 3. Modelo Intermedio de Planificación (`PathSkeleton`)

La generación esqueleto-primero separa la **estructura pedagógica** del **contenido de los artefactos**. El
resultado de la primera etapa es un `PathSkeleton`: nodos, aristas, niveles de Bloom y artefactos
**planificados**, pero sin `content_payload`. La segunda etapa materializa cada nodo y solo entonces se
ensambla un `LearningPathBundle`.

| Tipo | Rol | Identidad |
| :--- | :--- | :--- |
| `SkeletonProposal` | Contrato de salida del LLM. Usa `node_key` locales y `planned_artifacts` con tipo y propósito | El modelo propone etiquetas y `concept_key`; no asigna IDs |
| `PathSkeleton` | Contrato canónico revisable por el docente | `plan_id`, `node_id` y `artifact_id` los asigna el servidor |
| `PlannedArtifact` | Artefacto previsto (`artifact_type`, `purpose`) | `artifact_id` con patrón `art_{nodo:02d}_{artefacto:02d}` |
| `NodeArtifactsPayload` | Salida del LLM al materializar un nodo: `node_id` + `artifacts` | El servidor exige IDs/tipos exactos y fija `origin = AI_GENERATED` |
| `LearningPathBundle` | Producto final con artefactos materializados | Se crea **solo** después de materializar todos los nodos |

**Invariante:** `LearningPathBundle` sigue exigiendo al menos un artefacto por nodo (`minItems: 1` /
`min_length=1`). Un esqueleto nunca se representa como un bundle con nodos vacíos: es un contrato distinto y
anterior a la materialización. El servidor normaliza la propuesta, reescribe las aristas desde `node_key`,
valida el DAG y conserva el `concept_key` propuesto solo si cumple el patrón estable.

```python
from src.shared.models import PathSkeleton, SkeletonProposal, PlanStatus

# La propuesta del LLM se valida y normaliza en el servidor.
proposal = SkeletonProposal.model_validate(raw_llm_json)
skeleton = PathSkeleton.model_validate(canonical_payload)

assert skeleton.plan_id  # UUID asignado por el servidor
assert skeleton.version == 1
assert PlanStatus.PENDING_PLAN_REVIEW.value == "PENDING_PLAN_REVIEW"
```

Los esquemas formales están en `schemas/path_skeleton.json` y `schemas/skeleton_proposal.json`; las reglas de
normalización y validación semántica viven en `validation/skeleton_validator.py`. La salida de la
materialización por nodo usa `NodeArtifactsPayload`, validado con Pydantic y con
`validation/node_validator.py`: el modelo no puede cambiar IDs, tipos, `origin` ni declarar media de video. El
ensamblado final (`materialization/assembly.py`) congela la estructura del esqueleto y crea el borrador revisable
solo cuando todos los nodos tienen artefactos.

---

## 4. Ejemplo de Uso y Validación con Pydantic

```python
from src.shared.models import (
    LearningPathBundle,
    CurriculumMetadata,
    SubjectArea,
    TargetGradeLevel,
    BloomLevel,
    LearningNode,
    NodeType,
    EducationalArtifact,
    ArtifactType,
    ArtifactPayload,
    AssessmentRubric,
    AssessmentOption,
    StaticFeedbackTemplate,
    FeedbackCategory,
)

# Construcción y validación estricta de un paquete
bundle = LearningPathBundle(
    curriculum_metadata=CurriculumMetadata(
        title="Ecuaciones de Primer Grado con una Incógnita",
        subject=SubjectArea.MATHEMATICS,
        target_level=TargetGradeLevel.EGB_SUPERIOR_9NO,
        learning_objective="Resolver problemas cotidianos mediante ecuaciones lineales en Q",
        bloom_target=BloomLevel.APPLY,
        rag_source_references=["MINEDUC-M.4.1.20"]
    ),
    nodes=[
        LearningNode(
            node_id="node_01_concept",
            title="Concepto de Igualdad y Balanza",
            node_type=NodeType.STANDARD,
            bloom_level=BloomLevel.UNDERSTAND,
            concept_key="eq_linear_equality_concept",
            mastery_threshold=0.70,
            artifacts=[
                EducationalArtifact(
                    artifact_id="art_01_exp",
                    artifact_type=ArtifactType.THEORETICAL_EXPLANATION,
                    content_payload=ArtifactPayload(
                        text_content="Una ecuación es como una balanza de dos platos en perfecto equilibrio...",
                        static_templates=[
                            StaticFeedbackTemplate(
                                template_id="tpl_01",
                                feedback_category=FeedbackCategory.MISCONCEPTION_REMEDIATION,
                                raw_template_text="Notamos {student_error}. Recuerda que {rule}. ¿Qué ocurre si aplicas {guiding_question}?",
                                variables=["student_error", "rule", "guiding_question"]
                            )
                        ]
                    )
                )
            ]
        )
    ]
)

# Serialización a JSON validada contra el esquema
json_output = bundle.model_dump_json(indent=2)
```
