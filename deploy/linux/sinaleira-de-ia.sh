#!/usr/bin/env bash
# Lanca a Sinaleira de IA (bandeja + janela + endpoint HTTP local).
#
# Usado pelo atalho do menu e pelo atalho da area de trabalho.
# Se a bandeja ja estiver rodando, apenas abre a janela.
set -uo pipefail

APP_DIR="${SINALEIRA_APP_DIR:-$HOME/apps/sinaleira-de-IA}"
VENV="$APP_DIR/venv"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/sinaleira-de-IA"
LOG="$STATE_DIR/tray.log"
GUI="$APP_DIR/sinaleira_gui.py"
PID_FILE="${TMPDIR:-/tmp}/sinaleira_de_ia_gui.pid"

mkdir -p "$STATE_DIR"

if [ ! -x "$VENV/bin/python3" ]; then
    echo "[sinaleira] ambiente python ausente em $VENV" >&2
    exit 1
fi

gui_running() {
    [ -f "$PID_FILE" ] || return 1
    kill -0 "$(cat "$PID_FILE" 2>/dev/null)" 2>/dev/null
}

# Bandeja ja ativa? entao so abre a janela (sem duplicar icone/servidor).
if pgrep -f "$VENV/bin/python3 .*sinaleira\.py" >/dev/null 2>&1; then
    if ! gui_running; then
        setsid "$VENV/bin/python3" "$GUI" >>"$LOG" 2>&1 </dev/null &
        echo $! >"$PID_FILE" 2>/dev/null || true
    fi
    exit 0
fi

cd "$APP_DIR" || exit 1
setsid "$VENV/bin/python3" "$APP_DIR/sinaleira.py" >>"$LOG" 2>&1 </dev/null &
echo "[sinaleira] iniciado (log: $LOG)"
