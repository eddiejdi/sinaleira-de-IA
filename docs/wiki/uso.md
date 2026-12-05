# Uso

## Bandeja do sistema (tray)

`python3 sinaleira.py` sobe o ícone **“S”** verde na bandeja.

| Ação | Resultado |
|------|-----------|
| **Clique esquerdo** | Abre a janela com o catálogo (processo separado) |
| **Clique direito** | Menu: 🤖 Mostrar · 📋 Copiar Mais Disponível · ❌ Fechar |
| **Copiar Mais Disponível** | Consulta a API na hora e copia o ID do FREE mais estável |

O item do menu **Fechar** encerra o tray e o servidor HTTP local.

> Ao subir, o tray **também inicia o endpoint HTTP** em `127.0.0.1:8765`
> (`/best`, `/models`, `/health`) — não é preciso subir `sinaleira_cli.py serve`
> separadamente.

## Janela (GUI)

- **Filtro por grupo** (NVIDIA, OpenRouter, Copilot, Ollama…) — gerado
  dinamicamente a partir dos provedores encontrados no catálogo.
- **Ordenação por estabilidade**: verde = alta, amarelo = média, vermelho = baixa.
- **Coluna FREE/PAID** por modelo.
- **Coluna “Em Uso”**: linhas azuis com **▶ AGORA** indicam modelos em uso por
  alguma sessão do OpenCode; atualiza a cada **10 s**.
- **Duplo clique** na linha → copia o ID do modelo.
- **Clique direito** na linha → define o modelo como **padrão** no OpenCode.
- **🔄 Atualizar** → força nova consulta online (ignora o cache de 10 min).

### Coluna “Em Uso” em detalhe

O app consulta `GET /api/session/active` e, para cada sessão com status
`running`, resolve o modelo usado via `GET /api/session/<id>`. Modelos com
sessão ativa aparecem destacados — é a forma rápida de ver o que o próprio
OpenCode está usando agora.

## CLI

```bash
python3 sinaleira_cli.py                              # todos os modelos
python3 sinaleira_cli.py best                         # FREE mais estável
python3 sinaleira_cli.py groups                       # grupos/provedores
python3 sinaleira_cli.py filter "NVIDIA Direct"       # filtra por grupo
python3 sinaleira_cli.py filter "OpenRouter (OpenAI)"
python3 sinaleira_cli.py set nvidia nvidia/nemotron-3-ultra-550b-a55b
python3 sinaleira_cli.py serve                        # sobe o endpoint HTTP
```

## Copiar para o clipboard

Ordem de tentativa no Linux:

1. `xclip` → 2. `xsel` → 3. `wl-copy` (Wayland) → 4. `tkinter` nativo.

Se nenhum estiver instalado, o app sobe `sinaleira_clip.py`, um pequeno servidor
Tkinter que mantém o clipboard do X11 sincronizado (necessário em ambientes
sem `xclip`). O servidor é encerrado ao fechar o app.

## Definir o modelo padrão

O app grava o modelo escolhido no `config.json` do OpenCode:

| Sistema | Caminho |
|---------|---------|
| Windows | `%APPDATA%\opencode\config.json` |
| Linux | `~/.config/opencode/config.json` |
| macOS | `~/Library/Application Support/opencode/config.json` |

## Usar a Sinaleira a partir de outros sistemas

```bash
# melhor FREE geral (para agentes que falam com a API do OpenCode)
MODEL=$(curl -s http://192.168.15.2:8766/best?format=text)

# melhor FREE cloud consumível por qualquer cliente OpenAI-compatible
curl -s "http://192.168.15.2:8766/best?usable=openai&scope=cloud&check=1"
```

Detalhes em [API HTTP](/pt/code/sinaleira-de-IA/api-http).
