#!/usr/bin/env python3
"""Sinaleira Proxy - OpenAI-compatible leve, movido pelo /best da Sinaleira.

Ideia
-----
Os agentes do homelab que precisam de completion simples (sem ferramentas,
sem loop de agente) nao devem falar direto com o provedor de nuvem e nem
disputar GPU local. Este proxy resolve os dois:

    cliente  ->  http://127.0.0.1:8767/v1/chat/completions
                    |
                    +-> GET {SINALEIRA_URL}/best?usable=openai&scope=cloud&check=1
                              (base_url + api_key + model do FREE mais estavel)
                    |
                    +-> POST {base_url}/chat/completions  (provedor real)

Garantias
---------
- **Nunca paga**: o /best so devolve provedores FREE com chave valida.
- **Nunca GPU**: o modelo vem da nuvem (scope=cloud); a GPU local fica para
  tarefas leves e para o trading.
- **Nunca roteador dinamico**: openrouter/auto e openrouter/free sao excluidos
  no /best (podem cair em modelo pago).
- **Rota alternative**: em 429/403 o cache e invalidado e o /best e consultado
  de novo; se surgir outro modelo FREE, a chamada e refeita.
- **Sem dependencia externa**: apenas stdlib do Python 3.
- **Sem segredo em log**: a api_key nunca e impressa nem persistida.

Rotas
-----
- ``POST /v1/chat/completions`` - OpenAI-compatible (o ``model`` e sempre o do /best)
- ``GET  /v1/models``           - modelo FREE em uso
- ``GET  /health``              - estado do proxy e da selecao
- ``GET  /``                    - resumo das rotas

Compatibilidade Ollama (drop-in para quem ja falava /api/chat e /api/tags)
------------------------------------------------------------------------
- ``GET  /api/tags``            - lista de modelos no formato Ollama
- ``POST /api/chat``            - chat no formato Ollama (converte para o
  provedor real e volta no formato Ollama)

Isso permite migrar consumidores ja escritos contra a API do Ollama
(ex.: ``wiki_refactor``) para a nuvem FREE sem reescrever o cliente.

Variaveis de ambiente
---------------------
- ``SINALEIRA_URL``    (padrao ``http://127.0.0.1:8766``) - endpoint da Sinaleira
- ``SINALEIRA_PROXY_HOST`` (padrao ``127.0.0.1``)
- ``SINALEIRA_PROXY_PORT`` (padrao ``8767``)
- ``SINALEIRA_PROXY_TRIES`` (padrao ``8``) - candidatos testados no health-check
- ``SINALEIRA_PROXY_CACHE`` (padrao ``600``) - cache da selecao em segundos
- ``SINALEIRA_PROXY_TIMEOUT`` (padrao ``120``) - timeout das chamadas (s)
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

SINALEIRA_URL = os.getenv("SINALEIRA_URL", "http://127.0.0.1:8766").rstrip("/")
HOST = os.getenv("SINALEIRA_PROXY_HOST", "127.0.0.1")
PORT = int(os.getenv("SINALEIRA_PROXY_PORT", "8767"))
TRIES = int(os.getenv("SINALEIRA_PROXY_TRIES", "8"))
CACHE_SECONDS = int(os.getenv("SINALEIRA_PROXY_CACHE", "600"))
TIMEOUT = int(os.getenv("SINALEIRA_PROXY_TIMEOUT", "120"))

_lock = threading.Lock()
_selection: dict[str, Any] | None = None
_selection_at: float = 0.0
_selection_source: str = "nenhuma"


def log(msg: str) -> None:
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} [sinaleira-proxy] {msg}", flush=True)


def _fetch_best(force: bool = False) -> dict[str, Any] | None:
    """Consulta o /best da Sinaleira e devolve a selecao (com cache)."""
    global _selection, _selection_at, _selection_source

    with _lock:
        fresh = _selection is not None and (time.time() - _selection_at) < CACHE_SECONDS
        if fresh and not force:
            return _selection
        current = _selection

    url = f"{SINALEIRA_URL}/best?usable=openai&scope=cloud&check=1&tries={TRIES}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = json.loads(resp.read().decode())
    except Exception as exc:  # rede, JSON, HTTP
        log(f"falha ao consultar a Sinaleira ({type(exc).__name__}: {exc})")
        if current:
            log(f"mantendo a selecao anterior: {current['provider']}/{current['model']}")
            with _lock:
                _selection_source = "stale"
            return current
        return None

    model = data.get("model") or {}
    openai = data.get("openai") or {}
    provider = model.get("provider")
    model_id = model.get("model_id") or openai.get("model")
    base_url = openai.get("base_url") or model.get("base_url")
    api_key = openai.get("api_key") or model.get("api_key")
    if not (provider and model_id and base_url and api_key):
        log("resposta do /best sem provider/model/base_url/api_key completos")
        return current

    sel = {
        "provider": provider,
        "model": model_id,
        "base_url": base_url.rstrip("/"),
        "api_key": api_key,
        "score": model.get("score"),
        "cost": model.get("cost"),
        "checked": bool(data.get("checked")),
    }
    with _lock:
        _selection = sel
        _selection_at = time.time()
        _selection_source = "online"
    log(
        f"selecao -> {provider}/{model_id}"
        + (f" (score {sel['score']})" if sel.get("score") is not None else "")
        + (f" via {base_url}" if base_url else "")
    )
    return sel


def _upstream(sel: dict[str, Any], payload: dict[str, Any]) -> tuple[int, bytes, str]:
    """Chama o provedor real. Devolve (status, corpo, content-type)."""
    body = dict(payload)
    body["model"] = sel["model"]  # o /best decide o modelo, sempre
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"{sel['base_url']}/chat/completions",
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {sel['api_key']}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.read(), resp.headers.get("Content-Type", "application/json")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()[:2000], exc.headers.get("Content-Type", "application/json")
    except Exception as exc:
        return 502, json.dumps({"error": {"message": f"{type(exc).__name__}: {exc}"}}).encode(), "application/json"


def _ollama_tags(sel: dict[str, Any]) -> dict[str, Any]:
    """Lista de modelos no formato da API do Ollama."""
    now = int(time.time())
    return {
        "models": [
            {
                "name": sel["model"],
                "model": sel["model"],
                "size": 0,
                "digest": f"sinaleira-{sel['provider']}",
                "details": {
                    "parent_model": "",
                    "format": "gguf",
                    "family": "sinaleira",
                    "families": ["sinaleira"],
                    "parameter_size": "",
                    "quantization_level": "",
                },
                "modified_at": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(now)),
                "size_vram": 0,
            }
        ]
    }


def _ollama_chat_payload(body: dict[str, Any]) -> dict[str, Any]:
    """Converte um payload no formato Ollama (/api/chat) para OpenAI-compatible."""
    messages = body.get("messages") or []
    payload: dict[str, Any] = {
        "model": body.get("model") or "auto",
        "messages": [
            m if isinstance(m, dict) else {"role": "user", "content": str(m)} for m in messages
        ],
        "stream": False,
    }
    options = body.get("options") or {}
    if isinstance(options, dict):
        if "temperature" in options:
            payload["temperature"] = options["temperature"]
        if "top_p" in options:
            payload["top_p"] = options["top_p"]
        if "num_predict" in options:
            payload["max_tokens"] = options["num_predict"]
        if "num_ctx" in options:
            payload["max_completion_tokens"] = payload.get("max_tokens")
    for key in ("temperature", "top_p", "max_tokens", "seed", "stop"):
        if key in body and key not in payload:
            payload[key] = body[key]
    return payload


def _ollama_chat_response(upstream: dict[str, Any], sel: dict[str, Any]) -> dict[str, Any]:
    """Converte a resposta OpenAI-compatible para o formato Ollama (/api/chat)."""
    choice = ((upstream.get("choices") or [{}])[0] or {})
    msg = choice.get("message") or {}
    usage = upstream.get("usage") or {}
    content = msg.get("content")
    if content is None:
        content = ""
    thinking = msg.get("reasoning") or msg.get("thinking") or ""
    finish = choice.get("finish_reason") or "stop"
    done_reason = {"stop": "stop", "length": "length", "content_filter": "stop"}.get(finish, "stop")
    return {
        "model": sel["model"],
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "message": {"role": "assistant", "content": content, "thinking": thinking},
        "done": True,
        "done_reason": done_reason,
        "total_duration": 0,
        "load_duration": 0,
        "prompt_eval_count": usage.get("prompt_tokens", 0),
        "prompt_eval_duration": 0,
        "eval_count": usage.get("completion_tokens", 0),
        "eval_duration": 0,
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "SinaleiraProxy/1.0"
    protocol_version = "HTTP/1.1"

    # ---------- helpers ----------
    def _send(self, status: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except BrokenPipeError:
            pass

    def _json(self, status: int, data: Any) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode())

    def log_message(self, fmt: str, *args: Any) -> None:  # log no stdout (journald)
        log("http " + (fmt % args))

    # ---------- rotas ----------
    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?")[0].rstrip("/") or "/"
        if path == "/":
            self._json(
                200,
                {
                    "service": "sinaleira-proxy",
                    "sinaleira": SINALEIRA_URL,
                    "routes": [
                        "POST /v1/chat/completions",
                        "GET /v1/models",
                        "GET /health",
                        "POST /api/chat (compat. Ollama)",
                        "GET /api/tags (compat. Ollama)",
                    ],
                },
            )
        elif path == "/health":
            sel = _fetch_best()
            self._json(
                200,
                {
                    "status": "ok" if sel else "sem-selecao",
                    "provider": (sel or {}).get("provider"),
                    "model": (sel or {}).get("model"),
                    "score": (sel or {}).get("score"),
                    "cost": (sel or {}).get("cost"),
                    "source": _selection_source,
                    "sinaleira": SINALEIRA_URL,
                    "cache_seconds": CACHE_SECONDS,
                },
            )
        elif path == "/v1/models":
            sel = _fetch_best()
            if not sel:
                self._json(503, {"error": {"message": "nenhum modelo FREE disponivel no /best"}})
                return
            self._json(
                200,
                {
                    "object": "list",
                    "data": [
                        {
                            "id": sel["model"],
                            "object": "model",
                            "created": int(time.time()),
                            "owned_by": sel["provider"],
                        }
                    ],
                },
            )
        elif path == "/api/tags":
            sel = _fetch_best()
            if not sel:
                self._json(503, {"error": "nenhum modelo FREE disponivel no /best"})
                return
            self._json(200, _ollama_tags(sel))
        else:
            self._json(404, {"error": {"message": f"rota desconhecida: {path}"}})

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?")[0].rstrip("/")
        if path not in ("/v1/chat/completions", "/api/chat"):
            self._json(404, {"error": {"message": f"rota desconhecida: {path}"}})
            return

        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode() or "{}")
        except json.JSONDecodeError as exc:
            self._json(400, {"error": {"message": f"JSON invalido: {exc}"}})
            return
        if not isinstance(payload, dict):
            self._json(400, {"error": {"message": "corpo deve ser um objeto JSON"}})
            return

        ollama_shape = path == "/api/chat"
        if ollama_shape:
            payload = _ollama_chat_payload(payload)

        sel = _fetch_best()
        if not sel:
            self._json(503, {"error": {"message": "nenhum modelo FREE disponivel no /best"}})
            return

        status, body, ctype = _upstream(sel, payload)

        # 429/403: o free tier do provider travou -> re-consulta o /best e tenta outro
        if status in (429, 403) and _selection_source != "online-fresh":
            log(f"upstream respondeu {status}; invalidando cache e buscando outro modelo FREE")
            novo = _fetch_best(force=True)
            if novo and novo["model"] != sel["model"]:
                status, body, ctype = _upstream(novo, payload)

        if status >= 400:
            self._send(status, body, ctype)
            return

        if ollama_shape:
            try:
                upstream = json.loads(body.decode())
            except json.JSONDecodeError:
                self._send(status, body, ctype)
                return
            self._json(200, _ollama_chat_response(upstream, sel))
            return

        self._send(status, body, ctype)


def main() -> None:
    log(f"ouvindo em http://{HOST}:{PORT} - Sinaleira em {SINALEIRA_URL}")
    _fetch_best()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.daemon_threads = True
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("encerrando")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
