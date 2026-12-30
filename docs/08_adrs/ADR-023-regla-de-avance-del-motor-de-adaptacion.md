# ADR-023: Regla de Avance del Motor de Adaptación y Salida de la Remediación Agotada

* **Estado:** Aceptado por el autor (2026-12-15; redactado por el asistente a su pedido); pendiente de ratificación del compañero y del tutor
* **Fecha:** 2026-12-15
* **Interesados:** Estudiante EGB Superior (STK-02), Docente STEM, Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010
* **Extiende:** [ADR-001](ADR-001-two-tier-architecture.md); corrige la especificación [01_adaptation_algorithms.md](../05_adaptation_engine/01_adaptation_algorithms.md) §1.1 y §3
* **Requisito:** RF-16 (ramificación dinámica), CRN-10
* **Origen:** observación M4 del informe de revisión del 2026-12-14 (simulación con perfiles sintéticos de estudiante)
* **Plan:** PLAN-simulacion-perfiles-sinteticos.md

---

## Contexto

El motor de referencia en Python (`GraphTraversalService`) decidía el avance solo con el dominio del concepto
$M_c$. El dominio parte de 0 y se actualiza con $\alpha = 0{,}35$, de modo que tres aciertos seguidos dan 0,35, 0,58 y
0,73: un estudiante que acierta siempre necesitaba tres aciertos en el mismo ítem para superar el umbral de 0,70. Como
la remediación se activaba al contar dos intentos sin mirar si el segundo era correcto, en un nodo con rama de
remediación el motor desviaba a remediación a un estudiante que había acertado dos veces.

Una corrida exploratoria en memoria con un camino real de GPT6 Luna (2026-12-15, sin datos guardados) mostró además un
reintento sin fin: un estudiante que falla siempre en un nodo sin rama ni nodo de remediación recibía `RETRY_WITH_HINT`
indefinidamente, porque el ejemplo resuelto solo se desbloqueaba con la pila de remediación en profundidad 2. La
especificación (§3) pide que, agotada la remediación, el estudiante vea el ejemplo resuelto y continúe al siguiente
nodo estándar; el código lo dejaba en el mismo nodo.

La aplicación Android (`AdaptationCore.kt`, `GraphNavigator.decide`) ya avanzaba ante un acierto y solo remediaba tras
un error, de modo que las dos implementaciones del motor tomaban decisiones distintas ante la misma respuesta.

## Decisión

1. **Avance:** el estudiante avanza al siguiente nodo estándar si responde correctamente **o** si $M_c$ alcanza el
   umbral del nodo (0,70 por defecto). Desde un nodo de remediación, vuelve al tronco principal (`POP`).
2. **Remediación:** solo tras una respuesta incorrecta, con dos o más intentos en el nodo o el mismo error conceptual
   dos veces.
3. **Remediación agotada:** si la pila tiene profundidad 2 o el nodo no tiene remediación disponible, el motor
   desbloquea el ejemplo resuelto (`WORKED_EXAMPLE_UNLOCKED`), vacía la pila y continúa al nodo estándar posterior al
   punto del tronco desde el que se desvió. Si ese punto no tiene siguiente nodo estándar, `next_node_id` es `None` y
   el camino termina.
4. **Aceleración:** exige además que el estudiante no haya usado pistas, como ya pedía la especificación.
5. **Sin cambios:** $\alpha = 0{,}35$, factor de 0,75 por pistas, umbral de 0,70, umbral de aceleración de 0,95 y
   $D_{max} = 2$. El dominio se sigue actualizando en cada intento y alimenta la aceleración y el modelo de decisión de
   la retroalimentación (ADR-007).

6. **Nodos sin evaluación (ampliación del 2026-12-20):** un nodo sin artefacto con rúbrica (explicación, analogía o
   ejemplo resuelto) se marca como leído y el estudiante sigue por su arista `PREREQUISITE`; desde un nodo de
   remediación vuelve al tronco con la pila. No se registra intento ni cambia el dominio. Es la transición
   `advanceWithoutAssessment` de Android, que el motor de Python no tenía: sin ella no podía recorrer los caminos
   esqueleto-primero, cuyos nodos de explicación no llevan pregunta.

7. **Un refuerzo por nodo (ampliación del 2026-12-20):** cada nodo desvía al estudiante a su refuerzo una sola vez. Si
   vuelve a fallar después de hacerlo, el motor aplica la salida del punto 3 (ejemplo resuelto y continuación por el
   tronco, o fin del camino). La prueba de humo del conjunto de la simulación
   (`data/results/simulacion_caminos_luna_smoke_2026-12-20/`) mostró un ciclo sin este límite: el último nodo del
   tronco desviaba a un refuerzo de lectura, el refuerzo vaciaba la pila y devolvía al estudiante al mismo nodo, y la
   profundidad 2 nunca se alcanzaba. Se descartaron dos refuerzos por nodo (recorridos más largos para quien falla
   siempre) y dejar que el simulador cortara a los 40 intentos (contradice la garantía de que todo recorrido termina).

## Consecuencias

* Un estudiante que acierta avanza con un intento por nodo; el umbral de dominio deja de ser la única condición de
  avance y pasa a permitir el avance tras un error previo cuando el dominio acumulado del concepto ya es suficiente.
* Todo recorrido termina: ningún estudiante queda reintentando sin fin en un nodo sin remediación.
* El motor en Python y la aplicación Android aplican la misma regla de avance. Siguen distintos en puntos que este ADR
  no cambia: Android lleva un contador de profundidad en lugar de la pila y evalúa la condición de cada arista
  (`trigger`), que el motor en Python no lee (`trigger_condition`); además, ante la remediación agotada, Android
  reintenta con ánimo en lugar de mostrar el ejemplo resuelto.
* Con el dominio inicial en 0, la aceleración (0,95) exige siete aciertos sin pistas en el mismo concepto, así que rara
  vez se activa en caminos de cuatro a seis nodos. Queda registrado como comportamiento esperado, no como defecto.
* `TraversalDecision.next_node_id` y `AdaptationResult.next_node_id` pasan a admitir `None`. Son estructuras internas
  del motor y no forman parte de ningún contrato JSON.
* El anexo G del manuscrito (tabla `tab:anxg_adaptacion`) debe reflejar la nueva regla.

## Alternativas Descartadas

* **Dominio inicial mayor (p. ej., 0,55):** un acierto llevaría a 0,71 y bastaría el umbral, pero añade un parámetro
  sin respaldo empírico, justo lo que la observación M4 cuestiona, y mantiene la diferencia con Android.
* **Solo impedir que un acierto active la remediación:** corrige el desvío, pero el estudiante seguiría respondiendo
  tres veces la misma pregunta para avanzar.
* **Mantener el comportamiento y reportarlo en la simulación:** dejaría documentado un recorrido sin salida y una
  diferencia entre las dos implementaciones del motor.

## Referencias

* [01_adaptation_algorithms.md](../05_adaptation_engine/01_adaptation_algorithms.md), §1.1 y §3.
* `prototypes/reference_implementation/src/adaptation_engine/core/graph_traversal.py`,
  `core/remediation_stack.py` y `coordinator.py`; pruebas en `tests/unit/test_graph_traversal.py`.
* `prototypes/edge_feedback_prototype/android/app/src/main/java/ec/edu/ucuenca/tesis/edge/core/AdaptationCore.kt`.
