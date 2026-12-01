# Protocolo de Selección de Modelos en la Nube (OE1)

- **Versión:** 1.0 — **congelado** (2026-11-03; v0.13 y v0.12: 2026-11-03; v0.11 y v0.10: 2026-10-28; v0.9, v0.8 y v0.7: 2026-10-27; v0.6: 2026-10-26; v0.5, v0.4, v0.3: 2026-10-25; v0.2: 2026-10-24; v0.1: 2026-10-23).
- **Ámbito:** selección del modelo de texto en la nube entre tres finalistas (`OE1`, `RQ1`, RNF-05), sobre el
  pipeline vigente. No cubre los SLM en el dispositivo (`C-11`, ver [`EDGE_VIABILITY_PROTOCOL.md`](EDGE_VIABILITY_PROTOCOL.md)), la generación multimedia (`D-13`) ni la
  evaluación pedagógica de `OE4`.
- **Estado:** congelado el 2026-11-03, con las decisiones de la §10 cerradas y los prerrequisitos de la §9
  cumplidos; el registro del congelamiento está en la §11. Todo cambio posterior crea una versión nueva y una fila
  en la §11, fechada antes de analizar los datos afectados.
- **Documentos relacionados:**
  plan de evidencia (`D-07`, `D-11`, `D-14`, `C-08`, `T-10`),
  hallazgos sobre LLM como juez y
  sobre jueces de bajo costo,
  [protocolo A/B de Fase 4](EVALUATION_PROTOCOL.md) (separado; no se modifica),
  [cribado v0 importado](../data/results/drive_import_2026-10-23/README.md) (`E-10`),
  revisión de prompts (hallazgo F3),
  hallazgos de ingeniería de prompts (N1, N2) y
  plan del registro de prompts,
  [ADR-010](../docs/08_adrs/ADR-010-model-catalog-and-provider-adapters.md).

Este protocolo es la etapa de confirmación del embudo del protocolo v0. El cribado v0 (7 modelos × 30
artefactos aislados de Matemáticas) informó la elección de finalistas, pero **no forma parte de la muestra**:
evaluó artefactos aislados con prompts v0 y su calidad semántica no es utilizable (`E-10`).

---

## 1. Preguntas

| ID | Pregunta | Tipo |
| :--- | :--- | :--- |
| `RQ1.1` | ¿Qué proporción de caminos produce cada modelo sin reparación y tras el bucle de reparación? | Comparativa |
| `RQ1.2` | ¿Cuántos tokens consume y cuánto cuesta un camino con cada modelo? | Comparativa |
| `RQ1.3` | ¿Cuál es la latencia por camino y por petición síncrona, y cómo se compara con RNF-02? | Comparativa |
| `RQ1.4` | ¿Qué calidad semántica asigna un juez calibrado a los caminos de cada modelo? | Comparativa, condicionada a la puerta de calibración (§6.4) |
| `RQ1.5` | ¿Con qué frecuencia contienen los artefactos errores matemáticos o científicos verificables? | Comparativa |

No se formulan hipótesis direccionales: el objetivo es elegir con criterios fijados de antemano, no demostrar
la superioridad de un modelo.

---

## 2. Diseño

### 2.1 Unidad de análisis

- **Unidad primaria:** la **terna** (objetivo × repetición), con los tres modelos generando el mismo objetivo.
- **Unidad de reporte:** el objetivo (mediana de sus repeticiones).
- Las llamadas individuales no son unidades independientes: están anidadas en caminos y objetivos.

### 2.2 Factores

| Factor | Niveles |
| :--- | :--- |
| Modelo | DeepSeek (línea base), GPT6 Luna, Gemini 3.8 Flash; identificadores exactos en `SM-D2` |
| Objetivo | Los 12 objetivos del [conjunto dorado](../data/results/golden_set_2026-10-21.json) (6 Matemática, 6 Ciencias Naturales; 8.º–10.º EGB) |
| Repetición | 3 por objetivo y modelo |
| Orden | Aleatorizado dentro de cada terna con semilla fija; cada modelo ocupa cada posición el mismo número de veces |

- **Pipeline:** el definido en `SM-D1`, igual para los tres modelos, en un único commit con el árbol limpio.
- **Mismas entradas:** el mismo contexto RAG, las mismas instrucciones docentes (vacías) y los mismos tipos de
  artefacto solicitados.
- **Salida estructurada equitativa:** cada proveedor usa su modo JSON nativo a través del adaptador existente
  (ADR-010). No se activa el modo de esquema estricto de ningún proveedor, y la validación posterior del servidor
  es idéntica para todos.
- **Parámetros (`SM-D8`):** no se fija una temperatura común. DeepSeek ignora la temperatura en su modo de
  razonamiento y Google documenta que Gemini 3.6+ ignora `temperature`, `top_p` y `top_k`, así que una temperatura
  común solo existiría en el registro, no en la generación (hallazgos N1 y N2). Regla: muestreo por defecto de cada
  proveedor, sin enviar parámetros de muestreo; razonamiento en el valor por defecto de cada proveedor, declarado
  y registrado (DeepSeek con el modo de razonamiento activo, como en el A/B); `max_tokens` explícito por tipo de
  llamada, el mismo para los tres modelos (`SM-D3`). Por llamada se registran los parámetros enviados, los que el proveedor documenta como
  ignorados, la configuración de razonamiento y el modelo servido cuando la API lo informa. Las corridas de humo
  (`R5`) confirman qué parámetros acepta cada finalista.
- **Prompts:** los mismos para los tres modelos, sin ajuste por proveedor. Se declara como amenaza a la validez que
  se desarrollaron e iteraron con DeepSeek: un prompt ajustado a un modelo puede rendir menos en otro.
- **Caché:** se registran los tokens con acierto y sin acierto de caché por llamada; la primera repetición de cada
  objetivo y modelo se etiqueta `cold_expected` y las siguientes `warm_expected`.

### 2.3 Tamaño de muestra

- 12 objetivos × 3 modelos × 3 repeticiones = **108 caminos**.
- Igual que en el A/B, no se declara potencia formal: se reportan intervalos por bootstrap por conglomerados de
  objetivos.

### 2.4 Fallos y exclusiones

- El bucle de reparación del sistema, ya corregido para JSON malformado (prerrequisito R1, §9), es la única
  reparación permitida dentro de un camino.
- Fuera del bucle solo se reintenta por errores de transporte (HTTP 5xx, tiempo agotado o límite de tasa), con un
  máximo de **dos reintentos por camino**. Los intentos fallidos se conservan.
- Un camino que sigue fallando cuenta como **fallo de validez** del modelo; no se excluye.
- No se eliminan valores atípicos; se reporta un análisis de sensibilidad.

---

## 3. Métricas

### 3.1 Primarias

| ID | Métrica | Definición operativa | Unidad |
| :--- | :--- | :--- | :--- |
| `SM-P1` | Validez de primera pasada | 1 si el camino completo se produce sin ninguna reparación; 0 si no | Proporción por objetivo |
| `SM-P2` | Validez final | 1 si el camino termina válido dentro del bucle de reparación; 0 si falla | Proporción por objetivo |
| `SM-P3` | Costo por camino | Tokens de entrada, salida y razonamiento × precios de `SM-D2`, sin descuento de caché | USD |
| `SM-P4` | Latencia por camino | Tiempo de reloj desde la creación del plan hasta el borrador `PENDING_REVIEW` | Segundos |
| `SM-P5` | Calidad semántica | Mediana del juez por dimensión 1–6 (§6), en una repetición por objetivo y modelo | Puntuación 1–5 |
| `SM-P6` | Corrección | Proporción de artefactos verificables sin error matemático o científico; un error cuenta solo si un integrante del equipo lo confirma (§6.3, v0.11) | Proporción |

`SM-P5` solo se reporta como métrica de selección si el juez pasa la puerta de calibración en esa dimensión
(§6.4). Si no la pasa, la dimensión se reporta de forma descriptiva y no participa en la regla de decisión.

### 3.2 Secundarias

- `SM-S1`: latencia de cada petición síncrona (plan y nodo más lento), contrastada con RNF-02.
- `SM-S2`: tokens totales por camino y su desglose entrada/salida/razonamiento.
- `SM-S3`: palabras, nodos y artefactos por camino; costo por 1 000 palabras y por artefacto.
- `SM-S4`: tasa de acierto de caché.
- `SM-S5`: errores de validación por intento (categorías y conteo).
- `SM-S6`: correlación entre la longitud del camino y la puntuación del juez (control del sesgo de verbosidad).

### 3.3 Costo

- Se usa la tarifa pública vigente de cada modelo en la fecha de congelamiento, con su fuente (`SM-D2`). Es una
  estimación, no una factura; se reporta también con el descuento de caché observado, solo como sensibilidad.
- Los tokens de razonamiento se cuentan como salida.

---

## 4. Análisis

1. **Descriptivo por camino:** todas las métricas, sin inferencia.
2. **Por objetivo:** mediana de las 3 repeticiones por modelo.
3. **Comparaciones pareadas contra la línea base:** `GPT6 Luna − DeepSeek` y `Gemini 3.8 Flash − DeepSeek` por
   objetivo; mediana de las diferencias e **IC 95 % por bootstrap por conglomerados** (10 000 remuestreos de
   objetivos, semilla fija). Las proporciones usan el mismo bootstrap.
4. **Comparación de los tres modelos:** prueba de Friedman por objetivo como análisis secundario.
5. **Sin normalización mín-máx:** las métricas se reportan en sus unidades. La normalización contra el conjunto de
   modelos del protocolo v0 queda descartada, porque con pocos modelos convierte cualquier diferencia en 0 o 1.
6. **Nulos y negativos:** si un IC cruza cero, el texto dice «no se observó una diferencia concluyente».

---

## 5. Regla de decisión (`SM-D5`)

La decisión es lexicográfica: primero puertas, después costo, con un margen de calidad.

1. **Puertas excluyentes.** Un modelo queda fuera si no cumple alguna:
   - `SM-G1` validez final (`SM-P2`) ≥ 0,95 de los caminos, es decir, al menos 35 de los 36 caminos del modelo;
   - `SM-G2` corrección (`SM-P6`) ≥ 0,95 de los artefactos verificables, con errores confirmados por el equipo (§6.3);
   - `SM-G3` mediana del juez ≥ 4,0 en cada dimensión que pasó la calibración.
2. **Costo.** Entre los modelos que pasan, se prefiere el de menor `SM-P3`.
3. **Margen de calidad.** Un modelo más caro se elige solo si supera al más barato en la media de las dimensiones
   calibradas por al menos **0,3 puntos**, con el IC 95 % de la diferencia por encima de 0.
4. **Latencia.** `SM-P4` y `SM-S1` se reportan contra RNF-02, pero no deciden por sí solas: RNF-02 ya falla con
   esqueleto-primero en la línea base (`D-01`).
5. **Resultado.** La elección se registra en un ADR que cita este protocolo y sus datos.

`SM-G3` usa el mismo umbral numérico que RNF-10, pero **no** es un veredicto de RNF-10: RNF-10 exige dos expertos
en educación STEM y se evalúa en `OE4`.

---

## 6. Evaluación semántica con LLM como juez

El diseño sigue la recomendación de `FINDINGS-llm-as-judge.md` §4.

### 6.1 Juez

- **Familia:** ningún juez pertenece a las familias de los finalistas (DeepSeek, OpenAI, Google), por los sesgos
  de autopreferencia y de modelos relacionados.
- **Configuración (`SM-D4`):** dos jueces de dos familias distintas entre sí y de las de los finalistas (por
  ejemplo, Anthropic y una familia de pesos abiertos servida por un endpoint compatible OpenAI), con la versión
  exacta fijada en el congelamiento. Cada juez pasa la puerta de calibración (§6.4) por separado.
- **Razonamiento y cota (v0.8):** cada juez usa el esfuerzo de razonamiento más alto cuya salida más larga, en un
  piloto de tres ítems (nodo mediano, nodo más largo y camino más largo), queda por debajo de la mitad de la cota;
  se envía de forma explícita y se registra. Resultado: `high` para Claude Haiku 5.5 y `max` para GLM-5.3 Flash. Los
  nombres de esfuerzo son propios de cada proveedor, así que no vuelven equivalentes a los jueces ni se busca que
  lo sean. `max_tokens` = 32 768 para ambos, una cota de seguridad propia del juez (independiente de la cota de
  generación de `SM-D3`); una respuesta cortada cuenta como ítem inválido y se reintenta (§6.2).
  - Motivo del cambio respecto de la v0.7 («el esfuerzo más alto documentado»): en la primera corrida de
    calibración, Claude Haiku 5.5 con `max` agotó la cota pensando en 255 de 263 respuestas y produjo 6 juicios
    válidos de 90 (USD 2,15; [`judge_calibration_2026-10-27/`](../data/results/judge_calibration_2026-10-27/README.md)).
    En el piloto (`judge_effort_pilot_2026-10-27/`), la
    salida más larga fue 8 728 tokens con `high` (27 % de la cota) y 22 829 con `xhigh` (70 %). El nivel se eligió
    por tokens y motivos de cierre, sin ver puntuaciones.
  - GLM-5.3 Flash no se pilotó: la regla se le aplicó con la estimación de facturación (≈ 8 000 tokens por
    solicitud). En su calibración, la salida más larga fue 17 305 tokens (53 % de la cota), sin respuestas
    cortadas. Se mantiene `max` por decisión del autor y se registra como desviación del plan.
- **Ejecución:** un script de evaluación separado del servicio, sin dependencias nuevas salvo aprobación.
- **Muestreo y agregación:** tres muestras por ítem y juez; se usa la mediana de cada juez. Si ambos jueces pasan
  la calibración en una dimensión, la puntuación de esa dimensión es la media de las dos medianas; si solo pasa
  uno, se usa ese juez. Siempre se reporta cada juez por separado y el acuerdo entre ambos.

### 6.2 Instrumento

- **Dimensiones 1–6:** las de la rúbrica congelada de `OE4` ([`EVALUATION_PROTOCOL.md` §6.1](EVALUATION_PROTOCOL.md)),
  para que el juez y los expertos midan lo mismo.
- **Dimensión 7, corrección:** separada del resto (§6.3).
- **Anclas:** escritas en español, en escala 1–5, con descriptores para 1, 3 y 5 (borrador en el Anexo A de este
  protocolo). El mismo borrador sirve de base al instrumento de expertos del anexo B del manuscrito.
- **Entrada del juez:** el camino renderizado en un formato neutro e idéntico para todos los modelos, sin nombre
  de modelo ni metadatos de proveedor, junto con el fragmento curricular del objetivo como referencia.
  **Bloques visuales (v1.0):** cada bloque `VISUAL` se presenta también con sus datos, tal como se dibujan
  (ejes y rectas del gráfico cartesiano; marcas, puntos, intervalos y saltos de la recta numérica; plantilla y
  parámetros de la simulación; bloques y flechas del diagrama), porque el `text_content` derivado solo trae su
  descripción larga y un error de la figura no sería visible ni para el juez ni para la revisión de la §6.3, que
  usa el mismo texto (`scripts/judge/render.py`). Los ítems de calibración no tienen bloques, así que su texto y los
  resultados de la §6.4 no cambian.
- **Salida:** JSON con una justificación por dimensión **antes** de la puntuación. El script valida el JSON y
  reintenta ante JSON inválido.
- **Unidad:** las dimensiones 1, 3, 4, 5 y 7 se puntúan por nodo y se agregan por camino con la mediana; las
  dimensiones 2 (progresión de Bloom) y 6 (carga docente) se puntúan por camino.

### 6.3 Corrección

1. **Verificación determinista** donde el artefacto tiene una respuesta calculable: por ejemplo, la opción
   correcta de una evaluación formativa o el resultado final de un ejercicio. El script recalcula el valor y lo
   compara.
2. **Juicio guiado por referencia** en el resto: el juez resuelve cada ejercicio por su cuenta antes de juzgar la
   solución del artefacto.
3. **Revisión humana de los errores (v0.11).** Ningún juez pasó la calibración en la dimensión 7 (§6.4), así que
   sus marcas de error no cuentan por sí solas; como su detección de errores sembrados sí pasó (6/6 y 5/6), sirven
   para elegir qué artefactos se revisan:
   - **Verificable:** el artefacto tiene una respuesta calculable por la verificación determinista, o la mayoría de
     las muestras de al menos un juez lo marca como verificable.
   - **A revisión:** todo artefacto verificable que la mayoría de las muestras de al menos un juez marca con error,
     y todo artefacto cuya verificación determinista no coincide.
   - **Revisión:** un integrante del equipo revisa cada caso sin conocer el modelo ni el brazo (códigos neutros), con
     el artefacto, el detalle de cada juez que lo marcó y el resultado determinista. Decide si hay un error
     matemático o científico y escribe un motivo de una línea. Los casos dudosos los deciden ambos integrantes.
   - **Conteo:** un artefacto tiene error solo si la revisión lo confirma; los demás artefactos verificables cuentan
     como correctos.
   - **Reporte:** casos revisados, confirmados y descartados por modelo y por juez, y los motivos.
   - **Limitación:** un error que ningún juez marca y que la verificación determinista no cubre no se cuenta, así que
     `SM-P6` es una cota superior de la corrección real. En la calibración, la verificación determinista cubrió 5
     de 48 artefactos y la unión de los jueces marcó 10 (6 de ellos con un error sembrado). Con la misma tasa, los
     ≈ 172 nodos de los finalistas darían ≈ 40–75 artefactos a revisión.

### 6.4 Puerta de calibración (antes de juzgar a los finalistas)

- **Conjunto de calibración:**
  - 24 nodos y 6 caminos tomados de una muestra regenerada de 24 caminos (12 objetivos × 2 brazos × 1 repetición)
    en `main` con contenido completo, de ambos brazos. Los caminos del A/B (`data/results/ab_2026-10-22/`) no
    sirven: el arnés de entonces solo conservó estructura y extractos (v0.5). **Muestra obtenida (2026-10-26):**
    23/24 caminos en [`data/results/regenerated_sample_2026-10-26/`](../data/results/regenerated_sample_2026-10-26/REPORT.md);
    el `one_shot` de `math-systems-algebraic-10mo` falló la validación en los tres intentos y se reporta como
    fallo, sin regenerarlo (§2.4 de `EVALUATION_PROTOCOL.md`);
  - al menos 6 de los nodos son copias con errores sembrados (cálculos erróneos, distractores inválidos, nivel de
    Bloom desalineado);
  - las copias se guardan como archivos nuevos en un directorio de calibración, sin editar la evidencia original.
- **Evaluadores humanos:** los dos integrantes del equipo puntúan el conjunto por separado y sin ver al juez.
- **Referencia humana (v0.10):** el consenso de los dos integrantes, obtenido después de puntuar por separado:
  - las filas (ítem × dimensión) en que ambos dieron la misma puntuación quedan fijadas y no se reabren;
  - las demás se discuten en una sesión conjunta con el cuadernillo y los comentarios, sin abrir la clave ni los
    juicios; cada consenso es un entero de 1 a 5 con un motivo escrito; sin acuerdo, se toma la media de ambas
    puntuaciones redondeada hacia abajo y se marca así;
  - hoja y procedimiento en [`calibration_consensus_2026-10-28/`](../data/results/calibration_consensus_2026-10-28/README.md)
    (`scripts/build_consensus_sheet.py`; la revisa `analyze_judgments.py --consensus`).
- **Estadísticos por dimensión:** ICC(2,1) de acuerdo absoluto con IC 95 % entre humanos (hojas independientes,
  antes de conciliar), entre el juez y el consenso, y entre el juez y la media humana (la referencia de la v0.9),
  reportando modelo, tipo, definición y software; el acuerdo porcentual va solo como dato secundario.
- **Criterio de aprobación (`SM-D6`):**
  - el límite inferior del IC 95 % del ICC juez–consenso es ≥ 0,50 en esa dimensión; y
  - en corrección, el juez detecta al menos el 80 % de los errores sembrados.
- **Si no pasa:** la dimensión se reporta de forma descriptiva y queda fuera de la regla de decisión. Cambiar el
  instrumento después de ver estos resultados exige una versión nueva del protocolo y una fila en el registro de
  desviaciones.
- **Las puntuaciones v0 de `EVAL_1` no se usan:** su rango (4,70–4,95) es demasiado estrecho para estimar acuerdo.
- **Primera aplicación (2026-10-28, referencia de la v0.9):** con la media humana, ningún juez pasó el ICC en
  ninguna dimensión; la detección pasó (Claude Haiku 5.5 6/6, GLM-5.3 Flash 5/6). El ICC humano–humano quedó entre
  −0,30 y 0,12, con puntuaciones concentradas en 5, y los evaluadores puntuaron 4 o 5 en corrección en 6/6 y 3/6
  de los nodos con error de cálculo o de distractor sembrado. Ese resultado se conserva y se reporta junto al de
  la referencia de consenso ([`calibration_analysis_2026-10-28/`](../data/results/calibration_analysis_2026-10-28/README.md)).
- **Segunda aplicación (2026-10-28, consenso, v0.10):** ningún juez pasó el ICC en ninguna dimensión. Los mejores
  resultados fueron los de la evaluación formativa (Claude Haiku 5.5 0,59 [0,14; 0,84]; GLM-5.3 Flash 0,69 [0,33;
  0,88]) y la corrección de GLM-5.3 Flash (0,60 [0,28; 0,80]), justo en las dimensiones afectadas por la exposición
  del autor. La detección pasó (6/6 y 5/6). Con la §5, todas las dimensiones del juez se reportan de forma
  descriptiva y `SM-G3` y el margen de calidad quedan sin dimensiones calibradas
  ([`calibration_gate_consensus_2026-10-28/`](../data/results/calibration_gate_consensus_2026-10-28/README.md)).
- **Limitación declarada de la v0.10:** la conciliación ocurre después de abrir los juicios. El compañero no ha
  visto la clave ni los juicios; el autor vio la clave y las puntuaciones de los jueces en las dimensiones 4 y 7.
  Las filas con acuerdo fijadas limitan esa influencia a las 63 filas discutidas, pero no la eliminan; por eso se
  reportan las dos referencias.
- **Uso de las marcas de error (v0.11):** la dimensión 7 no pasó y su puntuación se reporta de forma descriptiva. Las
  marcas de error por artefacto, validadas por la detección, solo eligen los casos de la revisión humana de la §6.3.

### 6.5 Verificación externa posterior

Cuando los expertos de `OE4` puntúen los caminos regenerados (§6.4), el mismo juez puntúa esos caminos y se reporta su
acuerdo con ellos. Esa verificación valida el instrumento de `OE1` a posteriori; no cambia la decisión ya tomada
ni sustituye la evaluación de `OE4`.

---

## 7. Presupuesto

El costo se calcula en el congelamiento con las tarifas de `SM-D2`; aquí solo se fija el método.

- **Generación:** 108 caminos × tokens medios por camino × tarifa de cada modelo.
  - Referencia de la línea base: mediana de 47 491 tokens y USD 0,010 por camino esqueleto-primero con DeepSeek
    en el A/B ([`REPORT.md`](../data/results/ab_2026-10-22/REPORT.md)), es decir, ≈ USD 0,36 para sus 36 caminos.
  - Los otros dos modelos se estiman con una corrida de humo de un camino cada uno.
- **Juez:** 36 caminos (una repetición por objetivo y modelo) × 3 muestras × número de jueces, más el conjunto
  de calibración. Los tokens de entrada se miden en la corrida de humo.
  - Estimación de la v0.8 (simulación de `run_judge.py`, sin llamadas): ≈ 208 ítems de finalistas y 30 de
    calibración; con 8 000 tokens de salida por solicitud (medidos en el piloto), ≈ USD 1,57 para Claude Haiku 5.5
    (`high`) y ≈ USD 3,27 para GLM-5.3 Flash (`max`), y USD 6,0 y 12,1 en el peor caso con la cota de 32 768
    (`FINDINGS-low-cost-judges.md` §1, §8). Ya gastado: USD 2,15 en la corrida
    fallida de Haiku con `max` y USD 0,018 en el piloto.
  - La corrida de calibración mide los tokens de salida reales; el tope de gasto del juicio de los finalistas se
    fija con esa medición.
- **Tope:** se fija un tope de gasto en `SM-D2` antes de la primera llamada.

### 7.1 Tarifas verificadas (`SM-D2`; 2026-10-27, revalidadas en el congelamiento el 2026-11-03)

Consultadas en las páginas oficiales el 2026-10-27 y de nuevo el 2026-11-03, sin cambios. USD por millón de tokens,
nivel estándar de pago.

| Modelo (identificador de la API) | Versión que declara el proveedor | Entrada | Entrada en caché | Salida | Fuente |
| :--- | :--- | ---: | ---: | ---: | :--- |
| `deepseek-flash` | DeepSeek-V4.1-Flash-1017 | 0,30 punta / 0,15 valle | 0,006 / 0,003 | 1,20 / 0,60 | [DeepSeek, *Models & Pricing*](https://api-docs.deepseek.com/quick_start/pricing) |
| `gpt-6-luna` | sin instantánea fechada | 0,10 | 0,01 | 0,50 | [OpenAI, *Pricing*](https://developers.openai.com/api/docs/pricing) (contexto ≤ 272K) |
| `gemini-3.8-flash` | sin código versionado | 0,75 | 0,075 | 3,75 (incluye razonamiento) | [Google, *Gemini API pricing*](https://aistudio.google.com/docs/pricing) |

- **DeepSeek:** las horas punta son 01:00–04:00 y 06:00–10:00 UTC, de lunes a viernes, salvo feriados chinos; el
  resto es valle, a mitad de precio. La página no dice si cuenta la hora de inicio o de fin de la solicitud.
- **Gemini:** la tarifa vale hasta el 2026-12-31; desde el 2027-01-01 se duplica (1,50 / 0,15 / 7,50). Si la
  ventana de `SM-D7` cae en 2027, el costo se recalcula con la tarifa nueva.
- **Discrepancia del arnés:** el catálogo cobra DeepSeek a 0,14 / 0,28 sin descuento de caché
  (`src/cloud_generation_service/llm/model_catalog.py:22-23`), valores introducidos el 2026-10-22 (`d501e50`). Recalculados
  desde los tokens totales de cada camino del humo `R5` (entrada sin caché, entrada en caché y salida), los dos
  caminos de DeepSeek pasan de USD 0,015766 y 0,022856 a 0,046361 y 0,072508 en punta (× 2,9 y × 3,2) o 0,023180 y
  0,036254 en valle. Gemini coincide (0,102602 y 0,081161; sin aciertos de caché). GPT6 Luna registró 0,005805 cobrando
  toda la entrada a tarifa completa; con 3 477 tokens en caché a 0,01 serían 0,005493. Además, el arnés guarda
  `cache_miss_tokens` = 0 para OpenAI, que solo informa los aciertos.
- **Estimación revisada de la generación (108 caminos):** media recalculada por camino × 36 por modelo: ≈ USD 5,65
  si DeepSeek corre en punta y ≈ USD 4,58 en valle (antes: USD 4,21).
- **Revalidación del congelamiento (2026-11-03):** las tres páginas dan las mismas tarifas, la versión
  DeepSeek-V4.1-Flash-1017, las mismas horas punta y, para Gemini, la misma vigencia hasta el 2026-12-31. La página de
  Google se movió de `ai.google.dev/gemini-api/docs/pricing` a `aistudio.google.com/docs/pricing` (redirección 301).
  Los jueces tampoco cambian: Claude Haiku 5.5 en lotes USD 0,05 / 0,25 para prompts de hasta 100 000 tokens
  ([Anthropic, *Pricing*](https://platform.claude.com/docs/en/about-claude/pricing)) y GLM-5.3 Flash en el punto de
  Z.AI USD 0,15 / 0,50 ([OpenRouter, *endpoints*](https://openrouter.ai/api/v1/models/z-ai/glm-5.3-flash/endpoints)).
  El piloto por bloques estimó el banco en ≈ USD 4,51 (tope por regla ≈ USD 9,01); como las tarifas no cambiaron,
  rigen los topes acordados.
- **Topes (2 × la estimación, regla de `SM-D2`; fijados en el congelamiento):** generación USD 11,30 (con DeepSeek en punta, el
  caso más caro); juicio de los finalistas USD 8,50 (2 × ≈ USD 4,2 de Haiku y GLM-5.3 Flash sobre los 36 caminos).

## 8. Reproducibilidad y datos

- **Registro por camino:** commit y estado del árbol, modelo solicitado y servido, parámetros enviados, omitidos y
  documentados como ignorados, configuración de razonamiento, identificador, versión y SHA-256 de cada prompt
  (`R6`), semilla del calendario, posición en la terna, estado de caché esperado, tokens por llamada, latencias y
  errores.
- **Registro por juicio:** modelo juez exacto, hash del prompt del juez, entrada renderizada, respuesta cruda,
  puntuaciones y fecha.
- **Ubicación:** un directorio nuevo `data/results/model_selection_<fecha>/`. Las tablas del manuscrito se
  generan desde esos archivos con un script versionado, nunca a mano.
- **Participantes:** no participan personas externas. Los evaluadores de calibración son los autores; esta
  limitación se declara, junto con la exposición del autor a la clave antes de la conciliación (§6.4).

---

## 9. Prerrequisitos antes del congelamiento

| ID | Prerrequisito | Estado |
| :--- | :--- | :--- |
| `R1` | Corregir el manejo de JSON malformado o vacío para que entre al bucle de reparación (hallazgo F3), con pruebas. | **Cumplido (2026-10-24):** `fix/json-repair-loop`, `4f625d9`; pruebas en `tests/unit/test_malformed_response_repair.py`. |
| `R2` | Opción `--model` en el arnés de evaluación y un análisis pareado para tres modelos. | **Cumplido (2026-10-25):** `manual_skeleton_first_eval.py --model <id> --arms skeleton_first` (BACK desactivado y precios del modelo evaluado); `run_model_selection.py` (ternas balanceadas por posición, reintentos solo por transporte con un máximo de dos, intentos conservados, tope de gasto obligatorio y modo de simulación por defecto); `analyze_model_selection.py` (SM-P1–SM-P4, SM-G1, IC 95 % por bootstrap de objetivos contra la línea base y Friedman). Pruebas en `tests/unit/test_model_selection.py`, sin llamadas reales. Se corrigió además el costo de Gemini, que omitía los tokens de razonamiento (`f2aeb9d`). La cota por tipo de llamada de `SM-D3` (v0.4) y el conteo de respuestas cortadas se agregaron el mismo día (`LLM_MAX_TOKENS_SKELETON`, `LLM_MAX_TOKENS_NODE`, `finish_reason`, `tests/unit/test_max_tokens_per_call.py`). |
| `R3` | Script del juez, verificación determinista y renderizado neutro de caminos, con pruebas sin llamadas reales. | **Cumplido en código (2026-10-25):** `scripts/judge/` (renderizado neutral, prompts `eval.judge.node`/`eval.judge.path` registrados con huella, validación, verificación determinista de ecuaciones lineales, clientes de lotes de Anthropic y de OpenRouter, ICC(A,1) con IC de McGraw y Wong) y `build_judge_items.py`, `run_judge.py`, `analyze_judgments.py`; pruebas en `tests/unit/test_judge.py`. Con la v0.7 y la v0.8 (2026-10-27) los clientes usan Claude Haiku 5.5 (esfuerzo `high`) y GLM-5.3 Flash fijado al proveedor Z.AI (esfuerzo `max`), con esfuerzo explícito y cota de 32 768; ver `PLAN-model-selection-judge.md`. |
| `R4` | Conjunto de calibración con errores sembrados (§6.4). | **Cumplido (2026-10-28).** Muestra regenerada el 2026-10-26 (23/24 caminos, $0,231, commit `398deee`) y conjunto construido el mismo día en [`data/results/calibration_2026-10-26/`](../data/results/calibration_2026-10-26/README.md) (6 caminos, 24 nodos, 7 copias con errores sembrados por el script y clave privada; `82132cf`). Jueces ejecutados el 2026-10-27: Claude Haiku 5.5 (`high`) 90/90 juicios válidos, USD 0,12, en `judge_calibration_2026-10-27_r2/`, y GLM-5.3 Flash (`max`) 90/90, USD 0,38, en [`judge_calibration_2026-10-27/`](../data/results/judge_calibration_2026-10-27/README.md); nadie ha leído sus puntuaciones. Hojas humanas completas el 2026-10-28 (132/132 filas cada una). Puerta con la media humana (v0.9): ningún juez pasa el ICC en ninguna dimensión; detección 6/6 y 5/6 ([`calibration_analysis_2026-10-28/`](../data/results/calibration_analysis_2026-10-28/README.md)). Conciliación de la v0.10 (63 filas con motivo, [`calibration_consensus_2026-10-28/`](../data/results/calibration_consensus_2026-10-28/README.md), `935f551`) y puerta contra el consenso: ningún juez pasa el ICC en ninguna dimensión; detección 6/6 y 5/6 ([`calibration_gate_consensus_2026-10-28/`](../data/results/calibration_gate_consensus_2026-10-28/README.md)). Las dimensiones del juez se reportan de forma descriptiva (§6.4). Pendiente del equipo: si `SM-G2` puede usar las marcas de error del juez, cuya detección pasó aunque el ICC de corrección no. |
| `R5` | Corridas de humo: un camino por finalista para medir tokens, validar parámetros (incluido el nombre del parámetro de cota que acepta cada API, p. ej. `max_completion_tokens` en modelos de razonamiento de OpenAI), verificar que ninguna llamada se acerque a la cota de `SM-D3` y estimar costo; fuera de la muestra. | **Cumplido (2026-10-26):** objetivo `math-linear-equations-q-9no`, `SEND_SAMPLING_PARAMS=false`, cotas de 32 768, gasto total $0,237981 de un tope aprobado de $2. La primera corrida (`model_selection_smoke_2026-10-26/`) mostró que `gpt-6-luna` rechaza `max_tokens` (error 400, «Use 'max_completion_tokens' instead») y que los parámetros por llamada no llegaban al `results.json`; ambos se corrigieron con pruebas en `fix/smoke-r5-parameters`. La segunda (`model_selection_smoke_2026-10-26_r2/`): los tres caminos válidos; todas las llamadas cerraron con `stop`/`STOP` y sin truncamiento; mayor salida de una llamada 13 922 tokens (DeepSeek, 42 % de la cota), 2 298 (GPT6 Luna) y 4 711 (Gemini); nombres de cota aceptados `max_tokens`, `max_completion_tokens` y `maxOutputTokens`; modelo servido igual al pedido en los tres. Costo por camino: DeepSeek $0,015766 y $0,022856, GPT6 Luna $0,005805, Gemini $0,102602 y $0,081161; estimación para 108 caminos ≈ $4,21 (media por modelo × 36) y tope de `SM-D2` ≈ $8,42, a fijar en el congelamiento (recalculados con las tarifas vigentes en la §7.1: ≈ $5,65 y $11,30). Observaciones: GPT6 Luna generó 398 palabras en 8 artefactos (DeepSeek 2 428 en 16; Gemini 743 en 6); dos nodos de DeepSeek se repararon por JSON malformado, lo que reveló el defecto de primera pasada `D-16`. Estimación con 1–2 caminos por modelo: los tokens de DeepSeek variaron 38 % entre sus dos caminos. **Verificado de nuevo con el formato por bloques (2026-11-03)** en el piloto `block_pilot_2026-11-03_r3/` (12 objetivos × 3 finalistas, `node-v3`, `SEND_SAMPLING_PARAMS=false`, fuera de la muestra), sin una corrida de humo aparte: 36/36 caminos válidos y ninguna llamada cortada; mayor salida de una llamada 16 622 tokens (DeepSeek), que llevó a subir la cota de `SM-D3` a 40 960 (40,6 %); costo medio por camino DeepSeek $0,031075, GPT6 Luna $0,004997 y Gemini $0,089124; estimación del banco ≈ $4,51 y tope por regla ≈ $9,01, bajo los $11,30 de `SM-D2`. **Corrección (v1.0):** el piloto no envió cota de salida (véase `SM-D3`), así que no volvió a verificar los nombres del parámetro de cota; esa verificación sigue siendo la del humo del 2026-10-26. |
| `R7` | Tarifas vigentes en el catálogo y costo por llamada con caché y franja horaria (§7.1), con pruebas sin llamadas reales. | **Cumplido en código (2026-10-27):** rama `fix/cost-tariffs`. `llm/pricing.py` calcula el costo por llamada con la tarifa de la entrada en caché y la franja punta/valle (hora UTC de inicio de la solicitud; los feriados chinos no se modelan y quedan sobrestimados); el catálogo cobra DeepSeek a 0,30 / 0,006 / 1,20 en punta con valle a mitad de precio; OpenAI y Gemini leen `OPENAI_CACHED_INPUT_COST_PER_MILLION_USD` y `GEMINI_CACHED_INPUT_COST_PER_MILLION_USD` (opcionales; vacías = sin descuento); `cache_miss_tokens` de OpenAI es la entrada menos los aciertos; cada llamada registra `price_period` y `requested_at_utc`, el bucle conserva `price_periods` y los manifiestos registran las tarifas. Pruebas en `tests/unit/test_cost_tariffs.py`. Aprobado por el compañero y el tutor el 2026-10-27. Las corridas ya hechas (A/B, humo `R5`) no se reescriben: la §7.1 las recalcula desde sus tokens. |
| `R6` | Registro de prompts y parámetros: identificador, versión y SHA-256 de prompt por llamada; parámetros enviados frente a documentados como ignorados; modelo servido; manifiesto congelado con el protocolo. Con pruebas sin llamadas reales. | **Cumplido en código (2026-10-25):** registro de prompts (fase 1) y parámetros enviados frente a ignorados, modo de razonamiento, modelo servido y `SEND_SAMPLING_PARAMS=false` para `SM-D8` (fase 2) del plan, ADR-012. Tras `R5` (2026-10-26): el catálogo declara `max_completion_tokens` como nombre de cota de OpenAI, cada llamada registra `max_tokens_param`, y el bucle de reparación conserva en las métricas de esqueleto y nodo los campos por llamada, que antes no llegaban al `results.json`. Los parámetros de muestreo ignorados por OpenAI siguen sin declarar: con `SM-D8` no se envían. |
| `R8` | Herramienta de la revisión de errores de la §6.3 (v0.11): hoja de revisión con los artefactos marcados por al menos un juez o con verificación determinista no coincidente, sin modelo ni brazo; revisión de la hoja; y `SM-P6` por camino y por modelo a partir de los errores confirmados. Con pruebas sin llamadas reales. | **Cumplido en código (2026-11-03):** `scripts/judge/error_review.py` y `scripts/build_error_review.py` (`build`: hoja, cuadernillo y clave con códigos neutros R001…, sin modelo, brazo ni ruta, y rechazo si el material los deja ver; `score`: revisión de la hoja y `SM-P6` por camino y por modelo solo con errores confirmados, más revisados, confirmados y descartados por modelo y por fuente). Pruebas en `tests/unit/test_error_review.py`, sin llamadas reales. Comprobado sobre los juicios de la calibración (`judge_calibration_2026-10-27*`): 48 artefactos verificables y 10 casos a revisión, las mismas cifras de esta sección; la revisión humana de los finalistas queda para después de sus juicios. |

---

## 10. Decisiones abiertas

| ID | Decisión | Opciones / propuesta | Responsable |
| :--- | :--- | :--- | :--- |
| `SM-D1` | Pipeline evaluado | **Cerrada (2026-10-24, autor):** esqueleto-primero, por su validez de primera pasada en el A/B (`D-11`). Cifra corregida el 2026-10-26 (`D-16` del plan de evidencia): 22/34 frente a 7/34, Δ +0,33 [+0,17, +0,83], con una sensibilidad de 10 objetivos que no excluye cero; la dirección se mantiene y la decisión no cambia salvo revisión del equipo. Versiones de prompt: las del commit del congelamiento (hoy `skeleton-v1`, `node-v3` y `regeneration-v2`, el formato por bloques de ADR-014; `node-v2` queda disponible con `NODE_PROMPT_VERSION` y no se evalúa). `RICH_CONTENT_ENABLED=true`, el valor por defecto del producto. | Autor + compañero + tutor |
| `SM-D2` | Identificadores exactos, tarifas con fecha y fuente, y tope de gasto | **Acordada (2026-10-24, autor):** identificadores y tarifas de las páginas oficiales, con fecha, el día del congelamiento. Tope de gasto: 2 × la estimación de las corridas de humo, con corte automático en el arnés. **Acordada en borrador (2026-10-27, autor, compañero y tutor; §7.1):** `deepseek-flash`, `gpt-6-luna` y `gemini-3.8-flash` con las tarifas de la tabla; topes de USD 11,30 para la generación y USD 8,50 para el juicio de los finalistas. Las tarifas se revalidan el día del congelamiento y los topes se recalculan si cambian; exige `R7`. **Cerrada en el congelamiento (2026-11-03):** tarifas sin cambios (§7.1); topes de USD 11,30 para la generación y USD 8,50 para el juicio. | Autor + compañero |
| `SM-D3` | `max_tokens` por tipo de llamada | **Acordada (2026-10-25, autor; revisa la regla de la v0.2):** una cota de seguridad por tipo de llamada, **igual para los tres modelos**, que no debería alcanzarse nunca: 32 768 tokens para el esqueleto y para el nodo (`LLM_MAX_TOKENS_SKELETON`, `LLM_MAX_TOKENS_NODE`), al menos ≈ 2 × el máximo observado en el A/B (esqueleto 7 522 y nodo 13 777 tokens de salida, con hasta 6 453 y 11 942 de razonamiento). Si la salida máxima documentada de un modelo es menor, se usa esa para ese modelo y se registra. El humo (`R5`) **verifica** la cota, no la estima: confirma que cada API acepta el parámetro y que ninguna llamada se acerca a la cota; si alguna se acerca, se sube antes de congelar. Cada llamada registra `finish_reason`; una respuesta cortada sigue contando como fallo de validez (§2.4), pero se reporta aparte por modelo como señal de configuración. Motivo del cambio: con un solo camino de humo (≈ 6 llamadas) y una cola larga (el máximo de nodo es 3,4 × la mediana), «2 × el máximo del humo» podía quedar por debajo de la cola y penalizar a un modelo por la configuración. **Ampliada (2026-11-03, autor):** 32 768 → **40 960** para el esqueleto y el nodo. El piloto por bloques (`block_pilot_2026-11-03_r3`) registró una salida de 16 622 tokens (50,7 % de la cota anterior, sin truncamiento), por encima del umbral de holgura de la mitad; 40 960 es ≈ 2,46 × ese máximo y deja el máximo observado en el 40,6 %. El umbral de `P6-4` se recalcula con la misma fracción (20 480). La cota de los jueces (§6.1) no cambia. **Desviación (registrada en v1.0):** las corridas `v1` y `r3` del piloto no enviaron ninguna cota (manifiesto con `max_tokens_by_call` vacío y `max_tokens_param` vacío en las 221 llamadas de `r3`), así que su holgura se midió contra el límite propio de cada proveedor; ninguna llamada se cortó. Desde la v1.0, `run_model_selection.py --execute` no corre sin 40 960 en el esqueleto y en el nodo. | Autor + compañero |
| `SM-D4` | Juez único o panel, y qué modelos | **Acordada (2026-10-24, autor):** dos jueces de familias distintas (§6.1; opción B de `FINDINGS-llm-as-judge.md` §3). **Jueces revisados (2026-10-27, autor; aprobados por el compañero y el tutor el mismo día, con la regla de esfuerzo de la v0.8; sustituye la elección del 2026-10-25):** Claude Haiku 5.5 (`claude-haiku-5-5`, Anthropic) por la API de lotes; GLM-5.3 Flash (`z-ai/glm-5.3-flash`, Z.ai) por OpenRouter, fijado al proveedor Z.AI; Qwen3.8 Flash (`qwen/qwen3.8-flash`, Alibaba) como respaldo declarado si GLM-5.3 Flash no pasa la calibración o deja de servirse. Esfuerzo explícito según la regla de la §6.1 (v0.8): `high` para Haiku 5.5 y `max` para GLM-5.3 Flash; sin parámetros de muestreo y con `max_tokens` = 32 768. Motivo: la elección anterior (Claude Opus 5.5 con esfuerzo `high` y Kimi K3) costaba ≈ USD 78 entre ambos jueces, fuera del presupuesto del equipo; la nueva, ≈ USD 2,70 (`FINDINGS-low-cost-judges.md`). Si un juez no pasa la calibración, se usa el otro (§6.1); si ninguno pasa, las dimensiones se reportan de forma descriptiva (§6.4). Ninguna familia coincide con las de los finalistas. Las tarifas se fijan con `SM-D2`. | Autor + compañero + tutor |
| `SM-D5` | Umbrales de la regla de decisión | **Acordada (2026-10-24, autor):** los de la §5: 0,95 (≥ 35/36 caminos) / 0,95 / 4,0 y margen de 0,3 puntos con IC 95 % sobre 0. | Autor + compañero + tutor |
| `SM-D6` | Criterio de calibración | **Acordada (2026-10-24, autor):** la de la §6.4: límite inferior del IC 95 % ≥ 0,50 y 80 % de errores sembrados detectados. **Referencia revisada (2026-10-28, autor; aprobada por el compañero y el tutor el mismo día):** el ICC se calcula contra el consenso de los dos integrantes (v0.10), no contra su media; los umbrales no cambian. | Autor + compañero + tutor |
| `SM-D7` | Calendario | **Acordada (2026-10-24, autor):** las generaciones pueden empezar tras el congelamiento; la calibración se cierra antes de cualquier juicio de los finalistas; las 108 generaciones se ejecutan en una ventana de 48 h. | Autor + compañero |
| `SM-D8` | Parámetros de muestreo y razonamiento | **Cerrada (2026-10-25, autor; aprobada por el compañero y el tutor el 2026-10-27):** la regla de la §2.2. Sustituye a «la misma temperatura para todos» de la v0.2, que no se cumple con los finalistas (N1, N2 de `FINDINGS-prompt-engineering.md`). Coincide con `D-15` del plan de evidencia. | Autor + compañero + tutor |
| `SM-D9` | Errores que cuentan en `SM-P6` y `SM-G2` | **Cerrada (2026-10-28, autor; aprobada por el compañero y el tutor el 2026-11-03):** solo los errores confirmados por un integrante del equipo en la revisión de la §6.3 (v0.11); las marcas de cualquiera de los dos jueces y la verificación determinista no coincidente eligen los casos a revisar. Alternativas descartadas: contar las marcas del juez sin revisión (la dimensión 7 no pasó la calibración) y usar solo la verificación determinista (cubrió 5 de 48 artefactos de la calibración). | Autor + compañero + tutor |

---

## 11. Congelamiento y desviaciones

- El protocolo se congela como versión 1.0 cuando `SM-D1`–`SM-D9` estén cerradas y `R1`–`R4` y `R6`–`R8` cumplidas
  (`R7` desde la v0.9; `SM-D9` y `R8` desde la v0.11).
- Después del congelamiento, todo cambio en métricas, umbrales, juez, muestra o regla de decisión crea una
  versión nueva y una fila aquí, fechada antes de analizar los datos afectados.

**Registro del congelamiento (v1.0, 2026-11-03).**

- **Finalistas:** `deepseek:deepseek-flash`, `openai:gpt-6-luna` y `gemini:gemini-3.8-flash`, con las tarifas de la
  §7.1; línea base y modelo de referencia de las comparaciones: DeepSeek.
- **Prompts** (`docs/04_llm_contracts/prompt_registry.json`):

  | Prompt | Versión | SHA-256 |
  | :--- | :--- | :--- |
  | `cloud.skeleton` | `skeleton-v1` | `0ec9dc224071d764807093dc796551c1da0fec1e9a3e5564787720c605426b4c` |
  | `cloud.node` | `node-v3` | `95d0dad85b43f6e3e40ca920fc57b40cca09bbd0b3fc073dec9f552ab561f08a` |
  | `cloud.regeneration` | `regeneration-v2` | `98d80eea92712bf51f087085c9dbe9e8dbfce49dc4edcb8491182ecf87660a1e` |
  | `eval.judge.node` | `judge-node-v1` | `768145fa294e20dc12bf93fce34b8da3ea243eed486b59642b6131dad720ade6` |
  | `eval.judge.path` | `judge-path-v1` | `f344c60b008cce0597518dddf2feaf9829f4f7acafbd8d38b27784dc199aeba2` |

- **Configuración de la generación:** esqueleto-primero (`SM-D1`) con `RICH_CONTENT_ENABLED=true` y
  `NODE_PROMPT_VERSION=node-v3` (valores por defecto), `SEND_SAMPLING_PARAMS=false` (`SM-D8`) y
  `LLM_MAX_TOKENS_SKELETON` = `LLM_MAX_TOKENS_NODE` = 40 960 (`SM-D3`); el runner rechaza el modo real si falta
  alguno de los dos últimos. Semilla del calendario 20261025, 12 objetivos × 3 repeticiones × 3 modelos = 108
  caminos.
- **Topes de gasto:** USD 11,30 para la generación (`--spend-cap-usd 11.3`) y USD 8,50 para el juicio de los
  finalistas (`SM-D2`).
- **Commit:** las generaciones se lanzan con el árbol limpio desde un commit cuyo `prompt_registry.json` tenga las
  huellas de la tabla; el manifiesto de cada corrida registra el commit y el estado del árbol.
- **Comando** (desde `prototypes/reference_implementation`):
  `SEND_SAMPLING_PARAMS=false LLM_MAX_TOKENS_SKELETON=40960 LLM_MAX_TOKENS_NODE=40960 ../../.venv/bin/python
  scripts/run_model_selection.py --execute --models deepseek:deepseek-flash openai:gpt-6-luna gemini:gemini-3.8-flash
  --spend-cap-usd 11.3 --output-dir ../../data/results/model_selection_<fecha>`.

| Fecha | Versión | Cambio | Motivo | ¿Antes de recolectar? |
| :--- | :--- | :--- | :--- | :--- |
| 2026-10-23 | 0.1 | Borrador inicial. | Etapa de confirmación de `D-07` con juez según `D-14`. | Sí |
| 2026-10-24 | 0.2 | `SM-D1`–`SM-D7` acordadas por el autor: esqueleto-primero con `RICH_CONTENT_ENABLED=true`, dos jueces, umbrales y calibración de la propuesta, cota y tope relativos al humo, y calibración antes de juzgar (no antes de generar). | Decisiones del equipo antes del congelamiento; pendientes de confirmación del compañero y del tutor donde la §10 los nombra. | Sí |
| 2026-10-25 | 0.3 | `SM-D8`: muestreo por defecto de cada proveedor y razonamiento declarado, en lugar de una temperatura común; mismos prompts para los tres modelos como amenaza declarada; prerrequisito `R6` (registro de prompts y parámetros); el congelamiento exige `SM-D8` y `R6`. | Hallazgos N1 y N2: la temperatura común no se aplica con los finalistas. | Sí |
| 2026-10-25 | 0.4 | `SM-D3`: cota de seguridad por tipo de llamada igual para todos los modelos (32 768), verificada en el humo en lugar de estimada; `finish_reason` y respuestas cortadas reportadas aparte; `R5` verifica la cota y el nombre del parámetro. | Con ≈ 6 llamadas de humo y una cola larga, «2 × el máximo del humo» podía truncar y penalizar a un modelo por la configuración (datos del A/B). | Sí |
| 2026-10-25 | 0.5 | `SM-D4`: jueces Claude Opus 5.5 (lotes) y Kimi K3 (OpenRouter, proveedor fijo), Qwen3.8 Max de respaldo; §6.4: el conjunto de calibración sale de 24 caminos regenerados con contenido completo, no del A/B; `R3` cumplido en código. | El A/B no conservó el texto completo de los caminos; decisiones del autor sobre los jueces. | Sí |
| 2026-10-26 | 0.6 | `R5` cumplido; nota de `R6`; la justificación de `SM-D1` cita la cifra corregida del A/B (`D-16`). | Corridas de humo y corrección de la primera pasada del arnés. | Sí |
| 2026-10-27 | 0.7 | `SM-D4`: jueces Claude Haiku 5.5 (lotes) y GLM-5.3 Flash (OpenRouter, proveedor Z.AI), Qwen3.8 Flash de respaldo; §6.1: esfuerzo más alto de cada proveedor, explícito, y `max_tokens` = 32 768; §7: estimación del costo del juez; nota de `R3`. | Presupuesto: Opus 5.5 y Kimi K3 costaban ≈ USD 78; decisión del autor, pendiente del compañero y del tutor. Ningún juez se había ejecutado. | Sí |
| 2026-10-27 | 0.8 | §6.1: el esfuerzo de cada juez es el más alto cuya salida más larga en un piloto de tres ítems queda bajo la mitad de la cota (`high` para Haiku 5.5, `max` para GLM-5.3 Flash), en lugar del más alto documentado; §7: estimación con 8 000 tokens de salida medidos. | Primera calibración de Haiku con `max`: 255/263 respuestas agotaron la cota de 32 768 sin responder, 6/90 juicios válidos, USD 2,15. El nivel se eligió por tokens en un piloto (USD 0,018), sin ver puntuaciones. | Sí: ninguna puntuación de calibración se ha leído ni analizado |
| 2026-10-27 | 0.9 | §7.1: tarifas verificadas de los tres finalistas, estimación de generación recalculada y topes propuestos (borrador de `SM-D2`); prerrequisito propuesto `R7` (tarifas vigentes, caché y franja horaria en el costo); el congelamiento exige también `R7`. | Las tarifas de DeepSeek del catálogo (0,14 / 0,28) no coinciden con la página oficial (0,30 / 1,20 en punta, mitad en valle). El mismo día, el compañero y el tutor aprobaron `SM-D4` (v0.8), `SM-D8`, el borrador de `SM-D2` y `R7`. | Sí |
| 2026-10-28 | 0.10 | §6.4: la referencia humana de la puerta pasa de la media de los dos integrantes a su consenso (filas con acuerdo fijadas, el resto conciliado con motivo escrito); se reportan ambas referencias y el ICC humano–humano antes de conciliar. Umbrales sin cambio. | Primera aplicación de la puerta: ICC humano–humano entre −0,30 y 0,12, puntuaciones concentradas en 5, y errores sembrados que los evaluadores no marcaron; con esa referencia, el ICC no puede distinguir un juez válido de uno inválido. Decisión del autor (opción B2), aprobada por el compañero y el tutor el mismo día. | **No:** se decidió tras leer las puntuaciones de los jueces; el autor vio la clave y las dimensiones 4 y 7 de los jueces. Se declara en la §6.4 |
| 2026-10-28 | 0.11 | §3.1, §5 y §6.3: `SM-P6` y `SM-G2` cuentan solo errores confirmados por el equipo; las marcas de al menos un juez y la verificación determinista no coincidente eligen los casos a revisar, sin modelo ni brazo. Nueva decisión `SM-D9` y prerrequisito `R8`; el congelamiento exige ambos. | La dimensión 7 no pasó la calibración, pero la detección de errores sembrados sí (6/6 y 5/6); la verificación determinista cubre pocos artefactos (5/48). Decisión del autor, pendiente del compañero y del tutor. | Sí: antes de generar y juzgar a los finalistas; después de leer la calibración |
| 2026-10-26 | 0.5 (sin cambio de diseño) | Muestra regenerada de §6.4: 23/24 caminos (12 esqueleto-primero, 11 one-shot). El one-shot faltante se reporta como fallo de validez y no se regenera; la comparación de expertos por pares queda en 11 objetivos. §6.5 se refiere a los caminos regenerados. | El modelo propuso valores de `feedback_category` fuera del enumerado en los tres intentos; decisión del autor de tratarlo como en el A/B. | Sí |
| 2026-11-03 | 0.12 | `SM-D3`: cota de generación 32 768 → 40 960 para el esqueleto y el nodo; el umbral de holgura de `P6-4` pasa a 20 480. La cota de los jueces (§6.1) sigue en 32 768 y deja de describirse como «la misma de `SM-D3`». | El piloto por bloques alcanzó 16 622 tokens (50,7 % de la cota anterior) sin truncar, por encima de la mitad; `SM-D3` exige subirla antes de congelar. | Sí: antes de generar y juzgar a los finalistas |
| 2026-11-03 | 0.13 | `SM-D1`: las versiones de prompt vigentes pasan a `skeleton-v1`, `node-v3` y `regeneration-v2` (formato por bloques). `R5`: verificado de nuevo con el piloto `r3` en lugar de un humo aparte. `SM-D8`: el runner se niega a correr en modo real con `SEND_SAMPLING_PARAMS=true`, el valor por defecto del servicio. `SM-D9` cerrada: el compañero y el tutor la aprueban. | El texto de `SM-D1` seguía nombrando `node-v2`; la corrida `v1` del piloto se lanzó con `SEND_SAMPLING_PARAMS=true` contra `SM-D8`. Ninguna regla cambia. | Sí: antes de generar y juzgar a los finalistas |
| 2026-11-03 | 1.0 | **Congelamiento.** Tarifas revalidadas sin cambios y topes fijados (`SM-D2` cerrada); registro de prompts, configuración y comando (§11). §6.2: el renderizado del juez y de la revisión de la §6.3 incluye los datos de los bloques `VISUAL`. `SM-D3`: el runner rechaza el modo real sin la cota de 40 960; se registra que las corridas `v1` y `r3` del piloto no enviaron cota. `R5`: se corrige la nota de la v0.13 (el piloto no verificó los nombres de cota). | Las decisiones `SM-D1`–`SM-D9` están cerradas y `R1`–`R8` cumplidos. Al preparar el congelamiento se vio que la figura de un bloque `VISUAL` no llegaba al juez ni a la revisión de errores y que el piloto había corrido sin cota de salida. | Sí: antes de generar y juzgar a los finalistas |

---

## Anexo A — Borrador de anclas de la rúbrica (1–5)

Las puntuaciones 2 y 4 son intermedias entre los descriptores adyacentes.

| Dimensión | 1 | 3 | 5 |
| :--- | :--- | :--- | :--- |
| 1. Alineación con el objetivo y la destreza curricular | El contenido no corresponde a la destreza del fragmento curricular. | Cubre la destreza de forma parcial o con desvíos hacia otros temas. | Cubre la destreza completa y solo ella, con el alcance del grado. |
| 2. Progresión cognitiva y coherencia con Bloom | Los niveles no progresan o contradicen el nivel declarado. | Progresión reconocible con saltos o niveles mal etiquetados. | Progresión clara de recordar/comprender a aplicar/analizar, coherente con lo declarado. |
| 3. Claridad y adecuación al grado | Confuso o inadecuado para estudiantes de 12–15 años. | Comprensible con esfuerzo; vocabulario o longitud poco ajustados. | Claro, conciso y con vocabulario apropiado para el grado. |
| 4. Calidad de la evaluación formativa y de los distractores | Sin evaluación válida, o distractores absurdos o con más de una respuesta correcta. | Evaluación válida con distractores poco plausibles o repetidos. | Una sola respuesta correcta; cada distractor refleja un error real y distinto. |
| 5. Tratamiento de errores conceptuales | No anticipa ni aborda errores comunes. | Menciona errores comunes sin explicarlos o sin conectarlos con la retroalimentación. | Anticipa errores comunes y los explica con pistas o retroalimentación útiles. |
| 6. Carga de trabajo docente para revisar y aprobar | Requiere rehacer el contenido. | Requiere varias correcciones puntuales. | Se aprueba sin cambios o con retoques menores. |
| 7. Corrección | Contiene al menos un error que cambia un resultado o enseña algo falso. | Errores menores de notación o redacción sin afectar el resultado. | Sin errores verificables. |
