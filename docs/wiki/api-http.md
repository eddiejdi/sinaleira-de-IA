# API HTTP

O `sinaleira_server.py` expõe o catálogo para outras máquinas e agentes.

```bash
python3 sinaleira_server.py        # ou: python3 sinaleira_cli.py serve
```

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `SINALEIRA_HOST` | `0.0.0.0` | Interface de escuta |
| `SINALEIRA_PORT` | `8765` | Porta (homelab usa `8766`) |
| `SINALEIRA_REFRESH` | `300` | Segundos entre reconsultas automáticas ao catálogo |
| `SINALEIRA_TOKEN` | *(vazio)* | Se definido, exige `Authorization: Bearer <token>` |
| `OPENCODE_SERVICE_URL` | *(detectado)* | URL do servidor OpenCode |
| `OPENCODE_SERVICE_USER` | `opencode` | Usuário HTTP |
| `OPENCODE_SERVICE_PASSWORD` | *(detectado)* | Senha HTTP |

## Mapa de rotas

| Rota | Descrição |
|------|-----------|
| `GET /health` | Status do serviço (sem token) |
| `GET /best` | Modelo FREE mais estável (JSON) |
| `GET /best?format=text` | Apenas o ID `provider/model` |
| `GET /best?provider=<id>` | Melhor FREE de um provedor específico |
| `GET /best?usable=openai` | Melhor FREE **consumível por cliente OpenAI-compatible** (`base_url` + `api_key` + `model`) |
| `GET /best?usable=openai&scope=cloud\|local\|any` | Restringe o escopo do modelo |
| `GET /best?usable=openai&check=1` | Testa inferência real e pula candidatos que falham (429/403/timeout) |
| `GET /best?usable=openai&check=1&tries=N` | Quantos candidatos testar no health-check (1–20, padrão **8**) |
| `GET /models` | Catálogo completo (`?free=1&limit=N&format=text`) |
| `GET /` | Índice com o mapa de rotas |

---

## `GET /health`

```bash
curl -s http://127.0.0.1:8766/health
```

```json
{
  "status": "ok",
  "uptime_seconds": 100,
  "models": 456,
  "source": "online",
  "updated_at": "2026-12-05T20:51:26.286504+00:00"
}
```

`source` pode ser `online` (API do OpenCode), `cache` (cache em disco) ou
`fallback` (lista embutida de emergência).

## `GET /best`

```bash
curl -s http://127.0.0.1:8766/best
```

```json
{
  "model": {
    "provider": "nvidia",
    "model_id": "minimaxai/minimax-m3.1-flash",
    "full_id": "nvidia/minimaxai/minimax-m3.1-flash",
    "name": "minimax M3.1 Flash",
    "score": 95,
    "cost": "FREE (NVIDIA direct)",
    "type": "Chat"
  },
  "opencode": { "provider": "nvidia", "model": "minimaxai/minimax-m3.1-flash" },
  "source": "online",
  "updated_at": "2026-12-05T20:51:26+00:00"
}
```

### Parâmetros

| Parâmetro | Efeito |
|-----------|--------|
| `format=text` | Responde só `provider/model` (ideal para `$(...)`) |
| `provider=<id>` | Filtra por provedor (`nvidia`, `openrouter`, `github-copilot`, `ollama`…) |
| `refresh=1` | Ignora o cache e reconsulta a API |

## `GET /best?usable=openai`

Endpoint pensado para clientes **OpenAI-compatible** (Hermes, scripts, libs).
Devolve, além do modelo, os dados necessários para chamar o provedor real:

```bash
curl -s "http://127.0.0.1:8766/best?usable=openai&scope=cloud&check=1"
```

```json
{
  "model": {
    "provider": "openrouter",
    "model_id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "full_id": "openrouter/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "score": 66,
    "cost": "FREE (OpenRouter)",
    "base_url": "https://openrouter.ai/api/v1",
    "api_key": "<chave do provedor>",
    "model": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "generalist": 3
  },
  "openai": {
    "base_url": "https://openrouter.ai/api/v1",
    "api_key": "<chave>",
    "model": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
  },
  "checked": true,
  "checks": [
    { "full_id": "openrouter/google/gemma-4-26b-a4b-it:free", "ok": false, "detail": "HTTP 429: ..." },
    { "full_id": "openrouter/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "ok": true, "detail": "ok" }
  ],
  "source": "online"
}
```

### Parâmetros

| Parâmetro | Valores | Descrição |
|-----------|---------|-----------|
| `scope` | `cloud` *(padrão em uso pelo Hermes)*, `local`, `any` | `cloud` exclui Ollama; `local` só Ollama; `any` ambos |
| `prefer_local` | `1` | Coloca modelos locais (Ollama) na frente |
| `check` | `1` | **Health-check**: faz uma completion mínima em cada candidato (até `tries`, padrão 8) e devolve o primeiro que responde de verdade |
| `tries` | `1`–`20` (padrão **8**) | Quantos candidatos testar no health-check |
| `format` | `text` | Só o `full_id` |
| `refresh` | `1` | Ignora o cache |

### Regras aplicadas

- Só modelos **FREE**.
- Só modelos com **chave real** configurada (provedores locais dispensam chave).
- Só modelos **generalistas** (curadoria; fine-tunes de nicho são removidos).
- **Roteadores dinâmicos são excluídos** (`openrouter/auto`, `openrouter/free`): eles
  podem rotear para um modelo **pago** apesar do nome `:free`.
- Com `check=1`, respostas HTTP 429 (rate limit do free tier), 403 (Cloudflare) e
  timeouts **não** são escolhidas — o endpoint cai para o próximo candidato.

> O bloco `checks` mostra exatamente quais modelos foram descartados e por quê.

## `GET /models`

```bash
curl -s http://127.0.0.1:8766/models
curl -s "http://127.0.0.1:8766/models?free=1&limit=20"
curl -s "http://127.0.0.1:8766/models?free=1&limit=20&format=text"
```

| Parâmetro | Descrição |
|-----------|-----------|
| `free=1` | Somente modelos FREE |
| `limit=N` | Limite de itens |
| `format=text` | Uma linha por modelo (`provider/model`) |

## Autenticação

Com `SINALEIRA_TOKEN` definido, todas as rotas exceto `/health` exigem:

```bash
curl -s -H "Authorization: Bearer $SINALEIRA_TOKEN" http://127.0.0.1:8766/best
```

Erro sem token: `401 Unauthorized`.

## Códigos de erro

| Situação | Resposta |
|----------|----------|
| Token inválido/ausente | `401` |
| Nenhum modelo OpenAI-compatible utilizável | `404` com `{"error":"no_openai_usable_model","checks":[...]}` |
| Nenhum modelo FREE no catálogo | `404` com `{"error":"no_free_model"}` |

## Uso pelo Hermes

```bash
curl -s "http://127.0.0.1:8766/best?usable=openai&scope=cloud&check=1"
```

Esse é exatamente o endpoint usado pelo hook `hermes-model-sync` — veja
[Integração com o Hermes](/pt/code/sinaleira-de-IA/integracao-hermes).
