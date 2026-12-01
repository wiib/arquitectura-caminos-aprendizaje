# Humo de `T2` en el Galaxy A21s (2026-11-08)

Corrida de **diagnóstico**: no entra en la muestra (`VR4`). Sin el presupuesto de 8 s, para medir la latencia real.
Comprueba que el teléfono ejecuta el modelo; no es una celda de viabilidad.

- **Dispositivo:** Samsung Galaxy A21s (SM-A217M), Exynos 850, ocho Cortex-A55 a 2,0 GHz, Android 12 (API 31), 64 bits.
  `MemTotal` 3 710 MB, **gama media** con la regla de la §2.2 del
  [protocolo Edge](../../../thesis/EDGE_VIABILITY_PROTOCOL.md). Datos completos en
  [`ficha_galaxy_a21s.txt`](ficha_galaxy_a21s.txt).
- **Compilación:** `-PedgeCpu=armv80` (versión `0.1.0-armv80`), porque `/proc/cpuinfo` no lista `asimddp`.
- **Modelo:** Ternary Bonsai 2 2B `PQ2_0` (SHA-256 `d5f01a4e…`), CPU, 8 hilos.
- **Instrucción:** `t2_reformulacion_v4_borrador`.
- **Código:** rama `feature/t2-reformulacion` en `2a1b851`. Una compilación `armv80` sin ese código rechaza el GGUF
  por la comprobación de *dotprod*.

| Archivo | Contenido |
| :--- | :--- |
| `edge_bench_ejercicios_20261108_183539.csv` | `OnDeviceInferenceTest#exerciseFeedbackSmoke -e n 5 -e presupuesto no` (5 casos) |
| `ficha_galaxy_a21s.txt` | Ficha del Anexo A, levantada con adb después de la corrida |
| `SHA256SUMS` | Sumas de los dos archivos anteriores |

## Condiciones

Teléfono reiniciado poco antes de la corrida y conectado a la corriente (`AC powered: true`), batería al 61 %,
depuración inalámbrica activa. `precondiciones_ok = false` en las 5 filas: la app exige batería ≥ 95 %. El estado del
modo avión no se registró. Estado térmico `LIGHT` en el primer caso y `NONE` en los demás.

## Resultados

Carga del modelo: 4 461 ms. RAM pico: 738 MB (687 MB en la carga). RAM disponible al cargar: 1 479 MB. Decodificación:
2,70–2,98 tokens/s. Plantilla mostrada en ≤ 10 ms. Sin cierres nativos ni del sistema.

| Caso | Ejercicio / opción | Fuente mostrada | Regla | TTFT (ms) | Total (ms) | Tokens de prefijo en caché |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: |
| 1 | `corta_racionales_decimal` / `opt_correct` | Plantilla | `R-GD02` | 29 236 | 38 304 | 0 |
| 2 | `corta_racionales_decimal` / `opt_digits` | Modelo | — | 16 154 | 28 605 | 103 |
| 3 | `corta_racionales_decimal` / `opt_inverted` | Plantilla | `R-GD01` | 14 226 | 20 201 | 103 |
| 4 | `corta_propiedad_distributiva` / `opt_correct` | Plantilla | `R-GD01` | 13 909 | 23 079 | 103 |
| 5 | `corta_propiedad_distributiva` / `opt_partial` | Modelo | — | 16 663 | 27 345 | 103 |

Mediana del total: 27 345 ms. Ningún caso termina dentro de 8 s.

## Límites

- Son 5 casos de una sola corrida, con el teléfono cargando y sin calentamiento previo; no permiten generalizar.
- El resumen de logcat indica `a_tiempo=5`, pero el tope estaba desactivado: ese valor no equivale a terminar en 8 s.
- No se evaluó la calidad de las reformulaciones. En el caso 3 el modelo afirmó que 7 ÷ 8 es 0,75; la salida fue
  rechazada por `R-GD01`.
- Gemma 4 E2B no se probó en este teléfono.
- Con 1 479 MB disponibles, el umbral inicial de la app para GGUF (1 536 MB, `HardwareProfiler`) no se cumplía. La
  prueba instrumentada no aplica ese umbral.
