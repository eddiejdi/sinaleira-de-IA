# Integração com o OpenCode

Plugin que torna a **Sinaleira a fonte da escolha de modelo do próprio OpenCode**:
o modelo padrão do OpenCode passa a ser o que o `/best` devolve — sempre **FREE** e
verificado por inferência real.

## Instalação

```bash
bash deploy/opencode/install_opencode_plugin.sh
```

O instalador:

1. copia o plugin para `~/.config/opencode/plugins/sinaleira-best.ts`;
2. registra o plugin em `~/.config/opencode/opencode.jsonc` (chave V2 `plugins`);
3. faz backup da config antes de alterar.

> O OpenCode recarrega plugins ao salvar os arquivos. Se a sessão atual não pegar a
> mudança, use `/reload`.

## O que o plugin faz

| Passo | Ação |
|-------|------|
| 1 | Aplica a seleção guardada em `ctx.storage` — **sem rede**, o OpenCode abre já com o modelo certo |
| 2 | Em background, consulta `GET /best?usable=openai&scope=cloud&check=1&tries=10` |
| 3 | Aplica como **modelo padrão** do OpenCode (`ctx.model.transform` → `editor.default.set`) |
| 4 | Renova sozinho a cada **10 min** |
| 5 | Comando **`/best`** consulta na hora e aplica na **sessão atual** (`ctx.session.switchModel`) |

Endpoint consultado:

```
http://127.0.0.1:8765/best?usable=openai&scope=cloud&check=1&tries=10
```

- `scope=cloud` → só nuvem (a GPU local fica reservada para fallback leve);
- `check=1` → health-check: modelos que dão **429** (free tier saturado) ou **403**
  são descartados;
- `tries=10` → testa até 10 candidatos até achar um que responde.

## Regras de segurança

- **Nunca** modelo pago: o endpoint só devolve provedores com **chave real**.
- **Nunca** roteador dinâmico (`openrouter/auto`, `openrouter/free`) — podem cair
  em modelo pago apesar do rótulo.
- **Nunca** troca de modelo sem necessidade: se a seleção guardada tem score igual ou
  melhor, ela é mantida (evita *flapping* entre modelos equivalentes).
- Modelo fora do catálogo do OpenCode → ignorado, com aviso no log.

## Comandos e arquivos

```bash
# ver a seleção atual
cat ~/.local/state/sinaleira-de-IA/selection.json

# acompanhar as trocas
tail -f ~/.local/state/sinaleira-de-IA/opencode-selection.log
```

No OpenCode:

```
/best
```

consulta a Sinaleira na hora e troca o modelo da sessão atual.

Exemplo de log:

```
[sinaleira-best] modelo padrao -> openrouter/particle-ai/particle-1:free (score 66, FREE (OpenRouter)) | default: openrouter/particle-ai/particle-1:free
[sinaleira-best] sessao ses_db0d0efe8ffe3vfxMy6GGdRI9t -> openrouter/particle-ai/particle-1:free
```

## Configuração do OpenCode

Com o plugin ativo, o `model` do `opencode.jsonc` passa a ser só o **fallback** para o
caso o plugin não carregue — e deve ser um modelo **leve**:

```jsonc
{
  // o plugin "sinaleira-best" sobrescreve dinamicamente com o /best
  "model": "ollama/gemma3:1b",
  "small_model": "ollama/gemma3:1b"
}
```

> O `llama3.1:8b` local não deve ser o padrão: modelo pesado na GPU 1050 disputa
> memória com o trading e já causou `APIConnectionError`.

## Variáveis

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `SINALEIRA_URL` | `http://127.0.0.1:8765` | Endereço da Sinaleira |

## Ver também

- [API HTTP](/pt/code/sinaleira-de-IA/api-http) — o contrato do `/best`
- [Integração com o Hermes](/pt/code/sinaleira-de-IA/integracao-hermes) — o mesmo `/best` no homelab
- [Decisões e limites](/pt/code/sinaleira-de-IA/decisoes-e-limites) — ADRs de segurança (nunca pago, nunca roteador)
