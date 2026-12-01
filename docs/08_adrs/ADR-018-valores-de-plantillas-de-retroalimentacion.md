# ADR-018: Valores de los Marcadores de las Plantillas de Retroalimentación en el Contrato

* **Estado:** Aceptado por el autor (2026-11-07); pendiente de ratificación del tutor
* **Fecha:** 2026-11-07
* **Interesados:** Estudiante EGB Superior, Docente STEM, Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-003](ADR-003-ondevice-inference-runtime.md), [ADR-007](ADR-007-feedback-decision-model.md), [ADR-012](ADR-012-prompt-registry-and-effective-parameters.md), [ADR-017](ADR-017-retroalimentacion-local-plantilla-inmediata.md)
* **Modifica:** el contrato del artefacto (`ArtifactPayload`, `AssessmentOption`) y el prompt de nodo (`node-v5`)
* **Requisito:** RF-09, RF-10, RF-26 (retroalimentación determinista con plantillas)
* **Detalle:** PLAN-feedback-variables.md

---

## Contexto

Cada artefacto lleva plantillas de retroalimentación con marcadores (`{rule}`, `{guiding_question}`, `{concept}`,
`{student_error}`) que la app del estudiante completa sin conexión (RF-26) y que el modelo local reformula (RF-09,
ADR-017). El contrato solo transportaba el texto de la plantilla y los nombres de sus variables, nunca sus valores.

En las salidas reales del servidor guardadas en `data/results/` (sin la carpeta privada), 2247 plantillas usan
`{concept}` en 1290 casos, `{guiding_question}` en 1073, `{rule}` en 1043 y `{student_error}` en 747; solo 16 no
tienen marcadores. Ninguno de los 1713 payloads con rúbrica trae valores y ninguna de las 4961 opciones trae una
descripción del error. La app Android lee `content_payload.feedback_variables` y `options[].error_summary`, campos
que solo existen en los recursos escritos a mano para el prototipo (`ejercicios_prueba.json`). Con un camino real, la
app sustituye cada marcador por su respaldo («el paso anterior») y muestra frases como «Recuerda que el paso
anterior». La prueba de la reformulación (`T2`) se hizo, por eso, solo con plantillas del prototipo, redactadas sin
revisión docente.

## Decisión

1. **Campos opcionales en el contrato.** `ArtifactPayload.feedback_variables` (objeto `FeedbackVariables` con `rule`,
   `guiding_question` y `concept`, sin otras claves) y `AssessmentOption.error_summary` (solo en distractores), con los
   mismos nombres que ya lee la app. Se agregan al modelo Pydantic y al JSON Schema juntos. Son opcionales, así que
   los caminos ya empaquetados siguen siendo válidos.
2. **El modelo de la nube los escribe.** El prompt de nodo pasa a `node-v5`: pide `error_summary` en cada distractor y
   el valor de cada marcador usado, redactado para encajar en la frase de la plantilla (minúscula, sin punto final y
   sin revelar la respuesta). `node-v4` y anteriores se conservan seleccionables (`NODE_PROMPT_VERSION`).
3. **El validador los exige con `node-v5`.** Cada marcador usado tiene su valor; `{student_error}` exige
   `error_summary` en todos los distractores; los valores no contienen marcadores; la opción correcta no lleva
   `error_summary`. Con versiones anteriores la regla queda apagada, y también al empaquetar borradores previos.
4. **El docente los revisa.** Los valores son contenido generado por IA como el resto del artefacto: pasan por la
   revisión obligatoria (RNF-15) antes de empaquetar. Mostrarlos en el portal docente es una fase del plan.

## Consecuencias

### Positivas
- Las plantillas de un camino real se pueden completar en el teléfono, y la tarea `T2` puede medirse con plantillas
  del servidor.
- No cambia la app Android: lee los nombres que ya usaba.
- El contrato sigue siendo compatible hacia atrás.

### Negativas / Mitigaciones
- **Más salida por nodo y una regla más que puede fallar en primera pasada.** Mitigación: valores cortos y el bucle
  de reparación existente; el efecto en la validez de primera pasada se mide en un humo antes de usar `node-v5` como
  evidencia.
- **La evidencia ya registrada usó otras versiones del prompt** (`node-v1` en el A/B, `node-v3` en la selección de
  modelos, `node-v4` en `E-23`). Mitigación: las versiones anteriores quedan seleccionables byte a byte y el registro
  de prompts guarda sus huellas; `node-v5` no reinterpreta esos resultados.
- **El flujo one-shot y la regeneración acotada no piden los valores todavía.** Mitigación: siguen funcionando, pero
  sus artefactos dejan los marcadores sin valor hasta extender esos prompts (plan, fase 3).
- **Los valores también son texto generado.** Mitigación: revisión docente y la prueba de reformulación en el
  teléfono con plantillas del servidor.

## Alternativas Descartadas

- **Derivar los valores en el teléfono** (`{concept}` del título del nodo, `{student_error}` de la explicación
  pedagógica): `{rule}` y `{guiding_question}` no tienen fuente, y la explicación pedagógica es una oración completa
  que no encaja en la frase de la plantilla.
- **Plantillas sin marcadores, escritas por opción:** no exige campos nuevos, pero deja sin uso el campo `variables`
  del contrato, multiplica las plantillas y no recupera las 2247 ya generadas.
- **Hacer obligatorios los campos:** invalidaría todos los caminos ya empaquetados.

## Referencias

- [Contrato del SLM en el dispositivo](../04_llm_contracts/02_ondevice_slm_contracts.md) y [modelo de datos](../03_data_model/01_learning_path_graph_spec.md).
- [Registro de prompts](../04_llm_contracts/07_prompt_registry.md) (`node-v5`).
- `PLAN-t2-reformulacion.md` del prototipo Edge (rama `feature/t2-reformulacion`, prueba de `T2`).
