# Diseño de Componentes del Motor de Adaptación (VP-03: Component Viewpoint)

Este documento detalla la arquitectura modular interna del **Motor de Adaptación de Caminos de Aprendizaje** en el cliente móvil, especificando sus interfaces de desacoplamiento, patrones de diseño aplicados y la integración con la base de datos local y el árbitro de degradación, conforme a los principios de **Attribute-Driven Design (ADD)** y la norma **ISO/IEC 42010**.

---

## 1. Diagrama de Componentes C4 (Nivel 3: Componentes del Motor de Adaptación)

El Motor de Adaptación opera como un subsistema autónomo desacoplado de la interfaz de usuario y de los motores de inferencia:

![Diagrama de Componentes C4 - Motor de Adaptación](../images/c4/05_c4_component_adaptation_engine.svg)

> **Código Fuente C4-PlantUML** ([ver archivo .puml](../../docs/diagrams/c4/05_c4_component_adaptation_engine.puml)):

```plantuml
@startuml 05_c4_component_adaptation_engine
!include <C4/C4_Component>

LAYOUT_WITH_LEGEND()

title Componentes Internos del Motor de Adaptación (C4 - Nivel 3)

Container_Boundary(adaptation_engine, "Motor de Adaptación Local (Mobile Edge)") {
    Component(coord, "AdaptationCoordinator", "Kotlin", "Orquesta la evaluación de tareas, actualización de estado y retroalimentación formativa.")
    Component(evaluator, "IAssessmentEvaluator", "Interface / Kotlin", "Evalúa respuestas contra la rúbrica y extrae errores conceptuales.")
    Component(kt_service, "IKnowledgeTracingService", "Interface / Kotlin", "Calcula la nueva maestría conceptual mediante suavizado adaptativo.")
    Component(traversal, "IGraphTraversalService", "Interface / Kotlin", "Determina el siguiente nodo del DAG pedagógico (avance, remediación o salto).")
    Component(remediation_mgr, "IRemediationManager", "Interface / Kotlin", "Gestiona la pila de nodos de remediación (profundidad máxima <= 2).")
    Component(state_repo, "IAdaptationStateRepository", "Interface / SQLite", "Custodia transaccionalmente intentos, estados y recurrencia de errores.")
    Component(arbiter, "IDegradationArbiter", "Interface / Kotlin", "Aplica máquina de estados para resolver la variante de retroalimentación.")
}

Rel(coord, evaluator, "Delega calificación", "Kotlin Call")
Rel(coord, kt_service, "Calcula nuevo dominio", "Kotlin Call")
Rel(coord, traversal, "Determina ruta pedagógica", "Kotlin Call")
Rel(coord, remediation_mgr, "Administra pila remedial", "Kotlin Call")
Rel(coord, state_repo, "Persiste transaccionalmente", "Kotlin Call")
Rel(coord, arbiter, "Solicita texto de feedback", "Kotlin Call")
@enduml
```

---

## 2. Especificación de Interfaces y Contratos de Componentes

### 2.1 Coordinador de Adaptación (`AdaptationCoordinator`)
Fachada principal que orquesta el ciclo de aprendizaje adaptativo:

```kotlin
interface AdaptationCoordinator {
    /**
     * Procesa la respuesta de un estudiante a una tarea o cuestionario,
     * actualiza el perfil cognitivo, decide la siguiente bifurcación pedagógica
     * y genera la retroalimentación adecuada (vía SLM o plantilla).
     */
    fun processAttempt(request: TaskAttemptRequest): AdaptationResult
    
    /**
     * Obtiene el nodo activo del camino de aprendizaje para el estudiante.
     */
    fun getActiveNode(studentUuid: String, bundleId: String): LearningNode
}

data class TaskAttemptRequest(
    val studentUuid: String,
    val bundleId: String,
    val nodeId: String,
    val artifactId: String,
    val selectedOptionId: String,
    val hintsUsed: Int,
    val timeSpentSeconds: Int
)

data class AdaptationResult(
    val isCorrect: Boolean,
    val updatedMastery: Float,
    val transitionType: TransitionType,
    val nextNodeId: String,
    val feedbackText: String,
    val feedbackSource: String // 'ON_DEVICE_LLAMA_CPP', 'CLOUD_FALLBACK', 'STATIC_TEMPLATE_OFFLINE'
)

enum class TransitionType {
    STANDARD_ADVANCE,
    REMEDIATION_INJECTED,
    ACCELERATION_JUMP,
    RETRY_WITH_HINT,
    UNIT_COMPLETED
}
```

### 2.2 Evaluador de Tareas y Rúbricas (`AssessmentEvaluator`)
Encapsula la lógica de comparación determinista contra la rúbrica pedagógica del artefacto:

```kotlin
interface AssessmentEvaluator {
    fun evaluate(rubric: AssessmentRubric, selectedOptionId: String): EvaluationScore
}

data class EvaluationScore(
    val isCorrect: Boolean,
    val scoreNormalized: Float, // 1.0 para acierto, 0.0 para error
    val pedagogicalExplanation: String,
    val diagnosedMisconception: String?
)
```

### 2.3 Servicio de Rastreo de Conocimiento (`KnowledgeTracingService`)
Implementa el algoritmo matemático de suavizado adaptativo para actualización de maestría:

```kotlin
interface KnowledgeTracingService {
    fun calculateNewMastery(
        currentMastery: Float,
        score: Float,
        hintsUsed: Int,
        alpha: Float = 0.35f,
        hintPenaltyFactor: Float = 0.75f
    ): Float
}
```

### 2.4 Navegador del Grafo (`GraphTraversalService`)
Calcula el recorrido sobre el Grafo Acíclico Dirigido (DAG):

```kotlin
interface GraphTraversalService {
    fun resolveNextNode(
        currentNode: LearningNode,
        mastery: Float,
        misconception: String?,
        attemptsCount: Int,
        remediationDepth: Int
    ): TraversalDecision
}

data class TraversalDecision(
    val targetNodeId: String,
    val transitionType: TransitionType,
    val selectedTemplateId: String
)
```

---

## 3. Diagrama de Secuencia de la Interacción Adaptativa

El siguiente diagrama ilustra la interacción completa desde que el estudiante responde una pregunta hasta que se le presenta la retroalimentación y se actualiza el nodo en pantalla:

```mermaid
sequenceDiagram
    autonumber
    actor Estudiante as Estudiante (UI Móvil)
    participant Coord as AdaptationCoordinator
    participant Eval as AssessmentEvaluator
    participant KT as KnowledgeTracingService
    participant Trav as GraphTraversalService
    participant Stack as RemediationManager
    participant DB as SQLite State Repository
    participant Arbiter as DegradationArbiter

    Estudiante->>Coord: processAttempt(selectedOptionId, hintsUsed, time)
    Coord->>Eval: evaluate(rubric, selectedOptionId)
    Eval-->>Coord: EvaluationScore(isCorrect, misconception, score)

    Coord->>KT: calculateNewMastery(currentMastery, score, hintsUsed)
    KT-->>Coord: updatedMastery

    Coord->>Trav: resolveNextNode(node, updatedMastery, misconception, attempts)
    alt Remediación requerida
        Trav->>Stack: pushRemediation(returnNodeId)
        Stack-->>Trav: StackOk
    end
    Trav-->>Coord: TraversalDecision(nextNodeId, transitionType, templateId)

    Note over Coord,DB: Transacción Atómica en SQLite
    Coord->>DB: saveAttemptAndMastery(attemptData, updatedMastery, nextNodeId)
    DB-->>Coord: Transacción confirmada

    Note over Coord,Arbiter: Resolución de Retroalimentación
    Coord->>Arbiter: resolveFeedback(templateId, misconception, rule)
    Arbiter-->>Coord: FeedbackResult(text, source)

    Coord-->>Estudiante: AdaptationResult(isCorrect, feedbackText, nextNodeId, transitionType)
```

---

## 4. Patrones de Diseño Aplicados y Justificación Arquitectónica

1. **Patrón Fachada (Facade):** `AdaptationCoordinator` simplifica la complejidad interna del motor ante la capa de presentación (UI Jetpack Compose / Android UI), encapsulando la navegación de grafos y el rastreo de conocimiento.
2. **Patrón Estrategia (Strategy):** Las diferentes políticas de actualización de dominio (Knowledge Tracing exponencial vs. bayesiano) y de ramificación se inyectan como implementaciones intercambiables.
3. **Inversión de Dependencias (DIP):** Todos los componentes dependen exclusivamente de interfaces abstractas, lo que permite testear unitariamente el motor de adaptación con mocks sin requerir la base de datos SQLite real ni el runtime de `llama.cpp`.
4. **Principio de Responsabilidad Única (SRP):** El motor de adaptación decide *qué enseñar a continuación* (pedagogía y grafo), delegando completamente al `DegradationArbiter` la decisión técnica de *cómo redactar la retroalimentación* (SLM vs. plantilla).
