# ADR-017: Alcance del SLM en el Dispositivo y Retroalimentación con Plantilla Inmediata y Reformulación en ≤ 8 s

* **Estado:** Aceptado por el autor (2026-11-07); ratificado por el tutor (2026-11-10). Enmienda del 2026-11-13 (relación con ADR-005), propuesta por el autor y pendiente del compañero y del tutor
* **Fecha:** 2026-11-07
* **Interesados:** Estudiante EGB Superior, Docente STEM, Evaluador Pedagógico, Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-003](ADR-003-ondevice-inference-runtime.md), [ADR-005](ADR-005-edge-back-cloud-execution-hierarchy.md) (enmienda), [ADR-007](ADR-007-feedback-decision-model.md), [ADR-008](ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md)
* **Modifica:** RNF-01, el presupuesto `timeout_ms` del [contrato del SLM en el dispositivo](../04_llm_contracts/02_ondevice_slm_contracts.md) y R-GD04; deja [ADR-013](ADR-013-verificador-determinista-pasos-edge.md) fuera de la arquitectura
* **Requisito:** RF-09, RNF-01 (`OE1`, `RQ1`)
* **Cierra:** `D-12` del plan de evidencia
* **Detalle:** [protocolo de viabilidad Edge](../../thesis/EDGE_VIABILITY_PROTOCOL.md) v0.9 (§2.4, §3.3, §5.1, §6.3, `VE-D4`, `VE-D7`)

---

## Contexto

**Alcance.** ADR-003, RF-09 y el contrato del SLM en el dispositivo limitan el modelo local a reformular
plantillas aprobadas por el docente. Desde la v6, el prototipo Android usa el modelo para verificar el desarrollo
del estudiante paso a paso, y ADR-013 propone un verificador determinista con el modelo limitado al comentario
(`T1-H`). La discrepancia quedó abierta como `D-12`, y el capítulo 4 del manuscrito la presenta como una decisión
en evaluación.

**Latencia.** RNF-01 pedía un tiempo hasta el primer token (TTFT) de 1,5 s o menos y entre 8 y 12 tokens/s, y el
contrato daba 2 500 ms para toda la reformulación. Las sesiones del prototipo (`E-08`, tarea de evaluación `T1`,
no de reformulación) midieron estas medianas por motor:

| Modelo y teléfono | Lectura del prompt | Decodificación |
| :--- | ---: | ---: |
| Gemma 4 E2B, Realme 7 (7,6 GB) | 103 tokens/s | 9,5 tokens/s |
| Ternary Bonsai 2 2B, Realme 7 | 11 tokens/s | 6,1 tokens/s |
| Gemma 4 E2B, Poco X7 Pro (11,3 GB) | 180 tokens/s | 17,6 tokens/s |
| Ternary Bonsai 2 2B, Poco X7 Pro | 22 tokens/s | 13,3 tokens/s |

Con unos 120 tokens de entrada nuevos y 50 de salida por caso, eso **estima** (no mide) para la reformulación en el
Realme 7 unos 3 s hasta el primer token y 8 s en total con Gemma, que no guarda estado entre llamadas, y unos 11 s
y 19 s con Bonsai. En el Realme 7, el primer token de `T1-H` tardó entre 4,6 y 26 s
(hallazgos de latencia y calidad,
§1.2). Ningún candidato se acerca a la meta anterior ni en teléfonos de gama alta, y los teléfonos objetivo
(2–6 GB) son más lentos. Con la meta anterior, la tarea `T2` habría fallado en todos los teléfonos por una cifra
fijada antes de medir, sin informar nada sobre la arquitectura.

## Decisión

1. **El SLM reformula plantillas.** La función del modelo local en la arquitectura es la de ADR-003, RF-09 y el
   contrato: reformular la plantilla aprobada por el docente sin cambiar su contenido científico. La verificación
   de pasos (ADR-013, `T1-H`) y la evaluación del desarrollo por el modelo (`T1`) no entran en la arquitectura.
   El protocolo de viabilidad las sigue midiendo como estudio exploratorio de nivel L2; un buen resultado en
   `EV-G4` se reporta como trabajo futuro y no amplía RF-09.
2. **Plantilla primero.** La plantilla interpolada se muestra de inmediato (≤ 200 ms, la conmutación de RNF-07) y
   la reformulación se genera en segundo plano. Reemplaza a la plantilla solo si termina dentro del presupuesto y
   supera los guardrails R-GD01–R-GD03, R-GD02b y R-GD05. El estudiante no ve texto sin validar ni espera frente
   a un marcador de carga.
3. **Presupuesto de 8 s.** `timeout_ms` pasa de 2 500 a 8 000 ms por defecto para la reformulación completa. El
   valor es decisión del autor, en línea con la idea inicial del tutor; no se derivó de las mediciones ni de una
   fuente externa.
4. **RNF-01 reformulado.** Plantilla visible en ≤ 200 ms y reformulación completa y validada en ≤ 8 s en al menos el
   90 % de los casos, en los teléfonos que cumplen el umbral de hardware. El 90 % es el mismo umbral que ya usa
   `EV-G5` (`VE-D5`). El TTFT y los tokens/s se reportan como descriptores y dejan de decidir.
5. **Puerta del protocolo.** `EV-G3` pasa a ser la proporción de casos de `T2` que terminan dentro de 8 s
   (≥ 0,90). `EV-G5` sigue exigiendo ≥ 0,90 de reformulaciones aceptadas, que incluye el tiempo y los guardrails.

## Enmienda (2026-11-13): relación con la jerarquía de ADR-005

**Motivo.** La decisión de arriba solo describe el modelo local. [ADR-005](ADR-005-edge-back-cloud-execution-hierarchy.md)
(aceptado el 2026-10-13) ya establece que la retroalimentación inteligente escala de EDGE a BACK y a NUBE cuando hay
internet, y la propuesta de tesis define la degradación controlada como recurrir a la generación en la nube. El tutor
pidió el 2026-11-10 dejar explícito ese camino, y el compañero lo pidió para el capítulo 1 del manuscrito
(`NK1-16` de `NOTAS-revision-autor.md`). Esta enmienda no cambia ADR-005: dice
cómo se combina con la plantilla inmediata.

6. **La plantilla sigue primero.** En cualquier teléfono, con o sin modelo local y con o sin internet, la plantilla
   interpolada se muestra en ≤ 200 ms.
7. **Escalamiento de la reformulación.** Si el modelo local no está disponible (el teléfono no cumple los umbrales de
   hardware o ningún modelo pasó las puertas de activación) o su reformulación falla, vence o no supera los guardrails,
   y hay internet, la reformulación se pide al servidor del sistema, que la resuelve en BACK o en NUBE según ADR-005.
   Sin internet, queda la plantilla.
8. **Mismas reglas para el texto remoto.** La reformulación que llega del servidor pasa por los mismos guardrails y
   reemplaza a la plantilla solo dentro de la misma ventana: ningún reemplazo después de 8 s desde que se mostró la
   plantilla, sea cual sea el nivel que la produjo. Hacia el servidor solo viajan la plantilla parametrizada y las
   variables pedagógicas, nunca identificadores del estudiante (regla 6 de la
   [jerarquía de niveles](../04_llm_contracts/04_inference_tier_hierarchy.md)).

**Enmienda de la regla 8 (2026-11-30, decisión del autor; `RN-D10`).** Para el texto que llega del servidor, la
regla 8 conserva los guardrails y el envío de solo la plantilla y las variables, pero deja la ventana: la app no corta
la llamada a los 8 s y el texto remoto reemplaza a la plantilla cuando llega, si el estudiante sigue en la misma
retroalimentación. **Motivo:** cortar la llamada paga el modelo sin entregar el texto. La app también llama cuando el
modelo local venció a los 8 s. Una cota de 70 s en la app y de 30 s por nivel en el servidor solo protege de una
conexión colgada. La ventana de 8 s sigue rigiendo para el modelo local (`EV-G3`, `EV-G5`) y queda como dato
registrado del camino remoto. **Evidencia:** en el Realme 7 con Wi-Fi y GPT6 Luna, 86 de 90 reformulaciones remotas
llegaron aceptadas en 8 s o menos y una más después
([`SERVER_REFORMULATION_PROTOCOL.md`](../../thesis/SERVER_REFORMULATION_PROTOCOL.md),
[datos](../../data/results/reformulacion_servidor_realme7_2026-11-30/README.md); L2, un teléfono y una red local).

**Reemplazo de la regla 7 en la app (2026-11-20; revertido el 2026-11-26).** [ADR-020](ADR-020-correccion-de-la-resolucion-por-el-modelo-del-servidor.md)
reemplazaba en la app el escalamiento automático por un botón que usa el estudiante, con una tarea de corrección de su
resolución en lugar de la reformulación. Desde el 2026-11-26 la regla 7 está implementada en la app y la corrección de
ADR-020 coexiste con ella como extensión experimental (ver abajo).

**Estado de la implementación y de la evidencia.** El motor de referencia ya escala la retroalimentación por niveles y
descarta el texto remoto que no supera los guardrails (`tests/unit/test_feedback_decision_and_tiers.py`); no aplica la
ventana de 8 s al escalamiento. Desde el 2026-11-26 el prototipo Android aplica las reglas 7 y 8
(PLAN-reformulacion-servidor.md): en modo
inteligente, con internet, código de clase y servidor, si el modelo local no está listo o su reformulación falla o no
supera los guardrails, la app pide la reformulación a `POST /api/v1/feedback/reformulation` (BACK → NUBE, prompt
`cloud.feedback_reformulation`, mismos guardrails en el servidor y en el teléfono). Hasta el 2026-11-29 solo
reemplazaba la plantilla si el texto llegaba dentro de los 8 s; desde la enmienda del 2026-11-30 lo hace cuando llega. Lo cubren
`tests/unit/test_feedback_reformulation.py` y `ServerReformulationTest.kt`, con servidores y modelos simulados. El
protocolo de viabilidad Edge mide solo el modelo local (`T2`) y la plantilla (`T0`), en modo avión: el camino por el
servidor no entra en ese protocolo. Desde el 2026-11-30 lo mide aparte
[`SERVER_REFORMULATION_PROTOCOL.md`](../../thesis/SERVER_REFORMULATION_PROTOCOL.md), en un teléfono y con Wi-Fi (L2).
La regla 8 y su enmienda son propuestas del autor; no vienen de una fuente externa.

## Consecuencias

### Positivas
- El estudiante recibe retroalimentación al instante en cualquier teléfono, con o sin modelo, y la latencia del
  modelo deja de estar en su camino.
- La tarea `T2` mide algo que puede salir bien o mal en los teléfonos objetivo, en lugar de fallar por
  construcción.
- El contrato, RF-09 y la propuesta («restringido a reformulación de plantillas estáticas») vuelven a coincidir con
  lo que la arquitectura declara.

### Negativas / Mitigaciones
- **El texto cambia mientras el estudiante lee.** Una reformulación que llega a los 6 s reemplaza una plantilla que
  el estudiante ya empezó a leer. Mitigación: transición suave en la interfaz y ningún reemplazo después de 8 s; la
  utilidad de ese reemplazo no se evalúa con estudiantes en esta tesis.
- **El requisito cambió después de ver datos.** La decisión se tomó con las mediciones de `T1`, aunque antes de
  recolectar cualquier dato de `T2` y con el protocolo Edge sin congelar (v0.9). Mitigación: el cambio queda en el
  registro de desviaciones del protocolo con su motivo, y la meta anterior se conserva en la nota de RNF-01.
- **El prototipo no implementa todavía este flujo.** La app verifica pasos desde la v6 y su presupuesto sigue en
  2 500 ms. Mitigación: `VR9` del protocolo implementa el modo de reformulación con el nuevo presupuesto antes del
  congelamiento.
- **El trabajo de `T1-H` queda fuera de la arquitectura.** Mitigación: sus resultados se conservan como evidencia
  exploratoria (`E-08` y siguientes) y ADR-013 queda como registro del instrumento.

## Alternativas Descartadas

- **Conservar 1,5 s de TTFT y 2 500 ms.** Ninguna celda medida se acerca, ni en gama alta.
- **Subir solo las cifras** (por ejemplo, TTFT ≤ 5 s con la misma secuencia): el estudiante seguiría esperando
  frente a un marcador de carga, y cualquier cifra parecería ajustada a los datos propios.
- **Generar las reformulaciones por adelantado** (al abrir el ejercicio o al descargar el paquete): elimina la
  espera, pero si las reformulaciones pueden prepararse antes, la nube podría generarlas y el docente aprobarlas, lo
  que debilita la razón de ejecutar el modelo en el teléfono.
- **Presupuesto de 10 s:** propuesto en la discusión del 2026-11-07; el autor eligió 8 s.
- **Adoptar la verificación de pasos (ADR-013) en la arquitectura:** ampliaría RF-09 y el contrato, y se aparta de la
  restricción de la propuesta.

## Resultado de la muestra formal (2026-11-23)

En la muestra formal del [protocolo de viabilidad Edge](../../thesis/EDGE_VIABILITY_PROTOCOL.md) v1.0 (`E-25`,
[análisis consolidado](../../data/results/edge_viability_2026-11-22/analisis_consolidado_con_gpu/README.md)), la plantilla
se mostró primero en todos los casos, con conmutación de 50 ms como máximo en los 1 125 casos (≤ 200 ms). La meta de
latencia de la reformulación (≥ 90 % de los casos en ≤ 8 s) solo la alcanzó Qwen3 1.7B en CPU en el Galaxy Note 20
Ultra (90 de 90), con 23 de 90 salidas aceptadas; ninguna celda alcanzó la meta en el HONOR X7b ni en el Galaxy A21s.
Ninguna celda activó el módulo, así que en los tres teléfonos el estudiante recibe la plantilla y la reformulación no
la reemplaza.

## Referencias

- [RNF-01](../01_requirements/02_non_functional_requirements.md) y su nota de cambio.
- [ADR-005](ADR-005-edge-back-cloud-execution-hierarchy.md) y la [jerarquía de niveles](../04_llm_contracts/04_inference_tier_hierarchy.md), §2 a §4 (enmienda del 2026-11-13).
- [Contrato del SLM en el dispositivo](../04_llm_contracts/02_ondevice_slm_contracts.md), §2.1 y R-GD04.
- [Protocolo de viabilidad Edge](../../thesis/EDGE_VIABILITY_PROTOCOL.md) v0.9.
- Plan de evidencia: `D-12`, `D-20`, `C-11`, `G-07`.
- Datos: `data/results/edge_feedback_prototype/` (`E-08`).
