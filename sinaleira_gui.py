#!/usr/bin/env python3
"""
Sinaleira de IA - GUI (janela tkinter)
Executado em processo separado para nao conflitar com o icone da bandeja.
"""
import tkinter as tk
from tkinter import ttk, messagebox

from sinaleira_data import (
    MODELS,
    get_current_default,
    set_default_model,
    copy_to_clipboard,
    get_provider_group,
    get_most_available_model,
)


class ModelWindow:
    def __init__(self, root):
        self.root = root
        self.sort_reverse = True
        self.setup_window()
        self.build_ui()

    def setup_window(self):
        self.root.title("Sinaleira de IA - Modelos Disponíveis")
        self.root.geometry("1100x700")
        self.root.minsize(950, 550)

        self.root.update_idletasks()
        w, h = 1100, 700
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        style = ttk.Style()
        try:
            style.theme_use('clam')
        except Exception:
            style.theme_use('default')
        style.configure("Treeview", rowheight=28, font=('DejaVu Sans', 10))
        style.configure("Treeview.Heading", font=('DejaVu Sans', 10, 'bold'))
        style.map("Treeview", background=[('selected', '#2196F3')])

    def build_ui(self):
        toolbar = ttk.Frame(self.root, padding=10)
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="🤖 Sinaleira de IA - Modelos Disponíveis",
                  font=('DejaVu Sans', 12, 'bold')).pack(side=tk.LEFT)

        ttk.Label(toolbar, text="Filtro:").pack(side=tk.LEFT, padx=(20, 5))
        self.filter_var = tk.StringVar(value="Todos")
        filter_combo = ttk.Combobox(
            toolbar, textvariable=self.filter_var, width=28, state="readonly",
            values=["Todos", "NVIDIA Direct", "OpenRouter (OpenAI)", "OpenRouter (Google)",
                    "OpenRouter (XAI)", "OpenRouter (NVIDIA)", "OpenRouter (Other)",
                    "OpenCode Proxy", "GitHub Copilot", "OpenCode Go", "OpenRouter (Free)"])
        filter_combo.pack(side=tk.LEFT, padx=5)
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filter())

        ttk.Button(toolbar, text="🔄 Atualizar", command=self.refresh).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="❌ Fechar", command=self.on_close).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="📋 Copiar Mais Disponível", command=self.copy_best).pack(side=tk.RIGHT, padx=5)

        columns = ("#", "Provedor", "Modelo", "Tamanho", "Tipo", "Custo / Saldo", "Estabilidade", "Padrão")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings", selectmode="browse")

        col_widths = {"#": 40, "Provedor": 140, "Modelo": 300, "Tamanho": 70,
                      "Tipo": 120, "Custo / Saldo": 320, "Estabilidade": 130, "Padrão": 70}
        col_anchors = {"#": tk.CENTER, "Provedor": tk.CENTER, "Modelo": tk.W, "Tamanho": tk.CENTER,
                       "Tipo": tk.CENTER, "Custo / Saldo": tk.W, "Estabilidade": tk.CENTER, "Padrão": tk.CENTER}

        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_by_column(c))
            self.tree.column(col, width=col_widths.get(col, 100), anchor=col_anchors.get(col, tk.W), minwidth=50)

        vsb = ttk.Scrollbar(self.root, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self.root, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=(0, 10))
        vsb.pack(side=tk.LEFT, fill=tk.Y, pady=(0, 10))
        hsb.pack(side=tk.BOTTOM, fill=tk.X, padx=(10, 0))

        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="📋 Copiar ID do Modelo", command=self.copy_model_id)
        self.context_menu.add_command(label="🚀 Definir como Padrão", command=self.set_as_default)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="📝 Ver Detalhes", command=self.show_details)
        self.tree.bind("<Button-3>", self.show_context_menu)
        self.tree.bind("<Double-1>", lambda e: self.copy_model_id())

        self.status_var = tk.StringVar(value="Pronto")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=5)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=(0, 10))

        self.all_items = []
        self.populate_tree()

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
            provider_group = get_provider_group(provider, model_id)

            item_id = self.tree.insert("", tk.END, values=(
                i, provider, name, size, mtype, display_cost, f"{bar} {score}/100", is_default
            ), tags=(tag, model_id, provider, provider_group))

            self.all_items.append({
                'id': item_id, 'provider': provider, 'model_id': model_id,
                'name': name, 'group': provider_group, 'score': score,
            })

        self.tree.tag_configure("high", background="#E8F5E9")
        self.tree.tag_configure("medium", background="#FFF3E0")
        self.tree.tag_configure("low", background="#FBE9E7")
        self.tree.tag_configure("verylow", background="#FCE4EC")

        self.apply_filter()
        self.status_var.set(
            f"Total: {len(MODELS)} modelos | Verde=Alta | Amarelo=Média | Vermelho=Baixa | "
            f"Duplo clique=Copiar ID | Clique direito=Definir Padrão")

    def apply_filter(self):
        filter_val = self.filter_var.get()
        self.tree.delete(*self.tree.get_children())
        visible = 0
        current_default = get_current_default()

        for item_data in self.all_items:
            if filter_val == "Todos" or filter_val == item_data['group']:
                visible += 1
                provider, model_id = item_data['provider'], item_data['model_id']
                name, size = item_data['name'], ""
                mtype, cost, score = "", "", item_data['score']
                for m in MODELS:
                    if m[0] == provider and m[1] == model_id:
                        _, _, name, size, mtype, cost, score = m
                        break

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

                self.tree.insert("", tk.END, values=(
                    visible, provider, name, size, mtype, display_cost, f"{bar} {score}/100", is_default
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

    def copy_best(self):
        """Copy the most stable FREE model ID"""
        best = get_most_available_model()
        if best:
            copy_to_clipboard(best["full_id"])
            self.status_var.set(f"Copiado (melhor FREE): {best['full_id']}  [{best['name']} {best['score']}/100]")

    def copy_model_id(self):
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            tags = item['tags']
            model_id = tags[1] if len(tags) > 1 else ""
            provider = tags[2] if len(tags) > 2 else ""
            full_id = f"{provider}/{model_id}"
            copy_to_clipboard(full_id)
            self.status_var.set(f"Copiado: {full_id}")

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
        if not selection:
            return
        item = self.tree.item(selection[0])
        tags = item['tags']
        model_id = tags[1] if len(tags) > 1 else ""
        provider = tags[2] if len(tags) > 2 else ""

        model_data = None
        for m in MODELS:
            if m[0] == provider and m[1] == model_id:
                model_data = m
                break
        if not model_data:
            return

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
        self.root.destroy()


def main():
    root = tk.Tk()
    ModelWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
