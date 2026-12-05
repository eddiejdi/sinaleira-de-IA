# Deploy no homelab

## Visão geral

O homelab (`192.168.15.2`) hospeda:

| Componente | Tipo | Porta |
|------------|------|-------|
| `sinaleira.service` | system unit | `8766` (`0.0.0.0`) |
| `opencode-serve.service` | user unit | `4099` (`127.0.0.1`) — OpenCode 2.4.4 |
| `hermes-gateway.service` | user unit | `8642` (`0.0.0.0`) — API do Hermes |
| `hermes-model-sync.timer` | user unit | — (10 min) |

## Instalação

```bash
sudo bash deploy/install_homelab.sh
```

O script:

1. Clona (ou atualiza) o repositório em `/opt/sinaleira-de-IA`.
2. Detecta a senha do servidor OpenCode (`service.json` ou container docker
   `opencode`) e grava `/etc/sinaleira/sinaleira.env` com modo `600`.
3. Instala `/etc/systemd/system/sinaleira.service`.
4. `systemctl enable --now sinaleira.service`.
5. Testa `/health` e `/best?format=text`.

Se a senha não for detectada:

```bash
sudo OPENCODE_PASSWORD=... bash deploy/install_homelab.sh
```

## Arquivos

### `/etc/systemd/system/sinaleira.service`

```ini
[Unit]
Description=Sinaleira de IA - endpoint HTTP de modelos (mais disponivel / free)
Documentation=https://github.com/eddiejdi/sinaleira-de-IA
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=homelab
Group=homelab
WorkingDirectory=/opt/sinaleira-de-IA
EnvironmentFile=/etc/sinaleira/sinaleira.env
Environment=PYTHONUNBUFFERED=1
Environment=HOME=/home/homelab
ExecStart=/usr/bin/python3 /opt/sinaleira-de-IA/sinaleira_server.py
Restart=always
RestartSec=10
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ProtectHome=read-only
ReadWritePaths=/home/homelab/.cache

[Install]
WantedBy=multi-user.target
```

### `/etc/sinaleira/sinaleira.env` (modo 600)

```bash
SINALEIRA_HOST=0.0.0.0
SINALEIRA_PORT=8766
SINALEIRA_REFRESH=300
OPENCODE_SERVICE_URL=http://127.0.0.1:4099
OPENCODE_SERVICE_USER=opencode
OPENCODE_SERVICE_PASSWORD=...
```

### `~/.config/systemd/user/opencode-serve.service`

Sobe a API do OpenCode 2.4.4 (snap `2/stable`) em `127.0.0.1:4099`, com a senha
guardada em `~/.config/sinaleira-serve/password`.

## Operação

```bash
# status e logs
systemctl status sinaleira.service
journalctl -u sinaleira.service -f

# health
curl -s http://127.0.0.1:8766/health
curl -s http://192.168.15.2:8766/best?format=text

# atualizar para a versão publicada
sudo git -C /opt/sinaleira-de-IA pull --ff-only
sudo systemctl restart sinaleira.service
```

> O `sinaleira.service` usa **somente a stdlib** do Python — não precisa de `pip install`.

## Firewall / acesso LAN

O serviço escuta em `0.0.0.0:8766`. Garanta que a porta 8766 está liberada no
firewall do host para a rede local (`192.168.15.0/24`).

## Segurança aplicada

- Execução como usuário sem privilégios (`homelab`), nunca como root.
- `NoNewPrivileges=true`, `ProtectSystem=full`, `ProtectHome=read-only`.
- Escrita restrita a `ReadWritePaths` (cache).
- Env e config com `600`.
- GitHub Copilot: o `/best?usable=openai` **não** entrega esse provedor (OAuth
  preso no OpenCode) — apenas o `/best` geral pode apontar para ele.

## Integração com o Hermes

Ver [Integração com o Hermes](/pt/code/sinaleira-de-IA/integracao-hermes).

## Reversão

```bash
sudo systemctl disable --now sinaleira.service
sudo rm /etc/systemd/system/sinaleira.service /etc/sinaleira/sinaleira.env
sudo systemctl daemon-reload
```

O diretório `/opt/sinaleira-de-IA` pode ser mantido (reinstalação é idempotente).
