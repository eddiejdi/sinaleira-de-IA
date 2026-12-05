# 🚦 Sinaleira de IA

Aplicativo de system tray que mostra todos os modelos de IA disponíveis no OpenCode API, ordenados por estabilidade.

## ✨ Recursos

- **Ícone na system tray** (bandeja do sistema)
- **Janela GUI** com lista completa de modelos
- **Ordenação por estabilidade** (verde=alta, amarelo=média, vermelho=baixa)
- **Filtros por provedor** (NVIDIA, OpenAI, Google, xAI, OpenCode, etc.)
- **Indicação FREE/PAID** de cada modelo
- **Definir modelo padrão** no OpenCode
- **Copiar ID do modelo** para clipboard
- **Cross-platform**: Windows, Linux, macOS

## 📋 Modelos Suportados

| Grupo | Modelos | Melhor Estabilidade |
|-------|---------|---------------------|
| NVIDIA Direct | 15 | Nemotron 3 Ultra 550B (100/100) |
| OpenRouter (OpenAI) | 19 | GPT-6.2 Astra (85/100) |
| OpenCode Proxy | 10 | Nemotron 3.5 Super VL Free (55/100) |
| OpenRouter (Google) | 7 | Gemini Carbon (78/100) |
| OpenRouter (Free) | 6 | Nemotron 3 Ultra Free (40/100) |
| OpenRouter (NVIDIA) | 5 | Nemotron 3 Ultra 550B (75/100) |
| OpenRouter (XAI) | 2 | Grok 3 Latest (75/100) |
| OpenRouter (Other) | 11 | Solar Pro 4 (70/100) |
| GitHub Copilot | 1 | GPT-5.3 Codex (70/100) |
| OpenCode Go | 1 | GPT-6 Luna (75/100) |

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
- **Na janela**: filtro por grupo, duplo clique copia o ID, clique direito define o padrão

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