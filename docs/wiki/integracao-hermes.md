# Integração com o Hermes

## Objetivo

O Hermes (gateway de agentes no homelab) deve usar **sempre o melhor modelo FREE de
nuvem** escolhido pela Sinaleira, sem:

- tocar a **GPU 2060** (exclusiva do trading);
- depender da **GPU 1050** para o modelo principal (só atividades leves);
- chamar provedores **pagos** (erro 402);
- depender de free tiers que dão 429 com frequência.

## Arquitetura do hook

```
hermes-gateway.service (start / restart)
        │
        │ ExecStartPre=-/usr/bin/python3 %h/.local/bin/hermes-model-sync.py
        │   (o prefixo "-" = best-effort: se a Sinaleira estiver fora, o gateway sobe)
        ▼
hermes-model-sync.py
        │ GET http://127.0.0.1:8766/best?usable=openai&scope=cloud&check=1
        ▼
Sinaleira testa candidatos com inferência real
        ├─ google/gemma-4-26b-a4b-it:free      → 429 (descartado)
        ├─ google/gemma-4-31b-it:free           → 429 (descartado)
        └─ nvidia/nemotron-3-nano-omni:free    → OK ✅
        ▼
~/.hermes/config.yaml  →  model.default / model.base_url / model.api_key
        │
        ▼
fallback_providers → gemma3:1b local (somente GPU 1050)
```

Além do hook, o **`hermes-model-sync.timer`** roda a cada **10 minutos**, para que
um modelo que entre em rate-limit seja trocado automaticamente na próxima rodada.

## Arquivos instalados

| Caminho | Papel |
|---------|-------|
| `~/.local/bin/hermes-model-sync.py` | Script de sincronização (cópia de `deploy/hermes/hermes-model-sync.py`) |
| `~/.config/systemd/user/hermes-model-sync.service` | Unit de execução única |
| `~/.config/systemd/user/hermes-model-sync.timer` | Timer de 10 min |
| `~/.config/systemd/user/hermes-gateway.service.d/sinaleira-sync.conf` | Drop-in com o `ExecStartPre` |
| `~/.hermes/config.yaml` | Config do Hermes (modo `600` — contém `api_key`) |

Instalação automatizada (a partir do clone em `/opt/sinaleira-de-IA`):

```bash
bash deploy/hermes/install_hermes_sync.sh   # script + units + timer
bash deploy/hermes/install_hermes_hook.sh   # drop-in + reativa timer + restart
```

## O que o sync altera

Apenas o bloco `model:` principal do `~/.hermes/config.yaml`:

```yaml
model:
  provider: custom
  default: "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
  base_url: "https://openrouter.ai/api/v1"
  api_key: "<chave do provedor>"
```

**Preservado intacto:**

- `auxiliary.vision` → `moondream:latest` em `http://127.0.0.1:11434/v1` — o caminho
  de **OCR/vision continua funcionando**, independente do `/best`.
- `auxiliary.compression` e `auxiliary.title_generation`.
- `fallback_providers` → `gemma3:1b` local (GPU 1050).
- Todo o restante do YAML, **inclusive comentários**.

## Comportamento

| Situação | Ação |
|----------|------|
| Modelo mudou | Faz backup (`config.yaml.bak-sinaleira-<timestamp>`), grava o novo, **reinicia** o `hermes-gateway.service` |
| Modelo igual | Não reescreve nem reinicia (idempotente) |
| Sinaleira fora do ar | Log de erro; o gateway **sobe normalmente** (hook best-effort) |
| Timeout no restart | Tratado como sucesso (o Hermes tem startup lento) |

### Variáveis de ambiente

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `SINALEIRA_URL` | `http://127.0.0.1:8766` | Endereço da Sinaleira |
| `HERMES_CONFIG` | `~/.hermes/config.yaml` | Config a alterar |
| `HERMES_SCOPE` | `cloud` | `cloud` \| `local` \| `any` |
| `HERMES_CHECK` | `1` | Usa o health-check (`check=1`) |
| `HERMES_PREFER_LOCAL` | `0` | Prioriza Ollama |
| `HERMES_SERVICE` | `hermes-gateway.service` | Unit a reiniciar |
| `SINALEIRA_TOKEN` | *(vazio)* | Bearer, se a Sinaleira exigir token |

## Segurança

- O `config.yaml` passa a conter a `api_key` do provedor → o sync aplica
  **`chmod 600`** após cada escrita.
- O `sinaleira.service` roda sem privilégios (`NoNewPrivileges`, `ProtectSystem`,
  `ProtectHome=read-only`).
- O env do sistema (`/etc/sinaleira/sinaleira.env`) também é `600`.

## Regras de GPU (não negociáveis)

| GPU | Uso permitido |
|-----|---------------|
| **2060** | **Somente trading.** Nunca pela Sinaleira/Hermes. |
| **1050** | Atividades leves: `gemma3:1b` (fallback), OCR/vision (`moondream`), compressão, títulos. |

> O modelo local pesado (`llama3.1:8b`) chegou a ser escolhido pelo `/best` e
> provocou `APIConnectionError` sob contenção de VRAM com o trading. Por isso o
> escopo padrão do Hermes é **cloud**, e o fallback local é sempre `gemma3:1b`.

## Verificação

```bash
# modelo atual do Hermes
awk '/^model:/{f=1} f&&/^[a-z_]+:/&&!/^model:/{f=0} f&&/  (default|base_url):/' ~/.hermes/config.yaml

# unidades
systemctl --user is-active hermes-gateway.service
systemctl --user is-enabled hermes-model-sync.timer

# log do sync
journalctl --user -u hermes-gateway.service -n 20 --no-pager | grep hermes-model-sync
```

Exemplo de log:

```
[hermes-model-sync] atualizando Hermes: google/gemma-4-26b-a4b-it:free -> nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free (https://openrouter.ai/api/v1)
[hermes-model-sync] backup: /home/homelab/.hermes/config.yaml.bak-sinaleira-20261205-173129
[hermes-model-sync] sem mudanca (modelo=...); nada a fazer
```

## Rollback

```bash
rm ~/.config/systemd/user/hermes-gateway.service.d/sinaleira-sync.conf
systemctl --user disable --now hermes-model-sync.timer
cp ~/.hermes/config.yaml.bak-pre-sinaleira-* ~/.hermes/config.yaml
systemctl --user daemon-reload
systemctl --user restart hermes-gateway.service
```

## Pendente: Etapa 2 (agentes → Hermes)

O único agente **não-trading** que ainda chama nuvem diretamente é
`myClaude/specialized_agents/config.py` (`LLM_CONFIG` → Google AI com
`GOOGLE_AI_API_KEY`, fallback Ollama). O plano é redirecioná-lo ao endpoint do
Hermes (`:8642`), com backup.

**Ressalva:** o `/v1/chat/completions` do Hermes (porta 8642) é um endpoint de
**agente** (com ferramentas, `model=hermes-agent`), não um proxy de inferência
rápido. Para apps que precisam apenas de completions simples, o caminho ideal
seria um proxy OpenAI-compatible leve (estilo LiteLLM) — decisão pendente.

Ver também: [API HTTP](/pt/code/sinaleira-de-IA/api-http),
[Decisões e limites](/pt/code/sinaleira-de-IA/decisoes-e-limites).
