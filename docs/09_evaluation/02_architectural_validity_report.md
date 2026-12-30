# Informe Técnico de Validez Arquitectónica (Objetivo Específico 2)

Este informe resume el estado de la arquitectura frente al **Objetivo Específico 2**, los compromisos de diseño con
la evidencia que hoy los respalda y lo que falta. Reemplaza la versión anterior, que declaraba el objetivo
«formalmente concluido y validado» con conteos desactualizados (27 RF, 16 RNF, 7 ADR) y sin registrar los
resultados del A/B.

- **Fecha:** 2026-11-23 (actualiza la del 2026-11-22 con la muestra formal del teléfono, `E-25`; la anterior era del 2026-10-26 sobre la DA v1.1).
- **Fuentes:** [auditoría ISO 42010](01_iso42010_compliance_checklist.md), [RTM](../07_traceability/01_requirement_traceability_matrix.md),
  [vista de realización](../06_views/05_prototype_realization.md) y plan de evidencia.
- **Naturaleza:** autoevaluación de los autores, contrastada el 2026-12-01 con una revisión externa de tres
  evaluadores (§7; [resultados y respuesta del equipo](04_external_architecture_review.md)).

---

## 1. Objetivo Específico 2

> *"Diseñar la arquitectura de software del sistema que incluye el modelo de datos, los contratos de integración con
> LLMs y el motor de adaptación de caminos de aprendizaje, evaluando la trazabilidad requisito-componente y su
> validez arquitectónica según la norma ISO/IEC 42010."*

| Parte del objetivo | Estado | Evidencia |
| :--- | :--- | :--- |
| Modelo de datos | Diseñado e implementado en contratos | DAG con niveles de Bloom, perfil del estudiante, sincronización y revisión en [docs/03_data_model/](../03_data_model/); JSON Schema 2020-12 y modelos Pydantic con pruebas de contrato. |
| Contratos de integración con LLMs | Diseñados e implementados en la nube y en Android (`T2`) | [docs/04_llm_contracts/](../04_llm_contracts/): generación one-shot y esqueleto-primero, cuerpo por bloques (`ADR-014`), medios a pedido (`ADR-015`), RAG sobre 30 destrezas, contenido enriquecido, registro de prompts (`ADR-012`), contrato on-device de reformulación `T2` (`R-GD01` 15–40 palabras) y degradación a plantilla inmediata (`ADR-017`). |
| Motor de adaptación | Diseñado e implementado en Python; parcial en Android | [docs/05_adaptation_engine/](../05_adaptation_engine/); implementación completa en `src/adaptation_engine/`, simplificada en Android (`AdaptationCore.kt`, ver [vista de realización](../06_views/05_prototype_realization.md) §3). |
| Trazabilidad requisito-componente | Completa en la documentación | 30/30 RF y 17/17 RNF con preocupación y componente (incluidos `RF-29`/`ADR-015`, `RF-30`/`ADR-019` y reproducción de video `ADR-021`); 47/47 con ADR desde el 2026-11-23 (`RNF-14` con `ADR-022`, aceptado por el autor; antes, violación registrada de `CR-03`); 19/19 preocupaciones con al menos un requisito y un punto de vista; 19 ADR aplicables en índice inverso y 3 ADR excluidos (`ADR-008` y `ADR-013` no adoptados, `ADR-020` trabajo futuro) documentados en RTM §4.1. Nueve reglas de correspondencia verificadas por 12 pruebas automatizadas (`test_architecture_correspondences.py`). |
| Validez según ISO 42010 | Sustancial, no plena | Edición 2011, requisito por requisito: cláusula 5, 21 C y 2 CP; cláusula 7, 5 C. No se declara conformidad plena. |

---

## 2. Inventario

30 RF, 17 RNF, 47 filas RTM, 5 interesados, 19 preocupaciones, 6 puntos de vista con 14 tipos de modelo, 4 vistas C4 más las vistas de datos y dinámica, y **22 ADR registrados** (19 aceptados [incluido `ADR-022`, 2026-11-23], 2 no adoptados [`ADR-008`, por su criterio de aceptación en la muestra formal del teléfono, y `ADR-013`] y 1 propuesto/extensión experimental [`ADR-020`, fuera de la arquitectura por `RA-02`]). Los conteos y sus fuentes están en la §5 de la [auditoría](01_iso42010_compliance_checklist.md).

---

## 3. Realización en los prototipos

La arquitectura objetivo está implementada de forma desigual ([vista de realización](../06_views/05_prototype_realization.md)):

- **Implementado:** servicio de generación (one-shot y esqueleto-primero, bloques `ADR-014`, medios `ADR-015`, reutilización `ADR-019`, video `ADR-021`), revisión y material docente, portal React (**237** pruebas Vitest), empaquetado de bundles con SHA-256, motor de adaptación y sincronización del cliente en Python (**1 570** pruebas `pytest`), inferencia real (`llama.cpp` y `LiteRT-LM`), reformulación `T2` (`ADR-017`), índice SQLite `installed_bundle` y sincronización *downstream* automática en primer plano en Android.
- **Parcial o simulado:** persistencia central (archivos JSON en lugar de PostgreSQL), RAG (índice léxico TF-IDF sobre 30 fichas en lugar de pgvector), autenticación (cabecera `X-User-Id` sin credencial), telemetría (`POST /sync/upstream` no persiste), motor de adaptación en Android (`AdaptationCore.kt` simplificado), niveles BACK y NUBE de la retroalimentación.
- **Solo especificado:** `sync_outbox` y perfil cognitivo persistido en Android, agente en segundo plano `WorkManager`, firma asimétrica de paquetes (se usa verificación SHA-256 sin firma) y cifrado propio de la app en reposo (`RNF-14`; `ADR-022` lo exige cuando existan datos de aprendizaje en el teléfono y, mientras tanto, delega el cifrado en la plataforma).
---

## 4. Compromisos de diseño y su evidencia

| Compromiso | Decisión | Evidencia actual |
| :--- | :--- | :--- |
| Autonomía offline frente a consistencia inmediata de los datos | Outbox transaccional en SQLite y versionado inmutable de bundles ([ADR-002](../08_adrs/ADR-002-offline-first-sync.md), enmienda [ADR-019](../08_adrs/ADR-019-reutilizacion-de-caminos-entre-docentes.md)) | Descarga e instalación *downstream* verificadas de extremo a extremo en Android (`app_sincronizacion_automatica_2026-11-21`). Outbox *upstream* verificado solo en Python con dobles (L1): el servidor no persiste telemetría y Android no tiene `sync_outbox`. |
| Expresividad del modelo local frente a estabilidad en 2–6 GB | `llama.cpp` acotado, umbral de hardware ([ADR-003](../08_adrs/ADR-003-ondevice-inference-runtime.md)) y plantilla inmediata $\le 200$ ms + reformulación $\le 8$ s ([ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)); Gemma 4 E2B sobre LiteRT-LM no adoptado ([ADR-008](../08_adrs/ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md)) | Muestra formal del protocolo del teléfono v1.0 (`E-25`, [análisis consolidado](../../data/results/edge_viability_2026-11-22/analisis_consolidado_con_gpu/README.md); L2 por teléfono) en el Galaxy Note 20 Ultra (7 444 MB), el HONOR X7b (7 656 MB) y el Galaxy A21s (3 711 MB, único $\le 6$ GB): ninguna de las 12 celdas activa el módulo local y opera la degradación controlada. La estabilidad se cumple (0 cierres en 1 125 casos, plantilla en $\le 50$ ms); la expresividad no se obtuvo en el hardware medido. |
| Creatividad del LLM frente a rigor curricular | RAG obligatorio, contratos estrictos y bucle de regeneración ([ADR-004](../08_adrs/ADR-004-structured-llm-contracts-and-rag.md)), selección de modelo ([ADR-016](../08_adrs/ADR-016-cloud-text-model-selection.md)) | RAG léxico TF-IDF sobre 30 fichas (12 evaluadas). Los jueces LLM no pasaron la calibración (`ICC` humano-humano $-0,30$ a $+0,12$); la selección de GPT6 Luna se apoyó en validez estructural, costo y verificación humana de errores factuales (308 artefactos). |
| Control docente de la estructura frente a costo y latencia | Esqueleto-primero con materialización por nodo ([ADR-009](../08_adrs/ADR-009-skeleton-first-generation.md)) | En la evaluación confirmatoria con `deepseek-flash` (34/36 pares, L3 ratificado el 2026-11-10): primera pasada 22/34 frente a 7/34 (`D-16`; sensibilidad 30 pares `[0,0, +0,67]`), con mayor costo en tokens ($\Delta$ mediana $+21\,611,5$) y tiempo ($+57,4$ s). En la réplica exploratoria con `gpt-6-luna` (36/36 pares, L2): primera pasada 35/36 frente a 36/36 y menor costo con esqueleto-primero (`-USD 0,001295`). |
| Respuesta inmediata frente a flexibilidad de las rutas | Motor determinista local sobre el DAG ([ADR-001](../08_adrs/ADR-001-two-tier-architecture.md)) | Verificado por pruebas del motor Python (L1); implementación simplificada en Android (`AdaptationCore.kt`). |

---

## 5. Requisitos no funcionales con veredicto conocido

| RNF | Veredicto | Motivo |
| :--- | :--- | :--- |
| **RNF-01** (plantilla $\le 200$ ms; reformulación $\le 8$ s en $\ge 90$ %) | **Parcial / No cumplido en $\le 6$ GB** (degradación activa) | Plantilla visible en $\le 50$ ms en los 1 125 casos de la muestra formal (`E-25`). La reformulación en $\le 8$ s en $\ge 90$ % solo la cumple Qwen3 1.7B en CPU en el Note 20 Ultra (90/90), con 23/90 salidas aceptadas; en el X7b y el A21s, sin `asimddp`, ninguna celda termina un caso a tiempo en CPU, y en GPU Gemma 4 E2B llega a 31/90 en el Note 20 Ultra y a 0/90 en los otros dos (`C-11`, L2). |
| **RNF-02** (generación $\le 60$ s por módulo) | **No cumplido** en esqueleto-primero | En DeepSeek (34 pares, L3), 0/34 caminos completaron en $\le 60$ s (mediana 111,6 s); en la réplica con GPT6 Luna (36 pares, L2), 13/36 completaron en $\le 60$ s (mediana 67,5 s). Cada petición síncrona individual sí quedó $\le 60$ s (`C-09`). |
| **RNF-03** (RAM pico SLM $\le 1,2$ GB) | **Parcial** (cumple solo Bonsai 2 2B) | En la muestra formal, Bonsai 2 2B usó 759–855 MB en los tres teléfonos; Qwen3 1.7B, 1 327–2 411 MB; Gemma 4 E2B, 1 250–1 852 MB en CPU y 1 952–2 299 MB en GPU (ADR-008, no adoptado). El presupuesto teórico de diseño de VP-06 excede la cota en 30 MB (`C-11`). |
| **RNF-04** (pesos SLM $\le 1,2$ GB; bundles $\le 400$ MB) | **Parcial** (depende del modelo) | Los bundles cumplen holgadamente ($\ll 400$ MB); Bonsai 2 2B (521 MB) y Qwen3 1.7B (1 008 MB) cumplen la cota de pesos; Gemma 4 E2B (2 468 MiB) la incumple. |
| **RNF-05** (costo y tokens comparados en $\ge 2$ modelos) | **Cumplido** (selección ejecutada) | Cribado de 7 modelos y comparación pareada de 3 finalistas × 36 caminos (`ADR-016`, GPT6 Luna seleccionado; `C-08`, L2/L3). |
| **RNF-07** (degradación controlada: 0 cierres, conmutación $\le 200$ ms) | **Cumplido en la muestra** | 0 cierres en 1 125 casos y conmutación a plantilla de 50 ms como máximo en los tres teléfonos (`E-25`); en el A21s, con el módulo desactivado, 45/45 casos resueltos con plantilla (`EV-G6`). Cuando el motor de Gemma 4 E2B no respondió a la cancelación, la app lo marcó como fallido y siguió con la plantilla sin conexión, sin cierre. |
| **RNF-08** (integridad de la sincronización) | **Parcial / No verificado de extremo a extremo** | Descarga e instalación *downstream* con SHA-256 verificadas en Android; el servidor no persiste la telemetría *upstream* y Android carece de `sync_outbox`. |
| **RNF-09** (usabilidad en docentes no técnicos $\ge 95$ %) | **No evaluado con la población objetivo** | Sustituido por recorrido del portal con 2 expertos STEM (`ER-D7`, `C-12`, L2; en curso). |
| **RNF-10** (pertinencia pedagógica $\ge 4,0 / 5,0$ por $\ge 2$ expertos) | **En curso** (1/2 expertos completados) | `E1` registrado (`2026-11-16`); falta sesión `E2` y análisis consolidado (`T-15`, L2). |
| **RNF-14** (privacidad y cifrado en tránsito y reposo) | **Parcial** (desde 2026-11-23, con `ADR-022`; antes, no cumplido) | Minimización y seudónimo `client_id`; la nube no persiste datos del estudiante; en el teléfono, la base y las preferencias están en el almacenamiento interno, que Android cifra en teléfonos lanzados con Android 10+, y la compilación de entrega solo permite HTTPS. El registro de interacciones (`edge_interactivo.csv`, con acierto y `ANDROID_ID`) va al almacenamiento externo solo en la compilación de depuración (2026-11-23). La app declara `minSdk = 29` (Android 10+) desde el 2026-11-23. Falta: el cifrado de la plataforma solo está garantizado en teléfonos lanzados con Android 10, no se verificó TLS 1.3 en el servidor publicado, el apodo es texto libre (la pantalla de ingreso pide no usar el nombre real, sin impedirlo) y no hay cifrado propio de la app (hallazgos). |

La matriz consolidada de los 17 RNF (`T-17`) se incluye en el capítulo 7 del manuscrito (`07_discusion.tex`).
---

## 6. Dictamen

La arquitectura está diseñada, documentada y trazable: cada requisito llega a un componente y a una decisión, y cada
preocupación a un requisito y a un punto de vista. La conformidad con ISO/IEC/IEEE 42010:2011 es **sustancial pero no plena** (falta verificar que cada modelo siga las convenciones de su tipo y que nombre ese tipo), la
implementación cubre la nube y el motor en Python pero solo parte del móvil, RNF-02 no se cumple tal como está escrito y
RNF-14 se cumple en parte (`ADR-022`). El Objetivo Específico 2 se considera **alcanzado en diseño y trazabilidad, con validez normativa
sustancial pero no plena**; las brechas de la §6 de la auditoría y de la §5 de este informe quedan como trabajo pendiente o como
limitaciones declaradas en el manuscrito. La revisión externa (§7) no cambia este dictamen.

## 7. Revisión externa (2026-12-01)

Tres evaluadores externos revisaron la DA v2.1 con cuatro escenarios de riesgo y la lista ISO 42010, sin ver esta
evaluación ([resultados y respuesta del equipo](04_external_architecture_review.md)). Ninguno juzgó que la arquitectura
dejara de responder a un escenario, y 25 de los 28 requisitos coinciden con la auditoría en los tres. De sus siete
riesgos, el equipo corrigió la DA en dos (material del docente en una regeneración completa; identificación de las
correspondencias) y declara estos como limitaciones:

- **Cierre por falta de memoria durante la inferencia local** (RNF-03, RNF-07): un cierre del proceso por el sistema
  operativo no se puede capturar desde la app; lo atenúan el umbral previo de memoria libre y el pico medido de
  Bonsai 2 2B (§5).
- **Cambio de proveedor del modelo** (RNF-05, RNF-13): no asegura la misma calidad ni un costo por camino sostenible;
  un proveedor nuevo se vuelve a evaluar antes de usarse ([ADR-010](../08_adrs/ADR-010-model-catalog-and-provider-adapters.md)).
- **Errores conceptuales en contenido válido** (RNF-11, RNF-15): la validación es sintáctica y curricular; la revisión
  del docente es la única defensa ante ellos.
- **Progreso del estudiante sin subir al servidor** (RF-07, RF-14, RNF-08): brecha del prototipo ya declarada en la
  §3 y en RNF-08 (§5); un evaluador la juzgó bloqueante para un uso real.
