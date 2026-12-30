#!/usr/bin/env bash
# Arranca el servicio y el portal para una sesión de la revisión con expertos y los publica con un
# Quick Tunnel de Cloudflare (thesis/PLAN-expert-review-deployment.md).
#
# Uso:
#   expert_review_serve.sh --session NOMBRE --public     # publica una dirección aleatoria sin inicio de sesión
#   expert_review_serve.sh --session NOMBRE --local      # sin túnel: solo en este equipo
#
# Cada sesión usa un directorio nuevo en $EXPERT_REVIEW_SESSIONS_DIR (por defecto ~/expert_review_sessions),
# fuera del repositorio. Con --public, cualquiera con la dirección puede usar el portal y gastar con la clave
# del servicio: solo debe estar abierto durante la sesión. Ctrl+C detiene todo.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
SERVICE_DIR="$ROOT/prototypes/reference_implementation"
PORTAL_DIR="$ROOT/prototypes/teacher_web_portal"
SESSIONS_DIR="${EXPERT_REVIEW_SESSIONS_DIR:-$HOME/expert_review_sessions}"
# El proxy de vite.config.ts apunta a :8000 y `preview` escucha en :4173.
API_PORT=8000
PORTAL_PORT=4173

die() { echo "Error: $*" >&2; exit 2; }

usage() {
  sed -n '2,10p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

SESSION=""
PUBLIC=0
LOCAL=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --session) SESSION="${2:-}"; shift 2 ;;
    --public) PUBLIC=1; shift ;;
    --local) LOCAL=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "opción desconocida: $1 (use --help)" ;;
  esac
done

# --- Validación: antes de crear nada ni arrancar procesos.
[[ -n "$SESSION" ]] || die "indique --session NOMBRE."
[[ "$SESSION" =~ ^[A-Za-z0-9_-]+$ ]] || die "el nombre de la sesión solo admite letras, números, «-» y «_»."
# Publicar exige decirlo: nunca se abre una dirección pública por omisión.
(( PUBLIC + LOCAL == 1 )) || die "indique --public para publicar el portal o --local para usarlo solo en este equipo."
SESSION_DIR="$SESSIONS_DIR/$SESSION"
[[ ! -e "$SESSION_DIR" ]] || die "la sesión ya existe: $SESSION_DIR. Cada sesión empieza con almacenamiento vacío."

[[ -x "$ROOT/.venv/bin/uvicorn" ]] || die "falta el entorno de Python en $ROOT/.venv (ver AGENTS.md §2)."
[[ -d "$PORTAL_DIR/node_modules" ]] || die "faltan las dependencias del portal: cd $PORTAL_DIR && npm ci."
[[ -f "$SERVICE_DIR/.env" ]] || die "falta $SERVICE_DIR/.env con la clave del proveedor."
if [[ "$PUBLIC" -eq 1 ]]; then
  command -v cloudflared >/dev/null || die "falta cloudflared (sudo pacman -S cloudflared)."
fi
for port in "$API_PORT" "$PORTAL_PORT"; do
  ! ss -ltn "sport = :$port" | grep -q LISTEN || die "el puerto $port está ocupado."
done

# --- Impide la suspensión del equipo mientras dure la sesión.
if [[ -z "${EXPERT_REVIEW_INHIBITED:-}" ]] && command -v systemd-inhibit >/dev/null; then
  export EXPERT_REVIEW_INHIBITED=1
  ARGS=(--session "$SESSION")
  if [[ "$LOCAL" -eq 1 ]]; then ARGS+=(--local); else ARGS+=(--public); fi
  exec systemd-inhibit --what=sleep:idle --who="Revisión con expertos" --why="Sesión $SESSION en curso" \
    bash "${BASH_SOURCE[0]}" "${ARGS[@]}"
fi

mkdir -p "$SESSION_DIR"/{bundles,drafts,materials,plans,media,logs}
LOGS="$SESSION_DIR/logs"
PIDS=()
cleanup() {
  trap - EXIT
  # Primero los hijos de cada proceso (npx arranca node, que arranca esbuild) y después el proceso.
  for pid in "${PIDS[@]}"; do
    pkill -TERM -P "$pid" 2>/dev/null || true
    kill "$pid" 2>/dev/null || true
  done
  wait 2>/dev/null || true
  echo "Sesión $SESSION detenida. Datos y registros en $SESSION_DIR."
}
trap cleanup EXIT
trap 'exit 0' INT TERM

wait_for() {  # wait_for URL SEGUNDOS DESCRIPCIÓN
  local deadline=$((SECONDS + $2))
  until curl -sf -H 'X-User-Id: comprobacion' "$1" >/dev/null; do
    (( SECONDS < deadline )) || die "$3 no respondió en $2 s (ver $LOGS)."
    sleep 1
  done
}

echo "Sesión $SESSION en $SESSION_DIR"

echo "Arrancando el servicio..."
(
  cd "$SERVICE_DIR"
  BUNDLES_STORAGE_DIR="$SESSION_DIR/bundles" DRAFTS_STORAGE_DIR="$SESSION_DIR/drafts" \
  MATERIALS_STORAGE_DIR="$SESSION_DIR/materials" PLANS_STORAGE_DIR="$SESSION_DIR/plans" \
  MEDIA_STORAGE_DIR="$SESSION_DIR/media" \
    exec "$ROOT/.venv/bin/uvicorn" src.cloud_generation_service.main:app --host 127.0.0.1 --port "$API_PORT"
) >"$LOGS/servicio.log" 2>&1 &
PIDS+=($!)

echo "Compilando el portal..."
(cd "$PORTAL_DIR" && VITE_SKELETON_FIRST=true npm run build) >"$LOGS/compilacion.log" 2>&1 \
  || die "la compilación del portal falló (ver $LOGS/compilacion.log)."
(cd "$PORTAL_DIR" && exec npx --no-install vite preview --host 127.0.0.1) >"$LOGS/portal.log" 2>&1 &
PIDS+=($!)

wait_for "http://127.0.0.1:$API_PORT/api/v1/plans" 60 "El servicio"
wait_for "http://127.0.0.1:$PORTAL_PORT/api/v1/plans" 30 "El portal"
echo "Servicio y portal listos en http://127.0.0.1:$PORTAL_PORT"

if [[ "$PUBLIC" -eq 1 ]]; then
  echo "Abriendo el túnel..."
  # HTTP/2 sobre TCP e IPv4: con QUIC (UDP) la conexión se reiniciaba cada uno o dos minutos e IPv6 no
  # tiene ruta en el equipo del autor (prueba del 2026-11-10).
  cloudflared tunnel --no-autoupdate --protocol http2 --edge-ip-version 4 \
    --url "http://127.0.0.1:$PORTAL_PORT" >"$LOGS/tunel.log" 2>&1 &
  PIDS+=($!)
  URL=""
  for _ in $(seq 1 60); do
    # api.trycloudflare.com es el servicio que entrega la dirección, no la dirección: aparece en los errores
    # (sesión e1-2026-11-16, red sin DNS para ese nombre), y el script la mostraba como la del experto.
    URL="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOGS/tunel.log" | grep -v '^https://api\.' | head -n1 || true)"
    [[ -n "$URL" ]] && break
    grep -q 'failed to request quick Tunnel' "$LOGS/tunel.log" \
      && die "cloudflared no obtuvo un túnel (ver $LOGS/tunel.log). Si es DNS, espere unos 30 s y vuelva a ejecutar con otra --session."
    sleep 1
  done
  [[ -n "$URL" ]] || die "el túnel no entregó una dirección en 60 s (ver $LOGS/tunel.log)."
  echo
  echo "  Dirección para el experto: $URL"
  echo "  Cualquiera con esta dirección puede usar el portal: compártala solo con el experto."
  echo
fi

echo "Ctrl+C detiene la sesión."
wait -n "${PIDS[@]}" || true
echo "Un proceso terminó; se detiene la sesión (ver $LOGS)." >&2
