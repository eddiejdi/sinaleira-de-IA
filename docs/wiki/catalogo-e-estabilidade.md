# Catálogo e estabilidade

## Origem: consulta **online** à API do OpenCode

A lista **nunca é fixa**. A cada consulta, o app chama o servidor local do OpenCode:

```
GET /api/model?types=chat
```

- O parâmetro `types=chat` é **obrigatório no OpenCode 2.x** — sem ele a API devolve
  lista vazia. (No 1.x o endpoint não exigia o filtro.)
- O parser tolera as duas formatos de resposta: chaves `id`/`api.id` e objetos de
  erro no array `data` (comportamento do 1.x).

Provedores observados no catálogo atual: **OpenRouter**, **OpenCode**, **GitHub
Copilot**, **NVIDIA**, **Google**, **xAI**, **Ollama**, **OpenCode Go** — ~460
modelos no total.

## Cadeia de fallback

```
API do OpenCode  ──falha──▶  cache em disco (até 10 min)  ──falha──▶  lista embutida
     (online)                          (cache)                          (fallback)
```

- O `source` no `/health` indica qual camada está ativa: `online`, `cache` ou `fallback`.
- A lista embutida (`FALLBACK_MODELS`) só entra em cena se o OpenCode estiver parado
  **e** não houver cache — é rede de segurança, não fonte de verdade.

## Score de estabilidade

O score (0–100) é heurístico e combina:

| Fator | Peso |
|-------|------|
| Confiabilidade do provedor | alto |
| Tier free vs. pago | alto (FREE ganha) |
| Status do modelo (`active`, `beta`, …) | médio |
| Tempo desde o lançamento | médio |
| Suporte a **tools** | médio |
| Tamanho de contexto | baixo-médio |

No `/best`, a ordenação é `FREE primeiro`, depois **maior score**, e desempate
alfabético pelo ID. Na GUI, a cor da linha deriva do score: **verde** (alta),
**amarelo** (média), **vermelho** (baixa).

## Curadoria de generalistas

O endpoint `/best?usable=openai` aplica uma curadoria adicional (`_generalist_rank`):

- **Preferidos**: modelos de propósito geral (chat/texto/código).
- **Ignorados**: fine-tunes de nicho — personas, trading, trailer3d, sentiment,
  laya, visão, embeddings, TTS, STT, rerank e afins.
- **Excluídos**: roteadores dinâmicos (`auto`, `router`) — podem cair em modelo
  **pago** mesmo sendo anunciados como `:free`.

Essa curadoria existe porque o Hermes e os agentes rodam tarefas gerais; trocar o
modelo por um fine-tune especializado quebraria as ferramentas.

## Provedores e consumo

| Provedor | Como é consumido | Chave |
|----------|------------------|-------|
| `openrouter` | OpenAI-compatible (`https://openrouter.ai/api/v1`) | `auth.json` do OpenCode |
| `nvidia` | API oficial NVIDIA (API key) | idem |
| `github-copilot` | **Somente via API do OpenCode** | OAuth interno do OpenCode |
| `ollama` | OpenAI-compatible local (`http://127.0.0.1:11434/v1`) | dispensada |
| `opencode-go` | OpenAI-compatible | idem |
| `google`, `xai`, … | Via OpenRouter / API do OpenCode | idem |

> **Copilot não é OpenAI-compatible.** O OAuth do Copilot fica preso dentro do
> OpenCode; o OpenCode 2.x não expõe esse token como `base_url` + `api_key`. Por isso
> o `/best` geral aponta para Copilot (ótimo para agentes que falam com a API do
> OpenCode), mas o `/best?usable=openai` **não** o oferece — ele entrega provedores
> com chave real (OpenRouter, NVIDIA, OpenCode Go, Ollama).

## Cache

| Item | Valor |
|------|-------|
| Validade | 10 minutos |
| Local (Linux/macOS) | `$XDG_CACHE_HOME/sinaleira/models.json` (ou `~/.cache/sinaleira/`) |
| Local (Windows) | `%LOCALAPPDATA%\sinaleira\models.json` |
| Forçar atualização | Botão **🔄 Atualizar**, item “Copiar Mais Disponível”, `?refresh=1` |

## Modelos “em uso”

A GUI consulta `GET /api/session/active` a cada **10 s** e resolve o modelo de cada
sessão `running`. A coluna **Em Uso** destaca as linhas com **▶ AGORA** — não
influencia no score nem no `/best`; é informação operacional.

## Modo “Em Uso” e o `/best`

São eixos independentes:

- `/best` responde “qual é o melhor FREE **disponível** agora” (com health-check).
- “Em Uso” responde “o que **eu** estou usando agora”.

Ver também: [API HTTP](/pt/code/sinaleira-de-IA/api-http) e
[Decisões e limites](/pt/code/sinaleira-de-IA/decisoes-e-limites).
