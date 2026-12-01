# Humo de `T2` con la instrucción v4 en el HONOR X7b (2026-11-08)

Corrida de **diagnóstico**: no entra en la muestra (`VR4`). Sin el presupuesto de 8 s. HONOR X7b (CLK-LX3, SM6225, Android 14),
compilación `-PedgeCpu=armv80`, instrucción `t2_reformulacion_v4_borrador`. Cada configuración corre `bundleFeedbackSmoke`
(camino node-v5, 11 casos) y `exerciseFeedbackSmoke -e n 10`.

| Configuración | Camino | Ejercicios |
| :--- | :--- | :--- |
| Bonsai 2 2B, CPU | `edge_bench_bundle_20261108_164503.csv` | `edge_bench_ejercicios_20261108_164759.csv` |
| Gemma 4 E2B, CPU | `edge_bench_bundle_20261108_165123.csv` | `edge_bench_ejercicios_20261108_165642.csv` |
| Gemma 4 E2B, GPU (`-e gpu true`) | `edge_bench_bundle_20261108_170152.csv` | `edge_bench_ejercicios_20261108_170613.csv` |

Análisis en `FINDINGS-latencia-calidad-slm.md` §2e.
