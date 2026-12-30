# Descripción Arquitectónica: Identificación y Visión General

Este documento identifica la descripción arquitectónica (DA) del sistema y reúne la información que ISO/IEC/IEEE
42010:2011 exige para toda la DA: identificación y visión general (5.2), composición y problemas conocidos de cada
vista (5.5), política de versiones de los modelos (5.6), registro de inconsistencias conocidas (5.7.1) y resultados de
las evaluaciones (5.2).

---

## 1. Identificación

| Campo | Valor |
| :--- | :--- |
| **Nombre** | Arquitectura de software de dos niveles para caminos de aprendizaje adaptativos STEM con LLMs y operación offline-first |
| **Sistema de interés** | Plataforma de caminos de aprendizaje adaptativos para EGB Superior: generación asistida en la nube con revisión docente y ejecución offline en el móvil del estudiante ([vista de contexto](06_views/01_context_view.md)) |
| **Versión de la DA** | 2.3 |
| **Fecha** | 2026-11-22 |
| **Estado** | Borrador para revisión del tutor |
| **Autores** | Los dos integrantes del trabajo de titulación (ver la portada del manuscrito) |
| **Revisión y aprobación** | Tutor del trabajo de titulación |
| **Norma aplicada** | ISO/IEC/IEEE 42010:2011 |
| **Marco metodológico** | Design Science Research con Attribute-Driven Design (propuesta) |
| **Control de versiones** | Repositorio git del proyecto, rama `main` |

## 2. Visión General

El sistema tiene dos niveles. En la **nube**, el docente genera caminos de aprendizaje con un LLM anclado al
currículo, los revisa y los aprueba; solo lo aprobado se empaqueta. En el **móvil**, el estudiante recorre el camino
sin conexión, con evaluación, adaptación y retroalimentación locales, y sincroniza al recuperar internet. Un backend
propio (BACK) se usa antes que los proveedores comerciales. Las decisiones que lo justifican están en los
[ADR](08_adrs/), y los requisitos, en [docs/01_requirements/](01_requirements/).

## 3. Política de Identificación y Versiones

- La DA lleva una versión `mayor.menor`. Sube la **menor** con correcciones o ampliaciones que no cambian ninguna
  decisión; sube la **mayor** cuando cambia un ADR, un punto de vista o el catálogo de preocupaciones.
- Cada vista y cada modelo heredan la versión de la DA en la que se publican. La versión exacta de un modelo es el
  último commit que modificó su archivo (`git log -1 -- <ruta>`).
- Los JSON Schema se identifican además por su `$id`, y los diagramas C4 por el nombre de su archivo `.puml`.
- El tipo de cada modelo es el que fija la tabla de tipos de modelo de los
  [puntos de vista](02_iso42010_framework/02_viewpoints_definition.md) (§3).

## 4. Contenido de la DA

| Elemento (ISO/IEC/IEEE 42010:2011) | Documento |
| :--- | :--- |
| Interesados y preocupaciones (5.3) | [01_stakeholders_and_concerns.md](02_iso42010_framework/01_stakeholders_and_concerns.md) |
| Puntos de vista y tipos de modelo (5.4, 7) | [02_viewpoints_definition.md](02_iso42010_framework/02_viewpoints_definition.md) |
| Vistas (5.5) | §5 de este documento |
| Correspondencias y reglas (5.7.2, 5.7.3) | [RTM](07_traceability/01_requirement_traceability_matrix.md) y la [vista de realización](06_views/05_prototype_realization.md) |
| Decisiones y justificación (5.8) | [docs/08_adrs/](08_adrs/) |
| Evaluaciones (5.2) | [Auditoría ISO 42010](09_evaluation/01_iso42010_compliance_checklist.md), [informe de validez](09_evaluation/02_architectural_validity_report.md) y [revisión externa](09_evaluation/04_external_architecture_review.md) |

Fuera de las vistas, la DA incluye los requisitos, las especificaciones de interfaz de usuario
([docs/10_user_interfaces/](10_user_interfaces/)), la RTM, los ADR y las evaluaciones (5.5 lo permite).

## 5. Vistas

Cada punto de vista rige exactamente una vista. Los documentos que componen cada vista y sus tipos de modelo se
fijan en la línea «Vista» de cada punto de vista. Esta tabla registra los problemas conocidos de cada vista (5.5 d).

| Vista | Problemas conocidos |
| :--- | :--- |
| **VP-01 Contexto** | La relación con el repositorio curricular se rotula «Búsqueda semántica», pero el prototipo usa un índice léxico TF-IDF en memoria sobre 30 destrezas imprescindibles. El servidor BACK es opcional y no está desplegado. |
| **VP-02 Contenedores** | PostgreSQL con pgvector, la tabla `sync_outbox` y el agente en segundo plano (`WorkManager`) en Android están especificados pero no implementados; la app Android implementa SQLite solo para `installed_bundle` y sincronización descendente con la app a la vista (`DownstreamSync` + `AutoSyncPolicy`); la ingesta de telemetría (`POST /sync/upstream`) confirma UUID sin persistirlos ([realización](06_views/05_prototype_realization.md) §2–§3). |
| **VP-03 Componentes** | El prototipo Android implementa una versión simplificada del motor de adaptación (`AdaptationCore.kt`, sin pila de remediación con nodo de retorno ni persistencia de perfil) y no escala retroalimentación a BACK/NUBE en la arquitectura entregada (`ADR-020` reclasificado a trabajo futuro por `RA-02`). El contrato on-device describe la reformulación `T2` (`R-GD01` 15–40 palabras); las reglas exploratorias de verificación `T1` (`VerificationGuardrails.kt`, `ADR-013` no adoptado) quedan fuera del contrato productivo. |
| **VP-04 Información y datos** | El cifrado en reposo que piden CRN-18 y RNF-14 depende del cifrado de la plataforma ([ADR-022](08_adrs/ADR-022-proteccion-de-datos-del-menor.md), aceptado por el autor): solo está garantizado en teléfonos lanzados con Android 10+; la app declara `minSdk = 29` (Android 10+) desde el 2026-11-23, y ningún prototipo cifra en la app. |
| **VP-05 Comportamiento dinámico** | En la implementación de referencia en Python, la reformulación local es simulada y el nivel NUBE del árbitro de degradación es un marcador de posición; la inferencia real on-device se ejecuta en el prototipo Android. |
| **VP-06 Despliegue** | El presupuesto de RAM del escenario A excede RNF-03 en 30 MB. En la muestra formal del protocolo del teléfono v1.0 (`E-25`; Galaxy Note 20 Ultra, HONOR X7b y Galaxy A21s de 3 711 MB, único $\le 6$ GB) ninguna celda activó el módulo local, en CPU ni en GPU, y opera la degradación a plantillas (`ADR-017`); Gemma 4 E2B (ADR-008, no adoptado) incumple RNF-03 y RNF-04. |

## 6. Inconsistencias Conocidas (5.7.1)

| Inconsistencia | Estado |
| :--- | :--- |
| [ADR-002](08_adrs/ADR-002-offline-first-sync.md), [ADR-006](08_adrs/ADR-006-human-in-the-loop-review-and-manual-material.md) y el `README.md` usaban «firma criptográfica SHA-256» mientras el código usa sumas de integridad SHA-256 sin firma asimétrica. | **Resuelta (v1.1, 2026-11-22):** redacción unificada a «verificación de integridad SHA-256 (sin firma asimétrica)». |
| RNF-14 no tiene una decisión (ADR) asociada ni implementación de cifrado en reposo. | **Resuelta en la decisión (v2.1, 2026-11-23):** [ADR-022](08_adrs/ADR-022-proteccion-de-datos-del-menor.md) (aceptado por el autor) fija minimización, seudónimo, almacenamiento interno cifrado por la plataforma y solo HTTPS en la compilación de entrega; CR-03 se cumple. Sigue abierto en parte: RNF-14 queda «Parcial» (Android 10+, servidor con HTTPS sin verificar, apodo de texto libre). |
| El presupuesto de RAM de [VP-06](06_views/04_deployment_view.md) excede RNF-03 en 30 MB y Gemma 4 E2B (ADR-008) incumple RNF-03/RNF-04. | **Abierta en parte (v2.0, 2026-11-23):** el exceso de 30 MB del presupuesto de diseño sigue abierto ([informe de validez](09_evaluation/02_architectural_validity_report.md) §5); la parte de Gemma 4 E2B se resuelve: ADR-008 no cumplió su criterio de aceptación en la muestra formal (`E-25`) y pasa a `No adoptado` (RTM §4.1); rigen ADR-003 y ADR-017. |
| Desviación entre `ADR-020` (corrección en servidor sin revisión humana previa) y `ADR-006`/`RNF-15`. | **Resuelta (v1.1, 2026-11-22, `RA-02`):** `ADR-020` reclasificado a `Propuesto / Trabajo futuro` fuera de la arquitectura entregada (RTM §4.1); `ADR-006` y `RNF-15` intactos. Desde el 2026-11-26 su estado es `Propuesto / Extensión experimental` (implementada y no evaluada; sigue fuera de la arquitectura). |
| `ADR-013` (no adoptado) aparecía en la tabla activa de `RF-09` y `R-GD01` difería entre ADR-003/C4 (15–60) y contrato/Android (15–40). | **Resuelta (v1.1, 2026-11-22):** `ADR-013` movido a RTM §4.1; `R-GD01` de reformulación local unificado a 15–40 palabras en ADR-003, contrato T2, diagrama C4 y código Android. |
| Varios documentos de VP-03 y VP-05 declaran más de un punto de vista en su encabezado. | Aceptada: son modelos compartidos entre vistas (5.6 de la norma lo permite); la composición vale según la línea «Vista» de cada punto de vista. |
| [ADR-004](08_adrs/ADR-004-structured-llm-contracts-and-rag.md) y RNF-11 admiten hasta tres reintentos, mientras que el prototipo permite por defecto tres intentos en total, incluida la primera llamada (`MAX_REGENERATION_RETRIES = 3`). | **Abierta (v2.3, 2026-12-22):** diferencia señalada en el informe de revisión del manuscrito; se registra sin cambiar la decisión ni el código. |

## 7. Historial

| Versión | Fecha | Cambio |
| :--- | :--- | :--- |
| 1.0 | 2026-10-26 | Primera versión identificada de la DA, tras la conciliación documental (plan): CRN-18 y CRN-19, tipos de modelo, reglas de correspondencia, diagramas C4 regenerados y alternativas en ADR-001 a ADR-004 y ADR-008. El historial anterior está en git. |
| 1.1 | 2026-11-22 | Conciliación de auditoría (Fase 3): inventario actualizado a 30 RF, 17 RNF, 47 filas RTM y 21 ADR (18 aceptados, 1 propuesto en evaluación, 2 excluidos en RTM §4.1: ADR-013 no adoptado y ADR-020 trabajo futuro por `RA-02`); R-GD01 unificado a 15–40 palabras en reformulación local y C4 regenerado; terminología SHA-256 sin firma asimétrica; vista de realización, auditoría ISO 42010 e informe de validez sincronizados con el código y mediciones reales. |
| 2.1 | 2026-11-23 | Versión menor: [ADR-022](08_adrs/ADR-022-proteccion-de-datos-del-menor.md) (propuesto y aceptado por el autor el mismo día) registra como decisión las reglas de privacidad que el código ya cumplía, sin cambiar ninguna decisión vigente; CR-03 se cumple (22 ADR: 19 aceptados, 2 no adoptados y 1 trabajo futuro). ADR-003 registra las condiciones necesarias de hardware de la §5.3 del protocolo del teléfono y la brecha con la puerta de la app, sin cambiar su decisión. |
| 2.0 | 2026-11-23 | Versión mayor porque cambia un ADR (§3). Muestra formal del teléfono (`E-25`): ADR-008 pasa a `No adoptado` por su criterio de aceptación (RTM §4.1; 21 ADR: 18 aceptados, 2 no adoptados [`ADR-008`, `ADR-013`] y 1 trabajo futuro [`ADR-020`]); evidencia de la muestra en ADR-003 y ADR-017; veredictos de RNF-01, RNF-03, RNF-04 y RNF-07 en el informe de validez; VP-06 actualizada. |
| 2.2 | 2026-12-01 | Versión menor, sin cambio de decisiones: respuesta a la [revisión externa](09_evaluation/04_external_architecture_review.md). El modelo de revisión aclara el material propio del docente en una regeneración completa, la RTM declara cómo se identifica cada correspondencia, ADR-010 y el informe de validez registran las limitaciones señaladas, y la auditoría registra a los evaluadores externos. |
| 2.3 | 2026-12-22 | Versión menor, sin cambio de decisiones: se registra como inconsistencia conocida (§6) la diferencia entre los tres reintentos de ADR-004 y RNF-11 y los tres intentos en total del prototipo. |
