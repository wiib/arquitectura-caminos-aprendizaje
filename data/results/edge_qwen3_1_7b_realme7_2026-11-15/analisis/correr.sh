#!/usr/bin/env bash
# EXPLORATORIO — Qwen3 1.7B (GGUF Q4_0 de unsloth) en el Realme 7, fuera de la muestra del protocolo de viabilidad
# Edge. Mismo procedimiento que las corridas de Bonsai 2 2B, Gemma 4 E2B y Bonsai 2 4B con la semilla base 28617
# (T1-H v8 del 2026-11-12 y T2 del 2026-11-12 y del 2026-11-13): APK armv82 de b4d27ac (ya instalada; el script
# comprueba sus SHA-256), enfriamiento de la batería a 29,0 °C antes de cada paso y semilla base 28617.
#
# Pasos: copia y SHA-256 del modelo; calibración de hilos (la app la guarda para este teléfono y este modelo);
# T1-H v8 con el banco v9 (2 repeticiones); T2 con el camino node-v5 (11 casos); T2 con los 45 casos de ejercicios.
#
# Uso: bash analisis/correr.sh <carpeta de salida> <ruta local del GGUF>
set -uo pipefail
export MSYS_NO_PATHCONV=1
APP=ec.edu.ucuenca.tesis.edge
FILES=/sdcard/Android/data/$APP/files
EXPORTS=$FILES/exports
RUNNER=$APP.test/androidx.test.runner.AndroidJUnitRunner
CLASE=$APP.OnDeviceInferenceTest
SALIDA="$1"
GGUF="$2"
NOMBRE=Qwen3-1.7B-Q4_0.gguf
SHA_MODELO=c876f159707a4e4f70e045106c69db15bfc935a4981706fd4f65c6e7ea1e81c5
SHA_APP=710756ae5bc806d5e9712046d2ce99662b75a1c81cb5e8d2fbf867c1c7eae2d8
SHA_TEST=816efb80583efb2f25bffc46d1702f51c8bf90fd10a55c24b1f7cb9cd9f60e97
SEMILLA=28617
ARCHIVO=Qwen3-1.7B
mkdir -p "$SALIDA"
REGISTRO="$SALIDA/registro.txt"
log() { echo "$(date '+%F %T') $*" | tee -a "$REGISTRO"; }

# Ficha del teléfono y comprobación de las APK.
{
    echo "Qwen3 1.7B en el Realme 7, $(date '+%F %T')"
    adb devices -l | grep -w device
    adb shell getprop ro.build.fingerprint
    adb shell cat /proc/meminfo | head -3
    adb shell dumpsys battery | grep -E "powered|level|temperature"
} > "$SALIDA/ficha.txt" 2>&1
for p in $APP $APP.test; do
    f=$(adb shell pm path $p | sed 's/package://' | tr -d '\r' | head -1)
    h=$(adb shell sha256sum "$f" | cut -c1-64)
    echo "APK $p $h ($(date +%T))" >> "$SALIDA/ficha.txt"
    esperado=$SHA_APP; [ "$p" = "$APP.test" ] && esperado=$SHA_TEST
    [ "$h" = "$esperado" ] || { log "APK $p distinta de la de b4d27ac: $h"; exit 1; }
done
log "APK comprobadas (b4d27ac)"

# Modelo: copia si falta o no coincide.
h=$(adb shell sha256sum "$FILES/models/$NOMBRE" 2>/dev/null | cut -c1-64)
if [ "$h" != "$SHA_MODELO" ]; then
    log "copiando $NOMBRE"
    adb push "$GGUF" "$FILES/models/$NOMBRE" >> "$REGISTRO" 2>&1
    h=$(adb shell sha256sum "$FILES/models/$NOMBRE" | cut -c1-64)
fi
[ "$h" = "$SHA_MODELO" ] || { log "SHA-256 del modelo en el teléfono no coincide: $h"; exit 1; }
log "modelo en el teléfono: $NOMBRE $h"

ANTES=$(adb shell "ls $EXPORTS 2>/dev/null" | tr -d '\r')
enfriar() {
    local t
    until t=$(adb shell dumpsys battery | grep temperature | tr -dc 0-9); [ -n "$t" ] && [ "$t" -le 290 ]; do sleep 30; done
    log "batería a $t décimas de °C"
}
bajar_nuevos() {   # Baja a la carpeta los CSV que aparecieron desde el último paso.
    for f in $(adb shell ls $EXPORTS | tr -d '\r' | grep -E '\.csv$'); do
        grep -qx "$f" <<< "$ANTES" && continue
        adb pull "$EXPORTS/$f" "$SALIDA/" > /dev/null 2>&1 && ANTES="$ANTES"$'\n'"$f" && log "CSV $f"
    done
}
correr() {   # $1 = nombre del paso; el resto, argumentos de am instrument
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

correr calibracion_qwen3 -e modelo gguf -e archivo "$ARCHIVO" -e temp_max 29.0 -e class "$CLASE#calibration"
correr t1h_v8_qwen3 -e semilla_base "$SEMILLA" -e modelo gguf -e archivo "$ARCHIVO" -e modo t1h -e repeticiones 2 \
    -e temp_max 29.0 -e class "$CLASE#bankAccuracy"
correr camino_qwen3 -e semilla_base "$SEMILLA" -e bundle bundle_node_v5.json -e modelo "$ARCHIVO" -e presupuesto no \
    -e class "$CLASE#bundleFeedbackSmoke"
correr ejercicios45_qwen3 -e semilla_base "$SEMILLA" -e n 45 -e modelo "$ARCHIVO" -e presupuesto no \
    -e class "$CLASE#exerciseFeedbackSmoke"
log "Listo"
