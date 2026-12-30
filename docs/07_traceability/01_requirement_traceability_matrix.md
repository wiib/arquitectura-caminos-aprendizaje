# Matriz de Trazabilidad Requisito-Componente (RTM)

La presente **Matriz de Trazabilidad Requisito-Componente (RTM)** establece el mapeo entre los Requisitos Funcionales (RF), Requisitos No Funcionales (RNF / Architectural Drivers de ADD), Preocupaciones de los Interesados (ISO/IEC 42010 Concerns), Componentes de Software, Contratos de Integración y Decisiones Arquitectónicas (ADR), asegurando la auditabilidad y validez técnica del diseño en el marco de **Design Science Research (DSR)**. Las secciones 1 y 2 van del requisito al componente, la preocupación y la decisión; las secciones 3 y 4 recorren el camino inverso, desde cada preocupación y cada ADR hasta sus requisitos. Los componentes describen la arquitectura objetivo; qué parte implementa cada prototipo se indica en la [vista de realización](../06_views/05_prototype_realization.md).

**Identificación de las correspondencias (ISO/IEC/IEEE 42010:2011, 5.7.2).** Cada fila de las §1 y §2 es una
correspondencia y se identifica por el ID de su requisito (`RF-07`, `RNF-14`); cada fila de los índices inversos, por
su preocupación o su ADR (`CRN-11`, `ADR-002`); cada celda de una matriz, por su par de elementos (`CRN-03` × `VP-04`,
`STK-01` × `CRN-05`). Junto con el documento que la contiene, ese identificador basta para citarla y auditarla
(agregado tras la [revisión externa](../09_evaluation/04_external_architecture_review.md), R7).

---

## 1. Matriz de Trazabilidad de Requisitos Funcionales (RF)

Cada fila es una correspondencia regida por la regla CR-03 (§5).

| ID Req. | Nombre del Requisito | Concern ISO 42010 | Componente Arquitectónico Responsable | Contrato / Especificación Formal | Decisión (ADR) | Métrica de Validación |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **RF-01** | Generación de Caminos STEM (DAG) | CRN-01, CRN-07 | `FewShotPromptComposer`, `CloudLLMAdapter`, `SkeletonLoopController`, `SkeletonValidator`, `NodeArtifactValidator`, `TieredGenerationService.generate_node_artifacts`, `MaterializationService`, `MaterializationJobRepository`, `assemble_bundle`, `PlanReviewScreen`, `PlanEditor` | `learning_path_bundle.json`, `path_skeleton.json`, `skeleton_proposal.json`, `NodeArtifactsPayload`, `MaterializationJob`, `cloud_generation_contracts.md`, `POST /plans`, `POST /plans/{id}/generate-artifacts` | ADR-001, ADR-004, ADR-009 | DAG válido con 3–8 nodos; IDs canónicos y cobertura de artefactos solicitados; cada nodo materializado conserva exactamente sus IDs/tipos; tiempo de generación $\le 60$ s. |
| **RF-02** | Anclaje Curricular RAG | CRN-07 | `CurriculumRAGRetriever`, `EmbeddedVectorStore` (índice léxico TF-IDF en memoria en el prototipo; `PostgreSQL/pgvector` en la arquitectura objetivo) | `rag_context_injection.json` | ADR-004 | 100% de artefactos anclados a estándares EGB Superior. |
| **RF-03** | Generación Few-Shot con Taxonomía de Bloom | CRN-07, CRN-10 | `FewShotPromptComposer`, `prompt_registry` (versión y huella por prompt) | `cloud_generation_contracts.md`, `prompt_registry.json` | ADR-004, ADR-012 | Evaluación de pertinencia pedagógica $\ge 4.0 / 5.0$ por expertos STEM. |
| **RF-04** | Validación Sintáctica y Bucle de Regeneración | CRN-08 | `SyntacticSchemaValidator`, `RegenerationLoopController`, `NodeArtifactValidator`, `NodeArtifactLoopController`, `block_rules` (secuencia de bloques por tipo, ADR-014) | `learning_path_bundle.json` (Draft 2020-12), `NodeArtifactsPayload` | ADR-004 | 100% de bundles aprobados conformes al esquema; materialización por nodo con identidad exacta y reintentos $\le 3$. |
| **RF-05** | Interfaz Docente Asistida | CRN-02 | `Portal Web Docente` | OpenAPI 3.1 (`generateLearningPath`) | ADR-001 | Tasa de éxito docente $\ge 95\%$ sin soporte técnico. |
| **RF-06** | Empaquetado de Bundles Offline | CRN-01, CRN-03 | `BundlePackager` | Formato `.bundle` ZIP + `manifest.json` con sumas SHA-256 (sin firma criptográfica) | ADR-002 | Checksum SHA-256 verificado en el 100% de descargas. |
| **RF-07** | Consolidación de Telemetría | CRN-11 | `Servicio de Telemetría y Sync` (en el prototipo, `POST /sync/upstream` confirma tras guardar solo en pruebas sintéticas) | `student_telemetry_payload.json`, SQL DDL | ADR-002 | Inserción idempotente sin pérdida de datos tras reconexión. |
| **RF-08** | Navegación y Ejecución Offline | CRN-03 | `App Móvil Educativa`, `SQLite (Room)`, `DegradationArbiter` | DDL `thesis_education.db` | ADR-001, ADR-002, ADR-005 | 100% de disponibilidad de estudio y retroalimentación sin internet; 0 llamadas a BACK/NUBE sin conexión (`test_feedback_decision_and_tiers.py`). |
| **RF-09** | Ejecución Local con SLM en Plantillas | CRN-04, CRN-09 | `LlamaCppAdapter` (JNI C++; `LiteRT-LM` evaluado en prototipo) | `template_reformulation_request.json` | ADR-003, ADR-017, ADR-018 | Plantilla inmediata; reformulación validada en $\le 8$ s (RNF-01, ADR-017). |
| **RF-10** | Guardrails Deterministas Locales | CRN-09 | `DeterministicGuardrails` | Reglas R-GD01 a R-GD04 (`ondevice_slm_contracts.md`) | ADR-003, ADR-018 | 100% de respuestas locales conformes a reglas canónicas o fallback. |
| **RF-11** | Evaluación Formativa Inmediata | CRN-04, CRN-10 | `AssessmentEvaluator` | `AssessmentRubric` (`learning_path_bundle.json`) | ADR-001 | Latencia de calificación local $\le 10$ ms. |
| **RF-12** | Perfilamiento Cognitivo Local (Kaplan, 2021) | CRN-10 | `KnowledgeTracingService`, `SQLite` | DDL `concept_mastery`, `misconception_log` | ADR-001 | Actualización determinista de $M_c$ tras cada tarea. |
| **RF-13** | Persistencia Local Embebida | CRN-03, CRN-11 | `SQLite (Room)`, `Transactional Outbox`; prototipo Android: `SqliteInstalledBundleIndex` (`SQLiteOpenHelper`, `edge_local.db`) y `BundleStore` (paquetes en `filesDir/bundles/`) | DDL `sync_outbox` e `installed_bundle` (`offline_sync_model.md`) | ADR-002 | Transacciones ACID locales garantizadas. En Android solo existe la tabla `installed_bundle` (`InstalledBundleIndexTest`, 4 pruebas instrumentadas); perfil y bandeja de salida pendientes. |
| **RF-14** | Sincronización Asíncrona Eventual | CRN-03, CRN-11 | `SyncEngineWorker` (Android WorkManager; referencia: `SyncEngine`), `ReviewService.pending_for`, `CourseService` (código de clase y caminos asignados); prototipo Android: `DownstreamSync` (OkHttp) y `AutoSyncPolicy` (sincronización automática con la app a la vista y botón opcional; sin WorkManager, desviación declarada en CM-D11), `BundleArchive` y `BundleStore` (verificación e instalación atómica); portal: `CoursesScreen` (D-03) | `POST /sync/upstream`, `POST /sync/downstream` (con `class_code` opcional), `GET /sync/classes/{class_code}`, rutas `/courses`, DDL `installed_bundle` (`offline_sync_model.md`) | ADR-002, ADR-019 | En Python se purgan los eventos confirmados tras el guardado y se conservan los pendientes ante 503; 100% de bundles aprobados pendientes recibidos al reconectar; 0 bundles instalados con SHA-256 inválido (`test_offline_sync.py`); con código de clase, solo los caminos asignados al curso (`test_courses.py`). Android: `BundleArchiveTest`, `BundleStoreTest`, `DownstreamSyncTest`, `AutoSyncPolicyTest`, `PathUpdateTest` y las pruebas de extremo a extremo `data/results/app_consumo_e2e_2026-11-14/` y `data/results/app_sincronizacion_automatica_2026-11-21/`. |
| **RF-15** | Cálculo de Dominio Conceptual | CRN-10 | `KnowledgeTracingService` | Fórmula de suavizado adaptativo ($\alpha = 0.35$) | ADR-001 | Convergencia de $M_c \in [0.0, 1.0]$. |
| **RF-16** | Ramificación Dinámica (Avance vs. Remediación) | CRN-10 | `GraphTraversalService`, `RemediationManager`; `skeleton_prompt.py` (`skeleton-v2`, regla 9) y `SkeletonValidator` (aviso de nodo sin refuerzo); portal: `PlanReviewScreen` y `planValidation.ts` (aviso al docente) | Algoritmo `evaluate_and_adapt`; `test_graph_traversal.py`, `test_skeleton_prompt.py`, `test_skeleton_validator.py`, `planValidation.test.ts`, `PlanReviewScreen.test.tsx` | ADR-001, ADR-023 | Un acierto avanza; desvío remedial solo tras un error, con intentos agotados ($\ge 2$) o error recurrente $\ge 2$; sin remediación disponible o con profundidad 2, ejemplo resuelto y continuación por el tronco. El esqueleto planifica un refuerzo por cada nodo estándar APPLY o superior (hallazgos). |
| **RF-17** | Ejecución Desacoplada del Motor | CRN-03, CRN-10 | `AdaptationCoordinator` | Interfaces abstractas Kotlin | ADR-001 | 0 llamadas remotas durante la navegación de nodos. |
| **RF-18** | Perfilado de Hardware (2GB a 6GB RAM) | CRN-05 | `HardwareProfiler` | Métricas de `ActivityManager.MemoryInfo` | ADR-003 | Medición de RAM disponible antes de inicializar SLM. |
| **RF-19** | Decisión de Activación de llama.cpp | CRN-05, CRN-06 | `DegradationArbiter`, `HardwareProfiler` | Tabla de Umbrales Mínimos (RAM $\ge$ 3GB; `asimddp` para llama.cpp en la compilación de entrega, enmienda de ADR-003 del 2026-11-23) | ADR-003 | llama.cpp no se carga en dispositivos de 2GB de RAM ni, en la compilación de entrega, sin `asimddp` (`HardwareGateTest`). |
| **RF-20** | Degradación Controlada Transparente | CRN-06 | `DegradationArbiter`, `Catálogo Plantillas` | Máquina de Estados de Degradación | ADR-003 | 0 crashes (ANRs) por OOM, conmutación $\le 200$ ms. |
| **RF-21** | Gestión Preventiva de Memoria (OOM) | CRN-05, CRN-06 | `LlamaCppAdapter`, `DegradationArbiter` | Captura de `MemoryPressureException` | ADR-003 | Cero excepciones no controladas a nivel de aplicación. |
| **RF-22** | Revisión y Aprobación Docente | CRN-14, CRN-13 | `ReviewService`, `create_materialized_draft`, `DraftRepository`, `PlanReviewService`, `PlanDraftRepository`, `MaterializationService`, `MaterializationJobRepository`, `Portal Web Docente` (`PlanReviewScreen`, `PlanEditor`, `PlansScreen`, `MaterializationPanel`) | Máquina de estados de revisión (`04_review_and_material_model.md`), `POST /drafts/{id}/review`, `POST /plans/{id}/review`, `POST /plans/{id}/generate-artifacts`, `GET /plans/{id}/materialization`, `POST /plans/{id}/materialization/retry`, `POST /drafts/{id}/regenerate` (ámbito por nodos, artefactos o bloques: `target_block_ids`) | ADR-006, ADR-009, ADR-014 | 100% de bundles distribuidos provienen de borradores `APPROVED`; el plan estructural se aprueba antes de materializar; decisiones auditables; una regeneración por bloques solo cambia los bloques pedidos. |
| **RF-23** | Material de Referencia y Material Definitivo Manual | CRN-15, CRN-07 | `MaterialStore`, `MaterialRetriever`, `LexicalMaterialIndex` (`MaterialIndex`), `chunk_material`, `ReviewService.attach_final_material`, `BundlePackager` (media) | `ReferenceMaterial` (`governance_models.py`), `MaterialChunkSet` (`chunks.json`), `POST /materials` | ADR-006 | Material `FINAL` incluido con SHA-256 en el bundle; la regeneración no sobrescribe `TEACHER_MANUAL`; el material `REFERENCE` se recupera por fragmentos con cita de archivo/página y solo lo usa su propietario o el revisor del borrador. |
| **RF-24** | Guía de Producción Manual de Video | CRN-15, CRN-01 | `VideoBriefComposer` (`video_brief_prompt.py`), `TieredGenerationService`; `GET /drafts/{draft_id}/materials/{material_id}/file` y reproductor del portal (`PhonePreview`, `useMaterialFile`) | `VideoProductionBrief` (`06_video_production_brief_contract.md`) | ADR-006, ADR-021 | Guía JSON válida (Pydantic) con escenas, prompts, pasos y checklist; aprobación bloqueada sin video final; el video final se reproduce en la vista del estudiante del portal y la guía se puede rehacer sin duplicar la lección (`test_final_video_playback.py`). |
| **RF-25** | Jerarquía de Ejecución Edge → Back → Nube | CRN-16, CRN-06 | `TierRouter`, `TierPolicy`, `ModelCatalog` (entrada BACK desde `BACK_LLM_*`), `TieredGenerationService`, `DegradationArbiter` | `04_inference_tier_hierarchy.md` | ADR-005, ADR-010 | Orden EDGE→BACK→NUBE verificado en `test_tier_router.py`; traza por nivel; sin internet solo EDGE → plantilla. |
| **RF-26** | Retroalimentación Determinista con Plantillas | CRN-17, CRN-04 | `FeedbackService`, `DEFAULT_TEMPLATES` | `StaticFeedbackTemplate`, `05_feedback_decision_model.md` | ADR-007, ADR-018 | Respuesta < 5 ms sin invocar modelos; nunca se muestra un marcador `{x}` crudo. |
| **RF-27** | Retroalimentación Inteligente con Modelo de Decisión | CRN-17, CRN-10 | `FeedbackDecisionModel`, `FeedbackService`, `DegradationArbiter`, `FeedbackReformulationService`, `ServerEscalation` (app) | `05_feedback_decision_model.md`, `feedback_reformulation_request.json` | ADR-007, ADR-005, ADR-017 | Decisión determinista y explicable; guardrails aplicados a toda salida generativa (`test_feedback_decision_and_tiers.py`); con internet, la reformulación no aceptada en el teléfono escala a BACK → NUBE dentro de 8 s con los mismos guardrails (`test_feedback_reformulation.py`, `ServerReformulationTest.kt`). *(La corrección a pedido de ADR-020 queda fuera de la arquitectura en §4.1 por `RA-02`, como extensión experimental.)* |
| **RF-28** | Contenido Enriquecido con Visualizaciones Interactivas | CRN-07, CRN-03 | `ArtifactPayload.rich_content` (`CartesianPlotSpec`), `NodeArtifactValidator`, `BundlePackager`, `CartesianPlot` (portal), `CartesianPlot` (Android) | `learning_path_bundle.json` (`$defs/CartesianPlotSpec`), `01_learning_path_graph_spec.md`, `02_teacher_web_portal_ui.md` | ADR-011, ADR-004, ADR-014 | 100% de visualizaciones validadas por Pydantic y JSON Schema; el JSON del bundle conserva `rich_content` en el ZIP; renderizado offline con texto alternativo y tabla de respaldo. |
| **RF-29** | Medios a Pedido del Docente | CRN-15, CRN-14 | Servidor implementado (M1, PLAN-block-artifacts.md): `MediaAsset`/`MediaStore`, `MediaService` y `media_routes.py`, interfaz `ImageGenerator` con el adaptador `OpenAIImageGenerator` (M2), `ReviewService` (puerta de aprobación y regeneración), `BundlePackager` (`media/` y `media_assets`); clientes (M3): `MediaSlots`/`UnplacedMediaNotice` y `useDraftMedia` (portal), `BundleMedia` y `MediaView` (Android) | Bloque `MEDIA` (`learning_path_bundle.json`, ADR-014), `04_review_and_material_model.md` | ADR-015, ADR-006 | 0 imágenes generadas durante la materialización; 100% de imágenes empaquetadas aceptadas por el docente y con procedencia y SHA-256 en `manifest.json`; aprobación bloqueada con imágenes pendientes. |
| **RF-30** | Reutilización de Caminos entre Docentes | CRN-01, CRN-14 | `curriculum_codes` (destreza en la generación), `SharedCatalog` (`shared_catalog.py`), `ReviewService.create_new_version` y versiones publicadas, `CourseService` (`reused_versions`, `declined_versions`), `PathUpdateService` (`path_updates.py`), `copy_into_new_draft` (`draft_copy.py`); portal: `ExistingPaths`, `PathUpdates`, «Crear nueva versión» en `ReviewerScreen` y caminos reutilizados en `CoursesScreen` | `GET /shared-paths`, `GET /shared-paths/{bundle_id}`, `POST /shared-paths/{bundle_id}/fork`, `POST /drafts/{id}/new-version`, `GET /notifications`, `POST /notifications/{bundle_id}/accept` y `…/reject`; `curriculum_standard_code` opcional en las peticiones de generación (`01_cloud_generation_contracts.md`, `04_review_and_material_model.md`) | ADR-019, ADR-006, ADR-002 | Catálogo sin datos del autor; 100% de copias con identidad nueva, `PENDING_REVIEW` y procedencia; un curso que reutiliza un camino recibe solo la versión aceptada (`test_shared_paths.py`, `test_path_versions.py`, `test_path_updates.py`, `test_path_fork.py`, `ExistingPaths.test.tsx`, `PathUpdates.test.tsx`). |

---

## 2. Matriz de Trazabilidad de Requisitos No Funcionales (RNF / ADD Drivers)

Cada fila es una correspondencia regida por la regla CR-03 (§5).

| ID RNF | Atributo de Calidad (ISO 25010) | Requisito No Funcional | Concern ISO 42010 | Componente / Mecanismo Implementado | Decisión (ADR) | Métrica Meta |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **RNF-01** | Eficiencia de Desempeño | Latencia On-Device (llama.cpp) | CRN-04 | Compilación C++ NEON ARM64 + Cuantización 4-bit (Q4_K_M) | ADR-003, ADR-017 | Plantilla en $\le 200$ ms; reformulación validada en $\le 8$ s en $\ge 90$ % de los casos. |
| **RNF-02** | Eficiencia de Desempeño | Latencia de Generación Cloud | CRN-01 | Microservicio FastAPI + LLM JSON Mode estructurado | ADR-004, ADR-009 | Tiempo total por módulo STEM $\le 60$ s. |
| **RNF-03** | Eficiencia de Desempeño | Consumo de RAM Móvil (2GB-6GB) | CRN-05 | Umbral de activación $\ge 3$GB RAM; bloqueo en 2GB | ADR-003 | Consumo pico del SLM $\le 1.2$ GB RAM. |
| **RNF-04** | Eficiencia de Desempeño | Consumo de Almacenamiento Local | CRN-05 | Formato GGUF 4-bit comprimido + bundles optimizados | ADR-003 | Pesos SLM $\le 1.2$ GB, bundles $\le 400$ MB. |
| **RNF-05** | Eficiencia de Costos (FinOps) | Optimización de Tokens Cloud | CRN-12 | Inyección Few-Shot concisa y RAG acotado a 4 fragmentos; comparación atribuible por `prompt_id`, versión y huella de prompt, parámetros enviados frente a ignorados y modelo servido en cada llamada (ADR-012); `run_model_selection.py` y `analyze_model_selection.py` para la comparación pareada de modelos | ADR-010, ADR-012, ADR-016 | Medición comparativa en al menos 2 modelos (DeepSeek, GPT6 Luna y Gemini 3.8 Flash). |
| **RNF-06** | Confiabilidad | Autonomía Operativa Offline-First | CRN-03 | Arquitectura de Dos Niveles + persistencia completa en SQLite + retroalimentación local (EDGE / plantillas); sin dependencia de red local | ADR-001, ADR-002 | 100% de operatividad en modo desconectado. |
| **RNF-07** | Confiabilidad | Tolerancia a Fallos y Degradación | CRN-06 | Árbitro de degradación a plantillas estáticas validadas | ADR-003, ADR-005 | 0 cierres forzados, conmutación $\le 200$ ms. |
| **RNF-08** | Confiabilidad | Integridad en Sincronización | CRN-11 | Patrón Transactional Outbox + UUIDs idempotentes | ADR-002 | Meta de 0% de pérdida. [33 intentos recuperados](../09_evaluation/continuidad-offline.md) en pruebas locales, pendiente en Android. |
| **RNF-09** | Usabilidad | Operabilidad para Docentes No Técnicos | CRN-02 | Portal Web con abstracción de prompts y formularios didácticos | ADR-001 | Tasa de éxito docente $\ge 95\%$ sin soporte. |
| **RNF-10** | Usabilidad / Calidad | Pertinencia Pedagógica EGB Superior | CRN-07 | Few-Shot alineado a Bloom y rúbricas de distractores | ADR-004 | Promedio $\ge 4.0 / 5.0$ evaluado por expertos STEM. |
| **RNF-11** | Mantenibilidad | Validación Sintáctica Estricta | CRN-08, CRN-19 | `SyntacticSchemaValidator` con JSON Schema Draft 2020-12 | ADR-004, ADR-011, ADR-014 | 100% de artefactos conformes al esquema. |
| **RNF-12** | Seguridad Pedagógica | Mitigación de Alucinaciones | CRN-07, CRN-09 | RAG curricular en la nube + Guardrails deterministas locales | ADR-003, ADR-004 | Anclaje curricular verificado en el 100% de artefactos. |
| **RNF-13** | Mantenibilidad | Desacoplamiento de Proveedores | CRN-12, CRN-19 | `ModelCatalog`, `build_text_client`, `TextGenerationClient`, `OpenAICompatibleClient`, `GeminiClient`, `UnavailableTextClient` | ADR-010 | Sustitución de proveedor mediante una entrada del catálogo, sin cambios en el núcleo. |
| **RNF-14** | Seguridad y Privacidad | Privacidad de Datos del Menor | CRN-18 | Minimización y seudónimo UUIDv4 (`client_id`); datos del estudiante solo en el almacenamiento interno de la app, cifrado por la plataforma en Android 10+; compilación de entrega solo HTTPS (`network_security_config.xml`) | ADR-022 | Cifrado en tránsito vía TLS 1.3 y cifrado de datos locales en reposo; minimización con UUIDv4 (parcial: depende de Android 10+ y de publicar el servidor con HTTPS; sin cifrado propio de la app). |
| **RNF-15** | Seguridad Pedagógica / Auditabilidad | Trazabilidad y Control Humano | CRN-13, CRN-14 | `ReviewService` (estado `APPROVED` como único origen de empaquetado), `PlanReviewService` (plan aprobado antes de materializar), `MaterializationJobRepository` (progreso, intentos y errores por nodo), historial `ReviewRecord` | ADR-006, ADR-009, ADR-019 | 100% de bundles distribuidos provienen de borradores aprobados y de un plan estructural aprobado; cada decisión e intento de materialización queda auditado. |
| **RNF-16** | Eficiencia de Costos | Eficiencia de Costo y Cercanía de Cómputo (Jerarquía) | CRN-16 | `TierRouter` con traza `tier_trace` | ADR-005 | 0 invocaciones a un nivel superior si el inferior resolvió. |
| **RNF-17** | Seguridad / Accesibilidad | Seguridad y Accesibilidad del Contenido Enriquecido | CRN-03, CRN-07 | `CartesianPlotSpec` (`extra="forbid"`), `NodeArtifactValidator`, `RICH_CONTENT_ENABLED`, `CartesianPlot` (portal), `CartesianPlot` (Android) | ADR-011, ADR-014 | 100% validadas contra el contrato; 0% de ejecución de HTML/JS generado; 100% con `alt_text`, descripción larga y respaldo textual; renderizado sin peticiones de red. |



---

## 3. Índice Inverso por Preocupación (Concern → Requisitos)

Derivado de las columnas de preocupaciones de las secciones 1 y 2 (regla CR-04 de la §5).

| Preocupación | Requisitos que la atienden |
| :--- | :--- |
| **CRN-01** Reducción de Tiempo de Producción Docente | RF-01, RF-06, RF-24, RF-30, RNF-02 |
| **CRN-02** Operabilidad Intuitiva Sin Barrera Técnica | RF-05, RNF-09 |
| **CRN-03** Autonomía Operativa Offline-First | RF-06, RF-08, RF-13, RF-14, RF-17, RF-28, RNF-06, RNF-17 |
| **CRN-04** Fluidez Cognitiva y Baja Latencia | RF-09, RF-11, RF-26, RNF-01 |
| **CRN-05** Viabilidad en Hardware Móvil (2GB a 6GB RAM) | RF-18, RF-19, RF-21, RNF-03, RNF-04 |
| **CRN-06** Degradación Controlada y Resiliencia | RF-19, RF-20, RF-21, RF-25, RNF-07 |
| **CRN-07** Anclaje Curricular y Mitigación de Alucinaciones | RF-01, RF-02, RF-03, RF-23, RF-28, RNF-10, RNF-12, RNF-17 |
| **CRN-08** Validación Sintáctica Estricta y Autocorrección | RF-04, RNF-11 |
| **CRN-09** Acotamiento y Guardrails en Inferencia Local | RF-09, RF-10, RNF-12 |
| **CRN-10** Adaptabilidad al Perfil del Estudiante (Kaplan, 2021) | RF-03, RF-11, RF-12, RF-15, RF-16, RF-17, RF-27 |
| **CRN-11** Consistencia en Sincronización Asíncrona | RF-07, RF-13, RF-14, RNF-08 |
| **CRN-12** Optimización de Costos y Tokens por Módulo | RNF-05, RNF-13 |
| **CRN-13** Trazabilidad y Validez Normativa (DSR / ISO 42010) | RF-22, RNF-15 |
| **CRN-14** Control Humano y Calidad del Material | RF-22, RF-29, RF-30, RNF-15 |
| **CRN-15** Flexibilidad de Autoría (Material Propio y Video Manual) | RF-23, RF-24, RF-29 |
| **CRN-16** Soberanía de Cómputo y Costo (Jerarquía Edge → Back → Nube) | RF-25, RNF-16 |
| **CRN-17** Personalización Pedagógica de la Retroalimentación | RF-26, RF-27 |
| **CRN-18** Privacidad y Protección de Datos del Menor | RNF-14 |
| **CRN-19** Mantenibilidad y Evolucionabilidad | RNF-11, RNF-13 |

## 4. Índice Inverso por Decisión (ADR → Requisitos)

Derivado de las columnas de decisiones de las secciones 1 y 2 (regla CR-05 de la §5). Solo incluye ADR vigentes o en evaluación dentro de la arquitectura entregada; las decisiones no adoptadas o diferidas a trabajo futuro se listan en la §4.1.

| Decisión | Requisitos que la aplican |
| :--- | :--- |
| [ADR-001](../08_adrs/ADR-001-two-tier-architecture.md) Adopción de una Arquitectura Distribuida de Dos Niveles (Cloud y Mobile Edge) | RF-01, RF-05, RF-08, RF-11, RF-12, RF-15, RF-16, RF-17, RNF-06, RNF-09 |
| [ADR-002](../08_adrs/ADR-002-offline-first-sync.md) Protocolo de Sincronización Offline-First, Patrón Outbox y Versionado Inmutable | RF-06, RF-07, RF-08, RF-13, RF-14, RF-30, RNF-06, RNF-08 |
| [ADR-003](../08_adrs/ADR-003-ondevice-inference-runtime.md) Inferencia On-Device con llama.cpp Acotada a Plantillas Estáticas y Umbrales de Hardware | RF-09, RF-10, RF-18, RF-19, RF-20, RF-21, RNF-01, RNF-03, RNF-04, RNF-07, RNF-12 |
| [ADR-004](../08_adrs/ADR-004-structured-llm-contracts-and-rag.md) Validación Sintáctica Estricta, Bucle de Regeneración y Anclaje Curricular RAG | RF-01, RF-02, RF-03, RF-04, RF-28, RNF-02, RNF-10, RNF-11, RNF-12 |
| [ADR-005](../08_adrs/ADR-005-edge-back-cloud-execution-hierarchy.md) Jerarquía de Ejecución de Modelos y Procesos Edge → Back → Nube | RF-08, RF-25, RF-27, RNF-07, RNF-16 |
| [ADR-006](../08_adrs/ADR-006-human-in-the-loop-review-and-manual-material.md) Revisión Humana Obligatoria, Material Manual del Docente y Guía de Producción de Video | RF-22, RF-23, RF-24, RF-29, RF-30, RNF-15 |
| [ADR-007](../08_adrs/ADR-007-feedback-decision-model.md) Retroalimentación Determinista con Plantillas e Inteligente mediante un Modelo de Decisión | RF-26, RF-27 |
| [ADR-009](../08_adrs/ADR-009-skeleton-first-generation.md) Generación Esqueleto-Primero y Materialización por Nodo | RF-01, RF-22, RNF-02, RNF-15 |
| [ADR-010](../08_adrs/ADR-010-model-catalog-and-provider-adapters.md) Catálogo de Modelos Cloud y Adaptadores de Proveedor | RF-25, RNF-05, RNF-13 |
| [ADR-011](../08_adrs/ADR-011-rich-content-contract.md) Contrato de Contenido Enriquecido Declarativo | RF-28, RNF-11, RNF-17 |
| [ADR-012](../08_adrs/ADR-012-prompt-registry-and-effective-parameters.md) Registro y Versionado de Prompts y Parámetros Efectivos | RF-03, RNF-05 |
| [ADR-014](../08_adrs/ADR-014-block-artifact-body.md) Cuerpo del Artefacto como Secuencia de Bloques Tipados | RF-22, RF-28, RNF-11, RNF-17 |
| [ADR-015](../08_adrs/ADR-015-teacher-triggered-media.md) Medios Generados a Pedido del Docente y Revisados antes de Empaquetar | RF-29 |
| [ADR-016](../08_adrs/ADR-016-cloud-text-model-selection.md) Selección del Modelo de Texto en la Nube (GPT6 Luna) | RNF-05 |
| [ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md) Retroalimentación Local con Plantilla Inmediata y Reformulación en ≤ 8 s | RF-09, RF-27, RNF-01 |
| [ADR-018](../08_adrs/ADR-018-valores-de-plantillas-de-retroalimentacion.md) Valores de los Marcadores de las Plantillas de Retroalimentación en el Contrato | RF-09, RF-10, RF-26 |
| [ADR-019](../08_adrs/ADR-019-reutilizacion-de-caminos-entre-docentes.md) Reutilización de Caminos entre Docentes por Destreza | RF-14, RF-30, RNF-15 |
| [ADR-021](../08_adrs/ADR-021-reproduccion-del-video-final-en-el-portal.md) Reproducción del Video Final del Docente en el Portal y Guía Rehecha | RF-24 |
| [ADR-022](../08_adrs/ADR-022-proteccion-de-datos-del-menor.md) Protección de los Datos del Menor: Minimización, Seudónimo y Cifrado de la Plataforma | RNF-14 |
| [ADR-023](../08_adrs/ADR-023-regla-de-avance-del-motor-de-adaptacion.md) Regla de Avance del Motor de Adaptación y Salida de la Remediación Agotada | RF-16 |


### 4.1 Decisiones no adoptadas, diferidas o experimentales (excluidas de CR-05)

| Decisión | Estado | Motivo de exclusión de la arquitectura entregada |
| :--- | :--- | :--- |
| [ADR-013](../08_adrs/ADR-013-verificador-determinista-pasos-edge.md) Verificador Determinista de Pasos con SLM Limitado al Comentario (Condición `T1-H`) | **No adoptado** | Sustituido en alcance por ADR-017 (`D-12`, ratificado el 2026-11-10); se conserva solo como instrumento de medición exploratorio (`T1-H`). |
| [ADR-008](../08_adrs/ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md) Gemma 4 E2B sobre LiteRT-LM como Runtime de Inferencia On-Device (Prototipo) | **No adoptado** | No cumplió su criterio de aceptación en la muestra formal del protocolo del teléfono v1.0 (`E-25`, 2026-11-23), ni en CPU ni en GPU; rige ADR-003 con ADR-017. El adaptador `LiteRT-LM` queda en el prototipo como instrumento de evaluación. |
| [ADR-020](../08_adrs/ADR-020-correccion-de-la-resolucion-por-el-modelo-del-servidor.md) Corrección de la Resolución por el Modelo del Servidor a Pedido del Estudiante | **Propuesto / Extensión experimental** | Reclasificado fuera de la arquitectura entregada el 2026-11-22 (`RA-02`) para preservar intacta la invariante de revisión humana previa (`ADR-006`, `RNF-15`). Desde el 2026-11-26 se describe como extensión experimental implementada en el prototipo y no evaluada (`RN-D7`). |
| [ADR-024](../08_adrs/ADR-024-telemetria-sintetica.md) Recepción de telemetría sintética | Extensión experimental | RF-07, RF-14 y RNF-08 en el entorno local, sin despliegue ni consolidación de dominio. |
**Nota sobre la tasa de éxito de generación** (`OE4`, 02_OBJETIVOS.md): no tiene un identificador propio; se mide con las métricas de RF-04 y RNF-11 (validez de primera pasada del camino, `P1` del [protocolo A/B](../../thesis/EVALUATION_PROTOCOL.md)).

---

## 5. Reglas de Correspondencia (ISO/IEC/IEEE 42010:2011, 5.7.3)

Cada correspondencia de la DA está regida por una de estas reglas. La prueba
[`test_architecture_correspondences.py`](../../prototypes/reference_implementation/tests/unit/test_architecture_correspondences.py)
las verifica leyendo los documentos; se ejecuta con la suite del backend. Si una violación registrada se corrige o
aparece otra, la prueba falla hasta que se actualicen esta tabla y la prueba.

| Regla | Enunciado | Correspondencias que rige | Estado (2026-11-23) |
| :--- | :--- | :--- | :--- |
| **CR-01** | Cada preocupación está encuadrada por al menos un punto de vista, y la matriz de cobertura coincide con las preocupaciones declaradas por cada punto de vista. | Preocupación ↔ punto de vista ([puntos de vista](../02_iso42010_framework/02_viewpoints_definition.md) §1–§2) | Se cumple |
| **CR-02** | Cada vista C4 declara en su encabezado exactamente las preocupaciones de su punto de vista. | Vista ↔ punto de vista ([docs/06_views/](../06_views/)) | Se cumple |
| **CR-03** | Cada requisito tiene al menos una preocupación, un componente y una decisión, y todo requisito del catálogo está en esta matriz. | Requisito ↔ preocupación, componente, contrato y ADR (§1–§2) | Se cumple (desde 2026-11-23, con ADR-022; antes, violada: RNF-14 sin ADR) |
| **CR-04** | Cada preocupación es atendida por al menos un requisito. | Preocupación ↔ requisito (§3) | Se cumple |
| **CR-05** | Cada ADR vigente o en evaluación (`Aceptado` o `Propuesto` en alcance) es aplicado por al menos un requisito; los ADR no adoptados o de trabajo futuro se registran en §4.1 y no aparecen en las tablas activas. | ADR ↔ requisito (§4 y §4.1) | Se cumple |
| **CR-06** | Los índices inversos coinciden con las tablas directas. | §3 y §4 frente a §1 y §2 | Se cumple |
| **CR-07** | Cada requisito está asignado a al menos un interesado. | Interesado ↔ requisito ([interesados](../02_iso42010_framework/01_stakeholders_and_concerns.md) §3) | Se cumple |
| **CR-08** | Los interesados de cada preocupación existen y coinciden con la matriz interesado–preocupación. | Interesado ↔ preocupación (ídem, §2–§3) | Se cumple |
| **CR-09** | Cada punto de vista declara tipos de modelo y fuentes definidos en el documento de puntos de vista, y nombra su vista; todo tipo de modelo definido se usa. | Punto de vista ↔ tipo de modelo ↔ fuente (puntos de vista §1, §3, §4) | Se cumple |
