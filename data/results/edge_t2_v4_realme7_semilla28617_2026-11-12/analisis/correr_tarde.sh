#!/usr/bin/env bash
# EXPLORATORIO — segunda sesión del 2026-11-12 en el Realme 7, misma APK (b4d27ac) y calibración guardada:
#   1. T2 (t2_reformulacion_v4_borrador) con -e semilla_base 28617: camino node-v5 (11 casos) y 10 ejercicios por
#      modelo, -e presupuesto no, como PLAN-t2-telefonos.md F2.
#   2. T1-H v8 con -e semilla_base 67228 (segunda base del sorteo random.Random(20261112)), 2 repeticiones.
# Antes de cada prueba, la batería a 29,0 °C o menos.
set -uo pipefail
export MSYS_NO_PATHCONV=1
APP=ec.edu.ucuenca.tesis.edge
F=/sdcard/Android/data/$APP/files
RUNNER=$APP.test/androidx.test.runner.AndroidJUnitRunner
CLASE=$APP.OnDeviceInferenceTest
BASE_DIR="$1"
declare -A EXT=([bonsai2b]=gguf [bonsai4b]=gguf [gemma]=litertlm)
declare -A ARCHIVO=([bonsai2b]=Bonsai-2-2B [bonsai4b]=Bonsai-2-4B [gemma]=gemma-4-E2B)
declare -A T2MODELO=([bonsai2b]=Bonsai-2-2B-Q2_0 [gemma]=gemma [bonsai4b]=Bonsai-2-4B)

ANTES=$(adb shell "ls $F/exports" | tr -d '\r')
enfriar() {
    local t
    until t=$(adb shell dumpsys battery | grep temperature | tr -dc 0-9); [ -n "$t" ] && [ "$t" -le 290 ]; do sleep 30; done
    echo "$(date +%T) batería a $t décimas de °C, carga $(adb shell dumpsys battery | grep level | tr -dc 0-9) %" | tee -a "$REGISTRO"
}
correr() { # carpeta, nombre, argumentos -e …
    local s=$1 n=$2; shift 2
    enfriar
    echo "$(date +%T) inicio $n" | tee -a "$REGISTRO"
    adb logcat -c
    adb shell am instrument -w "$@" "$RUNNER" > "$s/$n.txt" 2>&1
    adb logcat -d -s OnDeviceInference > "$s/$n.logcat.txt"
    grep -E "RESUMEN" "$s/$n.logcat.txt" | sed 's/csv=.*//' | tee -a "$REGISTRO"
    grep -qE '^OK \(' "$s/$n.txt" && echo "$(date +%T) $n: OK" | tee -a "$REGISTRO" \
        || echo "$(date +%T) $n: FALLÓ (ver $n.txt)" | tee -a "$REGISTRO"
}
bajar() { # carpeta, patrón
    for f in $(adb shell "ls $F/exports" | tr -d '\r' | grep -E "$2"); do
        grep -qx "$f" <<< "$ANTES" && continue
        adb pull "$F/exports/$f" "$1/" > /dev/null 2>&1 && ANTES="$ANTES"$'\n'"$f"
    done
}

S="$BASE_DIR/t2_semilla28617"; mkdir -p "$S"; REGISTRO="$S/registro.txt"
for m in bonsai2b gemma bonsai4b; do
    correr "$S" "camino_${T2MODELO[$m]}" -e semilla_base 28617 -e bundle bundle_node_v5.json -e modelo "${T2MODELO[$m]}" -e presupuesto no -e class "$CLASE#bundleFeedbackSmoke"
    correr "$S" "ejercicios_${T2MODELO[$m]}" -e semilla_base 28617 -e n 10 -e modelo "${T2MODELO[$m]}" -e presupuesto no -e class "$CLASE#exerciseFeedbackSmoke"
    bajar "$S" '^edge_bench_(bundle|ejercicios)_.*\.csv$'
done
(cd "$S" && sha256sum ./*.csv > SHA256SUMS 2>/dev/null || true)

S="$BASE_DIR/semilla67228"; mkdir -p "$S"; REGISTRO="$S/registro.txt"
for m in bonsai2b gemma bonsai4b; do
    correr "$S" "t1h_v8_$m" -e semilla_base 67228 -e modelo "${EXT[$m]}" -e archivo "${ARCHIVO[$m]}" -e modo t1h -e repeticiones 2 -e temp_max 29.0 -e class "$CLASE#bankAccuracy"
    bajar "$S" '^edge_bench_banco_.*\.csv$'
done
(cd "$S" && sha256sum ./*.csv > SHA256SUMS 2>/dev/null || true)
echo "$(date +%T) Listo"
