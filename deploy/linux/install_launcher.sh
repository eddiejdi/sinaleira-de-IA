#!/usr/bin/env bash
# Instala a Sinaleira de IA como aplicativo do Linux (Cinnamon/GNOME):
#   - clone estavel em ~/apps/sinaleira-de-IA (+ venv e dependencias)
#   - icones no hicolor e em ~/.icons
#   - entrada no menu (~/.local/share/applications)
#   - atalho na area de trabalho
#
#   bash deploy/linux/install_launcher.sh
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SRC_DIR/../.." && pwd)"
APP_DIR="${SINALEIRA_APP_DIR:-$HOME/apps/sinaleira-de-IA}"
REPO_URL="${SINALEIRA_REPO_URL:-https://github.com/eddiejdi/sinaleira-de-IA.git}"
LAUNCHER="$HOME/.local/bin/sinaleira-de-ia"
APPS_DIR="$HOME/.local/share/applications"
ICON_ROOT="$HOME/.local/share/icons/hicolor"
SIZES=(16 24 32 48 64 128 256)

echo "==> Codigo em $APP_DIR"
if [ -d "$APP_DIR/.git" ]; then
    git -C "$APP_DIR" pull --ff-only || echo "(aviso: nao foi possivel atualizar)"
else
    mkdir -p "$(dirname "$APP_DIR")"
    git clone "$REPO_URL" "$APP_DIR"
fi

echo "==> Ambiente python"
if [ ! -x "$APP_DIR/venv/bin/python3" ]; then
    PY=python3.13
    command -v "$PY" >/dev/null 2>&1 || PY=python3
    "$PY" -m venv "$APP_DIR/venv"
    "$APP_DIR/venv/bin/pip" install --quiet --upgrade pip
    "$APP_DIR/venv/bin/pip" install --quiet -r "$APP_DIR/requirements.txt"
fi

echo "==> Icones"
for size in "${SIZES[@]}"; do
    src="$APP_DIR/assets/icons/sinaleira-de-IA-$size.png"
    [ -f "$src" ] || continue
    mkdir -p "$ICON_ROOT/${size}x${size}/apps"
    install -m 644 "$src" "$ICON_ROOT/${size}x${size}/apps/sinaleira-de-IA.png"
done
if [ -f "$APP_DIR/assets/icons/sinaleira-de-IA.svg" ]; then
    mkdir -p "$ICON_ROOT/scalable/apps"
    install -m 644 "$APP_DIR/assets/icons/sinaleira-de-IA.svg" "$ICON_ROOT/scalable/apps/sinaleira-de-IA.svg"
fi
mkdir -p "$HOME/.icons"
install -m 644 "$APP_DIR/assets/icons/sinaleira-de-IA-256.png" "$HOME/.icons/sinaleira-de-IA.png" 2>/dev/null || true
install -m 644 "$APP_DIR/assets/icons/sinaleira-de-IA-128.png" "$HOME/.icons/sinaleira-de-IA-128.png" 2>/dev/null || true

echo "==> Launcher"
mkdir -p "$(dirname "$LAUNCHER")"
install -m 755 "$APP_DIR/deploy/linux/sinaleira-de-ia.sh" "$LAUNCHER"

echo "==> Entrada no menu"
mkdir -p "$APPS_DIR"
sed "s|@LAUNCHER@|$LAUNCHER|g" "$APP_DIR/deploy/linux/sinaleira-de-IA.desktop" >"$APPS_DIR/sinaleira-de-IA.desktop"
chmod 644 "$APPS_DIR/sinaleira-de-IA.desktop"

echo "==> Atalho na area de trabalho"
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
mkdir -p "$DESKTOP_DIR"
install -m 755 "$APPS_DIR/sinaleira-de-IA.desktop" "$DESKTOP_DIR/sinaleira-de-IA.desktop"
command -v gio >/dev/null 2>&1 && \
    gio set "$DESKTOP_DIR/sinaleira-de-IA.desktop" metadata::trusted true 2>/dev/null || true

echo "==> Caches"
command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$APPS_DIR" 2>/dev/null || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && \
    gtk-update-icon-cache -f -t "$ICON_ROOT" >/dev/null 2>&1 || true

AUTOSTART=1
if [ "${1:-}" = "--no-autostart" ]; then
    AUTOSTART=0
fi

if [ "$AUTOSTART" = "1" ] && command -v systemctl >/dev/null 2>&1 && systemctl --user is-system-running >/dev/null 2>&1; then
    echo "==> Autostart (systemd --user)"
    mkdir -p "$HOME/.config/systemd/user"
    install -m 644 "$APP_DIR/deploy/linux/sinaleira-autostart.service" "$HOME/.config/systemd/user/sinaleira.service"
    systemctl --user daemon-reload
    systemctl --user enable --now sinaleira.service
    sleep 2
    systemctl --user is-enabled sinaleira.service || true
    systemctl --user is-active sinaleira.service || true
fi

cat <<EOF

OK - Sinaleira de IA instalada.
   Menu:        $APPS_DIR/sinaleira-de-IA.desktop
   Area de trabalho: $DESKTOP_DIR/sinaleira-de-IA.desktop
   Launcher:    $LAUNCHER
   Codigo:      $APP_DIR
EOF

if [ "$AUTOSTART" = "1" ]; then
    cat <<EOF
   Autostart:  ~/.config/systemd/user/sinaleira.service
               systemctl --user status sinaleira.service
EOF
fi
