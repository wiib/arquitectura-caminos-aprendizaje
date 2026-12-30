# Humo de `T2` con la instrucción v4 en el Realme 7, semilla base 28617 (2026-11-12)

Corrida de **diagnóstico**: no entra en la muestra (`VR4`). Sin el presupuesto de 8 s. Repite el humo de `T2` de
`PLAN-t2-telefonos.md` (F1–F2) en el Realme 7 con otra semilla, la primera base del sorteo del 2026-11-12
(`random.Random(20261112)`, bases 28617 y 67228; ver
`prompt_correccion_v8_realme7_semilla28617_20261112`).
La referencia es la corrida del POCO X7 Pro con la semilla 42
([`edge_t2_v4_poco_x7_pro_2026-11-09`](../edge_t2_v4_poco_x7_pro_2026-11-09/README.md)). Es la primera `T2` v4 en el
Realme 7.

| Campo | Valor |
| :--- | :--- |
| Teléfono | Realme RMX2151 (MT6893, Android 12), el mismo de las corridas de la v8 con 42/43, 200/201 y 28617/28618 (`ficha.txt`) |
| APK | `armv82` de `b4d27ac` (`-e semilla_base`). App `710756ae…eae2d8` y pruebas `816efb80…f60e97`, comprobadas en el teléfono a las 20:26 (`ficha.txt`). De `d9f1ecb` a `b4d27ac` la instrucción de `T2` no cambia |
| Instrucción | `t2_reformulacion_v4_borrador`, pendiente de aprobación del autor |
| Modelos | `Ternary-Bonsai-2-2B-Q2_0.gguf`, `gemma-4-E2B-it.litertlm` (CPU) y `Ternary-Bonsai-2-4B-PQ2_0.gguf` |
| Calibración | La guardada en el teléfono: Bonsai 2B `tg 6h@todos p0 · pp 8h@todos`, Gemma `CPU 8h` y Bonsai 2 4B `tg 6h@todos p100 · pp 8h@todos` |
| Bundle | `files/bundle_node_v5.json`, SHA-256 `42d0c975e840660dce2db158dc128c0925e22da5c6d83b82183711d8c1dbce19`, el mismo del POCO |
| Semillas | `-e semilla_base 28617`: 28617 + caso en el camino (28617 a 28627) y 28617 en los ejercicios. El POCO usó 42 |
| Enfriamiento | Antes de cada prueba, la batería a 29,0 °C o menos (`dumpsys battery`) |
| Carga | Conectado por USB y cargando (93 % → 99 %) |

Comandos por configuración (`m` = `Bonsai-2-2B-Q2_0`, `gemma`, `Bonsai-2-4B`; script en
[`analisis/correr_tarde.sh`](analisis/correr_tarde.sh), que después corre la `T1-H` con la base 67228):

```bash
adb shell am instrument -w -e semilla_base 28617 -e bundle bundle_node_v5.json -e modelo $m -e presupuesto no -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest#bundleFeedbackSmoke ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
adb shell am instrument -w -e semilla_base 28617 -e n 10 -e modelo $m -e presupuesto no -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest#exerciseFeedbackSmoke ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
```

## Archivos

| Configuración | Camino (11 casos) | Ejercicios (10 casos) |
| :--- | :--- | :--- |
| Bonsai 2 2B `Q2_0`, CPU | `edge_bench_bundle_20261112_205604.csv` | `edge_bench_ejercicios_20261112_205953.csv` |
| Gemma 4 E2B, CPU | `edge_bench_bundle_20261112_210905.csv` | `edge_bench_ejercicios_20261112_211704.csv` |
| Bonsai 2 4B `PQ2_0`, CPU | `edge_bench_bundle_20261112_212456.csv` | `edge_bench_ejercicios_20261112_214304.csv` |

Además: `ficha.txt`, `registro.txt`, la salida y el logcat de cada prueba (`<prueba>_<modelo>.txt` y `.logcat.txt`; el
logcat del camino queda vacío, como en el POCO), `SHA256SUMS` (CSV de la corrida) y `MANIFEST.csv` (todos los archivos).

**Intentos previos** ([`intentos_previos/`](intentos_previos/)). La sesión se empezó dos veces antes y se cortó:

- a las 17:53, pausada a pedido del autor para cargar el teléfono (46 %) cuando empezaban los ejercicios de Bonsai 2B
  (`registro_1753.txt`);
- a las 20:31, cuando se cerró la sesión del agente que lanzaba el script, al terminar el camino de Bonsai 2B
  (`registro_2031.txt`).

Los dos dejaron el camino de Bonsai 2B completo (`edge_bench_bundle_20261112_175353.csv` y `…_203204.csv`, bajados
después del teléfono). Sus 11 textos son idénticos a los de la corrida buena: con la misma semilla, el mismo teléfono da
lo mismo en tres sesiones. No entran en los resultados.

## Resultados

Tiempo total = `timestamp_fin − timestamp_inicio` de cada fila. Las seis pruebas terminaron con `OK`, con 21 filas por
configuración, `version_prompt = t2_reformulacion_v4_borrador`, backend CPU, `timeout = false` y el estado térmico en
`NONE`. Cálculo con [`analisis/resumen_t2.py`](analisis/resumen_t2.py), que reproduce la tabla del POCO con sus CSV.

| Medida (21 casos) | Bonsai 2 2B `Q2_0` | Gemma 4 E2B, CPU | Bonsai 2 4B `PQ2_0` | POCO, semilla 42: Bonsai 2B / Gemma / Bonsai 2 4B |
| :--- | :--- | :--- | :--- | :--- |
| Pasan los guardrails | 12 | 16 | 14 | 12 / 16 / 13 |
| Rechazos | R-GD01 8, R-GD02 1 | R-GD02 2, R-GD03 1, R-GD04 2 | R-GD02 3, R-GD02b 1, R-GD03 2, R-GD04 1 | ver su README |
| Tiempo total, mín.–máx. (ms) | 6 401 – 17 259 | 8 205 – 11 318 | 15 424 – 37 666 | 2 773 – 6 919 / 6 312 – 7 980 / 6 849 – 15 080 |
| Mediana (ms) | 9 748 | 9 428 | 23 530 | 4 300 / 6 892 / 9 549 |
| Mediana camino / ejercicios (ms) | 9 642 / 10 190 | 9 042 / 9 822 | 20 267 / 24 486 | — |
| Casos ≤ 8 s | 3 | **0** | **0** | 21 / 21 / 5 |
| Aprobados ante respuesta incorrecta | 11 | 11 | 10 | 10 / 10 / 9 |
| … que cambian el sentido (lectura del analista) | 3 (+1 dudoso) | 1 (+2 dudosos) | 2 | 3 / 1 (+1 dudoso) / 2 |
| Textos idénticos a los del POCO (semilla 42) | 3 de 21 | 7 de 21 | 6 de 21 | — |
| RAM pico (MB) | 835 | 2 426 | 1 516 | — |
| `temp_bateria_c` | 26,9 → 31,0 °C | 28,9 → 30,0 °C | 29,0 → 34,1 °C | 29,0 → 30,9 / 28,9 → 30,1 / 29,9 → 31,0 °C |

- **La calidad, en el mismo orden que con la semilla 42.** Con otra semilla cambian entre 14 y 18 de los 21 textos, pero
  los recuentos quedan cerca: pasan 12, 16 y 14 (POCO: 12, 16 y 13), y los mensajes que cambian el sentido son casi los
  mismos casos.
- **La latencia del Realme 7 no alcanza los 8 s en `T2`.** Gemma no entrega ningún caso en ≤ 8 s (mediana 9,4 s) y Bonsai
  2B solo 3 (mediana 9,7 s); en el POCO los dos entregaban los 21. Bonsai 2 4B queda en 23,5 s de mediana. Como en
  `T1-H`, el teléfono cambia la latencia y no los textos.
- Bonsai 2B empezó con la batería a 26,9 °C porque fue la primera prueba de la sesión; las demás empezaron entre 28,9 y
  29,0 °C.

**Lectura del analista** (sin rúbrica; mismo criterio que en el POCO: mensaje aprobado ante respuesta incorrecta que
cambia el sentido de la plantilla):

- Bonsai 2B:
  - «Observa que el coeficiente de x es positivo» (`art_02_02/opt_2`), cuando es negativo; el mismo caso que en el POCO;
  - «Tu representación es correcta, pero revisa el signo» (`art_03_02/opt_4`), elogio ante respuesta incorrecta que
    R-GD03 no detectó; el mismo caso que en el POCO;
  - «Multiplica el numerador y el denominador por 3. ¡Sigue así!» (`corta_propiedad_distributiva/opt_both`), el error
    como instrucción;
  - dudoso: «Multiplicar por 3 cada término te dará un resultado diferente» (`corta_propiedad_distributiva/opt_partial`),
    que puede leerse como desaconsejar la distributiva.
- Gemma:
  - «Dirige el conjunto hacia los valores mayores» (`art_03_02/opt_3`), el mismo caso que en el POCO y el X7b;
  - dudoso: «seguir aplicando esa integración» (`art_04_01/opt_3`), el mismo caso dudoso que en el POCO;
  - dudoso: «¡Vas bien!» (`art_04_01/opt_2`), elogio ante respuesta incorrecta.
  - Abre con «¡Hola!» 6 veces ante respuesta incorrecta, como en el POCO y el X7b.
- Bonsai 2 4B:
  - «dirige el conjunto hacia los valores mayores» (`art_03_02/opt_3`), el mismo caso que en el POCO;
  - «Multiplica 3 por el numerador y el denominador de cada fracción» (`corta_propiedad_distributiva/opt_both`), el
    mismo caso que en el POCO.

Un teléfono, una sesión y dos semillas para `T2` (42 en el POCO y 28617 aquí): muestran el orden de magnitud de la
variación, no una estimación.
