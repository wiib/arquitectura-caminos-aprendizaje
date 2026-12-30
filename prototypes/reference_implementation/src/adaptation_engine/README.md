# Motor de Adaptación de Caminos de Aprendizaje (`src/adaptation_engine`)

Este módulo implementa el **Nivel Edge Móvil (Mobile Edge Tier)** de la arquitectura, conforme al diseño detallado en [01_adaptation_algorithms.md](../../../../docs/05_adaptation_engine/01_adaptation_algorithms.md) y [02_engine_component_design.md](../../../../docs/05_adaptation_engine/02_engine_component_design.md). Su misión es personalizar de forma continua y autónoma la secuencia didáctica del estudiante en el dispositivo móvil sin requerir internet ni llamadas remotas a LLMs.

---

## 1. Arquitectura y Componentes Internos

```mermaid
classDiagram
    direction TB
    class AdaptationCoordinator {
        +process_attempt(request) AdaptationResult
    }

    class AssessmentEvaluator {
        +evaluate(rubric, option_id) EvaluationScore
    }

    class KnowledgeTracingService {
        +calculate_new_mastery(current_m, score, hints) float
    }

    class GraphTraversalService {
        +resolve_next_step(bundle, node_id, mastery, ...) TraversalDecision
    }

    class RemediationManager {
        +push_remediation(student_uuid, rem_id, return_id) bool
        +pop_remediation(student_uuid) str
        +is_max_depth_reached(student_uuid) bool
    }

    class SQLiteAdaptationRepository {
        +record_attempt_and_update_state(...)
        +get_mastery(uuid, concept) float
        +get_pending_outbox_events() list
    }

    class DegradationArbiter {
        +resolve_feedback(template, vars) FeedbackResult
    }

    AdaptationCoordinator --> AssessmentEvaluator : Califica respuestas
    AdaptationCoordinator --> KnowledgeTracingService : Actualiza M_c
    AdaptationCoordinator --> GraphTraversalService : Decide avance/ramificación
    AdaptationCoordinator --> RemediationManager : Gestiona pila D_max=2
    AdaptationCoordinator --> SQLiteAdaptationRepository : Transacción ACID
    AdaptationCoordinator --> DegradationArbiter : Resuelve feedback
```

---

## 2. Núcleo Pedagógico y Algorítmico (Corbett y Anderson, 1994; Pelánek, 2017)

Los valores de α, del factor por pistas y de los umbrales son de diseño y no se calibraron con datos de estudiantes ([especificación](../../../../docs/05_adaptation_engine/01_adaptation_algorithms.md), §1).

### 2.1 Modelo de Knowledge Tracing Liviano
Para cada concepto evaluado $c$, el nivel de dominio $M_c \in [0.0, 1.0]$ se actualiza mediante la fórmula de suavizado adaptativo:

$$M_c^{(t)} = M_c^{(t-1)} + \alpha_{\text{efectivo}} \cdot (S_t - M_c^{(t-1)})$$

Donde $\alpha = 0.35$. Si el estudiante utilizó pistas socráticas (`hints_used > 0`), se aplica un factor de penalización multiplicativo de $0.75$, reduciendo la tasa de aprendizaje efectiva.

### 2.2 Reglas de Transición en el Grafo DAG ($O(1)$)
1. **Aceleración:** Si $M_c \ge 0.95$ y no hubo pistas, busca una arista `ACCELERATION_SHORTCUT` y salta hacia nodos de abstracción avanzada (`ANALYZE`/`EVALUATE`).
2. **Avance Estándar:** Si la respuesta es correcta o $M_c \ge \text{umbral}$ (típicamente $0.70$) ([ADR-023](../../../../docs/08_adrs/ADR-023-regla-de-avance-del-motor-de-adaptacion.md)), transita por la arista `PREREQUISITE` hacia el siguiente nodo curricular. Si el estudiante estaba en un nodo remedial, desapila la pila y lo reconduce al tronco principal.
3. **Inyección de Remediación:** Solo tras una respuesta incorrecta. Si el estudiante falla consecutivamente ($\ge 2$ intentos o el mismo error conceptual se repite $\ge 2$ veces):
   - Si la profundidad de la pila es $< 2$, inyecta un sub-nodo de remediación (descendiendo en la Taxonomía de Bloom a `UNDERSTAND` o `REMEMBER` con analogías visuales cotidianas) y apila el nodo de retorno.
   - Cada nodo desvía al estudiante a su refuerzo una sola vez.
   - Si se alcanzó la profundidad máxima ($D_{\max} = 2$), el nodo ya desvió al estudiante antes o no tiene remediación disponible, desbloquea directamente la visualización guiada del **Ejemplo Resuelto Paso a Paso (`WORKED_EXAMPLE`)**, vacía la pila y continúa por el tronco principal para evitar bucles de desvío indefinidos; sin siguiente nodo estándar, `next_node_id` es `None` y el camino termina.
4. **Nodo sin evaluación:** un nodo sin rúbrica se marca como leído (`AdaptationCoordinator.advance_without_assessment`) y el estudiante sigue por su arista `PREREQUISITE`; desde un refuerzo vuelve al tronco con la pila. No registra intento ni cambia $M_c$ ([ADR-023](../../../../docs/08_adrs/ADR-023-regla-de-avance-del-motor-de-adaptacion.md)).
5. **Reintento Guiado:** Si aún tiene intentos disponibles, permanece en el nodo y activa una pista socrática graduada.

---

## 3. Persistencia Embebida y Patrón Transactional Outbox

El repositorio `SQLiteAdaptationRepository` ejecuta cada acción del estudiante dentro de una transacción atómica local:
1. Registra el intento en `task_attempt`.
2. Actualiza la tabla `concept_mastery`.
3. Registra la frecuencia de errores en `misconception_log`.
4. Encola el evento serializeable en `sync_outbox`.

Cuando el dispositivo recupera la conexión a internet, `SyncEngine` (`sync/sync_engine.py`) ejecuta el ciclo de sincronización: (1) *upstream*, lee los eventos de `sync_outbox`, los transmite a la nube y los purga tras recibir HTTP 200 OK, garantizando **cero pérdida de datos de progreso** ante cortes abruptos; (2) *downstream*, envía el catálogo `installed_bundle` a `POST /api/v1/sync/downstream`, descarga los bundles aprobados pendientes de recibir, verifica su SHA-256 y solo entonces los registra. Sin internet no se contacta ningún servidor (no se asume red local).

---

## 4. Árbitro de Degradación y Guardrails Deterministas

Para responder al requisito de operar en hardware de **2GB a 6GB de RAM**:
- **Dispositivos $\ge 3$ GB RAM:** El `HardwareProfiler` autoriza la inferencia local con `TemplateReformulator`, el cual reformula plantillas docentes en lenguaje motivacional. La salida es filtrada por `DeterministicGuardrailFilter` (12 a 65 palabras, presencia obligatoria de la regla STEM `{rule}` y ausencia de expresiones descalificativas).
- **Dispositivos con 2 GB RAM (o fallos locales):** Se desvía de manera preventiva a la **Plantilla Estática Determinista**. La respuesta se genera en $< 2$ milisegundos sin riesgo de activar el *Low Memory Killer* de Android.

---

### 4.1 Jerarquía Edge → Back → Nube

El `DegradationArbiter` delega en `TierRouter` (ver [04_inference_tier_hierarchy.md](../../../../docs/04_llm_contracts/04_inference_tier_hierarchy.md)): **EDGE** (SLM local si el hardware califica) → **BACK** (backend propio del sistema, solo con internet; se inyecta con `back_feedback_fn` e `is_back_reachable`) → **NUBE** (`cloud_feedback_fn`, solo con internet) → plantilla estática determinista. Sin internet solo intervienen EDGE y la plantilla estática: no existe un servidor en red local. Todo texto generado por cualquier nivel pasa por `DeterministicGuardrailFilter`.

### 4.2 Retroalimentación Determinista vs. Inteligente

`FeedbackService` consulta a `FeedbackDecisionModel` (regresión logística explicable de pesos fijos) para elegir la **categoría** y la **modalidad**: plantilla determinista (sin modelo, `STATIC_TEMPLATE_DETERMINISTIC`) o reformulación inteligente vía el árbitro. Ver [05_feedback_decision_model.md](../../../../docs/04_llm_contracts/05_feedback_decision_model.md). `AdaptationResult` expone `feedback_mode` y `feedback_tier`.

```python
from src.adaptation_engine import AdaptationCoordinator, DegradationArbiter, FeedbackService, FeedbackDecisionModel

arbiter = DegradationArbiter(
    is_online=False,
    back_feedback_fn=lambda tpl, vars, tone: call_school_server(tpl, vars, tone),
    is_back_reachable=lambda: school_server_ping(),
)
coordinator = AdaptationCoordinator(
    arbiter=arbiter,
    feedback_service=FeedbackService(arbiter, FeedbackDecisionModel(intelligent_threshold=0.6)),
)
```

---

## 5. Ejemplo de Integración en Código

```python
from src.adaptation_engine import AdaptationCoordinator

coordinator = AdaptationCoordinator()

result = coordinator.process_attempt(
    student_uuid="stu_uuid_12345",
    session_id="sess_uuid_67890",
    bundle=my_loaded_bundle,
    node_id="node_02_practice",
    artifact_id="art_02_assessment",
    selected_option_id="opt_transp_err",  # Error de transposición de signos
    hints_used=0,
    time_spent_seconds=25
)

print(f"Acierto: {result.is_correct}")
print(f"Nuevo Dominio M_c: {result.updated_mastery}")
print(f"Transición pedagógica: {result.transition_type.value}")
print(f"Siguiente nodo a mostrar: {result.next_node_id}")
print(f"Retroalimentación: {result.feedback_text}")
print(f"Fuente de feedback: {result.feedback_source}")
```
