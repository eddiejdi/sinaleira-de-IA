#!/usr/bin/env python3
"""
Sinaleira de IA - CLI Version
Shows all available AI models from OpenCode API ordered by stability
Works on Windows, Linux, and macOS.

A lista e consultada ONLINE na API do OpenCode (com cache/fallback),
sempre pela mesma fonte usada pelo app (sinaleira_data.py).
"""
import sys

from sinaleira_data import (
    load_models,
    get_models_status,
    get_current_default,
    set_default_model,
    get_provider_group,
    get_groups,
    get_most_available_model,
)

FILTER_COLORS = (
    (80, "\033[92m"),
    (60, "\033[93m"),
    (40, "\033[33m"),
    (0, "\033[91m"),
)


def _color_for(score):
    for threshold, color in FILTER_COLORS:
        if score >= threshold:
            return color
    return "\033[91m"


def print_table(filter_group=None):
    models = load_models()
    print("\n" + "=" * 120)
    print(f"{'#':>2}  {'Provider':<16} {'Model':<38} {'Size':>8} {'Type':<14} {'Cost / Balance':<35} {'Stability':<10}")
    print("=" * 120)

    displayed = 0
    current_default = get_current_default()

    for provider, model_id, name, size, mtype, cost, score in models:
        group = get_provider_group(provider, model_id)
        if filter_group and filter_group != "All" and group != filter_group:
            continue

        displayed += 1
        bar_len = score // 5
        bar = "█" * bar_len + "░" * (20 - bar_len)
        color_start = _color_for(score)
        color_end = "\033[0m"

        default_mark = " ✓" if current_default == f"{provider}/{model_id}" else ""
        display_name = name[:38] + "…" if len(name) > 38 else name

        print(f"{displayed:>2}  {provider:<16} {display_name:<38} {size:>8} {mtype:<14} {cost:<35} {color_start}{bar} {score}/100{color_end}{default_mark}")

    print("=" * 120)
    print(f"\nShowing: {displayed} / {len(models)} models | Filter: {filter_group or 'All'}")
    status = get_models_status()
    print(f"Fonte: {status.get('source')} | {status.get('url') or ''}")
    if status.get("error"):
        print(f"Aviso: {status['error']}")


def set_default_cmd(provider, model_id):
    success, msg = set_default_model(provider, model_id)
    print(f"\n{'✅' if success else '❌'} {msg}")
    sys.exit(0 if success else 1)


def print_best_model():
    """Show the most stable FREE model available"""
    models = load_models(force_refresh=True)
    free_models = [m for m in models if "FREE" in m[5]]
    if not free_models:
        print("No FREE models found.")
        return
    free_models.sort(key=lambda x: (-x[6], x[1]))

    print("\n" + "=" * 60)
    print("🏆 MELHOR MODELO FREE DISPONÍVEL")
    print("=" * 60)

    for i, (provider, model_id, name, size, mtype, cost, score) in enumerate(free_models[:5], 1):
        bar_len = score // 5
        bar = "█" * bar_len + "░" * (20 - bar_len)
        color_start = _color_for(score)
        color_end = "\033[0m"

        marker = " ← RECOMENDADO" if i == 1 else ""
        print(f"{i}. {name} ({size})")
        print(f"   ID: {provider}/{model_id}")
        print(f"   Estabilidade: {color_start}{bar} {score}/100{color_end}{marker}")
        print()

    best = get_most_available_model()
    if best:
        print(f"📋 ID para copiar: {best['full_id']}")
        print("   (Cole no config do OpenCode para usar)")


def print_groups():
    models = load_models()
    groups = get_groups(models)
    print("Available filter groups:")
    for g in groups:
        count = sum(1 for p, m, *_ in models if get_provider_group(p, m) == g)
        print(f"  {g} ({count} models)")

    status = get_models_status()
    print(f"\nTotal: {len(models)} models | Fonte: {status.get('source')}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "set" and len(sys.argv) >= 4:
            set_default_cmd(sys.argv[2], sys.argv[3])
        elif sys.argv[1] == "filter" and len(sys.argv) >= 3:
            print_table(sys.argv[2])
        elif sys.argv[1] == "groups":
            print_groups()
        elif sys.argv[1] == "best":
            print_best_model()
        elif sys.argv[1] == "serve":
            from sinaleira_server import serve
            print("Iniciando endpoint HTTP da Sinaleira de IA...")
            serve()
        else:
            print("Usage:")
            print("  python3 sinaleira_cli.py                    # Show all models")
            print("  python3 sinaleira_cli.py filter <group>     # Filter by group")
            print("  python3 sinaleira_cli.py groups             # List filter groups")
            print("  python3 sinaleira_cli.py best               # Show best FREE model")
            print("  python3 sinaleira_cli.py set <provider> <model_id>  # Set default")
    else:
        print_table()
