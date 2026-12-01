# Intento abortado — Galaxy A21s, 2026-11-23 10:08 (no entra en la muestra)

- **Qué pasó:** el teléfono tiene bloqueo seguro y se bloqueó mientras se copiaban los modelos, antes de que el script
  activara `svc power stayon usb`. El script registró «pantalla bloqueada» y siguió: la sesión `T0` (semilla 42) corrió
  con la pantalla bloqueada y terminó `OK` (45/45 casos, `precondiciones_ok` 45/45, `STATIC_TEMPLATE_DETERMINISTIC` en
  45/45, conmutación ≤ 14 ms). El script no bajó su CSV porque buscaba solo `edge_bench_ejercicios_*` y `T0` escribe
  `edge_bench_t0_*`; por eso la fila de `bitacora.csv` dice `SIN_CSV`.
- **Por qué se abortó:** la calibración de Qwen3 empezó con la pantalla aún bloqueada. Se detuvo a mano a las 10:09
  (calibración incompleta en `edge_calibracion_20261123_100900.csv`). El protocolo pide pantalla encendida y
  desbloqueada (handoff §4.5).
- **Qué se hizo:** se guardan aquí, tal como quedaron, el registro, la bitácora, los logs y los dos CSV bajados del
  teléfono. Se corrigió el script (patrón de `T0` y espera hasta que la pantalla esté desbloqueada) y se repite la
  corrida completa, `T0` incluido, desde el principio.
