#!/usr/bin/env bash
# Instala o hermes-model-sync no homelab (roda como USER unit, sem sudo).
#   bash deploy/hermes/install_hermes_sync.sh
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin/hermes-model-sync.py"
UNIT_DIR="$HOME/.config/systemd/user"

echo "==> Instalando script em $BIN"
mkdir -p "$HOME/.local/bin" "$UNIT_DIR"
install -m 755 "$SRC_DIR/hermes-model-sync.py" "$BIN"

echo "==> Instalando units de usuario"
install -m 644 "$SRC_DIR/hermes-model-sync.service" "$UNIT_DIR/hermes-model-sync.service"
install -m 644 "$SRC_DIR/hermes-model-sync.timer" "$UNIT_DIR/hermes-model-sync.timer"

systemctl --user daemon-reload
echo "==> Primeira execucao (sincroniza agora)"
systemctl --user start hermes-model-sync.service || true
sleep 2
systemctl --user status hermes-model-sync.service --no-pager | head -12 || true

echo "==> Habilitando timer (a cada 10 min)"
systemctl --user enable --now hermes-model-sync.timer
systemctl --user list-timers hermes-model-sync.timer --no-pager | head -4 || true

echo "==> OK. Logs: journalctl --user -u hermes-model-sync.service -n 20"
