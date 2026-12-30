# ADR-009: Generación Esqueleto-Primero y Materialización por Nodo

* **Estado:** Aceptado
* **Fecha:** 2026-10-20
* **Interesados:** Docente STEM, Evaluador Pedagógico, Estudiante EGB Superior, Arquitecto de Software, FinOps
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-004](ADR-004-structured-llm-contracts-and-rag.md), [ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md)
* **Detalle:** PLAN-skeleton-first.md, SKELETON_FIRST_GENERATION_FEASIBILITY.md

---

## Contexto

La implementación de referencia genera el camino de aprendizaje completo y todos sus artefactos en una
sola llamada (`build_generation_messages` → `generate_bundle`). Esta aproximación es simple, pero acopla
la estructura del camino con el contenido: un error en la secuencia de nodos, en los niveles de Bloom o en
la selección de tipos de artefacto obliga a regenerar también el contenido, y el docente no puede revisar
la estructura antes de que existan los artefactos.

El contrato de producto `LearningPathBundle` está congelado y exige al menos un artefacto por nodo
(`minItems: 1` en `learning_path_bundle.json`, `min_length=1` en `LearningNode.artifacts`). Por tanto, un
esqueleto sin artefactos **no puede representarse como un bundle vacío** sin romper el contrato, el
empaquetado y el motor de adaptación. Se necesita un contrato intermedio explícito.

La revisión docente actual (`ReviewService`) ya demuestra que la gobernanza humana funciona, pero opera
sobre contenido ya generado. El diseño instruccional inverso (*backward design*) y la evidencia recogida en
`SKELETON_FIRST_GENERATION_FEASIBILITY.md` sugieren que revisar primero la estructura —objetivos, nodos,
Bloom, destrezas y tipos de recurso— es más barato y pedagógicamente más potente que corregir contenido
después. Además, RNF-02 (≤ 60 s por módulo) y el costo por token obligan a medir la granularidad antes de
adoptar una solución definitiva.

## Decisión

1. **Contrato intermedio `PathSkeleton`.** Se añade un modelo canónico con `plan_id`, `version`,
   `curriculum_metadata`, `nodes` y `edges`, donde cada nodo declara sus artefactos planificados
   (`PlannedArtifact`: `artifact_id`, `artifact_type`, `purpose`). El esqueleto es un estado de
   planificación, no un `LearningPathBundle`; no se relaja el contrato del bundle ni se crean
   `LearningNode` vacíos.

2. **Contrato LLM en dos capas.** El modelo devuelve un `SkeletonProposal` con etiquetas locales
   `node_key`, sin identificadores de servidor. El servidor lo normaliza a `PathSkeleton`: asigna
   `plan_id`, `node_id`, `artifact_id`, reescribe las aristas y fija la metadata curricular y las
   referencias RAG desde la petición. El modelo **propone** `concept_key` (clave de seguimiento de
   dominio) y el servidor lo valida y normaliza; no se deriva exclusivamente en el servidor porque debe
   coincidir con la intención pedagógica del nodo.

3. **Revisión estructural antes del contenido.** Se introduce `PlanDraft` con su propio repositorio y
   `PlanReviewService`, en paralelo a `ReviewableDraft`. El docente puede editar, aprobar, solicitar
   cambios o rechazar la estructura. Ningún artefacto se genera hasta que el plan alcanza
   `PLAN_APPROVED`. El borrador materializado conserva la trazabilidad mediante `source_plan_id`.

4. **Materialización por nodo.** La fase de contenido realiza una llamada por nodo (no una por artefacto)
   en orden topológico secuencial para la v1. Cada llamada recibe el esqueleto completo compacto, el
   estado de continuidad acotado del predecesor y la entrada de esqueleto del sucesor. La generación se
   ejecuta como trabajo en segundo plano con sondeo; se puede reanudar desde el nodo fallido y se
   registran métricas por nodo. La paralelización se evaluará después de medir latencia y consistencia.

5. **Congelamiento estructural y ensamblado determinista.** El bundle materializado debe tener exactamente
   los nodos, aristas e identificadores del plan aprobado, y cada artefacto debe corresponder a un
   `PlannedArtifact` con el mismo `artifact_id` y `artifact_type`. El ensamblado solo se realiza cuando
   todos los nodos tienen contenido; después pasa por el `SyntacticValidator` existente y se entrega a
   `ReviewService` como un borrador `PENDING_REVIEW` normal.

6. **Video planificado.** Un `VIDEO_LESSON` planificado se materializa como artefacto provisional sin
   multimedia. El flujo D-09 rellena ese mismo artefacto con el `VideoProductionBrief` en lugar de añadir
   un duplicado, y la aprobación sigue bloqueada hasta que el docente suba el video final (ADR-006).

7. **Coexistencia con la generación one-shot.** Se añaden rutas `/api/v1/plans`; el endpoint
   `/api/v1/curriculum/generate-learning-path` se mantiene sin cambios como línea base de evaluación y
   fallback. La evaluación assessment-first (C1/C2) se difiere hasta disponer de métricas de la línea base.

8. **Interfaz docente en dos cortes.** Primero se entrega la revisión de solo lectura del esqueleto; la
   edición completa de nodos y aristas se implementa en un segundo corte, una vez estabilizada la API.

## Contrato de datos

### `PathSkeleton` canónico

| Campo | Tipo | Regla |
| :--- | :--- | :--- |
| `plan_id` | `str` | UUID asignado por el servidor |
| `version` | `int` | ≥ 1; se incrementa en cada edición |
| `curriculum_metadata` | `CurriculumMetadata` | Reutiliza el tipo existente; el servidor fija subject, nivel y Bloom desde la petición |
| `nodes` | `List[SkeletonNode]` | 1–8 en el esquema; 3–8 para planes generados |
| `edges` | `List[LearningEdge]` | Referencias válidas, sin auto-lazos ni ciclos |

`SkeletonNode` contiene `node_id`, `title`, `node_type`, `bloom_level`, `concept_key`,
`mastery_threshold`, `rationale` y `planned_artifacts` (1–4). `PlannedArtifact` contiene `artifact_id`,
`artifact_type` y `purpose`.

### `SkeletonProposal` (contrato del LLM)

```json
{
  "title": "Resolución de Ecuaciones Lineales en Q",
  "nodes": [
    {
      "node_key": "n1",
      "title": "La igualdad como balanza",
      "node_type": "STANDARD",
      "bloom_level": "UNDERSTAND",
      "concept_key": "eq_linear_balance",
      "mastery_threshold": 0.7,
      "rationale": "Introduce la igualdad y las propiedades que la conservan.",
      "planned_artifacts": [
        { "artifact_type": "CONTEXTUAL_ANALOGY", "purpose": "Dar sentido cotidiano a la igualdad." },
        { "artifact_type": "FORMATIVE_ASSESSMENT", "purpose": "Comprobar si distingue una igualdad válida." }
      ]
    },
    {
      "node_key": "n2",
      "title": "Despeje con operaciones inversas",
      "node_type": "STANDARD",
      "bloom_level": "APPLY",
      "concept_key": "eq_linear_transposition",
      "mastery_threshold": 0.7,
      "rationale": "Aplica las propiedades de la igualdad para despejar la incógnita.",
      "planned_artifacts": [
        { "artifact_type": "WORKED_EXAMPLE", "purpose": "Modelar el despeje paso a paso." },
        { "artifact_type": "PRACTICE_EXERCISE", "purpose": "Practicar con retroalimentación inmediata." }
      ]
    }
  ],
  "edges": [
    { "source_node_key": "n1", "target_node_key": "n2", "edge_type": "PREREQUISITE" }
  ]
}
```

> Extracto de forma. Un plan generado válido debe tener 3–8 nodos, un DAG acíclico y cobertura de los
> tipos de artefacto solicitados.

### Reglas de validación principales

- Identificadores únicos y referencias de arista existentes; sin auto-lazos ni ciclos.
- `REMEDIATION_BRANCH` y `ACCELERATION_SHORTCUT` requieren `trigger_condition`.
- Al menos un nodo en el Bloom objetivo y ninguno por encima.
- Cobertura de los tipos solicitados; al menos una evaluación formativa en el camino.
- `concept_key` con formato estable; los duplicados solo se permiten entre un nodo estándar y su
  remediación/aceleración.
- Advertencia (no bloqueo) por componentes desconectados o ausencia de una cadena de prerrequisitos
  desde el primer nodo hasta el último.

## Máquina de estados del plan

| Estado origen | Acción | Estado destino | Condición |
| :--- | :--- | :--- | :--- |
| `PENDING_PLAN_REVIEW` | editar (`PUT`) | `PENDING_PLAN_REVIEW` | Esqueleto válido; nueva revisión |
| `PENDING_PLAN_REVIEW` | `APPROVE` | `PLAN_APPROVED` | Esqueleto válido; sin bloqueos |
| `PENDING_PLAN_REVIEW` | `REQUEST_CHANGES` | `CHANGES_REQUESTED` | Comentario obligatorio |
| `PENDING_PLAN_REVIEW` | `REJECT` | `REJECTED` | Comentario obligatorio |
| `CHANGES_REQUESTED` | editar (`PUT`) | `PENDING_PLAN_REVIEW` | Esqueleto válido; nueva revisión |
| `CHANGES_REQUESTED` | `REJECT` | `REJECTED` | Comentario obligatorio |
| `PLAN_APPROVED` | `REQUEST_CHANGES` | `CHANGES_REQUESTED` | Solo antes de iniciar un trabajo |
| `PLAN_APPROVED` | generar artefactos | `MATERIALIZING` | No hay otro trabajo activo |
| `MATERIALIZING` | trabajo completado | `MATERIALIZED` | Todos los nodos completos |
| `MATERIALIZING` | trabajo fallido | `MATERIALIZATION_FAILED` | Fallo por nodo registrado |
| `MATERIALIZATION_FAILED` | reintentar | `MATERIALIZING` | Solo nodos fallidos |
| `MATERIALIZATION_FAILED` | `REQUEST_CHANGES` | `CHANGES_REQUESTED` | Comentario obligatorio |
| `MATERIALIZED` | — | terminal | Cambios posteriores por el flujo de borrador |

## Contrato de API

| Método | Ruta | Propósito | Éxito |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/plans` | Generar un plan | `201` |
| `GET` | `/api/v1/plans?status=` | Listar planes visibles | `200` |
| `GET` | `/api/v1/plans/{plan_id}` | Consultar plan e historial | `200` |
| `PUT` | `/api/v1/plans/{plan_id}` | Editar un plan editable | `200` |
| `POST` | `/api/v1/plans/{plan_id}/review` | Aprobar, solicitar cambios o rechazar | `200` |
| `GET` | `/api/v1/plans/{plan_id}/versions` | Metadatos de versiones | `200` |
| `GET` | `/api/v1/plans/{plan_id}/versions/{revision}` | Contenido de una versión | `200` |
| `POST` | `/api/v1/plans/{plan_id}/generate-artifacts` | Iniciar materialización | `202` |
| `GET` | `/api/v1/plans/{plan_id}/materialization` | Consultar el trabajo actual | `200` |
| `POST` | `/api/v1/plans/{plan_id}/materialization/retry` | Reanudar nodos fallidos | `202` |

Los errores de validación estructural se devuelven como `422`; las transiciones inválidas y los bloqueos
de aprobación como `409`; la falta de acceso como `403`; y un plan inexistente como `404`.

## Consecuencias

### Positivas

- **Revisión barata y temprana:** el docente corrige estructura, Bloom y tipos de recurso antes de pagar
  la generación de contenido (**RF-01**, **RF-22**, **RNF-15**).
- **Diseño inverso explícito:** el esqueleto hace visible la progresión de destrezas y la cobertura de
  evaluaciones.
- **Menor costo de cambio:** una corrección estructural no obliga a regenerar todos los artefactos.
- **Reutilización:** el ensamblado desemboca en el `ReviewService`, el editor y el empaquetado existentes.
- **Trazabilidad:** `source_plan_id` conecta plan, trabajo de materialización y borrador revisado.
- **Reanudación:** un fallo por nodo no invalida el trabajo completo.

### Negativas / Mitigaciones

- **Más llamadas y latencia.** La materialización secuencial puede superar RNF-02 en caminos grandes.
  *Mitigación:* medir primero; usar un prefijo de prompt estable y cacheable; paralelizar nodos detrás de
  la interfaz del trabajo si la medición lo exige; conservar la generación one-shot como fallback.
- **Costo por contexto repetido.** Cada nodo recibe el esqueleto compacto. *Mitigación:* cache de prefijo,
  límite de tokens por nodo y presupuesto por camino; medir tokens de caché.
- **Deriva de coherencia entre llamadas.** *Mitigación:* esqueleto completo en cada llamada, estado de
  continuidad determinista del predecesor y entrada de esqueleto del sucesor; pase de consistencia
  opcional si la evaluación detecta duplicados.
- **Complejidad operativa del trabajo.** *Mitigación:* estados por nodo, idempotencia por
  `(plan_id, node_id, attempt)`, persistencia del trabajo y reanudación de fallidos.
- **Dos repositorios de borradores.** *Mitigación:* replicar el patrón probado de snapshots y retención de
  `DraftRepository`; mantener `PlanDraft` separado y enlazarlo con `source_plan_id`.
- **Duplicación del video.** *Mitigación:* rellenar el artefacto planificado por identificador; probar que
  D-09 no añade un segundo `VIDEO_LESSON`.

### Consecuencias medidas

Las consecuencias anteriores se escribieron antes de medir. La comparación con la generación en una sola llamada se
informa en el capítulo 6.3 del manuscrito y en `C-05` y `C-06` del
plan de evidencia, con estas fuentes:

- **Validez de primera pasada (`C-06`).** Con `deepseek-flash` (`E-13`, evaluación pre-registrada, 34/36 pares),
  22/34 caminos esqueleto-primero fueron válidos en la primera pasada frente a 7/34 *one-shot*; sin los dos objetivos
  incompletos la diferencia no fue concluyente. Con GPT6 Luna, la corrida confirmatoria (`E-26`, adenda B, 36/36
  pares) dio 36/36 frente a 1/36 (`HB1` confirmada), después de una réplica exploratoria en la misma dirección
  (`E-24`).
- **Costo y latencia (`C-05`).** Con `deepseek-flash`, esqueleto-primero usó más *tokens* y tardó más extremo a
  extremo, de modo que la mitigación «medir primero» confirmó el riesgo de latencia de este ADR para ese modelo. Con
  GPT6 Luna costó menos por camino (`E-24` exploratoria; `E-26` confirmatoria, `HB2` confirmada). El costo relativo de
  los dos flujos depende del modelo.

Los resultados valen para los *prompts* de la comparación (`skeleton-v1`, `node-v1`, `bundle-v1`), no para los que se
entregan. El piloto manual (`E-09`) queda como antecedente.

## Alternativas Descartadas

- **Relajar `LearningPathBundle` o `LearningNode.artifacts` para permitir nodos vacíos:** rompe el
  contrato de producto, el empaquetado y el motor de adaptación; un nodo sin contenido no es un nodo
  entregable.
- **Generar un artefacto por llamada:** multiplica latencia y costo, y pierde la coherencia interna del
  nodo (por ejemplo, la evaluación debe alinearse con la explicación).
- **Generar todos los nodos en paralelo en la v1:** la consistencia entre nodos y la continuidad pedagógica
  aún no están medidas; se prefiere la secuencia topológica y paralelizar solo con evidencia.
- **Extender `ReviewableDraft` para representar el esqueleto:** mezcla la revisión estructural con la
  revisión de contenido y obliga a estados y validaciones condicionales; el contrato de borrador existente
  presupone artefactos.
- **Assessment-first (C1/C2) como valor por defecto:** no hay métricas de línea base que justifiquen el
  cambio; se pospone a un experimento controlado.
- **Derivar `concept_key` solo en el servidor:** la clave debe reflejar la intención pedagógica del nodo;
  el modelo la propone y el servidor la valida para evitar colisiones y preservar el seguimiento de dominio.

## Referencias

- PLAN-skeleton-first.md
- SKELETON_FIRST_GENERATION_FEASIBILITY.md
- [01_cloud_generation_contracts.md](../04_llm_contracts/01_cloud_generation_contracts.md)
- [01_learning_path_graph_spec.md](../03_data_model/01_learning_path_graph_spec.md)
- [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md)
- [ADR-004](ADR-004-structured-llm-contracts-and-rag.md)
- [ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md)
