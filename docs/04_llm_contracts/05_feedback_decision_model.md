# Modelo de Decisión de Retroalimentación: Determinista vs. Inteligente (VP-03 / VP-04)

Este documento especifica cómo el motor de adaptación entrega retroalimentación pedagógica mediante dos modalidades (RF-26, RF-27, CRN-17), decidida en [ADR-007](../08_adrs/ADR-007-feedback-decision-model.md).

---

## 1. Dos Modalidades de Retroalimentación

| Modalidad | Mecanismo | Usa modelo generativo | Latencia | Garantía |
| :--- | :--- | :---: | :--- | :--- |
| **Determinista** (`DETERMINISTIC_TEMPLATE`) | Selección de la plantilla validada del artefacto según la categoría pedagógica e interpolación de variables | No | < 5 ms | Texto aprobado por el docente; reproducible bit a bit |
| **Inteligente** (`INTELLIGENT`) | La plantilla seleccionada se **reformula** para el estudiante concreto siguiendo la jerarquía [EDGE → BACK → NUBE](04_inference_tier_hierarchy.md) y los guardrails; si todo falla, se entrega la plantilla estática | Sí (acotado) | EDGE ≤ 1.5 s TTFT | La salida conserva la regla conceptual de la plantilla (R-GD02) |

La modalidad inteligente **nunca** crea contenido libre: siempre parte de una plantilla validada y su salida es filtrada deterministamente (ADR-003).

---

## 2. El Modelo de Decisión (`FeedbackDecisionModel`)

El modelo responde dos preguntas en cada intento del estudiante:

1. **¿Qué categoría pedagógica?** `CORRECT_REINFORCEMENT`, `MISCONCEPTION_REMEDIATION`, `SOCRATIC_HINT` o `GENERAL_ENCOURAGEMENT`.
2. **¿Modalidad determinista o inteligente?** según cuánto valor aporta personalizar.

### 2.1 Selección de Categoría (reglas deterministas, en orden)

1. Si el recorrido del grafo ya recomendó una categoría (p. ej. ánimo al agotar la remediación, $D_{max}=2$), **prevalece**.
2. Respuesta correcta → `CORRECT_REINFORCEMENT`.
3. Error con *misconception* diagnosticada → `MISCONCEPTION_REMEDIATION`.
4. Primer intento erróneo sin pistas → `SOCRATIC_HINT`.
5. Otro caso → `GENERAL_ENCOURAGEMENT`.

### 2.2 Puntaje de Personalización (regresión logística de pesos fijos)

$$p = \sigma\Big(b + w_1\,\mathbb{1}[\text{error}] + w_2\,(1-M_c) + w_3\,\min(3,\text{intentos}-1) + w_4\,\min(3,\text{pistas}) + w_5\,\mathbb{1}[\text{error recurrente}] + w_6\,\mathbb{1}[\text{misconception}] + w_7\,\mathbb{1}[\text{lento}] + w_8\,\mathbb{1}[\text{acierto rápido}]\Big)$$

| Término | Peso por defecto | Interpretación |
| :--- | :---: | :--- |
| $b$ (sesgo) | −1.6 | Por defecto se prefiere la plantilla |
| $w_1$ error | +1.4 | Equivocarse justifica más personalización |
| $w_2$ brecha de maestría $(1-M_c)$ | +1.0 | Menor dominio, más apoyo |
| $w_3$ intentos adicionales | +0.6 c/u (tope 3) | Insistencia sin éxito |
| $w_4$ pistas usadas | +0.3 c/u (tope 3) | Necesidad de andamiaje |
| $w_5$ error recurrente (≥ 2) | +1.2 | El mismo error conceptual se repite |
| $w_6$ misconception diagnosticada | +0.5 | Hay un diagnóstico que explicar |
| $w_7$ respuesta lenta (> 1.5× esperado) | +0.4 | Posible dificultad |
| $w_8$ acierto rápido sin pistas | −1.0 | No requiere personalización |

**Regla de decisión:** `INTELLIGENT` si $p \ge 0.60$ (umbral configurable); en otro caso `DETERMINISTIC_TEMPLATE`.

### 2.3 Propiedades

* **Determinista:** misma entrada, misma salida (verificado en pruebas).
* **Explicable:** cada decisión devuelve el desglose de términos (`rationale`) que se registra para auditoría y para el análisis del evaluador pedagógico (STK-03).
* **Liviano:** O(1), sin dependencias externas ni inferencia; corre en cualquier dispositivo, incluidos los de 2 GB.
* **Recalibrable:** los pesos (`DecisionWeights`) pueden reajustarse fuera de línea con la telemetría sincronizada (p. ej. regresión logística contra la mejora posterior de $M_c$) y distribuirse en el `.bundle`, sin cambiar código.
* **Desactivable:** `intelligent_enabled=False` fuerza el modo determinista (política institucional, ahorro de batería o estudio de control experimental).

---

## 3. Flujo de Ejecución

```mermaid
sequenceDiagram
    participant UI as Pantalla de Actividad
    participant CO as AdaptationCoordinator
    participant FS as FeedbackService
    participant DM as FeedbackDecisionModel
    participant AR as DegradationArbiter
    participant TR as TierRouter

    UI->>CO: respuesta del estudiante
    CO->>CO: evaluar, Knowledge Tracing, siguiente nodo (determinista)
    CO->>FS: provide_feedback(FeedbackContext, plantillas, variables)
    FS->>DM: decide(contexto)
    DM-->>FS: (modo, categoría, p, rationale)
    FS->>FS: elegir plantilla por categoría (o biblioteca por defecto)
    alt Modo DETERMINISTIC_TEMPLATE
        FS-->>CO: plantilla interpolada (STATIC_TEMPLATE_DETERMINISTIC)
    else Modo INTELLIGENT
        FS->>AR: resolve_feedback(plantilla, variables)
        AR->>TR: EDGE → BACK → NUBE (LIGHT)
        TR-->>AR: texto validado por guardrails + traza
        alt Ningún nivel válido
            AR-->>FS: plantilla estática (STATIC_TEMPLATE_OFFLINE)
        end
        AR-->>FS: FeedbackResult(text, source, tier, trace)
        FS-->>CO: resultado
    end
    CO-->>UI: AdaptationResult(feedback_text, feedback_mode, feedback_tier)
```

---

## 4. Valores de `feedback_source` (auditoría en `task_attempt`)

| Valor | Significado |
| :--- | :--- |
| `STATIC_TEMPLATE_DETERMINISTIC` | El modelo de decisión eligió la vía determinista |
| `ON_DEVICE_SLM` | Reformulación inteligente en EDGE |
| `BACK_SERVER` | Reformulación inteligente en el backend propio (solo con internet) |
| `CLOUD_FALLBACK` | Reformulación inteligente en la nube |
| `STATIC_TEMPLATE_OFFLINE` | Se pidió modo inteligente pero ningún nivel superó los guardrails o estuvo disponible |
| `STATIC_TEMPLATE_FALLBACK` | El SLM local generó una salida rechazada por los guardrails |

En la app Edge, `BACK_SERVER` y `CLOUD_FALLBACK` son la reformulación que la app pide sola al servidor cuando la local queda en `STATIC_TEMPLATE_OFFLINE` o `STATIC_TEMPLATE_FALLBACK` (regla 7 de [ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md); PLAN-reformulacion-servidor.md); `edge_interactivo.csv` registra el intento local y `edge_reformulacion_servidor.csv` el escalamiento. Los mismos valores registran la **corrección de la resolución** que el estudiante pide con el botón «Pedir ayuda al modelo» ([ADR-020](../08_adrs/ADR-020-correccion-de-la-resolucion-por-el-modelo-del-servidor.md), extensión experimental), en `edge_ayuda_modelo.csv`; esa vía no pasa por el modelo de decisión.

El `AdaptationResult` expone además `feedback_mode` y `feedback_tier`; el `FeedbackDecision` conserva la puntuación $p$ y su `rationale`. **Pendiente de implementación:** persistir estos campos en `task_attempt` (extensión del DDL) y sincronizarlos con la telemetría.

---

## 5. Biblioteca de Seguridad de Plantillas

Si el artefacto no trae una plantilla para la categoría elegida, se emplea una plantilla por defecto (`DEFAULT_TEMPLATES`) y los marcadores `{variable}` sin valor se sustituyen por un texto neutro; **nunca** se muestra un marcador crudo al estudiante.

En la app Edge (`selectTemplate` en `FeedbackService.kt`, desde el 2026-11-08) el texto neutro queda como último recurso: se elige la primera plantilla con valores para todos sus marcadores, en este orden: la del artefacto para la categoría decidida, la plantilla por defecto de esa categoría y, si ninguna se puede completar, las de `GENERAL_ENCOURAGEMENT`. La categoría registrada es la de la plantilla mostrada. Evita frases como «Recuerda que el paso anterior» cuando el artefacto no trae `{rule}`. `feedback_service.py` conserva la sustitución directa.

---

## 6. Implementación

| Elemento | Código |
| :--- | :--- |
| `FeedbackContext`, `FeedbackDecision`, `FeedbackDecisionModel`, `DecisionWeights` | `prototypes/reference_implementation/src/adaptation_engine/feedback/decision_model.py` |
| `FeedbackService`, `DEFAULT_TEMPLATES` | `prototypes/reference_implementation/src/adaptation_engine/feedback/feedback_service.py` |
| Integración en el ciclo de adaptación | `prototypes/reference_implementation/src/adaptation_engine/coordinator.py` |
| Pruebas | `prototypes/reference_implementation/tests/unit/test_feedback_decision_and_tiers.py` |
