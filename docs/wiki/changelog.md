# Changelog

Histórico de commits do repositório `eddiejdi/sinaleira-de-IA`.

| Commit | Data | Descrição |
|--------|------|-----------|
| `e19a228` | 2026-12-07 | Wiki: página **Rotação de chaves** (onde a chave vive, script, checklist) |
| `becd78d` | 2026-12-07 | Correção da rotação: chave pelo stdin sem heredoc (o heredoc zerava a chave do desktop) + passo para o `auth.json` do homelab |
| `becd78d` | 2026-12-07 | Correção da rotação: a chave passa pelo stdin sem heredoc (o heredoc zerava a chave do desktop) + novo passo para o `auth.json` do homelab |
| `c655b08` | 2026-12-07 | Script de rotação da chave do OpenRouter (`--audit` mostra hash, nunca a chave) + página da wiki |
| `c47e24f` | 2026-12-07 | **Sinaleira Proxy**: proxy OpenAI-compatible leve (porta 8767) movido pelo `/best`, com drop-in da API do Ollama (`/api/chat`, `/api/tags`) — resolve o ADR-12 |
| `920e160` | 2026-12-07 | Plugin do OpenCode: o `/best` vira o **modelo padrão** do OpenCode (`ctx.model.transform`), com cache, renovação a cada 10 min e comando `/best` |
| `786d0b7` | 2026-12-07 | Exclui também o roteador `openrouter/free` (alias dinâmico, aceito pelo health-check, podia cair em modelo pago) |
| `e572cad` | 2026-12-07 | `?tries=N` no health-check (padrão **8** candidatos): com 5, blocos de 429/403 deixavam o `/best` sem modelo utilizável |
| `b5b99a2` | 2026-12-06 | `pystray>=0.19.0` (a série 1.0.0 não existe no PyPI — instalação limpa falhava) |
| `9ff7e40` | 2026-12-06 | Ícone oficial do app (PNG/SVG) + instalador do launcher (menu e área de trabalho) |
| `6691d28` | 2026-12-06 | `.desktop` com `Categories` única — evita app duplicado no menu do Cinnamon |
| `217cb61` | 2026-12-06 | Wiki: launcher de Linux (menu, área de trabalho, ícones, instalador) |
| `066feed` | 2026-12-06 | Autostart da bandeja via `systemd --user` (`sinaleira.service`) |
| `af38673` | 2026-12-06 | Wiki: documenta o autostart da bandeja |
| `ef64730` | 2026-12-05 | README com link para a wiki completa |
| `20849f6` | 2026-12-05 | Wiki: documentação completa (12 páginas) |
| `0991846` | 2026-12-05 | Health-check: OK = HTTP 200 + `choices` (reasoning volta `content` vazio); exclui roteadores `auto` (podem cair em modelo pago) |
| `c167ead` | 2026-12-05 | `check=1` no `/best?usable=openai`: teste de inferência real, pula 429/erros e cai para o próximo candidato |
| `3958562` | 2026-12-05 | `chmod 600` no `config.yaml` do Hermes após escrever a `api_key` do provedor |
| `202582e` | 2026-12-05 | Hook `ExecStartPre` no `hermes-gateway` → modelo vem do `/best` localhost (`scope=cloud`) |
| `dac306a` | 2026-12-05 | `scope=cloud\|local\|any` no `/best?usable=openai`; sync do Hermes passa a `scope=cloud` (não disputa GPU local) |
| `93e8765` | 2026-12-05 | Timeout de 90 s no restart do sync; `TimeoutExpired` tratado como sucesso (startup lento do Hermes) |
| `b4399f9` | 2026-12-05 | `hermes-model-sync`: aponta o Hermes para `/best?usable=openai` (script + timer de user unit) |
| `bac3507` | 2026-12-05 | Curadoria generalista no `/best?usable=openai` |
| `0e9a746` | 2026-12-05 | `/best?usable=openai` devolve `base_url` + `api_key` + `model` para clientes OpenAI-compatible |
| `23c85a0` | 2026-12-05 | Envia `types=chat` em `/api/model` (OpenCode 2.x devolvia vazio sem isso) |
| `11e9f60` | 2026-12-05 | Endpoint HTTP (`/best`, `/models`, `/health`) + deploy no homelab via systemd |
| `84bbe45` | 2026-12-05 | GUI: ajusta largura da janela/colunas para exibir a coluna “Em Uso” |
| `3323046` | 2026-12-05 | GUI: destaca em azul os modelos em uso agora |
| `60d228f` | 2026-12-05 | Consulta **online** dos modelos na API do OpenCode (substitui hardcode) |
| `a7a26e0` | 2026-12-05 | Adiciona os modelos do GitHub Copilot; CLI passa a usar `sinaleira_data` (fonte única) |
| `46c1bc8` | 2026-12-05 | Separa tray (pystray) da GUI (tkinter) em processos distintos |
| `348daa5` | 2026-12-05 | Menu do ícone com “Copiar Mais Disponível” e “Fechar”; comando `best` na CLI |
| `92bf698` | 2026-12-05 | Duplo clique copia o ID do modelo; clique direito define o padrão |
| `984d6a2` | 2026-12-05 | Licença MIT |
| `4b6c8b7` | 2026-12-05 | Versão inicial: tray + GUI + CLI |

## Marcos

- **v0.1 — bandeja**: ícone, janela, lista fixa, cópia e modelo padrão.
- **v0.2 — catálogo online**: consulta à API do OpenCode, cache, fallback embutido,
  coluna “Em Uso”, filtro por provedor.
- **v0.3 — serviço HTTP**: `/best`, `/models`, `/health`, deploy systemd no homelab.
- **v0.4 — integração Hermes**: `/best?usable=openai` (com chave real), scopes,
  health-check de inferência, hook `ExecStartPre` + timer, fallback local na 1050.
- **v0.5 — documentação**: esta wiki (fonte em `docs/wiki/`, publicada via Wiki.js).
