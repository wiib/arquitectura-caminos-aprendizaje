#!/usr/bin/env bash
# Protocolo EDGE_VIABILITY_PROTOCOL.md v1.0 (congelado 2026-11-22; umbrales ratificados en 7e0ed22)
# Teléfono: Samsung Galaxy A21s (SM-A217M, Exynos 850 sin asimddp -> APK armv80, MemTotal 3 711 MB, único ≤ 6 GB)
# T0 obligatorio (EV-G6: 45 casos con el módulo local desactivado), luego VR8 y T2.
# Orden de modelos aleatorizado con random.Random(20261122): Qwen3-1.7B -> Bonsai-2-2B -> Gemma-4-E2B
# Tarea decisoria T2: 2 sesiones × 45 casos (semillas 42 y 28617) con tope de 8 000 ms, orden aleatorio de casos.
# Plantilla: ../honor_x7b/correr_x7b_v10.sh (y ../note20_ultra/correr_note20_v10.sh), con las correcciones del handoff (§4.5): la columna telefono
# de bitacora.csv lleva el device_id que escribe la app en el CSV y la columna modelo, el nombre canónico del CSV.
set -uo pipefail

SERIAL="R58R22NFZXN"
APP="ec.edu.ucuenca.tesis.edge"
FILES_DIR="/sdcard/Android/data/$APP/files"
RUNNER="$APP.test/androidx.test.runner.AndroidJUnitRunner"
CLASE="$APP.OnDeviceInferenceTest"

OUT_DIR="$(cd "$(dirname "$0")" && pwd)"
CAL_DIR="$OUT_DIR/calibracion"
LOG_DIR="$OUT_DIR/logs"
mkdir -p "$CAL_DIR" "$LOG_DIR"

REGISTRO="$OUT_DIR/registro.txt"
BITACORA="$OUT_DIR/bitacora.csv"

if [ ! -f "$BITACORA" ]; then
  echo "fecha_hora,telefono,modelo,runtime,backend,tarea,ultimo_reinicio,bateria_inicio_pct,bateria_fin_pct,modo_avion,temperatura_ambiente_c,estado_termico_inicial,modo_puerta,carga,cierre,interrupcion_externa,pesos_mb,cache_runtime_mb,csv,repeticion,incidencias" > "$BITACORA"
fi

adb_s() { adb -s "$SERIAL" "$@"; }

# Mantener pantalla encendida por USB y modo avión activo
adb_s shell svc power stayon usb || true
adb_s shell cmd connectivity airplane-mode enable || true

ANTES=$(adb_s shell "ls $FILES_DIR/exports 2>/dev/null" | tr -d '\r')

leer_bat() { adb_s shell dumpsys battery | awk '/level:/{print $2}' | tr -dc '0-9'; }
leer_temp() { adb_s shell dumpsys battery | awk '/temperature:/{print $2}' | tr -dc '0-9'; }
leer_termico() {
  local st
  st=$(adb_s shell dumpsys thermalservice 2>/dev/null | awk '/Thermal Status:/{print $3; exit}' | tr -dc '0-9')
  case "$st" in
    0) echo "NONE" ;;
    1) echo "LIGHT" ;;
    2) echo "MODERATE" ;;
    3) echo "SEVERE" ;;
    *) echo "STATUS_${st:-NA}" ;;
  esac
}
leer_avion() {
  local v
  v=$(adb_s shell settings get global airplane_mode_on | tr -dc '0-9')
  [ "$v" = "1" ] && echo "true" || echo "false"
}
ultimo_reinicio() {
  local up_s
  up_s=$(adb_s shell "awk '{printf \"%.0f\", \$1}' /proc/uptime" | tr -dc '0-9')
  date -d "${up_s:-0} seconds ago" '+%Y-%m-%d %H:%M:%S' 2>/dev/null || echo "N/A"
}
despertar() {
  # El protocolo pide pantalla encendida y desbloqueada (handoff §4.5). El A21s tiene bloqueo seguro: no se puede
  # desbloquear por ADB, así que la sesión no empieza hasta que la persona lo desbloquee (intento abortado del
  # 2026-11-23 10:08, ver intento_abortado_20261123_1008/LEEME.md).
  adb_s shell input keyevent KEYCODE_WAKEUP || true
  local espera=0
  while adb_s shell dumpsys window | grep -q 'isKeyguardShowing=true'; do
    [ $((espera % 60)) -eq 0 ] && echo "$(date '+%F %T') AVISO: pantalla bloqueada; esperando desbloqueo (${espera}s)" | tee -a "$REGISTRO"
    sleep 10; espera=$((espera + 10))
    adb_s shell input keyevent KEYCODE_WAKEUP || true
  done
}

esperar_enfriamiento() {
  local max_wait_s=${1:-480}
  local elapsed=0
  while [ "$elapsed" -lt "$max_wait_s" ]; do
    local t th
    t=$(leer_temp)
    th=$(leer_termico)
    if [ "$th" = "NONE" ] && [ -n "$t" ] && [ "$t" -le 345 ]; then
      echo "$(date '+%F %T') Reposo térmico listo: temp=${t} (0.1C), estado=${th}, bat=$(leer_bat)%" | tee -a "$REGISTRO"
      return 0
    fi
    echo "$(date '+%F %T') Esperando enfriamiento (${elapsed}s/${max_wait_s}s): temp=${t} (0.1C), estado=${th}" | tee -a "$REGISTRO"
    sleep 30
    elapsed=$((elapsed + 30))
  done
  echo "$(date '+%F %T') Tope de espera alcanzado: temp=$(leer_temp), estado=$(leer_termico), continuando" | tee -a "$REGISTRO"
}

bajar_nuevo_csv() {
  local patron="$1" dest="$2"
  local f nuevo=""
  for f in $(adb_s shell "ls -1t $FILES_DIR/exports 2>/dev/null" | tr -d '\r' | grep -E "$patron"); do
    grep -qx "$f" <<< "$ANTES" && continue
    adb_s pull "$FILES_DIR/exports/$f" "$dest/" >/dev/null 2>&1
    ANTES="$ANTES"$'\n'"$f"
    nuevo="$f"
    break
  done
  echo "$nuevo"
}

clasificar_cierre() {
  # Tipo de cierre del Anexo A a partir del búfer de fallos y de los registros del sistema de la sesión.
  local tag="$1"
  adb_s logcat -d -b crash,system,main 2>/dev/null | grep -E 'lowmemorykiller|lmkd|Out of memory|OutOfMemory|Fatal signal|SIGSEGV|SIGABRT|SIGKILL|ANR in|Process crashed|has died|tesis\.edge' > "$LOG_DIR/${tag}.fallos.txt" || true
  if grep -qE 'lowmemorykiller|lmkd.*Kill|Out of memory|OutOfMemory' "$LOG_DIR/${tag}.fallos.txt"; then echo "OOM"
  elif grep -qE 'Fatal signal|SIGSEGV|SIGABRT' "$LOG_DIR/${tag}.fallos.txt"; then echo "fallo_nativo"
  elif grep -qE 'ANR in' "$LOG_DIR/${tag}.fallos.txt"; then echo "ANR"
  else echo "cierre_sistema"; fi
}

echo "=== INICIO CORRIDA FORMAL GALAXY A21s (v1.0, commit $(git -C "$OUT_DIR" rev-parse --short HEAD)) $(date '+%F %T') ===" | tee -a "$REGISTRO"

DEVICE_ID="SIN_CSV"
# 2. Calibración VR8 (fuera de la muestra) de los dos modelos GGUF.
calibrar() {
  local archivo="$1" tag="$2"
  esperar_enfriamiento 360
  despertar
  echo "$(date '+%F %T') [VR8] Iniciando calibración $archivo" | tee -a "$REGISTRO"
  adb_s logcat -c
  adb_s shell am instrument -w -e modelo gguf -e archivo "$archivo" -e class "$CLASE#calibration" "$RUNNER" > "$LOG_DIR/${tag}.txt" 2>&1
  adb_s logcat -d -s OnDeviceInference > "$LOG_DIR/${tag}.logcat.txt"
  local cal_csv
  cal_csv=$(bajar_nuevo_csv '^edge_calibracion_.*\.csv$' "$CAL_DIR")
  grep -E "Calibración:" "$LOG_DIR/${tag}.logcat.txt" | tee -a "$REGISTRO" || true
  echo "PHASE_DONE VR8_${tag} csv=${cal_csv:-NONE} status=$(grep -oE 'OK \([0-9]+ test|FAILURES' "$LOG_DIR/${tag}.txt" | head -n1)" | tee -a "$REGISTRO"
}

# 3. Sesiones formales T2 en el orden aleatorizado: Qwen3-1.7B -> Bonsai-2-2B -> Gemma-4-E2B
correr_t2() {
  local arg_modelo="$1" nombre_modelo="$2" runtime="$3" backend="$4" pesos_mb="$5" semilla="$6" carga="$7"
  local tarea="${8:-T2}"
  local tag="t2_${arg_modelo}_s${semilla}"
  local extra=()
  if [ "$tarea" = "T0" ]; then tag="t0_s${semilla}"; extra=(-e t0 true); fi

  esperar_enfriamiento 480
  despertar

  local fecha bat_ini avion term_ini reinicio
  fecha=$(date '+%Y-%m-%dT%H:%M:%S%z')
  bat_ini=$(leer_bat)
  avion=$(leer_avion)
  term_ini=$(leer_termico)
  reinicio=$(ultimo_reinicio)

  echo "$(date '+%F %T') [$tarea] Iniciando $tag (bat=${bat_ini}%, avion=${avion}, term=${term_ini})" | tee -a "$REGISTRO"
  adb_s logcat -c
  adb_s shell am instrument -w \
    -e n 45 \
    -e semilla_base "$semilla" \
    -e modelo "$arg_modelo" \
    "${extra[@]}" \
    -e class "$CLASE#exerciseFeedbackSmoke" \
    "$RUNNER" > "$LOG_DIR/${tag}.txt" 2>&1
  adb_s logcat -d -s OnDeviceInference > "$LOG_DIR/${tag}.logcat.txt"

  local bat_fin csv_file cierre="ninguno" incid="USB ADB conectado (alimentación USB); semilla=${semilla}"
  bat_fin=$(leer_bat)
  csv_file=$(bajar_nuevo_csv '^edge_bench_(ejercicios|t0)_.*\.csv$' "$OUT_DIR")

  if ! grep -qE '^OK \(' "$LOG_DIR/${tag}.txt"; then
    cierre=$(clasificar_cierre "$tag")
    incid="${incid}; instrumentación no devolvió OK (ver logs/${tag}.txt y logs/${tag}.fallos.txt)"
  fi

  local info telefono="$DEVICE_ID" modelo_csv="$nombre_modelo"
  if [ -n "$csv_file" ] && [ -f "$OUT_DIR/$csv_file" ]; then
    info=$(python3 - "$OUT_DIR/$csv_file" <<'PY'
import csv, sys
r = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
ok = sum(x.get("precondiciones_ok") == "true" for x in r)
print(f"{r[0]['device_id'] if r else 'SIN_FILAS'}\t{r[0]['modelo'] if r else ''}\trows={len(r)} pre_ok={ok}/{len(r)} v={r[0].get('version_prompt') if r else ''}")
PY
)
    telefono=$(cut -f1 <<< "$info"); DEVICE_ID="$telefono"
    modelo_csv=$(cut -f2 <<< "$info")
    info=$(cut -f3 <<< "$info")
  else
    info="NO_CSV"
  fi

  echo "$fecha,$telefono,$modelo_csv,$runtime,$backend,$tarea,$reinicio,$bat_ini,$bat_fin,$avion,N/A,$term_ini,PRODUCCION,$carga,$cierre,,$pesos_mb,0,$csv_file,1,\"$incid\"" >> "$BITACORA"
  echo "PHASE_DONE $tag csv=${csv_file:-NONE} telefono=$telefono modelo=$modelo_csv $info" | tee -a "$REGISTRO"
}

# 1. T0 obligatorio (EV-G6): 45 casos con el módulo local desactivado (sin cargar el modelo).
correr_t2 "Bonsai-2-2B-Q2_0" "T0 (módulo desactivado)" "ninguno" "CPU" "" "42" "" "T0"

calibrar "Qwen3-1.7B-Q4_0" "cal_qwen3_1_7b"
calibrar "Bonsai-2-2B-Q2_0" "cal_bonsai_2_2b_q2_0"

# Orden congelado (random.Random(20261122)): 1) Qwen3-1.7B, 2) Bonsai-2-2B, 3) Gemma-4-E2B
correr_t2 "Qwen3-1.7B-Q4_0" "Qwen3-1.7B-Q4_0.gguf" "llama.cpp" "CPU" "1008" "42" "fria"
correr_t2 "Qwen3-1.7B-Q4_0" "Qwen3-1.7B-Q4_0.gguf" "llama.cpp" "CPU" "1008" "28617" "caliente"

correr_t2 "Bonsai-2-2B-Q2_0" "Ternary Bonsai 2 2B" "llama.cpp" "CPU" "521" "42" "fria"
correr_t2 "Bonsai-2-2B-Q2_0" "Ternary Bonsai 2 2B" "llama.cpp" "CPU" "521" "28617" "caliente"

correr_t2 "gemma" "Gemma 4 E2B" "LiteRT-LM" "CPU" "2468" "42" "fria"
correr_t2 "gemma" "Gemma 4 E2B" "LiteRT-LM" "CPU" "2468" "28617" "caliente"

adb_s shell svc power stayon false || true
echo "LISTO GALAXY A21s $(date '+%F %T')" | tee -a "$REGISTRO"
