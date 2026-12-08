# Rotação de chaves

Procedimento para trocar a chave do OpenRouter em todos os consumidores da
Sinaleira **sem expor o segredo** e **sem deixar nenhum consumidor para trás**.

## Onde a chave vive

| Local | Caminho | Quem usa |
|-------|---------|----------|
| Desktop | `~/.local/share/opencode/auth.json` → `openrouter.key` | OpenCode local + Sinaleira (`8765`) |
| Homelab (container) | `/opt/opencode/data/auth.json` → `openrouter.key` | OpenCode do container (`/opt/opencode/data` é mount em `~/.local/share/opencode`) |
| Homelab (usuário) | `~/.local/share/opencode/auth.json` → `openrouter.key` | **é este arquivo que a Sinaleira do homelab lê** (`/best`) |
| Homelab (Hermes) | `~/.hermes/config.yaml` → `model.api_key` | escrito pelo `hermes-model-sync` a partir do `/best` |
| Homelab (agentes) | `/etc/systemd/system/specialized-agents-api.service.d/openrouter-key.conf` | removido na Etapa 2 (a nuvem passa pelo proxy, sem chave no disco) |

> Cada consumidor lê de um arquivo diferente — a rotação precisa tocar **todos**,
> senão algum continua com a chave antiga (ou fica sem chave).

## Script

```bash
# 1) auditoria: mostra hash (sha256/12), nunca a chave
bash deploy/rotate/rotate_openrouter_key.sh --audit

# 2) aplica a chave nova em todos os lugares
bash deploy/rotate/rotate_openrouter_key.sh --key sk-or-v1-...
# (ou: NEW_KEY='sk-or-v1-...' bash deploy/rotate/rotate_openrouter_key.sh)
```

O script:

1. faz **backup** de cada `auth.json` (`.bak-rot-<timestamp>`);
2. escreve a chave **pelo stdin** (nunca em `argv`, nunca em `ps`);
3. reinicia o container `opencode` e os serviços `sinaleira`/`sinaleira-proxy`;
4. roda o `hermes-model-sync` (reescreve `model.api_key` a partir do `/best`);
5. valida o `/best` nos dois hosts e mostra o **sha256** da chave em uso.

> Se o `hermes-model-sync` responder *“sem mudanca (modelo=…)”*, a chave antiga
> continua no `config.yaml`: rode o sync de novo depois que o `/best` mudar de
> modelo, ou force a reescrita.

## Checklist de segurança

- [ ] Chave nova criada no dashboard (OpenRouter → Settings → Keys), com **limite
      de crédito** (proteção contra 402 acidental) e sem expiração.
- [ ] Chave nova gravada em **todos** os consumidores (passo 2 do script).
- [ ] `/best` validado nos dois hosts com `check=1` (inferência real).
- [ ] Chave antiga **revogada** no dashboard.
- [ ] Backups antigos sanitizados (a chave velha trocada pela nova dentro dos
      `.bak-*`), ou apagados.
- [ ] `grep` final por `sk-or-v1-` nos arquivos de configuração: nada além da
      chave nova.

## Como a chave chega do dashboard até a máquina

O dashboard só mostra a chave uma vez. Duas rotas sem passar pelo transcript:

1. **React props**: a chave fica no estado do componente do diálogo “Your new key”
   e pode ser lida por `evaluate` no navegador;
2. **download**: gerar um `Blob` com a chave e um `<a download>`, depois
   `browser.files.get` entrega o arquivo no servidor — copie com `install -m 600`.

Depois: `install -m 600 <arquivo> ~/.local/state/sinaleira-de-IA/.new_openrouter_key`
e use `NEW_KEY="$(cat …)"` no script. **Apague o arquivo temporário ao final**
(`shred -u`).

## Ver também

- [Proxy OpenAI-compatible](/pt/code/sinaleira-de-IA/integracao-proxy) — consumidor da chave (não a guarda)
- [Decisões e limites](/pt/code/sinaleira-de-IA/decisoes-e-limites) — limites de segurança
