#!/usr/bin/env bash
# Carga el camino de demostración en una sesión de la revisión con expertos que ya está en marcha
# (thesis/PLAN-expert-review-showcase.md, CD-12).
#
# Uso:
#   expert_review_seed.sh --session NOMBRE --seed DIRECTORIO
#
# Copia drafts/, media/, plans/ y, si la semilla lo trae, materials/ (el video final) en el almacenamiento de la sesión, en
# $EXPERT_REVIEW_SESSIONS_DIR (por defecto ~/expert_review_sessions). Se usa al terminar el recorrido por el
# portal, nunca antes. No sobrescribe nada: si un archivo ya existe en la sesión, no copia ninguno.
set -euo pipefail

SESSIONS_DIR="${EXPERT_REVIEW_SESSIONS_DIR:-$HOME/expert_review_sessions}"
PARTS=(drafts media plans)

die() { echo "Error: $*" >&2; exit 2; }

usage() {
  sed -n '2,10p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

SESSION=""
SEED=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --session) SESSION="${2:-}"; shift 2 ;;
    --seed) SEED="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) die "opción desconocida: $1 (use --help)" ;;
  esac
done

# --- Validación completa antes de copiar nada.
[[ -n "$SESSION" ]] || die "indique --session NOMBRE."
[[ "$SESSION" =~ ^[A-Za-z0-9_-]+$ ]] || die "el nombre de la sesión solo admite letras, números, «-» y «_»."
[[ -n "$SEED" ]] || die "indique --seed DIRECTORIO."
SESSION_DIR="$SESSIONS_DIR/$SESSION"
[[ -d "$SESSION_DIR" ]] || die "la sesión no existe: $SESSION_DIR. Arránquela antes con expert_review_serve.sh."
for part in "${PARTS[@]}"; do
  [[ -d "$SEED/$part" ]] || die "a la semilla le falta $part/: $SEED."
  [[ -d "$SESSION_DIR/$part" ]] || die "a la sesión le falta $part/: $SESSION_DIR."
done
compgen -G "$SEED/drafts/*.json" >/dev/null || die "la semilla no tiene ningún borrador en drafts/."
if [[ -d "$SEED/materials" ]]; then
  [[ -d "$SESSION_DIR/materials" ]] || die "a la sesión le falta materials/: $SESSION_DIR."
  PARTS+=(materials)
fi

for part in "${PARTS[@]}"; do
  while IFS= read -r -d '' file; do
    relative="${file#"$SEED"/}"
    [[ ! -e "$SESSION_DIR/$relative" ]] || die "ya existe en la sesión: $relative. No se copió nada."
  done < <(find "$SEED/$part" -type f -print0)
done

# --- Copia.
for part in "${PARTS[@]}"; do
  cp -R --no-clobber "$SEED/$part/." "$SESSION_DIR/$part/"
done
echo "Camino de demostración cargado en la sesión $SESSION. Pida al experto que vuelva a la lista de caminos."
