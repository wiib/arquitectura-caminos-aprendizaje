# Protocolo de Evaluación — Fase 4 (Pre-registro)

- **Versión:** 2.0 — **borrador pendiente de aprobación del compañero y del tutor** (2026-11-05). Hasta entonces rige
  la 1.1: la 1.0, congelada el 2026-10-20, con la corrección de la medición de `P1` del 2026-10-26 (§9). La 2.0 solo retira `P5` y la §6.1 y modifica la §6.2; el diseño y el análisis de `P1`–`P4` no cambian.
  La **adenda A** (§11, borrador del 2026-11-12, pendiente del tutor) añade una réplica exploratoria con el modelo
  elegido; no modifica la muestra, las métricas ni el análisis de la v1.0. La **adenda B** (§12, borrador del
  2026-11-14, pendiente del compañero y del tutor) añade una corrida confirmatoria con el modelo elegido sobre objetivos
  nuevos; tampoco modifica la v1.0 ni la adenda A. La **adenda C** (§13, congelada el 2026-12-04 con la aprobación del
  equipo, el compañero y el tutor) añade un análisis de sensibilidad prerregistrado de la corrida confirmatoria: los mismos
  objetivos con un *prompt* *one-shot* que recibe la misma información del contrato de salida que el brazo
  esqueleto-primero (`bundle-v2`); no modifica los estudios anteriores.
- **Ámbito:** evaluación técnica y pedagógica comparativa entre generación one-shot y
  esqueleto-primero (OE4), más el contraste con los RNF.
- **Estado:** cerrado para recolección; cualquier cambio en métricas primarias exige una versión 2.0
  y se reporta como desviación, no como redefinición silenciosa.
- **Documentos relacionados:**
  Plan de evidencia del manuscrito,
  `PLAN-skeleton-first.md`,
  evaluación manual piloto,
  [RNF-02](../docs/01_requirements/02_non_functional_requirements.md),
  [ADR-009](../docs/08_adrs/ADR-009-skeleton-first-generation.md).

Este protocolo se escribe **antes** de recolectar los datos confirmatorios. El piloto de tres corridas
del 2026-10-20 informó el diseño (variabilidad, volumen de contenido, caché y tokens de razonamiento),
pero **no forma parte de la muestra confirmatoria**.

---

## 1. Preguntas e hipótesis

| ID | Pregunta / hipótesis | Dirección esperada |
| :--- | :--- | :--- |
| `RQ4.1` | ¿Esqueleto-primero aumenta la proporción de caminos válidos en el primer intento (sin reparación) frente a one-shot? | A favor de esqueleto-primero (`H1`) |
| `RQ4.2` | ¿Cuál es el costo en tokens y el costo estimado por camino, y cómo se compara con one-shot? | Esqueleto-primero mayor (`H2`, descriptiva) |
| `RQ4.3` | ¿Cuál es la latencia extremo a extremo de un módulo completo y cumple RNF-02 (≤ 60 s)? | Esqueleto-primero mayor; cumplimiento a determinar |
| `RQ4.4` | ¿La revisión estructural previa mejora la calidad pedagógica percibida por expertos? | A favor de esqueleto-primero (`H3`, exploratoria). **No evaluada desde la v2.0** (§9). |
| `RQ4.5` | ¿El costo normalizado por 1 000 palabras es comparable o menor? | Sin dirección fija (`H4`, exploratoria) |

`H2` y `H3` no se formulan como “mejora”: el objetivo es caracterizar el compromiso, no demostrar
superioridad global.

---

## 2. Diseño

### 2.1 Unidad de análisis

- **Unidad primaria:** el **par** (objetivo × repetición), con ambos brazos generados para el mismo
  objetivo.
- **Unidad de reporte:** el objetivo (mediana de sus repeticiones) para el análisis principal.
- **No** se usan llamadas individuales como unidades independientes; las llamadas están anidadas en
  corridas y objetivos.

### 2.2 Factores y brazos

| Factor | Niveles |
| :--- | :--- |
| Brazo | `ONE_SHOT`, `SKELETON_FIRST` |
| Objetivo | 12 objetivos (6 Matemática, 6 Ciencias Naturales), grados 8.º–10.º EGB |
| Repetición | 3 por objetivo y brazo |
| Orden | Aleatorizado por par (bloques balanceados) |

- Modelo fijo: `deepseek-flash`, temperatura `0.2`, `LLM_MAX_TOKENS` sin fijar, máximo 3 reintentos.
- Mismo contexto RAG, mismas instrucciones docentes (vacías) y mismos tipos de artefacto solicitados
  para ambos brazos.
- **Caché de prefijos:** no se puede limpiar desde la API; se **registra** `cache_hit_tokens` y
  `cache_miss_tokens` por llamada y se modela como covariable descriptiva. La primera repetición de
  cada objetivo se etiqueta `cold_expected`; las siguientes, `warm_expected`.
- **Costo:** se reportan tokens y costo estimado con la fórmula del cliente, explicitando que no
  aplica descuento de caché. El análisis incluye costo por camino, por artefacto y por 1 000 palabras.

### 2.3 Tamaño de muestra

- 12 objetivos × 3 repeticiones = **36 pares** (72 generaciones completas).
- Justificación: el piloto mostró alta variabilidad (one-shot 16,8k–29,1k tokens; 28–61 s). Tres
  repeticiones por objetivo permiten estimar una mediana estable por objetivo; 12 objetivos permiten
  un bootstrap por conglomerados con precisión descriptiva razonable.
- No se declara potencia estadística formal sin una varianza previa estable; se reportan intervalos
  y se evita el lenguaje de “significancia” cuando el IC cruza cero.

### 2.4 Criterios de exclusión y fallos

- Un fallo de API tras agotar la jerarquía **se reporta como fallo**, no se excluye.
- Una salida inválida cuenta como fallo de validez; no se reintenta fuera del bucle del sistema.
- Una corrida solo se excluye si el proveedor devuelve un error de infraestructura reproducible
  (por ejemplo, 5xx persistente) y se documenta la exclusión y su motivo.
- No se eliminan valores atípicos del análisis principal; se reportan y se incluye un análisis de
  sensibilidad.

---

## 3. Métricas

### 3.1 Primarias (pre-registradas)

| ID | Métrica | Definición operativa | Unidad |
| :--- | :--- | :--- | :--- |
| `P1` | Validez de primera pasada a nivel de camino | 1 si el camino completo se produce sin ninguna reparación (esqueleto + todos los nodos); 0 si requiere al menos una | Proporción por objetivo |
| `P2` | Tokens por camino | Suma de tokens de entrada + salida de todas las llamadas del camino | Tokens |
| `P3` | Costo por 1 000 palabras | Costo estimado / palabras generadas × 1 000 | USD |
| `P4` | Latencia extremo a extremo | Tiempo de reloj desde la creación del plan hasta el borrador `PENDING_REVIEW` (sin revisión humana) | Segundos |
| `P5` | Calidad pedagógica | **Retirada en la v2.0; no se recolectó.** Definición de la v1.0: media de la rúbrica de dos expertos (1–5) sobre una repetición por brazo y objetivo | Puntuación |

`P4` se contrasta con **RNF-02 tal como está escrito**: módulo completo ≤ 60 s. Se reporta además la
latencia de cada petición síncrona (creación del plan y nodo más lento), pero **no sustituye** a `P4`.

### 3.2 Secundarias (exploratorias)

- `S1`: latencia de la petición síncrona (plan y nodo más lento).
- `S2`: proporción de tokens de razonamiento sobre tokens de salida.
- `S3`: tasa de acierto de caché de prefijos (`cache_hit / (hit + miss)`).
- `S4`: duplicación de contenido (Jaccard máximo y proporción de pares ≥ 0,5).
- `S5`: número de nodos, artefactos y palabras.
- `S6`: costo por artefacto.
- `S7`: matriz RNF → evidencia → veredicto (16 RNF).
- `S8`: errores de validación por intento (categorías y conteo).

### 3.3 Definiciones de costo

- Precio de referencia del cliente: USD 0,14 por millón de tokens de entrada y USD 0,28 por millón de
  salida. Es una **estimación**, no una factura.
- Los tokens de razonamiento se contabilizan como salida.
- Se reporta también el desglose entrada/salida y el costo sin y con la métrica de caché observada
  (solo como sensibilidad, porque el descuento real del proveedor no está garantizado).

---

## 4. Análisis

1. **Descriptivo por corrida:** tokens, costo, latencia, validez, caché, razonamiento, palabras y
   artefactos. Sin inferencia.
2. **Por objetivo:** mediana de las 3 repeticiones por brazo. Diferencia pareada
   `esqueleto-primero − one-shot` para cada métrica continua; proporción pareada para `P1`.
3. **Agregado:** mediana de las diferencias por objetivo y **bootstrap por conglomerados** (10 000
   remuestreos de objetivos, semilla fija) para el IC 95 %. Para proporciones, bootstrap sobre
   objetivos.
4. **Sensibilidad:** modelo mixto con intercepto aleatorio por objetivo si el número de objetivos lo
   permite; se reporta como análisis secundario, no como reemplazo del bootstrap.
5. **Múltiples resultados:** `P1`–`P4` son primarias y se reportan todas; `P5` se informa como no evaluada; las secundarias se etiquetan
   como exploratorias y no se usan para afirmar superioridad.
6. **Nulos y negativos:** se reportan con la misma prominencia que los positivos. Si el IC incluye
   cero, el texto dirá “no se observó una diferencia concluyente”.

Regla de redacción: ningún resultado se describe como “significativo” si el IC 95 % cruza cero; no se
reportan valores `p` como sustituto del tamaño del efecto.

---

## 5. Decisiones de puertas (congeladas)

| ID | Decisión | Consecuencia |
| :--- | :--- | :--- |
| `D-01` | RNF-02 se interpreta literalmente: el módulo completo debe generarse en ≤ 60 s. | El piloto **falla** (93–99 s) y Fase 4 medirá `P4`. Optimizar o paralelizar es trabajo futuro; no se redefine el requisito sin ADR. |
| `D-02` | G5 se mantiene como está escrito: tokens por camino ≤ +20 % frente a one-shot. | El piloto **falla** (+49 %, +50 %, +177 %). `P3` (costo por 1 000 palabras) es una métrica secundaria que explica el resultado; **no** reemplaza a G5. |
| `D-03` | El piloto va al anexo D como `L2`. | No se mezcla con los resultados confirmatorios. |
| `D-04` | Muestra: 12 objetivos × 3 repeticiones por brazo. | 36 pares; sin cambios después de la primera corrida. |
| `D-05` | Rúbrica: 2 expertos STEM; usabilidad: 5–8 docentes. | Se detalla en el anexo B; no se modifica tras ver los resultados. La parte de expertos pasa al [protocolo de revisión breve](EXPERT_REVIEW_PROTOCOL.md) en la v2.0. |

---

## 6. Instrumentos

### 6.1 Rúbrica pedagógica (dos expertos, cegado al brazo) — retirada en la v2.0

Esta sección se conserva como registro de la v1.0 y no se aplica. La evaluación con expertos sigue el
[protocolo de revisión breve](EXPERT_REVIEW_PROTOCOL.md).

Dimensiones, escala 1–5:

1. Alineación con el objetivo y la destreza curricular.
2. Progresión cognitiva y coherencia con Bloom.
3. Claridad y adecuación al grado.
4. Calidad de la evaluación formativa y de los distractores.
5. Tratamiento de errores conceptuales.
6. Carga de trabajo docente para revisar y aprobar.

Se evalúa una repetición por objetivo y brazo (24 caminos), en orden aleatorio, sin identificar el
brazo. El cegado es imperfecto porque la estructura del camino puede delatar el brazo; se registra esa
limitación. Se reporta media por dimensión, media global y acuerdo interevaluador (ICC o kappa ponderado).

### 6.2 Usabilidad docente (5–8 docentes no técnicos) — modificada en el borrador v2.0

- Tareas: crear plan, revisar estructura, aprobar, materializar, revisar contenido y aprobar.
- Métricas: éxito de tarea, tiempo por tarea, errores, SUS adaptado y comentarios.
- No forma parte del contraste A/B; se reporta como estudio independiente.

En la v2.0, las tareas se aplican como recorrido exploratorio con los dos expertos del
[protocolo de revisión breve](EXPERT_REVIEW_PROTOCOL.md) (§5.2). No participan docentes no técnicos, así que `RNF-09` se
informa como no evaluado con su población objetivo.

---

## 7. Ética y datos

- Participación voluntaria y consentimiento informado.
- Anonimización de docentes y expertos; sin datos de estudiantes reales.
- Datos crudos en `data/results/`; prompts y respuestas sin secretos; hashes para auditar.
- Almacenamiento local; no se publican datos personales.
- El protocolo y los instrumentos se adjuntan en los anexos B y C del manuscrito.

---

## 8. Reproducibilidad

Cada corrida registra: commit y estado del árbol (`git_dirty`), modelo, temperatura, reintentos,
`LLM_MAX_TOKENS`, estado de caché esperado, índice de repetición, objetivo, fecha, y rutas de
`results.json`. El análisis se ejecuta con un script versionado y semilla fija; las tablas del
manuscrito se generan desde esos archivos, no se transcriben a mano.

---

## 9. Congelamiento y desviaciones

- **Congelado:** 2026-10-20.
- Cualquier cambio en `P1`–`P5`, en el tamaño de muestra o en las decisiones `D-01`/`D-02` requiere
  una nueva versión del protocolo y una fila en el registro de desviaciones, con justificación y
  fecha anterior al análisis de los datos afectados.

| Fecha | Versión | Cambio | Motivo | ¿Antes de recolectar? |
| :--- | :--- | :--- | :--- | :--- |
| 2026-10-20 | 1.0 | Versión inicial congelada. | Diseño informado por el piloto, sin usar sus datos como muestra. | Sí |
| 2026-10-22 | 1.0 (sin cambio de diseño) | Política de reintentos por par: como máximo dos reintentos, solo para fallos de transporte o decodificación JSON; los fallos originales se conservan. | El protocolo no fijaba reintentos a nivel de par; 10/36 pares fallaron en la pasada inicial por `JSONDecodeError` del proveedor ([informe](../data/results/ab_2026-10-22/REPORT.md)). | No: se fijó tras la pasada inicial y antes de los reintentos. |
| 2026-10-24 | 1.0 (sin cambio de diseño) | Muestra alcanzada: 34/36 pares. Los 2 pares faltantes (`science-carbon-cycle-10mo` r1 y `science-climate-10mo` r1) se reportan como fallos según la §2.4 y no se completan. El análisis principal usa 34 pares y se acompaña de la sensibilidad con 30 pares y 10 objetivos. | Decisión `D-11` del plan de evidencia: completar los pares exigiría volver a `cec8273` y una regla de reintento fijada con los datos ya vistos. Si 34/36 basta para L3 se decide aparte. | No: posterior al análisis preliminar. |
| 2026-10-25 | 1.0 (sin cambio de diseño) | Rúbrica de expertos (§6.1): los 24 caminos que puntúan los expertos se **regeneran** en `main` (12 objetivos × 2 brazos × 1 repetición) con el arnés que ya guarda el contenido completo, en lugar de usar las salidas del A/B. | El arnés del A/B solo guardó estructura y extractos de 700 caracteres; el texto completo de esos caminos no existe. La muestra regenerada usa el mismo pipeline con los prompts vigentes (`skeleton-v1`, `node-v2`, `bundle-v1`) y no cambia las métricas técnicas de `E-13`. | Sí: antes de cualquier puntuación de expertos. |
| 2026-10-26 | 1.1 | Corrección de la medición de `P1` en el arnés y en el análisis, sin cambiar su definición de la §3.1: un nodo reparado dentro del bucle de validación deja de contar como primera pasada, y `P1` se agrega como proporción por objetivo, como fija el protocolo, en lugar de la mediana de valores 0/1. Con la medición corregida, esqueleto-primero pasa de 34/34 a 22/34 caminos de primera pasada; *one-shot* sigue en 7/34. Los análisis originales se conservan junto a los corregidos ([corrección](../data/results/ab_2026-10-22_first_pass_correction.md)). | El arnés marcaba un camino esqueleto-primero como de primera pasada si cada nodo se materializaba en un solo intento del trabajo, sin contar las reparaciones dentro de ese intento, mientras que *one-shot* sí las contaba; se detectó en la corrida de humo `R5` de la selección de modelos. Decisión `D-16` del plan de evidencia, ratificada por el tutor el 2026-11-10; la fila se registró el 2026-11-23. | No: posterior a la recolección y al análisis preliminar. |
| 2026-11-05 | 2.0 (borrador) | Se retiran `P5` y la §6.1; `RQ4.4` y `H3` quedan como no evaluadas. La evaluación con expertos pasa al [protocolo de revisión breve](EXPERT_REVIEW_PROTOCOL.md), exploratorio (L2), sobre el modelo seleccionado y sin comparación entre brazos. `P1`–`P4` no cambian. | El tutor indicó una revisión de 30 a 40 minutos; la v1.0 exige al menos 5 a 6 horas por experto. Además, la muestra no usa el formato vigente, sus esqueletos se aprobaron sin revisión humana y la diferencia de longitud entre brazos rompe el cegado (§1 del protocolo nuevo). | Sí para `P5`: ningún experto ha puntuado. No para `P1`–`P4`, que ya se recolectaron y no se alteran. |
| 2026-11-12 | Adenda A (borrador) | Se añade la §11: réplica exploratoria de `P1`–`P4` con `openai:gpt-6-luna`, el modelo elegido en la selección de modelos, en una muestra nueva. La comparación confirmatoria con `deepseek-flash` no cambia. | Decisión `D-27` del plan de evidencia: la comparación usó un solo modelo y su resultado no se generaliza; el autor pide comprobar si la dirección se mantiene con el modelo que usa el sistema. | Sí: antes de cualquier llamada de la réplica. |
| 2026-11-08 | 2.0 (borrador) | §6.2: la usabilidad pasa a un recorrido exploratorio con los dos expertos, en la misma sesión; `RNF-09` se informa como no evaluado con su población objetivo. | La propuesta no exige un estudio con docentes y no es posible reunir docentes no técnicos; el tutor acordó hacerlo con los expertos. | Sí |
| 2026-11-14 | Adenda B (borrador) | Se añade la §12: corrida confirmatoria con `openai:gpt-6-luna` de dos hipótesis direccionales tomadas de la réplica (`HB1`, primera pasada mayor; `HB2`, costo por camino sin descuento por caché menor con esqueleto-primero), con los *prompts* del A/B, sobre 12 objetivos nuevos sorteados con semilla fija y con el IC 97,5 % como regla de decisión. La v1.0 y la adenda A no cambian. | Decisión `D-30` del plan de evidencia: la réplica es exploratoria y sus hipótesis no se pueden confirmar con los mismos datos ni con los objetivos de los que salieron. | Sí: antes de cualquier llamada de la corrida. Una de las 12 destrezas (`M.4.1.18`) ya tenía un camino de demostración (§12.5). Ampliada el mismo día, también antes de cualquier llamada, con decisiones del autor: `M.4.1.18` se queda, declarada; regla de muestra incompleta aceptada; un 429 es reintentable; una salida inválida es un resultado y su costo es lo gastado en sus intentos (registrado por el arnés); `HB2` es «no concluyente» con menos de 12 objetivos con costo en ambos brazos. |
| 2026-11-23 | Adenda B (borrador) | §12.3: se agrega `SKELETON_PROMPT_VERSION=skeleton-v1` a la configuración y el «límite declarado» pasa a `node-v5` y `skeleton-v2`. En el código, `skeleton_prompt_version` entra en las claves que un reintento debe compartir con la corrida (`run_ab_evaluation.py`, `RETRY_CONFIG_KEYS`). | Una simulación sin llamadas (`--dry-run`) con los valores por defecto registró `node-v5` y `skeleton-v2`: sin la variable, la corrida no usaría el esqueleto del A/B. | Sí: antes de congelar y de cualquier llamada de la corrida. |
| 2026-11-24 | Adenda B (borrador) | §12.4 y §12.5: el autor revisa los 12 objetivos y cambia la redacción de tres (`math-quadratic-function-10mo`, `science-food-webs-8no`, `science-rock-cycle-10mo`) para que el verbo corresponda a su nivel de Bloom; ningún nivel cambia. SHA-256 nuevo `76dbb56d…`. §12.8: las variables comunes incluyen `SKELETON_PROMPT_VERSION=skeleton-v1`, que la fila anterior agregó a la §12.3 pero no a la §12.8. | Revisión del autor prevista en la §12.5; la omisión de la §12.8 se detectó al repetir la simulación. Recuperación y simulación repetidas sin llamadas, con el mismo resultado. | Sí: antes de congelar y de cualquier llamada de la corrida. |
| 2026-11-24 | Adenda B (borrador) | §12.4 y §12.5: el compañero aprueba los 12 objetivos sin cambios; el SHA-256 `76dbb56d…` queda como el valor de la corrida. | Revisión del compañero prevista en la §12.5. El archivo no se edita, ni siquiera su campo `status`, para conservar el hash aprobado. | Sí: antes de congelar y de cualquier llamada de la corrida. |
| 2026-11-24 | Adenda B | Congelación: el compañero y el tutor aprueban la adenda (§12); objetivos con SHA-256 `76dbb56d…`, variables de la §12.3 y semilla `20261116`. Desde aquí la adenda solo cambia con una fila en este registro. | Aprobación informada por el autor el 2026-11-24. Prerrequisitos de la §12.7 en la rama con sus pruebas (1 582 pruebas del backend en verde); recuperación y simulación repetidas sin llamadas el mismo día. | Sí: antes del humo y de la corrida. |
| 2026-12-04 | Adenda C (borrador) | Se añade la §13: análisis de sensibilidad prerregistrado de la corrida confirmatoria, con `bundle-v2`, el *prompt* *one-shot* con el bloque `CONTRATO DE SALIDA`, sobre los mismos 12 objetivos y con la misma configuración de la adenda B, semilla de calendario nueva (`20261204`), los contrastes `HC1` y `HC2` con la regla de lectura de la §12.2, el volumen por camino y una métrica diagnóstica de errores por tipo. Desde este día `bundle-v2` es el valor por defecto de `GENERATION_PROMPT_VERSION`: reproducir la v1.0 o las adendas A y B exige `GENERATION_PROMPT_VERSION=bundle-v1`, que el arnés registra y exige en los reintentos. La v1.0 y las adendas A y B no cambian. | En la revisión del 2026-12-04, el equipo, el compañero y el tutor detectaron que el brazo *one-shot* de las tres comparaciones solo recibía un ejemplo, mientras que el brazo esqueleto-primero recibía bloques de contrato con los valores enumerados; la mayoría de los fallos de primera pasada *one-shot* están en esos campos ([nota](../data/results/paridad_contrato_2026-12-04/README.md)). Decisión `D-34` del plan de evidencia. | Sí: antes de cualquier llamada de la corrida. Los resultados de la adenda B, sobre los mismos objetivos, ya se conocen (§13.4). |
| 2026-12-04 | Adenda C (congelada) | El equipo, el compañero y el tutor aprueban la §13 y el nivel de evidencia (`D-34`: el análisis de sensibilidad no eleva el nivel de `C-05` ni de `C-06`). Estado de la §13 y prerrequisito 5 actualizados. | Aprobación prevista en la §13. | Sí: antes de cualquier llamada, humo incluido. |

---

## 10. Estado

**Congelado en la v1.0 (v1.1 con la corrección de la medición de `P1`, §9); adenda B congelada el 2026-11-24; adenda C congelada el 2026-12-04; v2.0 y adenda A en borrador** (la v2.0 solo afecta a `P5` y a las §6.1 y §6.2; la adenda
A añade una réplica exploratoria, §11, la adenda B una corrida confirmatoria con objetivos nuevos, §12, y la adenda C
un análisis de sensibilidad de esa corrida con paridad del contrato de salida entre los brazos, §13). Habilita
la instrumentación del arnés y el análisis pareado. Los resultados confirmatorios se recolectarán en Fase 4 y se
registrarán en `data/results/`; el manuscrito los reportará en el capítulo 6 con las tablas `T-13`–`T-16` del
plan de evidencia.

---

## 11. Adenda A — réplica exploratoria con el modelo elegido (borrador)

- **Estado:** borrador del 2026-11-12, pendiente del visto bueno del tutor (`D-27`). Se congela antes de la primera
  llamada real; desde entonces solo cambia con una fila en el registro de la §9.
- **Naturaleza:** réplica **exploratoria** y conceptual. No reemplaza ni recalcula la comparación de la v1.0
  (`data/results/ab_2026-10-22/`), que sigue siendo el resultado pre-registrado.

### 11.1 Pregunta

`RQ4.6` (exploratoria): con el modelo que usa el sistema (`openai:gpt-6-luna`, elegido por la regla de la selección
de modelos), ¿se mantiene la dirección de las diferencias entre esqueleto-primero y *one-shot* en `P1`–`P4`?
Se esperan las mismas direcciones que en la §1 (`H1` a favor de esqueleto-primero; `H2` y `RQ4.3`, esqueleto-primero
mayor), pero ninguna se contrasta de forma confirmatoria.

### 11.2 Qué se mantiene

| Elemento | Valor |
| :--- | :--- |
| Objetivos | Los 12 del conjunto dorado `data/results/golden_set_2026-10-21.json` (SHA-256 `699720578469d7df516cac8aa3efe2cfe516e4b115485c938afd9497732406fc`). |
| Muestra | 12 objetivos × 3 repeticiones = 36 pares, 72 caminos (§2.3). |
| Calendario | Contrabalanceado por par con la misma semilla `20261020` (§2.2). |
| Métricas | `P1`–`P4` (§3.1), con la definición corregida de `P1` ([corrección](../data/results/ab_2026-10-22_first_pass_correction.md)); secundarias `S1`–`S8` (§3.2). |
| Análisis | §4: mediana por objetivo, diferencia pareada, bootstrap por conglomerados de objetivos con 10 000 remuestreos y semilla fija, sensibilidad con modelo mixto; mismo script versionado (`analyze_paired_evaluation.py`). |
| Fallos y reintentos | §2.4 y política del 2026-10-22: como máximo dos reintentos por par, solo por fallos de transporte o de decodificación; los fallos originales se conservan. Un par que no se completa se reporta como fallo. |
| Prompts | Los del A/B, byte a byte: `skeleton-v1`, `node-v1` y `bundle-v1`, con las huellas registradas para `cec8273` en el [manifiesto de prompts](../docs/04_llm_contracts/prompt_registry.json) (`0ec9dc22…`, `f2b8c1de…` y `986bd789…`). `node-v1` se restauró como versión seleccionable (`ac004e5`, rama `feature/replica-luna`); una prueba comprueba su huella. |
| Contexto | Mismo corpus de recuperación, instrucciones docentes vacías y mismos tipos de artefacto en ambos brazos. |
| Puertas | `D-01` (RNF-02 literal, módulo ≤ 60 s) y `D-02` (G5: tokens ≤ +20 % frente a *one-shot*) se aplican sin cambios. |

### 11.3 Qué cambia y por qué

| Elemento | v1.0 (2026-10-22) | Adenda A | Motivo |
| :--- | :--- | :--- | :--- |
| Modelo | `deepseek-flash` | `openai:gpt-6-luna` | Es la pregunta de la réplica. |
| Muestreo | Temperatura 0,2 enviada | Sin parámetros de muestreo (`SEND_SAMPLING_PARAMS=false`) | Igual que en la selección de modelos (`SM-D8`): no se fija una temperatura común entre proveedores. Se registran los parámetros enviados frente a los efectivos (`D-15`). |
| Cota de salida | `LLM_MAX_TOKENS` sin fijar | `LLM_MAX_TOKENS=40960` en todas las llamadas de ambos brazos | La cota del banco de selección (`SM-D3`); ninguna llamada de ese banco la alcanzó. |
| Costo | Precio de DeepSeek (§3.3) | Precio del catálogo del cliente para el modelo, vigente en el commit de la corrida | El costo sigue siendo una estimación, no una factura. |
| Código | `cec8273` | Un commit fijo con árbol limpio, registrado en el manifiesto | Incluye el registro de prompts con versión y SHA-256 por llamada (`R6`). |

**Consecuencia para la interpretación:** dentro de la réplica, los dos brazos comparten modelo, prompts y código, así
que la diferencia entre brazos es interpretable. Entre la réplica y la v1.0 los prompts son idénticos, pero cambian el
modelo, el muestreo, la cota de salida y el resto del código (el A/B se ejecutó además con el árbol sucio); la
comparación entre ambos estudios es descriptiva y atribuye las diferencias al modelo solo con esa salvedad.

### 11.4 Prerrequisitos (sin llamadas reales)

1. **Hecho (`ac004e5`):** `node-v1` seleccionable con `NODE_PROMPT_VERSION=node-v1`, derivado de `node-v2` sin
   `rich_content`; su huella coincide con la registrada para `cec8273`.
2. **Hecho (`ac004e5`):** `run_ab_evaluation.py` acepta `--model` (ID del catálogo), lo pasa a
   `manual_skeleton_first_eval.py` y exige la clave del proveedor de ese modelo. El manifiesto registra el modelo,
   el muestreo, las cotas, la versión del prompt de nodo y el contenido enriquecido; cada llamada registra versión y
   huella de su prompt. 1 224 pruebas aprobadas, sin llamadas reales.
3. **Hecho (2026-11-12):** `--dry-run --model openai:gpt-6-luna` con las variables de la §11.5 valida el conjunto dorado
   y produce los mismos 36 pares, en el mismo orden y con las mismas etiquetas de caché que el A/B.

### 11.5 Ejecución

1. **Humo** (con visto bueno del autor; no forma parte de la muestra): un par (`--max-pairs 1`) en un directorio
   `data/results/ab_luna_smoke_<fecha>/`, para verificar parámetros, cota y costo.
2. **Corrida:** los 36 pares en `data/results/ab_luna_<fecha>/`, con
   `SEND_SAMPLING_PARAMS=false RICH_CONTENT_ENABLED=false NODE_PROMPT_VERSION=node-v1 LLM_MAX_TOKENS=40960` y
   `--model openai:gpt-6-luna --seed 20261020`, desde un commit con árbol limpio.
3. **Tope de gasto:** USD 2. Estimación previa, no medida: en la selección de modelos, 36 caminos esqueleto-primero con
   este modelo costaron USD 0,1804 (mediana USD 0,005007 por camino, con `node-v3`); se espera menos de USD 0,5 para
   72 caminos. La duración esperada es de una a dos horas (mediana de 62,4 s por camino esqueleto-primero).
4. **Informe:** `REPORT.md` en el directorio de la corrida, con el análisis pareado y su sensibilidad.

### 11.6 Reporte en el manuscrito

- Capítulo 6: una subsección propia, después de la comparación confirmatoria, con la misma tabla de diferencias.
- Capítulo 7: la discusión de RQ4 dice si la dirección se mantuvo con un segundo modelo, con la redacción «de forma
  exploratoria»; si un intervalo cruza cero, «no se observó una diferencia concluyente» (§4).
- Capítulo 1 (sección de alcance) y capítulo 8: se reescribe la frase «la comparación de flujos usó un solo modelo»
  (marcador `% REESCRIBIR`) según el resultado.
- Plan de evidencia: nueva entrada de evidencia y ajuste de `C-05`/`C-06` sin subir su nivel por encima de lo que
  permite una réplica exploratoria.

### 11.7 Fuera de alcance

- No se completan ni se rehacen los dos pares faltantes de la v1.0.
- No se compara contra los prompts por bloques (`node-v4`); si el tutor prefiere medir el sistema tal como se
  entrega, eso es otra réplica y otra adenda.
- No se evalúa la calidad pedagógica de los caminos de la réplica.

---

## 12. Adenda B — corrida confirmatoria con el modelo elegido (congelada el 2026-11-24)

- **Estado:** **congelada el 2026-11-24**, con la aprobación del compañero y del tutor (informada por el autor ese día;
  `D-30`), en el commit que registra la congelación; la corrida sale de ese commit y su manifiesto lo registra. Antes
  era un borrador del 2026-11-14. El autor decidió el diseño el
  2026-11-14 (*prompts*, objetivos nuevos, métrica de costo primaria y nivel del intervalo). El texto de los 12
  objetivos es un borrador que el autor y el compañero revisan antes de fijarlo (§12.5); el autor lo revisó el
  2026-11-24 y el compañero lo aprobó sin cambios el mismo día. Falta la aprobación de la adenda por el compañero y el
  tutor. La adenda se congela antes de
  la primera llamada real, humo incluido; desde entonces solo cambia con una fila en el registro de la §9.
- **Naturaleza:** **confirmatoria** solo para las dos hipótesis de la §12.1. No reemplaza ni recalcula la comparación de
  la v1.0 (§1–§9) ni la réplica de la adenda A (§11), y sus datos no se combinan con los de esos estudios. No mide la
  calidad pedagógica ni el tiempo del docente.

### 12.1 Pregunta e hipótesis

`RQ4.7` (confirmatoria): con el modelo que usa el sistema (`openai:gpt-6-luna`) y con objetivos distintos de los que
originaron las hipótesis, ¿esqueleto-primero tiene mayor validez de primera pasada y menor costo por camino que
*one-shot*?

Las dos hipótesis salen de la réplica exploratoria (adenda A, `E-24`). Se escriben antes de correr y se contrastan en
objetivos nuevos (§12.5), así que la réplica no aporta datos a su contraste. Cada una es una diferencia pareada
`esqueleto-primero − one-shot` sobre las medianas por objetivo, como en la §4.

| ID | Hipótesis (dirección prevista) | Estadístico | Origen en la réplica |
| :--- | :--- | :--- | :--- |
| `HB1` | La validez de primera pasada (`P1`) es mayor con esqueleto-primero. | Por objetivo y brazo, proporción de sus repeticiones válidas en primera pasada (definición corregida de `P1`, [corrección](../data/results/ab_2026-10-22_first_pass_correction.md)); diferencia pareada por objetivo; mediana de las 12 diferencias. | 35/36 frente a 0/36; Δ +1,0, IC 95 % [+1,0, +1,0] ([`REPORT.md`](../data/results/ab_luna_2026-11-12_corrida2/REPORT.md) §2; [análisis pareado](../data/results/ab_luna_2026-11-12_paired_analysis.json)). |
| `HB2` | El costo por camino sin descuento por caché es menor con esqueleto-primero. | Por objetivo y brazo, mediana de sus repeticiones del costo por camino de la §12.2; diferencia pareada por objetivo; mediana de las 12 diferencias. | Δ −USD 0,001697, IC 95 % [−0,002448, −0,001111] ([nota de costo sin caché](../data/results/ab_luna_2026-11-12_cost_without_cache.md)); con descuento, Δ −USD 0,001295 [−0,002070, −0,000908]. |

Todo lo demás es secundario y descriptivo, sin lectura confirmatoria aunque su intervalo excluya el cero: *tokens* por
camino (`P2`), costo por 1 000 palabras (`P3`), latencia extremo a extremo (`P4`), costo por camino con descuento por
caché, costo por artefacto, `S1`–`S8`, el desglose por asignatura (descriptivo, `D-29`) y la sensibilidad con modelo
mixto de `P1` (§4, paso 4, con la especificación usada en la réplica). Se informan con IC 95 % como en la adenda A.
RNF-02 y las puertas `D-01` (G4) y `D-02` (G5) se informan como en la adenda A (§11.2), sin cambios.

### 12.2 Costo primario y regla de lectura

**Costo por camino sin descuento por caché.** Suma, sobre todas las llamadas del camino (en esqueleto-primero, el
esqueleto y todos los nodos; en ambos brazos, también los intentos de reparación), de los *tokens* de entrada por el
precio de entrada del catálogo más los *tokens* de salida, razonamiento incluido (§3.3), por el precio de salida,
dividida entre 10⁶. Todos los *tokens* de entrada se cobran al precio de entrada, también los servidos desde la caché
del proveedor. Los precios son los del catálogo del cliente para el modelo, vigentes en el commit de la corrida y
registrados en cada `results.json` (`input_cost_per_million_usd`, `output_cost_per_million_usd`; en la réplica, USD
0,10 y 0,50 por millón). Es la definición de la nota de costo de la réplica y la que usa el capítulo 6 para el A/B. El
costo con descuento por caché (el `cost_usd` del arnés, que cobra la entrada en caché a USD 0,01 por millón en la
réplica) se informa como sensibilidad.

**Intervalos.** *Bootstrap* por conglomerados de objetivos como en la §4: 10 000 remuestreos con reemplazo de los
objetivos, semilla `20261020` (la predeterminada de `analyze_paired_evaluation.py`, la misma de la v1.0 y de la
adenda A) e intervalo percentil de la mediana de las diferencias. El intervalo al **97,5 %** decide; el de 95 % se
informa para comparar con los estudios anteriores y no decide. Con dos hipótesis, la corrección de Bonferroni lleva el
5 % a un 2,5 % por contraste (intervalo bilateral al 97,5 %), y el error global queda en el 5 % como máximo. Como las
hipótesis son direccionales, la regla es conservadora: la probabilidad de confirmar por azar una dirección prevista es
como máximo de 1,25 % por hipótesis.

| Intervalo al 97,5 % | Veredicto |
| :--- | :--- |
| Excluye el cero en la dirección prevista (`HB1`: límite inferior > 0; `HB2`: límite superior < 0). | **Confirmada.** |
| Incluye el cero. | **No confirmada.** |
| Excluye el cero en sentido contrario al previsto. | **No confirmada**, con diferencia contraria a la prevista. |
| `HB1`: algún objetivo sin ningún par completo. `HB2`: menos de 12 objetivos con costo en ambos brazos (§12.6). | **No concluyente**, sea cual sea el intervalo. |

Si el intervalo al 95 % excluye el cero y el de 97,5 % no, la hipótesis es «no confirmada». Una diferencia contraria
no confirma la hipótesis opuesta, que no se registró; se informa con la misma prominencia que una confirmación (§4,
paso 6).

**Caso degenerado.** En la réplica, 11 de los 12 objetivos tuvieron una diferencia de `P1` de +1,0 y el restante de
+0,67, así que todas las medianas remuestreadas valieron +1,0 y el intervalo fue [+1,0, +1,0]. Un intervalo degenerado
que excluye el cero cuenta como confirmación según la regla, pero no mide precisión: indica que la mayoría de los
objetivos tuvo la misma diferencia. Se informa siempre junto con los conteos por brazo (x/36 frente a y/36), las
diferencias por objetivo y la sensibilidad con modelo mixto, y no se describe como un resultado exacto o seguro. Un
intervalo degenerado en el cero ([0,0, 0,0]) es «no confirmada».

**Redacción permitida en el manuscrito.** Las cifras se toman de los archivos de la corrida; nunca se usa
«significativo» (§4).

- Confirmada: «En la corrida confirmatoria con GPT6 Luna (n/36 pares, 12 objetivos distintos de los que originaron la
  hipótesis), esqueleto-primero tuvo mayor validez de primera pasada que la generación en una sola llamada (x/36 frente
  a y/36; Δ mediana por objetivo +d; IC 97,5 % [a, b]), como preveía la hipótesis registrada antes de la corrida.» Para
  `HB2`: «… costó menos por camino, sin descuento por caché (Δ mediana −USD d; IC 97,5 % [a, b]) …».
- No confirmada: «La corrida confirmatoria no confirmó que esqueleto-primero [tuviera mayor validez de primera pasada /
  costara menos por camino] (Δ mediana d; IC 97,5 % [a, b]); no se observó una diferencia concluyente.» Si el IC 95 %
  excluye el cero, puede añadirse: «el IC 95 % ([a′, b′]) excluye el cero, pero la regla registrada exige el de
  97,5 %».
- Contraria: «La corrida confirmatoria no confirmó la hipótesis: la diferencia fue contraria a la prevista
  (Δ mediana d; IC 97,5 % [a, b]).»
- No concluyente: «La corrida no permite una conclusión confirmatoria sobre [la hipótesis]: el objetivo [X] no tiene
  ningún par completo [para `HB2`: no tiene costo registrado en ambos brazos].» Las cifras se informan como
  descriptivas.

En los cuatro casos, el resultado de la réplica sigue siendo exploratorio y no se suma al de esta corrida.

### 12.3 Qué se mantiene respecto de la adenda A

| Elemento | Valor |
| :--- | :--- |
| Modelo y configuración | `openai:gpt-6-luna`; `SEND_SAMPLING_PARAMS=false`, `RICH_CONTENT_ENABLED=false`, `NODE_PROMPT_VERSION=node-v1`, `SKELETON_PROMPT_VERSION=skeleton-v1`, `LLM_MAX_TOKENS=40960` (§11.3, §11.5). `SKELETON_PROMPT_VERSION` se agregó el 2026-11-23, antes de congelar: en la réplica `skeleton-v1` era la única versión, pero desde el 2026-11-19 (`9f07132`) el valor por defecto es `skeleton-v2`. El manifiesto de la corrida registra las dos versiones y un reintento con otra versión se rechaza. |
| *Prompts* | Los del A/B, byte a byte: `skeleton-v1`, `node-v1` y `bundle-v1`, con las huellas del [manifiesto de prompts](../docs/04_llm_contracts/prompt_registry.json) (`0ec9dc22…`, `f2b8c1de…`, `986bd789…`). **Límite declarado:** el sistema usa hoy `node-v5` (bloques, ADR-018) y `skeleton-v2` (nodos de apoyo); el resultado vale para los *prompts* de la comparación, no para los que se entregan. |
| Tamaño de muestra | 12 objetivos × 3 repeticiones = 36 pares, 72 caminos; 6 de Matemática y 6 de Ciencias Naturales, 2 por grado y asignatura (§2.3). |
| Calendario | Contrabalanceado por par con `build_schedule` de `run_ab_evaluation.py` (§2.2): dos órdenes de un tipo y uno del otro por objetivo, 18 pares por orden, etiquetas `cold_expected`/`warm_expected`. |
| Métricas | `P1`–`P4` (§3.1), con la definición corregida de `P1`; secundarias `S1`–`S8` (§3.2). |
| Análisis | §4: mediana por objetivo, diferencia pareada, *bootstrap* por conglomerados con 10 000 remuestreos y semilla fija, sensibilidad con modelo mixto; scripts versionados `analyze_paired_evaluation.py` y `analyze_mixed_model.py`. |
| Fallos y reintentos | §2.4 y política del 2026-10-22 (§12.6). |
| Contexto | Instrucciones docentes vacías y mismos tipos de artefacto en ambos brazos; recuperación con `top_k=3`, asignatura y grado del objetivo. |
| Puertas | `D-01` y `D-02` sin cambios. |
| Tope de gasto | USD 2. |

### 12.4 Qué cambia y por qué

| Elemento | Adenda A (2026-11-12) | Adenda B | Motivo |
| :--- | :--- | :--- | :--- |
| Naturaleza | Exploratoria | Confirmatoria para `HB1` y `HB2` | `D-30`. |
| Objetivos | Los 12 de `golden_set_2026-10-21.json` | 12 nuevos, sorteados (§12.5): [`golden_set_confirmatorio_2026-11-14.json`](../data/results/golden_set_confirmatorio_2026-11-14.json), SHA-256 `76dbb56d505a6dc09c171174b29ee889f89ffa3a3881ca078fa48122f56bb4cf` (aprobado por el autor y el compañero el 2026-11-24; ver la nota bajo esta tabla) | Contrastar las hipótesis en objetivos de los que no salieron. |
| Corpus de recuperación | 13 entradas (7 de Matemática, 6 de Ciencias Naturales) en `6a7f5d0` | 30 entradas (16 y 14), las de la ampliación curricular (`D-25`) | Las destrezas sorteadas solo existen en el corpus ampliado. |
| Semilla del calendario | `20261020` | `20261116` | Calendario nuevo para objetivos nuevos. |
| Costo primario | Costo con descuento por caché (`cost_usd`); sin descuento, como nota posterior | Costo **sin** descuento por caché (§12.2); con descuento, como sensibilidad | Coherencia con el capítulo 6, que informa el A/B sin descuento. |
| Nivel del intervalo que decide | 95 % (sin lectura confirmatoria) | 97,5 %; el de 95 % solo para comparar | Dos contrastes con error global ≤ 5 % (§12.2). |
| Código | `6a7f5d0` | Un commit fijo con árbol limpio al iniciar, que incluya los prerrequisitos de la §12.7, registrado en el manifiesto | Los prerrequisitos cambian el análisis, no el arnés ni los *prompts*. |

El SHA-256 de la tabla corresponde al texto revisado por el autor el 2026-11-24 y aprobado sin cambios por el compañero
el mismo día (el del borrador del 2026-11-14 era
`88d43f6913aef840c05fd067c6388ef01fdc4ffcea066b4140375223aac4dcf5`). Es el valor que rige la corrida: desde ahora el
archivo no se edita. Su campo `status` conserva el texto anterior a la aprobación del compañero, para no cambiar el hash
que se aprobó; la aprobación consta aquí.

**Consecuencia para la interpretación:** dentro de la corrida, los dos brazos comparten modelo, *prompts*, corpus y
código, así que la diferencia entre brazos es interpretable. Entre esta corrida y la réplica cambian los objetivos, el
corpus y el código; la comparación entre ambas es descriptiva.

### 12.5 Objetivos: regla de sorteo y conjunto

**Regla, tal como se ejecutó el 2026-11-14.** Son elegibles las entradas de `seed_math_egb.json` y
`seed_science_egb.json` cuyo `curriculum_standard_code` no es el código de ningún objetivo de
`golden_set_2026-10-21.json`: 10 de Matemática (3 de 8.º, 5 de 9.º y 2 de 10.º) y 8 de Ciencias Naturales (3, 3 y 2).
Para cada asignatura (Matemática y después Ciencias Naturales) y grado (8.º, 9.º, 10.º), los códigos elegibles del
estrato se ordenan con orden natural (`M.4.1.39` antes que `M.4.1.50`; `M.4.2.6` antes que `M.4.2.15`) y se toma
`random.Random(20261114).sample(estrato, 2)`, con **un solo generador** para los seis estratos en ese orden. Los
estratos con exactamente dos códigos (10.º de ambas asignaturas) toman los dos; se llama igualmente a `sample` para
que el estado del generador sea reproducible. Se ejecutó una vez, con Python 3.14.9 y un script desechable fuera del
repositorio, y no se volvió a sortear. El bloque `draw` del conjunto registra los estratos y el resultado.

| Estrato | Elegibles (orden natural) | Sorteados (en el orden de `sample`) |
| :--- | :--- | :--- |
| Matemática, 8.º | `M.4.1.18`, `M.4.2.6`, `M.4.2.15` | `M.4.1.18`, `M.4.2.15` |
| Matemática, 9.º | `M.4.1.39`, `M.4.1.50`, `M.4.2.18`, `M.4.3.7`, `M.4.3.10` | `M.4.3.10`, `M.4.3.7` |
| Matemática, 10.º | `M.4.1.57`, `M.4.1.59` | ambos |
| Ciencias Naturales, 8.º | `CN.4.1.11`, `CN.4.3.3`, `CN.4.4.3` | `CN.4.1.11`, `CN.4.3.3` |
| Ciencias Naturales, 9.º | `CN.4.1.6`, `CN.4.3.5`, `CN.4.5.5` | `CN.4.1.6`, `CN.4.3.5` |
| Ciencias Naturales, 10.º | `CN.4.2.7`, `CN.4.4.17` | ambos |

**Conjunto (borrador).** Cada `learning_objective` se redactó solo a partir del fragmento del corpus (`content_text`,
`topic`, `key_concepts`), con el estilo y la longitud de los 12 originales. El nivel de Bloom se eligió para que la
distribución coincida con la del conjunto original: 7 Aplicar, 3 Analizar y 2 Comprender en total; en Matemática, 5
Aplicar y 1 Analizar; en Ciencias Naturales, 2 de cada uno. `rag_expectations` sigue la construcción del original:
`expected_codes` es el código del objetivo, `allowed_codes` son todos los códigos indexados de la asignatura y
`source_page` es la página de `official_source`. En la revisión pueden cambiar la redacción y el nivel de Bloom; las
destrezas no.

**Revisión del autor (2026-11-24).** Cambian tres oraciones para que el verbo corresponda al nivel de Bloom asignado,
sin cambiar ningún nivel ni la distribución: `math-quadratic-function-10mo` empezaba con «Reconocer» y no nombraba la
paridad, que la destreza sí nombra; `science-food-webs-8no` usaba «Diseñar», propio de Crear, con el nivel Aplicar; y
`science-rock-cycle-10mo` usaba «clasificar», propio de Comprender, con el nivel Analizar. Las nuevas oraciones son
«Analizar una función cuadrática en sus representaciones algebraica y gráfica para determinar su dominio, recorrido,
monotonía, paridad, vértice y máximo o mínimo.», «Usar modelos de cadenas y redes alimenticias para representar el flujo
de energía y determinar el rol de productores, consumidores y descomponedores en cada nivel trófico.» y «Analizar el
ciclo de las rocas para relacionar los procesos de formación de las rocas ígneas, sedimentarias y metamórficas con su
composición.». Las otras nueve no cambian. **Revisión del compañero (2026-11-24):** de acuerdo con los 12 objetivos tal como están, sin cambios de redacción ni de nivel y sin comentarios (página de revisión compartida, una respuesta por objetivo).

| `objective_id` | Destreza | Grado | Bloom |
| :--- | :--- | :--- | :--- |
| `math-rational-powers-8no` | `M.4.1.18`, potencias de números racionales | 8.º | Aplicar |
| `math-pythagorean-theorem-8no` | `M.4.2.15`, teorema de Pitágoras | 8.º | Aplicar |
| `math-counting-probability-9no` | `M.4.3.10`, técnicas de conteo y probabilidades | 9.º | Aplicar |
| `math-central-dispersion-9no` | `M.4.3.7`, medidas de tendencia central y de dispersión | 9.º | Aplicar |
| `math-quadratic-function-10mo` | `M.4.1.57`, función cuadrática | 10.º | Analizar |
| `math-quadratic-equations-10mo` | `M.4.1.59`, ecuación de segundo grado | 10.º | Aplicar |
| `science-food-webs-8no` | `CN.4.1.11`, flujo de energía en cadenas y redes alimenticias | 8.º | Aplicar |
| `science-velocity-8no` | `CN.4.3.3`, velocidad: dirección y rapidez | 8.º | Analizar |
| `science-cell-cycle-9no` | `CN.4.1.6`, ciclo celular: mitosis y meiosis | 9.º | Comprender |
| `science-balanced-forces-9no` | `CN.4.3.5`, fuerzas equilibradas y velocidad constante | 9.º | Aplicar |
| `science-viruses-10mo` | `CN.4.2.7`, virus: características, transmisión y prevención | 10.º | Comprender |
| `science-rock-cycle-10mo` | `CN.4.4.17`, formación y ciclo de las rocas | 10.º | Analizar |

El grado es el de la entrada del corpus: `M.4.1.18` conserva la secuencia del prototipo, como el conjunto original; las
otras once toman el primer grado cuyo texto escolar del MINEDUC de 2025 cita el código (`CE-D4` del
plan de ampliación curricular).

**Comprobaciones sin llamadas (2026-11-14).** `validate_golden_set` con el diseño fijo (`fixed_design=True`) acepta el
conjunto sin cambios de código. `snapshot_retrieval.py` sobre el borrador, con salida fuera del repositorio, recupera en
primer lugar el código esperado en 12 de 12 objetivos, también por puntuación sola, con un margen mínimo de 0,1807
sobre el mejor código no esperado; todos los códigos recuperados están dentro de `allowed_codes`. Con el texto revisado
del 2026-11-24 se repitieron las dos comprobaciones con el mismo resultado (12 de 12 y margen mínimo de 0,1807).

**Generaciones previas.** Antes del sorteo, el sistema no había generado caminos sobre 11 de las 12 destrezas: en
`data/results/` (en `main` y en las demás ramas del repositorio) sus códigos solo aparecen en la instantánea de
recuperación `retrieval_snapshot_2026-11-12_despues/`, que no llama a modelos, y la fase 4 del plan de ampliación
curricular, que las habría generado, no se ejecutó. La excepción es **`M.4.1.18`**: el camino de demostración de la
revisión con expertos (`expert_review_showcase_2026-11-11` y su copia `_video`, en la rama
`feature/expert-review-showcase`) se generó el 2026-11-11 con GPT6 Luna sobre el objetivo «Calcular potencias de
números racionales con exponentes enteros.», con el código de `20c5b90` (esqueleto `skeleton-v1`; el manifiesto no
registra la versión del *prompt* de nodo), y el protocolo de esa rama lo muestra en las sesiones con expertos.
Además, el fragmento `M.4.1.18` aparece como contexto recuperado, no como objetivo, en caminos de objetivos de 8.º del
conjunto original. Conforme a la regla, no se volvió a sortear. El equipo ya vio un camino sobre esa destreza, pero
con otros *prompts*, con ediciones del equipo y sin el brazo *one-shot*; las hipótesis no se derivaron de ese camino.
**Decisión del autor (2026-11-14):** `M.4.1.18` se queda en el conjunto, declarada, sin reemplazo.

### 12.6 Muestra, exclusiones y reintentos

- Rigen la §2.4 y la política del 2026-10-22: como máximo dos reintentos por par, solo por fallos de transporte
  (red, tiempo de espera, 5xx del proveedor), límite de tasa (HTTP 429) o decodificación JSON; los fallos originales se
  conservan. El SDK de OpenAI ya repite por su cuenta, dos veces, una llamada que recibe 429, 408, 409, un 5xx o un
  error de conexión, salvo que el proveedor pida esperar más de 120 s; el par solo falla si esos reintentos también
  fallan. El cliente de Gemini no repite. Los reintentos por par de esta política son aparte.
- Una generación que corrió y produjo una salida inválida (el bucle del sistema agotó sus reparaciones, o la salida no
  pasó la validación final) es un **resultado**, no un fallo del par: el par cuenta como completo, no se reintenta y el
  brazo fallido vale 0 en `P1`. Su costo es lo que se gastó en todas sus llamadas, reparaciones incluidas (en
  esqueleto-primero, el esqueleto y cada nodo intentado, también los de una materialización parcial), con y sin
  descuento por caché; el arnés lo registra en `failed_arm_usage`. Las demás métricas continuas de ese par (*tokens*,
  tiempos, palabras) quedan sin valor en ambos brazos.
- Si un par mezcla un brazo con salida inválida y otro con fallo de transporte, se trata como fallo de validez: no se
  reintenta, para no dar una segunda oportunidad al brazo inválido (§2.4).
- Un par que no se completa tras los reintentos se reporta como fallo y **no se reemplaza** ni se repite fuera de la
  política. No se excluye ningún par ni objetivo después de ver resultados; los valores atípicos se conservan.
- Si se completan menos de 36 pares (regla aceptada por el autor el 2026-11-14), el análisis se hace con los pares
  completos y se informa el faltante por objetivo. `HB1` usa todos los objetivos con al menos un par completo; si algún
  objetivo queda sin ninguno, `HB1` es «no concluyente» (§12.2). `HB2` es «no concluyente» si menos de 12 objetivos
  tienen un valor de costo en ambos brazos; con el registro de `failed_arm_usage`, eso solo ocurre con pares faltantes
  o con archivos sin ese registro. Un objetivo con uno o dos pares completos entra con la mediana de los que tenga. El
  criterio de `confirmatory_ready` de los scripts (al menos 10 objetivos) es más laxo y no rige
  esta adenda.

### 12.7 Prerrequisitos (sin llamadas reales)

Ya existían: en `run_ab_evaluation.py`, `--golden-set`, `--seed`, `--model`, `--max-pairs`, la validación del diseño
fijo y la simulación sin llamadas; en `analyze_paired_evaluation.py`, `--seed` (predeterminada `20261020`) y `--runs`;
en `analyze_mixed_model.py`, `--selection`. Los siete prerrequisitos están **hechos** (2026-11-14, rama
`docs/adenda-b-confirmatoria`), con pruebas sin llamadas reales en `tests/unit/test_eval_analysis.py` y
`tests/unit/test_ab_evaluation.py`, y el registro de brazos fallidos (punto 7) con pruebas en
`tests/unit/test_failed_arm_usage.py`:

1. **Hecho. Costo sin descuento por caché.** `no_cache_cost` y la clave `cost_usd_no_cache` en `_normalized`
   (`analyze_paired_evaluation.py`), con la fórmula de la §12.2, a partir de `comparison.<brazo>.prompt_tokens` y
   `completion_tokens` (o de las métricas del esqueleto, los totales de la materialización y las métricas del
   *one-shot* si falta ese bloque) y de los precios de `config`; sin redondeo por camino, como la nota de costo.
   `cost_usd` no cambia y la métrica no entra en la salida predeterminada (`--no-cache-cost` o `--addendum-b`). Pruebas:
   valor calculado a mano, reconstrucción sin bloque de comparación, ausencia de precios o *tokens*, y reproducción de
   la nota sobre los 36 pares reales de la réplica: Δ −0,001697, IC 95 % [−0,002448, −0,001111].
2. **Hecho. Intervalo al 97,5 %.** `bootstrap_median_ci(..., level=0.95)` y `summarize(..., extra_levels=(0.975,))`, que
   añade `ci975_low`/`ci975_high` calculados sobre los mismos remuestreos; `--extra-ci-level 0.975` en la línea de
   órdenes. Índices: inferior `medianas[int(α·B)]` y superior `medianas[int((1 − α)·B) − 1]`, con α = (1 − nivel)/2 y
   los productos redondeados antes de truncar, para que el 95 % conserve exactamente las posiciones 250 y 9 749; al
   97,5 %, 125 y 9 874. Pruebas: posiciones del 95 %, el 97,5 % contiene al 95 %, nivel inválido rechazado, salida
   sin claves nuevas cuando no se pide, y la salida predeterminada sobre la réplica igual, byte a byte, a
   `ab_luna_2026-11-12_paired_analysis.json`.
3. **Hecho. Veredicto.** `hypothesis_verdict` aplica la tabla de la §12.2 (con la marca `degenerate` para límites
   iguales) y `addendum_b_reading` la aplica a `HB1` (`path_first_pass`, > 0) y `HB2` (`cost_usd_no_cache`, < 0), con
   las reglas de la §12.6: `HB1` es «no concluyente» si algún objetivo del calendario no tiene ningún par completo, y
   `HB2` si menos objetivos que los del calendario tienen costo en ambos brazos. La
   lectura es opcional (`--addendum-b`, que exige `--run-dir`); sin ella, el análisis de la v1.0 o de la réplica no
   cambia. Pruebas: los cuatro veredictos, los dos casos degenerados ([1,0, 1,0] y [0,0, 0,0]), dirección inválida,
   objetivo sin pares, objetivo con pares pero sin costo (solo `HB2` queda sin concluir) y diferencia contraria.
4. **Hecho. Selección desde el manifiesto.** `select_pairs(run_dir)` lee `manifest.json` (corrida original en `runs`
   y reintentos en `retries`) y resuelve cada `results.json` dentro del directorio de la corrida con los dos últimos
   componentes de `output_dir`, porque el manifiesto guarda rutas absolutas de la máquina que corrió. Por par del
   calendario, en su orden, usa el primer intento completo; conserva los intentos fallidos en `failures`, con su tipo
   (`classify_attempt`: `transport`, `validity` u `other`), y deja en `missing_pairs` los pares sin intento completo.
   `classify_attempt` mira cada brazo fallido: `validity` si su bucle agotó las reparaciones o su salida no validó;
   `transport` si todos los errores que propagaron desde el cliente (`failed_arm_usage.call_errors`, o el mensaje del
   brazo en archivos sin ese registro) son de transporte, 429 o decodificación (`RateLimitError` y «Error code: 429» del
   SDK de OpenAI; «Client error '429 Too Many Requests'» o «Server error '5xx …'» de `httpx` en Gemini). En un archivo
   antiguo de Gemini el mensaje solo dice `HTTPStatusError` y el fallo queda como `other`.
   `--run-dir` y `--selection-output` en la línea de órdenes; `load_selection` carga los pares y aplica la §12.6 a los
   pares con un brazo fallido (costo desde `failed_arm_usage`; sin ese registro, sin costo). La salida dice cuántos
   pares tuvieron un brazo fallido y cuántos de ellos tienen costo. Pruebas: reintento exitoso usado y fallo original
   conservado, par con reintentos agotados en faltantes, fallo de validez, rutas de otra
   máquina, y reproducción exacta de `ab_luna_2026-11-12_paired_selection.json` (mismos 36 pares, en el mismo orden, con
   el mismo calendario y los mismos `results.json`). La selección no lee el formato de reintentos del A/B de la v1.0,
   que usó directorios aparte con `retry_manifest.json`.
5. **Hecho. Reintento de pares.** `--retry-failed <directorio>` en `run_ab_evaluation.py` (`retry_plan`,
   `retry_failed`): repite solo los pares cuyo último intento es un fallo de transporte, 429 o decodificación, como
   máximo dos veces por par, en `<objetivo>/run_<n>_retry_<k>/` dentro del mismo directorio; añade cada reintento a
   `retries` del manifiesto sin tocar `runs` ni los resultados originales; se niega si el directorio del reintento ya
   tiene contenido o si el modelo, el muestreo, la cota, el *prompt* de nodo o el contenido enriquecido difieren de la
   corrida. Sin `--execute` solo muestra el plan. Una invocación es una ronda. Pruebas (arnés falso y `tmp_path`):
   solo se repiten los fallos de transporte (también un 429), segunda ronda en directorio nuevo y tope de dos,
   simulación sin cambios,
   negativa a sobrescribir, configuración distinta, manifiesto ausente o de simulación, y paso por `main`.
6. **Hecho. Simulación.** `--dry-run` con el conjunto confirmado en `f9f41a1` (SHA-256 `88d43f69…`), `--seed 20261116`,
   `--model openai:gpt-6-luna` y las variables de la §12.3, repetida el 2026-11-14 tras los cambios: 36 pares, 18 por
   orden, 12 objetivos, calendario idéntico al de la primera simulación y configuración del manifiesto igual a la de la
   réplica; sin llamadas reales. Se repite con el conjunto aprobado si su texto cambia. **Repetida el 2026-11-24** con el
   texto revisado por el autor (SHA-256 `76dbb56d…`) y las variables de la §12.3: 36 pares, 18 por orden, 12 objetivos;
   el manifiesto registra `node-v1`, `skeleton-v1`, sin parámetros de muestreo, 40 960 *tokens* y `openai:gpt-6-luna`.

7. **Hecho. Uso de los brazos fallidos.** El servicio de generación no conserva los intentos de un brazo que termina
   en fallo: el enrutador de niveles solo guarda el tipo de la excepción. El arnés (`manual_skeleton_first_eval.py`)
   envuelve cada cliente de texto en `RecordingTextClient`, que anota en un `UsageLedger` los *tokens*, la caché y el
   costo de cada llamada por brazo, también las respuestas mal formadas y los errores que propagan, y
   `attach_failed_arm_usage` añade `failed_arm_usage` solo al bloque de un brazo con `ok` falso. Un brazo exitoso no
   cambia: un `results.json` exitoso de la réplica queda igual byte a byte. No se tocó código de `src/`. Pruebas con
   clientes falsos: *one-shot* fallido, esqueleto fallido, nodo fallido tras otro completo (cuenta el esqueleto, el
   nodo completo y los tres intentos del fallido), ambos brazos fallidos, error de transporte, envoltorio transparente
   y brazos exitosos u omitidos sin cambios.

Las puertas G4 y G5 y el desglose por asignatura se calcularon en la réplica sin script versionado; un script para
ellos es deseable, no obligatorio, porque son descriptivos.

### 12.8 Ejecución

Las órdenes se lanzan desde `prototypes/reference_implementation`, con el `.env` del prototipo y estas variables en
todas: `SEND_SAMPLING_PARAMS=false RICH_CONTENT_ENABLED=false NODE_PROMPT_VERSION=node-v1 SKELETON_PROMPT_VERSION=skeleton-v1 LLM_MAX_TOKENS=40960`.

1. **Hecho (2026-11-24). Congelamiento:** el compañero y el tutor aprueban la adenda; el autor y el compañero aprueban los objetivos; se
   registra el SHA-256 final (§12.4); los prerrequisitos se fusionan con sus pruebas, y la corrida sale de un commit con
   árbol limpio.
2. **Humo** (con visto bueno del autor; no forma parte de la muestra): para verificar parámetros, cota y costo. Solo
   puede detener la corrida por un problema técnico; no cambia hipótesis, muestra ni análisis.

   ```bash
   ../../.venv/bin/python scripts/run_ab_evaluation.py --execute --max-pairs 1 \
       --golden-set ../../data/results/golden_set_confirmatorio_2026-11-14.json \
       --model openai:gpt-6-luna --seed 20261116 \
       --output-dir ../../data/results/ab_luna_confirmatoria_smoke_<fecha>
   ```

3. **Corrida** de los 36 pares:

   ```bash
   ../../.venv/bin/python scripts/run_ab_evaluation.py --execute \
       --golden-set ../../data/results/golden_set_confirmatorio_2026-11-14.json \
       --model openai:gpt-6-luna --seed 20261116 \
       --output-dir ../../data/results/ab_luna_confirmatoria_<fecha>
   ```

4. **Reintentos**, solo si algún par falla por transporte, 429 o decodificación (política del 2026-10-22; un par
   con salida inválida no se reintenta): primero sin `--execute` para ver el plan; luego
   una ronda con `--execute` y, si quedan fallos de transporte, una segunda ronda con la misma orden.

   ```bash
   ../../.venv/bin/python scripts/run_ab_evaluation.py --retry-failed ../../data/results/ab_luna_confirmatoria_<fecha> \
       --model openai:gpt-6-luna
   ../../.venv/bin/python scripts/run_ab_evaluation.py --retry-failed ../../data/results/ab_luna_confirmatoria_<fecha> \
       --model openai:gpt-6-luna --execute
   ```

5. **Tope de gasto:** USD 2. Base medida en la réplica: USD 0,353579 por los 36 pares (72 caminos) y una ventana de
   99,5 min; el humo costó USD 0,0082 y 115 s. Los objetivos nuevos pueden producir caminos de otra longitud, así que la
   estimación es aproximada; se espera menos de USD 1 en total.
6. **Calendario:** la corrida no se lanza durante una sesión de la revisión con expertos (la presencial del
   2026-11-16 y la segunda, remota), porque ambas usan la misma cuenta del proveedor. Solo se inicia si su duración
   prevista, con margen (unas 3 h), termina antes de la sesión siguiente.
7. **Análisis** con la lectura de la adenda B (semilla `20261020`, predeterminada) y sensibilidad con modelo mixto sobre
   la misma selección:

   ```bash
   ../../.venv/bin/python scripts/analyze_paired_evaluation.py \
       --run-dir ../../data/results/ab_luna_confirmatoria_<fecha> --addendum-b \
       --selection-output ../../data/results/ab_luna_confirmatoria_<fecha>_paired_selection.json \
       --output ../../data/results/ab_luna_confirmatoria_<fecha>_paired_analysis.json
   ../../.venv/bin/python scripts/analyze_mixed_model.py \
       --selection ../../data/results/ab_luna_confirmatoria_<fecha>_paired_selection.json \
       --output ../../data/results/ab_luna_confirmatoria_<fecha>_mixed_model/primary_36_pairs.json
   ```

8. **Informe:** `REPORT.md` en el directorio de la corrida con el veredicto de cada hipótesis, los intervalos al 97,5 %
   y al 95 %, los pares con un brazo fallido (y cuántos tienen costo registrado), los intentos fallidos conservados, las
   secundarias y las desviaciones.

### 12.9 Reporte en el manuscrito y en el plan de evidencia

- Plan de evidencia: entrada de evidencia nueva para la corrida; en `C-06` (`HB1`) y `C-05` (`HB2`), la redacción
  permitida de la §12.2 según el veredicto, con el nivel que corresponda a un resultado confirmatorio con el modelo que
  usa la arquitectura; `D-30` se cierra. Una tabla nueva (p. ej. `T-22`) con la misma estructura que `T-20`, con
  ambos intervalos y el veredicto.
- Capítulo 6: una subsección después de la réplica. Capítulos 7 y 8: la conclusión de RQ4 con el modelo elegido, con
  el límite de la §12.3 (*prompt* de nodo de la comparación, no `node-v4`). Capítulo 3: la regla de sorteo y la
  semilla. Anexo C: las hipótesis, la regla de lectura y las desviaciones.

### 12.10 Fuera de alcance

- No se mide la calidad pedagógica ni el tiempo del docente, y no se compara con `node-v4`.
- No se reabren ni se recalculan la v1.0 ni la adenda A.
- No se afirma nada de Ciencias Naturales ni de Matemática por separado (`D-29`).
- No se usa la corrida para elegir modelo ni *prompts*.

---

## 13. Adenda C — paridad del contrato de salida entre los brazos (congelada)

- **Estado:** **congelada el 2026-12-04**, antes de cualquier llamada real (humo incluido), con la aprobación del
  equipo, el compañero y el tutor del texto y del nivel de evidencia (`D-34`). El equipo detectó la asimetría en la
  revisión del 2026-12-04 con el compañero y el tutor y acordó repetir la comparación con un *prompt* *one-shot* que
  reciba la misma información del contrato. Desde el congelamiento solo cambia con una fila en el registro de la §9.
- **Naturaleza:** **análisis de sensibilidad prerregistrado** de la corrida confirmatoria de la adenda B (`E-26`). No
  es un estudio sobre objetivos inéditos: usa los 12 objetivos de la adenda B, cuyos resultados el equipo ya conoce.
  Pregunta si la diferencia entre los flujos se mantiene cuando lo único que cambia es la información del contrato
  que recibe el brazo *one-shot*. No reemplaza ni recalcula la v1.0 ni las adendas A y B, y sus datos no se combinan
  con los de esos estudios. No mide la calidad pedagógica ni el tiempo del docente.

### 13.1 Motivo

En las tres comparaciones de flujos (v1.0, adenda A y adenda B), los dos brazos no recibieron la misma información
del contrato de salida ([nota de la asimetría](../data/results/paridad_contrato_2026-12-04/README.md)):

- **Esqueleto-primero** (`skeleton-v1`, `node-v1`): bloques `CONTRATO DE SALIDA` con los valores enumerados de
  `node_type`, `edge_type`, `artifact_type`, `bloom_level`, `trigger_condition.operator` y `feedback_category`, y los
  campos `concept_key` y `text_content`.
- ***One-shot*** (`bundle-v1`): solo la frase «conforme al esquema LearningPathBundle» y un ejemplo de matemáticas
  con dos nodos. Ningún brazo recibió el JSON Schema; los dos usaron el modo JSON del proveedor, que no impone el
  esquema. La reconstrucción de los *prompts* del A/B (46/46 con el mismo SHA-256) lo confirma.

En la corrida confirmatoria (`E-26`), los 34 primeros intentos *one-shot* fallidos con errores registrados tienen al
menos un valor fuera de los enumerados (19 de ellos, solo errores de ese tipo); en la réplica (`E-24`), 36 de 36. La
diferencia de `P1` que confirmó `HB1` (36/36 frente a 1/36) mezcla así el efecto del flujo con el de la información
del *prompt*. `HB2` también queda afectada, porque el costo *one-shot* incluye los intentos de reparación que esos
errores provocan.

### 13.2 Pregunta, hipótesis y métricas

`RQ4.8` (sensibilidad prerregistrada de `RQ4.7`): con el modelo que usa el sistema (`openai:gpt-6-luna`), los
objetivos de la adenda B y la misma información del contrato en los dos brazos, ¿esqueleto-primero mantiene mayor
validez de primera pasada y menor costo por camino que *one-shot*?

| ID | Contraste principal (dirección prevista) | Estadístico |
| :--- | :--- | :--- |
| `HC1` | La validez de primera pasada (`P1`) es mayor con esqueleto-primero. | El de `HB1` (§12.1): proporción por objetivo y brazo con la definición corregida de `P1`, diferencia pareada por objetivo y mediana de las 12 diferencias. |
| `HC2` | El costo por camino sin descuento por caché es menor con esqueleto-primero. | El de `HB2` (§12.1 y §12.2). |

Las direcciones son las de la adenda B y se registran antes de correr. **Regla de lectura:** la de la §12.2 sin
cambios: decide el IC 97,5 % (Bonferroni para dos contrastes) por *bootstrap* de objetivos, con 10 000 remuestreos y
semilla de análisis `20261020`; rigen la tabla de veredictos, el caso degenerado y la regla de «no concluyente» de la
§12.6. El script la aplica con `--addendum-b`, que rotula `HB1` y `HB2`; en esta adenda esos rótulos se leen como
`HC1` y `HC2`. Por la naturaleza de la adenda, los veredictos se informan como resultado de sensibilidad, no como una
confirmación nueva (§13.7).

**Descriptivas, con IC 95 %** y sin lectura de contraste aunque excluyan el cero, las mismas filas de la tabla de la
corrida confirmatoria en el manuscrito (`T-22`) más el volumen:

- *tokens* por camino (`P2`), latencia extremo a extremo (`P4`), costo por camino con descuento por caché, costo por
  1 000 palabras (`P3`) y costo por artefacto;
- palabras y artefactos por camino (`--volume-metrics`);
- sensibilidad de `P1` con modelo lineal mixto (intercepto aleatorio por objetivo), con la especificación de la
  adenda B (`analyze_mixed_model.py`);
- `S1`–`S8`, RNF-02 y las puertas `D-01` y `D-02`, como en la adenda B; el desglose por asignatura es descriptivo
  (`D-29`).

**Métrica diagnóstica** (descriptiva, prerregistrada): en cada primer intento *one-shot* fallido, los errores de
validación se clasifican en valores fuera de los enumerados del contrato y otros errores de esquema o de Pydantic
(campos obligatorios incluidos), con `scripts/analyze_contract_parity.py` (`errors_by_kind`,
`failed_first_attempts_with_an_enum_error`, `failed_first_attempts_only_enum_errors`). Se informa para esta corrida
y para la de la adenda B. Muestra si `bundle-v2` eliminó los errores de enumerados y qué errores quedan. El arnés
guarda como máximo 10 errores por intento; se informa cuántos intentos llegan a ese límite.

**Cambio del brazo *one-shot*** entre la adenda B (`bundle-v1`) y esta corrida (`bundle-v2`), objetivo por objetivo:
descriptivo. No es una comparación pareada válida (corridas de días distintos) y no lleva intervalo.

### 13.3 Qué se mantiene respecto de la adenda B

| Elemento | Valor |
| :--- | :--- |
| Brazos | Los dos, pareados en la misma ejecución: esqueleto-primero con `skeleton-v1` y `node-v1` (byte a byte, `0ec9dc22…`, `f2b8c1de…`) frente a *one-shot*. Así ninguna diferencia del proveedor entre días separa a los brazos. |
| Modelo y configuración | `openai:gpt-6-luna`; `SEND_SAMPLING_PARAMS=false`, `RICH_CONTENT_ENABLED=false`, `NODE_PROMPT_VERSION=node-v1`, `SKELETON_PROMPT_VERSION=skeleton-v1`, `LLM_MAX_TOKENS=40960` (§12.3). |
| Objetivos | Los 12 de la adenda B: [`golden_set_confirmatorio_2026-11-14.json`](../data/results/golden_set_confirmatorio_2026-11-14.json), SHA-256 `76dbb56d505a6dc09c171174b29ee889f89ffa3a3881ca078fa48122f56bb4cf`; 3 repeticiones, 36 pares. |
| Corpus de recuperación | El de la adenda B (30 entradas). |
| Diseño del calendario | `build_schedule` de `run_ab_evaluation.py`: contrabalanceado por par, dos órdenes de un tipo y uno del otro por objetivo, 18 pares por orden, etiquetas `cold_expected`/`warm_expected`. |
| Contrastes, fallos y reintentos | §12.1, §12.2 y §12.6, con los scripts `analyze_paired_evaluation.py` y `analyze_mixed_model.py`. |
| Tope de gasto | USD 2. |

### 13.4 Qué cambia y por qué

| Elemento | Adenda B | Adenda C | Motivo |
| :--- | :--- | :--- | :--- |
| *Prompt* *one-shot* | `bundle-v1` (`986bd789…`) | `bundle-v2` (`a047d5b1…`): `bundle-v1` más un bloque `CONTRATO DE SALIDA` con los enumerados y campos obligatorios de `LearningPathBundle` | Paridad de información (§13.1). |
| Variable nueva | — | `GENERATION_PROMPT_VERSION=bundle-v2`, registrada en el manifiesto como `generation_prompt_version`; un reintento con otra versión se rechaza | Reproducibilidad; desde el 2026-12-04 `bundle-v2` es además el valor por defecto. |
| Naturaleza | Confirmatoria, objetivos nuevos | Sensibilidad prerregistrada, objetivos de la adenda B | Los objetivos ya eran conocidos; se declara para que no se presente como un estudio sobre objetivos inéditos. |
| Semilla del calendario | `20261116` | **`20261204`**, documentada antes de correr: misma regla de contrabalanceo, orden nuevo (24 de los 36 pares conservan el orden de la adenda B) | Orden aleatorizado nuevo para la ejecución nueva. La semilla del análisis (`20261020`) no cambia. |
| Métricas | §12.1 | Además, palabras y artefactos por camino y la métrica diagnóstica (§13.2) | Volumen de la tabla de resultados y prueba directa del efecto del bloque. |
| Integridad | Sin `SHA256SUMS` | `SHA256SUMS` del directorio de la corrida (§13.6) | Integridad de los datos, como en el A/B de la v1.0. |
| Código | `8b4934a` | Un commit con árbol limpio, hecho antes de la primera llamada, que incluya esta adenda y los prerrequisitos de la §13.5; el manifiesto debe registrar `dirty: false` | Evitar el `dirty: true` de la comparación de la v1.0. |

**Cambio quirúrgico del *prompt*.** `bundle-v2` agrega solo el bloque de contrato al final del mensaje de sistema.
No cambian las reglas pedagógicas (1 a 5, incluida la regla 5 de formato), el ejemplo *few-shot*, el mensaje de
usuario con el contexto recuperado ni los validadores, y no se agregan bloques tipados (ADR-014) ni reglas nuevas. Una
prueba (`tests/unit/test_generation_prompt_contract.py`) comprueba que `bundle-v2` es `bundle-v1` más el bloque y nada
más; que los enumerados del bloque coinciden con el JSON Schema y con los modelos Pydantic; que el bloque nombra todos
los campos obligatorios y ninguno ajeno al esquema; que enumera todos los valores que enumeran `skeleton-v1` y
`node-v1`; y que lo único que agrega son los enumerados de `curriculum_metadata`, que en esqueleto-primero completa
el servidor. El bloque usa la misma forma que los de esos dos *prompts* (valores con «|», ejemplos de estructura y la
cota de 10 caracteres de `text_content`). Ningún brazo usa un modo estricto de esquema del proveedor: el brazo
esqueleto-primero no lo usa y el [protocolo de selección de modelos](MODEL_SELECTION_PROTOCOL.md) (§2.2) lo excluye.

**Diferencias que se mantienen.** La adenda solo iguala el bloque de contrato; estas diferencias siguen y se
declaran en el informe:

- *Propias del flujo:* el brazo *one-shot* escribe `curriculum_metadata`, `bundle_id` y `version`, que en
  esqueleto-primero arma el servidor, y genera todo el camino en una sola respuesta. Son parte de lo que se compara.
- *Validadores:* el *one-shot* se valida solo contra el JSON Schema y Pydantic (`SyntacticValidator`); el brazo
  esqueleto-primero pasa además por `SkeletonValidator` (grafo e identificadores, Bloom, cobertura de tipos,
  `concept_key`) y `NodeArtifactValidator` (opciones y distractores, marcadores de las plantillas, pistas). Las reglas
  que esos validadores exigen están escritas en las reglas numeradas de `skeleton-v1` y `node-v1`, no en su bloque de
  contrato, y no se agregan a `bundle-v2` porque el *one-shot* no las valida. Esta diferencia hace más estricta la
  primera pasada de esqueleto-primero: favorece al *one-shot* en `P1`.
- *Ejemplo few-shot:* no cambia. El de `bundle-v1` muestra solo nodos `STANDARD` y una arista `PREREQUISITE`; el de
  `skeleton-v1` muestra además un nodo `REMEDIATION` y una arista `REMEDIATION_BRANCH` con `trigger_condition`. Con
  el bloque, los dos brazos reciben la lista completa de valores, pero no los mismos ejemplos de uso.
- *Remisión al contrato:* las reglas de formato de `skeleton-v1` (8) y `node-v1` (10) dicen «conforme al contrato
  SkeletonProposal/NodeArtifactsPayload»; la regla 5 de `bundle-v2` conserva el texto de `bundle-v1` («que cumpla con
  la estructura de LearningPathBundle») por la regla del cambio quirúrgico, y el bloque va inmediatamente después.

**Consecuencia para la interpretación.** Dentro de la corrida, los dos brazos comparten modelo, objetivos, corpus,
código e información del contrato, así que la diferencia entre brazos es interpretable. Como los objetivos y los
*prompts* del brazo esqueleto-primero son los de la adenda B, la corrida no es independiente de `E-26`: mide la
sensibilidad de ese resultado al cambio del *prompt* *one-shot*. El nivel de evidencia se decide con `D-34` antes de
congelar.

### 13.5 Prerrequisitos (sin llamadas reales)

1. **Hecho (2026-12-04). `bundle-v2`** en `llm/prompt_templates.py`, con huella en el
   [manifiesto de prompts](../docs/04_llm_contracts/prompt_registry.json) (ADR-012); `bundle-v1` se conserva byte a
   byte y seleccionable (su huella, `986bd789…`, la comprueba la prueba del contrato). Pruebas de contrato y paridad en
   `tests/unit/test_generation_prompt_contract.py`; las pruebas del registro (`test_prompt_registry.py`) pasan.
2. **Hecho (2026-12-04). Selección y registro de la versión.** `GENERATION_PROMPT_VERSION` en la configuración; la
   ruta *one-shot*, el servicio de generación (métricas `prompt_version` y `prompt_sha256`) y el arnés usan la versión
   configurada; el manifiesto de `run_ab_evaluation.py` la registra y `generation_prompt_version` entra en las claves
   que un reintento debe compartir con la corrida (un manifiesto anterior sin la clave se lee como `bundle-v1`).
   Pruebas en `test_ab_evaluation.py`, `test_prompt_registry.py` y `test_generation_prompt_contract.py`.
3. **Hecho (2026-12-04). Métricas nuevas.** `--volume-metrics` en `analyze_paired_evaluation.py` (palabras y
   artefactos por camino, fuera de la salida predeterminada y sin valor en los pares con un brazo fallido, §12.6) y la
   clasificación por tipo de error en `scripts/analyze_contract_parity.py`. Pruebas en `test_eval_analysis.py` y
   `test_contract_parity_analysis.py`; la salida predeterminada del análisis sigue igual byte a byte a la de la réplica.
4. **Hecho (2026-12-04). Simulación** (`--dry-run`) con el conjunto de la adenda B, `--seed 20261204`,
   `--model openai:gpt-6-luna` y las variables de la §13.6: 36 pares, 18 por orden, 2 + 1 órdenes por objetivo, 12
   objetivos, 12 `cold_expected` y 24 `warm_expected`; el primer par es `math-rational-powers-8no` r1 con
   `baseline_first`. El manifiesto registra `node-v1`, `skeleton-v1`, `bundle-v2`, sin parámetros de muestreo y
   40 960 *tokens*. Sin llamadas reales.
5. **Hecho (2026-12-04). Congelamiento:** el equipo, el compañero y el tutor aprobaron la adenda y `D-34`; los
   prerrequisitos y esta adenda entran con sus pruebas en el commit de congelamiento de la rama
   `feature/adenda-c-paridad-contrato`. La corrida sale de ese commit, o de uno posterior que no toque código, con
   árbol limpio (`git status` vacío); el manifiesto registra el commit.

### 13.6 Ejecución

Las órdenes se lanzan desde `prototypes/reference_implementation`, con el `.env` del prototipo y estas variables en
todas: `SEND_SAMPLING_PARAMS=false RICH_CONTENT_ENABLED=false NODE_PROMPT_VERSION=node-v1 SKELETON_PROMPT_VERSION=skeleton-v1 GENERATION_PROMPT_VERSION=bundle-v2 LLM_MAX_TOKENS=40960`.

1. **Antes de la primera llamada:** el commit de congelamiento existe, `git status --short` no muestra cambios y la
   simulación repetida desde ese commit da el calendario de la §13.5.
2. **Humo** (con visto bueno del autor; no forma parte de la muestra): `--max-pairs 1` con `--seed 20261204`, con
   salida en `../../data/results/ab_luna_paridad_smoke_<fecha>`. Solo puede detener la corrida por un problema
   técnico.
3. **Corrida** de los 36 pares:

   ```bash
   ../../.venv/bin/python scripts/run_ab_evaluation.py --execute \
       --golden-set ../../data/results/golden_set_confirmatorio_2026-11-14.json \
       --model openai:gpt-6-luna --seed 20261204 \
       --output-dir ../../data/results/ab_luna_paridad_<fecha>
   ```

4. **Reintentos**, solo por transporte, 429 o decodificación (§12.6), con `--retry-failed`, primero sin `--execute`.
5. **Tope de gasto:** USD 2. Base: la adenda B costó USD 0,364770 sin descuento por caché en 58 min. El bloque agrega
   unos 2 600 caracteres al prefijo del *one-shot*, que el proveedor puede servir desde la caché tras la primera
   llamada; menos reparaciones pueden compensarlo. Se espera menos de USD 1.
6. **Integridad:** al terminar la corrida y los reintentos, y antes del análisis, `SHA256SUMS` en el directorio de la
   corrida, con el formato del A/B de la v1.0:

   ```bash
   (cd ../../data/results/ab_luna_paridad_<fecha> && find . -type f ! -name SHA256SUMS | sed 's|^\./||' | sort | xargs sha256sum > SHA256SUMS)
   ```

7. **Análisis:**

   ```bash
   ../../.venv/bin/python scripts/analyze_paired_evaluation.py \
       --run-dir ../../data/results/ab_luna_paridad_<fecha> --addendum-b --volume-metrics \
       --selection-output ../../data/results/ab_luna_paridad_<fecha>_paired_selection.json \
       --output ../../data/results/ab_luna_paridad_<fecha>_paired_analysis.json
   ../../.venv/bin/python scripts/analyze_mixed_model.py \
       --selection ../../data/results/ab_luna_paridad_<fecha>_paired_selection.json \
       --output ../../data/results/ab_luna_paridad_<fecha>_mixed_model/primary_36_pairs.json
   ../../.venv/bin/python scripts/analyze_contract_parity.py \
       ../../data/results/ab_luna_confirmatoria_2026-11-24 ../../data/results/ab_luna_paridad_<fecha> \
       --output ../../data/results/ab_luna_paridad_<fecha>_contract_errors.json
   ```

8. **Informe:** `REPORT.md` en el directorio de la corrida con el veredicto de `HC1` y `HC2` (leídos como
   sensibilidad), ambos intervalos, las descriptivas, la métrica diagnóstica de las dos corridas, el cambio
   descriptivo del brazo *one-shot*, los pares con un brazo fallido, los intentos fallidos conservados, las
   diferencias que se mantienen (§13.4) y las desviaciones. El `REPORT.md` y los análisis se agregan después de
   `SHA256SUMS` y no entran en él.

### 13.7 Reporte en el manuscrito y en el plan de evidencia

- Plan de evidencia: entrada nueva para la corrida; `C-06` (`HC1`) y `C-05` (`HC2`) con su redacción según el
  veredicto; `D-34` se cierra. Una tabla nueva con la estructura de `T-22` y las filas de volumen.
- **Si `HC1` se confirma:** el capítulo 6 informa que la ventaja de primera pasada de la adenda B se mantuvo en el
  análisis de sensibilidad con paridad de contrato, sobre los mismos objetivos. No se presenta como una segunda
  confirmación independiente.
- **Si `HC1` no se confirma:** la ventaja de primera pasada de la adenda B no se atribuye al flujo; los capítulos 6
  a 8 la presentan como dependiente del *prompt*, y la justificación del flujo esqueleto-primero descansa en la
  revisión docente de la estructura antes del contenido. La misma regla rige para `HC2` y `C-05`.
- En cualquier caso, la asimetría de las corridas anteriores se declara en las amenazas a la validez (capítulo 7) y en
  el anexo C, junto con las diferencias que se mantienen (§13.4).

### 13.8 Fuera de alcance

- No se repite el A/B con `deepseek-flash` (v1.0, `E-13`); su asimetría se declara como limitación.
- No se usan `node-v5`, `skeleton-v2` ni modos estrictos de esquema del proveedor.
- No se mide la calidad pedagógica ni el tiempo del docente.
- No se usa la corrida para elegir modelo ni *prompts*.
