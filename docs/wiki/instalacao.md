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

## Atalho no menu e na área de trabalho (Linux)

O instalador de launcher cria a entrada no **menu de aplicativos** e o atalho na
**área de trabalho**, com o ícone oficial do app (círculo verde com “S”):

```bash
bash deploy/linux/install_launcher.sh
```

O que ele faz:

| Item | Caminho |
|------|---------|
| Código (clone estável) | `~/apps/sinaleira-de-IA` |
| Ambiente Python | `~/apps/sinaleira-de-IA/venv` |
| Launcher | `~/.local/bin/sinaleira-de-ia` |
| Entrada do menu | `~/.local/share/applications/sinaleira-de-IA.desktop` |
| Atalho na área de trabalho | `~/Área de trabalho/sinaleira-de-IA.desktop` |
| Ícones | `~/.local/share/icons/hicolor/{16,24,32,48,64,128,256}x…/apps/` + `scalable/` (SVG) + `~/.icons/` |

Comportamento do launcher:

- Se a bandeja **não** estiver rodando → inicia o app (bandeja + endpoint HTTP local).
- Se já estiver rodando → **apenas abre a janela**, sem duplicar ícone nem servidor.

Os ícones são gerados por `tools/make_icons.py` (PNG 16→256 px + SVG escalável) e
versionados em `assets/icons/`:

```bash
python3 tools/make_icons.py
```

> O atalho aponta para `~/apps/sinaleira-de-IA` (não para `/tmp`), para continuar
> funcionando depois de reiniciar a máquina.

## Iniciar junto com o sistema (desktop)

### Linux (systemd --user)

O instalador de launcher já instala e habilita a unit de autostart
(`deploy/linux/sinaleira-autostart.service` → `~/.config/systemd/user/sinaleira.service`).
Para instalar sem autostart: `bash deploy/linux/install_launcher.sh --no-autostart`.

```ini
# ~/.config/systemd/user/sinaleira.service
[Unit]
Description=Sinaleira de IA - bandeja de modelos do OpenCode
After=graphical-session.target
PartOf=graphical-session.target

[Service]
Type=simple
WorkingDirectory=%h/apps/sinaleira-de-IA
ExecStart=%h/apps/sinaleira-de-IA/venv/bin/python3 %h/apps/sinaleira-de-IA/sinaleira.py
Environment=DISPLAY=:0
Environment=XAUTHORITY=%h/.Xauthority
Restart=on-failure
RestartSec=5
KillMode=mixed

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now sinaleira.service
systemctl --user status sinaleira.service
```

A bandeja passa a subir **sozinha no login**, supervisionada pelo systemd (reinicia
sozinho se cair) e sem duplicar ícone — o atalho do menu/detectado continua
abrindo apenas a janela.

> Com `loginctl enable-linger $USER` o serviço também sobe em boot, antes do login
> gráfico.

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
