# Servicio de Generación Curricular en la Nube (`src/cloud_generation_service`)

Este microservicio implementa el **Nivel Nube (Cloud Tier)** de la arquitectura, conforme a los contratos establecidos en [01_cloud_generation_contracts.md](../../../../docs/04_llm_contracts/01_cloud_generation_contracts.md). Su función principal es asistir al docente de áreas STEM en la producción automática y estructurada de caminos de aprendizaje (DAGs) y artefactos educativos anclados al currículo oficial de **Educación General Básica Superior**.

---

## 1. Arquitectura del Pipeline de Generación

```mermaid
flowchart TD
    classDef start fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef process fill:#fff3e0,stroke:#f57c00,stroke-width:2px;
    classDef decision fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px;
    classDef success fill:#e8f5e9,stroke:#388e3c,stroke-width:2px;

    REQ["Petición Docente:<br/>Área: MATHEMATICS<br/>Nivel: EGB_SUPERIOR_9NO<br/>Bloom: APPLY"]:::start --> RAG["Módulo RAG:<br/>CurriculumRetriever<br/>(Destrezas M.4.1.xx / CN.4.x.x,<br/>filtradas por área)"]:::process
    RAG --> PROMPT["Few-Shot Prompt Composer:<br/>Inyección de destrezas oficiales y<br/>ejemplos según Taxonomía de Bloom"]:::process
    PROMPT --> DS["Inferencia por jerarquía:<br/>1.º BACK (servidor propio) → 2.º NUBE (DeepSeek)<br/>Modo JSON estructurado (temperature=0.2)"]:::process
    DS --> VAL{"Validador Sintáctico:<br/>JSON Schema Draft 2020-12<br/>& Pydantic v2"}:::decision
    
    VAL -->|Inválido & Reintentos < 3| REGEN["Bucle de Regeneración:<br/>Prompt con detalle de error sintáctico"]:::process
    REGEN --> DS
    
    VAL -->|Inválido & Reintentos >= 3| ERR["Error 422: Regeneración Agotada"]
    
    VAL -->|Válido| DRAFT["Borrador PENDING_REVIEW<br/>(nada se empaqueta aún)"]:::decision
    DRAFT --> REV{"Revisión docente"}:::decision
    REV -->|Solicita regeneración + instrucciones| REGEN
    REV -->|Solicita cambios| EDIT["Edición manual / material propio"]:::process
    EDIT --> DRAFT
    REV -->|Rechaza| REJ["REJECTED (terminal)"]
    REV -->|Aprueba| PKG["BundlePackager:<br/>1. Serializar graph.json y artifacts/<br/>2. Incluir media del docente<br/>3. Firmar SHA-256 y comprimir .bundle"]:::success
    PKG --> OUT["Bundle APPROVED listo para descarga offline"]:::success
```

El diagrama anterior describe la ruta **one-shot** (`POST /curriculum/generate-learning-path`), que se conserva
como línea base y fallback. El flujo esqueleto-primero (ADR-009) agrega una etapa previa:
`POST /plans` genera solo la estructura (`PathSkeleton`), el docente la revisa y aprueba, y la fase 2 materializa
los artefactos nodo por nodo antes de ensamblar el `LearningPathBundle`. La ruta one-shot no cambia.

---

## 2. Configuración y Variables de Entorno

El microservicio se parametriza mediante un archivo `.env` en la raíz del proyecto o variables del sistema. Para
publicarlo junto con el portal por un túnel de Cloudflare desde Windows, sin claves y con almacenamiento temporal,
ver `GUIA-tunel-cloudflare-windows.md`.

| Variable | Descripción | Valor por Defecto |
| :--- | :--- | :--- |
| `MEDIA_STORAGE_DIR` | Directorio de las imágenes de los espacios `MEDIA` | `src/cloud_generation_service/storage/media` |
| `MEDIA_MAX_IMAGE_MB` / `MEDIA_MAX_IMAGE_EDGE_PX` | Tamaño máximo por imagen y arista máxima en píxeles (PNG, JPEG o WebP) | `5` / `2048` |
| `MEDIA_MAX_BUNDLE_IMAGES_MB` | Presupuesto de imágenes por bundle, dentro de los 400 MB de RNF-04 | `50` |
| `OPENAI_IMAGE_MODEL` | Modelo que genera las imágenes (usa `OPENAI_API_KEY` y `OPENAI_BASE_URL`); vacío = solo se pueden subir | vacío |
| `OPENAI_IMAGE_SIZE` / `OPENAI_IMAGE_QUALITY` | Tamaño y calidad enviados al proveedor | `1024x1024` / `low` |
| `OPENAI_IMAGE_TEXT_INPUT_COST_PER_MILLION_USD` / `OPENAI_IMAGE_OUTPUT_COST_PER_MILLION_USD` | Tarifas para estimar el costo por imagen | `5.00` / `30.00` |
| `DEEPSEEK_API_KEY` | Clave secreta para la API de DeepSeek | `""` (Requerida para llamadas reales) |
| `DEEPSEEK_BASE_URL` | URL base de la API compatible OpenAI | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | Nombre del modelo LLM | `deepseek-chat` / `deepseek-v4.1-flash` |
| `CLOUD_LLM_MODEL` | ID del catálogo usado como modelo cloud por defecto (`proveedor:modelo`); vacío = valor por defecto | `openai:gpt-6-luna` si el grupo de OpenAI lo registra; si no, `deepseek:<DEEPSEEK_MODEL>` (ADR-016) |
| `RICH_CONTENT_ENABLED` | Permite que el prompt por nodo solicite visualizaciones (bloque `VISUAL` en `node-v3` y `node-v4`, `rich_content` en `node-v2`) | `true` |
| `SKELETON_PROMPT_VERSION` | Versión del prompt de esqueleto: `skeleton-v2` (regla de nodos de apoyo: un refuerzo por cada nodo APPLY o superior) o `skeleton-v1` (A/B, selección de modelos y réplica con Luna) | `skeleton-v2` |
| `GENERATION_PROMPT_VERSION` | Versión del prompt de generación en una sola llamada: `bundle-v2` (con el bloque `CONTRATO DE SALIDA` de `LearningPathBundle`) o `bundle-v1` (sin él; A/B, réplica y corrida confirmatoria con Luna) | `bundle-v2` |
| `NODE_PROMPT_VERSION` | Versión del prompt por nodo: `node-v4` (bloques con intervalos sin cota), `node-v3` (bloques; banco de la selección de modelos), `node-v2` (texto libre) o `node-v1` (texto libre sin `rich_content`; A/B del 2026-10-22) | `node-v4` |
| `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`, `OPENAI_INPUT_COST_PER_MILLION_USD`, `OPENAI_OUTPUT_COST_PER_MILLION_USD` | Entrada OpenAI del catálogo; se registra solo con el grupo completo | Ausente (proveedor no registrado) |
| `GEMINI_API_KEY`, `GEMINI_BASE_URL`, `GEMINI_MODEL`, `GEMINI_INPUT_COST_PER_MILLION_USD`, `GEMINI_OUTPUT_COST_PER_MILLION_USD` | Entrada Gemini del catálogo (adaptador nativo); se registra solo con el grupo completo | Ausente (proveedor no registrado) |
| `OPENAI_CACHED_INPUT_COST_PER_MILLION_USD`, `GEMINI_CACHED_INPUT_COST_PER_MILLION_USD` | Opcionales: tarifa de la entrada servida desde caché (`R7` del protocolo de selección); no forman parte del grupo obligatorio | Ausente: la caché se cobra como entrada normal |
| `MAX_REGENERATION_RETRIES` | Límite máximo de reintentos del bucle sintáctico | `3` |
| `GENERATION_TEMPERATURE` | Temperatura de muestreo enviada (DeepSeek en modo de razonamiento y Gemini 3.6+ la ignoran; ver ADR-012) | `0.2` |
| `SEND_SAMPLING_PARAMS` | `false` = no enviar parámetros de muestreo y usar el valor por defecto de cada proveedor (regla `SM-D8` de la selección de modelos) | `true` |
| `LLM_MAX_TOKENS` | Cota opcional de tokens de salida por llamada (incluye materialización por nodo); no usar con modelos de razonamiento | `""` (valor del proveedor) |
| `LLM_MAX_TOKENS_SKELETON`, `LLM_MAX_TOKENS_NODE` | Cota por tipo de llamada (esqueleto, nodo); vacía = `LLM_MAX_TOKENS`. En la selección de modelos es una cota de seguridad igual para todos (`SM-D3`) | `""` |
| `BACK_LLM_BASE_URL` | URL del servidor propio compatible OpenAI (nivel BACK, se intenta antes que la nube) | `""` (nivel desactivado) |
| `BACK_LLM_MODEL` | Modelo auto-hospedado del nivel BACK | `""` |
| `REFORMULATION_TIMEOUT_SECONDS` | Cota de seguridad por nivel de la reformulación que pide la app (regla 7 de ADR-017) contra una conexión colgada; no corta la llamada a los 8 s (RN-D10) | `30` |
| `LLM_MAX_TOKENS_FEEDBACK` | Cota de salida de la corrección y de la reformulación; vacía = `LLM_MAX_TOKENS` | `""` |
| `BACK_LLM_API_KEY` | Clave opcional del servidor propio | `not-needed` |
| `MAX_UPLOAD_MB` | Tamaño máximo de material subido por el docente | `100` |
| `MATERIAL_RAG_ENABLED` | Activa la recuperación por fragmentos del material `REFERENCE`; `false` restaura el envío del texto completo | `true` |
| `MATERIAL_RAG_TOP_K` | Fragmentos recuperados por llamada | `2` |
| `MATERIAL_RAG_CHUNK_CHARS` | Tamaño de ventana al trocear el material | `1200` |
| `MATERIAL_RAG_CHUNK_OVERLAP` | Solapamiento entre fragmentos contiguos | `150` |
| `MATERIAL_RAG_MAX_CHUNKS` | Tope de fragmentos por material (el resto se marca `truncated`) | `250` |
| `MATERIAL_RAG_MAX_MATERIALS` | Materiales de referencia admitidos en una sola generación | `20` |
| `MATERIAL_RAG_MIN_SCORE_RATIO` | Piso de relevancia relativo al mejor fragmento | `0.3` |
| `MATERIAL_RAG_MAX_CONTEXT_CHARS` | Cota del bloque de fragmentos que entra al prompt | `2400` |
| `MATERIAL_RAG_FALLBACK_CHARS` | Cota del texto completo cuando se usa el respaldo | `6000` |
| `MATERIAL_RAG_FALLBACK_FULL` | Usa el texto completo si la recuperación no encuentra fragmentos | `true` |
| `MATERIAL_RAG_BACKEND` | Índice de recuperación; solo `lexical` está implementado (Nivel A) | `lexical` |
| `PLANS_STORAGE_DIR` | Directorio de esqueletos de camino y trabajos de materialización | `src/cloud_generation_service/storage/plans` |
| `BUNDLES_STORAGE_DIR` / `DRAFTS_STORAGE_DIR` / `MATERIALS_STORAGE_DIR` | Directorios de paquetes, borradores y material subido | `src/cloud_generation_service/storage/bundles`, `.../drafts`, `.../materials` |

---

## 3. Ingesta Curricular RAG y Formato PDF

El módulo `rag/` soporta dos fuentes simultáneas de conocimiento:
1. **Semillas Curriculares JSON (`curriculum_data/seed_math_egb.json` y `curriculum_data/seed_science_egb.json`):** Contienen destrezas oficiales del Currículo Nacional de EGB Superior (MINEDUC, 2019) para Matemática (`M.4.x.x`, 16 fragmentos) y Ciencias Naturales (`CN.4.x.x`, 14 fragmentos), 30 destrezas imprescindibles con al menos una por bloque (ampliación `D-25`, `PLAN-curriculum-expansion.md`), cada una con su texto oficial, conceptos clave y errores conceptuales documentados con su fuente. Todas las semillas `*.json` de la carpeta se indexan automáticamente.
2. **Carga Automática de PDFs Oficiales (`curriculum_data/*.pdf`):** Al depositar un PDF curricular en dicha carpeta, el componente `PDFCurriculumLoader` extrae el texto, identifica automáticamente las destrezas con criterio de desempeño mediante expresiones regulares y las indexa en el almacén vectorial embebido `EmbeddedVectorStore`.

La recuperación es **consciente del área**: `retrieve_context(..., subject=..., grade_level=...)` filtra por asignatura, prefiere el mismo grado y descarta fragmentos sin coincidencia léxica o por debajo del 30 % de la mejor puntuación. Así un objetivo de Matemática no recibe fragmentos de Ciencias Naturales (ni viceversa). El detalle de la verificación curricular y de las fuentes está en `FINDINGS-curriculum-rag.md`.

### 3.1 Material de Referencia del Docente (Recuperación Léxica)

El material `REFERENCE` no viaja completo al prompt. Al subirse se extrae por página (un bloque por página en
PDF, sin página en TXT/MD) y se trocea por párrafos en fragmentos con solapamiento, persistidos en
`storage/materials/{material_id}/chunks.json` y atados al SHA-256 del contenido. En cada llamada
—generación one-shot, creación de plan, regeneración y materialización por nodo— `MaterialRetriever` construye
un índice léxico TF-IDF en memoria (`rag/material_index.py`), selecciona los fragmentos más afines a la
consulta, aplica un piso de relevancia, cita `[archivo, p. página]` y acota el bloque a
`MATERIAL_RAG_MAX_CONTEXT_CHARS`. El bloque se envuelve con `llm/teacher_context.py`, que lo marca como
**datos, no instrucciones** y lo subordina al currículo oficial. Si nada supera el piso, el respaldo devuelve
el texto completo (`MATERIAL_RAG_FALLBACK_*`).

La propiedad del material se comprueba antes de recuperar: el solicitante debe haberlo subido, salvo en la
regeneración de un borrador, donde el revisor asignado usa el material asociado a ese `draft_id` (**HTTP 403**
en caso contrario). `MaterialIndex` es la costura para el índice léxico persistente (Nivel B) y para
embeddings semánticos (Nivel C); ningún llamador cambia.

---

## 4. Endpoints de la API REST

Todas las rutas de docente requieren la cabecera `X-User-Id` (identidad seudonimizada inyectada por el API Gateway).

### 4.1 Generar Borrador de Camino de Aprendizaje
* **Ruta:** `POST /api/v1/curriculum/generate-learning-path`
* **Cuerpo de la Petición:**
```json
{
  "subject": "MATHEMATICS",
  "grade_level": "EGB_SUPERIOR_9NO",
  "learning_objective": "Resolver problemas cotidianos mediante ecuaciones de primer grado con una incógnita en Q aplicando propiedades de la igualdad.",
  "bloom_target": "APPLY",
  "model_preference": "deepseek:deepseek-chat",
  "reference_material_ids": ["<id de material REFERENCE subido antes>"],
  "reviewer_ids": ["coordinador_1"],
  "requested_artifact_types": ["THEORETICAL_EXPLANATION", "FORMATIVE_ASSESSMENT"],
  "curriculum_standard_code": "M.4.1.20"
}
```
`curriculum_standard_code` es opcional: la destreza elegida en el asistente, normalizada (mayúsculas, sin prefijo
`MINEDUC-`) y guardada en `generation_request` del borrador; el resumen de `GET /api/v1/drafts` la expone. Sirve para
encontrar los caminos de una destreza (ADR-019). Un valor que no tenga la forma de un código devuelve 422.
* **Respuesta (HTTP 201):** un **borrador** `PENDING_REVIEW` (no hay bundle descargable todavía):
```json
{
  "draft_id": "5c1f...",
  "bundle_id": "a1b2c3d4-e5f6-4a5b-8c9d-0e1f2a3b4c5d",
  "version": 1,
  "status": "PENDING_REVIEW",
  "validation_passed": true,
  "generation_metrics": {
    "regeneration_attempts": 1,
    "total_generation_time_ms": 3420,
    "total_tokens_consumed": 1850,
    "model_used": "deepseek-chat",
    "tier_used": "CLOUD",
    "tier_trace": [
      {"tier": "BACK", "outcome": "SKIPPED_UNAVAILABLE", "detail": "", "latency_ms": 0},
      {"tier": "CLOUD", "outcome": "SUCCEEDED", "detail": "", "latency_ms": 3420}
    ]
  },
  "bundle_payload": { ... }
}
```
Si ningún nivel está disponible: **HTTP 503** con la traza de niveles.

### 4.2 Planificación Esqueleto-Primero

La ruta one-shot anterior sigue disponible como línea base. El flujo de planificación separa la estructura del
contenido: primero se genera y revisa un `PathSkeleton`, y solo después se materializan los artefactos por nodo
(fase 2). Ningún endpoint de esta sección crea un `LearningPathBundle` ni toca el empaquetado.

* `POST /api/v1/plans` — cuerpo equivalente a la generación one-shot (`subject`, `grade_level`,
  `learning_objective`, `bloom_target`, `model_preference`, `reference_material_ids`, `reviewer_ids`,
  `requested_artifact_types` y el opcional `curriculum_standard_code`, que pasa al borrador al materializar).
  Devuelve **HTTP 201** con `plan_id`, `status = PENDING_PLAN_REVIEW`,
  `plan`, `generation_metrics`, `validation_warnings` y `next_step`. El servidor normaliza la propuesta del
  modelo, asigna IDs canónicos y valida DAG, Bloom y cobertura.
* `GET /api/v1/plans?status=` — lista los planes visibles al propietario o a los revisores asignados.
* `GET /api/v1/plans/{plan_id}` — plan completo con historial de revisión. HTTP 403 si el actor no es
  propietario ni revisor.
* `PUT /api/v1/plans/{plan_id}` — edita la estructura de un plan en `PENDING_PLAN_REVIEW` o
  `CHANGES_REQUESTED`; revalida, incrementa `plan.version` y lo devuelve a `PENDING_PLAN_REVIEW`.
* `POST /api/v1/plans/{plan_id}/review` — `{"action": "APPROVE | REQUEST_CHANGES | REJECT", "comment": "..."}`.
  `REQUEST_CHANGES` y `REJECT` exigen comentario. Aprobar solo valida la estructura, no multimedia.
* `GET /api/v1/plans/{plan_id}/versions` y `.../versions/{revision}` — metadatos y esqueleto de las últimas
  cinco instantáneas.
* `POST /api/v1/plans/{plan_id}/generate-artifacts` — inicia la materialización de un plan en `PLAN_APPROVED`.
  Devuelve **HTTP 202** con el `MaterializationJob` en `QUEUED`; la ejecución ocurre en segundo plano. Un segundo
  trabajo activo o un plan en otro estado responde HTTP 409.
* `GET /api/v1/plans/{plan_id}/materialization` — trabajo vigente con `status`, `order`, `nodes`, `totals`,
  `bundle_id`, `draft_id` y `error`. HTTP 404 si el plan aún no tiene trabajo.
* `POST /api/v1/plans/{plan_id}/materialization/retry` — reanuda un plan en `MATERIALIZATION_FAILED` con
  **HTTP 202**. Los nodos `SUCCEEDED` se omiten; solo se reintentan los fallidos o pendientes.

Los trabajos se guardan en `storage/plans/{plan_id}/jobs/{job_id}.json` e incluyen los artefactos validados de
los nodos exitosos para permitir la reanudación entre peticiones. La ejecución es secuencial
(`max_parallel_nodes = 1`) y fail-fast; el estado se persiste después de cada nodo. `totals` agrega tokens de
entrada/salida, latencia, costo estimado y aciertos de caché de prefijo, y el mismo agregado viaja al borrador
en `generation_metrics["totals"]`.

Errores: 401 sin `X-User-Id`, 403 sin acceso, 404 plan/material/trabajo inexistente, 409 transición inválida,
segundo trabajo activo o aprobación bloqueada, 422 esqueleto inválido o generación agotada, 503 ningún nivel
disponible.

### 4.3 Catálogo Curricular para el Portal Docente
Alimenta el buscador de destrezas del asistente de generación (D-04 paso 1) y el selector de errores
conceptuales del editor de artefactos (D-08); ambos requieren `X-User-Id`.
* **Ruta:** `GET /api/v1/curriculum/skills?subject=&grade_level=&q=&limit=`
* **Descripción:** Lista o busca (semánticamente) las destrezas indexadas por el módulo RAG. Devuelve
  `fragment_id`, `curriculum_standard_code`, `topic`, `subject`, `grade_level`, `official_source`,
  `content_text`, `key_concepts` y `documented_misconceptions`.
* **Ruta:** `GET /api/v1/curriculum/skills/{code}` — detalle de una destreza por código oficial
  (`M.4.1.20`) o `fragment_id` (`MINEDUC-M.4.1.20`); **HTTP 404** si no está indexada.

### 4.4 Material del Docente
* `POST /api/v1/materials` (multipart): `file`, `role` (`REFERENCE` | `FINAL`), `description?`, `draft_id?`, `target_node_id?`, `target_artifact_id?` (obligatorio si `FINAL`). Un material `REFERENCE` se trocea al guardarse (ver §3.1).
* `GET /api/v1/materials?draft_id=&role=`.
* `POST /api/v1/drafts/{draft_id}/materials/{material_id}/attach`: sustituye el contenido del artefacto por el material `FINAL`.
* `GET /api/v1/drafts/{draft_id}/materials/{material_id}/file`: devuelve el archivo de un material del borrador, como el video final que reproduce el portal (ADR-021); responde 404 si el material no es de ese borrador.

### 4.5 Revisión Docente
* `GET /api/v1/drafts?status=` y `GET /api/v1/drafts/{draft_id}`. El listado incluye metadatos de bandeja:
  `subject`, `grade_level`, `bloom_target`, `node_count`, `artifact_count`, `reference_material_count`,
  `regeneration_count`, `owner_id`, `assigned_reviewer_ids`, `last_decision`, `published_sha256` y fechas.
* `POST /api/v1/drafts/{draft_id}/review` con `{"action": "APPROVE | REQUEST_CHANGES | REQUEST_REGENERATION | REJECT", "comment": "...", "scope_mode": "FULL_PATH | NODES", "target_node_ids": [...], "target_artifact_ids": [...], "target_block_ids": [...], "target_node_id": "...", "target_artifact_id": "..."}` (comentario obligatorio salvo `APPROVE`). `APPROVE` empaqueta el `.bundle` con sumas SHA-256 (sin firma criptográfica). Con `scope_mode = NODES` el ámbito se valida aquí contra la versión vigente (identificador inexistente → HTTP 409). `target_block_ids` limita la regeneración a bloques de un solo artefacto (ADR-014, `B-D12`); también responde HTTP 409 con bloques de dos artefactos, material `TEACHER_MANUAL` o un espacio `MEDIA` que ya tiene archivo.
* `PUT /api/v1/drafts/{draft_id}/bundle`: edición manual (revalida el esquema y marca `TEACHER_EDITED`). Con bloques (ADR-014): un bloque nuevo lleva un `block_id` provisional único que el servidor reemplaza por el siguiente número del artefacto; los conocidos se conservan; el servidor vuelve a derivar `text_content` y `assessment_rubric`, aplica la misma secuencia por tipo que a la salida del modelo (HTTP 422 si no se cumple) y no admite agregar ni cambiar el `asset` de un espacio `MEDIA`.
* `POST /api/v1/drafts/{draft_id}/regenerate`: ejecuta la regeneración solicitada. Con `FULL_PATH` reescribe el camino y conserva el material `TEACHER_MANUAL`; con `NODES` envía al modelo solo el subgrafo en ámbito y **empalma** la respuesta sobre la versión vigente, de modo que el resto no cambia. Un modelo que omita una unidad pedida se rechaza y se reintenta una vez; al segundo fallo responde HTTP 409 sin tocar el borrador. Con bloques (ADR-014) el modelo recibe `<bundle_actual>` sin campos derivados ni archivos de medios; los bloques que devuelve con su `block_id` lo conservan, los nuevos reciben el siguiente número y el servidor devuelve el archivo a los espacios `MEDIA` que siguen en su lugar. Con `target_block_ids` el modelo recibe solo ese artefacto y el servidor cambia solo esos bloques (`prompt_mode = regeneration_block`, `splice.blocks_updated`). El informe va en `generation_metrics` (`scope`, `prompt_mode`, `splice`, `scope_audit`, `media_restored`, `unchanged`); `unchanged = true` indica que el modelo devolvió el mismo contenido (la versión se guarda igual).
* `POST /api/v1/drafts/{draft_id}/new-version` (ADR-019, RU-D11): versión nueva de un camino aprobado como **borrador sucesor** (mismo `bundle_id`, `version + 1`, `PENDING_REVIEW`, copias propias de las imágenes, procedencia en `generation_request`). Solo el autor (`403`), desde la última versión aprobada y sin otra versión nueva abierta (`409`). La versión aprobada se sigue distribuyendo hasta aprobar la nueva; `APPROVED` sigue siendo terminal.
* `GET /api/v1/drafts/{draft_id}/versions` y `GET /api/v1/drafts/{draft_id}/versions/{revision}`: metadatos y bundle de las instantáneas conservadas (últimas cinco).
* `GET /api/v1/drafts/{draft_id}/diff?from=&to=`: cambios entre dos revisiones; sin parámetros compara la versión vigente con la anterior.

### 4.6 Guía de Producción Manual de Video
* `POST /api/v1/drafts/{draft_id}/nodes/{node_id}/video-lessons` con `{"instructions": "...", "max_duration_seconds": 120}`: el LLM genera guion, prompts por escena, pasos y checklist (artefacto `VIDEO_LESSON`). Con `"artifact_id"` rehace la guía de esa lección en lugar de añadir otra, si aún no tiene video final (ADR-021); el error se devuelve antes de llamar al modelo.
* `GET /api/v1/drafts/{draft_id}/artifacts/{artifact_id}/video-brief.md`: descarga la guía en Markdown.
* La aprobación del borrador se bloquea (HTTP 409) hasta que el docente suba el video final como material `FINAL`.

### 4.6.1 Imágenes de los Espacios `MEDIA` (ADR-015)
* `GET /api/v1/drafts/{draft_id}/media`: imágenes del borrador con `placed_block_id` y `unplaced`.
* `GET /api/v1/drafts/{draft_id}/media/{asset_id}/file`: el archivo de una imagen.
* `POST /api/v1/drafts/{draft_id}/blocks/{block_id}/image/generate`: genera una imagen (queda `PENDING_REVIEW`). Responde **503** si `OPENAI_IMAGE_MODEL` u `OPENAI_API_KEY` están vacíos y **502** si el proveedor falla.
* `POST /api/v1/drafts/{draft_id}/blocks/{block_id}/image/upload` (multipart `file`): sube una imagen propia (queda `ACCEPTED`, `TEACHER_MANUAL`).
* `DELETE /api/v1/drafts/{draft_id}/blocks/{block_id}/image`, `POST .../media/{asset_id}/accept`, `.../place` (`{"block_id"}`) y `.../discard`.
* La aprobación del borrador se bloquea (HTTP 409) mientras haya una imagen `PENDING_REVIEW`. Solo actúan el propietario y los responsables designados, y solo con el borrador editable. Detalle en `docs/03_data_model/04_review_and_material_model.md` §4.1.

### 4.7 Descarga de Paquete Offline
* **Ruta:** `GET /api/v1/curriculum/bundles/{bundle_id}/download?version=1`
* **Descripción:** Descarga el archivo `learning_path_{bundle_id}_v{version}.bundle` (ZIP con verificación SHA-256, `media/` del docente y aprobación en `manifest.json`). **Solo existe para borradores aprobados.**

### 4.8 Sincronización Upstream de Telemetría
* **Ruta:** `POST /api/v1/sync/upstream`
* **Descripción:** En pruebas locales con datos ficticios se inyecta `TelemetryStore` mediante `app.dependency_overrides[get_telemetry_store]` con una ruta temporal. HTTP 200 confirma los identificadores de intentos y sesiones tras guardar el lote, incluidos los reenvíos idénticos. Si cambia el cliente o el contenido para la misma pareja de tipo e identificador, HTTP 409 revierte el lote. Sin almacén o ante un fallo de SQLite se devuelve HTTP 503. En ambos errores la bandeja conserva los pendientes. No se consolidan los niveles de dominio. Ver [ADR-024](../../../../docs/08_adrs/ADR-024-telemetria-sintetica.md).

### 4.9 Sincronización Downstream de Bundles Pendientes
* **Ruta:** `POST /api/v1/sync/downstream`
* **Descripción:** Al recuperar internet, el móvil envía su catálogo local `{client_id, installed_bundles: [{bundle_id, version}]}` y recibe `pending_bundles`: la última versión **aprobada** de cada bundle que no tiene o tiene en una versión anterior, con `payload_sha256` y `download_url`. El cliente descarga cada uno, verifica el SHA-256 y solo entonces lo instala. Con el campo opcional `class_code`, solo se ofrecen los bundles asignados a ese curso (código inexistente: `404`; mal formado: `422`). Ver [03_offline_sync_model.md](../../../../docs/03_data_model/03_offline_sync_model.md).

### 4.10 Cursos y código de clase (D-03, E-01)
* **Rutas del docente** (con `X-User-Id`; solo el propietario del curso): `POST /api/v1/courses` `{name}` crea el curso con su código (`201`); `GET /api/v1/courses` lista los propios; `POST /api/v1/courses/{course_id}/class-code` regenera el código (el anterior deja de valer); `PUT` y `DELETE /api/v1/courses/{course_id}/bundles/{bundle_id}` asignan o quitan un camino. Solo se asigna un camino con una versión aprobada (`409` si no la tiene). Si el docente es propietario o revisor, el curso recibe siempre su última versión aprobada; si es de otro docente, se usa **tal como está** (ADR-019): el curso guarda la versión aprobada de ese momento en `reused_versions` y `sync/downstream` la sirve aunque el autor apruebe otra. Quitar el camino borra también esa versión.
* **Ruta de la app:** `GET /api/v1/sync/classes/{class_code}` valida el código y responde el nombre del curso y cuántos caminos publicados tiene asignados, sin datos del docente.
* **Almacenamiento:** un JSON por curso en `storage/courses/` (`COURSES_STORAGE_DIR`). Código en `governance/course_service.py` y `api/course_routes.py`; pruebas en `tests/unit/test_courses.py`. Diseño en `PLAN-consumo-material.md` (CM-D10).

### 4.11 Catálogo compartido de caminos (ADR-019)
* `GET /api/v1/shared-paths?skill_code=&status=&subject=&grade_level=` (con `X-User-Id`): caminos de **otros**
  docentes, aprobados (`APPROVED`) o en revisión (`IN_REVIEW`: pendiente, con cambios o en regeneración); nunca los
  rechazados. Con `skill_code`, solo los de esa destreza: primero los generados para ella (`match = SKILL`, código
  registrado con `curriculum_standard_code`) y después los anteriores cuyo RAG recuperó el código (`RELATED`). Cada
  resumen trae título, objetivo, área, grado, Bloom, estado, `has_approved_version`, versión, nodos, recursos, destreza y
  fecha; **no** trae propietario, revisores, `draft_id` ni historial (RU-D4). Un código mal formado o un estado que no
  sea `APPROVED`/`IN_REVIEW` devuelve `422`.
* `GET /api/v1/shared-paths/{bundle_id}`: el mismo resumen más el `bundle` de su última versión aprobada (o, si nunca se
  aprobó, de la versión en revisión), de solo lectura; `404` si no existe o está rechazado.
* `POST /api/v1/shared-paths/{bundle_id}/fork` (`201`): **crear mi versión**. Otro camino a nombre del docente
  (`bundle_id` nuevo, versión 1, `PENDING_REVIEW`) desde la versión que muestra el catálogo, con `derived_from` y
  `copy_reason = OWN_VERSION`; hereda solo los campos pedagógicos de la petición del autor, recibe copias protegidas
  de las imágenes (`copied_from_asset_id`: no se regeneran; el docente las quita primero) y comparte el material de
  referencia del autor. `404` si el camino no existe o está rechazado.
* Código en `governance/shared_catalog.py` y `api/shared_path_routes.py`; pruebas en `tests/unit/test_shared_paths.py`.
  Plan: `PLAN-reutilizar-caminos.md`, F2.

### 4.12 Avisos de versión nueva (ADR-019)
* `GET /api/v1/notifications` (con `X-User-Id`): un aviso `PATH_UPDATE` por camino que el docente usa tal como está y
  cuyo autor aprobó una versión más nueva: título, `current_version`, `new_version`, cursos afectados y `changes` (mismo
  formato que `/drafts/{id}/diff`), sin datos del autor. No se guardan: se calculan desde los cursos y las versiones.
* `POST /api/v1/notifications/{bundle_id}/accept`: los cursos del docente pasan a la versión nueva; devuelve los cursos.
* `POST /api/v1/notifications/{bundle_id}/reject` (`201`): copia en borrador a nombre del docente desde la versión que
  usaba (identidad nueva, procedencia `derived_from`); sus cursos siguen en esa versión y no se vuelve a avisar hasta una
  versión aún más nueva (`Course.declined_versions`). Sin actualización pendiente, ambas responden `404`.
* Código en `governance/path_updates.py`, `governance/draft_copy.py` y `api/notification_routes.py`; pruebas en
  `tests/unit/test_path_updates.py`.

### 4.13 Corrección de la resolución a pedido del estudiante (ADR-020, extensión experimental)

* `POST /api/v1/feedback/correction`: la app la llama cuando el estudiante pulsa «Pedir ayuda al modelo» con
  internet. Exige un código de clase válido (403 si no), rechaza campos no declarados (422) y resuelve la tarea
  `MEDIUM` en BACK → NUBE con los guardrails de la corrección; si ningún nivel da un texto válido, 503 con la traza.
* Prompt `cloud.feedback_correction` (`feedback-correction-v3`: error, regla general y ejemplo con otros números).
  Sin límite de tiempo propio desde el 2026-11-26 (RS-D10): rige el del cliente del proveedor.
* Código en `feedback/` (`correction_prompt.py`, `correction_guardrails.py`, `correction_service.py`) y
  `api/feedback_routes.py`; contrato en `01_cloud_generation_contracts.md` §3.8; pruebas en
  `tests/unit/test_feedback_correction.py`.

### 4.14 Reformulación de la plantilla en el servidor (regla 7 de ADR-017)

* `POST /api/v1/feedback/reformulation`: la app la llama sola, con internet, cuando el modelo local no está listo o su
  reformulación falló, venció o no superó los guardrails, y muestra el texto cuando llega, aunque pase de 8 s (RN-D10). Exige un
  código de clase válido (403 si no), rechaza campos no declarados (422) y resuelve la tarea `LIGHT` en BACK → NUBE con
  los guardrails del modelo local (R-GD01 15–40, R-GD02, R-GD02b, R-GD03, R-GD04, R-GD05); si ningún nivel da un
  texto válido, 503 con la traza y la app conserva la plantilla.
* Prompt `cloud.feedback_reformulation` (`feedback-reformulation-v1`: la instrucción local `t2_reformulacion_v4` con
  salida JSON), cota de seguridad por nivel `REFORMULATION_TIMEOUT_SECONDS`.
* Código en `feedback/` (`reformulation_prompt.py`, `reformulation_guardrails.py`, `reformulation_service.py`) y
  `api/feedback_routes.py`; contrato en `01_cloud_generation_contracts.md` §3.9; pruebas en
  `tests/unit/test_feedback_reformulation.py`; plan en
  `PLAN-reformulacion-servidor.md`.

---

## 5. Módulos de Gobernanza y Jerarquía

| Paquete | Responsabilidad | Documento |
| :--- | :--- | :--- |
| `governance/` | `ReviewService`, `DraftRepository`, `MaterialStore`, `PlanReviewService`, `PlanDraftRepository`, `CourseService` y `CourseRepository` (cursos y código de clase, §4.10) | [04_review_and_material_model.md](../../../../docs/03_data_model/04_review_and_material_model.md) |
| `llm/tiered_generation.py` | Generación BACK → NUBE con traza y `provider_used`; `generate_skeleton`, `generate_bundle`, `generate_node_artifacts` y `generate_video_brief` | [04_inference_tier_hierarchy.md](../../../../docs/04_llm_contracts/04_inference_tier_hierarchy.md) |
| `llm/model_catalog.py` | `ModelCatalog` y `ModelDescriptor`: lista blanca `proveedor:modelo` con URL, clave, precios, capacidades y parámetros ignorados o rechazados por el proveedor y modo de razonamiento declarado (ADR-012) | [ADR-010](../../../../docs/08_adrs/ADR-010-model-catalog-and-provider-adapters.md) |
| `llm/base.py`, `llm/client_factory.py` | Protocolo `TextGenerationClient` y selección del adaptador por proveedor | [ADR-010](../../../../docs/08_adrs/ADR-010-model-catalog-and-provider-adapters.md) |
| `llm/openai_compatible_client.py` | Cliente para DeepSeek, OpenAI y el nivel BACK (modo JSON y métricas) | [04_inference_tier_hierarchy.md](../../../../docs/04_llm_contracts/04_inference_tier_hierarchy.md) |
| `llm/gemini_client.py` | Adaptador del endpoint nativo `generateContent` de Gemini (roles, `systemInstruction` y métricas propias) | [04_inference_tier_hierarchy.md](../../../../docs/04_llm_contracts/04_inference_tier_hierarchy.md) |
| `llm/skeleton_prompt.py`, `validation/skeleton_validator.py` | Prompt, normalización y reglas del `PathSkeleton` | [01_cloud_generation_contracts.md](../../../../docs/04_llm_contracts/01_cloud_generation_contracts.md) |
| `llm/node_prompt.py`, `validation/node_validator.py` | Prompt (`PROMPT_VERSION_NODE = "node-v4"`, bloques; `node-v3` y `node-v2` seleccionables), contrato y validación de la materialización por nodo, incluidos los bloques (`validation/block_rules.py`) y `rich_content` legado (`CARTESIAN_PLOT`) | [01_cloud_generation_contracts.md](../../../../docs/04_llm_contracts/01_cloud_generation_contracts.md) |
| `llm/prompt_registry.py` | Registro de los cinco prompts (`cloud.skeleton`, `cloud.node`, `cloud.generation`, `cloud.regeneration`, `cloud.video_brief`): versión, huella SHA-256 sobre el renderizado canónico y `prompt_metadata` para las métricas de cada llamada | [07_prompt_registry.md](../../../../docs/04_llm_contracts/07_prompt_registry.md), [ADR-012](../../../../docs/08_adrs/ADR-012-prompt-registry-and-effective-parameters.md) |
| `rag/material_chunks.py`, `rag/material_index.py`, `rag/material_retriever.py` | Troceo del material del docente, índice recuperable y selección con cita de archivo/página | [04_review_and_material_model.md](../../../../docs/03_data_model/04_review_and_material_model.md) |
| `llm/teacher_context.py` | Envoltorio del bloque de material del docente en la generación, el esqueleto y la materialización por nodo (la regeneración y la guía de video aún no lo usan: hallazgo F4) | [04_review_and_material_model.md](../../../../docs/03_data_model/04_review_and_material_model.md) |
| `continuity.py` | `ContinuityState` determinista entre nodos y su resumen para métricas | [04_review_and_material_model.md](../../../../docs/03_data_model/04_review_and_material_model.md) |
| `materialization/service.py`, `job_models.py`, `job_repository.py` | Trabajo reanudable, estado por nodo, persistencia y ejecución secuencial fail-fast | [04_review_and_material_model.md](../../../../docs/03_data_model/04_review_and_material_model.md) |
| `materialization/assembly.py` | Ensamblado del bundle con estructura congelada y entrega al flujo de revisión | [04_review_and_material_model.md](../../../../docs/03_data_model/04_review_and_material_model.md) |
| `llm/video_brief_prompt.py` | Prompt y render de la guía de video | [06_video_production_brief_contract.md](../../../../docs/04_llm_contracts/06_video_production_brief_contract.md) |

> El almacenamiento de borradores y materiales del prototipo es en archivos (`storage/drafts/`, `storage/materials/`);
> los planes estructurales viven en `storage/plans/` con instantáneas por revisión. Se sustituye por
> PostgreSQL/objetos sin afectar a los servicios.
