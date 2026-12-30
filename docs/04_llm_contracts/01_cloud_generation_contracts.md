# Especificación de Contratos de Integración con LLMs: Nivel Nube (VP-03 / VP-04)

El presente documento define los contratos de interfaz formal, los esquemas de intercambio de datos, los mecanismos de **Few-Shot Prompting** alineados con la **Taxonomía de Bloom**, el anclaje curricular vía **RAG (Retrieval-Augmented Generation)** y la especificación de la **capa de validación sintáctica con bucle de regeneración automática**, en cumplimiento de los requisitos del sistema y 01_PROPUESTA.md.

---

## 1. Arquitectura del Pipeline de Generación en la Nube

El servicio de generación en la nube implementa una arquitectura por capas desacoplada del proveedor específico de LLM (DeepSeek, OpenAI, Gemini), garantizando trazabilidad y optimización del consumo de tokens:

```mermaid
flowchart TD
    classDef step fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef decision fill:#fff3e0,stroke:#f57c00,stroke-width:2px;
    classDef loop fill:#ffebee,stroke:#d32f2f,stroke-width:2px;
    classDef ok fill:#e8f5e9,stroke:#388e3c,stroke-width:2px;

    P1["1. Entrada Docente<br/>(Objetivo STEM, EGB Superior, Bloom)"]:::step
    P2["2. Recuperador RAG<br/>(Búsqueda semántica en currículo oficial)"]:::step
    P3["3. Formulación de Prompt<br/>(Inyección Few-Shot + Fragmentos RAG)"]:::step
    P4["4. Inferencia por jerarquía BACK → NUBE<br/>(Modo JSON estructurado)"]:::step
    P5{"5. Validador Sintáctico<br/>(JSON Schema Validation)"}:::decision
    P6["6. Registro de Fallo & Reintento<br/>(Prompt con diagnóstico de error)"]:::loop
    P7["7. Borrador PENDING_REVIEW<br/>(revisión docente: aprobar / cambios / regenerar / rechazar)"]:::ok

    P1 --> P2
    P2 --> P3
    P3 --> P4
    P4 --> P5
    P5 -->|Inválido & Reintentos < 3| P6
    P6 --> P4
    P5 -->|Válido| P7
    P5 -->|Inválido & Reintentos >= 3| P8["Fallo Notificado al Docente<br/>(Fallback con plantillas base)"]:::loop
```

### 1.1 Catálogo de Modelos y Adaptadores de Proveedor (ADR-010)

La generación depende del protocolo `TextGenerationClient` (`is_configured()`,
`invoke_structured_generation(messages) -> (payload, metrics)`), no de una clase por proveedor. El
`ModelCatalog` (`llm/model_catalog.py`) es una **lista blanca** de descriptores inmutables identificados como
`proveedor:modelo`:

| Proveedor | Adaptador | Registro en el catálogo | Capacidades declaradas |
| :--- | :--- | :--- | :--- |
| DeepSeek | `OpenAICompatibleClient` | Siempre (línea base); clave opcional | `supports_reasoning_tokens`, `supports_cache_metrics` |
| OpenAI | `OpenAICompatibleClient` | Solo con `OPENAI_API_KEY`, `OPENAI_MODEL` y ambos costos | `supports_cache_metrics` |
| Gemini | `GeminiClient` (endpoint nativo `generateContent`) | Solo con `GEMINI_API_KEY`, `GEMINI_MODEL` y ambos costos | `supports_reasoning_tokens`, `supports_cache_metrics` |
| BACK (auto-hospedado) | `OpenAICompatibleClient` | Solo con `BACK_LLM_BASE_URL` y `BACK_LLM_MODEL` | Ninguna métrica de caché o razonamiento; costo 0 |

`build_text_client(descriptor)` selecciona el adaptador. El modelo cloud por defecto es `CLOUD_LLM_MODEL`
(por defecto `deepseek:<DEEPSEEK_MODEL>`), nunca una constante de código. Un grupo de variables incompleto
omite el proveedor con una advertencia en el registro, en lugar de impedir el arranque.

**Identificadores y errores.** `POST /curriculum/generate-learning-path`, `POST /plans`,
`POST /drafts/{id}/regenerate` y `POST /drafts/{id}/nodes/{node_id}/video-lessons` aceptan
`model_preference` como **ID del catálogo** (`proveedor:modelo`); vacío significa el modelo por defecto. Un ID
no registrado, o un ID del nivel BACK usado como modelo cloud, devuelve **HTTP 422** con
`Modelo no registrado en el catálogo: <id>.` o `El nivel BACK no se selecciona como modelo cloud.`

**Parámetros enviados frente a efectivos (ADR-012, `SM-D8`).** Cada descriptor declara
`ignored_sampling_params` (parámetros que el proveedor documenta como aceptados sin efecto: la temperatura y las
penalizaciones en el modo de razonamiento de DeepSeek, activo por defecto; `temperature`, `top_p` y `top_k` en
Gemini 4 y Gemini 3.6+), `unsupported_sampling_params` (rechazados; el cliente nunca los envía: la temperatura en `gpt-6-luna`) y
`reasoning_mode`. Con `SEND_SAMPLING_PARAMS=false` los clientes no envían muestreo y rige el valor por defecto
del proveedor. Cada llamada registra `params_sent`, `params_documented_ignored` (lo enviado que el proveedor
ignora), `reasoning_mode`, `served_model` (`model` de la respuesta compatible OpenAI o `modelVersion` de Gemini),
`max_tokens_param` (nombre con que la API recibió la cota de salida; vacío sin cota) y, en los proveedores
compatibles OpenAI, `system_fingerprint`. El bucle de reparación conserva estos campos de la llamada aceptada en
las métricas del esqueleto y de cada nodo. Los parámetros de muestreo ignorados por OpenAI quedan sin declarar
hasta verificarlos en las corridas de humo (`R5`).

**Reproducibilidad.** `scripts/manual_skeleton_first_eval.py` y `scripts/run_ab_evaluation.py` registran en su
manifiesto `model` (ID del catálogo), `provider`, `base_url`, `temperature`, `send_sampling_params`,
`ignored_sampling_params`, `reasoning_mode` y `max_tokens`, y por llamada los campos de parámetros y de prompt
(`prompt_id`, `prompt_version`, `prompt_sha256`); hacen la verificación previa sobre la clave del descriptor
resuelto. Para la selección de modelos (`MODEL_SELECTION_PROTOCOL.md`), el arnés acepta `--model <id del
catálogo>` y `--arms skeleton_first`, desactiva el nivel BACK y calcula el desglose de costo con los precios del
modelo evaluado; `scripts/run_model_selection.py` ejecuta las ternas balanceadas con tope de gasto y
`scripts/analyze_model_selection.py` produce el análisis pareado contra la línea base. La evaluación desactiva la cadena de respaldo para
comparar condiciones equivalentes.

---

## 2. Inyección de Contexto RAG y Few-Shot Prompting (Bloom)

### 2.1 Especificación del Esquema de Recuperación RAG
Para asegurar el rigor curricular y eliminar alucinaciones pedagógicas, el módulo RAG recupera fragmentos verificados del currículo nacional de Educación General Básica Superior:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://thesis.edu/schemas/rag_context_injection.json",
  "title": "RAGContextPayload",
  "type": "object",
  "required": ["query_objective", "retrieved_fragments"],
  "properties": {
    "query_objective": { "type": "string" },
    "target_grade": { "type": "string", "enum": ["EGB_SUPERIOR_8VO", "EGB_SUPERIOR_9NO", "EGB_SUPERIOR_10MO"] },
    "retrieved_fragments": {
      "type": "array",
      "minItems": 0,
      "maxItems": 4,
      "items": {
        "type": "object",
        "required": ["fragment_id", "curriculum_standard_code", "official_source", "content_text", "relevance_score"],
        "properties": {
          "fragment_id": { "type": "string" },
          "curriculum_standard_code": { "type": "string", "example": "CN.4.3.1" },
          "official_source": { "type": "string" },
          "content_text": { "type": "string" },
          "relevance_score": { "type": "number", "minimum": 0.0, "maximum": 1.0 }
        }
      }
    }
  }
}
```

`retrieved_fragments` puede estar vacío si el área no tiene destrezas indexadas (por ejemplo, Física, Química o
Tecnología en el prototipo) o si ningún fragmento supera el umbral relativo de relevancia. En ese caso el prompt
lo declara explícitamente y exige apoyarse en el currículo oficial de EGB Superior; **no** se rellenan fragmentos
de otra área. La recuperación filtra por `subject`, prefiere el mismo `grade_level` y descarta fragmentos con
puntuación cero o inferior al 30 % de la mejor coincidencia. El proceso de verificación y las fuentes están en
`FINDINGS-curriculum-rag.md`.

### 2.2 Estructura del Prompt con Taxonomía de Bloom
El prompt inyecta 2 a 3 ejemplos Few-Shot correspondientes al nivel cognitivo solicitado:

```
[SYSTEM PROMPT]
Eres un diseñador instruccional experto en pedagogía STEM para Educación General Básica Superior (estudiantes de 12 a 15 años).
Debes generar artefactos educativos rigurosamente estructurados en formato JSON.
No generes introducciones, texto conversacional ni markdown fuera del bloque JSON.

Reglas obligatorias:
1. Basar todo el contenido conceptual en los fragmentos curriculares provistos (RAG).
2. Alinear la complejidad al nivel cognitivo de Bloom especificado: {{bloom_level}}.
3. En las evaluaciones, formular exactamente 1 respuesta correcta y 3 distractores.
4. Cada distractor debe representar un error conceptual típico (misconception) de estudiantes de EGB Superior.
5. Proveer al menos 2 plantillas estáticas parametrizadas para retroalimentación local con los marcadores {concept}, {student_error}, {guiding_question}.

[FEW-SHOT EXAMPLES]
--- Ejemplo Nivel Bloom: APPLY (Física - Segunda Ley) ---
Input: "Calcular fuerza con masa y aceleración"
Output: {
  "artifact_type": "PRACTICE_EXERCISE",
  "content_payload": {
    "text_content": "Un agricultor empuja una carretilla de 40 kg con una aceleración de 1.5 m/s². ¿Qué fuerza neta aplica?",
    "hints": ["Recuerda que F = m · a", "Multiplica la masa (kg) por la aceleración (m/s²)"],
    "assessment_rubric": {
      "question_prompt": "¿Cuál es la fuerza neta aplicada a la carretilla?",
      "options": [
        {"option_id": "opt_1", "text": "60 N", "is_correct": true, "pedagogical_explanation": "Correcto: F = 40 kg · 1.5 m/s² = 60 N."},
        {"option_id": "opt_2", "text": "26.6 N", "is_correct": false, "pedagogical_explanation": "Dividiste la masa para la aceleración.", "misconception_type": "INVERSE_OPERATION_ERROR"},
        {"option_id": "opt_3", "text": "41.5 N", "is_correct": false, "pedagogical_explanation": "Sumaste masa y aceleración.", "misconception_type": "ADDITIVE_CONFUSION_ERROR"}
      ]
    },
    "static_templates": [
      {
        "template_id": "tpl_apply_01",
        "feedback_category": "MISCONCEPTION_REMEDIATION",
        "raw_template_text": "Notamos que obtuviste {student_error}. Recuerda que la fuerza requiere multiplicar masa por aceleración. ¿Qué resultado obtienes al multiplicar {concept}?",
        "variables": ["student_error", "concept"]
      }
    ]
  }
}
```

El bloque anterior es ilustrativo. El prompt implementado está en `llm/prompt_templates.py`
(`build_generation_messages`), con un único ejemplo de matemáticas, y tiene dos versiones registradas
([registro de prompts](07_prompt_registry.md)). `bundle-v1`, la de la comparación de flujos (A/B, réplica y corrida
confirmatoria con GPT6 Luna), solo nombra el esquema `LearningPathBundle` y muestra el ejemplo. `bundle-v2` (vigente
desde el 2026-12-04) le agrega un bloque `CONTRATO DE SALIDA` con los valores enumerados y los campos obligatorios
del esquema, en la misma forma que los contratos de los prompts de esqueleto y de nodo (§3.3, §3.4); una prueba lo
compara con el JSON Schema y con esos prompts. `GENERATION_PROMPT_VERSION=bundle-v1` selecciona la versión anterior.
En las dos, el cliente pide al proveedor el modo JSON (`json_object`), que garantiza la sintaxis, no el esquema; la
validación del esquema queda a cargo del servidor (§3).

---

## 3. Especificación de la Capa de Validación Sintáctica y Bucle de Regeneración

### 3.1 Algoritmo de Decisión y Autocorrección
Para garantizar que ningún artefacto malformado ingrese al motor de adaptación ni sea empaquetado hacia el cliente móvil, se establece el siguiente algoritmo determinista:

```python
def generate_and_validate_artifact(
    prompt: str, 
    llm_client: LLMProviderAdapter, 
    schema: dict, 
    max_retries: int = 3
) -> ValidatedArtifact:
    """
    Ejecuta la inferencia del LLM en la nube y aplica validación sintáctica estricta
    con bucle de regeneración correctiva ante errores de esquema.
    """
    current_prompt = prompt
    attempts = 0

    while attempts < max_retries:
        attempts += 1
        raw_response, token_usage = llm_client.invoke_structured_json(current_prompt)
        
        # Validación sintáctica contra JSON Schema
        validation_result = json_schema_validate(instance=raw_response, schema=schema)
        
        if validation_result.is_valid:
            log_metrics(success=True, attempts=attempts, tokens=token_usage)
            return ValidatedArtifact(payload=raw_response, attempts=attempts, tokens=token_usage)
        
        # Si la validación falla, construir prompt correctivo con feedback sintáctico
        error_details = validation_result.formatted_errors()
        current_prompt = f"{prompt}\n\n[ATENCIÓN: Tu respuesta anterior falló la validación sintáctica]:\n{error_details}\nCorrige los errores y genera nuevamente el JSON estrictamente conforme al esquema."
        log_metrics(success=False, attempts=attempts, error_details=error_details)

    raise ArtifactRegenerationExhaustedError(
        f"Se excedió el límite máximo de {max_retries} intentos de regeneración."
    )
```

**Respuestas vacías o con JSON malformado.** Los adaptadores (`OpenAICompatibleClient`, `GeminiClient`) miden la
llamada antes de parsear y, si el contenido está vacío, no es JSON o no es un objeto, lanzan
`MalformedStructuredResponseError` con el texto crudo y las métricas. `generate_with_retry_loop` y el bucle de la
guía de video la tratan como un intento fallido más: suman sus tokens y su costo, registran el error en
`failed_attempts`, reenvían el texto crudo (salvo si está vacío) y piden el JSON completo. Por eso un JSON
malformado ya no escala de inmediato al siguiente nivel de la jerarquía; solo escala si se agotan los reintentos.
Este manejo corrige el hallazgo F3 de
`PROMPT_ENGINEERING_REVIEW_2026-10-23.md`;
el A/B de Fase 4 (`cec8273`) se ejecutó sin él.

### 3.2 Contrato de Regeneración Acotada (D-07)

El bucle de §3.1 valida la **sintaxis** de una generación nueva. La modificación de un borrador exige además
resolver qué partes del camino están autorizadas a cambiar, porque la literatura de edición con LLM muestra que
las instrucciones locales se cumplen de forma imperfecta (*CanItEdit*, *EDIT-Bench*): el modelo reescribe lo que
no se le pidió.

**Dos prompts distintos.** La primera generación (`build_generation_messages`) describe el camino completo. La
regeneración usa `build_regeneration_messages`, que se **ancla a la versión vigente**: el bundle actual viaja
etiquetado en el prompt (`<bundle_actual>`), las instrucciones del docente van al final (posición de mayor
atención), el sistema declara inmutables `bundle_id`, `node_id`, `artifact_id`, `concept_key` y `block_id`, y un
ejemplo few-shot muestra el formato del parche (SOLO los nodos y artefactos devueltos, sin comentarios ni texto
extra). Desde `regeneration-v2` el prompt incluye las clases de bloque y las secuencias por tipo del prompt de nodo
(constantes compartidas en `llm/node_prompt.py`; `regeneration-v3` usa las de `node-v4`) y el few-shot edita un artefacto con bloques: cambia un bloque,
conserva los demás con su `block_id` y agrega uno nuevo sin identificador.

**Vista compacta de `<bundle_actual>`.** El bundle viaja en JSON compacto (sin sangría) y, en los artefactos con
bloques, sin `text_content`, `assessment_rubric`, `speech_text` ni el `asset` de los espacios `MEDIA`
(`prompt_templates.regeneration_view`): el servidor deriva los tres primeros y conserva el archivo, así que lo que
el modelo escriba en ellos se descartaría. Los artefactos sin bloques viajan completos. En siete borradores locales
de corridas reales (texto libre, sin bloques) el bloque ocupa entre el 68 % y el 79 % de los caracteres anteriores;
en el bundle del few-shot, con bloques, el 57 %. Son caracteres, no tokens; los tokens se miden en la corrida `R5`.

**El alcance declarado decide qué viaja al modelo** (§2.1 de
[04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md)):

| `scope_mode` | Qué se envía al modelo | Garantía |
| :--- | :--- | :--- |
| `FULL_PATH` | El bundle completo | El modelo puede reestructurar; el servidor solo rescata el material `TEACHER_MANUAL` |
| `NODES` | Solo el subgrafo en ámbito (nodos y artefactos pedidos) + una nota que describe el límite | **Localidad estructural**: lo que queda fuera no puede cambiar, aunque el modelo devuelva el camino entero |
| `NODES` + `target_block_ids` | Solo el artefacto que contiene los bloques, dentro de su nodo, + una nota que nombra los bloques y declara el resto de solo lectura (`prompt_mode = regeneration_block`) | **Localidad por bloque**: solo cambian los bloques pedidos, con la misma clase y rol; el resto del artefacto, el nodo y las aristas vienen de la versión vigente |

**La garantía es del servidor, no del prompt.** En `NODES` el servicio empalma (`bundle_editor.splice_units`)
la respuesta sobre la versión vigente: descarta todo lo que quede fuera del ámbito, conserva las aristas que
cruzan el límite, exige que los identificadores y `concept_key` coincidan, verifica que el grafo siga siendo
acíclico y reinserta el material `TEACHER_MANUAL` que el modelo intente sobrescribir. El prompt anclado y la
temperatura 0.0 reducen la variación, pero no son la garantía.

**Auditor de cambios y política de rechazo.** Tras la generación, `change_audit` compara el resultado con la
versión vigente: registra en `generation_metrics.scope_audit` qué trajo el modelo fuera del ámbito (y fue
descartado) y verifica la localidad del empalme antes de entregar. Si el modelo omite una unidad pedida, se
**rechaza y se reintenta una sola vez** añadiendo al prompt la violación detectada; si el segundo intento también
falla, la regeneración responde HTTP 409 y el borrador conserva su versión. Nunca hay divergencia silenciosa ni
pérdida de material propio. `GET /drafts/{id}/diff` expone el cambio resultante entre revisiones consecutivas.

**Bloques y medios en la regeneración (fase 3b de `PLAN-block-artifacts.md`).** La validación de la respuesta
recibe la versión vigente y aplica la regla de identidad de §3.6. Antes del empalme,
`block_rules.restore_media_assets` devuelve el `asset` a cada espacio `MEDIA` que conserva su `block_id` y su
`media_kind`; los restaurados quedan en `generation_metrics.media_restored`. `generation_metrics.unchanged` es
`true` cuando la versión resultante tiene el mismo contenido que la vigente, para que el portal avise al docente; la
versión se guarda igual, de modo que la solicitud queda resuelta y auditada.

**Regeneración por bloque (fase 4a, `B-D12`).** `bundle_editor.splice_units` toma de la respuesta solo los bloques
pedidos (por `block_id`) y rechaza uno ausente o con otra clase o rol (`ScopeViolationError`: un reintento y luego
HTTP 409). `change_audit.verify_locality` comprueba además que ningún otro bloque, campo del artefacto o campo del
nodo cambió y que todas las aristas se conservan. El informe agrega `splice.blocks_updated` y
`scope_audit.candidate.ignored_blocks` (bloques que el modelo tocó sin que se pidieran y el empalme descartó).

### 3.3 Contrato de Generación Esqueleto-Primero (ADR-009)

La ruta one-shot de §2 sigue siendo la línea base y el fallback. El flujo de planificación añade una etapa
previa: el modelo propone **solo la estructura** (`SkeletonProposal`) y el docente la revisa antes de que el
servicio materialice los artefactos nodo por nodo.

**Prompt.** `llm/skeleton_prompt.py` define `SYSTEM_SKELETON_DESIGNER_PROMPT`, un few-shot compacto con un tema
distinto al ejemplo de matemáticas y `build_skeleton_messages(...)`. El prefijo `system + few-shot` es constante
para aprovechar el cache de prefijos del proveedor; la solicitud concreta (objetivo, grado, Bloom, fragmentos
RAG, material del docente y tipos solicitados) va después y las instrucciones finales al cierre. El prompt
prohíbe escribir contenido de artefactos, inventar IDs de servidor, generar ciclos o usar markdown. La versión
vigente es `PROMPT_VERSION_SKELETON = "skeleton-v2"`: su regla 9 pide un nodo `REMEDIATION` por cada nodo estándar
de nivel APPLY o superior y por cada concepto con errores documentados, y aceleración solo cuando un estudiante con
dominio previo pueda saltar nodos (RF-16). Su ejemplo aplica la regla con dos refuerzos, porque el ejemplo de
`skeleton-v1`, con un solo refuerzo, fijaba esa cantidad
(hallazgos). `skeleton-v1` se conserva
byte a byte y se elige con `SKELETON_PROMPT_VERSION=skeleton-v1`. El validador avisa, sin bloquear, cuando un nodo
estándar APPLY o superior queda sin refuerzo.

**Contrato de salida del modelo.** El modelo usa etiquetas locales y no recibe ni devuelve identificadores
canónicos (el ejemplo es un extracto de un nodo; una propuesta generada debe tener 3–8 nodos y un DAG válido):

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
      "rationale": "Introduce la igualdad y las propiedades que se conservan al operar.",
      "planned_artifacts": [
        { "artifact_type": "CONTEXTUAL_ANALOGY", "purpose": "Dar sentido cotidiano a la igualdad." },
        { "artifact_type": "FORMATIVE_ASSESSMENT", "purpose": "Comprobar si distingue una igualdad válida." }
      ]
    }
  ],
  "edges": [
    { "source_node_key": "n1", "target_node_key": "n2", "edge_type": "PREREQUISITE" }
  ]
}
```

**Normalización del servidor.** `normalize_proposal(proposal, request, rag_context)`:

1. Valida la propuesta contra `skeleton_proposal.json` y `SkeletonProposal`.
2. Asigna `plan_id` (UUID) y `version = 1`.
3. Convierte `node_key` en `node_01`, `node_02`, … en el orden propuesto.
4. Asigna `artifact_id = art_{nodo:02d}_{artefacto:02d}`.
5. Reescribe las aristas a `node_id` canónicos.
6. Toma `title` de la propuesta y `subject`, `target_level`, `learning_objective` y `bloom_target` de la
   solicitud; las referencias RAG se extraen de los `curriculum_standard_code` recuperados, no del modelo.
7. Rechaza etiquetas duplicadas o aristas que referencien `node_key` inexistentes.

**Validación semántica.** `SkeletonValidator.validate(payload, *, mode, strict)` devuelve
`(is_valid, obj, errors, warnings)` y aplica:

| Regla | Generación (`strict=True`) | Edición manual (`strict=False`) |
| :--- | :--- | :--- |
| 3–8 nodos | Error | 1–8; advertencia si hay menos de 3 |
| Un solo DAG, sin auto-lazos ni aristas duplicadas | Error | Error |
| Aristas a nodos existentes | Error | Error |
| `REMEDIATION_BRANCH` / `ACCELERATION_SHORTCUT` con `trigger_condition` | Error | Error |
| Al menos un nodo en `bloom_target`; ninguno por encima | Error | Error |
| Cobertura de todos los tipos solicitados | Error | Advertencia |
| Al menos una `FORMATIVE_ASSESSMENT` | Error si no se solicitaron tipos; si no, advertencia | Advertencia si el docente la retiró |
| `concept_key` duplicada solo entre estándar y remediación/aceleración | Advertencia | Advertencia |
| Componentes desconectados o sin camino de prerrequisitos primero→último | Advertencia | Advertencia |

**Bucle de reparación.** `SkeletonLoopController` usa el mismo `generate_with_retry_loop` que los bundles:
adjunta la respuesta fallida, añade los errores como turno de reparación y reintenta hasta
`MAX_REGENERATION_RETRIES`. Al agotar el cap lanza `SkeletonGenerationExhaustedError`; la ruta lo mapea a HTTP
422. Los niveles BACK → NUBE se conservan mediante `TaskComplexity.HEAVY`, y `generation_metrics` registra
`prompt_id`, `prompt_version`, `prompt_sha256` ([registro de prompts](07_prompt_registry.md), ADR-012), `regeneration_attempts`, `validation_passed`, tokens, latencia, `tier_used` y `tier_trace`.

**Flujo HTTP.** `POST /api/v1/plans` genera el esqueleto y crea un `PlanDraft` en
`PENDING_PLAN_REVIEW`; `PUT /plans/{id}` edita la estructura; `POST /plans/{id}/review` aprueba, solicita
cambios o rechaza. Ningún endpoint de esta fase crea un `LearningPathBundle` ni toca el empaquetado.

### 3.4 Contrato de Materialización por Nodo

Una vez aprobado el plan, la materialización genera contenido **nodo por nodo**. El prompt vive en
`llm/node_prompt.py` (`SYSTEM_NODE_MATERIALIZER_PROMPT`, `build_node_messages`, `PROMPT_VERSION_NODE = "node-v4"`).
`node-v4` pide el cuerpo de cada artefacto como bloques (§3.6, ADR-014) y describe los intervalos sin cota de la
recta numérica (B-D16); `node-v3`, la versión del banco de la selección de modelos, solo difiere en eso y se elige con
`NODE_PROMPT_VERSION=node-v3`. El few-shot de ambas muestra una analogía con un
espacio de imagen, un ejemplo resuelto con gráfica y pasos, y una evaluación. `node-v2` (texto libre con
`rich_content`) se conserva byte a byte y se elige con `NODE_PROMPT_VERSION=node-v2`; las métricas de cada llamada
registran la versión usada.
El prefijo `system + few-shot` es constante; después viajan el esqueleto compacto completo, hasta dos fragmentos
RAG locales, las referencias curriculares globales, el estado de los nodos previos y la especificación exacta del
nodo actual. Las instrucciones del docente quedan al final.

El estado previo se calcula de forma determinista en `continuity.py` (`ContinuityState`,
`build_continuity_state`), no con un resumen libre del modelo:

* conceptos ya enseñados (`concept_key`) y errores conceptuales ya ejercitados;
* aristas de prerrequisito relevantes;
* un extracto acotado del texto de los artefactos del nodo inmediatamente anterior;
* la entrada compacta del nodo siguiente (título, tipo, Bloom, `concept_key` y tipos planificados).

El resumen derivado se registra en `NodeJobState.metrics["continuity"]` (conceptos, errores, número de aristas
y longitud del extracto) sin duplicar el texto completo.

**Contrato de salida.** `NodeArtifactsPayload` contiene `node_id` y `artifacts`. El modelo debe devolver
exactamente los `artifact_id` y `artifact_type` planificados, sin nodos ni aristas adicionales:

```json
{
  "node_id": "node_02",
  "artifacts": [
    {
      "artifact_id": "art_02_01",
      "artifact_type": "WORKED_EXAMPLE",
      "content_payload": {
        "text_content": "Ejemplo resuelto paso a paso.",
        "hints": ["Aplica la operación inversa en ambos lados."],
        "static_templates": [
          {
            "template_id": "tpl_01",
            "feedback_category": "SOCRATIC_HINT",
            "raw_template_text": "Recuerda que {rule}.",
            "variables": ["rule"]
          }
        ]
      }
    }
  ]
}
```

**Validación.** `validation/node_validator.py` aplica, además de Pydantic:

| Regla | Efecto |
| :--- | :--- |
| `node_id` y conjunto de artefactos exactos | Error y reparación |
| IDs duplicados, tipos cambiados o artefactos extra/omitidos | Error y reparación |
| `FORMATIVE_ASSESSMENT` con exactamente una opción correcta y 2–5 opciones | Error y reparación |
| Cada distractor con `misconception_type` y explicación pedagógica | Error y reparación |
| Desde `node-v5` (ADR-018): cada marcador usado en las plantillas tiene su valor (`content_payload.feedback_variables` para `{rule}`, `{guiding_question}` y `{concept}`; `error_summary` en cada distractor para `{student_error}`), sin marcadores dentro de los valores y sin `error_summary` en la opción correcta | Error y reparación |
| Plantillas con solo `{student_error}`, `{rule}`, `{guiding_question}`, `{concept}` y `variables` coherentes | Error y reparación |
| `text_content` útil y pistas no vacías en práctica/evaluación | Error y reparación |
| `origin` declarado por el modelo | Se reemplaza por `AI_GENERATED` |
| `VIDEO_LESSON` con media o guía inventada | Se elimina; queda como placeholder sin `media_material_id` ni `video_brief` |

`TieredGenerationService.generate_node_artifacts(...)` usa `TaskComplexity.MEDIUM` y el mismo bucle genérico de
reparación acotada. Al agotar los reintentos lanza `NodeGenerationExhaustedError`. Las métricas incluyen
`node_id`, `prompt_id`, `prompt_version`, `prompt_sha256`, intentos, tokens de entrada/salida, tokens de razonamiento (los modelos de
razonamiento los facturan como salida), latencia, costo estimado, tokens de caché de prefijo, `tier_used`,
`tier_trace`, advertencias de validación, `failed_attempts` (errores por intento) y el `continuity` derivado.

**Video planificado y guía D-09.** `ReviewService.add_video_lesson(...)` rellena por ID el `VIDEO_LESSON`
planificado que todavía no tiene guía ni media; solo agrega un artefacto `vid_*` nuevo cuando el nodo no tiene
un marcador disponible (comportamiento histórico). La aprobación permanece bloqueada mientras el artefacto no
tenga `media_material_id`, y el material `FINAL` se adjunta con `target_artifact_id` sobre ese mismo artefacto.

**Ensamblado y congelamiento de estructura.** `materialization/assembly.py` recibe el `PathSkeleton` aprobado y
un mapa `node_id -> artefactos`. `splice_node_into_skeleton(...)` actúa como guarda: rechaza nodos desconocidos,
artefactos extra/omitidos, tipos cambiados y cualquier campo `nodes`/`edges` en la respuesta. `assemble_bundle(...)`
solo crea `LearningNode` cuando el contenido existe, conserva el orden, IDs, títulos, tipos, Bloom, umbrales,
`concept_key` y aristas del esqueleto, asigna un `bundle_id` nuevo con `version = 1`, copia
`curriculum_metadata` y vuelve a ejecutar `SyntacticValidator`. Un nodo sin artefactos es un error: nunca se
ensambla un bundle con nodos vacíos.

`create_materialized_draft(...)` entrega el bundle a `ReviewService.create_draft` con la solicitud original del
plan, `source_plan_id`, `plan_version`, `materialization_job_id`, las métricas por nodo en
`generation_metrics["per_node"]`, el agregado del camino en `generation_metrics["totals"]` y los
`reference_material_ids` copiados del plan. El resultado queda en `PENDING_REVIEW`; la aprobación y el
empaquetado siguen el flujo existente.

**Costo y latencia.** `MaterializationJob.totals` (`MaterializationTotals`) acumula nodos por estado, intentos,
tokens de entrada/salida (con la parte de razonamiento), latencia, costo estimado y tokens de caché de prefijo;
se recalcula y persiste tras cada nodo. El cliente lee `prompt_cache_hit_tokens` / `prompt_cache_miss_tokens` (o
`prompt_tokens_details.cached_tokens`) cuando el proveedor los informa. La cota opcional `LLM_MAX_TOKENS` se
envía en cada llamada con el nombre que declara el descriptor (`max_tokens_param`: `max_tokens` en DeepSeek y
BACK, `max_completion_tokens` en OpenAI, que rechaza `max_tokens` con error 400 según la corrida de humo `R5` del
2026-10-26; Gemini usa `maxOutputTokens`) y por defecto queda vacía. **No conviene fijarla en modelos de
razonamiento**: el presupuesto se consume primero en el razonamiento interno y la respuesta puede quedar vacía.
`LLM_MAX_TOKENS_SKELETON` y `LLM_MAX_TOKENS_NODE` fijan una cota por tipo de llamada (vacías = la global); la
selección de modelos las usa como cota de seguridad igual para todos los modelos (`SM-D3`). Cada llamada
registra `finish_reason` y `truncated` (cierre por cota: `length` o `MAX_TOKENS`); el bucle de reparación suma
`truncated_calls`, registra `finish_reasons` (uno por llamada) y `max_call_completion_tokens` (mayor salida de
una sola llamada, para verificar la holgura de la cota) y marca cada intento fallido con `truncated`,
`finish_reason` y `completion_tokens`.

**Trabajo reanudable y flujo HTTP.** La materialización no se ejecuta dentro de una petición sincrónica larga.
`MaterializationService` crea un `MaterializationJob` con el orden topológico y el estado `PENDING` de cada nodo,
marca el plan como `MATERIALIZING` y lo ejecuta en segundo plano:

* `POST /api/v1/plans/{plan_id}/generate-artifacts` → **HTTP 202** con el trabajo en `QUEUED`. Solo acepta un
  plan en `PLAN_APPROVED` y rechaza (HTTP 409) un segundo trabajo activo.
* `GET /api/v1/plans/{plan_id}/materialization` → estado actual del trabajo, con `status`, `order`, `nodes`,
  `totals`, `bundle_id`, `draft_id` y `error`.
* `POST /api/v1/plans/{plan_id}/materialization/retry` → **HTTP 202** para reanudar un plan en
  `MATERIALIZATION_FAILED`; los nodos `SUCCEEDED` se omiten y solo se reintentan los fallidos o pendientes.

Cada trabajo se persiste en `storage/plans/{plan_id}/jobs/{job_id}.json` mediante
`MaterializationJobRepository`. El archivo conserva los artefactos validados de los nodos exitosos, de modo que
un reintento no depende de la memoria del proceso. La ejecución es secuencial (`max_parallel_nodes = 1`) y
fail-fast: al primer nodo fallido se detiene, el plan pasa a `MATERIALIZATION_FAILED` y el trabajo queda como
`PARTIAL` (si ya había nodos exitosos) o `FAILED`. Cada intento registra la clave
`(plan_id, node_id, attempt)` en las métricas del nodo. Al completar todos los nodos, el servicio ensambla el
bundle, crea el `ReviewableDraft` y marca el plan como `MATERIALIZED`.

### 3.5 Contrato de Contenido Enriquecido (`rich_content`)

> **En implementación:** [ADR-014](../08_adrs/ADR-014-block-artifact-body.md) (cuerpo por bloques) y
> [ADR-015](../08_adrs/ADR-015-teacher-triggered-media.md) (imágenes a pedido del docente, nunca durante la
> materialización). El contrato, la validación (§3.6) y el prompt `node-v3` (§3.4) ya existen; faltan los clientes y
> las clases visuales nuevas de PLAN-block-artifacts.md.

Un artefacto materializado puede incluir una visualización declarativa y opcional. El esquema del bundle, los
modelos Pydantic y esta especificación se actualizan juntos; `text_content` sigue siendo obligatorio y debe ser
autosuficiente.

* **Campo:** `content_payload.rich_content` (`CartesianPlotSpec`), con `kind = "CARTESIAN_PLOT"` y
  `spec_version = 1` en esta versión. Detalle de campos, límites y ejemplo en
  [01_learning_path_graph_spec.md](../03_data_model/01_learning_path_graph_spec.md#41-contenido-enriquecido-del-artefacto-rich_content).
* **Generación:** con `node-v3` y `node-v4`, la visualización es un bloque `VISUAL` (`CARTESIAN_PLOT` para conceptos lineales;
  `NUMBER_LINE`, `SIMULATION` y `BLOCK_DIAGRAM` según el concepto, ADR-014 §6) y `RICH_CONTENT_ENABLED=false` cambia la regla por “No incluyas bloques VISUAL.”. Con `node-v2`, la
  regla 11 pide `rich_content` solo cuando el concepto es una función o ecuación lineal y el artefacto no es
  `VIDEO_LESSON`, y el mismo indicador la cambia por “No incluyas `rich_content`.”. La validación sigue aceptando
  `rich_content` en artefactos sin bloques.
* **Validación:** `NodeArtifactValidator` rechaza `rich_content` en `VIDEO_LESSON` con
  `El artefacto '<id>' es VIDEO_LESSON y no admite rich_content.`; los rangos invertidos producen
  `x_min debe ser menor que x_max.` / `y_min debe ser menor que y_max.` desde Pydantic, y el bucle de reparación
  los devuelve al modelo.
* **Prohibición de código:** ni el servidor ni los clientes ejecutan HTML/JS producido por el modelo. El portal y
  la app interpretan la especificación con un componente confiable y muestran texto alternativo, descripción
  larga y respaldo textual (RNF-17).
* **Auditoría:** `rich_content` está en `_PAYLOAD_FIELDS` de `governance/change_audit.py`, de modo que una
  visualización modificada aparece en el diff de versiones.

**Métricas por proveedor.** Cada llamada agrega `provider` (valor del descriptor: `deepseek`, `openai`,
`gemini`, `back`) a sus métricas, y `generate_bundle`, `generate_skeleton`, `generate_node_artifacts` y
`generate_video_brief` devuelven además `provider_used` junto a `tier_used` y `tier_trace`. `estimated_cost_usd`
se calcula con los precios por millón de tokens del descriptor, no con una constante de código.

---
### 3.6 Validación del Cuerpo por Bloques (ADR-014)

Las reglas viven en `validation/block_rules.py` y se aplican a la salida de materialización por nodo
(`NodeArtifactValidator`), a los bundles completos que devuelve un modelo (camino de un solo paso y regeneración,
`RegenerationLoopController`) y a la edición manual del docente.

* **Identidad:** el servidor asigna los `block_id` (`<artifact_id>_b01`, `_b02`, …) con `resolve_block_ids`. Sin
  versión previa (materialización por nodo, camino de un solo paso) numera por posición. En la regeneración y en la
  edición manual conserva un `block_id` que ya existía en ese artefacto de la versión vigente y no se repite, y da
  a cualquier otro (nuevo, repetido, de otro artefacto o inventado) el siguiente número libre después del mayor
  conocido (`B-O6`). Así, un bloque insertado no desplaza los identificadores de los siguientes y el diff por
  bloques muestra solo el cambio real. Si el modelo propuso un identificador que se reemplaza, queda una advertencia.
* **Campos derivados:** antes de validar, el servidor reemplaza `text_content` y `assessment_rubric` por los que
  derivan los bloques; el modelo no necesita escribirlos. Si el texto derivado tiene menos de 10 caracteres útiles,
  el error es `El texto de los bloques debe sumar al menos 10 caracteres útiles.`
* **Secuencia por tipo:** una secuencia no admitida produce
  `la secuencia de bloques [0:TEXT:PROBLEM, 1:STEPS, …] no cumple la regla de WORKED_EXAMPLE: …` con la regla
  completa, que el bucle de reparación devuelve al modelo. El servidor no reordena ni completa bloques.
* **Prohibiciones:** `blocks` junto a `rich_content`; un `asset` en un espacio `MEDIA`; `final_answer` vacío en los
  pasos de un ejemplo resuelto; una explicación teórica sin `DEFINITION` ni `EXPLANATION`. La pregunta de un
  `PRACTICE_EXERCISE` sigue las mismas reglas de opciones que una evaluación formativa.
* **Artefactos sin bloques:** conservan exactamente las reglas anteriores.

## 4. Especificación del Contrato OpenAPI 3.1 (API Gateway Cloud)

A continuación se describe el contrato de los endpoints de generación curricular en la nube:

```yaml
openapi: 3.1.0
info:
  title: Cloud Curriculum Generation & Telemetry API
  version: 1.0.0
  description: Servicios para generación asistida de caminos STEM y recepción de telemetría offline.
paths:
  /api/v1/curriculum/generate-learning-path:
    post:
      summary: Genera un BORRADOR de camino de aprendizaje STEM (DAG) pendiente de revisión docente
      operationId: generateLearningPath
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [subject, grade_level, learning_objective, bloom_target]
              properties:
                subject:
                  type: string
                  enum: [MATHEMATICS, PHYSICS, CHEMISTRY, NATURAL_SCIENCES, TECHNOLOGY]
                grade_level:
                  type: string
                  enum: [EGB_SUPERIOR_8VO, EGB_SUPERIOR_9NO, EGB_SUPERIOR_10MO]
                learning_objective:
                  type: string
                  minLength: 10
                  example: "Comprender y aplicar la Primera y Segunda Ley de Newton en problemas cotidianos"
                bloom_target:
                  type: string
                  enum: [REMEMBER, UNDERSTAND, APPLY, ANALYZE, EVALUATE, CREATE]
                model_preference:
                  type: string
                  example: deepseek:deepseek-chat
                  description: ID del catálogo (`proveedor:modelo`); vacío = modelo por defecto (CLOUD_LLM_MODEL). Aplica al nivel NUBE; el nivel BACK usa el modelo auto-hospedado configurado. Un ID no registrado devuelve 422.
                reference_material_ids:
                  type: array
                  items: { type: string }
                  description: Material de referencia (rol REFERENCE) subido previamente por el docente.
                reviewer_ids:
                  type: array
                  items: { type: string }
                  description: Responsables adicionales autorizados a revisar el borrador.
                curriculum_standard_code:
                  type: [string, 'null']
                  example: "M.4.1.20"
                  description: Código de la destreza elegida en el asistente. Opcional; el servidor lo normaliza (mayúsculas, sin prefijo MINEDUC-) y lo guarda en la petición del borrador para encontrar los caminos de una destreza (ADR-019). Un valor que no tenga la forma de un código devuelve 422. POST /plans acepta el mismo campo y lo pasa al borrador al materializar.
      responses:
        '201':
          description: Borrador generado y validado sintácticamente, en estado PENDING_REVIEW (aún no empaquetado)
          content:
            application/json:
              schema:
                type: object
                required: [draft_id, bundle_id, version, status, validation_passed, generation_metrics, bundle_payload]
                properties:
                  draft_id:
                    type: string
                  status:
                    type: string
                    enum: [PENDING_REVIEW]
                  bundle_id:
                    type: string
                    format: uuid
                  version:
                    type: integer
                  validation_passed:
                    type: boolean
                  generation_metrics:
                    type: object
                    required: [generation_time_ms, prompt_tokens, completion_tokens, total_cost_usd, regeneration_attempts]
                    properties:
                      generation_time_ms: { type: integer }
                      prompt_tokens: { type: integer }
                      completion_tokens: { type: integer }
                      total_cost_usd: { type: number }
                      regeneration_attempts: { type: integer }
                      tier_used: { type: string, enum: [BACK, CLOUD] }
                      tier_trace:
                        type: array
                        items:
                          type: object
                          properties:
                            tier: { type: string, enum: [EDGE, BACK, CLOUD] }
                            outcome: { type: string, enum: [SUCCEEDED, FAILED, SKIPPED_INELIGIBLE, SKIPPED_UNAVAILABLE] }
                  bundle_payload:
                    $ref: '#/components/schemas/LearningPathBundle'
        '422':
          description: Fallo irrecuperable de validación sintáctica tras agotarse el bucle de regeneración
        '500':
          description: Error interno del proveedor LLM o servicio RAG
        '503':
          description: Ningún nivel de la jerarquía (BACK, NUBE) pudo atender la generación; incluye la traza de niveles
components:
  schemas:
    LearningPathBundle:
      $ref: 'https://thesis.edu/schemas/learning_path_bundle.json'
```

> **Contratos complementarios (revisión, material y video):** las rutas `/api/v1/drafts/...` y `/api/v1/materials`, la máquina de estados y los códigos de error están en [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md); la jerarquía de niveles en [04_inference_tier_hierarchy.md](04_inference_tier_hierarchy.md); la guía de video en [06_video_production_brief_contract.md](06_video_production_brief_contract.md). El bundle (`.bundle`) solo se genera al **aprobar** el borrador.

**`POST /api/v1/sync/upstream`** ([ADR-024](../08_adrs/ADR-024-telemetria-sintetica.md)). En pruebas locales con datos ficticios se inyecta `TelemetryStore` mediante `app.dependency_overrides[get_telemetry_store]` con una ruta temporal. HTTP 200 confirma los identificadores de intentos y sesiones tras guardar el lote, incluidos los reenvíos idénticos. Si cambia el cliente o el contenido para la misma pareja de tipo e identificador, HTTP 409 revierte el lote. Sin almacén o ante un fallo de SQLite se devuelve HTTP 503. En ambos errores la bandeja conserva los pendientes. No se consolidan los niveles de dominio.

> **Contratos de reparto (cursos y sincronización):** el docente crea cursos con un código de clase y les asigna caminos aprobados (`POST /api/v1/courses`, `GET /api/v1/courses`, `POST /api/v1/courses/{course_id}/class-code`, `PUT` y `DELETE /api/v1/courses/{course_id}/bundles/{bundle_id}`; D-03). La app valida el código con `GET /api/v1/sync/classes/{class_code}` (E-01) y lo envía en el campo opcional `class_code` de `POST /api/v1/sync/downstream`: con código recibe solo lo asignado a ese curso; sin código, todo lo aprobado, como antes. Luego descarga cada paquete con `GET /api/v1/curriculum/bundles/{bundle_id}/download`. Los modelos y errores están en [03_offline_sync_model.md](../03_data_model/03_offline_sync_model.md) §4.1 y en el README del servicio §4.10; la decisión, en CM-D10 de PLAN-consumo-material.md.

> **Catálogo compartido entre docentes (ADR-019):** `GET /api/v1/shared-paths` lista los caminos de otros docentes, aprobados (`APPROVED`) o en revisión (`IN_REVIEW`), con los filtros `skill_code`, `status`, `subject` y `grade_level`; con destreza indica si el camino se generó para ella (`match = SKILL`) o solo la recuperó el RAG (`RELATED`). `GET /api/v1/shared-paths/{bundle_id}` devuelve la vista previa de solo lectura con el `bundle`, y `POST /api/v1/shared-paths/{bundle_id}/fork` crea «mi versión»: otro camino en borrador a nombre del docente. Ninguna respuesta identifica al autor (sin `owner_id`, revisores, `draft_id` ni historial). Un camino aprobado de otro docente se asigna a un curso con la misma ruta `PUT /api/v1/courses/{course_id}/bundles/{bundle_id}` y queda fijado en su versión aprobada (`reused_versions` en la respuesta del curso). El autor publica una versión nueva con `POST /api/v1/drafts/{draft_id}/new-version` (borrador sucesor con `version + 1`). El docente que lo reutiliza ve la versión nueva en `GET /api/v1/notifications` y la acepta (`POST /api/v1/notifications/{bundle_id}/accept`) o la rechaza (`…/reject`, que crea una copia en borrador a su nombre); detalle en el README del servicio §4.12. Detalle en el README del servicio §4.11 y en PLAN-reutilizar-caminos.md.

### 3.7 Imágenes de los Espacios `MEDIA` (ADR-015)

El modelo de texto no genera imágenes: escribe el espacio (`request`, `accessibility`) y el docente decide
después. El servidor arma el prompt de imagen de forma determinista con `build_image_prompt`
(`llm/image_prompt.py`, versión `image-v1`): la petición del espacio, el título y el nivel del nodo y reglas fijas
de estilo (ilustración escolar, sin texto dentro de la imagen, sin personas identificables); no lleva datos del
estudiante (RNF-14). La llamada pasa por la interfaz neutral `ImageGenerator` (`llm/image_base.py`); el adaptador
del proveedor y el registro de la plantilla en `prompt_registry.json` llegan con M2. Rutas y estados en
[04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md) §4.1.

### 3.8 Corrección de la Resolución a Pedido del Estudiante (ADR-020)

La app del estudiante llama a `POST /api/v1/feedback/correction` solo cuando el estudiante pulsa «Pedir ayuda al
modelo» y tiene internet ([ADR-020](../08_adrs/ADR-020-correccion-de-la-resolucion-por-el-modelo-del-servidor.md)). Es una extensión experimental fuera de la propuesta y de la
arquitectura entregada (`D-32`, `RA-02`): el modelo del servidor corrige el error de la resolución, no reformula la
plantilla (para eso está la §3.9).

* **Petición** (`FeedbackCorrectionRequest`, `shared/schemas/feedback_correction_request.json`): `class_code`,
  `exercise_text`, `correct_answer`, `student_answer`, `student_work` (opcional, ≤ 600 caracteres), `diagnosed_error`
  (opcional, el `error_summary` de la opción), `template_id`, `teacher_message` (plantilla interpolada), `is_correct`,
  `attempt_number` (≥ 1) y `target_tone`. `additionalProperties: false`: no admite el apodo ni el `client_id` (RNF-14).
* **Respuesta 200** (`FeedbackCorrectionResponse`, `feedback_correction_response.json`): `text`, `tier` (`BACK` |
  `CLOUD`), `source` (`BACK_SERVER` | `CLOUD_FALLBACK`), `prompt_id`, `prompt_version`, `latency_ms`, `tier_trace` y
  `usage` (proveedor, modelo, tokens y costo estimado; la app no los muestra).
* **Errores:** 403 si el código de clase no corresponde a un curso (no se llama a ningún modelo); 422 si el cuerpo es
  inválido o trae campos no declarados; 503 con `detail.message` y `detail.tier_trace` si ningún nivel dio un texto
  válido o no hay niveles configurados.
* **Jerarquía:** tarea `MEDIUM`, por lo que EDGE queda fuera por política y el `TierRouter` va a BACK → NUBE
  ([jerarquía de niveles](04_inference_tier_hierarchy.md) §4). Desde el 2026-11-26 no tiene límite de tiempo propio,
  ni en el servidor ni en la app (solo los 10 s para conectar con el servidor): rigen la espera y los reintentos por
  defecto del cliente del proveedor. La cota de salida es opcional (`LLM_MAX_TOKENS_FEEDBACK`).
* **Prompt:** `cloud.feedback_correction` (`feedback/correction_prompt.py`, [registro de prompts](07_prompt_registry.md)).
  El turno lleva el ejercicio, la respuesta correcta, la elegida, el desarrollo, el error probable según el docente, el
  mensaje del docente («ya lo leyó»), el tono, el intento y «Dar la respuesta: sí/no» (sí desde el tercer intento).
  Desde la v3, si el estudiante se equivocó, el texto señala el primer error, escribe la regla en forma general y da
  un ejemplo corto con otros números; si acertó, refuerza la regla.
* **Guardrails** (`feedback/correction_guardrails.py`, iguales a `CorrectionGuardrails.kt` de la app, que vuelve a
  validar): R-GD01 15–75 palabras (el prompt `feedback-correction-v3` pide 25 a 60); R-GD03 tono y formato, con cifras y `<`, `>`, `=` permitidos y sin felicitar una
  respuesta incorrecta; R-GD04 cierre; R-GD05 sin la respuesta correcta en los intentos 1 y 2, salvo que ya la traigan
  el mensaje del docente o el desarrollo del estudiante. R-GD02 y R-GD02b no se aplican. Un rechazo escala de BACK a
  NUBE y queda en la traza con la regla.

Detalle en PLAN-retroalimentacion-servidor.md.

### 3.9 Reformulación de la Plantilla en el Servidor (regla 7 de ADR-017)

La app del estudiante llama a `POST /api/v1/feedback/reformulation` sola, sin que el estudiante lo pida, cuando la
retroalimentación está en modo inteligente, hay internet, código de clase y servidor, y el modelo local no está listo
o su reformulación falló, venció o no superó los guardrails (reglas 7 y 8 de la enmienda de
[ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)). Es la misma tarea que el modelo local:
reescribir la plantilla que el docente aprobó, sin agregar números, pasos ni la respuesta.

* **Petición** (`FeedbackReformulationRequest`, `shared/schemas/feedback_reformulation_request.json`): `class_code`,
  `template_id`, `teacher_message` (plantilla interpolada), `rule` (opcional, la variable `{rule}` que R-GD02 exige
  conservar), `correct_answer` (opcional; la app solo la envía en un intento incorrecto, para R-GD05), `is_correct`,
  `attempt_number` (≥ 1) y `target_tone`. `additionalProperties: false`: no admite el apodo, el `client_id` ni el
  desarrollo del estudiante (RNF-14).
* **Respuesta 200** (`FeedbackReformulationResponse`, `feedback_reformulation_response.json`): los mismos campos que la
  §3.8 (`text`, `tier`, `source`, `prompt_id`, `prompt_version`, `latency_ms`, `tier_trace`, `usage`).
* **Errores:** 403 si el código de clase no corresponde a un curso (no se llama a ningún modelo); 422 si el cuerpo es
  inválido o trae campos no declarados; 503 con `detail.message` y `detail.tier_trace` si ningún nivel dio un texto
  válido. En todos los casos la app conserva la plantilla del docente y no muestra el error al estudiante.
* **Jerarquía:** tarea `LIGHT`; en el servidor no hay nivel EDGE, así que el `TierRouter` va a BACK → NUBE. Cada
  nivel tiene una cota de seguridad de `REFORMULATION_TIMEOUT_SECONDS` (30 s) contra una conexión colgada; la cota de
  salida es la de la corrección (`LLM_MAX_TOKENS_FEEDBACK`). Desde RN-D10 (2026-11-30) la llamada no se corta a los
  8 s: la app espera la respuesta hasta 70 s y la muestra cuando llega, si el estudiante sigue en la misma
  retroalimentación, porque cortarla paga el modelo sin entregar el texto.
* **Prompt:** `cloud.feedback_reformulation` (`feedback/reformulation_prompt.py`, [registro de prompts](07_prompt_registry.md)):
  la instrucción local `t2_reformulacion_v4` de la app con la última línea cambiada para pedir JSON `{"mensaje"}`; el
  turno es el de la app (mensaje del docente, tono e intento). Una prueba compara el texto con el de `TestBanks.kt`.
* **Guardrails** (`feedback/reformulation_guardrails.py`, iguales a `ReformulationGuardrails.kt`, que la app vuelve a
  aplicar): R-GD01 15–40 palabras, R-GD02, R-GD02b, R-GD03, R-GD04 y R-GD05, como en el modelo local
  ([contrato del SLM](02_ondevice_slm_contracts.md) §3). Un rechazo escala de BACK a NUBE y queda en la traza con la regla.

Detalle en PLAN-reformulacion-servidor.md.
