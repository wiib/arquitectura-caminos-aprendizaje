#!/usr/bin/env bash
# EXPLORATORIO — T2 (t2_reformulacion_v4_borrador) con los 45 casos de ejercicios_prueba.json (15 ejercicios × 3
# opciones), -e semilla_base 28617, -e presupuesto no, en el Realme 7 (APK b4d27ac). Complementa los 10 casos del
# 2026-11-12 (edge_t2_v4_realme7_semilla28617_2026-11-12): los 10 primeros deben repetirse idénticos.
# Antes de cada prueba, la batería a 29,0 °C o menos. Orden: Bonsai 2B, Gemma, Bonsai 2 4B.
# Reanudación tras la pausa del 2026-11-13 a las 13:30: solo Gemma y Bonsai 2 4B (Bonsai 2B ya corrió).
set -uo pipefail
export MSYS_NO_PATHCONV=1
APP=ec.edu.ucuenca.tesis.edge
F=/sdcard/Android/data/$APP/files
RUNNER=$APP.test/androidx.test.runner.AndroidJUnitRunner
CLASE=$APP.OnDeviceInferenceTest
S="$1"; REGISTRO="$S/registro.txt"
ANTES=$(adb shell "ls $F/exports" | tr -d '\r')
enfriar() {
    local t
    until t=$(adb shell dumpsys battery | grep temperature | tr -dc 0-9); [ -n "$t" ] && [ "$t" -le 290 ]; do sleep 30; done
    echo "$(date '+%F %T') batería a $t décimas de °C, carga $(adb shell dumpsys battery | grep level | tr -dc 0-9) %" | tee -a "$REGISTRO"
}
correr() {
    local n=$1; shift
    enfriar
    echo "$(date '+%F %T') inicio $n" | tee -a "$REGISTRO"
    adb logcat -c
    adb shell am instrument -w "$@" "$RUNNER" > "$S/$n.txt" 2>&1
    adb logcat -d -s OnDeviceInference > "$S/$n.logcat.txt"
    grep -E "RESUMEN" "$S/$n.logcat.txt" | sed 's/csv=.*//' | tee -a "$REGISTRO"
    grep -qE '^OK \(' "$S/$n.txt" && echo "$(date '+%F %T') $n: OK" | tee -a "$REGISTRO" \
        || echo "$(date '+%F %T') $n: FALLÓ (ver $n.txt)" | tee -a "$REGISTRO"
}
bajar() {
    for f in $(adb shell "ls $F/exports" | tr -d '\r' | grep -E '^edge_bench_ejercicios_.*\.csv$'); do
        grep -qx "$f" <<< "$ANTES" && continue
        adb pull "$F/exports/$f" "$S/" > /dev/null 2>&1 && ANTES="$ANTES"$'\n'"$f"
    done
}
for m in gemma Bonsai-2-4B; do
    correr "ejercicios45_$m" -e semilla_base 28617 -e n 45 -e modelo "$m" -e presupuesto no -e class "$CLASE#exerciseFeedbackSmoke"
    bajar
done
(cd "$S" && sha256sum ./*.csv > SHA256SUMS 2>/dev/null || true)
echo "$(date '+%F %T') Listo" | tee -a "$REGISTRO"
