# Operação e troubleshooting

## Erro 402 (Payment Required)

**Sintoma:** um agente/provedor responde `402` — foitentado cobrança.

**Causa:** o agente escolheu um modelo **pago** por conta própria.

**Correção:** usar a Sinaleira como fonte da escolha.

```bash
MODEL=$(curl -s http://127.0.0.1:8766/best?format=text)
# ou, para cliente OpenAI-compatible:
curl -s "http://127.0.0.1:8766/best?usable=openai&scope=cloud&check=1"
```

Se o agente é o Hermes, o hook já faz isso automaticamente.

---

## Erro 429 (rate limit do free tier)

**Sintoma:** `{"error":{"message":"Provider returned error","code":429, ... "is temporarily rate-limited upstream"}}`.

**Causa:** free tiers compartilhados (ex.: Google AI Studio no OpenRouter) têm
cota por minuto — vários agentes no mesmo pool se atropelam.

**Correção:** usar `check=1`. O endpoint faz uma completion mínima em cada
candidato e **descarta os que retornam 429**, devolvendo o próximo que responde.

```bash
curl -s "http://127.0.0.1:8766/best?usable=openai&scope=cloud&check=1" \
  | python3 -m json.tool | head -40
```

O bloco `checks` mostra o histórico do teste:

```json
"checks": [
  { "full_id": "openrouter/google/gemma-4-26b-a4b-it:free", "ok": false, "detail": "HTTP 429: ..." },
  { "full_id": "openrouter/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "ok": true, "detail": "ok" }
]
```

**Plano B:** o `fallback_providers` do Hermes (`gemma3:1b` local) assume se o
modelo principal falhar.

---

## Erro 403 (Cloudflare 1010) no OpenCode Go

**Sintoma:** `HTTP 403: error code: 1010`.

**Causa:** bloqueio do Cloudflare para requisições sem navegador.

**Correção:** já é tratado — o health-check descarta o modelo e segue para o
próximo. Se quiser remover o provedor da curadoria, filtre por provedor.

---

## `APIConnectionError` no Hermes

**Sintoma:** o Hermes falha ao chamar o modelo com `APIConnectionError`.

**Causa histórica:** o `/best` tinha escolhido `llama3.1:8b` **local**. Com o
trading segurando a VRAM da 2060, a inferência local caía.

**Correção (já aplicada):**

- `HERMES_SCOPE=cloud` → o principal é sempre nuvem;
- fallback local fixado em `gemma3:1b` (leve, roda na 1050);
- **nunca** usar a 2060 para inferência de agente.

```bash
grep -A3 "^fallback_providers:" ~/.hermes/config.yaml
```

---

## Catálogo vazio na GUI / `/models` vazio

1. O OpenCode está rodando? `curl -s http://127.0.0.1:4099/api/model?types=chat`
2. A URL/senha estão corretas? Veja `/etc/sinaleira/sinaleira.env` (homelab) ou
   `~/.local/state/opencode/service.json` (desktop).
3. No OpenCode 2.x, confirme `types=chat` — sem ele a lista vem vazia.
4. Veja a fonte em uso: `curl -s http://127.0.0.1:8766/health` → `source` deve ser
   `online`. Se for `cache` ou `fallback`, o app está degradado de propósito.

```bash
# forçar reconsulta
curl -s "http://127.0.0.1:8766/best?refresh=1&format=text"
```

---

## Clipboard não copia no Linux

**Sintoma:** duplo clique na linha não copia o ID.

**Causa:** ausência de `xclip`/`xsel`/`wl-copy`.

**Correção:** o app sobe `sinaleira_clip.py` automaticamente (servidor Tkinter
que mantém o clipboard do X11). Se ainda falhar:

```bash
sudo apt install xclip      # ou xsel
```

Verifique o servidor de clipboard:

```bash
ps aux | grep sinaleira_clip
```

---

## O tray não sobe / menu não abre no Linux

**Causa clássica:** pystray e tkinter no mesmo processo (conflito de event loop
no X11/Cinnamon).

**Correção:** já separated — `sinaleira.py` (tray) e `sinaleira_gui.py` (janela)
são processos distintos. Se a GUI não abrir:

```bash
python3 sinaleira_gui.py   # roda em foreground e mostra o erro
```

Em ambientes sem desktop (SSH), use apenas `sinaleira_server.py` ou
`sinaleira_cli.py`.

---

## O timer do Hermes não troca o modelo

```bash
systemctl --user status hermes-model-sync.timer
journalctl --user -u hermes-model-sync.service -n 30 --no-pager
systemctl --user list-timers | grep hermes
```

Causas comuns:

- Sinaleira fora do ar → o sync loga erro e não muda nada (por desenho).
- O modelo escolhido está **igual** ao atual → “sem mudanca”, sem restart (idempotência).
- O script instalado está **desatualizado** → reinstale:

```bash
install -m 755 /opt/sinaleira-de-IA/deploy/hermes/hermes-model-sync.py ~/.local/bin/hermes-model-sync.py
```

---

## Comandos úteis de diagnóstico

```bash
# logs da Sinaleira (homelab)
journalctl -u sinaleira.service -f

# health do Hermes
systemctl --user is-active hermes-gateway.service

# modelo efetivo do Hermes
awk '/^model:/{f=1} f&&/^[a-z_]+:/&&!/^model:/{f=0} f&&/  (default|base_url):/' ~/.hermes/config.yaml

# permissões do config (deve ser 600)
ls -l ~/.hermes/config.yaml

# testar o endpoint cru
curl -s "http://127.0.0.1:8766/best?usable=openai&scope=cloud&check=1" | head -c 400
```

## Rollbacks rápidos

| Situação | Ação |
|----------|------|
| Hermes voltou a falhar | `cp ~/.hermes/config.yaml.bak-sinaleira-* ~/.hermes/config.yaml && systemctl --user restart hermes-gateway.service` |
| Hook trouxe problema | `rm ~/.config/systemd/user/hermes-gateway.service.d/sinaleira-sync.conf && systemctl --user daemon-reload && systemctl --user restart hermes-gateway.service` |
| Sinaleira no homelab | `sudo systemctl disable --now sinaleira.service` |

Ver também: [API HTTP](/pt/code/sinaleira-de-IA/api-http) e
[Integração com o Hermes](/pt/code/sinaleira-de-IA/integracao-hermes).
