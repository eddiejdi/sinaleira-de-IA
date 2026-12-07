#!/usr/bin/env bash
# Instala no OpenCode o plugin que usa o /best da Sinaleira como selecao de modelo.
#
#   bash deploy/opencode/install_opencode_plugin.sh
#
# - copia o plugin para ~/.config/opencode/plugins/sinaleira-best.ts
# - registra o plugin no opencode.jsonc (chave V2 "plugins"; "plugin" e V1/deprecated)
# - o OpenCode recarrega plugins sozinho ao salvar os arquivos (ou use /reload)
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
DEST_DIR="$HOME/.config/opencode/plugins"
DEST="$DEST_DIR/sinaleira-best.ts"
CONFIG="$HOME/.config/opencode/opencode.jsonc"

mkdir -p "$DEST_DIR"
install -m 644 "$SRC_DIR/sinaleira-best.ts" "$DEST"
echo "==> plugin instalado em $DEST"

if [ -f "$CONFIG" ]; then
    cp -p "$CONFIG" "$CONFIG.bak-sinaleira-best-$(date +%Y%m%d%H%M%S)"
    python3 - "$CONFIG" "$DEST" <<'PY'
import re
import sys
from pathlib import Path

config = Path(sys.argv[1])
dest = sys.argv[2]
entry = f'    "file://{dest}",\n'
text = config.read_text(encoding="utf-8")

if dest in text:
    print("==> plugin ja registrado no opencode.jsonc")
    sys.exit(0)

# chave V2 "plugins"; se nao existir, cria; se existir so a V1 "plugin", usa ela
m = re.search(r'^(\s*)"plugins"\s*:\s*\[', text, re.M)
if not m:
    m = re.search(r'^(\s*)"plugin"\s*:\s*\[', text, re.M)
if m:
    indent = m.group(1)
    ins = text[: m.end()] + "\n" + indent + entry.rstrip("\n") + text[m.end() :]
else:
    # sem array: cria logo apos o $schema
    m = re.search(r'^\s*\$schema\s*:.*$', text, re.M)
    if not m:
        raise SystemExit("nao encontrei $schema no opencode.jsonc")
    ins = (
        text[: m.end()]
        + '\n  // Sinaleira de IA: modelo padrao vem do /best local (FREE, health-check real)\n'
        + '  "plugins": [\n'
        + entry
        + "  ],"
        + text[m.end() :]
    )

config.write_text(ins, encoding="utf-8")
print("==> plugin registrado no opencode.jsonc")
PY
else
    echo "!! $CONFIG nao encontrado - o plugin sera carregado automaticamente (plugins/*.ts)"
fi

cat <<EOF

OK - plugin Sinaleira instalado.
   Log:    ~/.local/state/sinaleira-de-IA/opencode-selection.log
   Estado: ~/.local/state/sinaleira-de-IA/selection.json
   Comando: /best  (aplica o /best na sessao atual)
EOF
