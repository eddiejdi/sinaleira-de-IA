#!/usr/bin/env python3
"""
Sinaleira de IA - System Tray App
Shows all available AI models from OpenCode API ordered by stability
Works on Windows, Linux, and macOS
"""
import sys
import json
import threading
import platform
import tkinter as tk
from tkinter import ttk, messagebox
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

# Provider display names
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
    except:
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


def copy_to_clipboard(text):
    """Copy text to clipboard (cross-platform)"""
    import subprocess
    system = platform.system()
    
    if system == "Windows":
        subprocess.run(['clip'], input=text.encode('utf-16le'), capture_output=True)
    elif system == "Darwin":  # macOS
        subprocess.run(['pbcopy'], input=text.encode(), capture_output=True)
    else:  # Linux
        # Try wl-copy first (Wayland)
        result = subprocess.run(['wl-copy'], input=text.encode(), capture_output=True)
        if result.returncode != 0:
            # Fallback to xclip (X11)
            subprocess.run(['xclip', '-selection', 'clipboard'], input=text.encode(), capture_output=True)


def create_tray_icon():
    """Create tray icon image"""
    from PIL import Image, ImageDraw, ImageFont
    
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Green circle
    draw.ellipse([4, 4, 60, 60], fill=(76, 175, 80, 255))
    
    # Try to use a real font, fallback to default
    try:
        if platform.system() == "Windows":
            font_path = "C:/Windows/Fonts/arialbd.ttf"
        else:
            font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        font = ImageFont.truetype(font_path, 36)
    except:
        font = ImageFont.load_default()
    
    draw.text((32, 32), "S", fill=(255, 255, 255, 255), font=font, anchor="mm")
    return img


class ModelWindow:
    def __init__(self, root, tray_icon):
        self.root = root
        self.tray_icon = tray_icon
        self.sort_reverse = True
        self.setup_window()
        self.build_ui()
        
    def setup_window(self):
        self.root.title("Sinaleira de IA - Modelos Disponíveis")
        self.root.geometry("1100x700")
        self.root.minsize(950, 550)
        
        # Center on screen
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (1100 // 2)
        y = (self.root.winfo_screenheight() // 2) - (700 // 2)
        self.root.geometry(f"1100x700+{x}+{y}")
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
        # Style
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except:
            style.theme_use('default')
        style.configure("Treeview", rowheight=28, font=('DejaVu Sans', 10))
        style.configure("Treeview.Heading", font=('DejaVu Sans', 10, 'bold'))
        style.map("Treeview", background=[('selected', '#2196F3')])
        
    def build_ui(self):
        # Toolbar
        toolbar = ttk.Frame(self.root, padding=10)
        toolbar.pack(fill=tk.X)
        
        ttk.Label(toolbar, text="🤖 Sinaleira de IA - Modelos Disponíveis", 
                 font=('DejaVu Sans', 12, 'bold')).pack(side=tk.LEFT)
        
        # Provider filter
        ttk.Label(toolbar, text="Filtro:").pack(side=tk.LEFT, padx=(20,5))
        self.filter_var = tk.StringVar(value="Todos")
        filter_combo = ttk.Combobox(toolbar, textvariable=self.filter_var, width=28, state="readonly",
                                     values=["Todos", "NVIDIA Direct", "OpenRouter (OpenAI)", "OpenRouter (Google)", "OpenRouter (XAI)", "OpenRouter (NVIDIA)", "OpenRouter (Other)", "OpenCode Proxy", "GitHub Copilot", "OpenCode Go", "OpenRouter (Free)"])
        filter_combo.pack(side=tk.LEFT, padx=5)
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filter())
        
        ttk.Button(toolbar, text="🔄 Atualizar", command=self.refresh).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="❌ Fechar", command=self.on_close).pack(side=tk.RIGHT, padx=5)
        
        # Treeview with columns
        columns = ("#", "Provedor", "Modelo", "Tamanho", "Tipo", "Custo / Saldo", "Estabilidade", "Padrão")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings", selectmode="browse")
        
        col_widths = {"#": 40, "Provedor": 140, "Modelo": 300, "Tamanho": 70, 
                      "Tipo": 120, "Custo / Saldo": 320, "Estabilidade": 130, "Padrão": 70}
        col_anchors = {"#": tk.CENTER, "Provedor": tk.CENTER, "Modelo": tk.W, "Tamanho": tk.CENTER,
                       "Tipo": tk.CENTER, "Custo / Saldo": tk.W, "Estabilidade": tk.CENTER, "Padrão": tk.CENTER}
        
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_by_column(c))
            self.tree.column(col, width=col_widths.get(col, 100), anchor=col_anchors.get(col, tk.W), minwidth=50)
        
        # Scrollbars
        vsb = ttk.Scrollbar(self.root, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self.root, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10,0), pady=(0,10))
        vsb.pack(side=tk.LEFT, fill=tk.Y, pady=(0,10))
        hsb.pack(side=tk.BOTTOM, fill=tk.X, padx=(10,0))
        
        # Context menu
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="📋 Copiar ID do Modelo", command=self.copy_model_id)
        self.context_menu.add_command(label="🚀 Definir como Padrão", command=self.set_as_default)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="📝 Ver Detalhes", command=self.show_details)
        self.tree.bind("<Button-3>", self.show_context_menu)
        self.tree.bind("<Double-1>", lambda e: self.copy_model_id())
        
        # Status bar
        self.status_var = tk.StringVar(value="Pronto")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=5)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=(0,10))
        
        # Populate
        self.all_items = []
        self.populate_tree()
        
    def get_provider_group(self, provider, model_id):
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
    
    def populate_tree(self):
        self.tree.delete(*self.tree.get_children())
        self.all_items = []
        current_default = get_current_default()
        
        for i, (provider, model_id, name, size, mtype, cost, score) in enumerate(MODELS, 1):
            bar_len = score // 5
            bar = "█" * bar_len + "░" * (20 - bar_len)
            
            is_default = "✓" if current_default == f"{provider}/{model_id}" else ""
            
            if score >= 80:
                tag = "high"
            elif score >= 60:
                tag = "medium"
            elif score >= 40:
                tag = "low"
            else:
                tag = "verylow"
            
            free_tag = " ✓ FREE" if "FREE" in cost else ""
            display_cost = cost + free_tag
            
            provider_group = self.get_provider_group(provider, model_id)
            
            item_id = self.tree.insert("", tk.END, values=(
                i, provider, name, size, mtype, display_cost, f"{bar} {score}/100", is_default
            ), tags=(tag, model_id, provider, provider_group))
            
            self.all_items.append({
                'id': item_id,
                'provider': provider,
                'model_id': model_id,
                'name': name,
                'group': provider_group,
                'score': score
            })
        
        # Configure tags
        self.tree.tag_configure("high", background="#E8F5E9")
        self.tree.tag_configure("medium", background="#FFF3E0")
        self.tree.tag_configure("low", background="#FBE9E7")
        self.tree.tag_configure("verylow", background="#FCE4EC")
        
        self.apply_filter()
        self.status_var.set(f"Total: {len(MODELS)} modelos | Verde=Alta estabilidade | Amarelo=Média | Vermelho=Baixa | Duplo clique=Copiar ID | Clique direito=Definir Padrão")
        
    def apply_filter(self):
        filter_val = self.filter_var.get()
        self.tree.delete(*self.tree.get_children())
        
        visible = 0
        for item_data in self.all_items:
            if filter_val == "Todos" or filter_val == item_data['group']:
                visible += 1
                idx = visible
                model_data = next(m for m in MODELS if m[0] == item_data['provider'] and m[1] == item_data['model_id'])
                provider, model_id, name, size, mtype, cost, score = model_data
                
                bar_len = score // 5
                bar = "█" * bar_len + "░" * (20 - bar_len)
                current_default = get_current_default()
                is_default = "✓" if current_default == f"{provider}/{model_id}" else ""
                
                if score >= 80:
                    tag = "high"
                elif score >= 60:
                    tag = "medium"
                elif score >= 40:
                    tag = "low"
                else:
                    tag = "verylow"
                
                free_tag = " ✓ FREE" if "FREE" in cost else ""
                display_cost = cost + free_tag
                
                self.tree.insert("", tk.END, values=(
                    idx, provider, name, size, mtype, display_cost, f"{bar} {score}/100", is_default
                ), tags=(tag, model_id, provider, item_data['group']))
        
        self.status_var.set(f"Mostrando: {visible} / {len(MODELS)} modelos | Filtro: {filter_val}")
        
    def sort_by_column(self, col):
        if col == "Estabilidade":
            self.sort_reverse = not self.sort_reverse
            self.all_items.sort(key=lambda x: x['score'], reverse=self.sort_reverse)
        elif col == "Provedor":
            self.sort_reverse = not self.sort_reverse
            self.all_items.sort(key=lambda x: x['provider'], reverse=self.sort_reverse)
        elif col == "Modelo":
            self.sort_reverse = not self.sort_reverse
            self.all_items.sort(key=lambda x: x['name'].lower(), reverse=self.sort_reverse)
        self.apply_filter()
        
    def show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.tk_popup(event.x_root, event.y_root)
            
    def copy_model_id(self):
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            tags = item['tags']
            model_id = tags[1] if len(tags) > 1 else ""
            provider = tags[2] if len(tags) > 2 else ""
            full_id = f"{provider}/{model_id}"
            copy_to_clipboard(full_id)
            self.status_var.set(f"Copiado para a área de transferência: {full_id}")
            
    def set_as_default(self):
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            tags = item['tags']
            model_id = tags[1] if len(tags) > 1 else ""
            provider = tags[2] if len(tags) > 2 else ""
            success, msg = set_default_model(provider, model_id)
            if success:
                self.status_var.set(msg)
                messagebox.showinfo("Sucesso", msg, parent=self.root)
                self.populate_tree()
            else:
                messagebox.showerror("Erro", msg, parent=self.root)
                
    def show_details(self):
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            tags = item['tags']
            model_id = tags[1] if len(tags) > 1 else ""
            provider = tags[2] if len(tags) > 2 else ""
            
            model_data = None
            for m in MODELS:
                if m[0] == provider and m[1] == model_id:
                    model_data = m
                    break
            
            if model_data:
                provider, model_id, name, size, mtype, cost, score = model_data
                detail_win = tk.Toplevel(self.root)
                detail_win.title(f"Detalhes: {name}")
                detail_win.geometry("500x400")
                detail_win.transient(self.root)
                
                ttk.Label(detail_win, text=f"Modelo: {name}", font=('DejaVu Sans', 12, 'bold')).pack(pady=10)
                ttk.Label(detail_win, text=f"Provedor: {provider}").pack()
                ttk.Label(detail_win, text=f"ID: {provider}/{model_id}").pack()
                ttk.Label(detail_win, text=f"Tamanho: {size}").pack()
                ttk.Label(detail_win, text=f"Tipo: {mtype}").pack()
                ttk.Label(detail_win, text=f"Custo: {cost}").pack()
                
                bar_len = score // 5
                bar = "█" * bar_len + "░" * (20 - bar_len)
                color = "#4CAF50" if score >= 80 else "#FF9800" if score >= 60 else "#F44336"
                ttk.Label(detail_win, text=f"Estabilidade: {bar} {score}/100", foreground=color, 
                         font=('DejaVu Sans', 11)).pack(pady=10)
                
                ttk.Separator(detail_win, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=20, pady=10)
                
                btn_frame = ttk.Frame(detail_win)
                btn_frame.pack(pady=10)
                ttk.Button(btn_frame, text="📋 Copiar ID", 
                          command=lambda: [copy_to_clipboard(f"{provider}/{model_id}"), 
                                          self.status_var.set(f"Copiado: {provider}/{model_id}")]).pack(side=tk.LEFT, padx=5)
                ttk.Button(btn_frame, text="🚀 Definir como Padrão", 
                          command=lambda: [self.set_as_default(), detail_win.destroy()]).pack(side=tk.LEFT, padx=5)
                ttk.Button(btn_frame, text="Fechar", command=detail_win.destroy).pack(side=tk.LEFT, padx=5)
                
    def refresh(self):
        self.populate_tree()
        self.status_var.set("Atualizado")
        
    def on_close(self):
        self.root.withdraw()
        if self.tray_icon:
            try:
                self.tray_icon.notify("Sinaleira de IA", "Janela oculta. Clique no ícone da bandeja para mostrar.")
            except:
                pass


def get_most_available_model():
    """Find the most stable FREE model available for consumption"""
    # Filter only FREE models, sorted by stability (highest first)
    free_models = [m for m in MODELS if "FREE" in m[5]]
    if not free_models:
        return None
    
    # Sort by stability score (descending)
    free_models.sort(key=lambda x: x[6], reverse=True)
    
    # Return the top model
    best = free_models[0]
    provider, model_id, name, size, mtype, cost, score = best
    return {
        "provider": provider,
        "model_id": model_id,
        "full_id": f"{provider}/{model_id}",
        "name": name,
        "score": score
    }


def run_tray():
    """Main function - runs system tray icon and GUI window"""
    import pystray
    from PIL import Image
    
    # Create root window (hidden initially)
    root = tk.Tk()
    root.withdraw()
    
    window = [None]
    
    def show_window(icon=None, item=None):
        if window[0] is None or not window[0].root.winfo_exists():
            window[0] = ModelWindow(root, icon)
        else:
            window[0].root.deiconify()
            window[0].root.lift()
            window[0].root.focus_force()
            window[0].populate_tree()
    
    def copy_best_model(icon=None, item=None):
        """Copy the most stable FREE model ID to clipboard"""
        best = get_most_available_model()
        if best:
            copy_to_clipboard(best["full_id"])
            try:
                icon.notify(
                    f"ID copiado: {best['full_id']}",
                    f"Melhor modelo FREE: {best['name']} ({best['score']}/100)"
                )
            except:
                pass
    
    def quit_app(icon=None, item=None):
        """Quit the application completely"""
        icon.stop()
        root.quit()
        root.destroy()
    
    icon_img = create_tray_icon()
    
    menu = pystray.Menu(
        pystray.MenuItem("🤖 Mostrar Sinaleira de IA", show_window, default=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("📋 Copiar Mais Disponível", copy_best_model),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("❌ Fechar", quit_app)
    )
    
    icon = pystray.Icon("sinaleira_de_ia", icon_img, "Sinaleira de IA - Modelos Disponíveis", menu)
    
    def run_icon():
        icon.run()
    
    tray_thread = threading.Thread(target=run_icon, daemon=True)
    tray_thread.start()
    
    root.mainloop()


if __name__ == "__main__":
    run_tray()