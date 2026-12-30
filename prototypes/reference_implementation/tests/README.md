# Suite de Pruebas Automatizadas del Sistema (`tests/`)

Este directorio contiene las pruebas unitarias y de integración de extremo a extremo (**E2E**) diseñadas para verificar técnica y pedagógicamente el **Servicio de Generación en la Nube** y el **Motor de Adaptación Local**, en cumplimiento del **Objetivo Específico 3** y los criterios de validación técnica del proyecto de titulación.

---

## 1. Estructura de la Suite de Pruebas

```
tests/
├── conftest.py                             # Fixtures globales (bundles matemáticos y repositorios SQLite)
├── materialization_test_helpers.py         # Entorno aislado, generador/RAG falsos y payloads por nodo
├── README.md                               # Guía técnica de ejecución de pruebas
├── unit/                                   # Pruebas unitarias aisladas
│   ├── test_pydantic_contracts.py          # Validación de contratos Pydantic y JSON Schema
│   ├── test_feedback_variables.py          # Valores de los marcadores de las plantillas (ADR-018): contrato y validador
│   ├── test_plan_models.py                 # Contratos PathSkeleton/SkeletonProposal y JSON Schema
│   ├── test_skeleton_normalization.py      # node_key → IDs canónicos, aristas y metadata RAG
│   ├── test_skeleton_validator.py          # DAG, Bloom, cobertura, concept_key y advertencias
│   ├── test_skeleton_prompt.py             # Prompt de estructura, few-shot y prefijo cacheable
│   ├── test_generation_prompt_contract.py  # bundle-v2: contrato de salida frente al esquema, Pydantic y los prompts de esqueleto y nodo; bundle-v1 intacto (adenda C)
│   ├── test_skeleton_generation.py         # Bucle de reparación, normalización y métricas del esqueleto
│   ├── test_node_prompt.py                 # Prompt por nodo, estado previo, RAG acotado y prefijo estable
│   ├── test_node_generation.py             # Materialización, identidad exacta, reglas y reparación por nodo
│   ├── test_continuity.py                  # ConceptLedger determinista: conceptos, errores, aristas y extracto
│   ├── test_bundle_assembly.py             # Estructura congelada, nodos no vacíos y entrega a revisión
│   ├── test_android_bundle_fixture.py      # El paquete de prueba de la app coincide con el empaquetador
│   ├── test_courses.py                     # Cursos, código de clase y sincronización filtrada por curso
│   ├── test_feedback_correction.py         # Corrección a pedido del estudiante: contrato, prompt, guardrails, BACK → NUBE y ruta (ADR-020)
│   ├── test_feedback_reformulation.py      # Reformulación en el servidor: contrato, prompt igual al local, guardrails, BACK → NUBE y ruta (regla 7 de ADR-017)
│   ├── test_materialization_job.py         # Orden, estado por nodo, totales, fallo parcial y reanudación
│   ├── test_materialization_api.py         # 202, polling, retry, autorización y estados inválidos
│   ├── test_eval_analysis.py               # Análisis pareado, bootstrap y lectura de la adenda B
│   ├── test_mixed_model_analysis.py        # Sensibilidad de P1 con modelo mixto (V-01; requiere el extra analysis)
│   ├── test_ab_evaluation.py               # Conjunto dorado, calendario contrabalanceado, reintentos por par y opción --arms skeleton_first
│   ├── test_probe_skeleton_support_nodes.py # Medición exploratoria de nodos de apoyo (skeleton-v1 frente a v2)
│   ├── test_failed_arm_usage.py            # Uso registrado de un brazo fallido en el arnés de evaluación
│   ├── test_contract_parity_analysis.py    # Conteo de errores one-shot por campos del contrato (adenda C)
│   ├── test_video_materialization.py       # Video planificado, guía D-09 sin duplicados y bloqueo de aprobación
│   ├── test_llm_metrics.py                 # Tokens de entrada/salida, costo, caché de prefijos y max_tokens
│   ├── test_cost_tariffs.py                # Costo por llamada con tarifa de caché y franja punta/valle (R7)
│   ├── test_health.py                      # /health: estado del servicio y modelo cloud por defecto, sin credenciales
│   ├── test_model_catalog.py               # Catálogo de modelos, lista blanca, registro condicional de proveedores y modelo por defecto (ADR-016)
│   ├── test_gemini_client.py               # Adaptador nativo de Gemini: roles, modo JSON y métricas
│   ├── test_malformed_response_repair.py   # Respuestas vacías o con JSON malformado entran al bucle de reparación
│   ├── test_rich_content_models.py         # Contrato rich_content (CARTESIAN_PLOT) y compatibilidad del bundle
│   ├── test_media_workflow.py              # Imágenes de los espacios MEDIA: almacén, acciones del docente, aprobación, empaquetado y regeneración
│   ├── test_openai_image_client.py         # Adaptador de imágenes de OpenAI: petición, costo por tokens, errores y construcción
│   ├── test_expert_review_images.py        # Selección y generación de las imágenes de la revisión con expertos
│   ├── test_expert_review.py               # Selección de mapas y fichas, orden de presentación, análisis de la revisión con expertos, codificación de comentarios y triangulación
│   ├── test_expert_review_forms.py         # Formularios de Google de la revisión con expertos y conversión de sus respuestas
│   ├── test_architecture_review_form.py    # Formulario de Google de la revisión externa de la arquitectura (B-07) e instrumento legible
│   ├── test_review_site_export.py          # Sitio de documentación de la revisión externa: edición de docs/ sin la autoevaluación (B-07)
│   ├── test_architecture_review_responses.py # Respuestas de la revisión externa: reglas de la §3, códigos EA sin correo y resumen descriptivo (B-07)
│   ├── test_expert_review_serve.py         # Guion de arranque de la revisión con expertos: rechazos previos y almacenamiento por variables
│   ├── test_visual_specs.py                # Visualizaciones NUMBER_LINE (con intervalos sin cota, B-D16), SIMULATION y BLOCK_DIAGRAM: acuerdo Pydantic/JSON Schema y comprobaciones numéricas
│   ├── test_block_contract.py              # Contrato del cuerpo por bloques, identidad de bloques y derivación de text_content
│   ├── test_block_rules.py                 # Reglas de bloques en el servidor: identidad, secuencias por tipo, reparación, edición y diff
│   ├── test_node_prompt_blocks.py          # Prompt node-v5 (valores de plantillas), node-v4 (bloques, intervalos sin cota), node-v3 y node-v2 seleccionables con su huella, y materialización de punta a punta
│   ├── test_block_regeneration.py          # Regeneración con bloques: identidad, archivos MEDIA, regeneration-v2, aviso sin cambios y regeneración por bloque
│   ├── test_plan_workflow.py               # Estados del plan, snapshots, autorización y aprobación
│   ├── test_plan_api.py                    # Rutas /api/v1/plans con generador y RAG falsos
│   ├── test_curriculum_codes.py            # Código de la destreza en la generación: normalización, petición, borrador y resumen (ADR-019)
│   ├── test_simulate_student_profiles.py   # Simulador de perfiles BKT: elegibilidad, adivinanza 1/k, determinismo, recorridos que terminan y sin llamadas a modelos
│   ├── test_shared_paths.py                # Catálogo compartido de caminos: otros docentes, filtros, destreza o relacionado, sin autor (ADR-019)
│   ├── test_path_fork.py                   # «Crear mi versión»: otro camino del docente, sin datos del autor, imágenes protegidas y material compartido (ADR-019)
│   ├── test_path_updates.py                # Avisos de versión nueva: aceptar o rechazar con copia en borrador, sin datos del autor (ADR-019)
│   ├── test_path_versions.py               # Versión nueva como borrador sucesor, copia de imágenes y caminos reutilizados fijados en su versión (ADR-019)
│   ├── test_material_rag.py                # Troceo, chunks.json, recuperación con cita y propiedad del material
│   ├── test_teacher_review_workflow.py     # Revisión docente, material de referencia/final y guía de video
│   ├── test_final_video_playback.py        # Lectura del video final del borrador para reproducirlo en el portal (ADR-021)
│   ├── test_draft_versions.py              # Instantáneas e historial de versiones del borrador
│   ├── test_scoped_regeneration.py         # Regeneración acotada, empalme determinista y localidad
│   ├── test_regeneration_prompt.py         # Prompt y alcance de la regeneración
│   ├── test_prompt_registry.py             # Versión y huella de cada prompt frente al manifiesto; metadatos en las métricas
│   ├── test_effective_parameters.py        # Parámetros enviados, ignorados y rechazados; modelo servido; SEND_SAMPLING_PARAMS
│   ├── test_model_selection.py             # Ternas balanceadas, reintentos por transporte, tope de gasto y análisis pareado de modelos
│   ├── test_model_selection_figure_data.py # Datos de las figuras de la selección: SM-P3 desde el banco; resto copiado de analysis.json
│   ├── test_max_tokens_per_call.py         # Cota de salida por tipo de llamada y conteo de respuestas cortadas (SM-D3)
│   ├── test_judge.py                       # Juez de la selección: renderizado neutral, prompts, validación, verificación, ICC, clientes y agregación
│   ├── test_quadratic_check.py             # Verificación determinista de ecuaciones de segundo grado (M.4.1.59) sin modificar la capa lineal congelada
│   ├── test_error_review.py                # Revisión humana de errores de corrección (R8): selección, material ciego y SM-P6
│   ├── test_block_pilot_analysis.py        # Piloto de la fase 6: umbrales P6-1 a P6-5, regla de formato y límites B-O2
│   ├── test_judge_calibration.py           # Conjunto de calibración: selección, errores sembrados, clave privada, cuadernillos, revisión de las hojas y conciliación
│   ├── test_automatic_checks.py            # Ítems automáticos de la lista de verificación: silabeo, INFLESZ, códigos de destreza, opciones y resultados (V-07)
│   ├── test_checklist_calibration.py       # Calibración por defectos sembrados: 11 reglas, 72 ítems, submuestra de 40 sin nodos vistos en R4, vista previa (V-07)
│   ├── test_verbalize_notation.py          # Notación escrita como palabras antes de la síntesis de voz (AU-D4)
│   ├── test_build_audio_corpus.py          # Corpus de síntesis de voz: selección determinista, ítems N, hojas, SHA-256 independientes de los saltos de línea y reproducibilidad (AR2)
│   ├── test_freeze_audio_corpus.py         # Congelamiento del corpus de síntesis de voz: lectura esperada por categoría, verificación de los ítems que cambian y reproducibilidad (AR2)
│   ├── test_build_listening_test.py        # Instrumento de la prueba de escucha: selección, códigos ciegos, sesiones, normalización RMS y verificación de los WAV (AR7)
│   ├── test_cloud_tts.py                   # Síntesis en la nube de la condición N: Voice Design, Interactions, reintentos de transporte, tope de gasto y registro de la §8 (AR3)
│   ├── test_build_smoke_items.py           # Ítems de la corrida de humo de la condición N: segundas explicaciones fuera de la muestra, frase de prueba, forma del corpus y reproducibilidad (AR6)
│   ├── test_architecture_correspondences.py # Reglas de correspondencia CR-01 a CR-09 de la descripción arquitectónica (ISO 42010)
│   ├── test_change_audit.py                # Auditoría de cambios y preservación de material manual
│   ├── test_syntactic_validator.py         # Validación sintáctica y bucle de regeneración ante fallos
│   ├── test_tier_router.py                 # Enrutamiento BACK → NUBE y traza de niveles
│   ├── test_feedback_decision_and_tiers.py # Decisión de retroalimentación local y jerarquía
│   ├── test_rag_retriever.py               # Búsqueda semántica RAG en currículo de EGB Superior
│   ├── test_snapshot_retrieval.py          # Instantánea de recuperación de los 12 objetivos dorados: código esperado primero, determinismo y huellas (D-25)
│   ├── test_curriculum_catalog_api.py      # Catálogo curricular para el portal docente
│   ├── test_knowledge_tracing.py           # Algoritmo de suavizado adaptativo M_c y penalización por pistas
│   ├── test_graph_traversal.py             # Ramificación DAG: avance por acierto o dominio, remediación tras error, salto, pila D_max=2, salida con ejemplo resuelto y avance por nodos sin evaluación (ADR-023)
│   ├── test_degradation_and_guardrails.py  # Perfilado de hardware (2GB vs 4GB) y guardrails deterministas
│   └── test_offline_sync.py                # Estudio sin internet y sincronización upstream/downstream al reconectar
└── e2e/                                    # Pruebas de integración Extremo a Extremo
    ├── test_full_pipeline_math_egb.py      # Simulación completa del ciclo de aprendizaje en Matemáticas
    └── test_skeleton_first_pipeline.py     # Plan → materialización → revisión → aprobación → bundle con SHA-256
```

---

## 2. Instrucciones de Ejecución

Para ejecutar las pruebas en el entorno virtual del proyecto (los comandos se ejecutan desde `prototypes/reference_implementation/`):

```bash
# 1. Activar el entorno virtual (creado en la raíz del repositorio)
source ../../.venv/bin/activate

# 2. Ejecutar todas las pruebas con reporte detallado
pytest -v

# 3. Ejecutar únicamente pruebas unitarias
pytest tests/unit/ -v

# 4. Ejecutar la prueba de integración de extremo a extremo (E2E)
pytest tests/e2e/ -v
```

También puedes lanzarlas desde la raíz del repositorio con `pytest prototypes/reference_implementation`.

Rama `fix/remediacion-auditoria` con `main` integrado (2026-11-30): **1 678 pruebas**, 1 677 aprobadas y 1 omitida
porque falta `statsmodels`; son las 1 674 de la rama más las 4 de `fix/validador-bloques`.

Rama `fix/validador-bloques` (2026-11-28): **1 627 pruebas recolectadas**, 4 más en `test_node_generation.py`: con
los prompts `node-v3` a `node-v5` el validador rechaza un artefacto sin bloques y el bucle lo repara, `node-v1` y
`node-v2` siguen aceptando texto libre, y la exigencia sigue a la versión del prompt. En Windows con el `.env` del
autor se aprueban 1 616, se omite 1 y fallan 10 del entorno.

Rama `feature/reformulacion-nube` (2026-11-26): **1 623 pruebas recolectadas**, las 1 581 de la rama base
(`docs/revision-pdf-capitulos-1-3`, `d6ba5b0`) más 41 de `test_feedback_reformulation.py` y 1 de
`test_prompt_registry.py` (la huella del prompt nuevo). En Windows con el `.env`
del autor se aprueban 1 606, se omite 1 y fallan los mismos 16 del entorno del párrafo siguiente (comprobado contra
la rama base).

Estado tras integrar `main` en `fix/remediacion-auditoria` (2026-11-23): **1 581 pruebas recolectadas**, las
1 570 del párrafo siguiente más 11 de `test_cloud_tts.py` (llegan con la muestra de audio de `main`). En Windows con
el `.env` del autor se aprueban 1 564, se omite 1 y fallan 16 del entorno: 6 de `test_model_selection.py`, 7 de
`test_expert_review_serve.py` (guiones de Linux y consola cp1252; fallan igual en la rama sin integrar), 1 de
`test_mixed_model_analysis.py`, 1 de `test_block_pilot_analysis.py` y 1 de `test_checklist_calibration.py`.

2026-12-29 · `feature/continuidad-offline`. Se recogieron 1 795 pruebas. Pasaron 1 742 en la suite sin selección de modelos y 49 en ese módulo con catálogo ficticio. Se omitieron tres por falta de Node y una por falta de statsmodels.

Estado en `feature/simulacion-perfiles-sinteticos` (2026-12-20, Windows): **1 792 pruebas recolectadas**, 1 774 aprobadas, 1 omitida y 17 fallas que ya fallaban en `main` en el mismo entorno (`test_model_selection.py`, `test_mixed_model_analysis.py`, `test_expert_review_serve.py`, `test_checklist_calibration.py`, `test_block_pilot_analysis.py` y `test_architecture_review_responses.py`). Suma 16 pruebas en `test_graph_traversal.py` (ADR-023: regla de avance, salida con ejemplo resuelto, nodos sin evaluación y un refuerzo por nodo) 4 en `test_ab_evaluation.py` (`--arms skeleton_first`) y 16 en `test_simulate_student_profiles.py` (simulador de perfiles y datos de la figura F-14).

Estado anterior (`feature/adenda-c-paridad-contrato`, 2026-12-04): **1 756 pruebas recolectadas**, 1 755 aprobadas y 1 omitida en Linux porque falta `statsmodels`: las 1 718 del párrafo siguiente más 38 de la adenda C del protocolo de evaluación (23 en `test_generation_prompt_contract.py`, que cubre RF-04 y RNF-11: enumerados y campos obligatorios de `bundle-v2` frente al JSON Schema y a Pydantic, paridad con `skeleton-v1` y `node-v1`, `bundle-v1` byte a byte y versión usada por el arnés y por la ruta one-shot; 9 en `test_contract_parity_analysis.py`; 3 en `test_ab_evaluation.py`, reintentos con otra versión del prompt one-shot y manifiestos sin la clave; 2 en `test_prompt_registry.py`, métricas con la versión pedida; y 1 en `test_eval_analysis.py`, palabras y artefactos por camino como descriptivas que no cambian los veredictos).

Estado del 2026-12-01 (`fix/remediacion-auditoria`): **1 718 pruebas recolectadas y aprobadas en Linux** (0 fallos, 0 omitidas): las 1 678 de la rama tras integrar `main` (validador de bloques y reformulación en el servidor), 19 de `test_architecture_review_responses.py`, 11 del formulario a distancia de `E2` en `test_expert_review_forms.py` y 10 del análisis con tres expertos (5 en `test_expert_review.py`, 3 en `test_expert_review_forms.py` y 2 casos parametrizados nuevos).

Estado del 2026-11-26 (`fix/remediacion-auditoria`): **1 631 pruebas recolectadas**: las 1 582 del párrafo siguiente más 20 de `test_architecture_review_form.py` y 29 de `test_review_site_export.py`. En Linux con Node 24 se aprueban 1 630 y se omite 1 (`statsmodels` no instalado); sin Node se omite además la comprobación del Apps Script.

Estado del 2026-11-23, noche (`fix/remediacion-auditoria`): **1 582 pruebas aprobadas** (1 581 al integrar `main`, con 11 de `test_cloud_tts.py`, más una de `test_ab_evaluation.py` para la versión del esqueleto en los reintentos de la adenda B). Estado del 2026-11-22: **1 570 pruebas recolectadas y aprobadas en Linux** (`.venv/bin/python -m pytest prototypes/reference_implementation`, 0 fallos, 0 omitidas), consolidando `main` (1 419) más la suite de revisión con expertos y reproducción de video final (`ADR-021`, `feature/expert-review-showcase`) y los prerrequisitos de la Adenda B (`docs/adenda-b-confirmatoria`: `test_failed_arm_usage.py`, `test_ab_evaluation.py` y `test_eval_analysis.py`), además de la verificación `CR-05`/`CR-06` actualizada en `test_architecture_correspondences.py` (19 ADR activos + 2 excluidos en RTM §4.1).

Rama `feature/prompt-correccion-v3` (2026-11-20): **1419 pruebas** recolectadas: las 1417 del párrafo siguiente más 2
de `test_feedback_correction.py` (corrección con regla y ejemplo; traza de la consola en cp1252). En Windows con el
`.env` del autor se aprueban 1407, se omite 1 y fallan las mismas 11.

Rama `feature/retroalimentacion-servidor` (2026-11-20): **1417 pruebas** recolectadas: las 1383 de `main` (`1e0027f`)
más 34 de `test_feedback_correction.py`. En Windows con el `.env` del autor se aprueban 1405, se omite 1 y fallan 11;
son las mismas 11 que fallan en `main` sin estos cambios en el mismo equipo (`test_model_selection.py`,
`test_expert_review_serve.py`, `test_mixed_model_analysis.py`, `test_block_pilot_analysis.py` y
`test_checklist_calibration.py`).

Estado de `main` (2026-11-19, al integrar `feature/reutilizar-caminos` tras `fix/nodos-de-apoyo`): **1382 pruebas**
recolectadas: las 1317 de `e1d9cc7`, 19 de `skeleton-v2` y 46 de la reutilización de caminos (párrafos siguientes). En
Windows con el `.env` del autor (`SEND_SAMPLING_PARAMS=false`) se aprueban 1372, se omite 1 y fallan 9, todas del
entorno: 2 de `test_effective_parameters.py` y 1 de `test_gemini_client.py` (esperan la temperatura enviada), 2 de
`test_expert_review_serve.py`, 1 de `test_block_pilot_analysis.py`, 1 de `test_checklist_calibration.py`, 1 de
`test_mixed_model_analysis.py` y 1 de `test_model_selection.py`.

Rama `fix/nodos-de-apoyo` (2026-11-18): **1336 pruebas** recolectadas: las 1317 de `main` más 19 de `skeleton-v2`
(6 en `test_skeleton_prompt.py`, 4 en `test_skeleton_validator.py`, 2 en `test_plan_api.py`, 1 en
`test_skeleton_generation.py` y 6 en `test_probe_skeleton_support_nodes.py`). En un worktree de Windows sin `.env` se
aprueban 1323, se omite 1 y fallan 12, las mismas 12 que `main` en ese entorno (7 de `test_model_selection.py`, 2 de
`test_expert_review_serve.py`, 1 de `test_mixed_model_analysis.py`, 1 de `test_block_pilot_analysis.py` y 1 de
`test_checklist_calibration.py`). Con el `.env` de la réplica con Luna (`SEND_SAMPLING_PARAMS=false`) se aprueban 1326 y
fallan 9, también las mismas que `main` con ese `.env`.

Rama `feature/reutilizar-caminos`, fase F5 (2026-11-17): **1363 pruebas** recolectadas: las 1358 de la F4 (párrafo siguiente) más 5 de `test_path_fork.py`. En Windows con el `.env` del autor se aprueban 1350, se omite 1 y fallan las mismas 12.

Rama `feature/reutilizar-caminos`, fase F4 (2026-11-17): **1358 pruebas** recolectadas: las 1351 de la F3 (párrafo siguiente) más 7 de `test_path_updates.py`. En Windows con el `.env` del autor se aprueban 1345, se omite 1 y fallan las mismas 12.

Rama `feature/reutilizar-caminos`, fase F3 (2026-11-17): **1351 pruebas** recolectadas: las 1343 de la F2 (párrafo siguiente) más 7 de `test_path_versions.py` y 1 de `test_courses.py` (un camino ajeno ya no da 403: se usa tal como está; la regla anterior queda cubierta sin `latest_published_version`). En Windows con el `.env` del autor se aprueban 1338, se omite 1 y fallan las mismas 12.

Rama `feature/reutilizar-caminos`, fase F2 (2026-11-17): **1343 pruebas** recolectadas: las 1336 de la F1 (párrafo siguiente) más 7 de `test_shared_paths.py`. En Windows con el `.env` del autor se aprueban 1330, se omite 1 y fallan las mismas 12 del párrafo siguiente.

Rama `feature/reutilizar-caminos`, fase F1 (2026-11-17): **1336 pruebas** recolectadas: las 1317 del párrafo siguiente más 18 de `test_curriculum_codes.py` y 1 de `test_plan_api.py` (destreza en la generación, ADR-019). En Windows con el `.env` del autor se aprueban 1323, se omite 1 y fallan 12; son las mismas 12 que fallan en `main` (`e1d9cc7`) en el mismo equipo: las 8 del párrafo siguiente, 2 de `test_expert_review_serve.py` (guion de Linux), 1 de `test_block_pilot_analysis.py` y 1 de `test_checklist_calibration.py` (salida de la consola de Windows).

Rama `feature/app-consumo-material` (2026-11-14): **1317 pruebas** recolectadas: las 1301 del párrafo siguiente más
2 de `test_android_bundle_fixture.py` y 14 de `test_courses.py`. En Windows sin `.env` se aprueban 1308, se omite 1 y
fallan las mismas 8 del párrafo siguiente.

Estado de referencia (2026-11-14, al integrar en `main` la rama `feature/slm-prompt-correccion`): **1301 pruebas
recolectadas**: las 1283 de abajo más las 18 de ADR-018 (15 de `test_feedback_variables.py` y 3 de
`test_node_prompt_blocks.py`; ver el último párrafo). En Windows sin `.env` se aprueban 1292, se omite 1 (falta
`statsmodels`) y fallan 8: 7 de `test_model_selection.py`, que necesitan el `.env`, y 1 de
`test_mixed_model_analysis.py`; son los mismos 8 que en `main` antes de la fusión.

Rama `docs/adenda-b-confirmatoria` (integrada 2026-11-22): aporta las pruebas de prerrequisitos de la adenda B
(`test_eval_analysis.py`: costo sin caché, intervalo al 97,5 %, veredictos `HB1`/`HB2`, selección de pares desde el
manifiesto; `test_ab_evaluation.py`: `--retry-failed`).

Rama `docs/adenda-b-confirmatoria` (brazos fallidos y 429, integrada 2026-11-22): aporta además 10 pruebas en
`test_failed_arm_usage.py`, 12 en `test_eval_analysis.py` (costo de brazo fallido, regla `HB2`, clasificación de 429) y
1 en `test_ab_evaluation.py` (reintento de 429).

Estado anterior (2026-11-12, al integrar en `main` la ampliación `D-25` y la réplica de la adenda A): **1283 pruebas
recolectadas y aprobadas en Linux**: las 1273 de la ampliación más las 10 de la réplica; los dos párrafos siguientes las
detallan.

Ampliación (2026-11-12, fase 2 de `D-25`): **1273 pruebas recolectadas y aprobadas en Linux**:
las 1224 de la fase 1 más 18 de `test_rag_retriever.py` (30 fichas y recuperación de cada destreza nueva), 1 de
`test_curriculum_catalog_api.py` (catálogo de 30), 26 de `test_quadratic_check.py` (ecuaciones de segundo grado) y
4 de `test_model_selection.py` (conjunto exploratorio y un solo modelo). Las 6 de `test_model_selection.py` que llaman
al runner necesitan el `.env` del prototipo.

Estado anterior (2026-11-12): **1224 pruebas recolectadas y aprobadas en Linux**: las 1217 del estado anterior más 7
de `test_snapshot_retrieval.py` (instantánea de la recuperación curricular para la ampliación del corpus, `D-25`).

Réplica (2026-11-12, rama `feature/replica-luna`, **1227 pruebas** por separado): 10 pruebas sobre las 1217 del estado
anterior, de la réplica de la adenda A del protocolo de evaluación: `node-v1` restaurado (huella de `cec8273`, sin `rich_content`)
en `test_node_prompt.py` y `test_node_prompt_blocks.py`, y `--model` y `--start-pair` (retomar una corrida interrumpida con
el mismo calendario) del runner A/B en `test_ab_evaluation.py`.

Rama `feature/expert-review-showcase` (integrada 2026-11-22): aporta las pruebas de codificación de comentarios y
triangulación (`test_expert_review.py`, `RD-21`/`RD-22`), formularios v0.4–v0.9 (`test_expert_review_forms.py`),
semilla de demostración (`test_expert_review_serve.py`) y reproducción del video final / «Rehacer guía»
(`test_final_video_playback.py`, ADR-021).

Estado anterior (2026-11-09): **1217 pruebas recolectadas y aprobadas en Linux**: las 1207 del estado anterior más 10
de `test_expert_review_serve.py` (despliegue de la revisión con expertos).

Estado anterior (2026-11-09): **1207 pruebas recolectadas y aprobadas en Linux**: las 1206 del estado anterior más 1
de `test_effective_parameters.py` (GPT6 Luna no recibe `temperature`).

Estado anterior (2026-11-09): **1206 pruebas recolectadas y aprobadas en Linux**: las 1169 del estado anterior más 37
de `test_expert_review_forms.py` (`ER-R5`).

Estado anterior (2026-11-08): **1169 pruebas recolectadas y aprobadas en Linux**: las 1119 del estado anterior más 50
de `test_expert_review.py` (`ER-R3`).

Estado anterior (2026-11-08): **1119 pruebas recolectadas y aprobadas en Linux**: las 1090 de abajo más 16 de
`test_openai_image_client.py` y 13 de `test_expert_review_images.py` (ADR-015, fase M2).

Rama `feature/feedback-variables` (2026-11-07, integrada en `main` el 2026-11-14 con `feature/slm-prompt-correccion`): **1108 pruebas recolectadas y aprobadas en
Linux**: las 1090 de abajo más 15 de `test_feedback_variables.py` y 3 de `test_node_prompt_blocks.py` (ADR-018:
`node-v5` por defecto, `node-v4` seleccionable, ejemplo de `node-v5` que pasa el validador).

Estado anterior (2026-11-07): **1090 pruebas recolectadas y aprobadas en Linux**: las 1087 de abajo más 3 de
`test_model_selection_figure_data.py`, que pasa de 3 a 6 al dibujar `F-10` con el costo `SM-P3` sin caché.

Estado anterior (2026-11-07): **1087 pruebas recolectadas y aprobadas en Linux**: las 1085 de abajo más las 2 de
`test_health.py` (modelo por defecto en `/health`).

Estado anterior (2026-11-07): **1085 pruebas recolectadas y aprobadas en Linux** sobre `main` con la síntesis de voz
integrada (1056) más 29 nuevas por el modelo por defecto de ADR-016 (`test_model_catalog.py`), los intervalos sin cota
de `B-D16` (`test_visual_specs.py`, `test_judge.py`) y los prompts `node-v4` y `regeneration-v3`
(`test_node_prompt_blocks.py`, `test_regeneration_prompt.py`). Sin `.env`, las 5 de `test_model_selection.py` que llaman
al runner necesitan las variables de los tres finalistas en el catálogo (con claves ficticias basta: no se llama a
ningún proveedor).

Estado anterior (2026-11-07): **1056 pruebas recolectadas** al integrar en `main` la síntesis de voz
(instrumento de la prueba de escucha, humo de la nube, lector integrado, Kokoro y Qwen3-TTS): 1025 de `main` más 31 de
esas ramas. En Windows, sin `.env` y sin el extra `analysis`, se aprueban 1046, se omite 1 y fallan 9, las mismas que
en `main` antes de la integración: las cinco de la plataforma o de `DEEPSEEK_MODEL` que se detallan abajo y las cuatro
de `test_model_selection.py` que llaman al runner sin proveedores registrados
(`test_execute_refuses_to_send_sampling_params` y las tres de `test_execute_refuses_a_cap_other_than_sm_d3`).

Estado anterior (2026-11-04): **1025 pruebas recolectadas**, 1022 más las 3 de `test_model_selection_figure_data.py` (datos de la figura `F-10`). En un worktree sin `.env`, las 5 de `test_model_selection.py` que llaman al runner fallan porque el catálogo no registra los proveedores sin credenciales; con el `.env` del prototipo se aprueban las 45 del archivo.

Estado anterior (2026-11-03): **1022 pruebas recolectadas**, al fijar los límites numéricos de `B-O2` y
derivar `speech_text` al empaquetar (`S1`) sobre `main` después de integrar la síntesis de voz. Las 1013 de `main`
y las 1016 de esa rama (1022 con las guardas de `SM-D8` y `SM-D3` en el runner y el renderizado de los bloques visuales del juez) se aprobaron en Linux con
`pytest -q` (con el extra `analysis` instalado; sin él se omite una). En Windows, sin el
extra `analysis`, se aprueban 1007, se omite 1 y fallan 5, las mismas que en `main` antes de la integración:
`test_model_selection.py::test_full_content_is_persisted_next_to_results` (SHA-256 de un archivo escrito con los
saltos de línea de Windows), `test_checklist_calibration.py::test_cli_preview_and_build_write_only_counts_to_the_console`
y `test_block_pilot_analysis.py::test_cli_reads_a_run_directory_and_writes_reports` (la consola en cp1252 no
imprime «→» ni «≥»), `test_mixed_model_analysis.py::test_selected_paths_exclude_objectives` (compara rutas POSIX) y
`test_model_selection.py::test_dry_run_manifest_marks_only_the_full_sample_as_confirmatory` (espera
`deepseek:deepseek-flash`, que depende de `DEEPSEEK_MODEL`; sin esa variable el catálogo registra `deepseek-chat`).
No se realizan
llamadas reales a ningún proveedor en la suite; los clientes LLM se sustituyen por dobles de prueba y el
adaptador de Gemini usa `httpx.MockTransport`.

---

## 3. Matriz de Cobertura de Requisitos por Prueba

| Archivo de Prueba | Requisitos Funcionales Validados | Requisitos No Funcionales Validados |
| :--- | :--- | :--- |
| `test_pydantic_contracts.py` | **RF-01**, **RF-04** | **RNF-11** (100% de esquemas validados) |
| `test_feedback_variables.py` | **RF-09**, **RF-10**, **RF-26** | **RNF-11** (Pydantic y JSON Schema coinciden en `feedback_variables` y `error_summary`; con `node-v5` el validador exige un valor por marcador usado; los caminos sin valores siguen siendo válidos) |
| `test_plan_models.py` | **RF-01**, **RF-04** | **RNF-11** (contratos Pydantic/JSON Schema del esqueleto) |
| `test_skeleton_normalization.py` | **RF-01**, **RF-04**, **RF-22** | **RNF-11** (IDs canónicos y metadata RAG del servidor) |
| `test_skeleton_validator.py` | **RF-01**, **RF-04**, **RF-16**, **RF-22** | **RNF-11** (DAG, Bloom y cobertura antes de materializar; aviso de nodo APPLY sin refuerzo) |
| `test_skeleton_prompt.py` | **RF-01**, **RF-03**, **RF-16** | **RNF-12** (anclaje RAG y prompt de estructura; regla de nodos de apoyo de `skeleton-v2` y `skeleton-v1` seleccionable con su huella) |
| `test_skeleton_generation.py` | **RF-01**, **RF-25** | **RNF-09**, **RNF-11** (reparación acotada y traza BACK → NUBE) |
| `test_node_prompt.py` | **RF-01**, **RF-03** | **RNF-12** (RAG local, continuidad y prefijo cacheable por nodo) |
| `test_node_generation.py` | **RF-01**, **RF-04**, **RF-25** | **RNF-09**, **RNF-11** (identidad exacta, reglas pedagógicas, cuerpo por bloques exigido desde `node-v3` y reparación) |
| `test_continuity.py` | **RF-01**, **RF-25** | **RNF-12** (continuidad determinista sin resumen libre del modelo) |
| `test_llm_metrics.py` | **RF-25** | **RNF-09** (tokens, costo, caché de prefijos y cota de salida) |
| `test_cost_tariffs.py` | **RF-25** | **RNF-05**, **RNF-09** (tarifa de entrada en caché, franja punta/valle de DeepSeek por hora UTC, tokens nuevos derivados en OpenAI, franja por llamada conservada por el bucle y tarifas en el manifiesto; `R7` del protocolo de selección) |
| `test_bundle_assembly.py` | **RF-01**, **RF-22**, **RF-25** | **RNF-11**, **RNF-15** (estructura congelada y trazabilidad del borrador) |
| `test_android_bundle_fixture.py` | **RF-13**, **RF-14** | **RNF-06** (el `.bundle` de prueba de la app Android coincide archivo por archivo con lo que escribe `BundlePackager`, y el manifiesto protege cada archivo; PLAN-consumo-material.md, CM-D9) |
| `test_courses.py` | **RF-14** | **RNF-14**, **RNF-15** (cursos con código de clase sin datos del estudiante, solo caminos aprobados asignables, acceso del propietario, código regenerado que invalida el anterior y `sync/downstream` filtrado por curso sin romper el pedido sin código; PLAN-consumo-material.md, CM-D10) |
| `test_rich_content_models.py` | **RF-28** | **RNF-17** (contrato declarativo validado, accesibilidad y bundle sin `rich_content`) |
| `test_media_workflow.py` | **RF-29**, **RF-22** | **RNF-15**, **RNF-04**, **RNF-06** (validación de archivos por cabecera y límites, generar/aceptar/subir/quitar con historial, aprobación bloqueada con imágenes pendientes, `media/` con SHA-256 en `manifest.json`, regeneración que vacía el espacio de una imagen generada y conserva la del docente; ADR-015) |
| `test_openai_image_client.py` | **RF-29** | **RNF-15** (petición al proveedor, costo estimado con la fila IMG001 de `E-17`, errores transitorios frente a rechazos, sin reintentos ocultos; ADR-015) |
| `test_expert_review_images.py` | **RF-29** | **RNF-10**, **RNF-15** (selección determinista, un intento por espacio, reintento solo por fallo de transporte, tope de gasto, sin sobrescribir evidencia) |
| `test_final_video_playback.py` | **RF-24** | **RNF-14** (ADR-021: el dueño y el revisor asignado leen el video final con su tipo MIME; otro usuario recibe 403; material de otro borrador, suelto o inexistente responde 404; «Rehacer guía» reemplaza la guía en la misma lección, sin llamar al modelo si la lección no existe, no tiene guía o ya tiene video final) |
| `test_expert_review.py` | — | **RNF-10**, **RNF-09** (selección determinista de la §4.1, material sin modelo ni campos internos, orden inverso para el segundo experto salvo las imágenes, camino de demostración con imágenes generadas, aceptadas y sin cambios (`CD-4`, `CD-8`, `CD-11`), notas del observador, indicador de RNF-10 sin veredicto, «No puedo valorar» y faltantes sin imputar, SUS, RNF-09 sin tasa de éxito; comentarios con identificador estable, hojas de codificación en blanco, categoría en dos filas, desacuerdos como conteos sin coeficiente, hojas imposibles rechazadas; triangulación de cuatro filas con «no aplica» donde no hay fuente, sin cambiar el indicador y con las tres hojas o ninguna; `RD-21`, `RD-22`; tres expertos del 2026-12-01: E3 con el orden de E1, E2 sin SUS ni recorrido, filas vacías de E2 en `portal.csv` omitidas, acuerdo por pares, indicador con todos los que puntuaron, experto sin respuestas sin imputar) |
| `test_expert_review_serve.py` | — | **RNF-09**, **RNF-14** (publicar exige `--public` explícito, argumentos validados antes de arrancar, nunca reutiliza el almacenamiento de una sesión, directorios de almacenamiento por variable de entorno; la semilla del camino de demostración solo se carga en una sesión existente, completa y sin sobrescribir nada) |
| `test_expert_review_forms.py` | — | **RNF-10**, **RNF-09** (`ER-R5`: orden por experto, recorrido antes de las imágenes, imagen nombrada por nodo y recurso, anclas en los cinco valores y «No puedo valorar», detalle del error solo tras «Sí», perfil con «Otro», consentimiento, instrucción del SUS, sin modelo ni correo, textos pendientes solo en la prueba, respuestas aceptadas por `analyze`, sin sobrescribir; formulario a distancia de `E2` del 2026-12-01: sin parte 4, SUS ni preguntas del portal, mismos ítems puntuados, contexto del nodo y texto del recurso en cada imagen, video por enlace, borrador comprobado por SHA-256, pregunta de tiempo opcional) |
| `test_architecture_review_form.py` | — | **CRN-13** (`B-07`: cuatro escenarios con cuatro preguntas obligatorias, los 28 requisitos de ISO/IEC/IEEE 42010:2011 en cuadrículas con evidencia para CP/NC y tres C, enlaces al sitio de la revisión, ningún enlace a lo que el sitio no publica, consentimiento primero, código EA1–EA3, sin correo ni resumen público, instrumento legible sincronizado con la fuente, sin sobrescribir, formulario de prueba marcado, Apps Script válido) |
| `test_review_site_export.py` | — | **CRN-13** (`B-07`, `RA-D3`, protocolo v0.4: sin `docs/09_evaluation/`, scripts, `PLAN-*`, `FINDINGS-*` ni las exclusiones de la edición; reglas de la edición con textos sintéticos (cabeceras y puntos que solo citan lo no publicado, paréntesis, códigos `STK-xx`, secciones quitadas o reemplazadas, cambios exactos, recuadro «En breve», frases prohibidas también en código); sin pendientes ni frases prohibidas en la exportación del commit de la edición; una edición que ya no coincide hace fallar la exportación; todo enlace relativo resuelve dentro del sitio, enlaces que salen y vuelven a `docs/` normalizados, índices por carpeta, DA con los campos de 5.2-a, la remisión de 5.2-b y las seis inconsistencias de 5.7.1, sin recuadros «En breve», portada con la guía de lectura por secciones y el resumen y sin tiempos, menú con títulos cortos, `noindex` y `robots.txt`, sitio ancho, HTML servido sin construir, commit y huella de la edición en `FUENTE.json`, sin sobrescribir directorios ajenos) |
| `test_architecture_review_responses.py` | — | **CRN-13** (`B-07`, protocolo v0.8 §3, §5 y §11: marcas de tiempo de Google Forms en español, corte, último envío por invitado y orden EA por su marca de tiempo, correo fuera de la lista (se detiene, `--alias`, `--aparte-desconocidos`), consentimiento, no elegibles aparte, confirmación del autor sin lista, corrección de elegibilidad por marca temporal, sin correos en lo que se escribe, archivos privados fuera del repositorio, sin sobrescribir; autoevaluación leída del *commit* congelado y recuento de coincidencias) |
| `test_visual_specs.py` | **RF-28** | **RNF-11**, **RNF-17** (unión de visualizaciones por `kind`, acuerdo con JSON Schema, valores dentro de la recta, rangos físicos de cada plantilla y grafo del diagrama válido; ADR-014 §6) |
| `test_block_contract.py` | **RF-04**, **RF-28** | **RNF-11** (bloques validados por Pydantic y JSON Schema, `block_id` del servidor, bundle sin `blocks` válido, derivación determinista de `text_content`, `assessment_rubric` y `speech_text` verbalizado, límites de `B-O2` acordes entre modelo y esquema; ADR-014) |
| `test_block_rules.py` | **RF-04**, **RF-22**, **RF-23** | **RNF-11**, **RNF-15** (identidad por posición, campos derivados, secuencia por tipo y reparación; edición manual con identidad estable, sin cambio de `asset`; material `FINAL`, guía de video, diff por bloques y material manual preservado al regenerar) |
| `test_node_prompt_blocks.py` | **RF-01**, **RF-03**, **RF-28** | **RNF-11** (few-shot `node-v3` aceptado por el validador, secuencias del prompt iguales a las del servidor, `node-v2` byte a byte con su huella histórica, métricas con la versión usada, materialización y ensamblado con bloques de punta a punta; ADR-012, ADR-014) |
| `test_block_regeneration.py` | **RF-22**, **RF-23** | **RNF-05**, **RNF-11** (regla de identidad de bloques frente a la versión vigente `B-O6`, diff por bloques sin desplazamientos, posición sin versión previa, archivo `MEDIA` devuelto solo si el espacio sobrevive, vista compacta sin campos derivados, secuencias de `regeneration-v2` iguales a las del servidor y regla de 2 a 5 opciones, regeneración por la API con un modelo falso y aviso `unchanged`; regeneración por bloque `B-D12`: rechazos al solicitar, solo cambian los bloques pedidos, cambio de rol rechazado y reintentado, bloque ausente con el borrador intacto, verificación de localidad y viaje por la API; el `.bundle` aprobado lleva `speech_text` verbalizado de los bloques; ADR-014, ADR-015) |
| `test_health.py` | **RF-25** | **RNF-13** (`/health` informa el modelo cloud por defecto de ADR-016 y nunca expone credenciales) |
| `test_model_catalog.py` | **RF-01**, **RF-25** | **RNF-13** (catálogo como lista blanca; BACK no es modelo cloud) |
| `test_gemini_client.py` | **RF-25** | **RNF-13** (adaptador nativo intercambiable, modo JSON y métricas de costo) |
| `test_malformed_response_repair.py` | **RF-04**, **RF-25** | **RNF-11**, **RNF-09** (JSON vacío o malformado reparado en el bucle, con sus tokens contabilizados) |
| `test_judge.py` | **RF-03**, **RF-25** | **RNF-05**, **RNF-10** (juez cegado y registrado, datos de los bloques `VISUAL` en el renderizado, verificación determinista, ICC(A,1) con IC de McGraw y Wong, puerta de calibración contra la media o el consenso, solicitudes concurrentes a OpenRouter con reserva del peor caso bajo el tope de gasto; R3 del protocolo de selección) |
| `test_error_review.py` | **RF-03**, **RF-25** | **RNF-05**, **RNF-10** (revisión humana de errores de la selección de modelos, §6.3 v0.11 y `R8`: casos por mayoría de un juez o verificación determinista no coincidente, material ciego sin modelo ni brazo, hoja completada y `SM-P6` solo con errores confirmados) |
| `test_block_pilot_analysis.py` | **RF-03**, **RF-28** | **RNF-05**, **RNF-11** (piloto de la fase 6 del cuerpo por bloques: primera pasada por nodo sin intentos fallidos, validez final, cobertura de clases, margen de salida, costo y límites `B-O2` con los umbrales aprobados; `B-D15`) |
| `test_automatic_checks.py` | **RF-03**, **RF-25** | **RNF-05**, **RNF-10** (ítems «D» de la lista de verificación de calidad: silabeo del español e índice de Flesch-Szigriszt, códigos de destreza frente al corpus, opciones repetidas o de «todas/ninguna», opción correcta notablemente más larga, clave y resultado de ejemplos con ecuación lineal; casos de abstención tomados de falsos positivos reales; `V-07`, fase 2) |
| `test_checklist_calibration.py` | **RF-03**, **RF-25** | **RNF-05**, **RNF-10** (conjunto de calibración de la lista de verificación: 11 reglas de siembra sobre copias, 40 graves + 8 leves + 24 controles, submuestra de 40 para las personas solo con nodos no vistos en R4, regla opcional con faltante registrado, semillas que cambian el texto visible, vista previa con nodos ya vistos y consola sin información de la clave; `V-07`, fase 3) |
| `test_judge_calibration.py` | **RF-03**, **RF-25** | **RNF-05**, **RNF-10** (conjunto de calibración con 6 caminos, 24 nodos y 7 errores sembrados sobre copias, clave privada, cuadernillos ciegos por evaluador y revisión de las hojas humanas antes de la puerta y hoja de conciliación con acuerdos fijados y motivo obligatorio; R4 del protocolo de selección) |
| `test_verbalize_notation.py` | — (parte de audio de `D-13`; aún no hay RF ni RNF de audio) | — (los 12 tipos de notación del Anexo C del protocolo de síntesis de voz y los contextos ambiguos de la muestra escritos como palabras de forma determinista, los paréntesis de una cuenta, la barra entre unidades, las aclaraciones de unidades, las siglas deletreadas, los pares e intervalos, las llaves, los corchetes y los puntos suspensivos de las reglas versión 3; `AU-D4`) |
| `test_build_audio_corpus.py` | — (parte de audio de `D-13`; aún no hay RF ni RNF de audio) | — (corpus de 60 ítems del protocolo de síntesis de voz: selección determinista de `L1`, `L2` y `C`, validación de los 24 ítems `N` del Anexo C, hojas de lectura sin el texto verbalizado, SHA-256 con saltos de línea LF, salidas en LF y reproducibilidad; `AR2`) |
| `test_freeze_audio_corpus.py` | — (parte de audio de `D-13`; aún no hay RF ni RNF de audio) | — (congelamiento del corpus del protocolo de síntesis de voz: lectura esperada de `N` desde el consenso y de `L1`, `L2` y `C` desde el texto verbalizado revisado, verificación que cubre exactamente los ítems cuyo texto verbalizado cambió, correcciones acordadas aplicadas, decisiones conocidas, SHA-256 de `corpus.json` contra su manifiesto, reproducibilidad byte a byte y sin sobrescribir; `AR2`) |
| `test_build_listening_test.py` | — (parte de audio de `D-13`; aún no hay RF ni RNF de audio) | — (instrumento de la prueba de escucha del protocolo de síntesis de voz: los 24 ítems de la §6.4 con `L1` y `L2` alternados por objetivo, códigos únicos y formularios sin pistas de la configuración ni del ítem, orden determinista y distinto por evaluador, sesiones bajo el tope de 25 min, etiquetas y anclas del Anexo B, normalización RMS sin recorte con WAV sintéticos, fallo ante un SHA-256 distinto o una configuración faltante y reparto con la duración real; `AR7`) |
| `test_cloud_tts.py` | — (parte de audio de `D-13`; aún no hay RF ni RNF de audio) | — (script de la condición `N` del protocolo de síntesis de voz, con `httpx.MockTransport` y sin llamadas reales: textos de la persona iguales a los aprobados, cuerpos de *Voice Design* e Interactions, rechazo de `<` y `>`, reintentos solo por 5xx, 429 y tiempo agotado, WAV y formato de `AU-D8`, tarifas de la §7.1, tope de gasto por peor caso, simulación sin llamadas y registro de la §8; `AR3`); `language_code` opcional en la voz `V2` del humo; `--jobs` para completar una corrida con solo las síntesis que faltan, en el orden que les da el barajado del corpus completo) |
| `test_build_smoke_items.py` | — (parte de audio de `D-13`; aún no hay RF ni RNF de audio) | — (ítems de la corrida de humo de la condición `N`: `S1` es la frase de prueba aprobada de la §2.2, `S2` y `S3` el segundo `THEORETICAL_EXPLANATION` del primer camino de cada asignatura, fuera de la muestra; forma aceptada por `run_cloud_tts.load_corpus`, rechazo de «<» y «>», reproducibilidad byte a byte y sin sobrescribir; `AR6`) |
| `test_architecture_correspondences.py` | Todos los RF (CR-03, CR-07) | Todos los RNF; **CRN-13** (reglas de correspondencia CR-01 a CR-09 de ISO/IEC/IEEE 42010:2011, 5.7.3, verificadas sobre `docs/`) |
| `test_max_tokens_per_call.py` | **RF-25** | **RNF-05**, **RNF-11** (cota por tipo de llamada con respaldo global, `finish_reason`, respuestas cortadas contadas en el bucle y en el análisis; `finish_reasons`, mayor salida por llamada y parámetros de la llamada aceptada conservados por el bucle; `SM-D3`) |
| `test_model_selection.py` | **RF-01**, **RF-25** | **RNF-05** (calendario de ternas balanceado, reintentos solo por transporte, tope de gasto, modo real rechazado con `SEND_SAMPLING_PARAMS=true` (SM-D8) o sin la cota de 40 960 (SM-D3), SM-G1, IC por bootstrap de objetivos y Friedman; nodo reparado en el bucle no cuenta como primera pasada; R2 del protocolo de selección) |
| `test_model_selection_figure_data.py` | **RF-25** | **RNF-05** (CSV de las figuras de la selección: costo `SM-P3` sin caché calculado desde los tokens del banco con las tarifas de la §7.1, valle y punta en DeepSeek; latencia mediana, primera pasada y validez final copiadas de `analysis.json`; se rechazan un modelo sin caminos válidos, un modelo sin tarifa y un banco que no coincide con el análisis; figura `F-10`) |
| `test_effective_parameters.py` | **RF-25** | **RNF-05**, **RNF-13** (parámetros enviados frente a documentados como ignorados, opción sin muestreo, parámetros rechazados nunca enviados, modelo servido y nombre de la cota por API: `max_completion_tokens` en OpenAI, `maxOutputTokens` en Gemini; ADR-012, `SM-D8`) |
| `test_prompt_registry.py` | **RF-03**, **RF-25** | **RNF-05**, **RNF-15** (un cambio de texto sin subir la versión falla; cada llamada registra `prompt_id`, versión y huella; ADR-012) |
| `test_materialization_job.py` | **RF-01**, **RF-22**, **RF-25** | **RNF-09**, **RNF-15** (orden, reanudación, idempotencia y trabajo único) |
| `test_materialization_api.py` | **RF-01**, **RF-22** | **RNF-09**, **RNF-15** (202, polling, retry, autorización y estados inválidos) |
| `test_video_materialization.py` | **RF-01**, **RF-22**, **RF-25** | **RNF-15** (video planificado, guía D-09 sin duplicados y bloqueo de aprobación) |
| `test_eval_analysis.py` | **RF-01**, **RF-04** | **RNF-02**, **RNF-11** (análisis pareado de latencia, costo y validez de primera pasada; primera pasada recalculada desde las reparaciones del bucle por nodo y como proporción por objetivo, `D-16`; adenda B: costo sin descuento por caché, IC 97,5 %, veredicto de `HB1`/`HB2`, selección desde el manifiesto con reintentos, costo de los brazos fallidos, 429 reintentable y regresión contra la réplica publicada) |
| `test_mixed_model_analysis.py` | **RF-01**, **RF-04** | **RNF-11** (sensibilidad de la validez de primera pasada con modelo lineal mixto y logístico bayesiano, intercepto aleatorio por objetivo; `V-01`, protocolo §4.4; se omite sin `statsmodels`) |
| `test_ab_evaluation.py` | **RF-01**, **RF-22** | **RNF-11** (conjunto dorado, códigos indexados, pares 18/18, muestra de una repetición 6/6, reanudación con `--start-pair` y reintento de pares fallidos con `--retry-failed`: solo transporte, 429 o decodificación, máximo dos, sin sobrescribir) |
| `test_probe_skeleton_support_nodes.py` | **RF-01**, **RF-16** | **RNF-11** (cobertura de refuerzo por rama o clave conceptual, orden alternado de versiones, corrida sin red con generador falso y corte ante una clave rechazada) |
| `test_failed_arm_usage.py` | **RF-01** | **RNF-11** (arnés de evaluación: uso de *tokens* y costo de todas las llamadas de un brazo fallido —*one-shot*, esqueleto, nodo con materialización parcial, ambos— con clientes falsos; un `results.json` exitoso queda igual byte a byte) |
| `test_plan_workflow.py` | **RF-22** | **RNF-15** (historial y snapshots auditables del plan) |
| `test_plan_api.py` | **RF-01**, **RF-22** | **RNF-15**, **RNF-11** (autorización y errores del flujo de plan) |
| `test_curriculum_codes.py` | **RF-01**, **RF-02** | **RNF-15** (destreza opcional, normalizada y guardada en el borrador para reutilizar caminos, ADR-019) |
| `test_path_fork.py` | **RF-14**, **RF-29** | **RNF-15** (copia pendiente con identidad nueva y procedencia, desde un camino aprobado o en revisión; sin datos del autor; imágenes copiadas protegidas de la regeneración; rechazados con 404, ADR-019) |
| `test_path_updates.py` | **RF-14** | **RNF-15** (aviso solo con una versión aprobada más nueva; aceptar mueve los cursos; rechazar crea una copia pendiente sin datos del autor, con imágenes propias y el material del autor compartido; los cursos siguen en su versión, ADR-019) |
| `test_path_versions.py` | **RF-14** | **RNF-15** (versión nueva sin tocar la aprobada, que se sigue distribuyendo; curso con un camino reutilizado fijado en su versión, ADR-019) |
| `test_shared_paths.py` | **RF-14** | **RNF-15** (catálogo de solo lectura sin datos del autor; rechazados excluidos; filtros por destreza, estado y grado, ADR-019) |
| `test_material_rag.py` | **RF-02**, **RF-03**, **RF-22** | **RNF-12**, **RNF-15** (fragmentos del material, cita archivo/página, respaldo y propiedad) |
| `test_rag_retriever.py` | **RF-02** | **RNF-12** (Anclaje curricular oficial verificado; 30 fichas con página, grado y errores con fuente; cada destreza nueva se recupera primero para su objetivo, `D-25`) |
| `test_quadratic_check.py` | **RF-04** | **RNF-11** (raíces racionales exactas, opciones con raíces, clave parcial o irracional «no calculable»; la capa lineal congelada no cambia) |
| `test_snapshot_retrieval.py` | **RF-02** | **RNF-12** (los 12 objetivos dorados conservan su código esperado en primer lugar al crecer el corpus; instantánea determinista con huellas del corpus, `D-25`) |
| `test_syntactic_validator.py` | **RF-04** | **RNF-09**, **RNF-11** (Bucle de regeneración $\le 3$) |
| `test_knowledge_tracing.py` | **RF-12**, **RF-15** | **RNF-01** (Cálculo determinista instantáneo) |
| `test_graph_traversal.py` | **RF-13**, **RF-14**, **RF-16** | **RNF-05** (Autonomía offline absoluta) |
| `test_simulate_student_profiles.py` | **RF-16**, **RF-17** | **RNF-06** (sin llamadas a modelos ni red; simulación determinista con semilla) |
| `test_degradation_and_guardrails.py` | **RF-09**, **RF-10**, **RF-18**, **RF-20** | **RNF-01**, **RNF-03**, **RNF-07** (0 cierres en 2GB RAM) |
| `test_feedback_reformulation.py` | **RF-09**, **RF-20**, **RF-25**, **RF-27** (regla 7 de ADR-017) | **RNF-01** (BACK + NUBE caben en la ventana de 8 s), **RNF-14** (sin identificadores; 403 sin código de clase), **RNF-16** (BACK → NUBE con traza) |
| `test_feedback_correction.py` | **RF-20**, **RF-25**, **RF-27** (extensión ADR-020) | **RNF-14** (sin identificadores; 403 sin código de clase), **RNF-16** (BACK → NUBE con traza) |
| `test_full_pipeline_math_egb.py` | **RF-05**, **RF-06**, **RF-07**, **RF-11** | **RNF-06**, **RNF-08** (Cero pérdida de datos con outbox) |
| `test_skeleton_first_pipeline.py` | **RF-01**, **RF-04**, **RF-05**, **RF-22** | **RNF-11**, **RNF-15** (plan → materialización → aprobación → bundle verificable) |
| `test_offline_sync.py` | **RF-07** (confirmación, conflicto y falta de almacenamiento), **RF-08**, **RF-14** | **RNF-06**, **RNF-08**, **RNF-15** (solo bundles aprobados; SHA-256 verificado) |

---

## 4. Ejecución con la API Real de DeepSeek

Para validar la generación real con el modelo **DeepSeek V4.1 Flash**:
1. Copia [`.env.example`](../.env.example) a `.env` y configura tus claves:
   ```bash
   DEEPSEEK_API_KEY="tu-api-key-de-deepseek"
   DEEPSEEK_MODEL="deepseek-chat"  # o deepseek-v4.1-flash
   ```
2. Inicia el servidor de prueba local (desde `prototypes/reference_implementation/`):
   ```bash
   ../../.venv/bin/uvicorn src.cloud_generation_service.main:app --reload --port 8000
   ```
3. Realiza una petición POST hacia `http://localhost:8000/api/v1/curriculum/generate-learning-path`.
