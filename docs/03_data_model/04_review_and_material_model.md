# Modelo de Revisión Docente y Material Manual (VP-04)

Este documento especifica el modelo de datos, la máquina de estados y los contratos de API que permiten que un **docente o responsable apruebe, solicite cambios, solicite regeneración o rechace** el material generado, y que **suba material de referencia o material definitivo manual** (RF-22, RF-23, RNF-15, CRN-14, CRN-15). La decisión se fundamenta en [ADR-006](../08_adrs/ADR-006-human-in-the-loop-review-and-manual-material.md).

> **Principio rector:** *ningún material generado por IA se empaqueta ni llega al estudiante sin la aprobación explícita de un humano responsable.* El pipeline de generación termina en un **borrador** (`ReviewableDraft`), no en un `.bundle`.

---

## 1. Entidades

| Entidad | Descripción | Código |
| :--- | :--- | :--- |
| `PathSkeleton` | Esqueleto canónico del camino: nodos, aristas y artefactos planificados sin contenido | `shared/models/plan_models.py` |
| `NodeArtifactsPayload` | Salida del LLM para materializar un nodo: `node_id` y artefactos con IDs/tipos exactos del plan | `shared/models/plan_models.py` |
| `PlanDraft` | Plan estructural en revisión + estado + historial + métricas + vínculo al borrador materializado | `governance/plan_repository.py` |
| `MaterializationJob` | Trabajo reanudable de materialización: orden topológico, estado por nodo, contenido validado y vínculo al bundle/borrador | `materialization/job_models.py` |
| `NodeJobState` | Progreso de un nodo: estado, intentos, métricas, error, artefactos validados y marcas de tiempo | `materialization/job_models.py` |
| `MaterializationTotals` | Agregado del trabajo: nodos por estado, intentos, tokens de entrada/salida y de razonamiento, latencia, costo estimado y tokens de caché | `materialization/job_models.py` |
| `ContinuityState` | Estado de continuidad determinista previo a un nodo (conceptos, errores, prerrequisitos y extracto acotado) | `continuity.py` |
| `MaterializationJobRepository` | Persistencia JSON de trabajos por plan, sustituible por PostgreSQL | `materialization/job_repository.py` |
| `ReviewableDraft` | Contenedor del bundle generado + estado + historial de decisiones + métricas de generación (incluida la traza de niveles) | `governance/draft_repository.py` |
| `ReviewRecord` | Entrada inmutable de la bitácora: revisor, acción, comentario, nodo/artefacto objetivo, marca de tiempo | `shared/models/governance_models.py` |
| `ReferenceMaterial` | Archivo subido por el docente con rol `REFERENCE` o `FINAL` (hash SHA-256, tamaño, texto extraído). `shared_draft_ids` lista las copias de un camino que pueden usarlo sin quitárselo al borrador original (ADR-019, RU-D9) | `shared/models/governance_models.py` |
| `ContentOrigin` | Procedencia de cada artefacto: `AI_GENERATED`, `TEACHER_EDITED`, `TEACHER_MANUAL` | `shared/models/governance_models.py` |
| `VideoProductionBrief` | Guía de producción manual de video (ver [06_video_production_brief_contract.md](../04_llm_contracts/06_video_production_brief_contract.md)) | `shared/models/governance_models.py` |

`EducationalArtifact` incorpora el campo `origin` y `ArtifactPayload` incorpora `video_brief`, `media_material_id` y `rich_content`. El tipo `VIDEO_LESSON` se agrega a `ArtifactType` y al JSON Schema.

`rich_content` (visualización declarativa `CARTESIAN_PLOT`, ver
[01_learning_path_graph_spec.md](01_learning_path_graph_spec.md) y ADR-011) sigue el **camino normal de un
artefacto generado por IA**: nace en un borrador `PENDING_REVIEW` y se aprueba, se corrige por regeneración o
se rechaza con las mismas transiciones. No es material manual: no modifica `origin`, no interactúa con las
reglas de `TEACHER_MANUAL` y no se sustituye por `media_material_id`. Un cambio de visualización aparece en el
diff de versiones como el campo `rich_content` del artefacto. Los valores de los controles que el docente mueve
en la vista previa son **solo de vista previa**: guardar el borrador conserva la especificación original. Un
`VIDEO_LESSON` no admite `rich_content` y el validador lo rechaza con un mensaje explícito.

En la materialización por nodo, `NodeArtifactsPayload` transporta `node_id` y la lista de artefactos. El
servidor comprueba que el nodo y la lista coincidan exactamente con el esqueleto aprobado, reordena los
artefactos según el plan, fija `origin = AI_GENERATED` y elimina cualquier `media_material_id` inventado en un
`VIDEO_LESSON`. Las reglas pedagógicas (opciones de evaluación, distractores, plantillas y pistas) viven en
`validation/node_validator.py`.

El ensamblado final vive en `materialization/assembly.py`. `assemble_bundle(...)` conserva la estructura del
esqueleto (orden, IDs, títulos, tipos, Bloom, umbrales, `concept_key` y aristas), exige al menos un artefacto
por nodo y valida el bundle con `SyntacticValidator`. `splice_node_into_skeleton(...)` es una guarda: no acepta
nodos, aristas ni artefactos fuera del plan. `create_materialized_draft(...)` crea el `ReviewableDraft` con
`source_plan_id`, la versión del plan, el `materialization_job_id` y las métricas por nodo.

---

## 2. Máquina de Estados de Revisión

```mermaid
stateDiagram-v2
    [*] --> PENDING_REVIEW : Generación validada (borrador creado)

    PENDING_REVIEW --> APPROVED : APPROVE
    PENDING_REVIEW --> CHANGES_REQUESTED : REQUEST_CHANGES
    PENDING_REVIEW --> REGENERATION_REQUESTED : REQUEST_REGENERATION
    PENDING_REVIEW --> REJECTED : REJECT

    CHANGES_REQUESTED --> PENDING_REVIEW : Edición manual / adjuntar material FINAL
    CHANGES_REQUESTED --> REGENERATION_REQUESTED : REQUEST_REGENERATION
    CHANGES_REQUESTED --> REJECTED : REJECT

    REGENERATION_REQUESTED --> PENDING_REVIEW : regenerate() (versión + 1)
    REGENERATION_REQUESTED --> REJECTED : REJECT

    APPROVED --> [*] : Bundle empaquetado con sumas SHA-256
    REJECTED --> [*]
```

| Decisión | Efecto | ¿Comentario obligatorio? |
| :--- | :--- | :---: |
| `APPROVE` | Valida las condiciones de aprobación (§4), empaqueta el `.bundle` con sumas SHA-256 e incluye en el `manifest.json` quién y cuándo aprobó | No |
| `REQUEST_CHANGES` | El docente debe editar (`PUT /drafts/{id}/bundle`) o adjuntar material propio; al hacerlo el borrador vuelve a `PENDING_REVIEW` | **Sí** |
| `REQUEST_REGENERATION` | Registra el **ámbito** de la edición y el comentario como instrucciones obligatorias; incrementa `version` en 1 | **Sí** |
| `REJECT` | Estado terminal; no se empaqueta | **Sí** |

Reglas adicionales:
* `APPROVE` y `REQUEST_CHANGES` solo desde `PENDING_REVIEW`: un borrador con cambios pendientes no puede aprobarse sin re-envío.
* `APPROVED` y `REJECTED` son terminales: toda decisión posterior responde HTTP 409.
* **Versión nueva de un camino aprobado (ADR-019, RU-D11).** El autor crea un **borrador sucesor** con
  `POST /api/v1/drafts/{draft_id}/new-version`: mismo `bundle_id`, `version + 1`, `PENDING_REVIEW`, historial vacío y
  la procedencia en `generation_request` (`source_draft_id`, `source_version`). Solo desde la última versión aprobada
  y si no hay otra versión nueva abierta (HTTP 409); solo el autor (HTTP 403). El borrador aprobado no cambia y su
  paquete se sigue distribuyendo hasta que se apruebe el sucesor: cada versión aprobada es un borrador `APPROVED`
  propio con su `.bundle` (`learning_path_<id>_v<n>.bundle`). El sucesor recibe copias propias de las imágenes
  aceptadas (mismo origen); la máquina de estados no cambia.
* **Copias para otro docente (ADR-019, RU-D3, RU-D8 a RU-D10).** Con «crear mi versión»
  (`POST /api/v1/shared-paths/{bundle_id}/fork`, `copy_reason = OWN_VERSION`) o al rechazar la versión nueva de un
  camino que usa tal como está (`POST /api/v1/notifications/{bundle_id}/reject`, `UPDATE_DECLINED`), el docente recibe un borrador propio `PENDING_REVIEW` con un
  `bundle_id` nuevo, versión 1 y el contenido de la versión que usaba. Su `generation_request` conserva solo los campos
  pedagógicos del original (área, grado, objetivo, Bloom, tipos de recurso y destreza) más `derived_from`
  (`bundle_id`, `version`), `copy_reason` y `declined_version`: nada que identifique al autor. Recibe copias propias de
  las imágenes, **protegidas** (`MediaAsset.copied_from_asset_id`: conservan su origen pero la regeneración no las
  reemplaza y «Generar imagen» pide quitarlas primero, como el material del docente), y comparte el material de
  referencia del autor. Al rechazar una actualización, sus cursos siguen en la versión del original hasta que asigne
  la copia aprobada.
* La regeneración **no sobrescribe** artefactos con `origin = TEACHER_MANUAL` cuyo `artifact_id` persista en la nueva versión.
  Si una regeneración `FULL_PATH` reestructura el camino y la nueva versión ya no trae ese artefacto, el servicio lo
  reinserta en su nodo; si el nodo que lo contenía desapareció, cancela la regeneración con un error explícito en
  lugar de descartar el material (aclarado tras la [revisión externa](../09_evaluation/04_external_architecture_review.md), R6).
* Cada decisión se agrega al historial `review_history` (auditoría, RNF-15).

### 2.1 Ámbito de la regeneración (alcance declarado)

`REQUEST_REGENERATION` acepta un **ámbito** explícito que separa «qué debe cambiar» de «qué debe permanecer»:

| Campo | Valor | Significado |
| :--- | :--- | :--- |
| `scope_mode` | `FULL_PATH` (por defecto) | Se vuelve a generar el camino completo; el modelo puede reestructurarlo |
| `scope_mode` | `NODES` | Solo se regeneran las unidades listadas |
| `target_node_ids` | `["node_02_practice", …]` | Nodos en el ámbito (obligatorio al menos uno si `scope_mode = NODES`) |
| `target_artifact_ids` | `["art_02_quiz", …]` | Artefactos en el ámbito; si se declaran, el ámbito queda restringido a ellos |
| `target_block_ids` | `["art_02_quiz_b02", …]` | Bloques de **un solo** artefacto ([ADR-014](../08_adrs/ADR-014-block-artifact-body.md), `B-D12`); solo esos bloques cambian. Requiere `scope_mode = NODES`; los nodos o artefactos declarados junto a ellos deben ser los suyos |

Semántica de `NODES`:

* El **ámbito se valida al solicitar** la regeneración (identificador inexistente → HTTP 409), antes de gastar una llamada al modelo. Queda registrado en `review_history`.
* Al modelo se le envía únicamente el subgrafo en ámbito y el prompt exige que solo esas unidades vuelvan.
* El servidor **empalma** la respuesta sobre la versión vigente: lo que queda fuera del ámbito es, por construcción, idéntico a la versión anterior, aunque el modelo devuelva el camino completo con cambios de más.
* Dentro del ámbito, el modelo puede cambiar `title`, `node_type`, `bloom_level`, `mastery_threshold` y el contenido de los artefactos. `node_id`, `artifact_id` y `concept_key` son **inmutables**: un identificador desconocido o un cambio de `concept_key` anula la regeneración.
* En los artefactos con bloques ([ADR-014](../08_adrs/ADR-014-block-artifact-body.md)), un bloque que el modelo devuelve con su `block_id` lo conserva y uno nuevo recibe el siguiente número libre (la misma regla que la edición manual), así que el diff por bloques muestra solo lo que cambió. El modelo no recibe el archivo de un espacio `MEDIA`; el servidor se lo devuelve si el espacio sigue en el artefacto con el mismo `block_id` y `media_kind`.
* **Por bloques** (`target_block_ids`): se rechaza al solicitar (HTTP 409) un bloque desconocido, bloques de dos artefactos, un nodo o artefacto declarado que no sea el de esos bloques, material `TEACHER_MANUAL` y un espacio `MEDIA` que ya tiene archivo (su regla llega con ADR-015 §7; mientras tanto el docente quita primero la imagen). El modelo recibe solo ese artefacto dentro de su nodo. El servidor toma de la respuesta únicamente los bloques pedidos, que deben conservar su clase y, en `TEXT`, su rol (en `MEDIA`, su tipo); el resto del artefacto, del nodo y las aristas vienen de la versión vigente. Un bloque pedido ausente o con otra clase se rechaza y se reintenta una vez, como las demás violaciones del ámbito. Los bloques que el modelo tocó sin que se pidieran quedan en `scope_audit.candidate.ignored_blocks`; los cambiados, en `splice.blocks_updated`. Un bloque editado por el docente fuera de los pedidos no cambia; en regeneraciones más amplias, `TEACHER_EDITED` conserva su regla (`B-D13`).
* Si la versión resultante es igual a la vigente, `generation_metrics.unchanged = true`. La versión se guarda igual y el borrador vuelve a `PENDING_REVIEW`.
* Las aristas con ambos extremos en ámbito las propone el modelo (el resultado debe seguir siendo acíclico); las aristas que cruzan el límite se conservan siempre. Las eliminaciones de artefactos solo se aceptan dentro de un nodo en ámbito.
* Si el modelo omite una unidad pedida, la regeneración se **rechaza**, se reintenta una única vez explicándole la violación y, si vuelve a fallar, responde HTTP 409 sin modificar el borrador.

* En cualquier modo, `bundle_id` y la `version` inicial los asigna el **servicio**: el modelo no puede fijarlos (evita colisiones en el catálogo publicado).

### 2.2 Revisión del plan estructural (esqueleto)

La generación esqueleto-primero agrega una revisión **antes** de materializar contenido (ADR-009). El
`PathSkeleton` se guarda como `PlanDraft` y se somete a su propia máquina de estados; ningún estado de plan
autoriza por sí solo la distribución al estudiante.

```mermaid
stateDiagram-v2
    [*] --> PENDING_PLAN_REVIEW : Esqueleto validado (plan creado)
    PENDING_PLAN_REVIEW --> PENDING_PLAN_REVIEW : PUT (edición estructural, versión + 1)
    PENDING_PLAN_REVIEW --> PLAN_APPROVED : APPROVE
    PENDING_PLAN_REVIEW --> CHANGES_REQUESTED : REQUEST_CHANGES
    PENDING_PLAN_REVIEW --> REJECTED : REJECT
    CHANGES_REQUESTED --> PENDING_PLAN_REVIEW : PUT (edición estructural, versión + 1)
    CHANGES_REQUESTED --> REJECTED : REJECT
    PLAN_APPROVED --> CHANGES_REQUESTED : REQUEST_CHANGES (solo antes de iniciar el trabajo)
    PLAN_APPROVED --> MATERIALIZING : generate (fase 2)
    MATERIALIZING --> MATERIALIZED : todos los nodos completos
    MATERIALIZING --> MATERIALIZATION_FAILED : fallo registrado
    MATERIALIZATION_FAILED --> MATERIALIZING : reintento (solo nodos fallidos)
    MATERIALIZATION_FAILED --> CHANGES_REQUESTED : REQUEST_CHANGES
    MATERIALIZED --> [*]
    REJECTED --> [*]
```

| Desde | Acción | Hacia | Condición |
| :--- | :--- | :--- | :--- |
| `PENDING_PLAN_REVIEW` | `PUT` | `PENDING_PLAN_REVIEW` | Esqueleto válido; `version` + 1 y nueva instantánea |
| `PENDING_PLAN_REVIEW` | `APPROVE` | `PLAN_APPROVED` | Sin errores estructurales; no comprueba multimedia |
| `PENDING_PLAN_REVIEW` | `REQUEST_CHANGES` | `CHANGES_REQUESTED` | Comentario obligatorio |
| `PENDING_PLAN_REVIEW` | `REJECT` | `REJECTED` | Comentario obligatorio; terminal |
| `CHANGES_REQUESTED` | `PUT` | `PENDING_PLAN_REVIEW` | Esqueleto válido; `version` + 1 |
| `CHANGES_REQUESTED` | `REJECT` | `REJECTED` | Comentario obligatorio |
| `PLAN_APPROVED` | `REQUEST_CHANGES` | `CHANGES_REQUESTED` | Solo si no hay trabajo de materialización iniciado |
| `PLAN_APPROVED` | generate | `MATERIALIZING` | Fase 2; crea el trabajo y registra `materialization_job_id` |
| `MATERIALIZING` | job completo | `MATERIALIZED` | Todos los nodos tienen artefactos materializados |
| `MATERIALIZING` | job falla | `MATERIALIZATION_FAILED` | Error por nodo en `generation_metrics` |
| `MATERIALIZATION_FAILED` | retry | `MATERIALIZING` | Reanuda solo los nodos fallidos (fase 2) |
| `MATERIALIZATION_FAILED` | `REQUEST_CHANGES` | `CHANGES_REQUESTED` | Comentario obligatorio |
| `MATERIALIZED` | — | terminal | Los cambios posteriores se tramitan en la revisión del borrador de contenido |

Reglas:

* El **servidor** fija `plan_id` y `version` en cada `PUT`; los `node_id` y `artifact_id` se validan contra el
  patrón canónico y no pueden duplicarse. La asignación canónica de identificadores ocurre en la generación y
  normalización del esqueleto. `plan.version` se incrementa en cada edición estructural y `PlanDraft.revision`
  cuenta las instantáneas.
* La metadata curricular (área, grado, objetivo, Bloom y referencias RAG) es el anclaje de la solicitud
  original y no se reescribe en un `PUT`; solo el título del camino puede ajustarse durante la edición.
* La aprobación del plan revalida el DAG, Bloom, cobertura y reglas de artefactos planificados. No verifica
  `media_material_id` porque todavía no existe contenido; esas condiciones se aplican al aprobar el
  `ReviewableDraft` (§4).
* Cada decisión y edición queda en `review_history` y en una instantánea
  `storage/plans/{plan_id}/r{revision:04d}.json` (últimas cinco). La instantánea guarda el esqueleto completo,
  `plan_version`, estado, motivo y fecha.
* Cuando la materialización produce un `ReviewableDraft`, este guarda `source_plan_id` para conservar la
  trazabilidad plan estructura → borrador de contenido → bundle aprobado.
* El propietario y los `assigned_reviewer_ids` pueden leer, editar y revisar mientras el plan sea editable;
  cualquier otro actor recibe HTTP 403. Un plan `PLAN_APPROVED` ya no admite `PUT`.

### 2.3 Trabajo de materialización y reanudación

La materialización se ejecuta como un **trabajo reanudable** (`MaterializationJob`) y no como una petición
sincrónica larga. `POST /plans/{id}/generate-artifacts` crea el trabajo y responde HTTP 202; un proceso en
segundo plano recorre los nodos y el portal consulta el avance con `GET /plans/{id}/materialization`.

Estados del trabajo:

| Estado | Significado |
| :--- | :--- |
| `QUEUED` | Creado y pendiente de ejecución. |
| `RUNNING` | Recorriendo nodos en orden topológico. |
| `PARTIAL` | Falló un nodo después de completar al menos uno; se conserva el progreso. |
| `COMPLETED` | Todos los nodos tienen artefactos y el borrador fue creado. |
| `FAILED` | Falló el primer nodo o el ensamblado; no hay borrador nuevo. |

Reglas de ejecución:

* Solo un plan en `PLAN_APPROVED` puede iniciar un trabajo. El servicio rechaza un segundo trabajo activo y
  usa un **lock por plan**: materializaciones de planes distintos pueden avanzar en paralelo, pero un plan
  nunca ejecuta dos trabajos a la vez; `PlanDraft.materialization_job_id` registra el trabajo vigente.
* `topological_sort` fija el orden de los nodos. La fase 2 usa `max_parallel_nodes = 1`: un nodo a la vez.
* Antes de cada nodo, `continuity.py` deriva un `ContinuityState` con los conceptos ya enseñados, los errores
  conceptuales ya ejercitados, las aristas de prerrequisito y un extracto acotado del nodo anterior. No es un
  resumen libre del modelo: se calcula del esqueleto y de los artefactos validados, y se registra en
  `NodeJobState.metrics["continuity"]` para observabilidad.
* Cada nodo pasa por `PENDING` → `RUNNING` → `SUCCEEDED` o `FAILED`. El estado se persiste después de cada
  transición, de modo que una caída no pierde el progreso.
* La ejecución es **fail-fast**: al primer nodo fallido se detiene el recorrido. Los nodos ya exitosos
  conservan sus artefactos y no se vuelven a generar; `POST /plans/{id}/materialization/retry` reanuda desde
  los pendientes o fallidos.
* Cada intento usa la clave de idempotencia `(plan_id, node_id, attempt)`, registrada en las métricas del
  nodo. El intento se incrementa antes de llamar al modelo.
* `MaterializationJob.totals` (`MaterializationTotals`) agrega tokens de entrada/salida, latencia, costo
  estimado y tokens de caché de prefijo. El agregado se recalcula y persiste tras cada nodo, viaja al borrador
  como `generation_metrics["totals"]` y alimenta las puertas G4/G5 del plan.
* Un `VIDEO_LESSON` planificado se materializa como **marcador de posición** sin media ni guía; el validador
  descarta cualquier archivo o `VideoProductionBrief` inventado por el modelo. La guía de producción (D-09)
  rellena ese mismo artefacto por su ID y no agrega un duplicado; la aprobación sigue bloqueada hasta que el
  docente sube el video final como material `FINAL`.
* Al completar todos los nodos, `assemble_bundle(...)` congela la estructura y `create_materialized_draft(...)`
  crea el `ReviewableDraft`; después el plan pasa a `MATERIALIZED` y guarda `materialized_draft_id`.
* Si falla un nodo o el ensamblado, el plan pasa a `MATERIALIZATION_FAILED` y el trabajo queda disponible
  para reintento. Un `REQUEST_CHANGES` posterior reabre la planificación estructural.

Persistencia y reanudación:

* Cada trabajo vive en `storage/plans/{plan_id}/jobs/{job_id}.json`, separado de las instantáneas
  `storage/plans/{plan_id}/r{n}.json`. El subdirectorio no interfiere con el listado de planes.
* `NodeJobState.artifacts` guarda los artefactos ya validados de cada nodo exitoso. Esto permite reanudar en
  otra petición o proceso, omitir nodos completados y ensamblar el bundle al final sin volver a llamar al
  modelo. Los artefactos no se exponen como estructura editable: siguen perteneciendo al nodo planificado.

---

## 3. Material de Referencia y Material Definitivo Manual

> **Decidido, pendiente de implementación:** [ADR-015](../08_adrs/ADR-015-teacher-triggered-media.md) añade imágenes por
> espacio (`MediaAsset`), distintas del material `FINAL`: revisión por archivo, aprobación del borrador bloqueada con
> imágenes pendientes y protección de las imágenes subidas al regenerar. [ADR-014](../08_adrs/ADR-014-block-artifact-body.md)
> hace que editar los bloques o una especificación visual marque `TEACHER_EDITED`.

**Bloques en la edición y el material (ADR-014, implementado).** La edición manual conserva los `block_id`
conocidos del artefacto, numera los bloques nuevos (el cliente envía un identificador provisional), vuelve a
derivar `text_content` y `assessment_rubric`, aplica la misma secuencia por tipo que a la salida del modelo y no
permite agregar ni cambiar el archivo de un espacio `MEDIA`. Un material `FINAL` de texto sustituye el contenido
completo, de modo que el artefacto queda sin `blocks`. La guía de video de un `VIDEO_LESSON` con bloques escribe
el resumen del guion en su bloque de texto. El diff de versiones informa por artefacto los bloques agregados,
eliminados, modificados y si cambió el orden.

| Rol | Propósito | Efecto en el sistema |
| :--- | :--- | :--- |
| `REFERENCE` | Aportar contexto (apuntes, guías, PDFs del docente) | El texto extraído (PDF/TXT/MD) se trocea en `chunks.json` y, en cada llamada al modelo, se recuperan los 2 fragmentos más afines al objetivo de esa llamada, citando archivo y página. **Subordinado** al anclaje curricular oficial RAG: si lo contradice, prevalece el currículo oficial. Se puede subir antes de generar (`reference_material_ids`) |
| `FINAL` | Reemplazar el contenido IA de un artefacto por material propio (texto, PDF, imagen o video) | Requiere `target_artifact_id`. Texto → sustituye `text_content`; otros tipos → `media_material_id`. El artefacto pasa a `origin = TEACHER_MANUAL`. Los archivos se **incluyen en el `.bundle`** bajo `media/` con su checksum |

### 3.1 Recuperación del material de referencia (Nivel A: léxica)

Enviar el texto completo de todos los materiales en cada llamada consume contexto y desplaza el anclaje
curricular oficial. Por eso el material `REFERENCE` se fragmenta al subirse y se recupera por relevancia:

* **Fragmentación.** `MaterialStore.save` extrae el texto por página (`extract_material_pages`): un bloque
  sin página para TXT/MD, un bloque por página para PDF e inexistente para imágenes, videos y formatos
  desconocidos. Cada párrafo se trocea en ventanas de `MATERIAL_RAG_CHUNK_CHARS` con
  `MATERIAL_RAG_CHUNK_OVERLAP` de solapamiento, se descartan los fragmentos de texto idéntico y el recorrido
  se detiene en `MATERIAL_RAG_MAX_CHUNKS`, marcando `truncated`. El resultado se persiste en
  `storage/materials/{material_id}/chunks.json` (`MaterialChunkSet`: `schema_version`, `material_id`,
  `material_sha256`, `truncated`, `chunks[]`). Si la escritura falla, la carga del material no falla: solo se
  pierde el índice y se reconstruye en el siguiente uso.
* **Reconstrucción perezosa.** `MaterialStore.get_chunks` reutiliza `chunks.json` solo si su
  `material_sha256` coincide con el del material; si el archivo falta, está corrupto o corresponde a otra
  versión, se regenera a partir del archivo almacenado. Los materiales subidos antes de este cambio se
  indexan solos en su primer uso.
* **Recuperación.** `MaterialRetriever.retrieve_text` reconstruye un índice léxico TF-IDF
  (`EmbeddedVectorStore`, sin dependencias nuevas) por conjunto de materiales, cachea los índices por
  `(materiales, hashes, área, grado)` y selecciona los `MATERIAL_RAG_TOP_K` fragmentos mejor puntuados que
  superen el `MATERIAL_RAG_MIN_SCORE_RATIO` del mejor resultado. El bloque se renderiza como
  `[archivo, p. página]` + texto, se acota a `MATERIAL_RAG_MAX_CONTEXT_CHARS` y se envuelve con
  `llm/teacher_context.py`, que lo declara **datos, no instrucciones** y lo subordina al currículo oficial.
* **Respaldo.** Si no hay fragmentos (material sin texto) o la consulta no coincide con ningún fragmento, se
  recurre al texto completo acotado a `MATERIAL_RAG_FALLBACK_CHARS` cuando
  `MATERIAL_RAG_FALLBACK_FULL = true`; con `false` el prompt va sin material. `MATERIAL_RAG_ENABLED = false`
  desactiva la recuperación y restaura el comportamiento anterior.
* **Propiedad.** `get_reference_materials` deduplica identificadores, rechaza más de
  `MATERIAL_RAG_MAX_MATERIALS` materiales, omite el material `FINAL` y exige que el material lo haya subido
  el solicitante, salvo en la regeneración de un borrador, donde el revisor asignado puede usar el material
  asociado a ese `draft_id`. Una violación responde **HTTP 403**.
* **Extensión.** `MaterialIndex` es el punto de extensión: el Nivel B (índice léxico persistente) y el Nivel
  C (embeddings semánticos) agregan una rama en `build_default_material_index` y una implementación del
  protocolo, sin cambios en los llamadores. Un valor desconocido en `MATERIAL_RAG_BACKEND` falla de forma
  explícita.

Salvaguardas de carga:
* Tamaño máximo configurable (`MAX_UPLOAD_MB`, 100 MB por defecto) → HTTP 413.
* El nombre de archivo se sanea (sin rutas, solo `[A-Za-z0-9._-]`).
* Integridad: SHA-256 por archivo.
* La extracción de texto de un PDF escaneado o corrupto no impide guardar el material; simplemente no aporta contexto.
* Los pesos del bundle deben respetar RNF-04 (bundles ≤ 400 MB); se recomienda al docente videos 720p/MP4 ligeros.

---

## 4. Condiciones de Aprobación

La aprobación tiene dos puertas distintas:

**Plan estructural (`POST /plans/{id}/review`, `APPROVE`).** Revalida el `PathSkeleton` (DAG, Bloom, cobertura
de tipos solicitados, evaluación formativa y reglas de `concept_key`). No comprueba multimedia porque los
artefactos aún no existen. Un plan aprobado solo habilita la materialización.

**Borrador de contenido (`POST /drafts/{id}/review`, `APPROVE`).** Antes de empaquetar verifica:

1. Todo artefacto `VIDEO_LESSON` tiene su video final subido (`media_material_id`). Mientras sea solo una guía de producción, la aprobación se **bloquea** con HTTP 409 y la lista de motivos.
2. Todo `media_material_id` referenciado existe en el almacén.
3. El material multimedia total, imágenes incluidas, no excede **400 MB** por bundle (RNF-04).
4. Ninguna imagen de un espacio `MEDIA` está `PENDING_REVIEW` (ADR-015 §6): el docente debe aceptarla, generar otra o quitarla. Las imágenes aceptadas suman a lo sumo `MEDIA_MAX_BUNDLE_IMAGES_MB` (50 MB por defecto) y toda imagen referenciada existe en el almacén.

(El esquema sintáctico ya fue validado al generar y se revalida en cada edición manual.)

### 4.1 Imágenes de los espacios `MEDIA` (ADR-015, RF-29)

Un espacio `MEDIA` (ADR-014) nace vacío. El docente lo llena desde el portal mientras el borrador es editable
(`PENDING_REVIEW` o `CHANGES_REQUESTED`); la máquina de estados del borrador no cambia.

**`MediaAsset`** (modelo del servidor, `src/shared/models/media_models.py`; en el bundle solo viaja `MediaAssetRef`
con el `asset_id`): `asset_id`, `draft_id`, `artifact_id`, `block_id` (primer espacio al que se asignó),
`media_kind` (solo `IMAGE`), `mime_type` (`image/png`, `image/jpeg` o `image/webp`), `filename`, `sha256`,
`size_bytes`, `width`, `height`, `origin` (`AI_GENERATED` o `TEACHER_MANUAL`), `status`, `created_by`/`created_at`,
`decided_by`/`decided_at` y, solo en las generadas, `provenance` (proveedor, modelo, versión y SHA-256 del prompt,
fecha, costo estimado y latencia). No reutiliza `media_material_id`: ese campo sustituye todo un artefacto.

| `status` | Significado |
| :--- | :--- |
| `PENDING_REVIEW` | Imagen generada que el docente aún no decidió; bloquea la aprobación |
| `ACCEPTED` | Aceptada o subida por el docente; es la única que se empaqueta |
| `REJECTED` | Generada y descartada porque el docente pidió otra o subió la suya |
| `REMOVED` | Quitada del espacio, reemplazada por otra del docente o dejada sin espacio por una regeneración |

Los archivos `REJECTED` y `REMOVED` no se borran: quedan en el almacén para la auditoría. Cada acción añade un
`MediaEvent` a `ReviewableDraft.media_events` (quién, cuándo, qué archivo y qué espacio: `GENERATED`, `UPLOADED`,
`ACCEPTED`, `REJECTED`, `REMOVED`, `PLACED`, `DISCARDED`) y una instantánea del bundle con su motivo (RNF-15).

**Acciones.** *Generar* arma el prompt en el servidor (petición del espacio, título y nivel del nodo, reglas fijas
de estilo: sin texto dentro de la imagen y sin personas identificables) y llama al adaptador de imágenes; la imagen
queda `PENDING_REVIEW`. *Generar otra* deja la anterior `REJECTED`. *Subir* guarda una imagen propia ya `ACCEPTED`
con `origin = TEACHER_MANUAL` y reemplaza la que hubiera. *Quitar* vacía el espacio. Generar sobre una imagen del
docente responde HTTP 409: primero se quita. El servidor valida el archivo por su cabecera, no por su extensión:
PNG, JPEG o WebP, a lo sumo `MEDIA_MAX_IMAGE_MB` (5 MB) y `MEDIA_MAX_IMAGE_EDGE_PX` (2048 px) por lado.

**Empaquetado.** Un espacio de imagen sin archivo aceptado se omite del bundle publicado (el borrador lo conserva).
Cada imagen aceptada viaja en `media/<asset_id>.<ext>` con su SHA-256 en `file_checksums`, y `manifest.json`
añade `media_assets` (`asset_id` → ruta, tipo, SHA-256, tamaño, dimensiones y origen) para que la app muestre la
imagen sin conexión. Un bundle sin imágenes lleva `media_assets` vacío.

**Regeneración (ADR-015 §7).** Cuando un artefacto se regenera, su espacio con imagen generada empieza vacío y esa
imagen queda `REMOVED` (evento `DISCARDED`, actor `system`); la versión anterior la conserva en su instantánea. La
imagen del docente nunca se borra ni se sobrescribe: se conserva en su espacio, y regenerar solo ese espacio por
bloque responde HTTP 409 hasta que el docente la quite. Si la versión nueva ya no trae el espacio, la imagen queda
**sin ubicar**: `GET /drafts/{id}/media` la marca con `unplaced = true` y el docente la coloca en un espacio vacío
o la descarta. Lo que está fuera del ámbito de una regeneración acotada no cambia.

---

## 5. Contrato de API

| Método y ruta | Descripción |
| :--- | :--- |
| `POST /api/v1/materials` (multipart) | Sube material. Campos: `file`, `role`, `description?`, `draft_id?`, `target_node_id?`, `target_artifact_id?` (obligatorio si `FINAL`) |
| `GET /api/v1/materials?draft_id=&role=` | Lista el material propio |
| `POST /api/v1/curriculum/generate-learning-path` | Genera un **borrador** (HTTP 201, `status = PENDING_REVIEW`). Acepta `reference_material_ids` y `requested_artifact_types` (tipos de artefacto deseados, D-04 paso 4) |
| `POST /api/v1/plans` | Genera un **esqueleto** (`PENDING_PLAN_REVIEW`, HTTP 201) con IDs canónicos y valida DAG/Bloom/cobertura; no crea `LearningPathBundle` |
| `GET /api/v1/plans?status=` | Lista los planes visibles al docente o revisor asignado |
| `GET /api/v1/plans/{id}` | Plan completo con nodos, aristas, historial de revisión y métricas |
| `PUT /api/v1/plans/{id}` | Edita la estructura de un plan editable; revalida, incrementa `version` y vuelve a `PENDING_PLAN_REVIEW` |
| `POST /api/v1/plans/{id}/review` | `{action: APPROVE \| REQUEST_CHANGES \| REJECT, comment?}`; comentario obligatorio en cambios/rechazo |
| `GET /api/v1/plans/{id}/versions` | Metadatos de las últimas cinco instantáneas del esqueleto |
| `GET /api/v1/plans/{id}/versions/{revision}` | Esqueleto completo de una instantánea |
| `GET /api/v1/curriculum/skills?subject=&grade_level=&q=` | Lista/busca las destrezas curriculares indexadas por RAG (buscador del asistente, D-04 paso 1) |
| `GET /api/v1/curriculum/skills/{code}` | Detalle de una destreza por código oficial o `fragment_id`, con sus errores conceptuales documentados (selector del editor, D-08) |
| `GET /api/v1/drafts?status=` | Lista los borradores del docente con metadatos de bandeja (área, grado, Bloom, nº de nodos/artefactos, última decisión) |
| `GET /api/v1/drafts/{id}` | Borrador completo con historial |
| `POST /api/v1/drafts/{id}/review` | `{action, comment?, scope_mode?, target_node_ids?, target_artifact_ids?, target_block_ids?, target_node_id?, target_artifact_id?}` (el ámbito se valida aquí si `scope_mode = NODES`) |
| `PUT /api/v1/drafts/{id}/bundle` | Edición manual completa (revalida el esquema; marca `TEACHER_EDITED`) |
| `POST /api/v1/drafts/{id}/materials/{material_id}/attach` | Sustituye el contenido por material `FINAL` |
| `GET /api/v1/drafts/{id}/materials/{material_id}/file` | Archivo del material del borrador con su tipo MIME, p. ej. el video final para reproducirlo en el portal ([ADR-021](../08_adrs/ADR-021-reproduccion-del-video-final-en-el-portal.md)); acceso por el borrador y 404 para material de otro borrador |
| `POST /api/v1/drafts/{id}/regenerate` | Ejecuta la regeneración solicitada aplicando el ámbito y las instrucciones registrados en la decisión |
| `GET /api/v1/drafts/{id}/versions` | Metadatos de las instantáneas conservadas (últimas 5 revisiones), de la más reciente a la más antigua |
| `GET /api/v1/drafts/{id}/versions/{revision}` | Bundle completo de una revisión |
| `GET /api/v1/drafts/{id}/diff?from=&to=` | Cambios entre dos revisiones; sin parámetros compara la versión vigente con la anterior |
| `POST /api/v1/drafts/{id}/nodes/{node_id}/video-lessons` | Genera guion y guía de video; con `artifact_id`, rehace la guía de esa lección si aún no tiene video final (ADR-021) |
| `GET /api/v1/drafts/{id}/artifacts/{artifact_id}/video-brief.md` | Descarga la guía en Markdown |
| `GET /api/v1/drafts/{id}/media` | Imágenes del borrador con el espacio que ocupa cada una (`placed_block_id`) y `unplaced` para las vivas sin espacio |
| `GET /api/v1/drafts/{id}/media/{asset_id}/file` | Descarga el archivo de una imagen (`Content-Type` del archivo) |
| `POST /api/v1/drafts/{id}/blocks/{block_id}/image/generate` | Genera una imagen para el espacio (HTTP 201, `PENDING_REVIEW`); 503 sin adaptador configurado, 502 si el proveedor falla |
| `POST /api/v1/drafts/{id}/blocks/{block_id}/image/upload` (multipart `file`) | Sube una imagen propia (HTTP 201, `ACCEPTED`); 422 si no es PNG/JPEG/WebP o excede los límites |
| `DELETE /api/v1/drafts/{id}/blocks/{block_id}/image` | Quita la imagen del espacio; el archivo se conserva |
| `POST /api/v1/drafts/{id}/media/{asset_id}/accept` | Acepta una imagen `PENDING_REVIEW` |
| `POST /api/v1/drafts/{id}/media/{asset_id}/place` | `{block_id}`: coloca una imagen sin ubicar en un espacio vacío |
| `POST /api/v1/drafts/{id}/media/{asset_id}/discard` | Descarta una imagen sin ubicar |
| `GET /api/v1/curriculum/bundles/{bundle_id}/download` | Solo existe para borradores `APPROVED` |

Códigos: 401 sin identidad (`X-User-Id` inyectado por el API Gateway), 403 sin acceso al borrador, 404 inexistente, 409 transición inválida, violación de ámbito o aprobación bloqueada, 413 archivo excesivo, 422 datos inválidos (p. ej. rechazo sin comentario), 503 ningún nivel de la jerarquía disponible.

---

## 6. Seguridad y Privacidad

* La identidad del docente/responsable la establece el **API Gateway** tras autenticar; el servicio solo exige que esté presente. Un usuario solo accede a los borradores que posee o para los que fue designado como responsable (`reviewer_ids` al generar).
* Se almacenan identificadores seudonimizados, nunca datos personales del estudiante (RNF-14).
* El material subido es contenido del docente: no se reenvía a BACK o NUBE salvo el texto extraído de los materiales `REFERENCE` que él mismo asoció a una generación.

---

## 7. Persistencia

El prototipo guarda cada borrador como un archivo JSON (`storage/drafts/`) y cada material en `storage/materials/<id>/`. Los planes estructurales viven en `storage/plans/<plan_id>.json` con instantáneas en `storage/plans/<plan_id>/r{n}.json`; los trabajos de materialización viven en `storage/plans/<plan_id>/jobs/{job_id}.json`. Todos los accesos están encapsulados en `DraftRepository`, `PlanDraftRepository`, `MaterializationJobRepository` y `MaterialStore`; la vista de contenedores prevé su migración a PostgreSQL y almacenamiento de objetos sin afectar a los servicios.

**Instantáneas de versión (D-07).** Cada commit del borrador (decisión, edición manual, adjuntar material, regeneración) incrementa su **revisión interna** y escribe una instantánea `storage/drafts/{id}/r{n}.json` con el bundle, la revisión, la `bundle_version`, el estado, el motivo del cambio y la fecha. Se conservan las **últimas cinco**; las anteriores se descartan. La revisión interna es la clave (no `bundle.version`), porque la edición manual no incrementa la versión del bundle. Estas instantáneas alimentan `GET /versions`, `GET /diff` y la vista «Cambios de esta versión». La tabla de persistencia definitiva puede sustituirlas por filas versionadas sin alterar el contrato.

**Instantáneas del plan (ADR-009).** El `PlanDraft` mantiene su propio contador `revision`; cada creación,
edición o decisión escribe `storage/plans/{plan_id}/r{revision:04d}.json` con `plan_version`, estado, motivo y
fecha, y conserva las últimas cinco. `GET /plans/{id}/versions` y `.../versions/{revision}` las exponen. Son
independientes de las instantáneas del borrador: el plan conserva la estructura revisada y el borrador conserva
el contenido materializado.
