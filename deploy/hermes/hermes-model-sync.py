#!/usr/bin/env python3
"""
hermes-model-sync - Sincroniza o modelo do Hermes com a Sinaleira.

Consulta GET {SINALEIRA_URL}/best?usable=openai e, se o modelo mudou,
atualiza ~/.hermes/config.yaml (model.default, model.base_url, model.api_key)
preservando o restante do arquivo (comentarios inclusive), faz backup e
reinicia o hermes-gateway.service apenas quando houver mudanca.

Idempotente: nao reescreve nem reinicia nada se o modelo ja for o atual.

Variaveis de ambiente:
  SINALEIRA_URL      (default http://127.0.0.1:8766)
  HERMES_CONFIG      (default ~/.hermes/config.yaml)
  HERMES_SCOPE       (cloud|local|any; default cloud = so nuvem, nao disputa GPU local)
  HERMES_PREFER_LOCAL (1 para priorizar Ollama; default 0)
  HERMES_SERVICE     (default hermes-gateway.service, user unit)
  SINALEIRA_TOKEN    (opcional, Bearer)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

SINALEIRA_URL = os.environ.get("SINALEIRA_URL", "http://127.0.0.1:8766").rstrip("/")
HERMES_CONFIG = Path(os.environ.get("HERMES_CONFIG", str(Path.home() / ".hermes" / "config.yaml")))
PREFER_LOCAL = os.environ.get("HERMES_PREFER_LOCAL", "0") in ("1", "true", "yes")
SCOPE = os.environ.get("HERMES_SCOPE", "cloud").lower()
if SCOPE not in ("cloud", "local", "any"):
    SCOPE = "cloud"
CHECK = os.environ.get("HERMES_CHECK", "1") in ("1", "true", "yes")
HERMES_SERVICE = os.environ.get("HERMES_SERVICE", "hermes-gateway.service")
TOKEN = os.environ.get("SINALEIRA_TOKEN", "").strip()


def log(msg):
    print(f"{datetime.now().isoformat(timespec='seconds')} [hermes-model-sync] {msg}", flush=True)


def fetch_best():
    url = f"{SINALEIRA_URL}/best?usable=openai&scope={SCOPE}"
    if CHECK:
        url += "&check=1"  # valida com inference real; pula 429/erros
    if PREFER_LOCAL:
        url += "&prefer_local=1"
    req = urllib.request.Request(url)
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


def read_current(text):
    """Le default/base_url/api_key atuais do bloco model: (indentacao 2 espacos)."""
    cur = {}
    in_model = False
    for line in text.splitlines():
        if re.match(r"^model:\s*$", line):
            in_model = True
            continue
        if in_model:
            if re.match(r"^\S", line):  # saiu do bloco model:
                break
            m = re.match(r"^  (default|model|base_url|api_key)\s*:\s*(.*)$", line)
            if m:
                key = "default" if m.group(1) == "model" else m.group(1)
                cur[key] = m.group(2).strip().strip('"').strip("'")
    return cur


def set_key(text, key, value):
    """Define '  <key>: "value"' dentro do bloco model:, substituindo ou inserindo
    logo apos 'model:'. Mantem o resto intacto."""
    quoted = f'  {key}: "{value}"'
    lines = text.splitlines()
    out = []
    in_model = False
    replaced = False
    model_idx = None
    for i, line in enumerate(lines):
        if re.match(r"^model:\s*$", line):
            in_model = True
            model_idx = len(out)
            out.append(line)
            continue
        if in_model and re.match(r"^\S", line):
            if not replaced:
                out.insert(model_idx + 1, quoted)
                replaced = True
            in_model = False
            out.append(line)
            continue
        if in_model and re.match(rf"^  (default|model)\s*:" if key == "default" else rf"^  {key}\s*:", line):
            if not replaced:
                out.append(quoted)
                replaced = True
            # pula a linha antiga (e eventuais duplicatas desta chave)
            continue
        out.append(line)
    if not replaced:
        if model_idx is not None:
            out.insert(model_idx + 1, quoted)
        else:
            out.append("model:")
            out.append(quoted)
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def remove_key(text, key):
    """Remove a linha '  <key>:' dentro do bloco model: (se existir)."""
    lines = text.splitlines()
    out = []
    in_model = False
    for line in lines:
        if re.match(r"^model:\s*$", line):
            in_model = True
            out.append(line)
            continue
        if in_model and re.match(r"^\S", line):
            in_model = False
        if in_model and re.match(rf"^  {key}\s*:", line):
            continue  # descarta a linha da chave
        out.append(line)
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def restart_service():
    for cmd in (
        ["systemctl", "--user", "restart", HERMES_SERVICE],
        ["systemctl", "restart", HERMES_SERVICE],
    ):
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=90)
            if r.returncode == 0:
                return True
        except subprocess.TimeoutExpired:
            # restart disparado; o Hermes tem startup lento mas a unit ja foi acionada
            return True
        except Exception:
            continue
    return False


def main():
    try:
        data = fetch_best()
    except Exception as exc:
        log(f"ERRO ao consultar Sinaleira: {exc}")
        return 1

    openai = data.get("openai") or {}
    model = openai.get("model")
    base_url = openai.get("base_url")
    api_key = openai.get("api_key") or ""
    if not model or not base_url:
        log(f"resposta sem model/base_url: {data}")
        return 1

    if not HERMES_CONFIG.exists():
        log(f"config nao encontrado: {HERMES_CONFIG}")
        return 1

    text = HERMES_CONFIG.read_text(encoding="utf-8")
    cur = read_current(text)

    if cur.get("default") == model and cur.get("base_url") == base_url:
        log(f"sem mudanca (modelo={model}); nada a fazer")
        return 0

    log(f"atualizando Hermes: {cur.get('default')} -> {model} ({base_url})")
    backup = HERMES_CONFIG.with_name(
        HERMES_CONFIG.name + ".bak-sinaleira-" + time.strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(HERMES_CONFIG, backup)
    log(f"backup: {backup}")

    new = set_key(text, "default", model)
    new = set_key(new, "base_url", base_url)
    if api_key:
        new = set_key(new, "api_key", api_key)
    else:
        new = remove_key(new, "api_key")  # modelo local: nao deixa chave de nuvem antiga
    HERMES_CONFIG.write_text(new, encoding="utf-8")
    # o config passa a conter a api_key do provedor: restringe permissoes
    os.chmod(HERMES_CONFIG, 0o600)

    if restart_service():
        log(f"hermes reiniciado com modelo {model}")
    else:
        log("WARN: falha ao reiniciar o hermes-gateway (config atualizado)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
