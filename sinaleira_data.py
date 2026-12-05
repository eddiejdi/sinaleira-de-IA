#!/usr/bin/env python3
"""
Sinaleira de IA - Dados e utilitarios compartilhados
Lista de modelos, leitura/escrita de config do OpenCode, clipboard.
"""
import json
import os
import sys
import time
import platform
import tempfile
import subprocess
from pathlib import Path

# ============================================================
# MODEL DATA - Ordered by stability within each provider group
# Format: (provider, model_id, display_name, size, type, cost_status, stability_score)
# ============================================================

MODELS = [
    # ===== NVIDIA DIRECT (Official API) - HIGHEST STABILITY =====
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

PROVIDER_INFO = {
    "nvidia": "NVIDIA Direct",
    "openrouter": "OpenRouter",
    "opencode": "OpenCode Proxy",
    "github-copilot": "GitHub Copilot",
    "opencode-go": "OpenCode Go",
}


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


def get_provider_group(provider, model_id):
    """Determine which filter group a model belongs to"""
    if provider == "nvidia":
        return "NVIDIA Direct"
    elif provider == "opencode":
        return "OpenCode Proxy"
    elif provider == "github-copilot":
        return "GitHub Copilot"
    elif provider == "opencode-go":
        return "OpenCode Go"
    elif provider == "openrouter":
        mid = model_id.lower()
        if "openai" in mid or "gpt-" in mid or mid.startswith("~openai"):
            return "OpenRouter (OpenAI)"
        elif "google" in mid or "gemini" in mid or "paligemma" in mid:
            return "OpenRouter (Google)"
        elif "x-ai" in mid or "grok" in mid:
            return "OpenRouter (XAI)"
        elif ":free" in mid:
            return "OpenRouter (Free)"
        elif "nvidia" in mid or "nemotron" in mid:
            return "OpenRouter (NVIDIA)"
        else:
            return "OpenRouter (Other)"
    return "Other"


def get_most_available_model():
    """Find the most stable FREE model available for consumption"""
    free_models = [m for m in MODELS if "FREE" in m[5]]
    if not free_models:
        return None
    free_models.sort(key=lambda x: x[6], reverse=True)
    provider, model_id, name, size, mtype, cost, score = free_models[0]
    return {
        "provider": provider,
        "model_id": model_id,
        "full_id": f"{provider}/{model_id}",
        "name": name,
        "score": score,
    }
