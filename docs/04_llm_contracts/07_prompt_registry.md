# Registro de Prompts

Versión y huella SHA-256 de cada prompt del sistema. La fuente legible por máquina es
[`prompt_registry.json`](prompt_registry.json); esta página la resume. La decisión está en
[ADR-012](../08_adrs/ADR-012-prompt-registry-and-effective-parameters.md) y la implementación en
`PLAN-prompt-registry.md`.

## 1. Reglas

- Cada prompt tiene un `prompt_id` estable, una versión y una huella.
- **Cambiar el texto de un prompt exige subir su versión**, actualizar la huella y agregar una fila al registro
  de cambios del manifiesto. La prueba `tests/unit/test_prompt_registry.py` falla si el texto cambia sin subir la
  versión.
- Las métricas de cada llamada registran `prompt_id`, `prompt_version` y `prompt_sha256`.
- La huella es el SHA-256 del JSON canónico (UTF-8, claves ordenadas, sin espacios) de los mensajes que produce
  el constructor con entradas canónicas fijas, en una variante completa y una mínima
  (`src/cloud_generation_service/llm/prompt_registry.py`). Cubre el prompt de sistema, los ejemplos, las
  plantillas del mensaje de usuario y el envoltorio del material docente.
- La evidencia congelada no se reetiqueta: las versiones usadas por estudios anteriores quedan en el historial.

## 2. Prompts vigentes

| `prompt_id` | Versión | SHA-256 (prefijo) | Fuente | Consumidores |
| :--- | :--- | :--- | :--- | :--- |
| `cloud.skeleton` | `skeleton-v2` | `de0371d51f9c` | `llm/skeleton_prompt.py` | `POST /api/v1/plans`; arnés A/B. `SKELETON_PROMPT_VERSION=skeleton-v1` selecciona la versión anterior |
| `cloud.node` | `node-v5` | `1d96ba6388c5` | `llm/node_prompt.py` | `POST /api/v1/plans/{plan_id}/generate-artifacts`, `…/materialization/retry`; arnés A/B. `NODE_PROMPT_VERSION=node-v4`, `node-v3`, `node-v2` o `node-v1` selecciona una versión anterior |
| `cloud.generation` | `bundle-v2` | `a047d5b16d3a` | `llm/prompt_templates.py` | `POST /api/v1/curriculum/generate-learning-path`; arnés A/B. `GENERATION_PROMPT_VERSION=bundle-v1` selecciona la versión anterior |
| `cloud.regeneration` | `regeneration-v3` | `5cf7a26dee0f` | `llm/prompt_templates.py` | `POST /api/v1/drafts/{draft_id}/regenerate` |
| `cloud.video_brief` | `video-brief-v1` | `bfb24fd5be76` | `llm/video_brief_prompt.py` | `POST /api/v1/drafts/{draft_id}/nodes/{node_id}/video-lessons` |
| `cloud.feedback_correction` | `feedback-correction-v3` | `27465df56f9e` | `feedback/correction_prompt.py` | `POST /api/v1/feedback/correction` (ADR-020); la v1 y la v2 quedan en el historial del manifiesto, sin uso como evidencia |
| `cloud.feedback_reformulation` | `feedback-reformulation-v1` | `277d3b66f44b` | `feedback/reformulation_prompt.py` | `POST /api/v1/feedback/reformulation` (regla 7 de ADR-017): la instrucción local `t2_reformulacion_v4` con salida JSON |
| `eval.judge.node` | `judge-node-v1` | `768145fa294e` | `scripts/judge/prompts.py` | `scripts/run_judge.py` (selección de modelos, §6) |
| `eval.judge.path` | `judge-path-v1` | `f344c60b008c` | `scripts/judge/prompts.py` | `scripts/run_judge.py` (selección de modelos, §6) |

Las rutas de fuente de los prompts `cloud.*` son relativas a `prototypes/reference_implementation/src/cloud_generation_service/`; las de `eval.*`, a `prototypes/reference_implementation/`. La huella de los prompts del juez usa la misma definición y la verifica `tests/unit/test_judge.py`.

## 3. Historial usado como evidencia

| `prompt_id` | Versión | SHA-256 (prefijo) | Commit | Evidencia | Nota |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `cloud.skeleton` | `skeleton-v1` | `0ec9dc224071` | `cec8273` | `E-13` | Vigente hasta `skeleton-v2` (nodos de apoyo, 2026-11-18); usada también en la selección de modelos y la réplica con Luna. Se conserva byte a byte y seleccionable. |
| `cloud.node` | `node-v4` | `6e1c6e346ffb` | `80b6475` | `E-23` | Vigente hasta `node-v5` (ADR-018); humo de los intervalos sin cota. Se conserva byte a byte y seleccionable. |
| `cloud.node` | `node-v3` | `95d0dad85b43` | `58af71c` | `E-21` | Versión congelada en `MODEL_SELECTION_PROTOCOL.md` v1.0 y usada en el banco de la selección. Se conserva byte a byte y seleccionable. |
| `cloud.regeneration` | `regeneration-v2` | `98d80eea9271` | `58af71c` | — | Versión congelada en el protocolo; el banco no la ejercitó. Reemplazada por `regeneration-v3`. |
| `cloud.node` | `node-v2` | `544b1ad3878b` | `129d903` | — | Texto libre con `rich_content` opcional; muestra regenerada de R4 y humo R5. Se conserva byte a byte y seleccionable. |
| `cloud.node` | `node-v1` | `f2b8c1de9e63` | `cec8273` | `E-13` | Anterior al contrato `rich_content`. |
| `cloud.generation` | `bundle-v1` | `986bd789941d` | `cec8273` | `E-13`, `E-24`, `E-26` | Brazo one-shot del A/B, la réplica y la corrida confirmatoria con Luna, sin bloque de contrato. Vigente hasta `bundle-v2` (2026-12-04, adenda C del protocolo de evaluación). Se conserva byte a byte y seleccionable. |
| `cloud.regeneration` | `regeneration-v1` | `b5169581be74` | `d6ee87a` | — | Anterior a los bloques. No se conserva seleccionable: ninguna evidencia la usó. |
| `edge.t1_verification` | `v1`–`v7` | pendiente (fase 4) | — | `E-08`, `E-16` | `v7_pasos_agrupados_respuesta_final` es la vigente en ambas apps. |

El A/B se ejecutó con el árbol sucio (`dirty: true`): las huellas del commit `cec8273` describen el texto
commiteado, no cambios locales sin commitear.

## 4. Pendiente

- Prompts del dispositivo (`edge.t1_verification`, plantillas de chat) con huella: fase 4 del plan.
- Prompt nuevo `edge.t2_reformulation` (`VR9`), registrado desde su primer commit. Los del juez ya están registrados (2026-10-25).
- Verificar en las corridas de humo (`R5`) qué parámetros acepta el finalista de OpenAI y declararlos en el catálogo.

Los parámetros enviados frente a efectivos y el modelo servido ya se registran por llamada (fase 2, 2026-10-25).
