#!/usr/bin/env bash
# Protocolo EDGE_VIABILITY_PROTOCOL.md v1.0 (congelado 2026-11-22, commit 2bbfea9)
# Teléfono: Samsung Galaxy Note 20 Ultra (SM-N985F, Exynos 990, MemTotal 7 444 MB, gama alta)
# Orden de modelos aleatorizado con random.Random(20261122): Qwen3-1.7B -> Bonsai-2-2B -> Gemma-4-E2B
# Tarea decisoria T2: 2 sesiones × 45 casos (semillas 42 y 28617) con tope de 8 000 ms, orden aleatorio de casos.
set -uo pipefail

SERIAL="R58N92V702J"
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

# Copiar la calibración previa de Bonsai Q2_0 (2026-11-22) a calibracion/ si existe
adb_s pull "$FILES_DIR/exports/edge_calibracion_20261122_133746.csv" "$CAL_DIR/" >/dev/null 2>&1 || true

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

echo "=== INICIO CORRIDA FORMAL NOTE 20 ULTRA (v1.0, commit $(git rev-parse --short HEAD)) $(date '+%F %T') ===" | tee -a "$REGISTRO"

# 1. Calibración VR8 para Qwen3-1.7B-Q4_0 (fuera de la muestra)
esperar_enfriamiento 360
echo "$(date '+%F %T') [VR8] Iniciando calibración Qwen3-1.7B-Q4_0" | tee -a "$REGISTRO"
adb_s logcat -c
adb_s shell am instrument -w -e modelo gguf -e archivo Qwen3-1.7B-Q4_0 -e class "$CLASE#calibration" "$RUNNER" > "$LOG_DIR/cal_qwen3_1_7b.txt" 2>&1
adb_s logcat -d -s OnDeviceInference > "$LOG_DIR/cal_qwen3_1_7b.logcat.txt"
CAL_CSV=$(bajar_nuevo_csv '^edge_calibracion_.*\.csv$' "$CAL_DIR")
grep -E "Calibración:" "$LOG_DIR/cal_qwen3_1_7b.logcat.txt" | tee -a "$REGISTRO" || true
echo "PHASE_DONE VR8_cal_qwen3 csv=${CAL_CSV:-NONE} status=$(grep -oE 'OK \([0-9]+ test|FAILURES' "$LOG_DIR/cal_qwen3_1_7b.txt" | head -n1)" | tee -a "$REGISTRO"

# 2. Sesiones formales T2 en el orden aleatorizado: Qwen3-1.7B -> Bonsai-2-2B -> Gemma-4-E2B
correr_t2() {
  local arg_modelo="$1" nombre_modelo="$2" runtime="$3" backend="$4" pesos_mb="$5" semilla="$6" carga="$7"
  local tag="t2_${arg_modelo}_s${semilla}"

  esperar_enfriamiento 480

  local fecha bat_ini avion term_ini reinicio
  fecha=$(date '+%Y-%m-%dT%H:%M:%S%z')
  bat_ini=$(leer_bat)
  avion=$(leer_avion)
  term_ini=$(leer_termico)
  reinicio=$(ultimo_reinicio)

  echo "$(date '+%F %T') [T2] Iniciando $tag (bat=${bat_ini}%, avion=${avion}, term=${term_ini})" | tee -a "$REGISTRO"
  adb_s logcat -c
  adb_s shell am instrument -w \
    -e n 45 \
    -e semilla_base "$semilla" \
    -e modelo "$arg_modelo" \
    -e class "$CLASE#exerciseFeedbackSmoke" \
    "$RUNNER" > "$LOG_DIR/${tag}.txt" 2>&1
  adb_s logcat -d -s OnDeviceInference > "$LOG_DIR/${tag}.logcat.txt"

  local bat_fin csv_file cierre="ninguno" incid="USB ADB conectado (alimentación USB); semilla=${semilla}"
  bat_fin=$(leer_bat)
  csv_file=$(bajar_nuevo_csv '^edge_bench_ejercicios_.*\.csv$' "$OUT_DIR")

  if ! grep -qE '^OK \(' "$LOG_DIR/${tag}.txt"; then
    cierre="cierre_sistema"
    incid="${incid}; instrumentación no devolvió OK (ver logs/${tag}.txt)"
  fi

  local resumen pre_ok_info
  resumen=$(grep -E "RESUMEN" "$LOG_DIR/${tag}.logcat.txt" | tail -n 1 | sed 's/csv=.*//' || true)
  if [ -n "$csv_file" ] && [ -f "$OUT_DIR/$csv_file" ]; then
    pre_ok_info=$(python3 -c "import csv; r=list(csv.DictReader(open('$OUT_DIR/$csv_file', encoding='utf-8-sig'))); print(f'rows={len(r)} pre_ok={sum(x.get(\"precondiciones_ok\")==\"true\" for x in r)}/{len(r)} v={r[0].get(\"version_prompt\") if r else \"\"}')" 2>/dev/null || echo "parse_err")
  else
    pre_ok_info="NO_CSV"
  fi

  echo "$fecha,samsung SM-N985F,$nombre_modelo,$runtime,$backend,T2,$reinicio,$bat_ini,$bat_fin,$avion,N/A,$term_ini,PRODUCCION,$carga,$cierre,,$pesos_mb,0,$csv_file,1,\"$incid\"" >> "$BITACORA"
  echo "PHASE_DONE $tag csv=${csv_file:-NONE} $pre_ok_info | $resumen" | tee -a "$REGISTRO"
}

# Orden congelado (random.Random(20261122)): 1) Qwen3-1.7B, 2) Bonsai-2-2B, 3) Gemma-4-E2B
correr_t2 "Qwen3-1.7B-Q4_0" "Qwen3-1.7B-Q4_0.gguf" "llama.cpp" "CPU" "1008" "42" "fria"
correr_t2 "Qwen3-1.7B-Q4_0" "Qwen3-1.7B-Q4_0.gguf" "llama.cpp" "CPU" "1008" "28617" "caliente"

correr_t2 "Bonsai-2-2B-Q2_0" "Ternary-Bonsai-2-2B-Q2_0.gguf" "llama.cpp" "CPU" "521" "42" "fria"
correr_t2 "Bonsai-2-2B-Q2_0" "Ternary-Bonsai-2-2B-Q2_0.gguf" "llama.cpp" "CPU" "521" "28617" "caliente"

correr_t2 "gemma" "gemma-4-E2B-it.litertlm" "LiteRT-LM" "CPU" "2474" "42" "fria"
correr_t2 "gemma" "gemma-4-E2B-it.litertlm" "LiteRT-LM" "CPU" "2474" "28617" "caliente"

# SHA256SUMS de todos los CSV y ficha
(cd "$OUT_DIR" && sha256sum ficha_note20_ultra.txt bitacora.csv edge_bench_ejercicios_*.csv calibracion/*.csv 2>/dev/null > SHA256SUMS)
echo "LISTO NOTE 20 ULTRA $(date '+%F %T')" | tee -a "$REGISTRO"
