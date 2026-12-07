#!/usr/bin/env python3
"""
Sinaleira de IA - Dados e utilitarios compartilhados

A lista de modelos e obtida ONLINE do servidor local do OpenCode
(GET /api/model), usando a URL/senha de ~/.local/state/opencode/service.json.
Ha cache em disco (10 min) e uma lista embutida de emergencia para quando
o servidor esta parado/offline.
"""
import base64
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlencode

# ============================================================
# FALLBACK - usada apenas se o servidor do OpenCode estiver inacessivel
# Formato: (provider, model_id, display_name, size, type, cost_status, stability_score)
# ============================================================

FALLBACK_MODELS = [
    # ===== NVIDIA DIRECT (Official API) =====
    ("nvidia", "nvidia/nemotron-3-ultra-550b-a55b", "Nemotron 3 Ultra 550B", "550B", "Chat", "FREE (NVIDIA direct)", 100),
    ("nvidia", "nvidia/nemotron-3.5-super-vl-120b-a12b", "Nemotron 3.5 Super VL", "120B", "Vision+Chat", "FREE (NVIDIA direct)", 95),
    ("nvidia", "nvidia/nemotron-3.5-lightning-30b-a3b", "Nemotron 3.5 Lightning", "30B MoE", "Fast Chat", "FREE (NVIDIA direct)", 90),
    ("nvidia", "nvidia/nemotron-3.5-bolt-e4b", "Nemotron 3.5 Bolt E4B", "E4B", "Chat", "FREE (NVIDIA direct)", 85),
    ("nvidia", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", "Nemotron 3 Nano Omni", "30B", "Reasoning", "FREE (NVIDIA direct)", 80),
    ("nvidia", "nvidia/nemotron-3.5-content-safety", "Nemotron 3.5 Content Safety", "?", "Safety", "FREE (NVIDIA direct)", 75),
    ("nvidia", "nvidia/mistralai/mistral-large-4-1t-a52b", "Mistral Large 4", "1T MoE", "Chat", "FREE (NVIDIA direct)", 70),
    ("nvidia", "nvidia/stepfun-ai/step-5-preview", "Step 5 Preview", "?", "Chat", "FREE (NVIDIA direct)", 65),
    ("nvidia", "nvidia/z-ai/glm-5.3-flash", "GLM 5.3 Flash", "?", "Chat", "FREE (NVIDIA direct)", 60),
    ("nvidia", "nvidia/poolside/laguna-xs-2.1", "Laguna XS 2.1", "?", "Code", "FREE (NVIDIA direct)", 55),
    ("nvidia", "nvidia/nvidia/riva-translate-4b-instruct-v2", "Riva Translate 4B", "4B", "Translate", "FREE (NVIDIA direct)", 50),
    ("nvidia", "nvidia/nvidia/ising-calibration-1.5-31b", "Ising Calibration 1.5", "31B", "Science", "FREE (NVIDIA direct)", 45),
    ("nvidia", "nvidia/google/google-paligemma", "PaliGemma", "?", "Vision", "FREE (NVIDIA direct)", 40),
    ("nvidia", "nvidia/minimaxai/minimax-m3.1-flash", "MiniMax M3.1 Flash", "?", "Chat", "FREE (NVIDIA direct)", 35),
    ("nvidia", "nvidia/moonshotai/kimi-k3.1-pro", "Kimi K3.1 Pro", "?", "Chat", "FREE (NVIDIA direct)", 30),

    # ===== OPENAI via OPENROUTER (Paid tiers) =====
    ("openrouter", "openai/gpt-6.2-astra", "GPT-6.2 Astra", "?", "Chat", "PAID $8/$40 per 1M", 85),
    ("openrouter", "openai/gpt-6.2-astra-pro", "GPT-6.2 Astra Pro", "?", "Chat", "PAID $8/$40 per 1M", 84),
    ("openrouter", "openai/gpt-6.2-sol", "GPT-6.2 Sol", "?", "Chat", "PAID $2/$10 per 1M", 83),
    ("openrouter", "openai/gpt-6.2-sol-pro", "GPT-6.2 Sol Pro", "?", "Chat", "PAID $2/$10 per 1M", 82),
    ("openrouter", "openai/gpt-6.1-terra-pro", "GPT-6.1 Terra Pro", "?", "Chat", "PAID $1/$5 per 1M", 81),
    ("openrouter", "openai/gpt-6.1-terra", "GPT-6.1 Terra", "?", "Chat", "PAID $1/$5 per 1M", 80),
    ("openrouter", "openai/gpt-6-luna", "GPT-6 Luna", "?", "Chat", "PAID $0.10/$0.50 per 1M", 78),
    ("openrouter", "openai/gpt-6-luna-pro", "GPT-6 Luna Pro", "?", "Chat", "PAID $0.10/$0.50 per 1M", 77),
    ("openrouter", "openai/gpt-chat-latest", "GPT Chat Latest", "?", "Chat", "PAID $5/$30 per 1M", 75),
    ("openrouter", "openai/gpt-5.5-pro", "GPT-5.5 Pro", "?", "Chat", "PAID $30/$180 per 1M", 74),
    ("openrouter", "~openai/gpt-mini-latest", "GPT Mini Latest", "?", "Chat", "PAID $0.75/$4.50 per 1M", 72),
    ("openrouter", "openai/gpt-5.4-nano", "GPT-5.4 nano", "?", "Chat", "PAID $0.20/$1.25 per 1M", 70),
    ("openrouter", "openai/gpt-5.3-codex", "GPT-5.3 Codex", "?", "Code", "PAID $1.75/$14 per 1M", 71),
    ("openrouter", "openai/gpt-5.1-codex-mini", "GPT-5.1 Codex mini", "?", "Code", "PAID $0.25/$2 per 1M", 69),
    ("openrouter", "openai/gpt-oss-safeguard-20b", "GPT OSS Safeguard 20B", "20B", "Safety", "PAID $0.17/$0.36 per 1M", 65),
    ("openrouter", "openai/gpt-audio-mini", "GPT-Audio Mini", "?", "Audio", "PAID $0.60/$2.40 per 1M", 60),
    ("openrouter", "openai/gpt-audio", "GPT-Audio", "?", "Audio", "PAID $2.50/$10 per 1M", 58),
    ("openrouter", "openai/gpt-oss-120b", "GPT OSS 120B", "120B", "Chat", "PAID $0.03/$0.19 per 1M", 62),
    ("openrouter", "openai/gpt-oss-20b", "GPT OSS 20B", "20B", "Chat", "PAID $0.17/$0.36 per 1M", 61),

    # ===== OPENROUTER - NVIDIA (Paid tiers) =====
    ("openrouter", "nvidia/nemotron-3-ultra-550b-a55b", "Nemotron 3 Ultra 550B", "550B", "Chat", "PAID $0.50/$2.15 per 1M", 75),
    ("openrouter", "nvidia/nemotron-3.5-super-vl", "Nemotron 3.5 Super VL", "120B", "Vision+Chat", "PAID $0.15/$0.47 per 1M", 70),
    ("openrouter", "nvidia/nemotron-3.5-lightning", "Nemotron 3.5 Lightning", "30B MoE", "Fast Chat", "PAID $0.06/$0.16 per 1M", 65),
    ("openrouter", "nvidia/nemotron-3-nano-30b-a3b", "Nemotron 3 Nano", "30B", "Chat", "PAID $0.06/$0.24 per 1M", 60),
    ("openrouter", "nvidia/nemotron-3.5-ultra", "Nemotron 3.5 Ultra", "?", "Chat", "PAID (tiered)", 55),

    # ===== GITHUB COPILOT (incluido na assinatura) =====
    ("github-copilot", "claude-opus-4.8", "Claude Opus 4.8 (Copilot)", "?", "Chat", "FREE (com Copilot)", 86),
    ("github-copilot", "gpt-5.3-codex", "GPT-5.3 Codex (Copilot)", "?", "Code", "FREE (com Copilot)", 85),
    ("github-copilot", "claude-sonnet-4.6", "Claude Sonnet 4.6 (Copilot)", "?", "Chat", "FREE (com Copilot)", 84),
    ("github-copilot", "claude-haiku-4.5", "Claude Haiku 4.5 (Copilot)", "?", "Chat", "FREE (com Copilot)", 82),
    ("github-copilot", "mai-code-2", "MAI Code 2 (Copilot)", "?", "Code", "FREE (com Copilot)", 78),
    ("github-copilot", "mai-code-2-flash", "MAI Code 2 Flash (Copilot)", "?", "Code", "FREE (com Copilot)", 76),
    ("github-copilot", "auto", "Auto (Copilot)", "?", "Chat", "FREE (com Copilot)", 74),

    # ===== OPENAI via OPENCODE-GO =====
    ("opencode-go", "gpt-6-luna", "GPT-6 Luna (opencode-go)", "?", "Chat", "PAID $0.10/$0.50 per 1M", 75),

    # ===== GOOGLE via OPENROUTER =====
    ("openrouter", "google/gemini-carbon-latest", "Gemini Carbon Latest", "?", "Chat", "PAID $4/$20 per 1M", 78),
    ("openrouter", "google/gemini-neon-latest", "Gemini Neon Latest", "?", "Chat", "PAID $3/$15 per 1M", 77),
    ("openrouter", "google/gemini-hydrogen-latest", "Gemini Hydrogen Latest", "?", "Chat", "PAID $1.50/$7.50 per 1M", 76),
    ("openrouter", "google/google-paligemma", "PaliGemma", "?", "Vision", "PAID (tiered)", 55),

    # ===== XAI via OPENROUTER =====
    ("openrouter", "x-ai/grok-3-latest", "Grok 3 Latest", "?", "Chat", "PAID (tiered)", 75),
    ("openrouter", "x-ai/grok-3-mini-latest", "Grok 3 Mini Latest", "?", "Chat", "PAID (tiered)", 72),

    # ===== OPENCODE PROXY (Free) =====
    ("opencode", "nemotron-3.5-super-vl-free", "Nemotron 3.5 Super VL Free", "120B", "Vision+Chat", "FREE (OpenCode proxy)", 55),
    ("opencode", "nemotron-3.5-lightning-free", "Nemotron 3.5 Lightning Free", "30B MoE", "Fast Chat", "FREE (OpenCode proxy)", 50),
    ("opencode", "seaglass-alpha-free", "Seaglass Alpha Free", "?", "Chat", "FREE (OpenCode proxy)", 48),
    ("opencode", "tidepool-alpha-free", "Tidepool Alpha Free", "?", "Chat", "FREE (OpenCode proxy)", 46),
    ("opencode", "hy4-flash-free", "Hy4 Flash Free", "?", "Fast Chat", "FREE (OpenCode proxy)", 44),
    ("opencode", "flint-40b-free", "Flint 40B Free", "40B", "Chat", "FREE (OpenCode proxy)", 42),
    ("opencode", "deepseek-v4.1-flash-free", "DeepSeek V4.1 Flash Free", "?", "Fast Chat", "FREE (OpenCode proxy)", 40),
    ("opencode", "mimo-v2.6-flash-free", "MiMo V2.6 Flash Free", "?", "Fast Chat", "FREE (OpenCode proxy)", 38),
    ("opencode", "iceman-free", "Iceman Free", "?", "Chat", "FREE (OpenCode proxy)", 35),
    ("opencode", "big-pickle", "Big Pickle", "?", "Chat", "FREE (OpenCode proxy)", 30),

    # ===== OPENROUTER - FREE TIERS (Rate limited) =====
    ("openrouter", "nvidia/nemotron-3-ultra-550b-a55b:free", "Nemotron 3 Ultra 550B (Free)", "550B", "Chat", "FREE (OpenRouter - rate limited)", 40),
    ("openrouter", "nvidia/nemotron-3.5-super-vl:free", "Nemotron 3.5 Super VL (Free)", "120B", "Vision+Chat", "FREE (OpenRouter - rate limited)", 35),
    ("openrouter", "nvidia/nemotron-3.5-lightning:free", "Nemotron 3.5 Lightning (Free)", "30B MoE", "Fast Chat", "FREE (OpenRouter - rate limited)", 30),
    ("openrouter", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "Nemotron 3 Nano Omni (Free)", "30B", "Reasoning", "FREE (OpenRouter - rate limited)", 25),
    ("openrouter", "recursive/flint-v1.1:free", "Flint 1.1 (Free)", "?", "Chat", "FREE (OpenRouter - rate limited)", 20),
    ("openrouter", "scaledown/toolcall:free", "Toolcall (Free)", "?", "Tools", "FREE (OpenRouter - rate limited)", 15),
]

# ============================================================
# Online discovery / parsing
# ============================================================

CACHE_TTL_SECONDS = 600  # 10 minutos

PROVIDER_BASE_STABILITY = {
    "nvidia": 92,
    "google": 88,
    "github-copilot": 88,
    "xai-oauth": 84,
    "ollama": 82,
    "opencode-go": 76,
    "openrouter": 68,
    "opencode": 58,
    "vast-coder": 66,
    "vast-on-demand": 60,
    "hermes": 58,
}

GROUP_ORDER = [
    "NVIDIA Direct",
    "GitHub Copilot",
    "Google Direct",
    "XAI (OAuth)",
    "OpenCode Go",
    "OpenRouter (OpenAI)",
    "OpenRouter (Google)",
    "OpenRouter (XAI)",
    "OpenRouter (NVIDIA)",
    "OpenRouter (Free)",
    "OpenRouter (Other)",
    "OpenCode Proxy",
    "Ollama (Local)",
    "Vast.ai",
    "Hermes",
    "Other",
]

_models_cache = None
_models_cache_time = 0.0
_last_source = None
_last_error = None
_last_fetch_url = None
# metadados OpenAI-compatible por "provider/model_id": {base_url, model, api_key_ref, provider}
_openai_meta = {}


# Providers cujos modelos tem endpoint OpenAI-compatible reutilizavel fora do OpenCode.
# Copilot (OAuth) e opencode proxy nao entram: a credencial fica presa ao OpenCode.
OPENAI_USABLE_PROVIDERS = {"openrouter", "ollama", "nvidia", "google", "opencode-go"}


def _load_auth_keys():
    """Le as chaves de API do auth.json do OpenCode (provider -> key)."""
    keys = {}
    for path in (
        Path.home() / ".local" / "share" / "opencode" / "auth.json",
        Path.home() / ".config" / "opencode" / "auth.json",
    ):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for provider, entry in data.items():
            if isinstance(entry, dict) and entry.get("type") == "api" and entry.get("key"):
                keys.setdefault(provider, entry["key"])
    return keys


def _cache_file():
    home = Path.home()
    if platform.system() == "Windows":
        base = Path(os.environ.get("LOCALAPPDATA") or (home / "AppData" / "Local"))
    elif platform.system() == "Darwin":
        base = home / "Library" / "Caches"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or (home / ".cache"))
    return base / "sinaleira" / "models.json"


def _service_candidates():
    """Possible locations of service.json (url + password of the local OpenCode server)"""
    home = Path.home()
    paths = []
    env_file = os.environ.get("OPENCODE_SERVICE_FILE")
    if env_file:
        paths.append(Path(env_file))
    paths.extend([
        home / ".local" / "state" / "opencode" / "service.json",
        home / ".config" / "opencode" / "service.json",
    ])
    for env_name in ("LOCALAPPDATA", "APPDATA"):
        value = os.environ.get(env_name)
        if value:
            paths.append(Path(value) / "opencode" / "service.json")
    paths.extend([
        home / "AppData" / "Local" / "opencode" / "service.json",
        home / "AppData" / "Roaming" / "opencode" / "service.json",
    ])
    return paths


def _service_endpoint():
    """Return (base_url, password, user) of the running OpenCode server, or None"""
    env_url = os.environ.get("OPENCODE_SERVICE_URL")
    env_password = os.environ.get("OPENCODE_SERVICE_PASSWORD")
    if env_url and env_password:
        return env_url.rstrip("/"), env_password, os.environ.get("OPENCODE_SERVICE_USER", "opencode")

    for path in _service_candidates():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        url = data.get("url")
        password = data.get("password")
        if url and password:
            return url.rstrip("/"), password, os.environ.get("OPENCODE_SERVICE_USER", "opencode")
    return None


def _http_get_json(url, user, password, timeout=8):
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Basic {token}")
    req.add_header("Accept", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _extract_size(text):
    match = re.search(r"(\d+(?:\.\d+)?)\s*([bBtT])\b", text or "")
    if not match:
        return "?"
    return f"{match.group(1)}{match.group(2).upper()}"


def _model_type(model):
    caps = model.get("capabilities") or {}
    inputs = caps.get("input") or []
    parts = []
    if "image" in inputs:
        parts.append("Vision")
    if "audio" in inputs:
        parts.append("Audio")

    base = (model.get("type") or "chat").lower()
    label = "Chat" if base == "chat" else base.capitalize()

    identifier = (model.get("modelID") or "").lower()
    if re.search(r"code|coder|codex", identifier):
        label = "Code"

    return "+".join(parts + [label]) if parts else label


def _cost_label(model, provider):
    costs = model.get("cost") or []
    if costs:
        cost = costs[0] or {}
        price_in = cost.get("input") or 0
        price_out = cost.get("output") or 0
        if price_in == 0 and price_out == 0:
            if provider == "openrouter":
                return "FREE (OpenRouter)"
            if provider == "opencode":
                return "FREE (OpenCode proxy)"
            if provider == "nvidia":
                return "FREE (NVIDIA direct)"
            if provider == "google":
                return "FREE (Google direct)"
            if provider == "github-copilot":
                return "FREE (Copilot)"
            if provider == "ollama":
                return "FREE (local)"
            if provider in ("vast-coder", "vast-on-demand"):
                return "FREE (Vast.ai)"
            return "FREE"
        return f"PAID ${price_in:g}/${price_out:g} per 1M"

    # Sem metadados de custo: depende do tipo de provedor
    if provider == "github-copilot":
        return "FREE (assinatura Copilot)"
    if provider == "ollama":
        return "FREE (local)"
    if provider == "xai-oauth":
        return "FREE (assinatura XAI)"
    if provider in ("vast-coder", "vast-on-demand"):
        return "ALUGADO (Vast.ai)"
    return "N/D (custo nao informado)"


def _is_free(cost_label):
    return "FREE" in cost_label


def _stability(model, provider, cost_label):
    score = PROVIDER_BASE_STABILITY.get(provider, 55)

    status = (model.get("status") or "active").lower()
    if status != "active":
        score -= 8
    if not model.get("enabled", True):
        score -= 40

    if _is_free(cost_label):
        # tiers gratuitos do OpenRouter sao rate-limited
        if provider == "openrouter":
            score -= 6
        elif provider == "opencode":
            score -= 2
    elif cost_label.startswith("PAID"):
        # endpoint pago normalmente tem SLA melhor que o tier free
        score += 3

    # capacidade de uso como agente e contexto grande contam para "disponivel"
    caps = model.get("capabilities") or {}
    if caps.get("tools"):
        score += 3
    context = (model.get("limit") or {}).get("context") or 0
    if context >= 131072:
        score += 1

    released = (model.get("time") or {}).get("released") or 0
    if released:
        age_days = (time.time() * 1000 - released) / 86_400_000
        if age_days < 10:
            score -= 5
        elif age_days < 30:
            score -= 2
        elif age_days > 365:
            score += 2

    return max(1, min(99, int(round(score))))


def _parse_models(raw_models):
    parsed = []
    seen = set()
    auth_keys = _load_auth_keys()
    meta = {}
    for model in raw_models:
        provider = model.get("providerID")
        # API nova usa "modelID"; versoes antigas (ex.: OpenCode 1.x) usam "api.id"/"id"
        model_id = (model.get("modelID")
                    or (model.get("api") or {}).get("id")
                    or model.get("id"))
        if not provider or not model_id:
            continue
        key = (provider, model_id)
        if key in seen:
            continue
        seen.add(key)

        name = model.get("name") or model_id
        size = _extract_size(f"{name} {model_id}")
        mtype = _model_type(model)
        cost = _cost_label(model, provider)
        score = _stability(model, provider, cost)
        parsed.append((provider, model_id, name, size, mtype, cost, score))

        # metadados para consumo OpenAI-compatible (Hermes etc.)
        if provider in OPENAI_USABLE_PROVIDERS:
            settings = model.get("settings") or {}
            base_url = settings.get("baseURL")
            if base_url:
                meta[f"{provider}/{model_id}"] = {
                    "provider": provider,
                    "model": model_id,
                    "base_url": base_url,
                    "api_key": auth_keys.get(provider) or settings.get("apiKey") or "",
                }

    _openai_meta.clear()
    _openai_meta.update(meta)

    def sort_key(item):
        provider, model_id, name, _size, _mtype, cost, score = item
        return (-score, get_provider_group(provider, model_id), name.lower(), model_id)

    parsed.sort(key=sort_key)
    return parsed


def _fetch_from_api():
    global _last_error, _last_fetch_url
    endpoint = _service_endpoint()
    if not endpoint:
        _last_error = "servidor OpenCode nao encontrado (service.json ausente)"
        return []

    base, password, user = endpoint
    _last_fetch_url = base

    directories = []
    for candidate in (str(Path.home()), os.getcwd(), "/"):
        if candidate not in directories:
            directories.append(candidate)

    last_error = None
    for directory in directories:
        # types=chat: no OpenCode 2.x o /api/model so devolve dados com esse filtro
        url = f"{base}/api/model?{urlencode({'location[directory]': directory, 'types': 'chat'})}"
        try:
            payload = _http_get_json(url, user, password)
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            continue  # diretorio invalido pode dar 500; tenta o proximo

        data = payload.get("data")
        if isinstance(data, dict):
            # API antiga pode devolver objeto de erro em "data"
            last_error = data.get("message") or "API respondeu com erro"
            continue
        if not isinstance(data, list):
            data = []

        if data:
            try:
                parsed = _parse_models(data)
            except Exception as exc:
                last_error = f"falha ao interpretar modelos: {exc}"
                continue
            if parsed:
                _last_error = None
                return parsed
        last_error = "API respondeu sem modelos"

    _last_error = last_error or "API respondeu sem modelos"
    return []


def _save_cache(models):
    try:
        path = _cache_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "saved_at": time.time(),
            "source": _last_fetch_url,
            "models": [list(m) for m in models],
        }
        path.write_text(json.dumps(payload), encoding="utf-8")
    except Exception:
        pass


def _load_cache(max_age=None):
    try:
        path = _cache_file()
        payload = json.loads(path.read_text(encoding="utf-8"))
        saved_at = float(payload.get("saved_at") or 0)
        if max_age is not None and time.time() - saved_at > max_age:
            return None
        models = [tuple(m) for m in payload.get("models") or [] if len(m) == 7]
        return models or None
    except Exception:
        return None


def load_models(force_refresh=False):
    """Return the model list. Online API first, disk cache, then built-in fallback."""
    global _models_cache, _models_cache_time, _last_source

    now = time.time()
    if not force_refresh and _models_cache is not None and now - _models_cache_time < CACHE_TTL_SECONDS:
        return _models_cache

    models = _fetch_from_api()
    if models:
        _models_cache = models
        _models_cache_time = now
        _last_source = "online"
        _save_cache(models)
        return models

    cached = _load_cache()  # cache expirado ainda serve como fallback
    if cached:
        _models_cache = cached
        _models_cache_time = now
        _last_source = "cache"
        return cached

    _models_cache = list(FALLBACK_MODELS)
    _models_cache_time = now
    _last_source = "fallback"
    return _models_cache


def get_models_status():
    """Describe where the current list came from (for the GUI/CLI)."""
    return {
        "source": _last_source,
        "count": len(_models_cache) if _models_cache is not None else 0,
        "error": _last_error,
        "url": _last_fetch_url,
    }


# ============================================================
# Configuracao do OpenCode
# ============================================================

def get_config_path():
    """Get config path based on OS"""
    if platform.system() == "Windows":
        config_dir = Path.home() / "AppData" / "Roaming" / "opencode"
    elif platform.system() == "Darwin":  # macOS
        config_dir = Path.home() / "Library" / "Application Support" / "opencode"
    else:  # Linux
        config_dir = Path.home() / ".config" / "opencode"
    return config_dir / "config.json"


CONFIG_PATH = get_config_path()


def get_current_default():
    """Read current default model from OpenCode config"""
    try:
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH) as f:
                config = json.load(f)
            model_cfg = config.get("model", {})
            provider = model_cfg.get("provider", "")
            model = model_cfg.get("model", "")
            return f"{provider}/{model}" if provider and model else None
    except Exception:
        pass
    return None


def set_default_model(provider, model_id):
    """Set as default model in OpenCode config"""
    try:
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH) as f:
                config = json.load(f)
        else:
            config = {}
        config.setdefault("model", {})
        config["model"]["provider"] = provider
        config["model"]["model"] = model_id
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_PATH, 'w') as f:
            json.dump(config, f, indent=2)
        return True, f"Set default: {provider}/{model_id}"
    except Exception as e:
        return False, f"Error: {e}"


# ============================================================
# Clipboard
# ============================================================

CLIP_FILE = Path(tempfile.gettempdir()) / "sinaleira_de_ia_clip.txt"
CLIP_PID = Path(tempfile.gettempdir()) / "sinaleira_de_ia_clip.pid"


def _clip_server_alive():
    try:
        pid = int(CLIP_PID.read_text().strip())
    except Exception:
        return False
    if platform.system() == "Windows":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x1000, False, pid)
            if handle:
                kernel32.CloseHandle(handle)
                return True
            return False
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _ensure_clip_server():
    """Start the tkinter clipboard server if not running (X11 fallback)"""
    if _clip_server_alive():
        return
    helper = Path(__file__).resolve().parent / "sinaleira_clip.py"
    try:
        if platform.system() == "Windows":
            kwargs = {"creationflags": 0x00000008 | 0x08000000}
        else:
            kwargs = {"start_new_session": True}
        proc = subprocess.Popen([sys.executable, str(helper), str(CLIP_FILE)], **kwargs)
        CLIP_PID.write_text(str(proc.pid))
        time.sleep(0.2)  # give it time to create the Tk root
    except Exception:
        pass


def copy_to_clipboard(text):
    """Copy text to clipboard (cross-platform, with X11 fallback server)"""
    system = platform.system()
    if system == "Windows":
        subprocess.run(['clip'], input=text.encode('utf-16le'), capture_output=True)
        return
    if system == "Darwin":  # macOS
        subprocess.run(['pbcopy'], input=text.encode(), capture_output=True)
        return

    # Linux: try native tools first
    for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-ib"]):
        try:
            r = subprocess.run(cmd, input=text.encode(), capture_output=True, timeout=5)
            if r.returncode == 0:
                return
        except Exception:
            continue

    # Fallback: write to file and let the resident tkinter server own the clipboard
    try:
        CLIP_FILE.write_text(text, encoding="utf-8")
        _ensure_clip_server()
    except Exception:
        pass


def stop_clip_server():
    """Stop the resident clipboard server if running"""
    try:
        if CLIP_PID.exists():
            pid = int(CLIP_PID.read_text().strip())
            if platform.system() == "Windows":
                subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
            else:
                os.kill(pid, 15)
            CLIP_PID.unlink(missing_ok=True)
    except Exception:
        pass


# ============================================================
# Grouping / selection
# ============================================================

def get_provider_group(provider, model_id):
    """Determine which filter group a model belongs to"""
    if provider == "nvidia":
        return "NVIDIA Direct"
    if provider == "google":
        return "Google Direct"
    if provider == "github-copilot":
        return "GitHub Copilot"
    if provider == "xai-oauth":
        return "XAI (OAuth)"
    if provider == "opencode":
        return "OpenCode Proxy"
    if provider == "opencode-go":
        return "OpenCode Go"
    if provider == "ollama":
        return "Ollama (Local)"
    if provider in ("vast-coder", "vast-on-demand"):
        return "Vast.ai"
    if provider == "hermes":
        return "Hermes"
    if provider == "openrouter":
        mid = model_id.lower()
        if mid.endswith(":free"):
            return "OpenRouter (Free)"
        if "openai" in mid or "gpt-" in mid or mid.startswith("~openai"):
            return "OpenRouter (OpenAI)"
        if "google" in mid or "gemini" in mid or "paligemma" in mid:
            return "OpenRouter (Google)"
        if "x-ai" in mid or "grok" in mid:
            return "OpenRouter (XAI)"
        if "nvidia" in mid or "nemotron" in mid:
            return "OpenRouter (NVIDIA)"
        return "OpenRouter (Other)"
    return "Other"


def get_groups(models=None):
    """Filter groups present in the list, in display order"""
    if models is None:
        models = load_models()
    used = {get_provider_group(p, m) for p, m, *_ in models}
    ordered = [g for g in GROUP_ORDER if g in used]
    ordered.extend(sorted(used - set(ordered)))
    return ordered


def _api_get(path, params=None):
    """GET autenticado no servidor local do OpenCode. Retorna a resposta JSON ou None."""
    endpoint = _service_endpoint()
    if not endpoint:
        return None
    base, password, user = endpoint
    url = f"{base}{path}"
    if params:
        url += "?" + urlencode(params)
    try:
        return _http_get_json(url, user, password, timeout=5)
    except Exception:
        return None


def get_active_models():
    """Modelos em uso AGORA (id 'provider/model' das sessoes com status running)."""
    payload = _api_get("/api/session/active")
    active = (payload or {}).get("data") or {}
    if not active:
        return set()

    ids = list(active.keys())
    mapping = {}

    # A lista de sessoes ja traz o modelo; normalmente cobre todos os ativos.
    sessions = (_api_get("/api/session", {"limit": str(max(50, len(ids)))}) or {}).get("data") or []
    for session in sessions:
        model = session.get("model") or {}
        sid = session.get("id")
        if sid and model.get("providerID") and model.get("id"):
            mapping[sid] = f"{model['providerID']}/{model['id']}"

    # Fallback individual para sessoes ativas fora da primeira pagina.
    for sid in ids:
        if sid in mapping:
            continue
        session = (_api_get(f"/api/session/{quote(str(sid), safe='')}") or {}).get("data") or {}
        model = session.get("model") or {}
        if model.get("providerID") and model.get("id"):
            mapping[sid] = f"{model['providerID']}/{model['id']}"

    return {mapping[sid] for sid in ids if sid in mapping}


def get_most_available_model(force_refresh=False):
    """Find the most stable FREE model available for consumption"""
    models = load_models(force_refresh=force_refresh)
    free_models = [m for m in models if _is_free(m[5])]
    if not free_models:
        return None
    free_models.sort(key=lambda x: (-x[6], x[1]))
    provider, model_id, name, size, mtype, cost, score = free_models[0]
    return {
        "provider": provider,
        "model_id": model_id,
        "full_id": f"{provider}/{model_id}",
        "name": name,
        "score": score,
        "cost": cost,
    }


# Fine-tunes de nicho que nao servem para uso geral do Hermes (regex, case-insensitive).
NICHE_MODEL_PATTERNS = re.compile(
    r"persona|trailer3d|trading|sentiment|laya|whisper|embed|moondream|vision|rerank|guard|safety|coder-trailer",
    re.IGNORECASE,
)
# Familias generalistas preferidas (ordem de preferencia por peso).
GENERALIST_HINTS = ("llama", "qwen", "gemma", "mistral", "phi", "deepseek", "mixtral", "command-r")


def _generalist_rank(provider, model_id):
    """0 = fine-tune de nicho (evitar); quanto maior, mais generalista preferido."""
    name = model_id.lower()
    if NICHE_MODEL_PATTERNS.search(name):
        return 0
    for i, hint in enumerate(GENERALIST_HINTS):
        if hint in name:
            return len(GENERALIST_HINTS) - i + 1
    return 1  # desconhecido, mas nao e de nicho


def get_openai_usable_candidates(force_refresh=False, scope="any"):
    """Lista ordenada de modelos FREE consumiveis via OpenAI-compatible
    (generalistas primeiro). Cada item: dict com base_url/api_key/model."""
    models = load_models(force_refresh=force_refresh)
    candidates = []
    for provider, model_id, name, size, mtype, cost, score in models:
        if not _is_free(cost):
            continue
        if scope == "cloud" and provider == "ollama":
            continue
        if scope == "local" and provider != "ollama":
            continue
        meta = _openai_meta.get(f"{provider}/{model_id}")
        if not meta or not meta.get("base_url"):
            continue
        # Roteadores dinamicos podem cair em modelo PAGO: exclui.
        # Cobre "openrouter/auto", "openrouter/free", "openrouter/router" e
        # variantes com sufixo (":free", ".v2"). O sufixo ":free" de um modelo
        # real (ex.: "deepseek/deepseek-chat:free") NAO e excluido.
        low = model_id.lower()
        seg = low.split("/")[-1].split(":")[0].split(".")[0]
        if re.search(r"(^|/)(auto|router)(:|$|\.)", low) or seg in ("auto", "free", "router"):
            continue
        # consumivel de verdade: precisa de chave, exceto provedores locais (ollama) que dispensam
        if not meta.get("api_key") and provider != "ollama":
            continue
        gen = _generalist_rank(provider, model_id)
        candidates.append({
            "provider": provider,
            "model_id": model_id,
            "full_id": f"{provider}/{model_id}",
            "name": name,
            "score": score,
            "cost": cost,
            "base_url": meta["base_url"],
            "api_key": meta.get("api_key", ""),
            "model": meta["model"],
            "generalist": gen,
        })

    def rank(item):
        return (-item["generalist"], -item["score"], item["provider"])

    candidates.sort(key=rank)
    return candidates


def get_best_openai_usable(force_refresh=False, prefer_local=False, scope="any"):
    """Melhor modelo FREE que o Hermes (e qualquer cliente OpenAI-compatible)
    consegue consumir: retorna base_url + api_key + model do provedor real.

    Exclui Copilot (OAuth preso ao OpenCode) e o proxy 'opencode'.
    Despreza fine-tunes de nicho e prefere familias generalistas.
    scope: "any" (default) | "cloud" (so nuvem, nunca ollama) | "local" (so ollama).
    prefer_local prioriza Ollama local (ignorado quando scope="cloud").
    """
    models = load_models(force_refresh=force_refresh)
    candidates = []
    for provider, model_id, name, size, mtype, cost, score in models:
        if not _is_free(cost):
            continue
        if scope == "cloud" and provider == "ollama":
            continue
        if scope == "local" and provider != "ollama":
            continue
        meta = _openai_meta.get(f"{provider}/{model_id}")
        if not meta or not meta.get("base_url"):
            continue
        # consumivel de verdade: precisa de chave, exceto provedores locais (ollama) que dispensam
        if not meta.get("api_key") and provider != "ollama":
            continue
        gen = _generalist_rank(provider, model_id)
        candidates.append((provider, model_id, name, cost, score, meta, gen))

    # descarta fine-tunes de nicho quando houver qualquer generalista disponivel
    generalists = [c for c in candidates if c[6] > 0]
    pool = generalists or candidates
    if not pool:
        return None

    def rank(item):
        provider, _mid, _name, _cost, score, _meta, gen = item
        local_bonus = 1 if (prefer_local and provider == "ollama" and scope != "cloud") else 0
        return (-local_bonus, -gen, -score, provider)

    pool.sort(key=rank)
    provider, model_id, name, cost, score, meta, gen = pool[0]
    return {
        "provider": provider,
        "model_id": model_id,
        "full_id": f"{provider}/{model_id}",
        "name": name,
        "score": score,
        "cost": cost,
        "base_url": meta["base_url"],
        "api_key": meta.get("api_key", ""),
        "model": meta["model"],
    }
