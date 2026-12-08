#!/usr/bin/env bash
# Instala o Sinaleira Proxy (OpenAI-compatible leve) no homelab.
#
#   sudo bash deploy/proxy/install_proxy.sh
#
# - copia o proxy para /opt/sinaleira-proxy
# - instala a unit systemd (sinaleira-proxy.service, porta 8767)
# - habilita e reinicia o servico
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
DEST_DIR="/opt/sinaleira-proxy"
UNIT="/etc/systemd/system/sinaleira-proxy.service"

install -d -m 755 -o homelab -g homelab "$DEST_DIR"
install -m 644 -o homelab -g homelab "$SRC_DIR/sinaleira_proxy.py" "$DEST_DIR/sinaleira_proxy.py"
echo "==> proxy instalado em $DEST_DIR/sinaleira_proxy.py"

install -m 644 "$SRC_DIR/sinaleira-proxy.service" "$UNIT"
systemctl daemon-reload
systemctl enable sinaleira-proxy.service >/dev/null
systemctl restart sinaleira-proxy.service
sleep 2

if systemctl is-active --quiet sinaleira-proxy.service; then
    echo "==> sinaleira-proxy.service ativo (http://127.0.0.1:8767)"
else
    echo "!! sinaleira-proxy.service NAO ficou ativo - veja: journalctl -u sinaleira-proxy -n 40"
    exit 1
fi

echo
echo "Teste:"
echo "  curl -s http://127.0.0.1:8767/health"
echo "  curl -s http://127.0.0.1:8767/v1/chat/completions -H 'Content-Type: application/json' \\"
echo "    -d '{\"model\":\"auto\",\"messages\":[{\"role\":\"user\",\"content\":\"ping\"}]}'"
