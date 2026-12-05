# Decisões e limites

Registro das decisões de arquitetura e dos limites conhecidos do projeto.

---

## ADR-01 — A Sinaleira é a fonte da escolha de modelo

**Decisão:** agentes consultam `/best` em vez de decidir sozinhos qual modelo usar.

**Motivo:** agentes que escolhem por conta própria acabam em provedores pagos
(erro `402`). A Sinaleira centraliza a decisão em um ponto auditável.

**Consequência:** qualquer agente novo deve consumir o endpoint, não manter lista
própria de modelos.

---

## ADR-02 — O catálogo vem de consulta **online**, nunca de lista fixa

**Decisão:** `GET /api/model?types=chat` do servidor local do OpenCode, com cache
de 10 min e lista embutida apenas como emergência.

**Motivo:** modelos, provedores e tiers free mudam com frequência; uma lista
hardcoded envelhece e leva a escolhas inválidas.

---

## ADR-03 — GitHub Copilot **não** entra no conjunto OpenAI-compatible

**Decisão:** `/best?usable=openai` **não** oferece modelos Copilot.

**Motivo:** o OAuth do Copilot fica preso dentro do OpenCode; o OpenCode 2.x não
expoe esse token como `base_url` + `api_key`. Ele continua disponível no `/best`
geral (que retorna o par `opencode.provider` / `opencode.model` para uso via a
API do OpenCode).

---

## ADR-04 — Escopo por GPU

**Decisão:**

| GPU | Uso |
|-----|-----|
| **2060** | **Exclusiva do trading.** |
| **1050** | Atividades leves (`gemma3:1b`, OCR/vision, compressão, títulos). |

**Motivo:** contenção de VRAM entre trading e inferência de agentes causava
`APIConnectionError` e travamentos.

**Consequência:** o Hermes usa `HERMES_SCOPE=cloud`; o modelo local pesado
(`llama3.1:8b`) não pode ser o principal.

---

## ADR-05 — Agentes **não-trading** apenas

**Decisão:** a integração cobre os agentes que não são de trading.

**Fora de escopo (nunca tocar):** `crypto-agent@*`, `clear-trading-agent`.

---

## ADR-06 — Preferência por generalistas

**Decisão:** o `/best?usable=openai` penaliza/exclui fine-tunes de nicho
(persona, trading, trailer3d, sentiment, laya, vision, embeddings, TTS, STT…).

**Motivo:** o Hermes e os agentes executam tarefas gerais com ferramentas;
trocar o modelo por um fine-tune especializado quebra o uso de tools.

---

## ADR-07 — Roteadores dinâmicos (`auto`) são excluídos

**Decisão:** modelos tipo `openrouter/auto` não entram como candidatos.

**Motivo:** apesar do rótulo `:free`, o roteador pode cair em um modelo **pago**
(observado: `openai/gpt-6-luna`). Isso quebraria a garantia “sempre free”.

---

## ADR-08 — Health-check de inferência (`check=1`)

**Decisão:** o `/best?usable=openai&check=1` faz uma completion mínima em até 5
candidatos e devolve o primeiro que responde de verdade.

**Motivo:** free tiers dão 429 com frequência e provedores distintos dão 403.
Sem o teste, a “melhor” escolha frequently era um modelo inutilizável.

**Critério de sucesso:** HTTP 200 com `choices` preenchidas. Modelos *reasoning*
podem devolver `content` vazio com `max_tokens` baixo — ainda assim responderam.

---

## ADR-09 — Hook no `hermes-gateway` + timer

**Decisão:** o Hermes recebe o modelo por `ExecStartPre` (a cada start/restart) e
por timer de 10 min.

**Motivo:** o hook garante que o gateway **nunca** suba com um modelo pago ou
obsoleto; o timer troca o modelo quando o atual entra em rate-limit.

**Detalhe:** `ExecStartPre=-…` (best-effort) — se a Sinaleira estiver fora, o
gateway sobe normalmente com o modelo configurado.

---

## ADR-10 — Segredo no config com `600`

**Decisão:** `~/.hermes/config.yaml` recebe `chmod 600` após cada escrita do sync,
porque passa a conter a `api_key` do provedor.

---

## ADR-11 — O `/best` geral vs. `/best?usable=openai`

**Decisão:** dois endpoints com públicos diferentes.

| Endpoint | Consumidor | Entrega |
|----------|------------|---------|
| `/best` | Agentes que falam com a **API do OpenCode** | `provider` + `model` do OpenCode (pode ser Copilot) |
| `/best?usable=openai` | Clientes **OpenAI-compatible** (Hermes, scripts) | `base_url` + `api_key` + `model` do provedor real |

---

## ADR-12 — O endpoint do Hermes é de **agente**, não de inferência rápida

**Decisão:** não usar `http://127.0.0.1:8642/v1/chat/completions` como `base_url`
de apps que só querem completions.

**Motivo:** esse endpoint é o gateway de agente (ferramentas, `model=hermes-agent`),
com latência e semântica de agente. Para esses casos, o ideal é um proxy
OpenAI-compatible leve (estilo LiteLLM) — **decisão pendente**.

---

## Limites conhecidos

| Limite | Impacto | Mitigação |
|--------|---------|-----------|
| Free tiers dão 429 | Modelo pode falhar intermitentemente | `check=1` + troca automática pelo timer + fallback local |
| OpenCode Go dá 403 (Cloudflare 1010) | Provider indisponível | Descartado pelo health-check |
| `/models` pode ficar levemente defasado | Cache de 10 min | `?refresh=1` / botão **🔄 Atualizar** |
| Copilot não é OpenAI-compatible | Não serve para `/best?usable=openai` | Usar `/best` geral |
| Etapa 2 pendente | `myClaude/specialized_agents` ainda chama Google AI direto | Redirecionar ao Hermes (decisão de proxy pendente) |

## Itens abertos

1. **Etapa 2** — redirecionar `myClaude/specialized_agents/config.py` do Google AI
   direto para o Hermes (com backup), mantendo o trading intocado.
2. **Proxy rápido** — decidir entre um proxy OpenAI-compatible leve no homelab ou
   aceitar o caminho lento do endpoint de agente.
3. **Rotação de chaves** — chaves do OpenRouter/opencode-go e senhas do servidor
   OpenCode apareceram em claro em diagnósticos; rotação recomendada.
4. **Intent antigo** — `intent-20261205-173730-522d4b` (cópia de credenciais para o
   container) segue `in_progress` e precisa ser encerrado com desfecho documentado.
