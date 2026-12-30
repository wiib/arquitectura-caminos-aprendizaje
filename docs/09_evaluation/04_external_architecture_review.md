# Revisión Externa de la Arquitectura: Resultados y Respuesta del Equipo

Tres evaluadores externos revisaron la arquitectura y su descripción (DA v2.1) de forma asíncrona e independiente.
Ninguno juzgó que la arquitectura dejara de responder a un escenario. En la lista ISO 42010, 25 de los 28 requisitos
coinciden con la autoevaluación en los tres evaluadores, y ninguno recibió NC. El equipo acepta seis de los siete
riesgos señalados: dos con corrección de la DA, tres como limitación declarada y uno como brecha del prototipo ya
declarada. No acepta uno, que la DA ya resolvía.

- **Fecha:** 2026-12-01. Respuesta del equipo decidida por el autor y el compañero ese día (protocolo §5, paso 7).
- **Protocolo:** [ARCHITECTURE_REVIEW_PROTOCOL.md](../../thesis/ARCHITECTURE_REVIEW_PROTOCOL.md) v0.8, congelado el
  2026-11-27 (paquete `e9ca607`); [instrumento](../../thesis/ARCHITECTURE_REVIEW_INSTRUMENT.md).
- **Datos:** respuestas seudonimizadas en
  [`data/results/revision_arquitectura_2026-12-01_corregido/`](../../data/results/revision_arquitectura_2026-12-01_corregido/)
  y resumen descriptivo, con las respuestas escritas completas, en
  [`revision_arquitectura_analisis_2026-12-01_corregido/resumen.md`](../../data/results/revision_arquitectura_analisis_2026-12-01_corregido/resumen.md),
  ambos generados por `scripts/architecture_review_responses.py`.
- **Naturaleza:** análisis descriptivo de tres evaluaciones, sin coeficientes de acuerdo ni generalización (protocolo §2).
  Las respuestas de los evaluadores no se editan; este documento solo registra la respuesta del equipo.

---

## 1. Evaluadores

Se invitó a cuatro personas el 2026-11-27; tres respondieron antes del corte (2026-11-30, 23:59), una vez cada una y
con consentimiento. No hubo preguntas de aclaración (§6.3 del protocolo).

| Código | Rol | Experiencia en diseño o arquitectura | ISO 42010 | Áreas de diseño | Minutos |
| :--- | :--- | :--- | :--- | :--- | ---: |
| EA1 | Desarrollador | Menos de 3 años | Ha leído sobre ella | Móvil, *offline-first*, LLM | 40 |
| EA2 | Desarrollador junior | Menos de 3 años | Ha leído sobre ella | LLM | 60 |
| EA3 | Ingeniero en IA | 6 a 10 años | No | *Offline-first*, LLM | 91 |

EA3 marcó en su perfil «Sí, participé en su diseño», respuesta que la §3 del protocolo deja aparte. El autor corrigió
ese dato y el compañero lo confirmó: la persona nunca participó en el proyecto y el equipo la contactó por primera
vez el día de la invitación.
El equipo ya conocía su lista ISO 42010 al decidirlo, así que la §2.2 informa también las cifras sin EA3 (protocolo
§11). El registro sin EA3 se conserva en
[`revision_arquitectura_2026-12-01/`](../../data/results/revision_arquitectura_2026-12-01/).

## 2. Resultados

### 2.1 Parte 1: escenarios

| Escenario | EA1 | EA2 | EA3 |
| :--- | :--- | :--- | :--- |
| ES-1. Varios días sin conexión y sincronización interrumpida | Sí · ninguno · media | Sí · menor · alta | En parte · bloqueante · alta |
| ES-2. Teléfono de gama baja | Sí · mayor · media | Sí · menor · alta | Sí · mayor · alta |
| ES-3. Cambio de proveedor del modelo en la nube | En parte · mayor · media | Sí · menor · alta | En parte · mayor · alta |
| ES-4. Contenido generado inválido o desalineado | En parte · mayor · media | Sí · menor · alta | Sí · menor · alta |

Cada celda: juicio · severidad del riesgo principal · confianza. Ningún evaluador respondió «No» ni «No puedo
determinarlo con la documentación». La única severidad bloqueante (EA3, ES-1) se refiere al prototipo, no a la
arquitectura descrita (R2).

### 2.2 Parte 2: lista ISO 42010

| Coincidencia con la autoevaluación | Con EA3 (*n* = 3) | Sin EA3 (*n* = 2) |
| :--- | ---: | ---: |
| En todos los evaluadores | 25 | 25 |
| En algunos | 3 | 1 |
| En ninguno | 0 | 2 |

| Requisito | Autoevaluación | EA1 | EA2 | EA3 | Resultado |
| :--- | :---: | :---: | :---: | :---: | :--- |
| 5.5-b | CP | C | C | CP | Sin cambio: dos evaluadores son menos estrictos que la autoevaluación; la §6.2 del protocolo solo corrige la auditoría en el sentido contrario. EA3 da la misma razón que la auditoría. |
| 5.6-c | CP | C | C | CP | Igual que 5.5-b. |
| 5.7.2-a | C | CP | C | C | EA1 señala que las correspondencias no tienen un identificador propio. Ver R7. |

La discrepancia de 5.7.2-a no depende de la edición del sitio (protocolo §6.2, punto 4): la RTM del repositorio
tampoco declaraba cómo se identifica cada correspondencia.

## 3. Riesgos y respuesta del equipo

La severidad es la que cada evaluador dio al riesgo principal del escenario donde lo señaló; las preguntas abiertas
de la Parte 3 repiten R3, R4 y R5 y no agregan riesgos nuevos.

| ID | Riesgo | Origen · evaluadores · severidad máxima | RNF / ADR | Respuesta del equipo |
| :--- | :--- | :--- | :--- | :--- |
| R1 | Registros duplicados si la sincronización se interrumpe varias veces. | ES-1, Parte 3 · EA2 · menor | RNF-08 · ADR-002 | **No aceptado.** La DA ya lo resuelve: los registros llevan UUIDv4 generados en el cliente y el servidor inserta de forma idempotente ([ADR-002](../08_adrs/ADR-002-offline-first-sync.md), [modelo de sincronización](../03_data_model/03_offline_sync_model.md) §1 y §4). |
| R2 | El prototipo no sube el progreso del estudiante y el servidor no lo guarda; se perdería en un uso real. | ES-1, Parte 3 · EA3 · bloqueante | RF-07, RF-14, RNF-08 · ADR-002 | **Aceptado como brecha de realización ya declarada** (protocolo §7): la arquitectura lo especifica y la DA declara que el prototipo no lo implementa ([RTM](../07_traceability/01_requirement_traceability_matrix.md) RF-07, [vista de realización](../06_views/05_prototype_realization.md), [problemas conocidos de VP-02](../00_architecture_description.md) en la DA, §5). Bloquea un despliegue real, no la arquitectura. |
| R3 | La app puede cerrarse si la memoria disponible cae mientras corre el modelo local. | ES-2, Parte 3 · EA1, EA3 · mayor; EA2 · menor | RNF-03, RNF-07 · ADR-003, ADR-017 | **Aceptado como limitación** ([informe de validez](02_architectural_validity_report.md) §7). Un cierre del proceso por el sistema operativo no se puede capturar desde la app; lo atenúan el umbral previo de 1,5 GB libres ([degradación](../04_llm_contracts/03_graceful_degradation_spec.md)) y un pico medido de 855 MB con Bonsai 2 2B, sin cierres en 1 125 casos. |
| R4 | Cambiar de proveedor no asegura la misma calidad pedagógica y no hay un costo máximo por camino. | ES-3, Parte 3 · EA1, EA3 · mayor; EA2 · menor | RNF-05, RNF-13 · ADR-010, ADR-016 | **Aceptado como limitación.** [ADR-010](../08_adrs/ADR-010-model-catalog-and-provider-adapters.md) declara que un proveedor nuevo exige repetir la evaluación de calidad antes de usarse y que RNF-05 compara costos sin fijar un tope. |
| R5 | Un error conceptual en contenido con formato válido puede pasar la revisión del docente. | ES-4, Parte 3 · EA1 · mayor; EA3 · menor | RNF-11, RNF-15 · ADR-004, ADR-006 | **Aceptado como limitación** ([informe de validez](02_architectural_validity_report.md) §7). La validación es sintáctica y curricular; la revisión obligatoria del docente es la única defensa ante un error conceptual. |
| R6 | No está claro qué pasa con el material propio del docente cuando una regeneración completa cambia la estructura del camino. | ES-4 · EA2 · menor | ADR-006 | **Aceptado; se corrige la DA.** El [modelo de revisión](../03_data_model/04_review_and_material_model.md) §2 solo cubría el artefacto que conserva su identificador; ahora dice que la regeneración reinserta el material en su nodo y se cancela si ese nodo desaparece, como ya hacía el servicio. |
| R7 | Las correspondencias no tienen un identificador propio (5.7.2-a). | Parte 2 · EA1 | — | **Aceptado en parte; se corrige la DA.** La [RTM](../07_traceability/01_requirement_traceability_matrix.md) declara cómo se identifica cada correspondencia (tabla y fila, o par de la matriz) y la [auditoría](01_iso42010_compliance_checklist.md) lo registra en su §4. 5.7.2-a sigue en C. |

## 4. Cambios en la DA (v2.2)

- [Modelo de revisión y material](../03_data_model/04_review_and_material_model.md) §2: material propio del docente
  en una regeneración completa (R6).
- [RTM](../07_traceability/01_requirement_traceability_matrix.md): identificación de las correspondencias (R7).
- [ADR-010](../08_adrs/ADR-010-model-catalog-and-provider-adapters.md), consecuencias negativas: cambio de proveedor y
  costo sin tope (R4).
- [Auditoría ISO 42010](01_iso42010_compliance_checklist.md) e [informe de validez](02_architectural_validity_report.md):
  evaluadores externos, resultados y limitaciones R2, R3 y R5 (protocolo §12).
- [Identificación de la DA](../00_architecture_description.md): versión 2.2 y esta revisión entre las evaluaciones.

## 5. Limitaciones

- **Muestra pequeña y poco experta en la norma:** tres evaluadores, dos con menos de tres años de experiencia en
  diseño; ninguno aplicó antes ISO 42010. Los resultados describen esta revisión y no se generalizan.
- **Evaluador incluido después de ver sus respuestas:** la inclusión de EA3 se decidió por un hecho independiente de
  lo que contestó, pero con su resultado conocido; por eso se informan las dos cifras.
- **Formulario corto y asíncrono:** sin reunión ni escenarios propios de los evaluadores (protocolo §7).
- **Edición del sitio:** los evaluadores leyeron la edición para la revisión, no el repositorio; ninguna discrepancia
  se explica por ella.
