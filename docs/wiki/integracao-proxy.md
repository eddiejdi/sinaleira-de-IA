# Proxy OpenAI-compatible

Proxy **leve** (só stdlib do Python, sem GPU e sem dependência externa) que expõe a
API OpenAI-compatible na rede local e **escolhe o modelo pela Sinaleira**.

Resolve o ADR-12: o endpoint do Hermes (`127.0.0.1:8642`) é **de agente**
(ferramentas, loop, latência) e não serve para quem só quer uma completion.
O proxy é a camada de inferência rápida — a mesma que o Hermes usa, com a mesma
fonte de verdade de modelo: o `/best`.

```
cliente ──► http://127.0.0.1:8767/v1/chat/completions
                 │
                 ├─ GET http://127.0.0.1:8766/best?usable=openai&scope=cloud&check=1&tries=8
                 │     → base_url + api_key + model do FREE mais estável
                 │
                 └─ POST {base_url}/chat/completions  → provedor real (OpenRouter)
```

## Garantias

| Garantia | Como |
|----------|------|
| **Nunca paga** | O `/best` só devolve provedores FREE com chave válida |
| **Nunca GPU local** | `scope=cloud` — a GPU fica para o trading e para tarefas leves |
| **Nunca roteador dinâmico** | `openrouter/auto` e `openrouter/free` são excluídos no `/best` |
| **Nunca 402** | Em 429/403 o cache é invalidado e outro FREE é escolhido |
| **Segredo fora do código** | A `api_key` fica em memória; nunca é logada nem persistida |

## Rotas

| Rota | Formato | Uso |
|------|---------|-----|
| `POST /v1/chat/completions` | OpenAI | Completion padrão (o `model` da requisição é ignorado — quem decide é o `/best`) |
| `GET /v1/models` | OpenAI | Modelo FREE em uso |
| `POST /api/chat` | **Ollama** | *Drop-in* para clientes escritos contra a API do Ollama |
| `GET /api/tags` | **Ollama** | *Drop-in* do health-check de modelo |
| `GET /health` | — | Estado do proxy e da seleção |
| `GET /` | — | Resumo das rotas |

A compatibilidade com o formato Ollama existe porque consumidores já escritos
(ex.: `myClaude/specialized_agents/wiki_refactor.py`) falam `/api/chat` e
`/api/tags`: migrá-los para a nuvem FREE não exige reescrever o cliente.

## Instalação no homelab

```bash
sudo bash deploy/proxy/install_proxy.sh
```

Cria `/opt/sinaleira-proxy/sinaleira_proxy.py`, instala
`/etc/systemd/system/sinaleira-proxy.service` (porta **8767**, `127.0.0.1`) e
habilita o serviço no boot.

```bash
systemctl status sinaleira-proxy
curl -s http://127.0.0.1:8767/health
```

```json
{
  "status": "ok",
  "provider": "openrouter",
  "model": "liquid/lfm-3-1.7b:free",
  "score": 66,
  "cost": "FREE (OpenRouter)",
  "source": "online",
  "sinaleira": "http://127.0.0.1:8766",
  "cache_seconds": 600
}
```

## Uso

```bash
curl -s http://127.0.0.1:8767/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","messages":[{"role":"user","content":"ping"}]}'

# formato Ollama
curl -s http://127.0.0.1:8767/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","messages":[{"role":"user","content":"ping"}],"stream":false}'
```

## Variáveis

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `SINALEIRA_URL` | `http://127.0.0.1:8766` | Endpoint da Sinaleira |
| `SINALEIRA_PROXY_HOST` | `127.0.0.1` | Bind (localhost por padrão: a chave fica restrita) |
| `SINALEIRA_PROXY_PORT` | `8767` | Porta |
| `SINALEIRA_PROXY_TRIES` | `8` | Candidatos testados no health-check |
| `SINALEIRA_PROXY_CACHE` | `600` | Cache da seleção (s) |
| `SINALEIRA_PROXY_TIMEOUT` | `120` | Timeout das chamadas (s) |

## Consumidores (myClaude) — Etapa 2

O `myClaude/specialized_agents/config.py` aponta para o proxy:

```python
LLM_CLOUD_CONFIG = {
    "provider": "openai-compatible",
    "base_url": "http://127.0.0.1:8767/v1",     # OpenAI-compatible
    "ollama_base_url": "http://127.0.0.1:8767", # drop-in Ollama (/api/chat)
    "model": "auto",                            # decidido pelo /best
}

LLM_OLLAMA_CONFIG = {                            # local leve (OLLAMA_HOST/LIGHT)
    "provider": "ollama",
    "base_url": os.getenv("OLLAMA_HOST", "http://192.168.15.2:11434"),
    "model": os.getenv("OLLAMA_MODEL_LIGHT", "gemma3:1b"),
}
```

O que mudou (commit `8c758d33` do `eddie-auto-dev`):

| Antes | Depois |
|-------|--------|
| Branch **Gemini** (`generativelanguage.googleapis.com`) no `config.py` | removida — a nuvem passa pelo proxy |
| `OPENAI_COMPATIBLE_MODEL=openrouter/auto` + chave do OpenRouter em claro no drop-in | `MODEL=auto`, `BASE_URL=http://127.0.0.1:8767/v1` e **chave fora do disco** |
| `wiki_refactor.py`: gpu0 = Ollama local (`phi4-mini`), gpu1 = `11435` (ollama-gpu1 **masked**, porta morta) | gpu0 = **proxy** (nuvem FREE), gpu1 = Ollama leve (`OLLAMA_HOST`/`OLLAMA_MODEL_LIGHT`) |
| Fallback local `mistral:7b` / `mistral-nemo:12b` (pesados) | apenas modelo **leve** (`gemma3:1b` no desktop, `phi4-mini:nas` no homelab) |

No homelab o papel “local” do `wiki_refactor` usa o **Ollama do NAS**
(`OLLAMA_HOST=http://192.168.15.4:11546`) — a GPU de 2 GB fica com o trading.

> O proxy não guarda segredo: ele lê a chave do `/best` em memória. Por isso o
> drop-in do `specialized-agents-api` não tem mais `OPENAI_COMPATIBLE_API_KEY`.

## Ver também

- [API HTTP](/pt/code/sinaleira-de-IA/api-http) — o contrato do `/best`
- [Integração com o Hermes](/pt/code/sinaleira-de-IA/integracao-hermes) — o mesmo `/best` no gateway de agente
- [Decisões e limites](/pt/code/sinaleira-de-IA/decisoes-e-limites) — ADR-12 (resolvido)
