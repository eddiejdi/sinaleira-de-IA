# Arquitetura

## Visão geral

A Sinaleira tem **duas funções** na mesma base de código:

1. **Aplicativo desktop** — ícone na bandeja + janela GUI com o catálogo de modelos.
2. **Serviço HTTP** — endpoint de consulta para outras máquinas e agentes.

```
┌───────────────────────────── DESKTOP ─────────────────────────────┐
│                                                                      │
│  sinaleira.py (pystray) ──abre──▶ sinaleira_gui.py (tkinter)         │
│        │                                  │                            │
│        └────────────┬─────────────────────┘                            │
│                     ▼                                                  │
│              sinaleira_data.py  (fonte única de dados)                │
│                     │  HTTP Basic → servidor local do OpenCode        │
│                     ▼                                                  │
│        GET /api/model?types=chat   (catálogo, cache 10 min)           │
│        GET /api/session/active     (modelos "em uso", a cada 10 s)    │
│                     │                                                  │
│                     ▼                                                  │
│              sinaleira_server.py  ──▶ HTTP :8765                      │
│                     (mesma porta ao lado do tray no desktop)          │
└──────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼  LAN
┌──────────────────────────── HOMELAB ────────────────────────────────┐
│                                                                       │
│  opencode-serve.service (OpenCode 2.4.4) ──▶ 127.0.0.1:4099          │
│                   ▲                                                   │
│                   │ /api/model?types=chat                            │
│                   │                                                   │
│  sinaleira.service (:8766)  ◀── fonte do catálogo                     │
│                   ▲                                                   │
│                   │ GET /best?usable=openai&scope=cloud&check=1       │
│                   │                                                   │
│  hermes-gateway.service                                            │
│    └─ ExecStartPre ─▶ hermes-model-sync.py                          │
│         └─▶ ~/.hermes/config.yaml  (model.default/base_url/api_key)  │
│                   │                                                   │
│                   └── fallback: gemma3:1b local (GPU 1050)             │
└───────────────────────────────────────────────────────────────────────┘
```

## Módulos

| Arquivo | Linhas | Responsabilidade |
|---------|-------:|------------------|
| `sinaleira_data.py` | 883 | **Fonte única de dados**: consulta online, cache, score de estabilidade, curadoria, catálogo, modelo padrão, clipboard, sessão ativa |
| `sinaleira_server.py` | 324 | Endpoint HTTP (`/health`, `/best`, `/models`), health-check de inferência, `/best?usable=openai` |
| `sinaleira_gui.py` | 345 | Janela Tkinter: tabela, filtros, "Em Uso", cópia, definir padrão |
| `sinaleira.py` | 158 | Ícone na bandeja (pystray), menu, sobe o servidor HTTP local |
| `sinaleira_cli.py` | 141 | Interface de terminal: listar, filtrar, grupos, `best`, `set`, `serve` |
| `sinaleira_clip.py` | 42 | Servidor Tkinter que mantém o clipboard do X11 sem `xclip`/`xsel` |
| `deploy/hermes/hermes-model-sync.py` | 200 | Sincroniza o Hermes com o `/best` (backup, idempotência, restart) |

## Decisões estruturais

### Tray e GUI em processos separados

`pystray` e `tkinter` não convivem bem no mesmo processo (conflito de event loop
no X11/Cinnamon fazia o menu do ícone não abrir). Por isso:

- `sinaleira.py` → processo do ícone; **abre** a GUI como processo filho.
- `sinaleira_gui.py` → processo da janela.

### Fonte única de dados

Toda a aplicação (GUI, CLI, server, tray) lê de `sinaleira_data.py`. Não existe
lista de modelos duplicada em outro lugar: a única lista embutida é a de
**emergência** (`FALLBACK_MODELS`), usada somente quando o OpenCode está
inacessível e não há cache em disco.

### Cache em disco de 10 minutos

Consultar `/api/model` a cada refresh de GUI seria desperdício. O cache fica em:

- Linux/macOS: `$XDG_CACHE_HOME/sinaleira/models.json` (ou `~/.cache/sinaleira/…`)
- Windows: `%LOCALAPPDATA%\sinaleira\models.json`

### Atualização de "Em Uso"

`GET /api/session/active` é consultado a cada **10 segundos** pela GUI; cada
sessão `running` contribui com o modelo que está usando. As linhas correspondentes
ficam azuis e recebem o marcador **▶ AGORA**.

### Refresh do endpoint HTTP

O `sinaleira_server.py` reconsulta o catálogo a cada `SINALEIRA_REFRESH` segundos
(padrão **300 s**) em background, para que `/best` não pague latência de rede.

## Topologia no homelab

| Item | Valor |
|------|-------|
| Serviço | `sinaleira.service` (system unit), usuário `homelab` |
| Código | `/opt/sinaleira-de-IA` (clone git do repositório) |
| Config | `/etc/sinaleira/sinaleira.env` (modo `600`) |
| Porta | `8766` (`0.0.0.0`) |
| OpenCode | `opencode-serve.service` (user unit) em `127.0.0.1:4099` (OpenCode 2.4.4) |
| Hermes | `hermes-gateway.service` (user unit) + drop-in `sinaleira-sync.conf` |
| Sync do Hermes | `hermes-model-sync.timer` a cada 10 min + hook a cada start |

> O `sinaleira.service` roda como usuário sem privilégios, com `ProtectSystem=full`,
> `ProtectHome=read-only`, `NoNewPrivileges=true` e `ReadWritePaths` restrito ao cache.

## Ver páginas relacionadas

- [API HTTP](/pt/code/sinaleira-de-IA/api-http)
- [Catálogo e estabilidade](/pt/code/sinaleira-de-IA/catalogo-e-estabilidade)
- [Integração com o Hermes](/pt/code/sinaleira-de-IA/integracao-hermes)
- [Decisões e limites](/pt/code/sinaleira-de-IA/decisoes-e-limites)
