# Especificación de Algoritmos del Motor de Adaptación de Caminos de Aprendizaje (VP-03 / VP-05)

El presente documento especifica formalmente los algoritmos pedagógicos de decisión, cálculo de dominio conceptual y reorganización dinámica de rutas de aprendizaje adaptativas, basados en el rastreo del conocimiento de **Corbett y Anderson (1994)** y en el promedio móvil exponencial que describe **Pelánek (2017)**, y adaptados al contexto de Educación General Básica Superior (EGB Superior) estipulado en 01_PROPUESTA.md y 02_OBJETIVOS.md.

---

## 1. Fundamentos Algorítmicos de la Adaptación (Corbett y Anderson, 1994; Pelánek, 2017)

> **Origen de los parámetros (2026-12-21).** Hasta esta fecha, el documento atribuía el algoritmo a Kaplan (2021), un libro sobre la educación superior que no trata modelos del estudiante (hallazgos, §1). $\alpha = 0.35$, el factor de 0,75 por pistas y los umbrales de 0,70 y 0,95 son valores de diseño sin calibrar con datos de estudiantes. La simulación con perfiles sintéticos mostró que, con las reglas de [ADR-023](../08_adrs/ADR-023-regla-de-avance-del-motor-de-adaptacion.md), $\alpha$ y el umbral de avance no cambian el recorrido en los caminos generados y solo influyen en la decisión de personalizar la retroalimentación ([`data/results/simulacion_perfiles_2026-12-21/`](../../data/results/simulacion_perfiles_2026-12-21/README.md)).

La adaptación pedagógica no requiere invocar un modelo de lenguaje en cada paso interactivo del estudiante. Por el contrario, para garantizar **determinismo, fluidez cognitiva (< 10 ms de cómputo) y autonomía offline absoluta**, la lógica de adaptación se implementa mediante un motor de reglas algorítmico ejecutado directamente sobre el Grafo Acíclico Dirigido (DAG) persistido en la base de datos local embebida (SQLite).

### 1.1 Reglas de Transición y Criterios de Decisión

Para un nodo activo $v \in V$ con concepto STEM asociado $c$:
1. **Avance Estándar ($v \to v_{next}$):**
   - Se cumple cuando la respuesta es correcta o cuando el nivel de dominio actualizado $M_c \ge \theta_{pass}$ (umbral estándar por defecto: $\theta_{pass} = 0.70$). El motor habilita el siguiente nodo secuencial del tronco curricular. Desde el 2026-12-15 ([ADR-023](../08_adrs/ADR-023-regla-de-avance-del-motor-de-adaptacion.md)), un acierto basta: con $M_c$ inicial en 0 y $\alpha = 0.35$, exigir solo el umbral obligaba a acertar tres veces el mismo ítem.
2. **Bifurcación de Remediación ($v \to r_v$):**
   - Se activa solo tras una respuesta incorrecta, si $M_c < \theta_{pass}$ tras agotar los intentos del nodo ($\ge 2$), o si se diagnostica un error conceptual recurrente ($\text{recurrence}(m) \ge 2$). El motor suspende temporalmente el avance estándar e inserta en la pila de ejecución un sub-nodo de remediación $r_v \in V_{remediation}$, cuya complejidad cognitiva desciende un nivel en la Taxonomía de Bloom (ej. de `APPLY` a `UNDERSTAND`), presentando analogías cotidianas y explicaciones alternativas.
3. **Aceleración y Salto de Prerrequisitos ($v \to v_{accelerated}$):**
   - Se activa si el estudiante demuestra dominio sobresaliente ($M_c \ge \theta_{accel} = 0.95$), sin haber utilizado pistas socráticas ($\text{hints} = 0$) y en un tiempo de resolución inferior al promedio esperado. El motor permite omitir nodos introductorios redundantes y avanzar directamente a desafíos de nivel `ANALYZE` o `EVALUATE`.
4. **Nodo sin Evaluación (solo lectura):**
   - Un nodo sin artefacto con rúbrica (explicación, analogía, ejemplo resuelto) se marca como leído y el estudiante sigue por su arista `PREREQUISITE`; desde un nodo de remediación vuelve al tronco con la pila. No cambia $M_c$ ni registra intento ([ADR-023](../08_adrs/ADR-023-regla-de-avance-del-motor-de-adaptacion.md), ampliación del 2026-12-20).
5. **Hito de Consolidación (`CHECKPOINT`):**
   - Nodo de evaluación sumativa/formativa integradora al que convergen obligatoriamente todas las ramas (estándar, remediación y aceleración), garantizando que ningún estudiante egrese del módulo sin validar las competencias mínimas del currículo oficial.

---

## 2. Formalización Matemática y Pseudocódigo

```mermaid
flowchart TD
    classDef start fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef eval fill:#fff3e0,stroke:#f57c00,stroke-width:2px;
    classDef action fill:#e8f5e9,stroke:#388e3c,stroke-width:2px;
    classDef rem fill:#ffebee,stroke:#d32f2f,stroke-width:2px;

    IN["Estudiante envía respuesta a tarea/cuestionario"]:::start --> E1["1. Calificar respuesta y extraer misconception_type"]:::eval
    E1 --> E2["2. Actualizar Dominio Conceptual M_c (Knowledge Tracing)"]:::eval
    E2 --> D1{"¿M_c >= 0.95 & hints==0?"}
    
    D1 -->|Sí| ACT_ACC["Aceleración:<br/>Desbloquear atajo a nodo avanzado"]:::action
    D1 -->|No| D2{"¿Respuesta correcta<br/>O M_c >= 0.70?"}
    
    D2 -->|Sí| ACT_STD["Avance Estándar:<br/>Habilitar siguiente nodo curricular"]:::action
    D2 -->|No| D3{"¿Intentos agotados O<br/>misconception recurrente >= 2?"}
    
    D3 -->|Sí| D4{"¿Remediación disponible<br/>y profundidad < 2?"}
    D4 -->|Sí| ACT_REM["Remediación:<br/>Inyectar sub-nodo remedial en pila"]:::rem
    D4 -->|No| ACT_WE["Ejemplo resuelto:<br/>vaciar pila y continuar por el tronco"]:::rem
    D3 -->|No| ACT_RETRY["Reintento Guiado:<br/>Ofrecer pista socrática en nodo actual"]:::eval
```

### 2.1 Algoritmo Principal de Evaluación y Selección de Nodo (`evaluate_and_adapt`)

```python
from typing import Optional, List, Dict
from dataclasses import dataclass

@dataclass
class AdaptationDecision:
    next_node_id: str
    transition_type: str  # 'STANDARD_ADVANCE', 'REMEDIATION_INJECTED', 'ACCELERATION_JUMP', 'RETRY_WITH_HINT'
    updated_mastery: float
    feedback_template_id: str
    diagnosed_misconception: Optional[str]

class AdaptationEngine:
    THETA_PASS: float = 0.70
    THETA_ACCEL: float = 0.95
    ALPHA_LEARNING_RATE: float = 0.35
    HINT_PENALTY: float = 0.75

    def __init__(self, db_session, dag_graph):
        self.db = db_session
        self.graph = dag_graph

    def process_task_attempt(
        self, 
        student_uuid: str, 
        node_id: str, 
        selected_option_id: str,
        hints_used: int,
        time_spent_seconds: int
    ) -> AdaptationDecision:
        node = self.graph.get_node(node_id)
        concept_key = node.concept_key
        artifact = node.get_assessment_artifact()
        
        # 1. Calificación determinista contra rúbrica
        option = artifact.get_option(selected_option_id)
        is_correct = option.is_correct
        score = 1.0 if is_correct else 0.0
        misconception = option.misconception_type if not is_correct else None

        # 2. Actualización de Matriz de Dominio (Knowledge Tracing)
        current_mastery = self.db.get_mastery(student_uuid, concept_key)
        effective_alpha = self.ALPHA_LEARNING_RATE * (self.HINT_PENALTY if hints_used > 0 else 1.0)
        new_mastery = current_mastery + effective_alpha * (score - current_mastery)
        new_mastery = max(0.0, min(1.0, new_mastery))
        
        self.db.save_mastery(student_uuid, concept_key, new_mastery)
        
        # 3. Registro y diagnóstico de misconception
        misconception_count = 0
        if misconception:
            misconception_count = self.db.increment_misconception(student_uuid, concept_key, misconception)

        # 4. Evaluación de condiciones de ramificación
        attempts_count = self.db.get_node_attempts_count(student_uuid, node_id)

        # Caso A: Aceleración
        if new_mastery >= self.THETA_ACCEL and hints_used == 0:
            shortcut_edge = self.graph.find_edge(node_id, edge_type="ACCELERATION_SHORTCUT")
            if shortcut_edge:
                return AdaptationDecision(
                    next_node_id=shortcut_edge.target_node_id,
                    transition_type="ACCELERATION_JUMP",
                    updated_mastery=new_mastery,
                    feedback_template_id="tpl_accel_positive_reinforcement",
                    diagnosed_misconception=None
                )

        # Caso B: Aprobación y Avance Estándar (acierto o dominio suficiente, ADR-023)
        if is_correct or new_mastery >= self.THETA_PASS:
            next_standard_node = self.graph.get_next_standard_node(node_id)
            return AdaptationDecision(
                next_node_id=next_standard_node.node_id,
                transition_type="STANDARD_ADVANCE",
                updated_mastery=new_mastery,
                feedback_template_id="tpl_correct_standard_advance",
                diagnosed_misconception=None
            )

        # Caso C: Remediación Requerida
        if attempts_count >= 2 or misconception_count >= 2:
            remediation_node = self.graph.find_remediation_node(node_id, misconception)
            if remediation_node:
                # Se apila el retorno al tronco una vez completada la remediación
                self.db.push_remediation_stack(student_uuid, return_node_id=node.next_standard_id)
                return AdaptationDecision(
                    next_node_id=remediation_node.node_id,
                    transition_type="REMEDIATION_INJECTED",
                    updated_mastery=new_mastery,
                    feedback_template_id="tpl_remediation_divert",
                    diagnosed_misconception=misconception
                )

        # Caso D: Reintento Guiado en el Nodo Actual
        return AdaptationDecision(
            next_node_id=node_id,
            transition_type="RETRY_WITH_HINT",
            updated_mastery=new_mastery,
            feedback_template_id="tpl_socratic_retry_hint",
            diagnosed_misconception=misconception
        )
```

---

## 3. Manejo de la Pila de Remediación (Remediation Stack Lifecycle)

Para asegurar que las remediaciones no desvíen indefinidamente al estudiante fuera de la planificación curricular:
1. Al inyectarse una remediación, el nodo estándar de reincorporación se almacena en la **Pila de Remediación** del estudiante (`remediation_stack`).
2. La profundidad máxima de la pila es $D_{max} = 2$. Si un estudiante falla repetidamente en un sub-nodo de remediación de nivel 2, el motor no ramifica más; en su lugar, desbloquea la visualización asistida del **Ejemplo Resuelto Paso a Paso (`WORKED_EXAMPLE`)** y solicita al estudiante continuar hacia el siguiente nodo estándar con soporte de plantillas pedagógicas guiadas. Lo mismo ocurre si el nodo no tiene remediación disponible o si ya desvió al estudiante a su refuerzo: cada nodo lo hace una sola vez. El motor vacía la pila y continúa al nodo estándar posterior al punto del tronco desde el que se desvió; si ese punto no tiene siguiente nodo estándar, el camino termina ([ADR-023](../08_adrs/ADR-023-regla-de-avance-del-motor-de-adaptacion.md)).
3. Al superar exitosamente el nodo remedial ($M_c \ge 0.70$), el motor ejecuta `POP` de la pila y reconduce al estudiante al tronco principal en el siguiente concepto curricular.

---

## 4. Análisis de Complejidad y Eficiencia Temporal

- **Complejidad Temporal:** $O(1)$ amortizado para cada evaluación de intento y selección de nodo. Dado que el grafo de un bundle contiene entre 3 y 8 nodos en los caminos generados (y el motor no depende de ese tope), las consultas sobre la estructura indexada en memoria o SQLite se resuelven en $\le 5$ milisegundos en procesadores móviles ARM64.
- **Complejidad Espacial:** $O(1)$ adicional por estudiante, registrando únicamente el estado del nodo activo y una pila de profundidad $\le 2$.
- **Independencia Operativa:** La ejecución es 100% libre de inferencia de modelos de lenguaje externos, satisfaciendo plenamente los requerimientos de respuesta instantánea (**RNF-01**) y autonomía sin conexión (**RNF-06**).
