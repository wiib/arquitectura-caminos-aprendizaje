# Jerarquía de Ejecución de Modelos y Procesos: Edge → Back → Nube (VP-03 / VP-05)

Este documento especifica la **política de prioridad de ejecución** que rige el uso de modelos de lenguaje y la realización de procesos en el sistema (RF-25, RNF-16, CRN-16). Complementa a [03_graceful_degradation_spec.md](03_graceful_degradation_spec.md) (que modela la degradación en el móvil) y está decidida en [ADR-005](../08_adrs/ADR-005-edge-back-cloud-execution-hierarchy.md).

---

## 1. Definición de los Niveles

| Prioridad | Nivel | Ubicación | Capacidad típica | Costo marginal | Requisito de disponibilidad |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | **EDGE** | Dispositivo móvil del estudiante | SLM local (llama.cpp, Q4_K_M) y plantillas estáticas. Tareas **LIGERAS** (reformulación breve). | Nulo | Hardware ≥ umbrales (RAM ≥ 3 GB, ARM64) |
| **2** | **BACK** | Backend propio del sistema (servidor auto-hospedado, p. ej. Ollama / vLLM / llama.cpp server con API compatible OpenAI), accesible por internet | Modelo abierto de tamaño medio. Tareas **LIGERAS, MEDIAS y PESADAS** con validación y reintentos. | Fijo (infraestructura propia) | `BACK_LLM_BASE_URL` y `BACK_LLM_MODEL` configurados, **internet disponible** y servidor alcanzable |
| **3** | **NUBE** | Proveedores comerciales con adaptador propio (DeepSeek, OpenAI, Gemini) | Modelos de frontera. Última instancia de calidad. El modelo se elige por ID del catálogo (`CLOUD_LLM_MODEL`). | Variable por token (según el descriptor del catálogo) | Internet + credenciales del proveedor elegido |

> **Supuesto de diseño:** «Back» se interpreta como el *backend propio del sistema* (servidor con un modelo auto-hospedado, accesible por internet), distinto de los proveedores comerciales. Si el equipo no dispone de ese servidor, el nivel se declara *no configurado* y la jerarquía opera Edge → Nube sin cambios de código.
>
> **Supuesto de conectividad:** las instituciones educativas no cuentan con una red local con servidores. Sin internet el móvil no alcanza ni BACK ni NUBE; solo dispone de EDGE (si el hardware califica) y de las plantillas estáticas incluidas en los bundles instalados.

---

## 2. Regla de Enrutamiento

> **Siempre se intenta primero el nivel más cercano al usuario y de menor costo que sea elegible, disponible y cuyo resultado supere la validación. Solo si falla, se escala al siguiente.**

```mermaid
flowchart TD
    T([Tarea con complejidad C]) --> E{EDGE<br/>¿política permite C?<br/>¿hardware / disponible?}
    E -- No --> B
    E -- Sí --> ER[Ejecutar en EDGE]
    ER --> EV{¿Supera validación?<br/>guardrails / esquema}
    EV -- Sí --> OK([Resultado + traza])
    EV -- No / falla --> B
    B{BACK<br/>¿configurado, hay internet<br/>y es alcanzable?} -- No --> C
    B -- Sí --> BR[Ejecutar en BACK]
    BR --> BV{¿Supera validación?}
    BV -- Sí --> OK
    BV -- No / falla --> C
    C{NUBE<br/>¿hay internet y credenciales?} -- No --> F
    C -- Sí --> CR[Ejecutar en NUBE]
    CR --> CV{¿Supera validación?}
    CV -- Sí --> OK
    CV -- No / falla --> F
    F{{Fallback final}}
    F -->|Retroalimentación| S([Plantilla estática determinista])
    F -->|Generación docente| X([Error 503 con traza de niveles])
```

### 2.1 Elegibilidad por Complejidad (`TierPolicy`)

| Complejidad | Ejemplos | EDGE | BACK | NUBE |
| :--- | :--- | :---: | :---: | :---: |
| `LIGHT` | Reformulación de una plantilla de retroalimentación | ✅ | ✅ | ✅ |
| `MEDIUM` | Guion y guía de producción de un video | ❌ | ✅ | ✅ |
| `HEAVY` | Camino de aprendizaje (DAG) completo con artefactos | ❌ | ✅ | ✅ |

La política es configurable (`TierPolicy.max_complexity`); por defecto el nivel EDGE queda restringido a `LIGHT` por las limitaciones de RAM y latencia (RNF-01, RNF-03).

---

## 3. Reglas Transversales

1. **Mismos controles en todos los niveles.** La salida de cualquier nivel generativo pasa por el mismo validador: guardrails deterministas (R-GD01…R-GD04) en retroalimentación y JSON Schema + Pydantic con bucle de regeneración en generación. Un resultado rechazado se trata como **fallo del nivel** y fuerza el escalamiento.
2. **Escalamiento por fallo, no por preferencia.** Un nivel superior jamás se invoca si el inferior produjo un resultado válido.
3. **Una sonda defectuosa no rompe la jerarquía.** Si la comprobación de disponibilidad lanza una excepción, el nivel se considera no disponible.
4. **Trazabilidad.** Cada ejecución devuelve una traza ordenada `[(tier, outcome, detail, latency_ms)]` con `outcome ∈ {SUCCEEDED, FAILED, SKIPPED_INELIGIBLE, SKIPPED_UNAVAILABLE}`. En la nube se persiste en `generation_metrics.tier_trace` del borrador; en el móvil se expone en `FeedbackResult.tier_trace` (su persistencia en `task_attempt` queda como extensión pendiente del DDL). Sirve para medir el porcentaje de tareas resueltas por nivel (RNF-16) y los costos (RNF-05).
5. **Sin internet solo hay EDGE.** BACK y NUBE se alcanzan únicamente por internet. En el móvil, la disponibilidad de BACK exige `is_online` **y** `is_back_reachable`. Sin conexión la retroalimentación inteligente se resuelve en EDGE o, si el hardware no califica, con la plantilla estática determinista (`STATIC_TEMPLATE_OFFLINE`), sin bloquear al estudiante.
6. **Privacidad.** Hacia BACK y NUBE solo viajan plantillas parametrizadas y variables pedagógicas; nunca identificadores del estudiante (RNF-14).

---

## 4. Aplicación a los Procesos del Sistema

> **Orden de presentación (enmienda del 2026-11-13 de [ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md), pendiente del compañero y del tutor):** en la retroalimentación inteligente, la plantilla se muestra primero (≤ 200 ms) y el texto de cualquier nivel la reemplaza solo si supera los guardrails y llega dentro de 8 s. El motor de referencia aún no aplica esa ventana al escalamiento.

| Proceso | Complejidad | Orden efectivo | Fallback final |
| :--- | :---: | :--- | :--- |
| Retroalimentación **inteligente** (móvil) con internet | `LIGHT` | EDGE → BACK → NUBE (en la app: EDGE en el teléfono y, si no se acepta y quedan ≥ 1,5 s de la ventana de 8 s, BACK → NUBE en `POST /api/v1/feedback/reformulation`; PLAN-reformulacion-servidor.md) | Plantilla estática determinista (`STATIC_TEMPLATE_OFFLINE` o `STATIC_TEMPLATE_FALLBACK`) |
| Retroalimentación **inteligente** (móvil) sin internet | `LIGHT` | Solo EDGE (BACK y NUBE no disponibles) | Plantilla estática determinista (`STATIC_TEMPLATE_OFFLINE`) |
| Generación de camino de aprendizaje (portal docente) | `HEAVY` | (EDGE omitido por política) BACK → NUBE | HTTP 503 con traza; el docente puede reintentar o subir material manual |
| Regeneración solicitada por el revisor | `HEAVY` | BACK → NUBE | HTTP 503 con traza |
| Guion / guía de producción de video | `MEDIUM` | (EDGE omitido) BACK → NUBE | HTTP 503; el docente puede escribir el guion manualmente |
| Corrección de la resolución a pedido del estudiante (móvil, con internet; [ADR-020](../08_adrs/ADR-020-correccion-de-la-resolucion-por-el-modelo-del-servidor.md), extensión experimental) | `MEDIUM` | (EDGE omitido por política) BACK → NUBE | HTTP 503 con traza; la app conserva la plantilla y la explicación del docente |
| Retroalimentación **determinista** | — | No usa modelos | — |
| Evaluación, Knowledge Tracing, navegación del DAG | — | Siempre local y determinista (RF-17) | — |

---

## 5. Diseño e Implementación

| Elemento | Responsabilidad | Código |
| :--- | :--- | :--- |
| `InferenceTier` | Enumeración `EDGE`, `BACK`, `CLOUD` | `prototypes/reference_implementation/src/shared/models/governance_models.py` |
| `TierRouter`, `TierPolicy`, `TierHandler`, `TierResult` | Enrutador agnóstico del dominio que impone el orden y construye la traza | `prototypes/reference_implementation/src/shared/tiering/tier_router.py` |
| `ModelCatalog`, `ModelDescriptor` | Catálogo (lista blanca) de modelos `proveedor:modelo` con URL, clave, precios y capacidades | `prototypes/reference_implementation/src/cloud_generation_service/llm/model_catalog.py` |
| `OpenAICompatibleClient` | Cliente para proveedores con API compatible OpenAI (DeepSeek, OpenAI y nivel BACK) | `prototypes/reference_implementation/src/cloud_generation_service/llm/openai_compatible_client.py` |
| `GeminiClient` | Cliente del endpoint nativo `generateContent` de Gemini (modo JSON, roles y métricas propias) | `prototypes/reference_implementation/src/cloud_generation_service/llm/gemini_client.py` |
| `build_text_client` | Selección del adaptador según el descriptor del catálogo | `prototypes/reference_implementation/src/cloud_generation_service/llm/client_factory.py` |
| `TieredGenerationService` | Generación de bundles y guías de video bajo BACK → NUBE | `prototypes/reference_implementation/src/cloud_generation_service/llm/tiered_generation.py` |
| `DegradationArbiter` | Retroalimentación móvil EDGE → BACK → NUBE → plantilla | `prototypes/reference_implementation/src/adaptation_engine/degradation/degradation_arbiter.py` |
| `FeedbackReformulationService` | Reformulación de la plantilla que la app pide sola bajo BACK → NUBE (`POST /api/v1/feedback/reformulation`, regla 7 de [ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)) | `prototypes/reference_implementation/src/cloud_generation_service/feedback/reformulation_service.py` |
| `ServerEscalation`, `ServerReformulationClient` | En la app: cuándo escalar (ventana de 8 s) y llamada a la ruta, con revalidación por `ReformulationGuardrails` | `prototypes/edge_feedback_prototype/android/app/src/main/java/ec/edu/ucuenca/tesis/edge/feedback/ServerEscalation.kt`, `.../sync/ServerReformulationClient.kt` |
| `FeedbackCorrectionService` | Corrección de la resolución a pedido del estudiante bajo BACK → NUBE (`POST /api/v1/feedback/correction`, [ADR-020](../08_adrs/ADR-020-correccion-de-la-resolucion-por-el-modelo-del-servidor.md), extensión experimental) | `prototypes/reference_implementation/src/cloud_generation_service/feedback/correction_service.py` |

### 5.1 Configuración (`.env`)

| Variable | Descripción | Valor por defecto |
| :--- | :--- | :--- |
| `CLOUD_LLM_MODEL` | ID del catálogo usado como modelo cloud por defecto (`proveedor:modelo`); vacío = valor por defecto | `openai:gpt-6-luna` si el grupo de OpenAI lo registra; si no, `deepseek:<DEEPSEEK_MODEL>` (ADR-016) |
| `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, `DEEPSEEK_MODEL` | Entrada DeepSeek del catálogo (línea base, siempre registrada) | `deepseek-chat` en `https://api.deepseek.com` |
| `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`, `OPENAI_INPUT_COST_PER_MILLION_USD`, `OPENAI_OUTPUT_COST_PER_MILLION_USD` | Entrada OpenAI; se registra solo con el grupo completo | Ausente |
| `GEMINI_API_KEY`, `GEMINI_BASE_URL`, `GEMINI_MODEL`, `GEMINI_INPUT_COST_PER_MILLION_USD`, `GEMINI_OUTPUT_COST_PER_MILLION_USD` | Entrada Gemini; se registra solo con el grupo completo | Ausente |
| `OPENAI_CACHED_INPUT_COST_PER_MILLION_USD`, `GEMINI_CACHED_INPUT_COST_PER_MILLION_USD` | Opcionales: tarifa de la entrada servida desde caché (`R7` del protocolo de selección); no forman parte del grupo obligatorio | Ausente: la caché se cobra como entrada normal |
| `BACK_LLM_BASE_URL` | URL pública del servidor propio compatible OpenAI (p. ej. `https://llm.<dominio-del-proyecto>/v1`) | `""` (nivel desactivado) |
| `BACK_LLM_MODEL` | Nombre del modelo auto-hospedado | `""` |
| `BACK_LLM_API_KEY` | Clave opcional del servidor propio | `not-needed` |
| `REFORMULATION_TIMEOUT_SECONDS` | Cota de seguridad de cada nivel en la reformulación que pide la app (regla 7 de ADR-017) contra una conexión colgada; no corta la llamada a los 8 s (RN-D10) | `30` |
| `LLM_MAX_TOKENS_FEEDBACK` | Cota de salida de la corrección y de la reformulación; vacía = `LLM_MAX_TOKENS` | `""` |
| `RICH_CONTENT_ENABLED` | Permite que el prompt de materialización solicite visualizaciones (bloques `VISUAL` en `node-v3` y `node-v4`, `rich_content` en `node-v2`) | `true` |
| `SKELETON_PROMPT_VERSION` | Versión del prompt de esqueleto: `skeleton-v2` (regla de nodos de apoyo, hallazgos) o `skeleton-v1` (A/B, selección de modelos y réplica con Luna) | `skeleton-v2` |
| `GENERATION_PROMPT_VERSION` | Versión del prompt de generación en una sola llamada: `bundle-v2` (con el bloque `CONTRATO DE SALIDA`, adenda C del [protocolo de evaluación](../../thesis/EVALUATION_PROTOCOL.md)) o `bundle-v1` (sin él; A/B, réplica y corrida confirmatoria con Luna) | `bundle-v2` |
| `NODE_PROMPT_VERSION` | Versión del prompt de nodo: `node-v5` (valores de los marcadores de las plantillas, ADR-018), `node-v4` (bloques con intervalos sin cota), `node-v3` (bloques; banco de la selección de modelos) o `node-v2` (texto libre) | `node-v5` |

---

## 6. Métricas de Validación

| Métrica | Meta |
| :--- | :--- |
| Orden de invocación verificado por pruebas automatizadas (`prototypes/reference_implementation/tests/unit/test_tier_router.py`) | 100 % de los casos (nunca se invoca un nivel superior si el inferior resolvió) |
| Porcentaje de retroalimentación inteligente resuelta en EDGE+BACK (sin costo por token) | Medido y reportado en la validación experimental |
| Tiempo de conmutación entre niveles ante fallo local | ≤ 200 ms hasta pasar a la plantilla estática (RNF-07) |
