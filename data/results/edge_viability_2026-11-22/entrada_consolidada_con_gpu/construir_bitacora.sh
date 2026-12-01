#!/usr/bin/env bash
# Une las bitácoras de las celdas de CPU (tres teléfonos) y de las celdas de GPU de Gemma 4 E2B (celdas_gpu/) en una
# sola para consolidar_viabilidad.py, que acepta una única --bitacora. No modifica las bitácoras de origen.
set -euo pipefail
cd "$(dirname "$0")/.."
{ head -n 1 honor_x7b/bitacora.csv
  for b in note20_ultra/bitacora.csv honor_x7b/bitacora.csv galaxy_a21s/bitacora.csv \
           celdas_gpu/note20_ultra/bitacora.csv celdas_gpu/honor_x7b/bitacora.csv celdas_gpu/galaxy_a21s/bitacora.csv; do
    tail -n +2 "$b" | tr -d '\r'
  done
} > entrada_consolidada_con_gpu/bitacora.csv
