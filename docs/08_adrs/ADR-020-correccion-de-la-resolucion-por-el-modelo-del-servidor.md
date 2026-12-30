# ADR-020: Corrección de la Resolución por el Modelo del Servidor a Pedido del Estudiante

* **Estado:** **Propuesto / Extensión experimental** (reclasificado el 2026-11-22 por `RA-02` fuera de la arquitectura entregada para preservar intactos [ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md) y `RNF-15`; desde el 2026-11-26 (`RN-D7` de PLAN-reformulacion-servidor.md) se describe como extensión experimental del prototipo: el código está en `main` y activo en la app, sin evaluación y fuera de la arquitectura que se defiende).
* **Fecha:** 2026-11-20
* **Interesados:** Estudiante EGB Superior, Docente STEM, Evaluador Pedagógico, Arquitecto de Software, FinOps
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-005](ADR-005-edge-back-cloud-execution-hierarchy.md) (jerarquía EDGE → BACK → NUBE),
  [ADR-017](ADR-017-retroalimentacion-local-plantilla-inmediata.md) (plantilla inmediata y su enmienda del 2026-11-13)
* **Modifica:** nada desde el 2026-11-26. Hasta esa fecha reemplazaba en la app la regla 7 de la enmienda de ADR-017
  (escalamiento automático de la reformulación al servidor); ahora la regla 7 está implementada y esta corrección
  coexiste con ella (ver la enmienda al final de la Decisión). **Alcance (`RA-02`, 2026-11-22):** queda fuera de la arquitectura entregada porque envía texto generado sin revisión humana previa ni verificador determinista a menores de edad, lo que contradiría la invariante de `RNF-15` y `ADR-006` si entrara en la arquitectura vigente. No modifica `LearningPathBundle`, `RF-09`, `RNF-15` ni el alcance del modelo local.
* **Requisito (extensión experimental):** RF-20 (a), RF-25, RF-27, RNF-14, RNF-16
* **Cierra:** nada; registrado en `D-32` del plan de evidencia y en `RA-02` de `PLAN-remediacion-auditoria.md`
* **Detalle:** PLAN-retroalimentacion-servidor.md

---

## Contexto

La propuesta de tesis limita los modelos de la retroalimentación a **reformular** plantillas aprobadas por el docente
(RF-09, RF-27, decisión 1 de ADR-017). El modelo local no corrige la resolución del estudiante: la verificación de
pasos (`T1`, `T1-H`, ADR-013) quedó fuera de la arquitectura porque los modelos de 2B no la resolvieron con la
calidad y la latencia necesarias en los teléfonos objetivo (ADR-017).

La enmienda de ADR-017 (2026-11-13) previó que, con internet, la **reformulación** escalara automáticamente al
servidor. El prototipo Android no lo implementa, y el backend no expone ninguna ruta de retroalimentación: la cadena
EDGE → BACK → NUBE de la retroalimentación solo existe dentro del motor de referencia (`DegradationArbiter`).

El autor pide que, con internet, el estudiante pueda pedir al modelo del servidor lo que el modelo local no hace:
**corregir el error de su resolución**. La app solo registra la opción elegida; el autor pide además un campo para
escribir el desarrollo y, para agilizar las pruebas, un desarrollo de ejemplo tomado del banco de prompts.

## Decisión

1. **Tarea nueva: corrección.** El servidor recibe el ejercicio, la respuesta correcta, la opción elegida, el
   desarrollo que escribió el estudiante (opcional), el error que diagnosticó el docente (`error_summary`) y el
   mensaje del docente ya interpolado, y devuelve una retroalimentación de 20 a 50 palabras (25 a 60 desde la v3 del
   prompt, 2026-11-20) que señala el primer error
   y cómo corregirlo, o refuerza lo que hizo bien si acertó. El mensaje del docente sirve de base pedagógica, no de
   texto a reescribir.
2. **Solo a pedido del estudiante.** Tras responder, la app muestra el botón «Pedir ayuda al modelo». El servidor
   nunca se llama de forma automática. En la app, esto reemplaza la regla 7 de la enmienda de ADR-017; las reglas 6
   (plantilla primero) y la reformulación local se mantienen sin cambios.
3. **Disponibilidad.** El botón se habilita solo con internet (red validada por el sistema operativo), URL del
   servidor configurada y código de clase vinculado. Si falta algo, queda deshabilitado con el motivo en una línea.
4. **Complejidad `MEDIUM`.** Por la política de ADR-005, EDGE no asume la tarea y el enrutador la resuelve en
   BACK → NUBE, con traza por nivel. Si ningún nivel produce un texto válido, el servidor responde 503 y la app lo
   informa; la plantilla y la explicación del docente siguen visibles.
5. **Guardrails propios de la tarea**, iguales en el servidor y en el teléfono: longitud 15–60 palabras (R-GD01;
   15–75 desde la v3 del prompt),
   tono y formato (R-GD03; se permiten cifras y `<`, `>`, `=`), cierre (R-GD04) y no revelar la respuesta correcta en
   los intentos 1 y 2 (R-GD05). Desde el tercer intento el modelo puede dar la respuesta. No se aplican R-GD02 ni
   R-GD02b, que exigen conservar las palabras de la regla y no agregar cifras: una corrección necesita las suyas.
   Un rechazo en BACK escala a NUBE; el teléfono vuelve a validar antes de mostrar.
6. **Acceso con código de clase.** La ruta `POST /api/v1/feedback/correction` responde 403 si el código no
   corresponde a un curso: las llamadas gastan tokens y la app no tiene usuario. El código identifica la clase, no al
   estudiante.
7. **Privacidad.** No viajan el apodo ni el identificador del teléfono. El desarrollo es texto libre que el
   estudiante decide enviar; el campo pide no escribir datos personales.

**Ampliación del 2026-11-20 (autor; `feedback-correction-v3`).** Cuando el estudiante se equivocó, la corrección,
además de señalar el primer error, escribe la regla que debía aplicar en forma general (con letras) o el
procedimiento correcto, y un ejemplo corto con otros números que muestra la regla bien aplicada sin resolver el
ejercicio. El prompt pide 25 a 60 palabras y R-GD01 acepta 15 a 75. Ninguna regla determinista verifica el cálculo del
ejemplo (ver Consecuencias).

**Enmienda (2026-11-26, autor; `RN-D1` y `RN-D7` de
PLAN-reformulacion-servidor.md).** La app
implementa también la regla 7 de la enmienda de ADR-017: con internet, si el modelo local no está listo o su
reformulación no se acepta, pide sola la **reformulación de la plantilla** al servidor
(`POST /api/v1/feedback/reformulation`), con los guardrails del modelo local y la ventana de 8 s. La decisión 2 deja
de reemplazar esa regla: la reformulación automática y esta corrección a pedido coexisten y son tareas distintas. La
corrección sigue fuera de la arquitectura entregada (`RA-02`); el manuscrito la describe como extensión experimental
implementada y no evaluada, no como trabajo futuro.

## Consecuencias

### Positivas
- Con internet, el estudiante puede recibir una corrección específica de su error, que ni la plantilla ni el modelo
  local ofrecen.
- La retroalimentación por el servidor queda expuesta y probada de extremo a extremo, no solo en el motor de
  referencia (RF-20 (a), RF-25).
- El costo por token solo se produce cuando el estudiante lo pide (RNF-05, RNF-16).

### Negativas / Mitigaciones
- **Ninguna regla determinista verifica la corrección matemática del modelo.** Un modelo puede señalar un error
  inexistente o calcular mal. *Mitigación:* el prompt recibe la respuesta correcta y el error diagnosticado por el
  docente; la explicación del docente sigue visible junto al texto del modelo; el texto se rotula «Ayuda del modelo».
  La exactitud no se evalúa en esta tesis. Desde la v3 del prompt el riesgo incluye el ejemplo con otros números.
- **Texto que el docente no revisó.** A diferencia de las plantillas y del material (ADR-006), esta retroalimentación
  llega al estudiante sin revisión humana. *Mitigación:* guardrails de tono y formato, base en el mensaje aprobado,
  uso solo a pedido.
- **Datos personales en el desarrollo.** *Mitigación:* aviso en el campo y tope de 600 caracteres; el servidor no lo
  persiste (la consola del servicio imprime los mensajes enviados al modelo, como en el resto de rutas).
- **Fuera de la propuesta.** *Mitigación:* se declara como extensión del prototipo (`D-32`), sin evidencia ni cambio
  de nivel de ninguna afirmación.

## Alternativas Descartadas

- **Escalamiento automático de la reformulación** (regla 7 de la enmienda de ADR-017) **en lugar de** la corrección:
  gasta tokens sin que el estudiante lo pida y, en un teléfono con modelo local, casi nunca llega a usarse. *(El
  2026-11-26 se implementó como vía propia, junto a esta corrección y no en su lugar; ver la enmienda.)*
- **Corregir solo la opción elegida, sin desarrollo:** más simple, pero el modelo solo repetiría el error que el
  docente ya diagnosticó.
- **Corrección con el modelo local:** descartada en ADR-017 por calidad y latencia en los teléfonos objetivo.
- **Verificador determinista de la corrección:** el verificador de ADR-013 existe solo en Kotlin y cubre pasos
  numéricos del banco; integrarlo con el texto libre de un modelo es trabajo futuro.

## Referencias

- [ADR-005](ADR-005-edge-back-cloud-execution-hierarchy.md) y la [jerarquía de niveles](../04_llm_contracts/04_inference_tier_hierarchy.md), §2.1 y §4.
- [ADR-017](ADR-017-retroalimentacion-local-plantilla-inmediata.md), decisión 1 y enmienda del 2026-11-13.
- [Modelo de decisión de retroalimentación](../04_llm_contracts/05_feedback_decision_model.md), §4.
- [Contrato del SLM en el dispositivo](../04_llm_contracts/02_ondevice_slm_contracts.md), §3 (guardrails).
- Plan de evidencia: `D-32`.
