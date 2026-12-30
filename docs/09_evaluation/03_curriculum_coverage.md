# Cobertura Curricular del Prototipo (EGB Superior)

| Campo | Valor |
| :--- | :--- |
| **Fecha** | 2026-11-02 (actualizada el 2026-11-13 con la ampliación a 30 destrezas) |
| **Pregunta** | ¿Qué parte de las destrezas con criterios de desempeño de Matemática y Ciencias Naturales del subnivel Superior usa hoy el prototipo, en el catálogo del portal y en el conjunto de evaluación de `OE1`? |
| **Fuente** | MINEDUC, *Currículo de los Niveles de Educación Obligatoria — Subnivel Superior*, 2.ª edición, 2019 ([`EGB-Superior.pdf`](https://educacion.gob.ec/wp-content/uploads/downloads/2019/09/EGB-Superior.pdf)), la misma edición que citan las semillas del RAG y el conjunto dorado. Matrices de destrezas de Ciencias Naturales (pp. 204–212) y de Matemática (pp. 388–396). |
| **Alcance** | Solo las dos asignaturas del prototipo (Matemática y Ciencias Naturales) del subnivel Superior (8.º–10.º EGB). No se revisaron los criterios de evaluación (`CE.`) ni los indicadores (`I.`). |
| **Relación** | Insumo para la decisión `B-O5` (hoy `B-D14`) de `PLAN-block-artifacts.md` y para el alcance de `OE1` en [`MODEL_SELECTION_PROTOCOL.md`](../../thesis/MODEL_SELECTION_PROTOCOL.md). |

## 1. Resumen

> **Actualización 2026-11-13 (`D-25`).** El 2026-11-12 el corpus del RAG y el catálogo del portal pasaron de 13 a
> **30 destrezas**, todas imprescindibles y al menos una por bloque (18 % de las 164 y 29,7 % de las 101
> imprescindibles), según `PLAN-curriculum-expansion.md`
> y `FINDINGS-curriculum-expansion.md`.
> La corrida exploratoria con las 17 nuevas no se hizo (autor, 2026-11-13): la evidencia de generación sigue en los
> 12 objetivos del conjunto dorado, que conservan su destreza en primer lugar con el corpus ampliado
> ([`REGRESION.md`](../../data/results/retrieval_snapshot_2026-11-12_despues/REGRESION.md)). El resto de esta
> revisión describe el estado del 2026-11-02, salvo la columna nueva de la §3 y el estado de la §8.

El currículo define **164 destrezas** para estas dos asignaturas en el subnivel Superior: 95 de Matemática y 69 de
Ciencias Naturales. De ellas, **101 son básicos imprescindibles** y 63 básicos deseables.

A fecha 2026-11-12 (`D-25`), el catálogo del portal y el corpus RAG cubren **30 destrezas imprescindibles** (18 % de
las 164 totales y 29,7 % de las 101 imprescindibles), con al menos una destreza en cada uno de los ocho bloques de
Matemática y Ciencias Naturales (columna «En el RAG (2026-11-12)» de la §3). La línea base inicial del 2026-11-02
contaba con **13 destrezas** (8 % del total, 13 % de las imprescindibles), y el **conjunto dorado de evaluación**
conserva **12 de esas 13** (M.4.1.18 quedó solo en el RAG).

En consecuencia, aunque el catálogo y el RAG ya incluyen destrezas de todos los bloques, **la evidencia empírica de
generación (12 objetivos)** no cubre **Geometría y medida** (22 destrezas, 14 imprescindibles), **Estadística y
probabilidad** (12 destrezas, 8 imprescindibles), **Ciencia en acción** (9 destrezas, 1 imprescindible) ni funciones no
lineales como la función cuadrática (M.4.1.57) o la ecuación de segundo grado (M.4.1.59).

## 2. Destrezas usadas hoy

| Código | Nivel | Uso | Tema en la semilla | Grado asignado por el prototipo |
| :--- | :--- | :--- | :--- | :--- |
| M.4.1.8 | Imprescindible | Evaluación y RAG | Lenguaje algebraico y traducción de enunciados | 8.º |
| M.4.1.10 | Imprescindible | Evaluación y RAG | Ecuaciones de primer grado con una incógnita en Z | 8.º |
| M.4.1.18 | Imprescindible | Solo RAG | Potencias de números racionales | 8.º |
| M.4.1.20 | Imprescindible | Evaluación y RAG | Ecuaciones de primer grado con una incógnita en Q | 9.º |
| M.4.1.21 | Imprescindible | Evaluación y RAG | Inecuaciones de primer grado con una incógnita en Q | 9.º |
| M.4.1.55 | Imprescindible | Evaluación y RAG | Sistemas de dos ecuaciones lineales: métodos algebraicos | 10.º |
| M.4.1.56 | Imprescindible | Evaluación y RAG | Modelado con funciones lineales y sistemas 2×2 | 10.º |
| CN.4.1.3 | Imprescindible | Evaluación y RAG | Células: estructura, función y diversidad | 8.º |
| CN.4.2.3 | Imprescindible | Evaluación y RAG | Sistema inmunitario e inmunización | 9.º |
| CN.4.3.8 | Imprescindible | Evaluación y RAG | Masa, fuerza y aceleración | 9.º |
| CN.4.3.9 | Imprescindible | Evaluación y RAG | Densidad de sólidos, líquidos y gases | 8.º |
| CN.4.4.7 | Imprescindible | Evaluación y RAG | Ciclos biogeoquímicos: oxígeno y carbono | 10.º |
| CN.4.4.10 | Imprescindible | Evaluación y RAG | Cambio climático y criósfera | 10.º |

Los 13 códigos existen en el PDF con el mismo texto que citan las semillas
(`prototypes/reference_implementation/src/cloud_generation_service/rag/curriculum_data/seed_*_egb.json`). El
conjunto dorado está en [`golden_set_2026-10-21.json`](../../data/results/golden_set_2026-10-21.json).

## 3. Cobertura por bloque curricular

| Bloque | Destrezas | Imprescindibles | Deseables | En el RAG | En el RAG (2026-11-12) | En la evaluación |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| M.4.1 Álgebra y funciones | 61 | 40 | 21 | 7 | 11 | 6 |
| M.4.2 Geometría y medida | 22 | 14 | 8 | **0** | 3 | **0** |
| M.4.3 Estadística y probabilidad | 12 | 8 | 4 | **0** | 2 | **0** |
| CN.4.1 Los seres vivos y su ambiente | 17 | 12 | 5 | 1 | 3 | 1 |
| CN.4.2 Cuerpo humano y salud | 7 | 5 | 2 | 1 | 2 | 1 |
| CN.4.3 Materia y energía | 19 | 10 | 9 | 2 | 4 | 2 |
| CN.4.4 La Tierra y el Universo | 17 | 11 | 6 | 2 | 4 | 2 |
| CN.4.5 Ciencia en acción | 9 | 1 | 8 | 0 | 1 | 0 |
| **Total** | **164** | **101** | **63** | **13** | **30** | **12** |

## 4. Brechas principales

- **Geometría y medida (M.4.2), sin cobertura.** Imprescindibles: conjuntos (M.4.2.4); semejanza (M.4.2.5, 6, 10);
  construcción y congruencia de triángulos (M.4.2.8, 9); perímetro y área de triángulos (M.4.2.11); rectas y puntos
  notables (M.4.2.12); teorema de Pitágoras (M.4.2.15); razones trigonométricas (M.4.2.16); áreas de polígonos y
  figuras compuestas (M.4.2.18, 19); áreas y volúmenes de cuerpos (M.4.2.20, 21).
- **Estadística y probabilidad (M.4.3), sin cobertura.** Imprescindibles: tablas de frecuencias y su representación
  gráfica (M.4.3.1–3), estudio estadístico y variables (M.4.3.4, 5), tendencia central y dispersión (M.4.3.7),
  probabilidad empírica y conteo (M.4.3.9, 10).
- **Funciones no lineales.** Imprescindibles: función cuadrática (M.4.1.57) y ecuación de segundo grado
  (M.4.1.59). Deseables: funciones potencia (M.4.1.51) y propiedades de las raíces (M.4.1.58, 60, 61).
- **Resto de Álgebra y funciones.** Sin cobertura, entre otras imprescindibles: conjuntos Z, Q, I y R y sus
  operaciones (M.4.1.1–5, 13–17, 26, 28, 30–32), polinomios y productos notables (M.4.1.23, 24, 33), notación
  científica (M.4.1.34), intervalos (M.4.1.39), funciones y sus características (M.4.1.46–50) y la lectura gráfica
  de ecuaciones y sistemas lineales (M.4.1.53, 54).
- **Ciencias Naturales.** Una o dos destrezas por bloque. Sin cobertura, entre otras imprescindibles: tejidos, ciclo
  celular y reproducción (CN.4.1.4–8), cadenas tróficas y flujo de energía (CN.4.1.10–12), evolución (CN.4.1.14,
  16), virus y bacterias (CN.4.2.2, 7), movimiento y fuerzas equilibradas (CN.4.3.1, 3, 5), presión (CN.4.3.12),
  gravitación (CN.4.3.14, 15), el universo y el sistema solar (CN.4.4.1, 3, 4) y procesos geológicos (CN.4.4.15–17).

## 5. Implicaciones

1. **Catálogo del portal.** El buscador de destrezas del asistente (D-04) lista lo que indexa el RAG
   (`rag/retriever.py`, `list_skills`): inicialmente las 13 destrezas de la §2 y, desde el 2026-11-12 (`D-25`), las
   **30 destrezas imprescindibles** distribuidas en los ocho bloques (ver §3 y `PLAN-curriculum-expansion.md`). Las 17
   destrezas añadidas no cuentan con evidencia empírica de generación (`CC-01`).
2. **Cargador de PDF.** El retriever también indexa los PDF que se pongan en `rag/curriculum_data/`, pero la carpeta
   no tiene ninguno. El cargador (`PDFCurriculumLoader`) solo reconoce códigos de Matemática (`M.4.1`–`M.4.3`) y
   asigna todos los fragmentos a un grado por defecto (9.º), así que no basta con copiar el PDF para ampliar el
   catálogo: faltarían Ciencias Naturales, el grado y los conceptos y errores frecuentes que traen las semillas.
3. **Grado de cada destreza.** La matriz del MINEDUC no asigna destrezas a 8.º, 9.º o 10.º: las presenta para todo
   el subnivel. El grado de las semillas es una secuenciación del prototipo, como ya declara la nota
   `grade_placement_note` del conjunto dorado. Si hace falta justificar la ubicación por grado, los textos escolares
   del MINEDUC por grado son una fuente posible; no se revisaron aquí.
4. **Evaluación `OE1` y decisión `B-O5`.** La comparación de modelos cubre ecuaciones e inecuaciones lineales,
   sistemas 2×2, lenguaje algebraico y seis temas de Ciencias Naturales. Sus resultados no se pueden extender a
   geometría, estadística o funciones no lineales. Si se mantienen los 12 objetivos, la limitación debe nombrar
   esos bloques. Si se agregan objetivos, las 14 destrezas imprescindibles de geometría y las dos de funciones
   cuadráticas son los candidatos naturales. Estadística pediría además un tipo de visualización que no existe
   (histograma o diagrama de barras).

## 6. Método y verificación

1. Texto del PDF con `pdftotext -layout`. Las matrices se localizaron por su título («Matriz de destrezas con
   criterios de desempeño…») y se separaron por párrafos; cada párrafo con un único código `M.4.x.y` o `CN.4.x.y`
   es una destreza. Se excluyeron los códigos con prefijo (`I.M…`, `CE.M…`, `O.M…`). Resultado: 95 destrezas de
   Matemática y 69 de Ciencias Naturales, sin huecos en la numeración.
2. **Imprescindible o deseable.** El PDF lo marca solo con el sombreado de la celda (azul en Matemática, verde en
   Ciencias Naturales; blanco para deseable), según la leyenda de cada matriz. Se tomaron las coordenadas de cada
   código con `pdftohtml -xml`, se renderizaron las páginas con `pdftoppm -r 108` (la misma escala) y se clasificó
   cada celda por el color de los píxeles a izquierda y derecha del código en su propia línea.
3. **Comprobación visual** contra las páginas renderizadas: M.4.1.12–25 (p. 389), M.4.2.3–16 (p. 393) y
   CN.4.1.1–9 (p. 204). Las tres coinciden. En todas las celdas sombreadas el voto supera al blanco por un margen
   amplio; los pocos píxeles blancos corresponden a los bordes de la celda.
4. **Cruce** con las semillas del RAG y el conjunto dorado por `curriculum_standard_code`.

## 7. Limitaciones

- El texto de las destrezas sale del PDF y se unieron las palabras cortadas al final de línea; puede quedar algún
  corte. Para citar una destreza, usar el PDF.
- La clasificación por sombreado se verificó a ojo en tres páginas, no en las 18.
- No se revisaron otras asignaturas, los criterios de evaluación ni los indicadores.

## 8. Decisiones abiertas

La revisión abre nueve decisiones. Cada una vive en el documento que la gobierna; esta tabla las reúne con la
recomendación de la revisión. El estado al 2026-11-03 está debajo de la tabla.

| ID | Decisión | Dónde se registra | Plazo | Recomendación de la revisión |
| :--- | :--- | :--- | :--- | :--- |
| `B-O5` | Objetivos del banco de `OE1`: mantener los 12 o agregar geometría y función cuadrática. | `PLAN-block-artifacts.md` §2 | Antes del congelamiento | Mantener los 12. |
| `D-17` | Redacción del alcance curricular de la tesis («STEM de EGB Superior» frente a lo que cubre la evidencia). | `MANUSCRIPT_EVIDENCE_PLAN.md` §11 | Antes del congelamiento | Mantener «STEM» y nombrar en límites los bloques sin cobertura. |
| `D-18` | Objetivos de la rúbrica de expertos, la usabilidad docente y la calibración `V-07`. | `MANUSCRIPT_EVIDENCE_PLAN.md` §11 | Antes de diseñar la rúbrica y la usabilidad | Los mismos 12 objetivos; tareas de usabilidad guionadas sobre ellos. |
| `CC-01` | Ampliar el catálogo del portal más allá de las 13 destrezas: (a) mantener 13 como alcance de demostración; (b) cargar los textos de las 164 sin conceptos clave ni errores frecuentes, lo que debilita RF-02 («fragmentos verificados»); (c) redactar fichas completas de las 101 imprescindibles. | Este documento | Después del congelamiento | (a) para la tesis; (c) como trabajo futuro. |
| `CC-02` | Cargador de PDF (`PDFCurriculumLoader`): corregirlo (códigos de Ciencias Naturales, grado, nivel) o retirarlo y declararlo. | Este documento | Con `CC-01` | Retirarlo si `CC-01` queda en (a). |
| `CC-03` | Grado de cada destreza: mantener la secuenciación del prototipo y declararla, apoyarla en los textos escolares del MINEDUC por grado, o permitir la destreza en todo el subnivel. | Este documento | Antes de redactar el capítulo 3 | Mantenerla y declararla, como hace el conjunto dorado. |
| `B-O9` | Orden de las visualizaciones posteriores al congelamiento y un gráfico estadístico (histograma o barras) que ningún ADR prevé. | `PLAN-block-artifacts.md` §2 | Después del congelamiento | `GEOMETRY`, luego el gráfico estadístico, luego funciones no lineales. |
| `D-19` | Porción curricular de cada nivel: el banco Edge (15 ejercicios de Matemática) cubre números, geometría, estadística, probabilidad y función cuadrática; la nube cubre álgebra lineal y Ciencias Naturales. | `MANUSCRIPT_EVIDENCE_PLAN.md` §11 | Antes de redactar el capítulo 6 | Declarar la diferencia y etiquetar cada ítem del banco con su código de destreza. |
| `CC-04` | Campo imprescindible/deseable en el catálogo para marcar o contar destrezas. Cambia un contrato. | Este documento | Solo si `CC-01` amplía el catálogo | No hacerlo mientras el catálogo tenga 13 destrezas. |

**Estado al 2026-11-03** (autor y compañero):

- `B-O5` → `B-D14`: se mantienen los 12 objetivos. Ratificada por el tutor el 2026-11-03.
- `D-17`: opción (b), «STEM» con los bloques sin cobertura nombrados en los capítulos 1 y 7. Ratificada por
  el tutor el 2026-11-03.
- `D-18`: cerrada, opción (a): los mismos 12 objetivos en la rúbrica, la usabilidad y `V-07`.
- `D-19`: alinear el banco Edge con las destrezas de Matemática de la nube, en lugar de solo declarar la diferencia.
  Forma (2026-11-03, opción 1): medir con el banco v9 en `VE-D3`, que ya cubre las seis destrezas, y declarar la
  correspondencia ítem → destreza de la §9; sin ítems nuevos. Ciencias Naturales queda fuera del banco.
- `CC-01` a `CC-04` y `B-O9`: abiertas, para después del congelamiento.

**Estado al 2026-11-13** (`D-25`, autor y compañero, 2026-11-12; cierre del autor, 2026-11-13):

- `CC-01`: opción intermedia entre (a) y (c): fichas completas de 30 destrezas imprescindibles, al menos una por
  bloque (`CE-D2`, `CE-D3` del plan de ampliación). Sin corrida de generación sobre las 17 nuevas.
- `CC-02`: el cargador de PDF queda como está (`CE-D3`).
- `CC-03`: las 17 destrezas nuevas toman el primer grado en que las cita el texto escolar del MINEDUC de 2025; las
  13 anteriores conservan el grado con que se evaluaron. Seis de ellas aparecen en otro grado en esos textos y se
  declaran en el capítulo 3 (`CE-D4`).
- `CC-04` y `B-O9`: sin cambios; `B-O9` quedó en la rama `feature/figuras-funcion-geometria` (Fase 3 cancelada).

## 9. Banco de retroalimentación Edge (v9) frente a las destrezas (`D-19`)

`D-19` acordó alinear el banco Edge con las destrezas de Matemática de la nube. La forma elegida (2026-11-03) es la
opción 1: medir con el banco v9 en `VE-D3` y declarar esta correspondencia, sin cambiar el banco. El banco v9
(`banco_prompts_v9.json`, 30 ítems y 36 turnos) ya cubre las
seis destrezas de Matemática que usa la nube; el v7 (15 ítems) solo cubría tres.

**Método.** Cada ítem se asignó a la destreza cuyo texto describe mejor el ejercicio, a partir del enunciado y del
tema de origen del banco (`C0xx`). «Otras» son destrezas que el ejercicio también ejercita. Es una lectura del
autor y del asistente, no una validación externa; dos asignaciones son discutibles: `media_ecuacion_resultado_decimal`
lleva el rótulo «ecuaciones en R» (M.4.1.38), pero su solución es racional y por eso cuenta también para M.4.1.20, y
los dos ítems de función lineal se asignaron a M.4.1.50 y no a M.4.1.56 (problemas de texto). El reparto proporcional
(`razonamiento_presupuesto`) no tiene una destreza equivalente en la matriz del subnivel Superior.

| Ítem | Categoría | Nivel | Turnos | Tema del banco | Destreza principal | Otras | Nivel de la destreza | Destreza de la nube |
| :--- | :--- | :--- | ---: | :--- | :--- | :--- | :--- | :--- |
| `corta_racionales_decimal` | corta | 1 | 1 | C005 | M.4.1.14 | — | Imprescindible |  |
| `corta_propiedad_distributiva` | corta | 2 | 1 | C022 | M.4.1.17 | — | Imprescindible |  |
| `corta_notacion_cientifica` | corta | 3 | 1 | C015 | M.4.1.34 | — | Imprescindible |  |
| `media_funcion_lineal` | media | 1 | 1 | C002 | M.4.1.50 | — | Imprescindible |  |
| `media_semejanza_thales` | media | 2 | 1 | C007 | M.4.2.6 | — | Imprescindible |  |
| `media_inecuaciones` | media | 3 | 1 | C019 | M.4.1.21 | — | Imprescindible | Sí (M.4.1.21) |
| `extensa_medidas_tendencia_central` | extensa | 1 | 1 | C004 | M.4.3.7 | — | Imprescindible |  |
| `extensa_volumen_solidos` | extensa | 2 | 1 | C012 | M.4.2.22 | M.4.2.21 | Deseable |  |
| `extensa_probabilidad_combinatoria` | extensa | 3 | 1 | C008 | M.4.3.10 | — | Imprescindible |  |
| `razonamiento_pitagoras` | razonamiento | 1 | 1 | C003 | M.4.2.15 | — | Imprescindible |  |
| `razonamiento_sistema_ecuaciones` | razonamiento | 2 | 1 | C016 | M.4.1.56 | M.4.1.55 | Imprescindible | Sí (M.4.1.55, M.4.1.56) |
| `razonamiento_presupuesto` | razonamiento | 3 | 1 | C027 | Sin equivalente en la matriz del subnivel | — | — |  |
| `multiturno_funcion_cuadratica` | multiturno | 1 | 2 | C009 | M.4.1.57 | — | Imprescindible |  |
| `multiturno_razones_trigonometricas` | multiturno | 2 | 2 | C013 | M.4.2.16 | — | Imprescindible |  |
| `multiturno_racionalizacion` | multiturno | 3 | 2 | C020 | M.4.1.36 | — | Deseable |  |
| `corta_operaciones_enteros` | corta | 1 | 1 | C010 | M.4.1.7 | M.4.1.3 | Deseable |  |
| `corta_suma_fracciones_decimal` | corta | 2 | 1 | C022 | M.4.1.16 | — | Imprescindible |  |
| `corta_notacion_cientifica_forma` | corta | 3 | 1 | C015 | M.4.1.34 | — | Imprescindible |  |
| `media_ecuacion_resultado_decimal` | media | 1 | 1 | C028 | M.4.1.38 | M.4.1.20 | Imprescindible | Sí (M.4.1.20) |
| `media_factoreo_cuadratica` | media | 2 | 1 | C026 | M.4.1.59 | — | Imprescindible |  |
| `media_inecuacion_sin_dividir` | media | 3 | 1 | C019 | M.4.1.21 | — | Imprescindible | Sí (M.4.1.21) |
| `extensa_mediana_sin_ordenar` | extensa | 1 | 1 | C004 | M.4.3.7 | — | Imprescindible |  |
| `extensa_area_hexagono` | extensa | 2 | 1 | C023 | M.4.2.18 | — | Imprescindible |  |
| `extensa_probabilidad_permutaciones` | extensa | 3 | 1 | C008 | M.4.3.10 | — | Imprescindible |  |
| `razonamiento_probabilidad_empirica` | razonamiento | 1 | 1 | C014 | M.4.3.9 | — | Imprescindible |  |
| `razonamiento_planteo_ecuacion` | razonamiento | 2 | 1 | C001 | M.4.1.10 | M.4.1.8 | Imprescindible | Sí (M.4.1.10, M.4.1.8) |
| `razonamiento_formula_general` | razonamiento | 3 | 1 | C026 | M.4.1.59 | — | Imprescindible |  |
| `multiturno_signos_enteros` | multiturno | 1 | 2 | C010 | M.4.1.7 | M.4.1.3 | Deseable |  |
| `multiturno_pendiente_recta` | multiturno | 2 | 2 | C002 | M.4.1.50 | — | Imprescindible |  |
| `multiturno_coeficiente_binomial` | multiturno | 3 | 2 | C024 | M.4.3.11 | — | Deseable |  |

**Resumen.** Por bloque, el banco tiene 18 ítems de Álgebra y funciones (M.4.1), 5 de Geometría y medida (M.4.2),
6 de Estadística y probabilidad (M.4.3) y 1 sin equivalente; no tiene Ciencias Naturales. El **subconjunto alineado con la nube**
son 5 ítems de un turno (5 de los 36 turnos):

| Destreza de la nube | Ítems del banco v9 |
| :--- | :--- |
| M.4.1.8 Lenguaje algebraico | `razonamiento_planteo_ecuacion` (como destreza secundaria) |
| M.4.1.10 Ecuaciones en Z | `razonamiento_planteo_ecuacion` |
| M.4.1.20 Ecuaciones en Q | `media_ecuacion_resultado_decimal` (como destreza secundaria) |
| M.4.1.21 Inecuaciones en Q | `media_inecuaciones`, `media_inecuacion_sin_dividir` |
| M.4.1.55 Sistemas 2×2, métodos algebraicos | `razonamiento_sistema_ecuaciones` (como destreza secundaria) |
| M.4.1.56 Problemas con funciones lineales y sistemas | `razonamiento_sistema_ecuaciones` |

**Uso en la tesis.** Con uno o dos ítems por destreza, los resultados de `T1` por destreza son descriptivos
(`EV-S10` del protocolo Edge); la unidad de inferencia sigue siendo el banco completo. La tesis puede afirmar que el
banco Edge cubre las seis destrezas de Matemática de la nube, no que el modelo local rinde de cierta forma en cada
destreza. Las seis destrezas de Ciencias Naturales quedan fuera del banco: sus ejercicios y el verificador de pasos
revisan cálculos matemáticos.

## Anexo A. Lista completa de destrezas

**Uso:** *Evaluación* = objetivo del conjunto dorado y fragmento del RAG; *RAG* = solo fragmento del RAG; vacío =
no usada.

### Matemática · Bloque 1: Álgebra y funciones

| Código | Nivel | Uso | Destreza |
| :--- | :--- | :--- | :--- |
| M.4.1.1 | Imprescindible |  | Reconocer los elementos del conjunto de números enteros Z, ejemplificando situaciones reales en las que se utilizan los números enteros negativos. |
| M.4.1.2 | Imprescindible |  | Establecer relaciones de orden en un conjunto de números enteros, utilizando la recta numérica y la simbología matemática (=, <, ≤, >, ≥). |
| M.4.1.3 | Imprescindible |  | Operar en Z (adición, sustracción, multiplicación) de forma numérica, aplicando el orden de operación. |
| M.4.1.4 | Imprescindible |  | Deducir y aplicar las propiedades algebraicas (adición y multiplicación) de los números enteros en operaciones numéricas. |
| M.4.1.5 | Imprescindible |  | Calcular la potencia de números enteros con exponentes naturales. |
| M.4.1.6 | Deseable |  | Calcular raíces de números enteros no negativos que intervienen en expresiones matemáticas. |
| M.4.1.7 | Deseable |  | Realizar operaciones combinadas en Z aplicando el orden de operación, y verificar resultados utilizando la tecnología. |
| M.4.1.8 | Imprescindible | Evaluación | Expresar enunciados simples en lenguaje matemático (algebraico) para resolver problemas. |
| M.4.1.9 | Imprescindible |  | Aplicar las propiedades algebraicas (adición y multiplicación) de los números enteros en la suma de monomios homogéneos y la multiplicación de términos algebraicos. |
| M.4.1.10 | Imprescindible | Evaluación | Resolver ecuaciones de primer grado con una incógnita en Z en la solución de problemas. |
| M.4.1.11 | Imprescindible |  | Resolver inecuaciones de primer grado con una incógnita en Z, de manera analítica, en la solución de ejercicios numéricos y problemas. |
| M.4.1.12 | Deseable |  | Resolver y plantear problemas de aplicación con enunciados que involucren ecuaciones o inecuaciones de primer grado con una incógnita en Z, e interpretar y juzgar la validez de las soluciones obtenidas dentro del contexto del problema. |
| M.4.1.13 | Imprescindible |  | Reconocer el conjunto de los números racionales Q e identificar sus elementos. |
| M.4.1.14 | Imprescindible |  | Representar y reconocer los números racionales como un número decimal y/o como una fracción. |
| M.4.1.15 | Imprescindible |  | Establecer relaciones de orden en un conjunto de números racionales utilizando la recta numérica y la simbología matemática (=, <, ≤, >, ≥). |
| M.4.1.16 | Imprescindible |  | Operar en Q (adición y multiplicación) resolviendo ejercicios numéricos. |
| M.4.1.17 | Imprescindible |  | Aplicar las propiedades algebraicas para la suma y la multiplicación de números racionales en la solución de ejercicios numéricos. |
| M.4.1.18 | Imprescindible | RAG | Calcular potencias de números racionales con exponentes enteros. |
| M.4.1.19 | Deseable |  | Calcular raíces de números racionales no negativos en la solución de ejercicios numéricos (con operaciones combinadas) y algebraicos, atendiendo la jerarquía de la operación. |
| M.4.1.20 | Imprescindible | Evaluación | Resolver ecuaciones de primer grado con una incógnita en Q en la solución de problemas sencillos. |
| M.4.1.21 | Imprescindible | Evaluación | Resolver inecuaciones de primer grado con una incógnita en Q de manera algebraica. |
| M.4.1.22 | Deseable |  | Resolver y plantear problemas de aplicación con enunciados que involucren ecuaciones o inecuaciones de primer grado con una incógnita en Q, e interpretar y juzgar la validez de las soluciones obtenidas dentro del contexto del problema. |
| M.4.1.23 | Imprescindible |  | Definir y reconocer polinomios de grados 1 y 2. |
| M.4.1.24 | Imprescindible |  | Operar con polinomios de grado ≤2 (adición y producto por escalar) en ejercicios numéricos y algebraicos. |
| M.4.1.25 | Deseable |  | Reescribir polinomios de grado 2 con la multiplicación de polinomios de grado 1. |
| M.4.1.26 | Imprescindible |  | Reconocer el conjunto de los números irracionales e identificar sus elementos. |
| M.4.1.27 | Deseable |  | Simplificar expresiones numéricas aplicando las reglas de los radicales. |
| M.4.1.28 | Imprescindible |  | Reconocer el conjunto de los números reales R e identificar sus elementos. |
| M.4.1.29 | Deseable |  | Aproximar números reales a números decimales para resolver problemas. |
| M.4.1.30 | Imprescindible |  | Establecer relaciones de orden en un conjunto de números reales utilizando la recta numérica y la simbología matemática (=, <, ≤, >, ≥). |
| M.4.1.31 | Imprescindible |  | Calcular adiciones y multiplicaciones con números reales y con términos algebraicos aplicando propiedades en R (propiedad distributiva de la suma con respecto al producto). |
| M.4.1.32 | Imprescindible |  | Calcular expresiones numéricas y algebraicas usando las operaciones básicas y las propiedades algebraicas en R. |
| M.4.1.33 | Imprescindible |  | Reconocer y calcular productos notables e identificar factores de expresiones algebraicas. |
| M.4.1.34 | Imprescindible |  | Aplicar las potencias de números reales con exponentes enteros para la notación científica. |
| M.4.1.35 | Deseable |  | Calcular raíces cuadradas de números reales no negativos y raíces cúbicas de números reales, aplicando las propiedades en R. |
| M.4.1.36 | Deseable |  | Reescribir expresiones numéricas o algebraicas con raíces en el denominador utilizando propiedades en R (racionalización). |
| M.4.1.37 | Deseable |  | Identificar las raíces como potencias con exponentes racionales para calcular potencias de números reales no negativos con exponentes racionales en R. |
| M.4.1.38 | Imprescindible |  | Resolver ecuaciones de primer grado con una incógnita en R para resolver problemas sencillos. |
| M.4.1.39 | Imprescindible |  | Representar un intervalo en R de manera algebraica y gráfica, y reconocer el intervalo como la solución de una inecuación de primer grado con una incógnita en R. |
| M.4.1.40 | Deseable |  | Resolver de manera geométrica una inecuación lineal con dos incógnitas en el plano cartesiano sombreando la solución. |
| M.4.1.41 | Deseable |  | Resolver un sistema de inecuaciones lineales con dos incógnitas de manera gráfica (en el plano) y reconocer la zona común sombreada como solución del sistema. |
| M.4.1.42 | Deseable |  | Calcular el producto cartesiano entre dos conjuntos para definir relaciones binarias (subconjuntos), representándolas con pares ordenados. |
| M.4.1.43 | Deseable |  | Identificar relaciones reflexivas, simétricas, transitivas y de equivalencia sobre un subconjunto del producto cartesiano. |
| M.4.1.44 | Deseable |  | Definir y reconocer funciones de manera algebraica y de manera gráfica, con diagramas de Venn, determinando su dominio y recorrido en Z. |
| M.4.1.45 | Deseable |  | Representar funciones de forma gráfica, con barras, bastones y diagramas circulares, y analizar sus características. |
| M.4.1.46 | Imprescindible |  | Elaborar modelos matemáticos sencillos como funciones en la solución de problemas. |
| M.4.1.47 | Imprescindible |  | Definir y reconocer funciones lineales en Z, con base en tablas de valores, de formulación algebraica y/o representación gráfica, con o sin el uso de la tecnología. |
| M.4.1.48 | Imprescindible |  | Reconocer funciones crecientes y decrecientes a partir de su representación gráfica o tabla de valores. |
| M.4.1.49 | Imprescindible |  | Definir y reconocer una función real identificando sus características: dominio, recorrido, monotonía, cortes con los ejes. |
| M.4.1.50 | Imprescindible |  | Definir y reconocer una función lineal de manera algebraica y gráfica (con o sin el empleo de la tecnología), e identificar su monotonía a partir de la gráfica o su pendiente. |
| M.4.1.51 | Deseable |  | Definir y reconocer funciones potencia con n=1, 2, 3, representarlas de manera gráfica e identificar su monotonía. |
| M.4.1.52 | Imprescindible |  | Representar e interpretar modelos matemáticos con funciones lineales, y resolver problemas. |
| M.4.1.53 | Imprescindible |  | Reconocer la recta como la solución gráfica de una ecuación lineal con dos incógnitas en R. |
| M.4.1.54 | Imprescindible |  | Reconocer la intersección de dos rectas como la solución gráfica de un sistema de dos ecuaciones lineales con dos incógnitas. |
| M.4.1.55 | Imprescindible | Evaluación | Resolver un sistema de dos ecuaciones lineales con dos incógnitas de manera algebraica, utilizando los métodos de determinante (Cramer), de igualación, y de eliminación gaussiana. |
| M.4.1.56 | Imprescindible | Evaluación | Resolver y plantear problemas de texto con enunciados que involucren funciones lineales y sistemas de dos ecuaciones lineales con dos incógnitas; e interpretar y juzgar la validez de las soluciones obtenidas dentro del contexto del problema. |
| M.4.1.57 | Imprescindible |  | Definir y reconocer una función cuadrática de manera algebraica y gráfica, determinando sus características: dominio, recorrido, monotonía, máximos, mínimos y paridad. |
| M.4.1.58 | Deseable |  | Reconocer los ceros de la función cuadrática como la solución de la ecuación de segundo grado con una incógnita. |
| M.4.1.59 | Imprescindible |  | Resolver la ecuación de segundo grado con una incógnita de manera analítica (por factoreo, completación de cuadrados, fórmula binomial) en la solución de problemas. |
| M.4.1.60 | Deseable |  | Aplicar las propiedades de las raíces de la ecuación de segundo grado con una incógnita para resolver problemas. |
| M.4.1.61 | Deseable |  | Resolver (con apoyo de las TIC) y plantear problemas con enunciados que involucren modelos con funciones cuadráticas, e interpretar y juzgar la validez de las soluciones obtenidas dentro del contexto del problema. |

### Matemática · Bloque 2: Geometría y medida

| Código | Nivel | Uso | Destreza |
| :--- | :--- | :--- | :--- |
| M.4.2.1 | Deseable |  | Definir y reconocer proposiciones simples a las que se puede asignar un valor de verdad para relacionarlas entre sí con conectivos lógicos: negación, disyunción, conjunción, condicionante y bicondicionante; y formar proposiciones compuestas (que tienen un valor de verdad que puede ser determinado). |
| M.4.2.2 | Deseable |  | Definir y reconocer una tautología para la construcción de tablas de verdad. |
| M.4.2.3 | Deseable |  | Conocer y aplicar las leyes de la lógica proposicional en la solución de problemas. |
| M.4.2.4 | Imprescindible |  | Definir y reconocer conjuntos y sus características para operar con ellos (unión, intersección, diferencia, complemento) de forma gráfica y algebraica. |
| M.4.2.5 | Imprescindible |  | Definir e identificar figuras geométricas semejantes, de acuerdo a las medidas de los ángulos y a la relación entre las medidas de los lados, determinando el factor de escala entre las figuras (teorema de Thales). |
| M.4.2.6 | Imprescindible |  | Aplicar la semejanza en la construcción de figuras semejantes, el cálculo de longitudes y la solución de problemas geométricos. |
| M.4.2.7 | Deseable |  | Reconocer y trazar líneas de simetría en figuras geométricas para completarlas o resolverlas. |
| M.4.2.8 | Imprescindible |  | Clasificar y construir triángulos, utilizando regla y compás, bajo condiciones de ciertas medidas de lados y/o ángulos. |
| M.4.2.9 | Imprescindible |  | Definir e identificar la congruencia de dos triángulos de acuerdo a criterios que consideran las medidas de sus lados y/o sus ángulos. |
| M.4.2.10 | Imprescindible |  | Aplicar criterios de semejanza para reconocer triángulos rectángulos semejantes y resolver problemas. |
| M.4.2.11 | Imprescindible |  | Calcular el perímetro y el área de triángulos en la resolución de problemas. |
| M.4.2.12 | Imprescindible |  | Definir y dibujar medianas y baricentro, mediatrices y circuncentro, alturas y ortocentro, bisectrices e incentro en un triángulo. |
| M.4.2.13 | Deseable |  | Plantear y resolver problemas que impliquen la identificación de las características de las rectas y puntos notables de un triángulo. |
| M.4.2.14 | Deseable |  | Demostrar el teorema de Pitágoras utilizando áreas de regiones rectangulares. |
| M.4.2.15 | Imprescindible |  | Aplicar el teorema de Pitágoras en la resolución de triángulos rectángulos. |
| M.4.2.16 | Imprescindible |  | Definir e identificar las relaciones trigonométricas en el triángulo rectángulo (seno, coseno, tangente) para resolver numéricamente triángulos rectángulos. |
| M.4.2.17 | Deseable |  | Resolver y plantear problemas que involucren triángulos rectángulos en contextos reales, e interpretar y juzgar la validez de las soluciones obtenidas dentro del contexto del problema. |
| M.4.2.18 | Imprescindible |  | Calcular el área de polígonos regulares por descomposición en triángulos. |
| M.4.2.19 | Imprescindible |  | Aplicar la descomposición en triángulos en el cálculo de áreas de figuras geométricas compuestas. |
| M.4.2.20 | Imprescindible |  | Construir pirámides, prismas, conos y cilindros a partir de patrones en dos dimensiones (redes), para calcular el área lateral y total de estos cuerpos geométricos. |
| M.4.2.21 | Imprescindible |  | Calcular el volumen de pirámides, prismas, conos y cilindros aplicando las fórmulas respectivas. |
| M.4.2.22 | Deseable |  | Resolver problemas que impliquen el cálculo de volúmenes de cuerpos compuestos (usando la descomposición de cuerpos). |

### Matemática · Bloque 3: Estadística y probabilidad

| Código | Nivel | Uso | Destreza |
| :--- | :--- | :--- | :--- |
| M.4.3.1 | Imprescindible |  | Organizar datos procesados en tablas de frecuencias para definir la función asociada, y representarlos gráficamente con ayuda de las TIC. |
| M.4.3.2 | Imprescindible |  | Organizar datos no agrupados (máximo 20) y datos agrupados (máximo 50) en tablas de distribución de frecuencias: absoluta, relativa, relativa acumulada y acumulada, para analizar el significado de los datos. |
| M.4.3.3 | Imprescindible |  | Representar de manera gráfica, con el uso de la tecnología, las frecuencias: histograma o gráfico con barras (polígono de frecuencias), gráfico de frecuencias acumuladas (ojiva), diagrama circular, en función de analizar datos. |
| M.4.3.4 | Imprescindible |  | Definir y aplicar la metodología para realizar un estudio estadístico: estadística descriptiva. |
| M.4.3.5 | Imprescindible |  | Definir y utilizar variables cualitativas y cuantitativas. |
| M.4.3.6 | Deseable |  | Definir y aplicar niveles de medición: nominal, ordinal, intervalo y razón. |
| M.4.3.7 | Imprescindible |  | Calcular e interpretar las medidas de tendencia central (media, mediana, moda) y medidas de dispersión (rango, varianza y desviación estándar) de un conjunto de datos en la solución de problemas. |
| M.4.3.8 | Deseable |  | Determinar las medidas de posición: cuartiles, deciles, percentiles, para resolver problemas. |
| M.4.3.9 | Imprescindible |  | Definir la probabilidad (empírica) y el azar de un evento o experimento estadístico para determinar eventos o experimentos independientes. |
| M.4.3.10 | Imprescindible |  | Aplicar métodos de conteo (combinaciones y permutaciones) en el cálculo de probabilidades. |
| M.4.3.11 | Deseable |  | Calcular el factorial de un número natural y el coeficiente binomial en el cálculo de probabilidades. |
| M.4.3.12 | Deseable |  | Operar con eventos (unión, intersección, diferencia y complemento) y aplicar las leyes de De Morgan para calcular probabilidades en la resolución de problemas. |

### Ciencias Naturales · Bloque 1: Los seres vivos y su ambiente

| Código | Nivel | Uso | Destreza |
| :--- | :--- | :--- | :--- |
| CN.4.1.1 | Deseable |  | Indagar y explicar las propiedades de los seres vivos e inferir su importancia para el mantenimiento de la vida en la Tierra. |
| CN.4.1.2 | Deseable |  | Explorar e identificar los niveles de organización de la materia viva, de acuerdo al nivel de complejidad. |
| CN.4.1.3 | Imprescindible | Evaluación | Indagar, con uso del microscopio, de las TIC u otros recursos, y describir las características estructurales y funcionales de las células, y clasificarlas por su grado de complejidad, nutrición, tamaño y forma. |
| CN.4.1.4 | Imprescindible |  | Describir, con apoyo de modelos, la estructura de las células animales y vegetales, reconocer sus diferencias y explicar las características, funciones e importancia de los organelos. |
| CN.4.1.5 | Imprescindible |  | Diseñar y ejecutar una indagación experimental y explicar las clases de tejidos animales y vegetales, diferenciándolos por sus características, funciones y ubicación. |
| CN.4.1.6 | Imprescindible |  | Analizar el proceso del ciclo celular e investigar experimentalmente los ciclos celulares mitótico y meiótico, describirlos y establecer su importancia en la proliferación celular y en la formación de gametos. |
| CN.4.1.7 | Imprescindible |  | Analizar los niveles de organización y diversidad de los seres vivos y clasificarlos en grupos taxonómicos, de acuerdo con las características observadas a simple vista y las invisibles para el ojo humano. |
| CN.4.1.8 | Imprescindible |  | Usar modelos y describir la reproducción sexual en los seres vivos y deducir su importancia para la supervivencia de la especie. |
| CN.4.1.9 | Deseable |  | Usar modelos y describir la reproducción asexual en los seres vivos, identificar sus tipos y deducir su importancia para la supervivencia de la especie. |
| CN.4.1.10 | Imprescindible |  | Observar y explicar en diferentes ecosistemas las cadenas, redes y pirámides alimenticias, identificar los organismos productores, consumidores y descomponedores y analizar los efectos de la actividad humana sobre las redes alimenticias. |
| CN.4.1.11 | Imprescindible |  | Diseñar modelos representativos del flujo de energía en cadenas y redes alimenticias, explicar y demostrar el rol de los seres vivos en la trasmisión de energía en los diferentes niveles tróficos. |
| CN.4.1.12 | Imprescindible |  | Relacionar los elementos carbono, oxígeno y nitrógeno con el flujo de energía en las cadenas tróficas de los diferentes ecosistemas. |
| CN.4.1.13 | Deseable |  | Analizar e inferir los impactos de las actividades humanas en los ecosistemas, establecer sus consecuencias y proponer medidas de cuidado del ambiente. |
| CN.4.1.14 | Imprescindible |  | Indagar y formular hipótesis sobre los procesos y cambios evolutivos en los seres vivos, y deducir las modificaciones que se presentan en la descendencia como un proceso generador de la diversidad biológica. |
| CN.4.1.15 | Deseable |  | Indagar e interpretar los principios de la selección natural como un aspecto fundamental de la teoría de la evolución biológica. |
| CN.4.1.16 | Imprescindible |  | Analizar e identificar situaciones problémicas sobre el proceso evolutivo de la vida con relación a los eventos geológicos e interpretar los modelos teóricos del registro fósil, la deriva continental y la extinción masiva de especies. |
| CN.4.1.17 | Imprescindible |  | Indagar sobre las áreas protegidas del país, ubicarlas e interpretarlas como espacios de conservación de la vida silvestre, de investigación y educación. |

### Ciencias Naturales · Bloque 2: Cuerpo humano y salud

| Código | Nivel | Uso | Destreza |
| :--- | :--- | :--- | :--- |
| CN.4.2.1 | Imprescindible |  | Analizar y explicar las etapas de la reproducción humana, deducir su importancia como un mecanismo de perpetuación de la especie y argumentar sobre la importancia de la nutrición prenatal y la lactancia como forma de enriquecer la afectividad. |
| CN.4.2.2 | Imprescindible |  | Investigar en forma documental y explicar la evolución de las bacterias y la resistencia a los antibióticos, deducir sus causas y las consecuencias de estas para el ser humano. |
| CN.4.2.3 | Imprescindible | Evaluación | Explicar, con apoyo de modelos, el sistema inmunitario, identificar las clases de barreras inmunológicas, interpretar los tipos de inmunidad que presenta el ser humano e infiere sobre la importancia de la vacunación. |
| CN.4.2.4 | Deseable |  | Indagar sobre la salud sexual en los adolescentes y proponer un proyecto de vida satisfactorio en el que se concientice sobre los riesgos. |
| CN.4.2.5 | Imprescindible |  | Investigar en forma documental y registrar evidencias sobre las infecciones de transmisión sexual, agruparlas en virales, bacterianas y micóticas, inferir sus causas y consecuencias y reconocer medidas de prevención. |
| CN.4.2.6 | Deseable |  | Explorar y describir la relación del ser humano con organismos patógenos que afectan la salud de manera transitoria y permanente y ejemplificar las medidas preventivas que eviten el contagio y su propagación. |
| CN.4.2.7 | Imprescindible |  | Describir las características de los virus, indagar las formas de transmisión y comunicar las medidas preventivas, por diferentes medios. |

### Ciencias Naturales · Bloque 3: Materia y energía

| Código | Nivel | Uso | Destreza |
| :--- | :--- | :--- | :--- |
| CN.4.3.1 | Imprescindible |  | Investigar en forma experimental y explicar la posición de un objeto respecto a una referencia, ejemplificar y medir el cambio de posición durante un tiempo determinado. |
| CN.4.3.2 | Deseable |  | Observar y analizar la rapidez promedio de un objeto en situaciones cotidianas que relacionan distancia y tiempo transcurrido. |
| CN.4.3.3 | Imprescindible |  | Analizar y describir la velocidad de un objeto con referencia a su dirección y rapidez, e inferir las características de la velocidad. |
| CN.4.3.4 | Deseable |  | Explicar, a partir de modelos, la magnitud y dirección de la fuerza y demostrar el resultado acumulativo de dos o más fuerzas que actúan sobre un objeto al mismo tiempo. |
| CN.4.3.5 | Imprescindible |  | Experimentar la aplicación de fuerzas equilibradas sobre un objeto en una superficie horizontal con mínima fricción y concluir que la velocidad de movimiento del objeto no cambia. |
| CN.4.3.6 | Deseable |  | Observar y analizar una fuerza no equilibrada y demostrar su efecto en el cambio de velocidad en un objeto. |
| CN.4.3.7 | Deseable |  | Explorar, identificar y diferenciar las fuerzas que actúan sobre un objeto estático. |
| CN.4.3.8 | Imprescindible | Evaluación | Experimentar y explicar la relación entre masa y fuerza y la respuesta de un objeto en forma de aceleración. |
| CN.4.3.9 | Imprescindible | Evaluación | Experimentar con la densidad de objetos sólidos, líquidos y gaseosos, al pesar, medir y registrar los datos de masa y volumen, y comunicar los resultados. |
| CN.4.3.10 | Deseable |  | Explicar la presión sobre los fluidos y verificar experimentalmente el principio de Pascal en el funcionamiento de la prensa hidráulica. |
| CN.4.3.11 | Deseable |  | Observar a partir de una experiencia y explicar la presión atmosférica, e interpretar su variación respecto a la altitud. |
| CN.4.3.12 | Imprescindible |  | Explicar, con apoyo de modelos, la presión absoluta con relación a la presión atmosférica e identificar la presión manométrica. |
| CN.4.3.13 | Deseable |  | Diseñar un modelo que demuestre el principio de Arquímedes, inferir el peso aparente de un objeto y explicar la flotación o hundimiento de un objeto en relación con la densidad del agua. |
| CN.4.3.14 | Imprescindible |  | Indagar y explicar el origen de la fuerza gravitacional de la Tierra y su efecto en los objetos sobre la superficie, e interpretar la relación masa-distancia según la ley de Newton. |
| CN.4.3.15 | Imprescindible |  | Indagar, con uso de las TIC y otros recursos, la gravedad solar y las orbitas planetarias y explicar sobre el movimiento de los planetas alrededor del Sol. |
| CN.4.3.16 | Imprescindible |  | Diseñar una investigación experimental para analizar las características de la materia orgánica e inorgánica en diferentes compuestos, diferenciar los dos tipos de materia según sus propiedades e inferir la importancia de la química. |
| CN.4.3.17 | Deseable |  | Indagar sobre el elemento carbono, caracterizarlo según sus propiedades físicas y químicas, y relacionarlo con la constitución de objetos y seres vivos. |
| CN.4.3.18 | Imprescindible |  | Explicar el papel del carbono como elemento base de la química de la vida e identificarlo en las biomoléculas. |
| CN.4.3.19 | Deseable |  | Indagar experimentalmente, analizar y describir las características de las biomoléculas y relacionarlas con las funciones en los seres vivos. |

### Ciencias Naturales · Bloque 4: La Tierra y el Universo

| Código | Nivel | Uso | Destreza |
| :--- | :--- | :--- | :--- |
| CN.4.4.1 | Imprescindible |  | Indagar, con uso de las TIC y otros recursos, sobre el origen del universo, analizar la teoría del Big Bang y demostrarla en modelos actuales de la cosmología teórica. |
| CN.4.4.2 | Deseable |  | Indagar, con uso de las TIC, modelos y otros recursos, la configuración y forma de las galaxias y los tipos de estrellas, describir y explicar el uso de las tecnologías digitales y los aportes de astrónomos y físicos para el conocimiento del universo. |
| CN.4.4.3 | Imprescindible |  | Observar, con uso de las TIC y otros recursos, y explicar la apariencia general de los planetas, satélites, cometas y asteroides, y elaborar modelos representativos del sistema solar. |
| CN.4.4.4 | Imprescindible |  | Observar en el mapa del cielo, la forma y ubicación de las constelaciones y explicar sus evidencias sustentadas en teorías y creencias, con un lenguaje pertinente y modelos representativos. |
| CN.4.4.5 | Deseable |  | Describir la posición relativa del Sol, la Tierra y la Luna y distinguir los fenómenos astronómicos que se producen en el espacio. |
| CN.4.4.6 | Imprescindible |  | Reconocer, con uso de las TIC y otros recursos, los diferentes tipos de radiaciones del espectro electromagnético y comprobar experimentalmente, a partir de la luz blanca, la mecánica de formación del arcoíris. |
| CN.4.4.7 | Imprescindible | Evaluación | Describir, con apoyo de modelos, los ciclos del oxígeno, el carbono, el nitrógeno y el fósforo, y explicar la importancia de estos para el reciclaje de los compuestos que mantienen la vida en el planeta. |
| CN.4.4.8 | Imprescindible |  | Explicar, con apoyo de modelos, la interacción de los ciclos biogeoquímicos en la biosfera (litósfera, la hidrósfera y la atmósfera), e inferir su importancia para el mantenimiento del equilibrio ecológico y los procesos vitales que tienen lugar en los seres vivos. |
| CN.4.4.9 | Deseable |  | Indagar y destacar los impactos de las actividades humanas sobre los ciclos biogeoquímicos, y comunicar las alteraciones en el ciclo del agua debido al cambio climático. |
| CN.4.4.10 | Imprescindible | Evaluación | Investigar en forma documental sobre el cambio climático y sus efectos en los casquetes polares, nevados y capas de hielo, formular hipótesis sobre sus causas y registrar evidencias sobre la actividad humana y el impacto de esta en el clima. |
| CN.4.4.11 | Deseable |  | Indagar, con uso de las TIC y otros recursos, y explicar los factores que afectan a las corrientes marinas, como la de Humboldt y El Niño, y evaluar los impactos en el clima, la vida marina y la industria pesquera. |
| CN.4.4.12 | Deseable |  | Observar, con uso de las TIC y otros recursos, los biomas del mundo, y describirlos tomando en cuenta su ubicación, clima y biodiversidad. |
| CN.4.4.13 | Imprescindible |  | Elaborar y ejecutar un plan de investigación documental sobre los ecosistemas de Ecuador, diferenciarlos por su ubicación geográfica, clima y biodiversidad, destacar su importancia y comunicar sus hallazgos por diferentes medios. |
| CN.4.4.14 | Deseable |  | Indagar en forma documental sobre la historia de la vida en la Tierra, explicar los procesos por los cuales los organismos han ido evolucionando e interpretar la complejidad biológica actual. |
| CN.4.4.15 | Imprescindible |  | Formular hipótesis e investigar en forma documental los procesos geológicos y los efectos de las cinco extinciones masivas ocurridas en la Tierra, relacionarlas con el registro de los restos fósiles y diseñar una escala de tiempo sobre el registro paleontológico de la Tierra. |
| CN.4.4.16 | Imprescindible |  | Investigar en forma documental y procesar evidencias sobre los movimientos de las placas tectónicas, e inferir sus efectos en los cambios en el clima y en la distribución de los organismos. |
| CN.4.4.17 | Imprescindible |  | Indagar sobre la formación y el ciclo de las rocas, clasificarlas y describirlas de acuerdo a los procesos de formación y su composición. |

### Ciencias Naturales · Bloque 5: Ciencia en acción

| Código | Nivel | Uso | Destreza |
| :--- | :--- | :--- | :--- |
| CN.4.5.1 | Deseable |  | Indagar el proceso de desarrollo tecnológico del microscopio y del telescopio y analizar el aporte al desarrollo de la ciencia y la tecnología. |
| CN.4.5.2 | Deseable |  | Planificar y ejecutar una investigación documental sobre la historia de la astronomía y los hitos más importantes de la exploración espacial y comunicar sobre su impacto tecnológico. |
| CN.4.5.3 | Deseable |  | Planificar y ejecutar un proyecto de investigación documental sobre el fechado radioactivo de los cambios de la Tierra a lo largo del tiempo, inferir sobre su importancia para la determinación de las eras o épocas geológicas de la Tierra y comunicar de manera gráfica sus resultados. |
| CN.4.5.4 | Deseable |  | Investigar en forma documental sobre el aporte del científico ecuatoriano Pedro Vicente Maldonado en la verificación experimental de la ley de la gravitación universal, comunicar sus conclusiones y valorar su contribución. |
| CN.4.5.5 | Imprescindible |  | Indagar, con uso de las TIC y otros recursos, y analizar las causas de los impactos de las actividades humanas en los hábitats, inferir sus consecuencias y discutir los resultados. |
| CN.4.5.6 | Deseable |  | Plantear problemas de salud sexual y reproductiva, relacionarlos con las infecciones de transmisión sexual, investigar las estadísticas actuales del país, identificar variables, comunicar los resultados y analizar los programas de salud sexual y reproductiva. |
| CN.4.5.7 | Deseable |  | Diseñar y ejecutar un plan de investigación documental, formular hipótesis sobre los efectos de las erupciones volcánicas en la corteza terrestre, contrastarla con los resultados y comunicar sus conclusiones. |
| CN.4.5.8 | Deseable |  | Formular hipótesis e investigar en forma documental sobre el funcionamiento de la cadena trófica en el manglar, identificar explicaciones consistentes, y aceptar o refutar la hipótesis planteada. |
| CN.4.5.9 | Deseable |  | Indagar sobre el viaje de Alexander Von Humboldt a América y los aportes de sus descubrimientos e interpretar sus resultados acerca de las relaciones clima-vegetación. |
