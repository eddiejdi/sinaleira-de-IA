# 🚦 Sinaleira de IA

Aplicativo de **system tray** que mostra todos os modelos de IA disponíveis na API do
OpenCode, ordenados por estabilidade — e que expõe um **endpoint HTTP** para que
agentes e máquinas da rede sempre escolham um modelo **FREE** (ou cloud gratuito),
eliminando o erro **402** de provedores pagos.

- **Repositório**: https://github.com/eddiejdi/sinaleira-de-IA
- **Licença**: MIT
- **Plataformas**: Windows, Linux, macOS
- **Wiki**: esta página (publicada via Wiki.js, prefixo `code/sinaleira-de-IA`)

---

## Por que existe

Agentes que escolhem modelo sozinhos acabam chamando provedores **pagos** e tomam
`402 Payment Required`. A Sinaleira centraliza a decisão:

1. **Consulta online** a API do OpenCode (`GET /api/model`) — nada de lista fixa.
2. **Calcula estabilidade** (confiabilidade do provedor, tier free/pago, status,
   lançamento, suporte a tools, contexto).
3. **Expõe `/best`** — o modelo FREE mais estável do momento.
4. **Filtra por generalidade** — ignora fine-tunes de nicho (persona, trading, trailer3d,
   sentiment, laya, vision…).

O **Hermes** (homelab) consome esse endpoint por hook, então o agente nunca gasta
dinheiro com nuvem por acidente — e nunca disputa GPU com o trading.

---

## Estado atual (2026-12-07)

| Host | Componente | Estado |
|------|-----------|--------|
| Desktop | Tray + GUI + HTTP (`127.0.0.1:8765`) | ✅ versão `920e160` |
| Homelab | `sinaleira.service` (`0.0.0.0:8766`) | ✅ versão `920e160` |
| Homelab | `opencode-serve.service` (OpenCode 2.4.4, `127.0.0.1:4099`) | ✅ ativo |
| Homelab | Hook `hermes-gateway` → `/best` (scope=cloud) | ✅ ativo + timer 10 min |
| Homelab | Fallback local do Hermes (`gemma3:1b`, GPU 1050) | ✅ preservado |
| Desktop | Plugin `sinaleira-best` (modelo padrão do OpenCode via `/best`) | ✅ ativo + comando `/best` |
| Desktop | Autostart da bandeja (`systemd --user`) | ✅ `sinaleira.service` enabled |
| Homelab | GPU 2060 (trading) | 🔒 nunca utilizada pela Sinaleira |

Catálogo atual: **~460 modelos** (OpenRouter, OpenCode, GitHub Copilot, NVIDIA,
Google, xAI, Ollama, OpenCode Go…).

---

## Início rápido

```bash
git clone https://github.com/eddiejdi/sinaleira-de-IA.git
cd sinaleira-de-IA
pip install -r requirements.txt

python3 sinaleira.py          # tray + GUI + endpoint HTTP local
python3 sinaleira_cli.py      # lista no terminal
```

Consultar o melhor modelo FREE agora:

```bash
curl -s http://127.0.0.1:8765/best?format=text
```

---

## Índice desta wiki

| Página | Conteúdo |
|--------|----------|
| [Arquitetura](/pt/code/sinaleira-de-IA/arquitetura) | Componentes, módulos, fluxo de dados, topologia |
| [Instalação](/pt/code/sinaleira-de-IA/instalacao) | Requisitos e passo a passo Windows / Linux / macOS |
| [Uso](/pt/code/sinaleira-de-IA/uso) | Tray, GUI, CLI, interações, clipboard |
| [API HTTP](/pt/code/sinaleira-de-IA/api-http) | Referência completa dos endpoints (`/best`, `/models`, `/health`) |
| [Catálogo e estabilidade](/pt/code/sinaleira-de-IA/catalogo-e-estabilidade) | Origem online, cache, score, curadoria de generalistas |
| [Integração com o Hermes](/pt/code/sinaleira-de-IA/integracao-hermes) | Hook, timer, scopes, GPU, fallback, rollback |
| [Integração com o OpenCode](/pt/code/sinaleira-de-IA/integracao-opencode) | Plugin que usa o `/best` como modelo padrão do OpenCode |
| [Proxy OpenAI-compatible](/pt/code/sinaleira-de-IA/integracao-proxy) | Proxy leve (porta 8767) para agentes que só querem completion |
| [Rotação de chaves](/pt/code/sinaleira-de-IA/rotacao-de-chaves) | Trocar a chave do OpenRouter em todos os consumidores, sem expor o segredo |
| [Deploy no homelab](/pt/code/sinaleira-de-IA/deploy-homelab) | systemd, arquivos, portas, atualização |
| [Operação e troubleshooting](/pt/code/sinaleira-de-IA/operacao-e-troubleshooting) | 402, 429, 403, logs, rollback |
| [Desenvolvimento](/pt/code/sinaleira-de-IA/desenvolvimento) | Mapa do código, ambiente, fluxo de trabalho |
| [Decisões e limites](/pt/code/sinaleira-de-IA/decisoes-e-limites) | ADRs: Copilot, GPU 2060, trading, escopo |
| [Changelog](/pt/code/sinaleira-de-IA/changelog) | Histórico de commits |

---

## Comandos mais usados

```bash
# endpoint HTTP (8765 local, 8766 no homelab)
python3 sinaleira_server.py

# melhor FREE (só o ID)
curl "http://127.0.0.1:8766/best?format=text"

# melhor FREE consumível por cliente OpenAI-compatible, com health-check real
curl "http://127.0.0.1:8766/best?usable=openai&scope=cloud&check=1&tries=10"

# OpenCode: instalar o plugin que usa o /best como modelo padrão
bash deploy/opencode/install_opencode_plugin.sh

# todos os modelos / só os FREE / formato texto
curl "http://127.0.0.1:8766/models?free=1&limit=20&format=text"
```
