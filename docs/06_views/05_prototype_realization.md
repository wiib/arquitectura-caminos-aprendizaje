# Vista de Realización en los Prototipos

Las vistas [VP-02](02_container_view.md) y [VP-03](03_component_view.md) describen la **arquitectura objetivo**. Esta
vista indica qué parte de ella implementa cada prototipo del repositorio, qué queda solo especificado y en qué se
apartan los prototipos de la especificación. Sirve de correspondencia entre la descripción arquitectónica y el código
(ISO/IEC/IEEE 42010:2011, 5.7) y acota lo que la tesis puede afirmar sobre la implementación (`OE3`).

Estado verificado contra el código el 2026-11-22 (`fix/remediacion-auditoria`, consolidando `main` + `feature/expert-review-showcase` + Adenda B).

---

## 1. Prototipos

| Prototipo | Ruta | Alcance |
| :--- | :--- | :--- |
| **Implementación de referencia** | `prototypes/reference_implementation/` | Servicio de generación en la nube (FastAPI, 10 routers) y motor de adaptación en Python con persistencia SQLite (`sync_outbox` + `installed_bundle`). Fuente canónica de modelos, esquemas y algoritmos (**1 570** pruebas `pytest`). |
| **Portal docente** | `prototypes/teacher_web_portal/` | React 18 + TypeScript: generación, revisión de planes y borradores, edición por bloques, medios a pedido, reutilización de caminos (`ADR-019`), reproducción de video final (`ADR-021`), cursos y publicación (**237** pruebas Vitest). |
| **Prototipo Edge** | `prototypes/edge_feedback_prototype/` | App Android (Kotlin, Jetpack Compose) con inferencia real en el dispositivo (`llama.cpp` JNI y `LiteRT-LM`), reformulación `T2` (`ADR-017`), verificación exploratoria `T1`/`T1-H`, sincronización descendente automática con la app a la vista y catálogo SQLite `installed_bundle`. |
| **Recolector de benchmarks** | `prototypes/llm_bench_collector/` | App Android de medición de modelos locales (sin suite automatizada propia); no forma parte del producto. |

Estados: **Implementado** (cumple el contrato y tiene pruebas), **Parcial** (existe con alcance reducido),
**Simulado** (sustituto que imita el comportamiento), **Solo especificado** (sin código).

---

## 2. Contenedores del Nivel Nube

| Contenedor (VP-02) | Realización | Estado | Evidencia |
| :--- | :--- | :--- | :--- |
| Portal Web Docente | Portal docente | Implementado | `src/screens/` (asistente, planes, revisión, editor por bloques, materiales, cursos, caminos compartidos, publicación); reproducción de video final (`ADR-021`); autenticación simulada con cabecera `X-User-Id` en `localStorage`; **237** pruebas Vitest. |
| Servicio de Generación Curricular | Implementación de referencia | Implementado | Flujos one-shot y esqueleto-primero (`api/curriculum_routes.py`, `api/plan_routes.py`, `api/materialization_routes.py`, `api/catalog_routes.py`), catálogo de modelos (`ADR-010`/`ADR-016`) y registro de prompts (`ADR-012`). |
| Servicio de Revisión y Material Docente | Implementación de referencia | Implementado | `ReviewService`, `PlanReviewService`, `MaterialStore`, `MediaService` (`ADR-015`), `SharedCatalog` / `PathUpdateService` (`ADR-019`), entrega de video final (`ADR-021`). Autorización por cabecera `X-User-Id` sin credenciales criptográficas. |
| Servicio de Telemetría y Sincronización | Implementación de referencia | Parcial | `POST /sync/downstream` (con `class_code` y versiones fijadas de `ADR-019`) y `GET /sync/classes/{class_code}` implementados y probados de extremo a extremo contra Android. `POST /sync/upstream` solo confirma eventos guardados en pruebas locales (ADR-024), con 503 por defecto (`api/curriculum_routes.py`). |
| Base de Datos Central (PostgreSQL + pgvector) | Implementación de referencia | Simulado | Borradores, planes, trabajos, cursos y material se guardan como archivos JSON en `storage/` (`config.py`), sin PostgreSQL ni SQLAlchemy. La recuperación curricular usa un índice léxico TF-IDF en memoria (`rag/vector_store.py`, `EmbeddedVectorStore`) sobre 30 fichas de destrezas imprescindibles (`rag/curriculum_data/`), no pgvector. |
| Almacén de Bundles | Implementación de referencia | Implementado | `BundlePackager` genera el `.bundle` ZIP con `manifest.json`, `media/` y sumas SHA-256 por paquete y archivo. **Sin firma criptográfica asimétrica.** |
| Servidor de Modelos del Backend Propio (BACK) | Implementación de referencia | Parcial | Entrada `back:<modelo>` de `ModelCatalog` construida con `BACK_LLM_*` (`llm/model_catalog.py`) y enrutamiento `TierRouter`, con pruebas; no hay un servidor BACK desplegado en el repositorio. |

## 3. Contenedores del Nivel Edge Móvil

| Contenedor (VP-02) | Implementación de referencia (Python) | Prototipo Edge (Android) |
| :--- | :--- | :--- |
| App Móvil Educativa | — | **Implementado:** pantallas del estudiante (vinculación con código de clase, cursos, grafo, visor de bloques, actividades, retroalimentación, diagnóstico `E-11`), renderizado offline de `CARTESIAN_PLOT`, rectas numéricas, simulaciones, diagramas y medios (`ui/`). |
| Motor de Adaptación Local | **Implementado:** evaluador, *knowledge tracing* ($\alpha = 0,35$), recorrido del grafo y pila de remediación con nodo de retorno (`D_max = 2`, `src/adaptation_engine/core/`). | **Parcial:** `core/AdaptationCore.kt` implementa evaluación, *knowledge tracing* y navegación básica, pero difiere de la especificación y del motor Python: dispara remediación en el primer error (no al segundo), ignora `hints_used`/`time_spent`, carece de pila con nodo de retorno (`D_max = 2` es solo contador) y devuelve `RETRY` en lugar de desbloquear `WORKED_EXAMPLE` al llegar al tope. |
| Árbitro de Degradación y Hardware Profiler | **Parcial:** `DegradationArbiter` y `HardwareProfiler`; el nivel NUBE es un marcador de posición (`_legacy_cloud_stub`). | **Parcial:** `HardwareProfiler`, `FeedbackDecisionModel` y `FeedbackService` con la cadena **plantilla inmediata → reformulación local `T2` ($\le 8$ s) → plantilla** (`ADR-017`). No implementa escalamiento automático a BACK/NUBE en la arquitectura entregada (`ADR-020` reclasificado a trabajo futuro por `RA-02`). |
| Runtime SLM embebido | **Simulado:** `TemplateReformulator` devuelve un texto fijo (`slm/template_reformulator.py`). | **Implementado:** inferencia real con `llama.cpp` (JNI C++) y `LiteRT-LM` (`slm/LlamaCpp.kt`, `slm/LocalSlmEngine.kt`), con reformulación `T2` (`ReformulationGuardrails.kt`, `R-GD01` 15–40 palabras) y modo exploratorio `T1`/`T1-H` (`VerificationGuardrails.kt`). |
| Base de Datos Embebida (SQLite) | **Implementado:** DDL y repositorio SQLite con `sync_outbox`, perfil y `installed_bundle` (`storage/`). | **Parcial:** `SqliteInstalledBundleIndex` (`edge_local.db`) persiste únicamente la tabla `installed_bundle` junto con paquetes en `filesDir/bundles/`. **No existen `sync_outbox` ni persistencia SQLite del perfil/maestría** (el avance de sesión vive en estado volátil `UiState` / `SharedPreferences`). |
| Agente de Sincronización | **Implementado:** `SyncEngine` (subida del outbox, descarga y verificación SHA-256 de bundles) contra dobles del servidor (`sync/sync_engine.py`). | **Parcial (solo downstream):** `DownstreamSync` (OkHttp) + `AutoSyncPolicy` descargan, verifican SHA-256 e instalan paquetes atómicamente con la app a la vista (sin `WorkManager` en segundo plano ni subida `upstream`, probado en Realme 7 en `app_sincronizacion_automatica_2026-11-21`). |

## 4. Desviaciones conocidas respecto de la especificación

| Especificación | Prototipo | Consecuencia para la tesis |
| :--- | :--- | :--- |
| Verificación de integridad de `.bundle` ([ADR-002](../08_adrs/ADR-002-offline-first-sync.md)) | Sumas SHA-256 por paquete y archivo (sin firma asimétrica) | Se afirma integridad ante corrupción en tránsito/almacenamiento, no autenticidad criptográfica. |
| PostgreSQL + pgvector | Archivos JSON en `storage/` e índice léxico TF-IDF sobre 30 fichas | Los resultados de RAG usan recuperación léxica TF-IDF; no se afirma búsqueda semántica ni escalabilidad SQL. |
| Autenticación y autorización (API Gateway) | Cabecera `X-User-Id` sin credencial; rutas `/bundles/{id}/download`, `/sync/upstream` y `/sync/downstream` abiertas | Alcance de prototipo local/controlado; no apto para exposición pública sin pasarela de autenticación. |
| Consolidación de telemetría (RF-07, RNF-08) | Persistencia temporal solo en pruebas locales; Android sin `sync_outbox` ni subida | RNF-08 no se verifica de extremo a extremo; el outbox se verifica con el cliente Python y el servidor local. |
| Cifrado de datos locales (RNF-14) | Sin cifrado propio de la app; preferencias y base en el almacenamiento interno, cifrado por la plataforma en Android 10+; compilación de entrega solo HTTPS; el registro de interacciones `edge_interactivo.csv` va al almacenamiento externo solo en la compilación de depuración | RNF-14 **parcial** con [ADR-022](../08_adrs/ADR-022-proteccion-de-datos-del-menor.md) (aceptado por el autor): depende de que el teléfono se haya lanzado con Android 10+ (la app declara `minSdk = 29` desde el 2026-11-23) y de publicar el servidor con HTTPS. |
| Motor de adaptación en Android (`AdaptationCore.kt`) | Simplificado respecto de `01_adaptation_algorithms.md` y Python | La especificación completa de pila de remediación y *knowledge tracing* se verifica en la implementación de referencia Python (`pytest`). |
| Agente de sincronización (`WorkManager`) | `AutoSyncPolicy` en primer plano (cada 15 min o al recuperar red con la app visible) | Desviación declarada (`CM-D11`); no sincroniza con la app cerrada. |
| Reformulación en el servidor (regla 7 de [ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)) | **Implementada:** `POST /api/v1/feedback/reformulation` (BACK → NUBE) y escalamiento en la app dentro de la ventana de 8 s (`ServerEscalation.kt`) | Probada con servidores y modelos simulados; no se evalúa en teléfonos (el protocolo Edge corre en modo avión). |
| Corrección por modelo del servidor ([ADR-020](../08_adrs/ADR-020-correccion-de-la-resolucion-por-el-modelo-del-servidor.md)) | Extensión experimental implementada, fuera de la arquitectura entregada (`RA-02`) | Activa en el prototipo y no evaluada; `ADR-006` y `RNF-15` intactos. |
| API REST del motor de adaptación | Directorio huérfano `src/adaptation_engine/api/` (solo `.pyc`) retirado | El motor Python es una biblioteca ejercitada por pruebas unitarias y E2E, no un servicio HTTP independiente. |
---

## 5. Uso en el manuscrito

El capítulo de implementación (`OE3`) describe cada contenedor con el estado de esta vista. Las afirmaciones sobre
persistencia en el móvil, sincronización de extremo a extremo, firma de paquetes y cifrado local no se sostienen con
los prototipos actuales y se presentan como trabajo futuro o como parte solo especificada de la arquitectura.
