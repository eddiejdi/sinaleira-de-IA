# Instalação

## Requisitos

| Item | Versão |
|------|--------|
| Python | 3.8+ |
| Dependências | `pystray>=1.0.0`, `Pillow>=10.0.0` (`requirements.txt`) |
| Fonte dos modelos | Servidor local do OpenCode em execução (API `GET /api/model`) |

O `sinaleira_server.py` usa **apenas a stdlib** — pode rodar sem `pip install`
nada, o que facilita o deploy em servidor.

## Windows

```powershell
git clone https://github.com/eddiejdi/sinaleira-de-IA.git
cd sinaleira-de-IA

python -m venv venv
.\venv\Scripts\activate

pip install -r requirements.txt

python sinaleira.py       # tray + GUI + HTTP local
python sinaleira_cli.py   # CLI
```

Atalhos prontos: `sinaleira.bat` (Windows) e `sinaleira.sh` (Linux/macOS).

## Linux / macOS

```bash
git clone https://github.com/eddiejdi/sinaleira-de-IA.git
cd sinaleira-de-IA

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt

python3 sinaleira.py
python3 sinaleira_cli.py
```

### Sem venv (servidor)

```bash
python3 sinaleira_server.py     # stdlib only
```

## Onde o app encontra o servidor do OpenCode

O app lê URL e senha do servidor OpenCode em `service.json`, nesta ordem:

1. `OPENCODE_SERVICE_FILE` (variável de ambiente, caminho alternativo)
2. `~/.local/state/opencode/service.json`
3. `~/.config/opencode/service.json`
4. `%LOCALAPPDATA%\opencode\service.json` / `%APPDATA%\opencode\service.json` (Windows)

Configuração manual (tem precedência sobre a detecção):

```bash
export OPENCODE_SERVICE_URL=http://127.0.0.1:49374
export OPENCODE_SERVICE_PASSWORD=sua-senha
export OPENCODE_SERVICE_USER=opencode   # opcional
```

> No OpenCode 2.x a senha fica em `~/.local/state/opencode/service.json`. O app envia
> `types=chat` em `/api/model` — sem esse parâmetro a API 2.x devolve lista vazia.

## Iniciar junto com o sistema (desktop)

### Linux (systemd --user)

```ini
# ~/.config/systemd/user/sinaleira.service
[Unit]
Description=Sinaleira de IA
After=graphical-session.target

[Service]
ExecStart=%h/sinaleira-de-IA/venv/bin/python %h/sinaleira-de-IA/sinaleira.py
Restart=on-failure

[Install]
WantedBy=default.target
```

```bash
systemctl --user enable --now sinaleira.service
```

### macOS (launchd)

`~/Library/LaunchAgents/com.sinaleira.tray.plist` com `ProgramArguments` apontando
para o venv, usando `RunAtLoad` e `KeepAlive`.

### Windows

Atalho em `shell:startup` apontando para `sinaleira.bat` (ou para o executável
gerado com PyInstaller, se preferir).

## Deploy como serviço no homelab

Ver a página dedicada: [Deploy no homelab](/pt/code/sinaleira-de-IA/deploy-homelab).

```bash
sudo bash deploy/install_homelab.sh
```

## Verificação da instalação

```bash
curl -s http://127.0.0.1:8765/health
curl -s "http://127.0.0.1:8765/best?format=text"
```

Esperado: `{"status":"ok", ...}` e um `provider/model` FREE.
