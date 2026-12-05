#!/usr/bin/env python3
"""
Sinaleira de IA - CLI Version
Shows all available AI models from OpenCode API ordered by stability
Works on Windows, Linux, and macOS
"""
import json
import sys
import platform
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

    # ===== OPENAI via GITHUB COPILOT =====
    ("github-copilot", "gpt-5.3-codex", "GPT-5.3 Codex (Copilot)", "?", "Code", "FREE (with Copilot)", 70),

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
    try:
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH) as f:
                config = json.load(f)
            model_cfg = config.get("model", {})
            provider = model_cfg.get("provider", "")
            model = model_cfg.get("model", "")
            return f"{provider}/{model}" if provider and model else None
    except:
        pass
    return None


def set_default_model(provider, model_id):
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


def get_provider_group(provider, model_id):
    if provider == "nvidia":
        return "NVIDIA Direct"
    elif provider == "opencode":
        return "OpenCode Proxy"
    elif provider == "github-copilot":
        return "GitHub Copilot"
    elif provider == "opencode-go":
        return "OpenCode Go"
    elif provider == "openrouter":
        if "openai" in model_id.lower() or "gpt-" in model_id.lower() or "~openai" in model_id.lower():
            return "OpenRouter (OpenAI)"
        elif "google" in model_id.lower() or "gemini" in model_id.lower() or "paligemma" in model_id.lower():
            return "OpenRouter (Google)"
        elif "x-ai" in model_id.lower() or "grok" in model_id.lower():
            return "OpenRouter (XAI)"
        elif ":free" in model_id:
            return "OpenRouter (Free)"
        elif "nvidia" in model_id.lower() or "nemotron" in model_id.lower():
            return "OpenRouter (NVIDIA)"
        else:
            return "OpenRouter (Other)"
    return "Other"


def print_table(filter_group=None):
    print("\n" + "=" * 120)
    print(f"{'#':>2}  {'Provider':<16} {'Model':<38} {'Size':>8} {'Type':<14} {'Cost / Balance':<35} {'Stability':<10}")
    print("=" * 120)
    
    displayed = 0
    for i, (provider, model_id, name, size, mtype, cost, score) in enumerate(MODELS, 1):
        group = get_provider_group(provider, model_id)
        if filter_group and filter_group != "All" and group != filter_group:
            continue
        
        displayed += 1
        
        bar_len = score // 5
        bar = "█" * bar_len + "░" * (20 - bar_len)
        if score >= 80:
            color_start, color_end = "\033[92m", "\033[0m"
        elif score >= 60:
            color_start, color_end = "\033[93m", "\033[0m"
        elif score >= 40:
            color_start, color_end = "\033[33m", "\033[0m"
        else:
            color_start, color_end = "\033[91m", "\033[0m"
        
        current_default = get_current_default()
        default_mark = " ✓" if current_default == f"{provider}/{model_id}" else ""
        free_tag = " ✓ FREE" if "FREE" in cost else ""
        display_name = name[:38] + "…" if len(name) > 38 else name
        
        print(f"{displayed:>2}  {provider:<16} {display_name:<38} {size:>8} {mtype:<14} {cost:<35} {color_start}{bar} {score}/100{color_end}{free_tag}{default_mark}")
    
    print("=" * 120)
    print(f"\nShowing: {displayed} / {len(MODELS)} models | Filter: {filter_group or 'All'}")
    print("Green=High stability | Yellow=Medium | Orange=Low | Red=Very Low (rate limited)")
    print("✓ = Current default | ✓ FREE = No cost")


def set_default_cmd(provider, model_id):
    success, msg = set_default_model(provider, model_id)
    if success:
        print(f"\n✅ {msg}")
    else:
        print(f"\n❌ {msg}")
    sys.exit(0 if success else 1)


def print_best_model():
    """Show the most stable FREE model available"""
    # Filter only FREE models, sorted by stability (highest first)
    free_models = [m for m in MODELS if "FREE" in m[5]]
    if not free_models:
        print("No FREE models found.")
        return
    
    # Sort by stability score (descending)
    free_models.sort(key=lambda x: x[6], reverse=True)
    
    print("\n" + "=" * 60)
    print("🏆 MELHOR MODELO FREE DISPONÍVEL")
    print("=" * 60)
    
    for i, (provider, model_id, name, size, mtype, cost, score) in enumerate(free_models[:5], 1):
        bar_len = score // 5
        bar = "█" * bar_len + "░" * (20 - bar_len)
        if score >= 80:
            color_start, color_end = "\033[92m", "\033[0m"
        elif score >= 60:
            color_start, color_end = "\033[93m", "\033[0m"
        else:
            color_start, color_end = "\033[91m", "\033[0m"
        
        marker = " ← RECOMENDADO" if i == 1 else ""
        print(f"{i}. {name} ({size})")
        print(f"   ID: {provider}/{model_id}")
        print(f"   Estabilidade: {color_start}{bar} {score}/100{color_end}{marker}")
        print()
    
    # Best model ID for copying
    best = free_models[0]
    provider, model_id, name, size, mtype, cost, score = best
    full_id = f"{provider}/{model_id}"
    
    print(f"📋 ID para copiar: {full_id}")
    print(f"   (Cole no config do OpenCode para usar)")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "set" and len(sys.argv) >= 4:
            set_default_cmd(sys.argv[2], sys.argv[3])
        elif sys.argv[1] == "filter" and len(sys.argv) >= 3:
            print_table(sys.argv[2])
        elif sys.argv[1] == "groups":
            groups = set(get_provider_group(p, m) for p, m, *_ in MODELS)
            print("Available filter groups:")
            for g in sorted(groups):
                count = sum(1 for p, m, *_ in MODELS if get_provider_group(p, m) == g)
                print(f"  {g} ({count} models)")
        elif sys.argv[1] == "best":
            print_best_model()
        else:
            print("Usage:")
            print("  python3 sinaleira_cli.py                    # Show all models")
            print("  python3 sinaleira_cli.py filter <group>     # Filter by group")
            print("  python3 sinaleira_cli.py groups             # List filter groups")
            print("  python3 sinaleira_cli.py best               # Show best FREE model")
            print("  python3 sinaleira_cli.py set <provider> <model_id>  # Set default")
    else:
        print_table()