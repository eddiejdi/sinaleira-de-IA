#!/usr/bin/env bash
# Hook Hermes -> Sinaleira: hermes-gateway sempre sobe com o melhor FREE de nuvem
# do /best localhost (http://127.0.0.1:8766). Requer hermes-model-sync ja instalado
# (deploy/hermes/install_hermes_sync.sh). Roda como USER unit, sem sudo.
#
#   bash deploy/hermes/install_hermes_hook.sh
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
UNIT_DIR="$HOME/.config/systemd/user"
DROPIN_DIR="$UNIT_DIR/hermes-gateway.service.d"

echo "==> Garante hermes-model-sync instalado"
test -x "$HOME/.local/bin/hermes-model-sync.py" || {
  echo "hermes-model-sync.py ausente; rode install_hermes_sync.sh antes." >&2
  exit 1
}

echo "==> Instala drop-in do hook em $DROPIN_DIR/sinaleira-sync.conf"
mkdir -p "$DROPIN_DIR"
install -m 644 "$SRC_DIR/hermes-gateway-sinaleira.conf" "$DROPIN_DIR/sinaleira-sync.conf"

systemctl --user daemon-reload

echo "==> Reativa timer de sincronizacao (10 min)"
systemctl --user enable --now hermes-model-sync.timer

echo "==> Restart do hermes-gateway (hook roda no pre-start)"
timeout 90 systemctl --user restart hermes-gateway.service || echo "(restart disparado; startup do Hermes e lento)"
sleep 8
systemctl --user is-active hermes-gateway.service

echo "==> Estado do modelo"
grep -E "^  (default|base_url)\s*:" "$HOME/.hermes/config.yaml" | head -3

echo "==> Journal do sync (hook)"
journalctl --user -u hermes-gateway.service -n 5 --no-pager 2>/dev/null | tail -5 || true

echo "==> OK. Hook ativo: a cada start/restart do Hermes o modelo vem do /best localhost."
