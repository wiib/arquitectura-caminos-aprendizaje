# Asimetría del contrato de salida en la comparación de flujos (2026-12-04)

- **Fecha:** 2026-12-04.
- **Pregunta:** en la comparación esqueleto-primero frente a *one-shot*, ¿recibió el brazo *one-shot* el esquema o un
  contrato equivalente de la respuesta esperada?
- **Origen:** revisión del equipo con el compañero y el tutor (2026-12-04). Decisión `D-34` del
  plan de evidencia y adenda C del
  [protocolo de evaluación](../../../thesis/EVALUATION_PROTOCOL.md) (§13).
- **Método:** lectura del código en los commits de cada corrida, reconstrucción de los *prompts* enviados y conteo de
  los errores de primer intento registrados por el arnés. Sin llamadas a modelos. Los datos de las corridas no se
  modifican; este directorio solo agrega la nota y el conteo.

## 1. Qué recibió cada brazo

| Brazo | *Prompt* | Información del contrato |
| :--- | :--- | :--- |
| Esqueleto-primero | `skeleton-v1` + `node-v1` | Bloques `CONTRATO DE SALIDA` con los valores enumerados de `node_type`, `edge_type`, `artifact_type`, `bloom_level` y `feedback_category`, y los campos `concept_key` y `text_content`. |
| *One-shot* | `bundle-v1` | Solo la frase «conforme al esquema LearningPathBundle» y un ejemplo de matemáticas con dos nodos (`STANDARD`, una arista `PREREQUISITE` y dos categorías de retroalimentación). |

En los dos brazos, el cliente pide al proveedor el modo JSON (`response_format={"type": "json_object"}` en el cliente
compatible con OpenAI), que garantiza la sintaxis y no el esquema. Ningún brazo recibió el JSON Schema ni usó un modo
estricto de esquema del proveedor. El mensaje de reparación tampoco envía el esquema: devuelve como máximo los cinco
primeros errores de validación.

**Comprobación de los *prompts* enviados.** Las corridas no guardan el texto de los *prompts*, pero sí su SHA-256
(`baseline.prompt.sha256`, serialización `json.dumps(messages, ensure_ascii=False)`). Se reconstruyeron con el código
del commit de cada corrida (`git archive` a un directorio temporal y `build_generation_messages` con la configuración y
los fragmentos de cada `results.json`):

| Corrida | Commit | *Prompts* con el mismo SHA-256 | ¿Contienen `"properties"` o `$schema`? |
| :--- | :--- | ---: | :--- |
| Piloto `skeleton_first_manual_2026-10-20` (3 corridas) | `3842b3e` | 3/3 | No |
| A/B `ab_2026-10-22` y sus dos reintentos | `cec8273` | 46/46 | No |

En las corridas de Matemática, `results.json` guarda `content_text` de cada fragmento truncado a 500 caracteres; la
reconstrucción usa el texto completo de la semilla curricular del mismo commit. Con el texto truncado, en el
directorio principal del A/B coinciden solo 17 de 33 *prompts*, todos de Ciencias Naturales.

## 2. Errores de primer intento del brazo *one-shot*

[`contract_field_failures.json`](contract_field_failures.json), generado con
`scripts/analyze_contract_parity.py` (ver su docstring). «Solo campos del contrato» significa que todos los errores
registrados del primer intento son valores fuera de los enumerados de `node_type`, `edge_type`, `artifact_type` o
`feedback_category`, o la falta de `concept_key` o `text_content`: lo que los contratos del otro brazo enumeraban.

| Corrida | Registros *one-shot* con métricas | Primera pasada | Primer intento fallido | Solo campos del contrato | De ellos, con la lista de errores truncada |
| :--- | ---: | ---: | ---: | ---: | ---: |
| A/B con `deepseek-flash` (`ab_2026-10-22`, `E-13`) | 33 | 9 | 24 | 20 | 2 |
| Réplica con GPT6 Luna (`ab_luna_2026-11-12_corrida2`, `E-24`) | 36 | 0 | 36 | 30 | 7 |
| Confirmatoria con GPT6 Luna (`ab_luna_confirmatoria_2026-11-24`, `E-26`) | 35 | 1 | 34 | 28 | 9 |

- El arnés guarda como máximo 10 errores por intento. Un intento con la lista llena puede tener otros errores no
  registrados, así que el conteo es una cota superior: sin esos intentos, quedan 18 de 24, 23 de 36 y 19 de 34.
- En el A/B, el directorio incluye registros de pares que luego no entraron en la selección pareada (34 pares, 7/34
  de primera pasada con la definición corregida), así que sus conteos no reproducen las cifras de `E-13`. En la
  réplica y en la confirmatoria, las cifras de primera pasada coinciden con las publicadas (0/36 y 1/36; un brazo de la
  confirmatoria terminó con salida inválida y no tiene métricas).
- Los errores más frecuentes del primer intento en las corridas con GPT6 Luna son `node_type`, `feedback_category` y
  `edge_type` fuera de los enumerados (por ejemplo, `feedback_category = CONCEPTUAL_CLARIFICATION`).

**Por tipo de error** (métrica diagnóstica de la adenda C: valores fuera de los enumerados frente a cualquier otro
error de esquema o de Pydantic, campos obligatorios incluidos):

| Corrida | Errores de enumerados | Otros errores | Primeros intentos fallidos con algún error de enumerados | Solo con errores de enumerados |
| :--- | ---: | ---: | ---: | ---: |
| A/B (`E-13`) | 125 | 12 | 24 de 24 | 19 |
| Réplica (`E-24`) | 203 | 46 | 36 de 36 | 18 |
| Confirmatoria (`E-26`) | 207 | 29 | 34 de 34 | 19 |

## 3. Lectura

Los dos brazos no recibieron la misma información del contrato, y la mayoría de los fallos de primera pasada del
*one-shot* ocurrieron justo en los campos que el otro brazo tenía enumerados. La diferencia de primera pasada medida
en `E-24` y `E-26` (y en `E-13`) mezcla, por tanto, el efecto del flujo con el de la información del *prompt*. El
costo por camino (`HB2`) también queda afectado, porque el costo *one-shot* incluye los intentos de reparación.

Este conteo no mide qué habría pasado con el contrato: es descriptivo. La corrida de la adenda C, con `bundle-v2`, es
la que separa los dos efectos; es un análisis de sensibilidad prerregistrado sobre los objetivos de la adenda B.

## 4. Archivos

- `README.md` — esta nota.
- `contract_field_failures.json` — salida del script sobre las tres corridas.
