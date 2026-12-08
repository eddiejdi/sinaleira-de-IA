#!/usr/bin/env bash
# Rotacao da chave do OpenRouter em todos os consumidores da Sinaleira.
#
#   bash deploy/rotate/rotate_openrouter_key.sh --audit
#   bash deploy/rotate/rotate_openrouter_key.sh --key sk-or-v1-...
#   NEW_KEY='sk-or-v1-...' bash deploy/rotate/rotate_openrouter_key.sh
#
# A chave NUNCA e impressa: o script mostra apenas prefixo e hash (sha256
# truncado) para conferir se os lugares estao em sincronia.
#
# Onde a chave do OpenRouter vive:
#   1. desktop  : ~/.local/share/opencode/auth.json  (openrouter.key)
#   2. homelab  : /opt/opencode/data/auth.json       (openrouter.key, mount do container)
#   3. homelab  : ~/.hermes/config.yaml              (model.api_key, escrito pelo sync)
#
# O proxy e a Sinaleira pegam a chave do auth.json do OpenCode - por isso o
# passo 2 e' atualizar o container e reinicia-lo.
set -euo pipefail

HOMELAB="${HOMELAB:-homelab}"
DESKTOP_AUTH="${DESKTOP_AUTH:-$HOME/.local/share/opencode/auth.json}"
REMOTE_AUTH="/opt/opencode/data/auth.json"
MASK='sk-or-v1-…'

hash_key() {
    printf '%s' "$1" | sha256sum | cut -c1-12
}

mask_key() {
    local k="${1:-}"
    [ -z "$k" ] && { echo "(ausente)"; return; }
    printf '%s…%s' "${k:0:8}" "${k: -4}"
}

audit() {
    echo "== desktop: $DESKTOP_AUTH =="
    if [ -f "$DESKTOP_AUTH" ]; then
        python3 - "$DESKTOP_AUTH" <<'PY'
import hashlib, json, sys
p = sys.argv[1]
d = json.load(open(p))
k = (d.get("openrouter") or {}).get("key") or ""
print("  openrouter:", (k[:8] + "…" + k[-4:]) if k else "(ausente)", "| sha256:", hashlib.sha256(k.encode()).hexdigest()[:12] if k else "-")
PY
    else
        echo "  (arquivo nao encontrado)"
    fi

    echo "== homelab: $REMOTE_AUTH =="
    ssh -o ConnectTimeout=30 "$HOMELAB" "sudo python3 - '$REMOTE_AUTH' <<'PY'
import hashlib, json, sys
d = json.load(open(sys.argv[1]))
k = (d.get('openrouter') or {}).get('key') or ''
print('  openrouter:', (k[:8] + '…' + k[-4:]) if k else '(ausente)', '| sha256:', hashlib.sha256(k.encode()).hexdigest()[:12] if k else '-')
PY"

    echo "== homelab: ~/.hermes/config.yaml =="
    ssh -o ConnectTimeout=30 "$HOMELAB" "grep -A3 '^model:' ~/.hermes/config.yaml | grep api_key | sed -E 's/(api_key: \").*(\")/\1…\2/' | head -1"
}

apply_key() {
    local new="$1"
    local nh
    nh="$(hash_key "$new")"
    echo "==> nova chave: $(mask_key "$new") | sha256: $nh"

    echo "==> 1/5 desktop auth.json"
    # a chave chega pelo stdin (python3 -c, sem heredoc): nunca aparece em argv/ps
    printf '%s' "$new" | python3 -c '
import json, os, shutil, sys, time
path = sys.argv[1]
key = sys.stdin.read().strip()
if not key.startswith("sk-"):
    raise SystemExit("chave recebida invalida (vazia?)")
d = json.load(open(path))
shutil.copy2(path, path + ".bak-rot-" + time.strftime("%Y%m%d%H%M%S"))
d.setdefault("openrouter", {})["key"] = key
d["openrouter"]["type"] = d["openrouter"].get("type", "api")
tmp = path + ".tmp"
with open(tmp, "w") as f:
    json.dump(d, f, indent=2)
os.replace(tmp, path)
print("   ok (backup .bak-rot-*)")
' "$DESKTOP_AUTH"

    echo "==> 2/5 homelab auth.json do container"
    printf '%s' "$new" | ssh -o ConnectTimeout=30 "$HOMELAB" "sudo python3 -c '
import json, os, shutil, sys, time
path = sys.argv[1]
key = sys.stdin.read().strip()
if not key.startswith(\"sk-\"):
    raise SystemExit(\"chave recebida invalida (vazia?)\")
d = json.load(open(path))
shutil.copy2(path, path + \".bak-rot-\" + time.strftime(\"%Y%m%d%H%M%S\"))
d.setdefault(\"openrouter\", {})[\"key\"] = key
d[\"openrouter\"][\"type\"] = d[\"openrouter\"].get(\"type\", \"api\")
tmp = path + \".tmp\"
with open(tmp, \"w\") as f:
    json.dump(d, f, indent=2)
os.replace(tmp, path)
print(\"   ok (backup .bak-rot-*)\")
' '$REMOTE_AUTH'"

    echo "==> 3/5 auth.json do usuario homelab (e' o que a Sinaleira le)"
    printf '%s' "$new" | ssh -o ConnectTimeout=30 "$HOMELAB" "python3 -c '
import json, os, shutil, sys, time
path = os.path.expanduser(\"~/.local/share/opencode/auth.json\")
key = sys.stdin.read().strip()
if not key.startswith(\"sk-\"):
    raise SystemExit(\"chave recebida invalida (vazia?)\")
d = json.load(open(path))
shutil.copy2(path, path + \".bak-rot-\" + time.strftime(\"%Y%m%d%H%M%S\"))
d.setdefault(\"openrouter\", {})[\"key\"] = key
d[\"openrouter\"][\"type\"] = d[\"openrouter\"].get(\"type\", \"api\")
tmp = path + \".tmp\"
with open(tmp, \"w\") as f:
    json.dump(d, f, indent=2)
os.replace(tmp, path)
print(\"   ok (backup .bak-rot-*)\")
'"

    echo "==> 4/5 reiniciar container opencode + Sinaleira/proxy do homelab"
    ssh -o ConnectTimeout=60 "$HOMELAB" "
sudo docker restart opencode >/dev/null
sleep 5
sudo systemctl restart sinaleira.service sinaleira-proxy.service
sleep 3
systemctl is-active sinaleira.service sinaleira-proxy.service | tr '\n' ' '; echo"

    echo "==> 5/5 resincronizar o Hermes (model.api_key vem do /best)"
    ssh -o ConnectTimeout=60 "$HOMELAB" "python3 ~/.local/bin/hermes-model-sync.py 2>&1 | tail -2"

    echo
    echo "== validacao =="
    ssh -o ConnectTimeout=60 "$HOMELAB" "curl -s -m 120 'http://127.0.0.1:8766/best?usable=openai&scope=cloud&check=1' | python3 -c \"
import json,sys,hashlib
d=json.load(sys.stdin); m=d.get('model') or {}
k=(d.get('openai') or {}).get('api_key') or ''
print('  homelab /best ->', m.get('provider'), '/', m.get('model_id'), '| score', m.get('score'), '| chave sha256:', hashlib.sha256(k.encode()).hexdigest()[:12])
\""
    curl -s -m 120 "http://127.0.0.1:8765/best?usable=openai&scope=cloud&check=1" | python3 -c "
import json,sys,hashlib
d=json.load(sys.stdin); m=d.get('model') or {}
k=(d.get('openai') or {}).get('api_key') or ''
print('  desktop /best ->', m.get('provider'), '/', m.get('model_id'), '| score', m.get('score'), '| chave sha256:', hashlib.sha256(k.encode()).hexdigest()[:12])
"
    echo
    echo "Audite de novo com: bash deploy/rotate/rotate_openrouter_key.sh --audit"
}

case "${1:-}" in
    --audit)
        audit
        ;;
    --key)
        [ -n "${2:-}" ] || { echo "ERRO: uso: $0 --key <nova-chave>" >&2; exit 2; }
        apply_key "$2"
        ;;
    "")
        if [ -n "${NEW_KEY:-}" ]; then
            apply_key "$NEW_KEY"
        else
            echo "uso:" >&2
            echo "  $0 --audit" >&2
            echo "  $0 --key <nova-chave>" >&2
            echo "  NEW_KEY=<nova-chave> $0" >&2
            exit 2
        fi
        ;;
    *)
        echo "ERRO: opcao desconhecida: $1" >&2
        exit 2
        ;;
esac
