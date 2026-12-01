# Análisis consolidado de la muestra formal Edge v1.0 (tres teléfonos)

Fuente de la tabla `T-11` del manuscrito. Generado por `tools/consolidar_viabilidad.py` desde el commit `4ecb559`
(sin cambios en `tools/`), con los umbrales `umbrales_viabilidad.json` en estado «congelado (v1.0)» (SHA-256
`e21a0e5a…`). Los resultados son por teléfono; no hay inferencia entre teléfonos ni por gama (EA-D4).

- **Entradas:** 19 CSV (6 del Galaxy Note 20 Ultra, 6 del HONOR X7b, 7 del Galaxy A21s), la bitácora unida
  [`../entrada_consolidada/bitacora.csv`](../entrada_consolidada/bitacora.csv) (construida con
  `construir_bitacora.sh` a partir de las tres bitácoras, sin modificarlas) y las tres fichas `ficha_<device_id>.txt`.
- **Resultado:** 0 sesiones excluidas. En los tres teléfonos ninguna celda activa el módulo local (degradación
  controlada, §5.4). En el Galaxy A21s, único teléfono de 6 GB o menos, el funcionamiento mínimo `EV-G6` cumple.
  Las dos advertencias corresponden a los 88 casos de Gemma 4 E2B en el A21s servidos con el módulo desactivado
  (ver [`../galaxy_a21s/README.md`](../galaxy_a21s/README.md)).
- **Por teléfono:** [`../note20_ultra/README.md`](../note20_ultra/README.md),
  [`../honor_x7b/README.md`](../honor_x7b/README.md), [`../galaxy_a21s/README.md`](../galaxy_a21s/README.md).

```bash
cd prototypes/edge_feedback_prototype/android
D=../../../data/results/edge_viability_2026-11-22
python3 tools/consolidar_viabilidad.py \
  $D/note20_ultra/edge_bench_ejercicios_*.csv $D/honor_x7b/edge_bench_ejercicios_*.csv \
  $D/galaxy_a21s/edge_bench_t0_*.csv $D/galaxy_a21s/edge_bench_ejercicios_*.csv \
  --bitacora $D/entrada_consolidada/bitacora.csv \
  --ficha $D/note20_ultra/ficha_64aeb65c411df2b3.txt $D/honor_x7b/ficha_763ad71ebd74783d.txt \
          $D/galaxy_a21s/ficha_4581751f3ddfc5aa.txt \
  --analisis $D/analisis_consolidado
```
