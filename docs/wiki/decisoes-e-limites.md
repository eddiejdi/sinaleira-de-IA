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

**Decisão:** modelos tipo `openrouter/auto` **e `openrouter/free`** não entram como
candidatos.

**Motivo:** apesar do rótulo `:free`, o roteador pode cair em um modelo **pago**
(observado: `openai/gpt-6-luna`). Isso quebraria a garantia “sempre free”.

**Detalhe:** `openrouter/free` chegou a ser aceito pelo health-check (responde HTTP
200) — é um alias dinâmico, não um modelo. O filtro olha o último segmento do ID:
`auto`, `free` e `router` são rejeitados; modelos reais com sufixo `:free`
(ex.: `liquid/lfm-3-1.7b:free`) continuam válidos.

---

## ADR-08 — Health-check de inferência (`check=1`)

**Decisão:** o `/best?usable=openai&check=1` faz uma completion mínima em até **8**
candidatos (parâmetro `?tries=N`, de 1 a 20) e devolve o primeiro que responde de verdade.

**Motivo:** free tiers dão 429 com frequência e provedores distintos dão 403.
Sem o teste, a “melhor” escolha frequently era um modelo inutilizável. Com 5
tentativas, blocos de 429/403 deixavam o endpoint **sem modelo nenhum** — por isso
o padrão subiu para 8.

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
com latência e semântica de agente.

**Resolvido em 2026-12-07:** existe agora o **Sinaleira Proxy**
(`127.0.0.1:8767`), um proxy OpenAI-compatible leve (só stdlib) que escolhe o
modelo pelo mesmo `/best` do Hermes e fala com o provedor real. Quem só quer
completion aponta para o proxy; quem quer agente continua no Hermes. Detalhes em
[Proxy OpenAI-compatible](/pt/code/sinaleira-de-IA/integracao-proxy).

---

## ADR-13 — O OpenCode também escolhe pelo `/best`

**Decisão:** um plugin (`sinaleira-best`) torna a Sinaleira a fonte da escolha de
modelo do próprio OpenCode: o `/best?usable=openai&scope=cloud&check=1&tries=10`
vira o **modelo padrão** do OpenCode (`ctx.model.transform` → `editor.default.set`).

**Motivo:** sem isso, o OpenCode continuaria com o modelo fixo na config — e esse
modelo podia ser local pesado (GPU 1050 disputando memória com o trading) ou
provedor pago (erro 402).

**Consequências:**

- cache em `ctx.storage` + arquivo `~/.local/state/sinaleira-de-IA/selection.json`
  → o OpenCode abre já com o modelo certo, sem esperar a rede;
- renovação automática a cada 10 min e comando `/best` sob demanda;
- *anti-flapping*: se a seleção guardada tem score igual ou melhor, ela é mantida;
- o `model` do `opencode.jsonc` fica só como **fallback leve**
  (`ollama/gemma3:1b`) para o caso de o plugin não carregar;
- modelo que não existe no catálogo do OpenCode é ignorado (com aviso no log).

---

## ADR-14 — A chave da OpenAI-compatible vem do `/best`, nunca do catálogo cru

**Decisão:** o plugin usa `/best?usable=openai` (que entrega `base_url` + `api_key` +
`model` do provedor real) em vez de ler o catálogo do OpenCode diretamente.

**Motivo:** o catálogo do OpenCode conhece o modelo, mas não garante que o
provedor esteja **usable** (chave válida, tier free, sem Cloudflare bloqueando).
O `/best` já filtra por credencial e faz o health-check de inferência.

---

## Limites conhecidos

| Limite | Impacto | Mitigação |
|--------|---------|-----------|
| Free tiers dão 429 | Modelo pode falhar intermitentemente | `check=1` (8 candidatos) + troca automática pelo timer + fallback local |
| OpenCode Go dá 403 (Cloudflare 1010) | Provider indisponível | Descartado pelo health-check |
| `/models` pode ficar levemente defasado | Cache de 10 min | `?refresh=1` / botão **🔄 Atualizar** |
| Copilot não é OpenAI-compatible | Não serve para `/best?usable=openai` | Usar `/best` geral |
| Etapa 2 pendente | `myClaude/specialized_agents` ainda chama Google AI direto | Redirecionar ao Hermes (decisão de proxy pendente) |
| Wiki.js lento | `publish_wiki.py` retorna 503 “timed out” mesmo com a página gravada | Validar pela URL pública antes de reenviar; retry |
| Rotação de chave precisa do dashboard | A API de management do OpenRouter só aceita *provisioning key* (401 com a chave normal) | Criar a chave nova no dashboard e rodar `deploy/rotate/rotate_openrouter_key.sh --key …` |
| Plugin exige `/best` no ar | Sem a Sinaleira, o OpenCode fica no modelo de fallback | `ollama/gemma3:1b` (leve) + autostart da bandeja |

## Itens abertos

1. ~~**Etapa 2**~~ — **resolvida em 2026-12-07**: `myClaude/specialized_agents`
   aponta para o Sinaleira Proxy (nuvem FREE, sem chave em disco); a chamada
   direta ao Google AI saiu do caminho; o trading ficou intocado.
   Ver [Proxy OpenAI-compatible](/pt/code/sinaleira-de-IA/integracao-proxy).
2. ~~**Proxy rápido**~~ — **resolvido**: o Sinaleira Proxy (`127.0.0.1:8767`)
   atende OpenAI-compatible e também o drop-in da API do Ollama.
3. **Rotação de chaves** — **parcialmente resolvida em 2026-12-07**: a chave do
   OpenRouter foi trocada (dashboard → “sinaleira-de-IA”, limite de $50, sem
   expiração) e propagada para desktop, container do homelab, auth do usuário do
   homelab, Hermes e o drop-in dos agentes; a chave antiga do dashboard
   (“Default key”) foi **revogada** e os backups que ainda a guardavam foram
   sanitizados. **Pendente**: duas chaves antigas (sha256 `519155…` e `1d8335…`)
   pertencem a **outra conta OpenRouter** (créditos $40) e precisam ser revogadas
   nessa conta; a senha do servidor OpenCode também aparece em claro em
   `systemctl cat`. Procedimento em
   [Rotação de chaves](/pt/code/sinaleira-de-IA/rotacao-de-chaves).
4. **Intent antigo** — `intent-20261205-173730-522d4b` (cópia de credenciais para o
   container) segue `in_progress` e precisa ser encerrado com desfecho documentado.
