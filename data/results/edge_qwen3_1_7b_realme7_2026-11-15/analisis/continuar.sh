#!/usr/bin/env bash
# Continuación de correr.sh tras la pausa pedida por el autor (2026-11-15): solo los dos pasos de T2 que faltaban
# (camino node-v5, 11 casos; ejercicios, 45 casos), con la misma APK, el mismo modelo, la semilla base 28617 y el
# mismo enfriamiento. La calibración y la T1-H ya se corrieron y no se repiten.
#
# Uso: bash analisis/continuar.sh <carpeta de salida>
set -uo pipefail
export MSYS_NO_PATHCONV=1
APP=ec.edu.ucuenca.tesis.edge
FILES=/sdcard/Android/data/$APP/files
EXPORTS=$FILES/exports
RUNNER=$APP.test/androidx.test.runner.AndroidJUnitRunner
CLASE=$APP.OnDeviceInferenceTest
SALIDA="$1"
NOMBRE=Qwen3-1.7B-Q4_0.gguf
SHA_MODELO=c876f159707a4e4f70e045106c69db15bfc935a4981706fd4f65c6e7ea1e81c5
SHA_APP=710756ae5bc806d5e9712046d2ce99662b75a1c81cb5e8d2fbf867c1c7eae2d8
SHA_TEST=816efb80583efb2f25bffc46d1702f51c8bf90fd10a55c24b1f7cb9cd9f60e97
SEMILLA=28617
ARCHIVO=Qwen3-1.7B
REGISTRO="$SALIDA/registro.txt"
log() { echo "$(date '+%F %T') $*" | tee -a "$REGISTRO"; }

log "reanudación: comprobación de APK y modelo"
for p in $APP $APP.test; do
    f=$(adb shell pm path $p | sed 's/package://' | tr -d '\r' | head -1)
    h=$(adb shell sha256sum "$f" | cut -c1-64)
    esperado=$SHA_APP; [ "$p" = "$APP.test" ] && esperado=$SHA_TEST
    [ "$h" = "$esperado" ] || { log "APK $p distinta de la de b4d27ac: $h"; exit 1; }
done
h=$(adb shell sha256sum "$FILES/models/$NOMBRE" | cut -c1-64)
[ "$h" = "$SHA_MODELO" ] || { log "SHA-256 del modelo no coincide: $h"; exit 1; }
log "APK (b4d27ac) y modelo comprobados"

ANTES=$(adb shell "ls $EXPORTS 2>/dev/null" | tr -d '\r')
enfriar() {
    local t
    until t=$(adb shell dumpsys battery | grep temperature | tr -dc 0-9); [ -n "$t" ] && [ "$t" -le 290 ]; do sleep 30; done
    log "batería a $t décimas de °C"
}
bajar_nuevos() {
    for f in $(adb shell ls $EXPORTS | tr -d '\r' | grep -E '\.csv$'); do
        grep -qx "$f" <<< "$ANTES" && continue
        adb pull "$EXPORTS/$f" "$SALIDA/" > /dev/null 2>&1 && ANTES="$ANTES"$'\n'"$f" && log "CSV $f"
    done
}
correr() {
    local n="$1"; shift
    enfriar
    log "inicio $n"
    adb logcat -c
    adb shell am instrument -w "$@" "$RUNNER" > "$SALIDA/$n.txt" 2>&1
    adb logcat -d -s OnDeviceInference > "$SALIDA/$n.logcat.txt"
    grep -E "RESUMEN" "$SALIDA/$n.logcat.txt" | sed 's/csv=.*//' | tee -a "$REGISTRO"
    if grep -qE "^OK \(" "$SALIDA/$n.txt"; then log "$n: OK"; else log "$n: FALLÓ (ver $n.txt)"; fi
    bajar_nuevos
}

correr camino_qwen3 -e semilla_base "$SEMILLA" -e bundle bundle_node_v5.json -e modelo "$ARCHIVO" -e presupuesto no \
    -e class "$CLASE#bundleFeedbackSmoke"
correr ejercicios45_qwen3 -e semilla_base "$SEMILLA" -e n 45 -e modelo "$ARCHIVO" -e presupuesto no \
    -e class "$CLASE#exerciseFeedbackSmoke"
log "Listo"
