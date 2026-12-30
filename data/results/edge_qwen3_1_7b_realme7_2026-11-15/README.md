# Qwen3 1.7B en el Realme 7: corrección (`T1-H` v8) y reformulación (`T2` v4) (2026-11-15)

**Exploratoria, fuera de la muestra del protocolo de viabilidad Edge.** Primera medición de Qwen3 1.7B en un teléfono,
pedida por el autor después de estimar su tiempo con los cambios actuales. Repite el procedimiento de las corridas de
Bonsai 2 2B, Gemma 4 E2B y Bonsai 2 4B en el mismo teléfono con la semilla base 28617:
`prompt_correccion_v8_realme7_semilla28617_20261112`,
[`edge_t2_v4_realme7_semilla28617_2026-11-12`](../edge_t2_v4_realme7_semilla28617_2026-11-12/README.md) y
[`edge_t2_v4_realme7_45casos_semilla28617_2026-11-13`](../edge_t2_v4_realme7_45casos_semilla28617_2026-11-13/README.md).
El autor decidirá si entra en el manuscrito; mientras tanto va marcado en azul (`\porDecidir`).

| Campo | Valor |
| :--- | :--- |
| Teléfono | Realme RMX2151 (MT6893, Android 12), `MemTotal` 7 835 196 kB (`ficha.txt`) |
| APK | `armv82` de `b4d27ac`, la misma de las corridas de comparación: app `710756ae…eae2d8` y pruebas `816efb80…f60e97`, comprobadas al empezar y al reanudar |
| Modelo | `Qwen3-1.7B-Q4_0.gguf` de [unsloth/Qwen3-1.7B-GGUF](https://huggingface.co/unsloth/Qwen3-1.7B-GGUF) (Qwen solo publica Q8_0), 1 056 782 912 bytes, SHA-256 `c876f159707a4e4f70e045106c69db15bfc935a4981706fd4f65c6e7ea1e81c5`, comprobado contra Hugging Face y en el teléfono |
| Motor | `llama.cpp` (bifurcación de PrismML de la app), CPU. Sin cambios de código ni de *prompts*: la plantilla ChatML de la app ya desactiva el razonamiento con el bloque `<think>` vacío, como pide Qwen3 |
| Calibración | `tg 2h@6-7 p50 · pp 6h@todos`, turno estimado 34,9 s (referencia 36,3 s) |
| Semilla | Base 28617 en todas las pruebas |
| Enfriamiento | La batería a 29,0 °C o menos antes de cada paso |
| Pausa | El autor pidió pausar a las 13:43, durante el enfriamiento previo al camino; se reanudó a las 13:47 con [`analisis/continuar.sh`](analisis/continuar.sh), tras comprobar de nuevo APK y modelo. Ninguna prueba quedó a medias |

Un primer intento a las 13:01 no corrió nada: `adb.exe` no leyó la ruta `/c/...` del modelo; sus archivos se borraron.

## Pasos y archivos

Script: [`analisis/correr.sh`](analisis/correr.sh) (calibración y `T1-H`) y [`analisis/continuar.sh`](analisis/continuar.sh)
(los dos pasos de `T2`). Registro: `registro.txt`. Cada paso deja su salida y su logcat (`<paso>.txt`, `<paso>.logcat.txt`).

| Paso | Hora | CSV |
| :--- | :--- | :--- |
| Calibración | 13:02–13:04 | `edge_calibracion_20261115_130231.csv` |
| `T1-H` v8, banco v9, 2 repeticiones (`bankAccuracy -e modo t1h`) | 13:13–13:18 | `edge_bench_banco_20261115_131343.csv` |
| `T2` v4, camino node-v5, 11 casos (`bundleFeedbackSmoke`, sin presupuesto) | 13:57–13:58 | `edge_bench_bundle_20261115_135735.csv` |
| `T2` v4, 45 casos de ejercicios (`exerciseFeedbackSmoke -e n 45`, sin presupuesto) | 14:10–14:15 | `edge_bench_ejercicios_20261115_141050.csv` |

## Resultados: corrección del paso con error (`T1-H` v8)

Comprobación con el verificador anterior (`verificado_anterior/`) y con el que lee la coma decimal
(`verificado_coma/`, rama `feature/verificador-coma-decimal`), como en
`reverificacion_coma_decimal_2026-11-15`.
Puntuación con la rúbrica en
[`analisis/rubrica_qwen.py`](analisis/rubrica_qwen.py) → [`rubrica_casos.csv`](rubrica_casos.csv).

| Medida (34 correcciones) | Qwen3 1.7B | Mismo par de semillas: Bonsai 2 2B / Gemma / Bonsai 2 4B |
| :--- | :--- | :--- |
| Veredicto (verificador más respaldo `T1`) | 68/72 | 68/72 / 69/72 / — |
| Verificadas / falsas / no comprobables | 12 / 20 / 2 (antes: 12 / 18 / 4) | 15 / 11 / 8; 8 / 20 / 6; 16 / 8 / 10 |
| Rechazos del guardrail | 8 (6 cortados, R-GD04; 2 R-GD03) | — |
| En 8 s o menos | 34 | 27 / 24 / 1 |
| Mediana / p90 | 3,6 / 6,0 s | — |
| Útiles (verificadas, aceptadas y en ≤ 8 s) | 12 | 14 / 8 / 0 |
| Rúbrica: nivel 4 o 5 / nivel 1 | 8 / 18 | 13 / 9; 7 / 19; 19 / 8 |
| RAM pico | 2 536 MB (2 326 MB ya al cargar) | 1 060 / 2 066 / 1 841 MB |

- Las dos repeticiones (28617 y 28618) dieron los mismos 17 textos.
- Es el más rápido en el Realme 7, pero su calidad queda cerca de la de Gemma: corrige el paso en 8 de 34 y dice algo
  falso en 18. Errores típicos: repite el paso con error («Obtuvo: 6x = 30 → x = 5»), dice que un error es correcto
  («La fórmula es correcta… (x + 2)(x + 3)») o da un paso intermedio falso («-(-x)³ - 4 = -x³ - 4»).

## Resultados: reformulación de plantillas (`T2` v4)

Mismo cálculo que el 2026-11-12 y el 2026-11-13 ([`analisis/resumen_t2_qwen.py`](analisis/resumen_t2_qwen.py)):
tiempo = `timestamp_fin − timestamp_inicio`; los «21 casos» son los 11 del camino y los 10 primeros ejercicios, que
con la misma semilla son los del 2026-11-12.

| Medida | 21 casos | 45 casos |
| :--- | ---: | ---: |
| Aceptados por las salvaguardas | 7 | 11 |
| En 8 s o menos | 21 | 43 |
| Mediana | 5,8 s | 6,4 s |
| RAM pico | 2 358 MB | 2 417 MB |

- En el Realme 7, los otros modelos aceptaron 12 a 16 de 21 y ninguno llegó a 8 s en los 45 casos (medianas de 9,4 a
  26,8 s). Qwen3 llega a tiempo, pero la regla de invarianza (R-GD02) le rechaza 21 de los 45 casos: suele perder la
  regla de la plantilla.
- Lectura de los 12 mensajes aceptados ante una respuesta incorrecta (asistente de IA): tres cambian lo que dice la
  plantilla. Dos responden como si el modelo fuera el estudiante («¡Claro que lo revisaré! El signo de desigualdad
  indica que el extremo está incluido…») y uno convierte el error en instrucción («Toma la parábola como si abriera
  hacia abajo»). Otros dos mezclan idiomas («Tú says», «de novo»), que las salvaguardas no revisan.

## Límites

- Un teléfono de referencia, una sesión y un par de semillas; no es la muestra.
- Archivo GGUF de un tercero (unsloth); otra cuantización podría rendir distinto.
- La RAM pico supera los 1,2 GB de RNF-03 en las dos tareas, aunque el archivo pesa 1,06 GB; no se investigó por qué.
