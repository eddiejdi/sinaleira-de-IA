# 🚦 Sinaleira de IA

Aplicativo de system tray que mostra todos os modelos de IA disponíveis no OpenCode API, ordenados por estabilidade.

> 📖 **Documentação completa (wiki):** https://wiki.rpa4all.com/pt/code/sinaleira-de-IA
> — arquitetura, API HTTP, integração com o Hermes, deploy no homelab, troubleshooting e decisões.
> A fonte das páginas fica em [`docs/wiki/`](docs/wiki/).

## ✨ Recursos

- **Ícone na system tray** (bandeja do sistema)
- **Janela GUI** com lista completa de modelos
- **Lista consultada ONLINE** na API do OpenCode (`GET /api/model`)
- **Modelos em uso agora destacados em azul** (sessões com status `running`, atualizado a cada 10s)
- **Ordenação por estabilidade** (verde=alta, amarelo=média, vermelho=baixa)
- **Filtros por provedor** (NVIDIA, OpenAI, Google, xAI, OpenCode, etc.)
- **Indicação FREE/PAID** de cada modelo
- **Definir modelo padrão** no OpenCode
- **Copiar ID do modelo** para clipboard
- **Endpoint HTTP** (`/best`, `/models`, `/health`) para o homelab/agentes sempre usarem o modelo FREE mais estável (corrige erro 402)
- **Cross-platform**: Windows, Linux, macOS

## 📡 Fonte dos dados (online)

A lista **não é mais fixa**: a cada consulta o app chama o servidor local do
OpenCode (`GET /api/model`) e monta a tabela com tudo o que está disponível
na sua instalação (hoje ~460 modelos, incluindo NVIDIA, Google, GitHub Copilot,
OpenRouter, OpenCode Go, xAI, Ollama, Vast.ai etc.).

- **Cache em disco**: 10 minutos. O botão **🔄 Atualizar** da janela força uma
  nova consulta; o item “Copiar Mais Disponível” da bandeja também consulta na hora.
- **Sem servidor?** Se o OpenCode estiver parado, o app usa o último cache salvo
  e, na primeira execução sem cache, uma lista embutida de emergência.
- **Filtros** são gerados dinamicamente a partir dos provedores encontrados.
- A **estabilidade** é calculada por um score heurístico: confiabilidade do
  provedor, tier free/pago, status (active/beta), tempo de lançamento, suporte a
  *tools* e tamanho de contexto. Modelos FREE com maior score aparecem primeiro
  no “Copiar Mais Disponível”.

### Onde o app encontra o servidor

O app lê URL e senha do servidor em `service.json`:

1. `OPENCODE_SERVICE_FILE` (variável de ambiente, caminho opcional)
2. `~/.local/state/opencode/service.json`
3. `~/.config/opencode/service.json`
4. `%LOCALAPPDATA%\opencode\service.json` / `%APPDATA%\opencode\service.json` (Windows)

Também é possível definir manualmente:

```bash
export OPENCODE_SERVICE_URL=http://127.0.0.1:49374
export OPENCODE_SERVICE_PASSWORD=sua-senha
# opcional: OPENCODE_SERVICE_USER=opencode
```

## 🚀 Instalação

### Requisitos
- Python 3.8+
- pystray
- Pillow

### Windows
```powershell
# Clonar o repositório
git clone https://github.com/eddiejdi/sinaleira-de-IA.git
cd sinaleira-de-IA

# Criar venv (opcional)
python -m venv venv
.\venv\Scripts\activate

# Instalar dependências
pip install -r requirements.txt

# Executar GUI
python sinaleira.py

# Executar CLI
python sinaleira_cli.py
```

### Linux / macOS
```bash
# Clonar o repositório
git clone https://github.com/eddiejdi/sinaleira-de-IA.git
cd sinaleira-de-IA

# Criar venv (opcional)
python3 -m venv venv
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt

# Executar GUI
python3 sinaleira.py

# Executar CLI
python3 sinaleira_cli.py
```

## 📖 Uso

### GUI (System Tray)
```bash
python3 sinaleira.py
```
- Ícone **"S"** verde aparece na bandeja (system tray)
- **Clique esquerdo** → abre a janela com os modelos (roda em processo separado)
- **Clique direito** → menu:
  - 🤖 Mostrar Sinaleira de IA
  - 📋 Copiar Mais Disponível
  - ❌ Fechar
- **Na janela**: filtro por grupo, duplo clique copia o ID, clique direito define o padrão, **🔄 Atualizar** reconsulta a API
- **Linhas azuis com “▶ AGORA”** indicam modelos sendo usados neste momento por alguma sessão do OpenCode; a coluna “Em Uso” é atualizada automaticamente a cada 10 segundos (`/api/session/active` + modelo de cada sessão)

> **Arquitetura:** o ícone (`sinaleira.py`) e a janela (`sinaleira_gui.py`) rodam em
> **processos separados**. Isso evita o conflito de dois Tkinter no mesmo processo,
> que fazia o menu do ícone não abrir no X11/Cinnamon.

> **Clipboard sem xclip/xsel:** se `xclip`/`xsel`/`wl-copy` não estiverem instalados,
> um pequeno servidor tkinter (`sinaleira_clip.py`) mantém o clipboard do X11
> sincronizado automaticamente.

### CLI
```bash
# Todos os modelos
python3 sinaleira_cli.py

# Filtrar por grupo
python3 sinaleira_cli.py filter "NVIDIA Direct"
python3 sinaleira_cli.py filter "OpenRouter (OpenAI)"

# Listar grupos disponíveis
python3 sinaleira_cli.py groups

# Definir modelo padrão
python3 sinaleira_cli.py set nvidia nvidia/nemotron-3-ultra-550b-a55b

# Subir o endpoint HTTP (para o homelab/agentes consultarem)
python3 sinaleira_cli.py serve
```

## 🌐 Endpoint HTTP (homelab / agentes)

Para outras máquinas descobrirem sempre o modelo **FREE mais estável** (evitando
erro **402** de provedores pagos), o app expõe um servidor HTTP:

```bash
python3 sinaleira_server.py          # ou: python3 sinaleira_cli.py serve
```

Rotas:

| Rota | Descrição |
|------|-----------|
| `GET /health` | status do serviço (sem token) |
| `GET /best` | modelo FREE mais estável (JSON, inclui `opencode.provider`/`model`) |
| `GET /best?format=text` | só o ID `provider/model` |
| `GET /best?provider=<id>` | melhor FREE de um provedor específico |
| `GET /models` | todos os modelos (`?free=1&limit=N&format=text`) |

Configuração por ambiente:

```bash
SINALEIRA_HOST=0.0.0.0        # interface (default 0.0.0.0)
SINALEIRA_PORT=8766          # porta (default 8765)
SINALEIRA_REFRESH=300        # segundos entre atualizações automáticas
SINALEIRA_TOKEN=...          # opcional: exige Authorization: Bearer <token>
# origem dos modelos (quando o service.json não é detectado):
OPENCODE_SERVICE_URL=http://127.0.0.1:18080
OPENCODE_SERVICE_USER=opencode
OPENCODE_SERVICE_PASSWORD=...
```

### Instalar no homelab (systemd)

```bash
sudo bash deploy/install_homelab.sh
# detecta a senha do OpenCode (service.json ou container docker "opencode"),
# gera /etc/sinaleira/sinaleira.env e sobe o serviço sinaleira.service
```

Uso pelos agentes (sempre free, corrige 402):

```bash
MODEL=$(curl -s http://HOMELAB:8766/best?format=text)
# -> opencode/big-pickle   (ex.: o FREE mais estável disponível no momento)
```

## 🎯 Recomendações

1. **NVIDIA Direct** (provider: nvidia) - API oficial, FREE, melhor uptime
2. **Nemotron 3 Ultra 550B** - Melhor qualidade (550B params)
3. **Nemotron 3.5 Lightning** - Melhor equilíbrio velocidade/qualidade (30B MoE)
4. **OpenAI GPT-6.2** via OpenRouter - Pago, alta qualidade
5. **Evitar** OpenRouter :free tiers - rate limits agressivos

## 🔧 Configuração

O app salva o modelo padrão no config do OpenCode:
- **Windows**: `%APPDATA%\opencode\config.json`
- **Linux**: `~/.config/opencode/config.json`
- **macOS**: `~/Library/Application Support/opencode/config.json`

## 📝 Licença

MIT