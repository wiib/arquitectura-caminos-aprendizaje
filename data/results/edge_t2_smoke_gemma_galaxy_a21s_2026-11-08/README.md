# Humo de `T2` con Gemma en el Galaxy A21s (2026-11-08)

Corrida de **diagnóstico**: no entra en la muestra (`VR4`). Sin el presupuesto de 8 s, para medir la latencia real.
Comprueba que el teléfono ejecuta el modelo; no es una celda de viabilidad. La ficha del teléfono y la corrida con
Bonsai están en [`edge_t2_smoke_galaxy_a21s_2026-11-08`](../edge_t2_smoke_galaxy_a21s_2026-11-08/README.md).

- **Dispositivo:** Samsung Galaxy A21s (SM-A217M), Exynos 850, Android 12 (API 31), 64 bits, `MemTotal` 3 710 MB.
- **Modelo:** Gemma 4 E2B en LiteRT-LM (`gemma-4-E2B-it.litertlm`, SHA-256 `18193810…`), CPU con los hilos por defecto.
- **Instrucción:** `t2_reformulacion_v4_borrador`.
- **Código:** rama `feature/t2-reformulacion` en `2a1b851`, compilación `-PedgeCpu=armv80` (versión `0.1.0-armv80`).

| Archivo | Contenido |
| :--- | :--- |
| `edge_bench_ejercicios_20261108_185450.csv` | `OnDeviceInferenceTest#exerciseFeedbackSmoke -e n 5 -e modelo gemma -e presupuesto no` (5 casos) |
| `memoria.txt` | `MemAvailable` y `SwapFree` del sistema cada 10 s; el muestreo se detuvo a las 18:55:03, a poco más de un minuto del inicio |
| `SHA256SUMS` | Sumas de los dos archivos anteriores |

## Condiciones

Teléfono conectado a la corriente (`AC powered: true`), batería al 71 % al empezar, depuración inalámbrica activa.
`precondiciones_ok = false` en las 5 filas: la app exige batería ≥ 95 %. El estado del modo avión no se registró.
Estado térmico `LIGHT` en el primer caso, con unos 40 s de enfriamiento antes del segundo, y `NONE` en los demás.

## Resultados

Carga del modelo: 34 136 ms. RAM pico: 1 744 MB (1 271 MB en la carga). RAM disponible al cargar: 1 462 MB.
Decodificación: 2,68–2,75 tokens/s. Plantilla mostrada en ≤ 22 ms. Sin cierres nativos ni del sistema.

| Caso | Ejercicio / opción | Fuente mostrada | TTFT (ms) | Total (ms) | Tokens de prefijo en caché |
| :--- | :--- | :--- | ---: | ---: | ---: |
| 1 | `corta_racionales_decimal` / `opt_correct` | Modelo | 34 833 | 48 438 | 0 |
| 2 | `corta_racionales_decimal` / `opt_digits` | Modelo | 38 498 | 50 437 | 0 |
| 3 | `corta_racionales_decimal` / `opt_inverted` | Modelo | 38 751 | 49 773 | 0 |
| 4 | `corta_propiedad_distributiva` / `opt_correct` | Modelo | 38 737 | 53 666 | 0 |
| 5 | `corta_propiedad_distributiva` / `opt_partial` | Modelo | 38 632 | 50 314 | 0 |

Mediana del total: 50 314 ms. Ningún caso termina dentro de 8 s.

## Límites

- Son 5 casos de una sola corrida, con el teléfono cargando y sin calentamiento previo; no permiten generalizar.
- El resumen de logcat indica `a_tiempo=5`, pero el tope estaba desactivado: ese valor no equivale a terminar en 8 s.
- No se evaluó la calidad de las reformulaciones. Pasar los guardrails solo indica que la salida cumple sus reglas.
- `memoria.txt` cubre solo el primer minuto, cuando `SwapFree` bajó de 2 962 360 kB a 2 445 496 kB. La RAM pico
  proviene del CSV de la app.
- El teléfono no cumple los umbrales iniciales de la app para Gemma (`HardwareProfiler`: 4 096 MB totales y 2 048 MB
  disponibles), y la estimación previa registró `insuficiente`. La prueba instrumentada no aplica esos umbrales, y
  el modelo cargó y generó.
