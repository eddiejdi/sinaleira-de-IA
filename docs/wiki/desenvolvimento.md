# Desenvolvimento

## Ambiente

```bash
git clone https://github.com/eddiejdi/sinaleira-de-IA.git
cd sinaleira-de-IA
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

Dependências: apenas `pystray` e `Pillow` (o `sinaleira_server.py` usa só stdlib).

## Mapa do código

```
sinaleira-de-IA/
├── sinaleira.py              # tray (pystray) + sobe o HTTP local
├── sinaleira_gui.py          # janela (tkinter)
├── sinaleira_data.py         # fonte única: API, cache, score, curadoria, catálogo
├── sinaleira_server.py       # endpoint HTTP + health-check
├── sinaleira_cli.py          # CLI (listar, filtrar, best, set, serve)
├── sinaleira_clip.py         # clipboard no X11 sem xclip/xsel
├── sinaleira.sh / .bat       # atalhos
├── requirements.txt
├── deploy/
│   ├── install_homelab.sh
│   ├── sinaleira.service
│   └── hermes/
│       ├── hermes-model-sync.py
│       ├── hermes-model-sync.{service,timer}
│       ├── hermes-gateway-sinaleira.conf
│       ├── install_hermes_sync.sh
│       └── install_hermes_hook.sh
└── docs/wiki/                # fonte versionada desta wiki
```

### Funções-chave de `sinaleira_data.py`

| Função | Papel |
|--------|-------|
| `load_models(force_refresh=False)` | Devolve a lista de modelos (API → cache → fallback) |
| `get_models_status()` | Fonte ativa, contagem, timestamp |
| `_stability(...)` | Score heurístico de estabilidade |
| `_generalist_rank(...)` | Curadoria de generalistas (penaliza fine-tunes de nicho) |
| `get_openai_usable_candidates(scope=...)` | Candidatos OpenAI-compatible ordenados |
| `get_best_openai_usable(scope=...)` | Melhor candidato OpenAI-compatible |
| `get_most_available_model()` | Melhor FREE (usado pelo item de menu) |
| `get_active_models()` | Modelos com sessão `running` (coluna “Em Uso”) |
| `set_default_model(provider, model_id)` | Grava o padrão no `config.json` do OpenCode |

### Rotas de `sinaleira_server.py`

| Rota | Função |
|------|--------|
| `/health` | `get_models_status()` |
| `/best` | `get_most_available_model()` / `get_best_openai_usable()` |
| `/models` | `load_models()` |
| `_health_check_openai(candidate)` | Completion mínima contra o provedor |
| `_best_openai_usable_checked(scope)` | Itera candidatos até um responder |

## Convenções

- **Fonte única de dados**: GUI, CLI e server leem de `sinaleira_data.py`. Nada de
  duplicar a lógica de catálogo.
- **Stdlib only no server**: o endpoint HTTP roda sem dependências.
- **Preservação de arquivo**: o sync do Hermes reescreve apenas as chaves
  necessárias e mantém comentários e a estrutura do YAML.
- **Idempotência**: o sync não reescreve nem reinicia se nada mudou.
- **Best-effort em hooks**: `ExecStartPre=-` para que uma falha da Sinaleira não
  impeça o gateway de subir.

## Fluxo de trabalho

1. Trabalhar em branch própria quando a mudança for relevante.
2. Commit com mensagem conventional (`feat:`, `fix:`, `docs:`).
3. **Push junto com o commit** (a publicação é parte do commit — nunca deixar
   commit só local).
4. Atualizar o homelab:

```bash
sudo git -C /opt/sinaleira-de-IA pull --ff-only
sudo systemctl restart sinaleira.service
```

5. Se alterou o sync do Hermes:

```bash
install -m 755 /opt/sinaleira-de-IA/deploy/hermes/hermes-model-sync.py ~/.local/bin/hermes-model-sync.py
systemctl --user restart hermes-gateway.service
```

## Publicação da wiki

A fonte das páginas vive em `docs/wiki/` no repositório e é publicada no Wiki.js
(`wiki.rpa4all.com`) pelo pipeline `docs-to-wiki` do homelab:

```bash
# no homelab, após sincronizar o conteúdo em ~/.hermes/wikis/sinaleira-de-IA/
python3 ~/.hermes/skills/software-development/docs-to-wiki/scripts/publish_wiki.py \
  ~/.hermes/wikis/sinaleira-de-IA --prefix code/sinaleira-de-IA --locale pt \
  --tags code-wiki,sinaleira-de-IA --dry-run

# publicação real (mesmo comando sem --dry-run)
```

Mapeamento: `README.md` → `code/sinaleira-de-IA`; `arquitetura.md` →
`code/sinaleira-de-IA/arquitetura`; etc. Republicar é seguro (upsert).

URL: <https://wiki.rpa4all.com/pt/code/sinaleira-de-IA>

## Verificação rápida antes de publicar

```bash
python3 -m py_compile sinaleira_data.py sinaleira_server.py sinaleira_cli.py
python3 sinaleira_cli.py best
curl -s http://127.0.0.1:8765/health
```
