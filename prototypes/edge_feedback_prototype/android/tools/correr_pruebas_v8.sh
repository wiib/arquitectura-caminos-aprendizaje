#!/usr/bin/env bash
# EXPLORATORIO — corre en un teléfono las pruebas de la versión final del comentario de T1-H (t1h_comentario_v8) con
# Bonsai 2 2B, Gemma 4 E2B y Ternary Bonsai 2 4B, igual que en el Realme 7 (PLAN-prompt-correccion.md, F5;
# GUIA-pruebas-v8.md). Para cada modelo: enfriamiento hasta 29 °C, calibración de hilos, enfriamiento y la corrida del
# banco v9 en T1-H (2 repeticiones). Deja en la carpeta de salida la ficha del teléfono, los CSV y el registro.
#
# Uso (Git Bash, desde prototypes/edge_feedback_prototype/android):
#   tools/correr_pruebas_v8.sh --telefono honor_x7b --cpu armv80 --salida <carpeta nueva> [--modelos bonsai2b,gemma,bonsai4b]
#   tools/correr_pruebas_v8.sh --telefono honor_x7b --cpu armv80 --salida <carpeta> --comprobar   # sin correr nada
#
# Variables: PAQUETE (APK, por defecto C:/Users/kevko/edge_pruebas_v8), MODELOS (por defecto C:/Users/kevko/models),
# GEMMA (ruta del .litertlm), TEMP_MAX (décimas de °C, por defecto 290; también se pasa a la prueba como -e temp_max). Con varios teléfonos conectados: ANDROID_SERIAL.
set -euo pipefail
export MSYS_NO_PATHCONV=1

PAQUETE="${PAQUETE:-C:/Users/kevko/edge_pruebas_v8}"
MODELOS="${MODELOS:-C:/Users/kevko/models}"
GEMMA="${GEMMA:-C:/Users/kevko/.litert-lm/cache/huggingface/litert-community/gemma-4-E2B-it-litert-lm/gemma-4-E2B-it.litertlm}"
TEMP_MAX="${TEMP_MAX:-290}"
TEMP_MAX_C="$((TEMP_MAX / 10)).$((TEMP_MAX % 10))"   # para -e temp_max (°C), la espera dentro de la prueba
APP=ec.edu.ucuenca.tesis.edge
DEST=/sdcard/Android/data/$APP/files/models
EXPORTS=/sdcard/Android/data/$APP/files/exports
RUNNER=$APP.test/androidx.test.runner.AndroidJUnitRunner
CLASE=$APP.OnDeviceInferenceTest

# archivo local | nombre en el teléfono | SHA-256 | -e modelo | -e archivo
declare -A LOCAL=([bonsai2b]="$MODELOS/bonsai-2-2b/Ternary-Bonsai-2-2B-Q2_0.gguf" [bonsai4b]="$MODELOS/bonsai-2-4b/Ternary-Bonsai-2-4B-PQ2_0.gguf" [gemma]="$GEMMA")
declare -A NOMBRE=([bonsai2b]=Ternary-Bonsai-2-2B-Q2_0.gguf [bonsai4b]=Ternary-Bonsai-2-4B-PQ2_0.gguf [gemma]=gemma-4-E2B-it.litertlm)
declare -A SHA=([bonsai2b]=c2893fa6f951daee8b7263d5f49b455e57989ef56417a22125b03566dc560650 [bonsai4b]=d406b1e912c0d2a4c124ad10bf38a76ae662fdc4d24b176451403dc7b7f30409 [gemma]=181938105e0eefd105961417e8da75903eacda102c4fce9ce90f50b97139a63c)
declare -A EXT=([bonsai2b]=gguf [bonsai4b]=gguf [gemma]=litertlm)
declare -A ARCHIVO=([bonsai2b]=Bonsai-2-2B [bonsai4b]=Bonsai-2-4B [gemma]=gemma-4-E2B)

TELEFONO="" CPU="" SALIDA="" LISTA="bonsai2b,gemma,bonsai4b" COMPROBAR=0
while [ $# -gt 0 ]; do
    case "$1" in
        --telefono) TELEFONO="$2"; shift 2 ;;
        --cpu) CPU="$2"; shift 2 ;;
        --salida) SALIDA="$2"; shift 2 ;;
        --modelos) LISTA="$2"; shift 2 ;;
        --comprobar) COMPROBAR=1; shift ;;
        *) echo "Argumento desconocido: $1" >&2; exit 2 ;;
    esac
done
[ -n "$TELEFONO" ] && [ -n "$SALIDA" ] || { echo "Faltan --telefono y --salida" >&2; exit 2; }
[ "$CPU" = armv82 ] || [ "$CPU" = armv80 ] || { echo "--cpu debe ser armv82 o armv80" >&2; exit 2; }
IFS=, read -r -a ELEGIDOS <<< "$LISTA"
for m in "${ELEGIDOS[@]}"; do [ -n "${NOMBRE[$m]:-}" ] || { echo "Modelo desconocido: $m (bonsai2b, gemma, bonsai4b)" >&2; exit 2; }; done

mkdir -p "$SALIDA"
REGISTRO="$SALIDA/registro.txt"
log() { echo "$(date +%T) $*" | tee -a "$REGISTRO"; }

# 1. Teléfono autorizado y ficha.
estado=$(adb get-state 2>&1 || true)
[ "$estado" = device ] || { echo "El teléfono no está listo ($estado). Acepta la depuración USB y vuelve a intentar." >&2; exit 1; }
{
    echo "telefono=$TELEFONO"
    echo "fecha=$(date -Iseconds)"
    for p in ro.product.manufacturer ro.product.model ro.soc.model ro.board.platform ro.build.version.release ro.build.version.sdk ro.product.cpu.abilist; do
        echo "$p=$(adb shell getprop $p | tr -d '\r')"
    done
    adb shell grep -m1 MemTotal /proc/meminfo | tr -d '\r'
    echo "dotprod_en_todos_los_nucleos=$(adb shell grep -c asimddp /proc/cpuinfo | tr -d '\r') de $(adb shell grep -c ^processor /proc/cpuinfo | tr -d '\r')"
    echo "cpu_apk=$CPU"
} > "$SALIDA/ficha.txt"
log "Ficha: $(grep -E 'ro.product.model|MemTotal|dotprod' "$SALIDA/ficha.txt" | tr '\n' ' ')"
if [ "$CPU" = armv82 ] && grep -q "dotprod_en_todos_los_nucleos=0 " "$SALIDA/ficha.txt"; then
    echo "La CPU no anuncia asimddp: usa --cpu armv80 (la APK armv82 no puede correr Bonsai en este teléfono)." >&2; exit 1
fi

# 2. Modelos locales con su SHA-256.
for m in "${ELEGIDOS[@]}"; do
    [ -f "${LOCAL[$m]}" ] || { echo "Falta ${LOCAL[$m]} (ver GUIA-pruebas-v8.md)" >&2; exit 1; }
done
log "APK: $PAQUETE/apk_$CPU"
if [ $COMPROBAR = 1 ]; then
    for m in "${ELEGIDOS[@]}"; do
        remoto=$(adb shell "sha256sum $DEST/${NOMBRE[$m]} 2>/dev/null" | cut -d' ' -f1 | tr -d '\r' || true)
        log "$m: en el teléfono $([ "$remoto" = "${SHA[$m]}" ] && echo 'listo (SHA-256 correcto)' || echo 'falta o no coincide (se copiará)')"
    done
    log "Comprobación terminada; no se corrió nada."
    exit 0
fi

# 3. APK y modelos en el teléfono (sin desinstalar: así se conservan los modelos ya copiados).
adb install -r "$PAQUETE/apk_$CPU/app-debug.apk" | tail -1 | tee -a "$REGISTRO"
adb install -r "$PAQUETE/apk_$CPU/app-debug-androidTest.apk" | tail -1 | tee -a "$REGISTRO"
adb shell mkdir -p $DEST
for m in "${ELEGIDOS[@]}"; do
    remoto=$(adb shell "sha256sum $DEST/${NOMBRE[$m]} 2>/dev/null" | cut -d' ' -f1 | tr -d '\r' || true)
    if [ "$remoto" != "${SHA[$m]}" ]; then
        log "Copiando $m ($(stat -c %s "${LOCAL[$m]}") bytes)"
        adb push "${LOCAL[$m]}" "$DEST/${NOMBRE[$m]}" 2>&1 | tail -1 | tee -a "$REGISTRO"
        remoto=$(adb shell sha256sum "$DEST/${NOMBRE[$m]}" | cut -d' ' -f1 | tr -d '\r')
        [ "$remoto" = "${SHA[$m]}" ] || { log "SHA-256 de $m en el teléfono no coincide: $remoto"; exit 1; }
    fi
    log "$m listo en el teléfono"
done

# Exportaciones que ya había: al final solo se bajan las nuevas.
ANTES=$(adb shell "ls $EXPORTS 2>/dev/null" | tr -d '\r' || true)

enfriar() {
    local t
    until t=$(adb shell dumpsys battery | grep temperature | tr -dc 0-9); [ -n "$t" ] && [ "$t" -le "$TEMP_MAX" ]; do sleep 30; done
    log "batería a ${t:0:2},${t:2} °C"
}
instrumentar() { # nombre, argumentos -e …
    local n=$1; shift
    adb logcat -c
    adb shell am instrument -w "$@" "$RUNNER" > "$SALIDA/$n.txt" 2>&1 || true
    adb logcat -d -s OnDeviceInference > "$SALIDA/$n.logcat.txt" || true
    grep -E "RESUMEN|Calibración: .*turno|Batería a" "$SALIDA/$n.logcat.txt" | sed 's/csv=.*//' | tee -a "$REGISTRO" || true
    grep -qE "^OK \(" "$SALIDA/$n.txt" && log "$n: OK" || log "$n: FALLÓ o se omitió (ver $n.txt)"
}

# 4. Por modelo: calibración y corrida de la v8.
for m in "${ELEGIDOS[@]}"; do
    enfriar; log "Calibración de $m"
    instrumentar "calibracion_$m" -e modelo "${EXT[$m]}" -e archivo "${ARCHIVO[$m]}" -e temp_max "$TEMP_MAX_C" -e class "$CLASE#calibration"
    enfriar; log "T1-H v8 con $m"
    instrumentar "t1h_v8_$m" -e modelo "${EXT[$m]}" -e archivo "${ARCHIVO[$m]}" -e modo t1h -e repeticiones 2 -e temp_max "$TEMP_MAX_C" -e class "$CLASE#bankAccuracy"
done

# 5. CSV de esta sesión (los nombres usan la hora local del teléfono).
for f in $(adb shell ls $EXPORTS | tr -d '\r' | grep -E '^edge_(bench_banco|calibracion)_.*\.csv$'); do
    grep -qx "$f" <<< "$ANTES" && continue
    adb pull "$EXPORTS/$f" "$SALIDA/" 2>&1 | tail -1 >> "$REGISTRO"
done
(cd "$SALIDA" && sha256sum ./*.csv > SHA256SUMS 2>/dev/null || true)
log "Listo. Archivos en $SALIDA"
