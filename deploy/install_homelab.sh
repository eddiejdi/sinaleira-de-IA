#!/usr/bin/env bash
# Instala a Sinaleira de IA (endpoint HTTP) no homelab.
#
#   sudo bash deploy/install_homelab.sh
#
# Requer: git, python3 (stdlib apenas), systemd.
set -euo pipefail

REPO_URL="https://github.com/eddiejdi/sinaleira-de-IA.git"
INSTALL_DIR="/opt/sinaleira-de-IA"
ENV_DIR="/etc/sinaleira"
ENV_FILE="$ENV_DIR/sinaleira.env"
UNIT_SRC="$(dirname "$0")/sinaleira.service"
UNIT_DST="/etc/systemd/system/sinaleira.service"

SINALEIRA_PORT="${SINALEIRA_PORT:-8766}"
SINALEIRA_HOST="${SINALEIRA_HOST:-0.0.0.0}"
OPENCODE_URL="${OPENCODE_URL:-http://127.0.0.1:18080}"
OPENCODE_USER="${OPENCODE_USER:-opencode}"

echo "==> Instalando em $INSTALL_DIR"
if [ -d "$INSTALL_DIR/.git" ]; then
  git -C "$INSTALL_DIR" pull --ff-only
else
  git clone "$REPO_URL" "$INSTALL_DIR"
fi

echo "==> Preparando $ENV_FILE"
mkdir -p "$ENV_DIR"

# Senha do servidor OpenCode: tenta service.json, depois o container docker
detect_password() {
  local pw=""
  for f in "$HOME/.local/state/opencode/service.json" "/root/.local/state/opencode/service.json"; do
    if [ -f "$f" ]; then
      pw=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('password',''))" "$f" 2>/dev/null || true)
      [ -n "$pw" ] && { echo "$pw"; return; }
    fi
  done
  if command -v docker >/dev/null 2>&1; then
    pw=$(docker inspect opencode --format '{{range .Config.Env}}{{println .}}{{end}}' 2>/dev/null \
         | grep -m1 '^OPENCODE_SERVER_PASSWORD=' | cut -d= -f2- || true)
    [ -n "$pw" ] && { echo "$pw"; return; }
  fi
  echo ""
}

PASSWORD="${OPENCODE_PASSWORD:-$(detect_password)}"
if [ -z "$PASSWORD" ]; then
  echo "!! Senha do OpenCode nao encontrada. Defina OPENCODE_PASSWORD=... e rode de novo." >&2
  exit 1
fi

cat > "$ENV_FILE" <<EOF
# Sinaleira de IA - configuracao do endpoint (gerado por install_homelab.sh)
SINALEIRA_HOST=$SINALEIRA_HOST
SINALEIRA_PORT=$SINALEIRA_PORT
SINALEIRA_REFRESH=300
OPENCODE_SERVICE_URL=$OPENCODE_URL
OPENCODE_SERVICE_USER=$OPENCODE_USER
OPENCODE_SERVICE_PASSWORD=$PASSWORD
EOF
chmod 600 "$ENV_FILE"

echo "==> Instalando unit systemd"
install -m 644 "$UNIT_SRC" "$UNIT_DST"
mkdir -p /home/homelab/.cache/sinaleira
chown -R homelab:homelab /home/homelab/.cache
systemctl daemon-reload
systemctl enable --now sinaleira.service
sleep 3

echo "==> Status"
systemctl --no-pager --full status sinaleira.service | head -15 || true

echo "==> Testando endpoint"
curl -s "http://127.0.0.1:$SINALEIRA_PORT/health" && echo
curl -s "http://127.0.0.1:$SINALEIRA_PORT/best?format=text" && echo

echo "==> OK. Endpoint em http://<host>:$SINALEIRA_PORT/best"
