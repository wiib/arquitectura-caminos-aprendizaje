# ADR-014: Cuerpo del Artefacto como Secuencia de Bloques Tipados

* **Estado:** Aceptado
* **Fecha:** 2026-10-29
* **Interesados:** Estudiante EGB Superior, Docente STEM, Evaluador Pedagógico, Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-004](ADR-004-structured-llm-contracts-and-rag.md), [ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md), [ADR-009](ADR-009-skeleton-first-generation.md), [ADR-011](ADR-011-rich-content-contract.md), [ADR-012](ADR-012-prompt-registry-and-effective-parameters.md)
* **Modifica:** ADR-011, decisión 5 (la edición docente de una especificación visual pasa a ser `TEACHER_EDITED`; ver decisión 8)
* **Detalle:** FINDINGS-block-artifacts.md, PLAN-block-artifacts.md

---

## Contexto

El cuerpo de un artefacto es una sola cadena, `ArtifactPayload.text_content`. El prompt `node-v2` pide
«contenido pedagógico completo» sin estructura interna, de modo que dentro de un mismo tipo de artefacto el
orden de enunciado, explicación, pasos y resultado lo decide el modelo. La única visualización
(`rich_content`, ADR-011) se muestra siempre *después* del texto y nunca entre dos párrafos.

El texto libre también limita las comprobaciones deterministas. En la corrida de control de `V-07` sobre 23
caminos regenerados, la comprobación de la clave de evaluación (`K1`) decidió 7 de 91 evaluaciones y la del
resultado de un ejemplo resuelto (`K2`) decidió 0 de 40, porque un texto contenía varios ejemplos, un error de
contraste o dos incógnitas; la primera versión de `E3` y `K2` dio 21 falsas alarmas al leer signos en prosa
(`thesis/QUALITY_CHECKLIST.md` §8).

El autor decidió el 2026-10-28 que el cuerpo sea una secuencia de bloques a nivel de esquema (texto → visual →
texto → pregunta), con más clases de visualización. `OE1` aún no está congelado, así que cambiar el prompt
ahora no introduce una desviación en el protocolo de selección de modelos.

`LearningPathBundle` es un contrato congelado (AGENTS.md, invariante 1). Fuera de las pruebas, 36 archivos
mencionan `text_content`: validador, continuidad, regeneración, auditoría de cambios, portal, Android y scripts de
evaluación (FINDINGS §2.3).

## Decisión

1. **Campo aditivo.** `content_payload.blocks` es una lista ordenada y opcional en el esquema del bundle, como
   lo fue `rich_content`. Las materializaciones nuevas siempre escriben bloques: el prompt de nodo y el
   validador lo exigen, no el esquema. Los bundles antiguos, los datos del A/B y la ruta de un solo paso
   siguen siendo válidos sin migración.

   *Nota de implementación (2026-11-28):* hasta esa fecha el validador de nodos revisaba los bloques solo si
   venían, así que un artefacto sin bloques pasaba. Desde entonces los exige con los prompts `node-v3` a
   `node-v5` (`require_blocks`); con `node-v1` y `node-v2`, que piden texto libre, y al empaquetar borradores
   previos, no. Ninguna corrida registrada con esos prompts produjo un artefacto sin bloques, así que la
   corrección no cambia resultados medidos.

2. **`text_content` derivado.** Cuando hay bloques, el servidor construye `text_content` a partir de ellos con
   una función pura y determinista, y descarta lo que el modelo haya escrito en ese campo. La regla de
   derivación: cada `TEXT` aporta su texto; cada `STEPS`, una línea por paso (`etiqueta: texto`) y el
   resultado final; cada `VISUAL`, su descripción larga; cada `QUESTION`, su enunciado; un `MEDIA` no aporta
   nada, porque el texto debe sostenerse sin la imagen. Los bloques se separan con una línea en blanco. Del
   mismo modo, el servidor copia la rúbrica del bloque `QUESTION` a `assessment_rubric`. Así, todos los
   lectores actuales de esos dos campos siguen funcionando sin cambios. `hints` y `static_templates` siguen en
   el payload: no son contenido que se lea en secuencia.

3. **Cinco clases de bloque, sin anidamiento.** Cada bloque tiene `block_id` y `kind`:

   | `kind` | Campos | Uso |
   | :--- | :--- | :--- |
   | `TEXT` | `role` ∈ {`INTRO`, `CONTEXT`, `DEFINITION`, `EXPLANATION`, `PROBLEM`, `COMMON_MISTAKE`, `SUMMARY`}, `text` | Prosa con saltos de párrafo; la notación matemática sigue siendo texto plano en esta versión |
   | `STEPS` | `steps[]` {`label`, `text`, `expression?`}, `final_answer?` | Ejemplos resueltos y procedimientos; la etiqueta nombra la submeta de cada paso |
   | `VISUAL` | `spec`: unión discriminada por `kind` (decisión 6) | Visualización declarativa; la accesibilidad va en la especificación, como en ADR-011 |
   | `MEDIA` | `media_kind` ∈ {`IMAGE`, `VIDEO`}, `request`, `accessibility`, `asset?` | Espacio para una imagen o video; el modelo describe y el docente lo llena ([ADR-015](ADR-015-teacher-triggered-media.md)) |
   | `QUESTION` | `rubric`: `AssessmentRubric` | La pregunta de la evaluación dentro de la secuencia |

   Los objetos rechazan propiedades adicionales. `block_id` lo asigna el servidor; el modelo no lo propone
   (invariante 2). En la regeneración y la edición manual el servidor conserva un `block_id` que ya existía en
   ese artefacto y numera los demás (`B-O6`, aprobada el 2026-10-30; ver `PLAN-block-artifacts.md`, fase 3b). Los límites numéricos (número de bloques, longitudes) se fijan en el plan después de medir
   tokens en la corrida `R5`.

4. **Orden por tipo de artefacto en el validador.** JSON Schema dice qué es un bloque; el validador de nodos
   dice qué secuencias admite cada `ArtifactType`. Reglas de la versión 1:

   | Tipo | Secuencia admitida |
   | :--- | :--- |
   | `THEORETICAL_EXPLANATION` | `INTRO`? → (`DEFINITION` \| `EXPLANATION` \| `VISUAL` \| `MEDIA`)+ → `SUMMARY`?; al menos un `DEFINITION` o `EXPLANATION`; sin `QUESTION` |
   | `CONTEXTUAL_ANALOGY` | `CONTEXT` → (`VISUAL` \| `MEDIA`)? → `EXPLANATION` |
   | `WORKED_EXAMPLE` | `PROBLEM` → `VISUAL`? → `STEPS` con `final_answer` → `COMMON_MISTAKE`? → `SUMMARY`? |
   | `PRACTICE_EXERCISE` | `PROBLEM` → `VISUAL`? → `QUESTION` |
   | `FORMATIVE_ASSESSMENT` | (`TEXT` \| `VISUAL`)* → `QUESTION` |
   | `VIDEO_LESSON` | `TEXT` → `MEDIA{VIDEO}`; sin `VISUAL` (ADR-011, decisión 7) |

   Una violación entra al bucle de reparación existente con un mensaje que nombra el bloque y la regla. El
   servidor no reordena ni completa la secuencia del modelo. Las reglas exactas viven en el validador con
   pruebas; cambiarlas es una nueva versión del prompt y del validador (ADR-012), no un ADR nuevo.

5. **Una sola pregunta, al final.** `PRACTICE_EXERCISE` y `FORMATIVE_ASSESSMENT` llevan exactamente un
   `QUESTION`, como último bloque; los demás tipos no llevan ninguno. Se conserva la semántica de una rúbrica
   por artefacto que usan la app (RF-11) y las comprobaciones `E1`–`E5`. Varias preguntas por artefacto quedan
   para una versión posterior.

6. **Visualizaciones declarativas y parametrizadas.** `VISUAL.spec` es una unión de especificaciones, cada una
   con su `kind`, su `spec_version` y comprobaciones numéricas en el servidor:

   | `kind` | Especificación | Comprobación del servidor |
   | :--- | :--- | :--- |
   | `CARTESIAN_PLOT` | La de ADR-011, sin cambios | Rangos ordenados y finitos |
   | `NUMBER_LINE` | Rango, paso, puntos, intervalos (abiertos o cerrados) y saltos | Valores dentro del rango; extremos ordenados; número de marcas acotado |
   | `SIMULATION` | `template` de una lista cerrada (`NEWTON_SECOND_LAW`, `DENSITY_FLOAT_SINK`), parámetros y cuáles mueve el estudiante | Parámetros dentro del rango físico de cada plantilla |
   | `BLOCK_DIAGRAM` | Nodos {`key`, `label`, `shape`}, aristas {`from`, `to`, `label?`}, `layout` ∈ {`CHAIN`, `CYCLE`, `BRANCH`} | Aristas resueltas; número de nodos acotado; `CHAIN` acíclico, `CYCLE` con un solo ciclo |
   | `FUNCTION_PLOT` | Rangos y 1–3 series de una familia cerrada (`LINEAR`, `QUADRATIC`, …) con coeficientes nombrados | Coeficientes finitos; puntos marcados sobre su serie |
   | `GEOMETRY` | Construcción: puntos con coordenadas; segmentos, polígonos, círculos y ángulos que los referencian | Referencias resueltas; cada medida rotulada coincide con las coordenadas dentro de una tolerancia |

   *Nota de implementación (Fase 5):* las flechas e intervalos se llaman `source`/`target` y `start`/`end` en el
   contrato, porque `from` es palabra reservada en Python; el resto de la tabla se cumple tal cual.

   Las ecuaciones de una simulación viven en nuestro renderizador; el modelo elige la plantilla y llena los
   parámetros. Las claves internas de una especificación (`key`) son etiquetas locales, no identidad del
   sistema. `NUMBER_LINE`, `SIMULATION` y `BLOCK_DIAGRAM` se implementan antes de congelar `OE1`, porque el
   corpus actual tiene objetivos que los usan. `FUNCTION_PLOT` no lineal y `GEOMETRY` se implementan después:
   ningún objetivo actual los ejercita, y añadir objetivos cambiaría la muestra de
   `MODEL_SELECTION_PROTOCOL.md` (decisión del equipo). El prompt ofrece una clase solo cuando el portal y la
   app la dibujan.

7. **Clientes.** El portal y la app dibujan los bloques en orden. Un cliente que encuentra una clase de bloque
   o de visualización que no conoce muestra un aviso en su lugar y sigue con el siguiente bloque. Un cliente
   que no conoce `blocks` muestra `text_content`, como hoy.

8. **Gobernanza sin estados nuevos.** Los bloques son contenido generado: nacen en un borrador
   `PENDING_REVIEW` y siguen la máquina de estados existente. El docente edita los bloques (texto, pasos,
   orden, parámetros de una especificación) por la edición manual del borrador, que revalida y marca el
   artefacto `TEACHER_EDITED`. Esto modifica la decisión 5 de ADR-011: editar una especificación es una
   edición docente. Los valores que el docente o el estudiante mueven en la vista previa siguen sin guardarse.
   La auditoría de cambios compara bloque por bloque usando `block_id`.
   El docente también puede regenerar bloques elegidos de un artefacto (`target_block_ids`, aprobado el
   2026-10-30): el servidor reemplaza solo esos bloques y conserva el resto. La protección de los bloques editados
   frente a regeneraciones más amplias queda diferida: `TEACHER_EDITED` conserva su significado.

9. **Texto para lectura en voz alta.** El servidor deriva al empaquetar un texto para voz (`speech_text`),
   opcional y aditivo, a partir de los bloques aprobados, con la notación escrita como palabras según las
   reglas versionadas del módulo `src/shared/verbalization.py` (CLI: `scripts/verbalize_notation.py`). Como
   `text_content`, es derivado y nunca lo escribe
   el modelo. Qué motor lo lee lo decide [`AUDIO_SYNTHESIS_PROTOCOL.md`](../../thesis/AUDIO_SYNTHESIS_PROTOCOL.md);
   este ADR solo asegura que el campo cabe en el contrato sin modificar un campo congelado (`AU-D13`).

10. **Ruta de un solo paso y banco.** `POST /api/v1/curriculum/generate-learning-path` conserva su prompt de
    solo texto (invariante 8). La materialización por nodo usa un prompt nuevo en el registro (ADR-012). En el
    banco de `OE1`, cada proveedor sigue con su modo JSON nativo y la misma validación del servidor; no se
    activa ningún modo de esquema estricto, porque los tres finalistas aplican subconjuntos distintos de JSON
    Schema. En la especificación de cada bloque, los campos explicativos van antes que las conclusiones
    (`steps` antes de `final_answer`).

11. **`rich_content` pasa a legado.** Se sigue leyendo en bundles antiguos, pero no se escribe. Un `VISUAL`
    con `CARTESIAN_PLOT` lo reemplaza. El validador rechaza un artefacto que trae `blocks` y `rich_content` a
    la vez.

## Consecuencias

### Positivas

- **Estructura predecible:** cada tipo de artefacto tiene la misma forma, y el portal y la app ubican el
  enunciado, los pasos y la pregunta sin interpretar prosa.
- **Comprobaciones con campos:** `K2` lee `STEPS.final_answer` y `E1`–`E5` leen el `QUESTION`, en lugar de
  buscar el último número del texto.
- **Visual junto al texto que lo explica**, como recomiendan los estudios de señalización texto-imagen; los
  pasos llevan etiqueta de submeta (FINDINGS §3.4). Estas referencias justifican el diseño, no miden el
  contenido generado.
- **Compatibilidad:** no se elimina ni se vuelve obligatorio ningún campo; `text_content` y
  `assessment_rubric` siguen presentes en todo bundle.
- **Seguridad:** todas las clases nuevas son especificaciones declarativas que dibuja un componente confiable
  (RNF-17).

### Negativas / Mitigaciones

- **Menor validez al primer intento:** más claves y uniones dan al modelo más formas de equivocarse.
  *Mitigación:* bucle de reparación existente, piloto con los 12 objetivos antes de congelar `OE1` y medición
  en `RQ1.1`. La validez al primer intento no se compara entre versiones del prompt.
- **Rigidez:** el modelo puede llenar roles solo para cumplir el orden (un `COMMON_MISTAKE` vacío). *Mitigación:*
  la mayoría de los roles son opcionales y la lista de verificación juzga el contenido, no el orden.
- **Dos renderizadores por clase** (React y Compose). *Mitigación:* las clases sin objetivo en el corpus van al
  final, y las pruebas fijan el mismo mapeo en ambos clientes.
- **Dos fuentes posibles del texto.** *Mitigación:* el servidor siempre sobrescribe `text_content` desde los
  bloques, y la función de derivación tiene pruebas unitarias propias.
- **`V-07` se reconstruye:** las comprobaciones automáticas y el conjunto de calibración se rehacen sobre el
  formato nuevo (fila de desviación en `thesis/PLAN-validity.md`).

## Alternativas Descartadas

- **Reemplazar `text_content` por `blocks`:** rompe el contrato congelado, toca a todos los lectores y obliga a
  migrar los datos del A/B.
- **Convención Markdown dentro de `text_content`:** no es validable por esquema y repite el problema de leer
  prosa.
- **Muchas clases al estilo Notion** (encabezado, cita, aviso, …): vocabulario de diagramación, no pedagógico,
  y reglas de orden más largas.
- **Esquema del bundle v2 con despacho por versión:** dos validadores y enrutamiento por versión sin una
  ventaja que la opción aditiva no tenga.
- **Esquema estricto por proveedor:** tres dialectos de esquema y restricciones distintas para cada modelo, lo
  que rompe la regla de equidad del protocolo.
- **Dos pasos (texto libre y luego conversión):** duplica las llamadas por nodo y añade un segundo modelo al
  pipeline (RNF-02, RNF-05).
- **Reordenar o completar en el servidor la secuencia del modelo:** oculta errores del modelo y altera
  contenido que el docente no revisó como tal.

## Referencias

- FINDINGS-block-artifacts.md
- PLAN-block-artifacts.md
- [01_learning_path_graph_spec.md](../03_data_model/01_learning_path_graph_spec.md)
- [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md)
- [01_cloud_generation_contracts.md](../04_llm_contracts/01_cloud_generation_contracts.md)
- [ADR-011](ADR-011-rich-content-contract.md), [ADR-015](ADR-015-teacher-triggered-media.md)
- [`MODEL_SELECTION_PROTOCOL.md`](../../thesis/MODEL_SELECTION_PROTOCOL.md), [`AUDIO_SYNTHESIS_PROTOCOL.md`](../../thesis/AUDIO_SYNTHESIS_PROTOCOL.md)
