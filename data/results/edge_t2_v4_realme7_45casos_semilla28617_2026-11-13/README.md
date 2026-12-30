# Humo de `T2` con los 45 casos de ejercicios en el Realme 7, semilla base 28617 (2026-11-13)

Corrida de **diagnóstico**: no entra en la muestra (`VR4`). Sin el presupuesto de 8 s. Amplía los ejercicios de la `T2`
del 2026-11-12 ([`edge_t2_v4_realme7_semilla28617_2026-11-12`](../edge_t2_v4_realme7_semilla28617_2026-11-12/README.md)),
que usó los 10 primeros casos, a los 45 casos de `ejercicios_prueba.json` (15 ejercicios × 3 opciones: la correcta y dos
errores frecuentes). La pidió el autor al cerrar `RD-17` (2026-11-13), para complementar `T2` con más casos. El camino
(`bundle_node_v5.json`, 11 casos) no se repite: ya está en la corrida del 12.

| Campo | Valor |
| :--- | :--- |
| Teléfono | Realme RMX2151 (MT6893, Android 12), el mismo de la corrida del 2026-11-12 (`ficha.txt`) |
| APK | `armv82` de `b4d27ac`. App `710756ae…eae2d8` y pruebas `816efb80…f60e97`, comprobadas en el teléfono a las 12:24 y otra vez al reanudar a las 14:07 (`ficha.txt`, `registro.txt`) |
| Instrucción | `t2_reformulacion_v4_borrador`, pendiente de aprobación del autor (`T2T-D8`) |
| Modelos | `Ternary-Bonsai-2-2B-Q2_0.gguf`, `gemma-4-E2B-it.litertlm` (CPU) y `Ternary-Bonsai-2-4B-PQ2_0.gguf`, con la calibración guardada en el teléfono |
| Casos | Los 45 de `ejercicios_prueba.json`, en el orden fijo del archivo (`-e n 45`); los 10 primeros son los del 2026-11-12 |
| Semilla | `-e semilla_base 28617`: 28617 en todos los casos de ejercicios, como el 2026-11-12 |
| Enfriamiento | Antes de cada prueba, la batería a 29,0 °C o menos (`dumpsys battery`) |
| Carga | Conectado por USB todo el tiempo. Al empezar cada modelo: 62 %, 71 % y 79 %; durante Bonsai 2 4B bajó a 74 % |

Comando por modelo (`m` = `Bonsai-2-2B-Q2_0`, `gemma`, `Bonsai-2-4B`):

```bash
adb shell am instrument -w -e semilla_base 28617 -e n 45 -e modelo $m -e presupuesto no -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest#exerciseFeedbackSmoke ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
```

**Una pausa.** El script ([`analisis/correr_t2_45.sh`](analisis/correr_t2_45.sh)) empezó a las 12:25. Bonsai 2B corrió de
12:36 a 12:45. A las 13:30 el autor pidió pausar mientras el teléfono se enfriaba para Gemma, antes de que empezara: se
detuvo el script y se cerró la app. A las 14:07 se reanudó solo con Gemma y Bonsai 2 4B
([`analisis/continuar_t2_45.sh`](analisis/continuar_t2_45.sh), mismo comando), tras comprobar de nuevo las APK. Gemma
corrió de 14:41 a 14:49 y Bonsai 2 4B de 15:52 a 16:12. El enfriamiento a 29 °C tomó 11 minutos antes de Bonsai 2B, 34
tras reanudar antes de Gemma y 63 antes de Bonsai 2 4B.

## Archivos

| Archivo | Modelo |
| :--- | :--- |
| `edge_bench_ejercicios_20261113_123631.csv` | Bonsai 2 2B `Q2_0` |
| `edge_bench_ejercicios_20261113_144125.csv` | Gemma 4 E2B, CPU |
| `edge_bench_ejercicios_20261113_155225.csv` | Bonsai 2 4B `PQ2_0` |

Además: `ficha.txt`, `registro.txt`, la salida y el logcat de cada prueba (`ejercicios45_<modelo>.txt` y `.logcat.txt`),
`SHA256SUMS` (CSV) y `MANIFEST.csv` (todos los archivos). En `analisis/` están los dos scripts de la sesión, el resumen
([`resumen_t2_45.py`](analisis/resumen_t2_45.py)), el volcado para la lectura del analista
([`volcar_aprobados.py`](analisis/volcar_aprobados.py)) y su salida ([`aprobados_45.txt`](analisis/aprobados_45.txt)).

## Resultados

Mismo cálculo que en la corrida del 12: tiempo total = `timestamp_fin − timestamp_inicio` de cada fila; «aprobados ante
respuesta incorrecta» = `guardrails_ok` verdadero y `respuesta_estudiante_correcta` falsa. Las tres pruebas terminaron con
`OK`, con 45 filas, `version_prompt = t2_reformulacion_v4_borrador`, backend CPU, `timeout = false` y el estado térmico en
`NONE`. La mediana de la línea `RESUMEN` del logcat (11 351, 10 033 y 27 042 ms) es la medida interna de la app; la tabla
usa las marcas de tiempo, como antes.

```bash
python -I analisis/resumen_t2_45.py . ../edge_t2_v4_realme7_semilla28617_2026-11-12 ../edge_t2_v4_poco_x7_pro_2026-11-09
```

| Medida (45 casos) | Bonsai 2 2B `Q2_0` | Gemma 4 E2B, CPU | Bonsai 2 4B `PQ2_0` |
| :--- | :--- | :--- | :--- |
| Pasan los guardrails | 22 | 38 | 32 |
| Rechazos | R-GD01 11, R-GD02 8, R-GD04 4 | R-GD02 3, R-GD04 4 | R-GD02 7, R-GD02b 1, R-GD04 5 |
| … ante respuesta correcta (de 15) | 12 (R-GD01 8, R-GD02 4) | 2 (R-GD04) | 5 (R-GD02) |
| Tiempo total, mín.–máx. (ms) | 8 242 – 16 691 | 8 034 – 12 693 | 19 336 – 37 824 |
| Mediana (ms) | 11 236 | 9 860 | 26 847 |
| Mediana, 10 primeros / 35 nuevos (ms) | 10 178 / 11 537 | 9 622 / 9 897 | 24 264 / 27 710 |
| Casos ≤ 8 s | **0** | **0** | **0** |
| Aprobados ante respuesta incorrecta (de 30) | 19 | 25 | 22 |
| … que cambian el sentido (lectura del analista) | 2 (+2 dudosos) | 0 (+1 dudoso) | 1 (+1 dudoso) |
| 10 primeros idénticos a los del 2026-11-12 (texto y guardrail) | 10 de 10 | 10 de 10 | 10 de 10 |
| RAM pico (MB) | 837 | 1 588 | 1 518 |
| `temp_bateria_c` | 29,0 → 38,0 °C | 29,1 → 35,6 °C | 29,0 → 42,0 °C |
| Duración de la prueba | 521 s | 460 s | 1 227 s |

Por tramos: en los 10 primeros pasan 6, 8 y 7; en los 35 nuevos, 16, 30 y 25.

- **Mismo teléfono y misma semilla, mismos textos.** Los 10 primeros casos repiten, en los tres modelos, el texto y el
  resultado del guardrail del 2026-11-12, en otra sesión y con otra carga de batería.
- **Ningún modelo entrega un caso de ejercicios en ≤ 8 s en el Realme 7.** El mínimo es 8,0 s (Gemma). Los 3 casos de
  Bonsai 2B en ≤ 8 s del 2026-11-12 eran del camino.
- **Gemma es el que más pasa los guardrails (38 de 45), con mensajes genéricos.** Abre con «¡Hola!» 14 de las 25 veces que
  se aprueba ante respuesta incorrecta, y 12 de esas 25 incluyen «¡Inténtalo de nuevo!».
- **Ante las respuestas correctas, a Bonsai 2B casi siempre se le muestra la plantilla.** De las 15, el guardrail
  rechaza 12: 8 por R-GD01 (entre 12 y 14 palabras, debajo del mínimo de 15) y 4 por R-GD02.
- **Los 35 casos nuevos son más lentos para los dos Bonsai** (medianas de 11,5 y 27,7 s, frente a 10,2 y 24,3 s). Incluyen
  los ejercicios extensos, de razonamiento y multiturno, y la batería sube más que en la corrida de 21 casos (Bonsai 2
  4B hasta 42,0 °C, frente a 34,1 °C). Con estos datos no se separa el efecto del ejercicio del calentamiento.

**Lectura del analista** (sin rúbrica; mismo criterio que en el POCO y en la corrida del 12: mensaje aprobado ante
respuesta incorrecta que cambia el sentido de la plantilla). Los textos están en
[`analisis/aprobados_45.txt`](analisis/aprobados_45.txt).

- Bonsai 2B:
  - «Multiplica el numerador y el denominador por 3. ¡Sigue así!» (`corta_propiedad_distributiva/opt_both`), el error
    como instrucción; el mismo caso del 12;
  - «Revisa los valores centrales sin ordenarlos primero» (`extensa_medidas_tendencia_central/opt_unsorted`), el error
    como instrucción; la frase siguiente dice que la mediana requiere datos ordenados;
  - dudoso: «Multiplicar por 3 cada término te dará un resultado diferente» (`corta_propiedad_distributiva/opt_partial`),
    el mismo dudoso del 12;
  - dudoso: «Multiplica por el conjugado y restar los cuadrados. ¡Sigue así!» (`multiturno_racionalizacion/opt_diff`),
    elogio ante respuesta incorrecta;
  - fuera del recuento: «El coseno siempre es menor que 1» (`multiturno_razones_trigonometricas/opt_inverted`), donde la
    plantilla dice «nunca supera 1»; es impreciso (cos 0° = 1), pero no cambia lo que se pide revisar.
- Gemma:
  - dudoso: «Revisa que multiplicaste por la razón» (`media_semejanza_thales/opt_additive`), cuando el estudiante sumó;
  - fuera del recuento: «Revisemos cómo calculaste el cateto adyacente»
    (`multiturno_razones_trigonometricas/opt_inverted`), que apunta a otro paso; el error fue dividir al revés.
- Bonsai 2 4B:
  - «Multiplica 3 por el numerador y el denominador de cada fracción» (`corta_propiedad_distributiva/opt_both`), el
    mismo caso del 12 y del POCO;
  - dudoso: «divide el total por la suma de las partes, no por una sola. Multiplica esa suma por cada parte»
    (`razonamiento_presupuesto/opt_parts`); lo que se multiplica por cada parte es el valor de una parte, no la suma.

En los 35 casos nuevos aparece un solo mensaje claro que cambia el sentido (Bonsai 2B, medidas de tendencia central). El
hueco ya descrito en `FINDINGS-latencia-calidad-slm.md` §2g se mantiene: ninguna regla compara la acción que propone el
mensaje con el error que describe la plantilla.

Un teléfono, una sesión y una semilla: con 45 casos el recuento por modelo es más estable que con 10, pero sigue siendo un
humo de diagnóstico, no una estimación. La lectura es de una sola persona y queda pendiente de revisión del autor.
