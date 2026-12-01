# Análisis consolidado de la muestra formal Edge v1.0 con las celdas de GPU

**Fuente de la tabla `T-11` del manuscrito.** Reemplaza como fuente a [`../analisis_consolidado/`](../analisis_consolidado/README.md),
que no incluye las celdas de GPU de Gemma 4 E2B y se conserva sin cambios. Generado por `tools/consolidar_viabilidad.py`
desde el commit `2796824` (sin cambios en `tools/`), con los umbrales en estado «congelado (v1.0)» (SHA-256 `e21a0e5a…`).
Resultados por teléfono, sin inferencia entre teléfonos ni por gama (EA-D4).

- **Entradas:** 25 CSV (las 19 celdas de CPU y las 6 sesiones de GPU de [`../celdas_gpu/`](../celdas_gpu/README.md); los
  sondeos no entran), la bitácora unida [`../entrada_consolidada_con_gpu/bitacora.csv`](../entrada_consolidada_con_gpu/bitacora.csv)
  y las tres fichas `ficha_<device_id>.txt`.
- **Resultado:** 0 sesiones excluidas. Las celdas de CPU dan las mismas métricas que en `analisis_consolidado/`. Ninguna de
  las 12 celdas de `T2` activa el módulo local en ningún teléfono (degradación controlada, §5.4); `EV-G6` cumple en el
  Galaxy A21s. La mejor celda es Gemma 4 E2B en GPU en el Galaxy Note 20 Ultra: 31/90 en ≤ 8 s y 29/90 aceptadas
  (IC 95 % [24,4 %; 38,9 %]), lejos del 90 % de `EV-G3` y `EV-G5`. Las tres advertencias son los casos servidos con el
  módulo desactivado en el A21s (88 en CPU, 40 en GPU).

```bash
cd prototypes/edge_feedback_prototype/android
D=../../../data/results/edge_viability_2026-11-22
python3 tools/consolidar_viabilidad.py \
  $D/note20_ultra/edge_bench_ejercicios_*.csv $D/honor_x7b/edge_bench_ejercicios_*.csv \
  $D/galaxy_a21s/edge_bench_t0_*.csv $D/galaxy_a21s/edge_bench_ejercicios_*.csv \
  $D/celdas_gpu/note20_ultra/edge_bench_ejercicios_*.csv $D/celdas_gpu/honor_x7b/edge_bench_ejercicios_*.csv \
  $D/celdas_gpu/galaxy_a21s/edge_bench_ejercicios_*.csv \
  --bitacora $D/entrada_consolidada_con_gpu/bitacora.csv \
  --ficha $D/note20_ultra/ficha_64aeb65c411df2b3.txt $D/honor_x7b/ficha_763ad71ebd74783d.txt \
          $D/galaxy_a21s/ficha_4581751f3ddfc5aa.txt \
  --analisis $D/analisis_consolidado_con_gpu
```
