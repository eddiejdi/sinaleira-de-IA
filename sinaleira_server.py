#!/usr/bin/env python3
"""
Sinaleira de IA - Endpoint HTTP

Expoe os modelos do OpenCode para a rede local, permitindo que outras
maquinas (ex.: homelab) descubram sempre o modelo FREE mais estavel
(evita erro 402 de provedores pagos).

Rotas:
  GET /health              -> status do servico
  GET /best                -> modelo FREE mais estavel (JSON)
  GET /best?format=text    -> apenas o ID completo (provider/model)
  GET /best?provider=ollama-> melhor FREE de um provedor especifico
  GET /models              -> todos os modelos (JSON)
  GET /models?free=1&limit=100&format=text

Configuracao por ambiente:
  SINALEIRA_HOST (default 0.0.0.0) | SINALEIRA_PORT (default 8765)
  SINALEIRA_TOKEN (opcional, exige Authorization: Bearer <token>)
  SINALEIRA_REFRESH (segundos entre atualizacoes automaticas, default 300)
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from sinaleira_data import (
    load_models,
    get_models_status,
    get_provider_group,
    get_most_available_model,
    get_best_openai_usable,
    get_openai_usable_candidates,
)

DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8765
REFRESH_SECONDS = int(os.environ.get("SINALEIRA_REFRESH", "300"))
TOKEN = os.environ.get("SINALEIRA_TOKEN", "").strip()

_server_started_at = time.time()
_refresh_thread = None


def _refresh_loop():
    """Mantem o cache de modelos sempre quente."""
    while True:
        try:
            load_models(force_refresh=True)
        except Exception:
            pass
        time.sleep(REFRESH_SECONDS)


def start_background_refresh():
    global _refresh_thread
    if _refresh_thread is None or not _refresh_thread.is_alive():
        _refresh_thread = threading.Thread(target=_refresh_loop, daemon=True, name="sinaleira-refresh")
        _refresh_thread.start()


def _model_dict(model):
    provider, model_id, name, size, mtype, cost, score = model
    return {
        "provider": provider,
        "id": model_id,
        "full_id": f"{provider}/{model_id}",
        "name": name,
        "size": size,
        "type": mtype,
        "cost": cost,
        "free": "FREE" in cost,
        "score": score,
        "group": get_provider_group(provider, model_id),
    }


def _pick_best(provider=None, refresh=False):
    models = load_models(force_refresh=refresh)
    free = [m for m in models if "FREE" in m[5]]
    if provider:
        free = [m for m in free if m[0] == provider]
    if not free:
        return None
    free.sort(key=lambda x: (-x[6], x[1]))
    return _model_dict(free[0])


def _health_check_openai(candidate, timeout=12):
    """Ping minimo de inference. Retorna (ok, detalhe).
    OK = HTTP 200 com choices (models reasoning podem voltar content vazio
    com max_tokens baixo - ainda assim o modelo respondeu)."""
    url = candidate["base_url"].rstrip("/") + "/chat/completions"
    payload = json.dumps({
        "model": candidate["model"],
        "messages": [{"role": "user", "content": "ping"}],
        "max_tokens": 5,
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    if candidate.get("api_key"):
        req.add_header("Authorization", f"Bearer {candidate['api_key']}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        if isinstance(body, dict) and body.get("choices"):
            return True, "ok"
        return False, f"resposta inesperada: {str(body)[:120]}"
    except urllib.error.HTTPError as exc:
        try:
            detail = exc.read().decode("utf-8")[:160]
        except Exception:
            detail = str(exc)
        return False, f"HTTP {exc.code}: {detail}"
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


def _best_openai_usable_checked(scope, refresh=False, max_tries=8):
    """Itera candidatos e devolve o primeiro que responde de verdade (health-check).

    max_tries: quantos candidatos testar no maximo (parametro ?tries=).
    Padrao 8: free tiers costumam falhar em bloco (429/403), entao testar
    poucos candidatos pode devolver "nenhum modelo utilizavel".
    """
    cands = get_openai_usable_candidates(force_refresh=refresh, scope=scope)
    tried = []
    for cand in cands[:max_tries]:
        ok, detail = _health_check_openai(cand)
        tried.append({"full_id": cand["full_id"], "ok": ok, "detail": detail})
        if ok:
            return cand, tried
    return None, tried


class SinaleiraHandler(BaseHTTPRequestHandler):
    server_version = "Sinaleira/1.0"

    # ---------- helpers ----------
    def _authorized(self, query):
        if not TOKEN:
            return True
        header = self.headers.get("Authorization", "")
        if header.startswith("Bearer ") and header[7:].strip() == TOKEN:
            return True
        supplied = (query.get("token") or [""])[0]
        return supplied == TOKEN

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, text, status=200):
        body = (text if text.endswith("\n") else text + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # log mais limpo
        sys.stderr.write(f"[sinaleira-http] {self.address_string()} {fmt % args}\n")

    # ---------- rotas ----------
    def do_GET(self):
        parsed = urlparse(self.path)
        route = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        if route == "/health":
            status = get_models_status()
            self._send_json({
                "status": "ok",
                "uptime_seconds": int(time.time() - _server_started_at),
                "models": status.get("count", 0),
                "source": status.get("source"),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })
            return

        if not self._authorized(query):
            self._send_json({"error": "unauthorized", "hint": "use Authorization: Bearer <token>"}, status=401)
            return

        if route == "/":
            self._send_json({
                "service": "Sinaleira de IA",
                "endpoints": {
                    "/best": "modelo FREE mais estavel (JSON)",
                    "/best?format=text": "apenas o ID provider/model",
                    "/best?provider=<id>": "melhor FREE de um provedor",
                    "/best?usable=openai": "melhor FREE consumivel por cliente OpenAI-compatible (base_url+api_key+model); scope=cloud|local|any; check=1 testa inference e cai p/ o proximo se 429/falha (?tries=N, default 8)",
                    "/models": "lista completa (use ?free=1&limit=N&format=text)",
                    "/health": "status do servico",
                },
                "token_required": bool(TOKEN),
            })
            return

        if route == "/best":
            provider = (query.get("provider") or [None])[0]
            refresh = (query.get("refresh") or ["0"])[0] in ("1", "true", "yes")
            fmt = (query.get("format") or ["json"])[0].lower()
            usable = (query.get("usable") or [""])[0].lower()
            prefer_local = (query.get("prefer_local") or ["0"])[0] in ("1", "true", "yes")
            scope = (query.get("scope") or ["any"])[0].lower()
            if scope not in ("any", "cloud", "local"):
                scope = "any"

            # usable=openai: so modelos que um cliente OpenAI-compatible (Hermes)
            # consegue consumir, com base_url + api_key + model do provedor real.
            if usable == "openai":
                check = (query.get("check") or ["0"])[0] in ("1", "true", "yes")
                if check:
                    tries = (query.get("tries") or ["8"])[0]
                    try:
                        tries = max(1, min(20, int(tries)))
                    except (TypeError, ValueError):
                        tries = 8
                    best, tried = _best_openai_usable_checked(scope, refresh=refresh, max_tries=tries)
                else:
                    best, tried = get_best_openai_usable(
                        force_refresh=refresh, prefer_local=prefer_local, scope=scope), None
                if not best:
                    self._send_json({"error": "no_openai_usable_model", "checks": tried}, status=404)
                    return
                if fmt == "text":
                    self._send_text(best["full_id"])
                    return
                status = get_models_status()
                self._send_json({
                    "model": best,
                    "openai": {
                        "base_url": best["base_url"],
                        "api_key": best["api_key"],
                        "model": best["model"],
                    },
                    "checked": check,
                    "checks": tried,
                    "source": status.get("source"),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                })
                return

            best = _pick_best(provider=provider, refresh=refresh)
            if not best:
                self._send_json({"error": "no_free_model", "provider": provider}, status=404)
                return
            if fmt == "text":
                self._send_text(best["full_id"])
                return

            status = get_models_status()
            self._send_json({
                "model": best,
                "opencode": {"provider": best["provider"], "model": best["id"]},
                "source": status.get("source"),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })
            return

        if route == "/models":
            models = load_models()
            provider = (query.get("provider") or [None])[0]
            only_free = (query.get("free") or ["0"])[0] in ("1", "true", "yes")
            fmt = (query.get("format") or ["json"])[0].lower()
            try:
                limit = int((query.get("limit") or ["0"])[0])
            except ValueError:
                limit = 0

            selected = [_model_dict(m) for m in models]
            if provider:
                selected = [m for m in selected if m["provider"] == provider]
            if only_free:
                selected = [m for m in selected if m["free"]]
            if limit > 0:
                selected = selected[:limit]

            if fmt == "text":
                self._send_text("\n".join(m["full_id"] for m in selected))
                return

            self._send_json({"count": len(selected), "models": selected})
            return

        self._send_json({"error": "not_found", "path": route}, status=404)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization")
        self.end_headers()


def serve(host=None, port=None, block=True):
    host = host or os.environ.get("SINALEIRA_HOST", DEFAULT_HOST)
    port = int(port or os.environ.get("SINALEIRA_PORT", DEFAULT_PORT))

    start_background_refresh()
    load_models()  # primeiro carregamento (pode vir do cache)

    httpd = ThreadingHTTPServer((host, port), SinaleiraHandler)
    httpd.daemon_threads = True

    display_host = "127.0.0.1" if host in ("0.0.0.0", "::") else host
    print(f"Sinaleira HTTP em http://{display_host}:{port}", flush=True)
    print(f"  /best  /models  /health" + ("  (token required)" if TOKEN else ""), flush=True)

    if not block:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True, name="sinaleira-http")
        thread.start()
        return httpd
    httpd.serve_forever()


if __name__ == "__main__":
    serve()
