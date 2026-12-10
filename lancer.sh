#!/usr/bin/env bash
# CyberPlume — lancement en une commande (backend FastAPI + frontend Vite).
#
# Modes :
#   ./lancer.sh            Terminal unique : backend en arrière-plan
#                          (logs dans logs/backend.log), frontend au
#                          premier plan. Ctrl-C arrête les deux.
#   ./lancer.sh --tmux     Session tmux "cyberplume" (fenêtres backend et
#                          frontend), détachable avec Ctrl-b d.
#   ./lancer.sh --stop     Arrête ce qui a été lancé (tmux et/ou PID).
#   ./lancer.sh --help     Affiche cette aide.
#
# Ports surchargeables : CYBERPLUME_BACKEND_PORT (8080),
# CYBERPLUME_FRONTEND_PORT (5173). Tout est lié à 127.0.0.1 uniquement.

set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_PORT="${CYBERPLUME_BACKEND_PORT:-8080}"
FRONTEND_PORT="${CYBERPLUME_FRONTEND_PORT:-5173}"
SESSION="cyberplume"
LOG_DIR="$ROOT/logs"
BACKEND_CMD=("$ROOT/venv/bin/uvicorn" backend.main:app --host 127.0.0.1 --port "$BACKEND_PORT")
FRONTEND_CMD=(npm run dev -- --host 127.0.0.1 --port "$FRONTEND_PORT")

info() { echo "==> $*"; }
die() { echo "ERREUR : $*" >&2; exit 1; }

usage() {
  sed -n '2,17p' "${BASH_SOURCE[0]}" | sed 's/^# \?//'
}

preflight() {
  [ -x "$ROOT/venv/bin/uvicorn" ] || die "environnement virtuel introuvable dans $ROOT/venv (voir README, installation manuelle)."
  [ -d "$ROOT/frontend/node_modules" ] || die "frontend/node_modules absent : lancer une fois 'npm install' dans frontend/."
  [ -f "$ROOT/backend/.env" ] || die "backend/.env absent : créer depuis backend/.env.example (API_KEY requise)."
  command -v curl >/dev/null 2>&1 || die "curl introuvable (requis pour vérifier le démarrage du backend)."
  local port
  for port in "$BACKEND_PORT" "$FRONTEND_PORT"; do
    if ss -ltn 2>/dev/null | grep -qE ":${port}[[:space:]]"; then
      die "port $port déjà utilisé (autre instance en cours ? ./lancer.sh --stop pour arrêter)."
    fi
  done
}

# Attend que le backend réponde (60 s max), sans attente fixe aveugle.
wait_backend() {
  info "Attente du backend sur http://127.0.0.1:$BACKEND_PORT ..."
  local i
  for i in $(seq 1 60); do
    if curl -fs "http://127.0.0.1:$BACKEND_PORT/status" >/dev/null 2>&1; then
      info "Backend prêt."
      return 0
    fi
    sleep 1
  done
  return 1
}

BPID=""
FPID=""
CLEANED=0
cleanup() {
  [ "$CLEANED" = 1 ] && return 0
  CLEANED=1
  [ -n "${FPID:-}" ] && kill "$FPID" 2>/dev/null
  [ -n "${BPID:-}" ] && kill "$BPID" 2>/dev/null
  [ -n "${FPID:-}" ] && wait "$FPID" 2>/dev/null
  [ -n "${BPID:-}" ] && wait "$BPID" 2>/dev/null
  rm -f "$LOG_DIR/backend.pid" "$LOG_DIR/frontend.pid"
  info "CyberPlume arrêté."
}

run_plain() {
  preflight
  mkdir -p "$LOG_DIR"
  trap cleanup EXIT INT TERM

  info "Démarrage du backend (logs : logs/backend.log)..."
  (cd "$ROOT" && "${BACKEND_CMD[@]}") >"$LOG_DIR/backend.log" 2>&1 &
  BPID=$!
  echo "$BPID" >"$LOG_DIR/backend.pid"

  if ! wait_backend; then
    echo "--- dernières lignes de logs/backend.log ---" >&2
    tail -20 "$LOG_DIR/backend.log" >&2 || true
    die "le backend n'a pas démarré en 60 s."
  fi

  info "Démarrage du frontend : http://127.0.0.1:$FRONTEND_PORT (Ctrl-C pour tout arrêter)"
  (cd "$ROOT/frontend" && "${FRONTEND_CMD[@]}") &
  FPID=$!
  echo "$FPID" >"$LOG_DIR/frontend.pid"
  wait "$FPID"
}

run_tmux() {
  command -v tmux >/dev/null 2>&1 || die "tmux introuvable (sudo apt install tmux)."
  if tmux has-session -t "$SESSION" 2>/dev/null; then
    info "Session tmux '$SESSION' déjà en cours : rattachement..."
    tmux attach -t "$SESSION"
    return 0
  fi
  preflight
  mkdir -p "$LOG_DIR"

  info "Création de la session tmux '$SESSION'..."
  tmux new-session -d -s "$SESSION" -n backend -c "$ROOT" "${BACKEND_CMD[*]}"
  tmux new-window -t "$SESSION" -n frontend -c "$ROOT/frontend" "${FRONTEND_CMD[*]}"

  if ! wait_backend; then
    echo "Backend non prêt après 60 s : voir la fenêtre backend (tmux attach -t $SESSION)." >&2
  fi
  info "CyberPlume prêt : http://127.0.0.1:$FRONTEND_PORT"
  info "Fenêtres : backend | frontend — détacher : Ctrl-b puis d — arrêter : ./lancer.sh --stop"
  if [ -t 0 ]; then
    tmux attach -t "$SESSION"
  else
    info "Pas de terminal interactif : session laissée en arrière-plan (tmux attach -t $SESSION)."
  fi
}

stop_all() {
  local stopped=0 f pid
  if command -v tmux >/dev/null 2>&1 && tmux has-session -t "$SESSION" 2>/dev/null; then
    tmux kill-session -t "$SESSION"
    info "Session tmux '$SESSION' arrêtée."
    stopped=1
  fi
  for f in "$LOG_DIR/backend.pid" "$LOG_DIR/frontend.pid"; do
    if [ -f "$f" ]; then
      pid="$(cat "$f")"
      kill "$pid" 2>/dev/null && info "Processus $(basename "$f" .pid) ($pid) arrêté."
      rm -f "$f"
      stopped=1
    fi
  done
  [ "$stopped" = 1 ] || info "Rien à arrêter trouvé (ni tmux, ni PID)."
}

case "${1:-}" in
  "") run_plain ;;
  --tmux) run_tmux ;;
  --stop) stop_all ;;
  --help | -h) usage ;;
  *) echo "Option inconnue : $1" >&2; usage >&2; exit 2 ;;
esac
