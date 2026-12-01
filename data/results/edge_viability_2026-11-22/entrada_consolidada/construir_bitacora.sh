#!/usr/bin/env bash
# Une las bitácoras de los tres teléfonos (protocolo v1.0) en una sola para consolidar_viabilidad.py, que acepta
# una única --bitacora. No modifica las bitácoras de origen (datos de solo lectura).
set -euo pipefail
cd "$(dirname "$0")/.."
{ head -n 1 note20_ultra/bitacora.csv
  for t in note20_ultra honor_x7b galaxy_a21s; do tail -n +2 "$t/bitacora.csv"; done
} > entrada_consolidada/bitacora.csv
