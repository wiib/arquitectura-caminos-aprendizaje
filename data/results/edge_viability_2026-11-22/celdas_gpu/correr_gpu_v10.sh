#!/usr/bin/env bash
# Protocolo EDGE_VIABILITY_PROTOCOL.md v1.0 (§2.4 y §7: «1–2 celdas de LiteRT-LM, CPU y GPU si el teléfono la soporta»).
# Completa la celda de Gemma 4 E2B en GPU que no se corrió con las celdas de CPU (2026-11-22/23; desviación en la §12).
#
# Uso: bash correr_gpu_v10.sh <serial_adb> <carpeta_del_telefono>   (p. ej. AM4U9X3B28G00070 honor_x7b)
#
# 1. Sondeo (fuera de la muestra, como VR4): 3 casos con -e gpu true. LiteRT-LM intenta la GPU y, si falla, usa la CPU;
#    el backend usado queda en el CSV. Si no es GPU, se registra «GPU no disponible» y no hay celda de GPU.
# 2. Si es GPU: 2 sesiones formales de T2 (45 casos, semillas 42 y 28617, tope de 8 000 ms), como las de CPU.
set -uo pipefail

SERIAL="${1:?serial adb}"
TELEFONO="${2:?carpeta del teléfono (note20_ultra, honor_x7b, galaxy_a21s)}"
APP="ec.edu.ucuenca.tesis.edge"
FILES_DIR="/sdcard/Android/data/$APP/files"
RUNNER="$APP.test/androidx.test.runner.AndroidJUnitRunner"
CLASE="$APP.OnDeviceInferenceTest"
PESOS_MB=2468  # gemma-4-E2B-it.litertlm, 2 588 147 712 B

OUT_DIR="$(cd "$(dirname "$0")" && pwd)/$TELEFONO"
SONDEO_DIR="$OUT_DIR/sondeo"
LOG_DIR="$OUT_DIR/logs"
mkdir -p "$SONDEO_DIR" "$LOG_DIR"
REGISTRO="$OUT_DIR/registro.txt"
BITACORA="$OUT_DIR/bitacora.csv"
[ -f "$BITACORA" ] || echo "fecha_hora,telefono,modelo,runtime,backend,tarea,ultimo_reinicio,bateria_inicio_pct,bateria_fin_pct,modo_avion,temperatura_ambiente_c,estado_termico_inicial,modo_puerta,carga,cierre,interrupcion_externa,pesos_mb,cache_runtime_mb,csv,repeticion,incidencias" > "$BITACORA"

adb_s() { adb -s "$SERIAL" "$@"; }
log() { echo "$(date '+%F %T') $*" | tee -a "$REGISTRO"; }

leer_bat() { adb_s shell dumpsys battery | awk '/level:/{print $2}' | tr -dc '0-9'; }
leer_temp() { adb_s shell dumpsys battery | awk '/temperature:/{print $2}' | tr -dc '0-9'; }
leer_termico() {
  local st
  st=$(adb_s shell dumpsys thermalservice 2>/dev/null | awk '/Thermal Status:/{print $3; exit}' | tr -dc '0-9')
  case "$st" in 0) echo NONE ;; 1) echo LIGHT ;; 2) echo MODERATE ;; 3) echo SEVERE ;; *) echo "STATUS_${st:-NA}" ;; esac
}
leer_avion() { [ "$(adb_s shell settings get global airplane_mode_on | tr -dc '0-9')" = "1" ] && echo true || echo false; }
ultimo_reinicio() {
  local up_s
  up_s=$(adb_s shell "awk '{printf \"%.0f\", \$1}' /proc/uptime" | tr -dc '0-9')
  date -d "${up_s:-0} seconds ago" '+%Y-%m-%d %H:%M:%S' 2>/dev/null || echo "N/A"
}
despertar() {
  # Pantalla encendida y desbloqueada (handoff §4.5); con bloqueo seguro no se puede desbloquear por ADB.
  adb_s shell input keyevent KEYCODE_WAKEUP || true
  local espera=0
  while adb_s shell dumpsys window | grep -q 'isKeyguardShowing=true'; do
    [ $((espera % 60)) -eq 0 ] && log "AVISO: pantalla bloqueada; esperando desbloqueo (${espera}s)"
    sleep 10; espera=$((espera + 10))
    adb_s shell input keyevent KEYCODE_WAKEUP || true
  done
}
esperar_enfriamiento() {
  local max_wait_s=${1:-480} elapsed=0 t th
  while [ "$elapsed" -lt "$max_wait_s" ]; do
    t=$(leer_temp); th=$(leer_termico)
    if [ "$th" = "NONE" ] && [ -n "$t" ] && [ "$t" -le 345 ]; then log "Reposo térmico listo: temp=${t} (0.1C), estado=${th}, bat=$(leer_bat)%"; return 0; fi
    log "Esperando enfriamiento (${elapsed}s/${max_wait_s}s): temp=${t} (0.1C), estado=${th}"
    sleep 30; elapsed=$((elapsed + 30))
  done
  log "Tope de espera alcanzado: temp=$(leer_temp), estado=$(leer_termico), continuando"
}
ANTES=$(adb_s shell "ls $FILES_DIR/exports 2>/dev/null" | tr -d '\r')
bajar_nuevo_csv() {
  local dest="$1" f
  for f in $(adb_s shell "ls -1t $FILES_DIR/exports 2>/dev/null" | tr -d '\r' | grep -E '^edge_bench_ejercicios_.*\.csv$'); do
    grep -qx "$f" <<< "$ANTES" && continue
    adb_s pull "$FILES_DIR/exports/$f" "$dest/" >/dev/null 2>&1
    ANTES="$ANTES"$'\n'"$f"; echo "$f"; return
  done
}
clasificar_cierre() {
  local tag="$1"
  adb_s logcat -d -b crash,system,main 2>/dev/null | grep -E 'lowmemorykiller|lmkd|Out of memory|OutOfMemory|Fatal signal|SIGSEGV|SIGABRT|ANR in|has died|tesis\.edge' > "$LOG_DIR/${tag}.fallos.txt" || true
  if grep -qE 'lowmemorykiller|lmkd.*Kill|Out of memory|OutOfMemory' "$LOG_DIR/${tag}.fallos.txt"; then echo OOM
  elif grep -qE 'Fatal signal|SIGSEGV|SIGABRT' "$LOG_DIR/${tag}.fallos.txt"; then echo fallo_nativo
  elif grep -qE 'ANR in' "$LOG_DIR/${tag}.fallos.txt"; then echo ANR
  else echo cierre_sistema; fi
}
resumen_csv() {
  python3 - "$1" <<'PY'
import csv, sys, collections
r = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
ok = sum(x.get("precondiciones_ok") == "true" for x in r)
backends = collections.Counter(x.get("backend") for x in r)
print(f"{r[0]['device_id'] if r else 'SIN_FILAS'}\t{r[0]['modelo'] if r else ''}\t{backends.most_common(1)[0][0] if r else ''}\trows={len(r)} pre_ok={ok}/{len(r)} backends={dict(backends)}")
PY
}
instrumentar() {  # tag, semilla, n
  adb_s logcat -c
  adb_s shell am instrument -w -e n "$3" -e semilla_base "$2" -e modelo gemma -e gpu true \
    -e class "$CLASE#exerciseFeedbackSmoke" "$RUNNER" > "$LOG_DIR/$1.txt" 2>&1
  adb_s logcat -d -s OnDeviceInference > "$LOG_DIR/$1.logcat.txt"
}

# Ajustes del teléfono durante la corrida (se restauran al final)
TIMEOUT_ORIG=$(adb_s shell settings get system screen_off_timeout | tr -dc '0-9')
AVION_ORIG=$(adb_s shell settings get global airplane_mode_on | tr -dc '0-9')
restaurar() {
  adb_s shell settings put system screen_off_timeout "${TIMEOUT_ORIG:-30000}" || true
  adb_s shell svc power stayon false || true
  [ "$AVION_ORIG" = "1" ] || adb_s shell cmd connectivity airplane-mode disable || true
  log "Ajustes restaurados: screen_off_timeout=${TIMEOUT_ORIG}, stayon=false, modo avión original=${AVION_ORIG}"
}
trap restaurar EXIT
adb_s shell svc power stayon usb || true
adb_s shell settings put system screen_off_timeout 1800000 || true
adb_s shell cmd connectivity airplane-mode enable || true

log "=== CELDA GPU DE GEMMA 4 E2B — $TELEFONO (v1.0, commit $(git -C "$OUT_DIR/.." rev-parse --short HEAD)) ==="

# 1. Sondeo (fuera de la muestra)
esperar_enfriamiento 360; despertar
log "[SONDEO] 3 casos con -e gpu true"
instrumentar "sondeo_gpu" 7 3
SONDEO_CSV=$(bajar_nuevo_csv "$SONDEO_DIR")
if [ -z "$SONDEO_CSV" ]; then
  log "SONDEO_FALLIDO sin CSV (ver logs/sondeo_gpu.txt): cierre=$(clasificar_cierre sondeo_gpu)"
  log "LISTO $TELEFONO: sin celda de GPU (el sondeo no terminó)"; exit 0
fi
INFO=$(resumen_csv "$SONDEO_DIR/$SONDEO_CSV")
BACKEND=$(cut -f3 <<< "$INFO")
log "PHASE_DONE sondeo csv=$SONDEO_CSV backend=$BACKEND $(cut -f4 <<< "$INFO")"
if [ "$BACKEND" != "GPU" ]; then
  log "GPU no disponible en $TELEFONO: LiteRT-LM usó $BACKEND con -e gpu true; no hay celda de GPU"
  log "LISTO $TELEFONO: sin celda de GPU"; exit 0
fi

# 2. Sesiones formales de T2 en GPU
for par in "42 fria" "28617 caliente"; do
  set -- $par; semilla=$1; carga=$2; tag="t2_gemma_gpu_s${semilla}"
  esperar_enfriamiento 480; despertar
  fecha=$(date '+%Y-%m-%dT%H:%M:%S%z'); bat_ini=$(leer_bat); avion=$(leer_avion); term_ini=$(leer_termico); reinicio=$(ultimo_reinicio)
  log "[T2] Iniciando $tag (bat=${bat_ini}%, avion=${avion}, term=${term_ini})"
  instrumentar "$tag" "$semilla" 45
  bat_fin=$(leer_bat); csv_file=$(bajar_nuevo_csv "$OUT_DIR")
  cierre="ninguno"; incid="USB ADB conectado (alimentación USB); semilla=${semilla}; -e gpu true"
  if ! grep -qE '^OK \(' "$LOG_DIR/${tag}.txt"; then
    cierre=$(clasificar_cierre "$tag"); incid="${incid}; instrumentación no devolvió OK (ver logs/${tag}.txt)"
  fi
  telefono="SIN_CSV"; modelo="Gemma 4 E2B"; backend="GPU"; extra="NO_CSV"
  if [ -n "$csv_file" ]; then
    INFO=$(resumen_csv "$OUT_DIR/$csv_file")
    telefono=$(cut -f1 <<< "$INFO"); modelo=$(cut -f2 <<< "$INFO"); backend=$(cut -f3 <<< "$INFO"); extra=$(cut -f4 <<< "$INFO")
  fi
  echo "$fecha,$telefono,$modelo,LiteRT-LM,$backend,T2,$reinicio,$bat_ini,$bat_fin,$avion,N/A,$term_ini,PRODUCCION,$carga,$cierre,,$PESOS_MB,0,$csv_file,1,\"$incid\"" >> "$BITACORA"
  log "PHASE_DONE $tag csv=${csv_file:-NONE} telefono=$telefono backend=$backend $extra"
done
log "LISTO $TELEFONO: celda de GPU completa"
