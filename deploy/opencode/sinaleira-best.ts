// Sinaleira de IA - selecao de modelo pelo endpoint /best
//
// O plugin torna a Sinaleira a fonte da escolha de modelo do proprio OpenCode:
//   - consulta GET {SINALEIRA_URL}/best?usable=openai&scope=cloud&check=1&tries=N
//   - health-check real: descarta 429/403 e devolve o primeiro FREE que responde
//   - aplica como modelo PADRAO do OpenCode (ctx.model.transform -> editor.default.set)
//   - cache em ctx.storage: aplica na hora, sem rede, ao abrir o OpenCode
//   - renova sozinho a cada 10 min e via comando /best (aplica na sessao atual)
//
// Regras:
//   - nunca escolhe provedor sem credencial (o endpoint so devolve provedores com chave)
//   - nunca escolhe roteador dinamico (openrouter/auto, openrouter/free) - pode cair em pago
//   - prefere nuvem (scope=cloud): GPU local e so para fallback leve

import { appendFileSync, mkdirSync, writeFileSync } from "node:fs"
import { homedir } from "node:os"
import { join } from "node:path"

const SINALEIRA_URL = (process.env.SINALEIRA_URL ?? "http://127.0.0.1:8765").replace(/\/+$/, "")
const REFRESH_MS = 10 * 60 * 1000
const TIMEOUT_MS = 120_000
const TRIES = 10
const STATE_DIR = join(homedir(), ".local/state/sinaleira-de-IA")
const LOG_FILE = join(STATE_DIR, "opencode-selection.log")
const STATE_FILE = join(STATE_DIR, "selection.json")

type Selection = {
  provider: string
  model: string
  score?: number
  name?: string
  cost?: string
  at?: string
}

function log(msg: string) {
  const line = `${new Date().toISOString()} [sinaleira-best] ${msg}`
  console.log(line)
  try {
    mkdirSync(STATE_DIR, { recursive: true })
    appendFileSync(LOG_FILE, line + "\n")
  } catch {
    /* log em arquivo e best-effort */
  }
}

async function fetchBest(scope: string): Promise<Selection | undefined> {
  const url = `${SINALEIRA_URL}/best?usable=openai&scope=${scope}&check=1&tries=${TRIES}`
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS)
  try {
    const res = await fetch(url, { signal: controller.signal })
    if (!res.ok) {
      log(`HTTP ${res.status} em ${url}`)
      return undefined
    }
    const data: any = await res.json()
    const m = data?.model
    const provider = m?.provider
    const model = m?.model_id ?? m?.id ?? m?.model
    if (!provider || !model) {
      const tried = (data?.checks ?? []).map((c: any) => `${c.full_id}(${c.ok ? "ok" : "falhou"})`)
      log(`nenhum modelo utilizavel em scope=${scope}. Testados: ${tried.join(", ") || "-"}`)
      return undefined
    }
    return {
      provider,
      model,
      score: m?.score,
      name: m?.name,
      cost: m?.cost,
      at: new Date().toISOString(),
    }
  } catch (e: any) {
    log(`falha ao consultar a Sinaleira (${e?.name}: ${e?.message})`)
    return undefined
  } finally {
    clearTimeout(timer)
  }
}

export default {
  id: "sinaleira-best",
  async setup(ctx: any) {
    // aplica a selecao (padrao do OpenCode) e valida contra o catalogo de modelos
    const apply = async (sel: Selection): Promise<boolean> => {
      try {
        // validacao dentro do transform: editor.list(provider) devolve os modelos
        // daquele provider (ctx.model.list() nao devolve um array direto)
        let known = false
        await ctx.model.transform((editor: any) => {
          const list = (editor.list(sel.provider) ?? []) as any[]
          known = list.some((m) => m?.id === sel.model)
          if (!known) return
          editor.default.set(sel.provider, sel.model)
        })
        if (!known) {
          log(`modelo ${sel.provider}/${sel.model} nao esta no catalogo do OpenCode - ignorado`)
          return false
        }
        sel.at = new Date().toISOString()
        await ctx.storage.set("selection", sel)
        try {
          mkdirSync(STATE_DIR, { recursive: true })
          writeFileSync(STATE_FILE, JSON.stringify(sel, null, 2) + "\n", "utf-8")
        } catch {
          /* best-effort */
        }
        const atual: any = await ctx.model.default()
        const info = atual?.data ?? atual
        log(
          `modelo padrao -> ${sel.provider}/${sel.model}` +
            (sel.score !== undefined ? ` (score ${sel.score}${sel.cost ? ", " + sel.cost : ""})` : "") +
            ` | default: ${info?.providerID}/${info?.modelID ?? info?.id}`,
        )
        return true
      } catch (e: any) {
        log(`erro ao aplicar a selecao: ${e?.message}`)
        return false
      }
    }

    // busca a melhor selecao: nuvem primeiro, depois qualquer (inclui local leve)
    const refresh = async (): Promise<Selection | undefined> => {
      // evita flapping: se a selecao guardada tem score igual ou melhor, mantem
      const guardada = (await ctx.storage.get("selection")) as Selection | undefined
      for (const scope of ["cloud", "any"]) {
        const sel = await fetchBest(scope)
        if (!sel) continue
        if (guardada?.provider && guardada?.model && (guardada.score ?? 0) >= (sel.score ?? 0)) {
          const ok = await apply(guardada)
          if (ok) return guardada
        }
        if (await apply(sel)) return sel
      }
      return undefined
    }

    // 1) aplica o cache (sem rede) para o OpenCode ja abrir com o modelo certo
    try {
      const cached = (await ctx.storage.get("selection")) as Selection | undefined
      if (cached?.provider && cached?.model) {
        await apply(cached)
      }
    } catch (e: any) {
      log(`cache indisponivel: ${e?.message}`)
    }

    // 2) renova em background (nao bloqueia a abertura do OpenCode)
    void refresh().catch(() => {})

    // 3) mantem atualizado
    const timer = setInterval(() => {
      void refresh().catch(() => {})
    }, REFRESH_MS)

    // 4) comando /best - consulta na hora e aplica na sessao atual
    try {
      await ctx.command.transform((editor: any) => {
        editor.add({
          name: "best",
          description: "Seleciona o melhor modelo FREE da Sinaleira (/best) e aplica nesta sessao",
          execute: async ({ sessionID }: any) => {
            const sel = await refresh()
            if (!sel) {
              log("nenhuma selecao disponivel no momento")
              return
            }
            try {
              await ctx.session.switchModel({
                sessionID,
                model: { providerID: sel.provider, id: sel.model },
              })
              log(`sessao ${sessionID} -> ${sel.provider}/${sel.model}`)
            } catch (e: any) {
              log(`nao foi possivel trocar o modelo da sessao: ${e?.message}`)
            }
          },
        })
      })
    } catch (e: any) {
      log(`comando /best indisponivel: ${e?.message}`)
    }

    return async () => {
      clearInterval(timer)
    }
  },
}
