#!/usr/bin/env python3
"""
Sinaleira de IA - GUI (janela tkinter)
Executado em processo separado para nao conflitar com o icone da bandeja.
A lista de modelos e consultada online na API do OpenCode.
"""
import tkinter as tk
from tkinter import ttk, messagebox

from sinaleira_data import (
    load_models,
    get_models_status,
    get_groups,
    get_current_default,
    set_default_model,
    copy_to_clipboard,
    get_provider_group,
    get_most_available_model,
    get_active_models,
)


class ModelWindow:
    def __init__(self, root):
        self.root = root
        self.sort_reverse = True
        self.models = []
        self.all_items = []
        self.row_items = {}
        self.active_models = set()
        self.source_text = ""
        self.setup_window()
        self.build_ui()
        self.root.after(10000, self._poll_active)

    def setup_window(self):
        self.root.title("Sinaleira de IA - Modelos Disponíveis")
        self.root.minsize(950, 550)

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        w = min(1320, max(950, screen_w - 120))
        h = min(740, max(550, screen_h - 160))
        x = max(0, (screen_w // 2) - (w // 2))
        y = max(0, (screen_h // 2) - (h // 2))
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
        self.filter_combo = ttk.Combobox(
            toolbar, textvariable=self.filter_var, width=28, state="readonly",
            values=["Todos"])
        self.filter_combo.pack(side=tk.LEFT, padx=5)
        self.filter_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filter())

        ttk.Button(toolbar, text="🔄 Atualizar", command=self.refresh).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="❌ Fechar", command=self.on_close).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="📋 Copiar Mais Disponível", command=self.copy_best).pack(side=tk.RIGHT, padx=5)

        columns = ("#", "Provedor", "Modelo", "Tamanho", "Tipo", "Custo / Saldo",
                   "Estabilidade", "Padrão", "Em Uso")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings", selectmode="browse")

        col_widths = {"#": 40, "Provedor": 130, "Modelo": 260, "Tamanho": 65,
                      "Tipo": 110, "Custo / Saldo": 245, "Estabilidade": 125, "Padrão": 58,
                      "Em Uso": 80}
        col_anchors = {"#": tk.CENTER, "Provedor": tk.CENTER, "Modelo": tk.W, "Tamanho": tk.CENTER,
                       "Tipo": tk.CENTER, "Custo / Saldo": tk.W, "Estabilidade": tk.CENTER,
                       "Padrão": tk.CENTER, "Em Uso": tk.CENTER}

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

        self.status_var = tk.StringVar(value="Carregando modelos...")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=5)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=(0, 10))

        self.populate_tree()

    def populate_tree(self, force_refresh=False):
        self.root.configure(cursor="watch")
        self.status_var.set("Consultando modelos no OpenCode...")
        self.root.update_idletasks()

        try:
            self.models = load_models(force_refresh=force_refresh)
        finally:
            self.root.configure(cursor="")

        self.all_items = []
        for provider, model_id, name, size, mtype, cost, score in self.models:
            self.all_items.append({
                'provider': provider, 'model_id': model_id, 'name': name,
                'size': size, 'type': mtype, 'cost': cost, 'score': score,
                'group': get_provider_group(provider, model_id),
            })

        groups = get_groups(self.models)
        self.filter_combo.configure(values=["Todos"] + groups)
        if self.filter_var.get() not in (["Todos"] + groups):
            self.filter_var.set("Todos")

        status = get_models_status()
        source = status.get("source")
        if source == "online":
            self.source_text = f"Fonte: online ({status.get('count', 0)} modelos)"
        elif source == "cache":
            self.source_text = f"Fonte: cache local ({status.get('count', 0)} modelos)"
        else:
            self.source_text = f"Fonte: lista embutida ({status.get('count', 0)} modelos)"
            if status.get("error"):
                self.source_text += f" - {status['error']}"

        self.active_models = get_active_models()
        self.apply_filter()

    def _tag_for_score(self, score):
        if score >= 80:
            return "high"
        if score >= 60:
            return "medium"
        if score >= 40:
            return "low"
        return "verylow"

    def apply_filter(self):
        filter_val = self.filter_var.get()
        self.tree.delete(*self.tree.get_children())
        self.row_items = {}
        current_default = get_current_default()
        visible = 0

        for item_data in self.all_items:
            if filter_val != "Todos" and filter_val != item_data['group']:
                continue

            visible += 1
            provider, model_id = item_data['provider'], item_data['model_id']
            score = item_data['score']
            bar_len = score // 5
            bar = "█" * bar_len + "░" * (20 - bar_len)
            is_default = "✓" if current_default == f"{provider}/{model_id}" else ""
            is_active = f"{provider}/{model_id}" in self.active_models
            tag = "active" if is_active else self._tag_for_score(score)

            item_id = self.tree.insert("", tk.END, values=(
                visible, provider, item_data['name'], item_data['size'],
                item_data['type'], item_data['cost'], f"{bar} {score}/100", is_default,
                "▶ AGORA" if is_active else ""
            ), tags=(tag, model_id, provider, item_data['group']))

            self.row_items[item_id] = {
                'provider': provider,
                'model_id': model_id,
                'group': item_data['group'],
                'base_tag': self._tag_for_score(score),
            }

        self.tree.tag_configure("high", background="#E8F5E9")
        self.tree.tag_configure("medium", background="#FFF3E0")
        self.tree.tag_configure("low", background="#FBE9E7")
        self.tree.tag_configure("verylow", background="#FCE4EC")
        self.tree.tag_configure("active", background="#B3E5FC", font=('DejaVu Sans', 10, 'bold'))

        self.status_var.set(
            f"Mostrando: {visible} / {len(self.all_items)} modelos | Filtro: {filter_val} | "
            f"{self.source_text} | Azul = em uso agora | Duplo clique=Copiar ID")

    def _apply_active_styles(self):
        """Repinta as linhas ja exibidas sem recriar a tabela."""
        for item_id, info in self.row_items.items():
            full_id = f"{info['provider']}/{info['model_id']}"
            is_active = full_id in self.active_models
            tag = "active" if is_active else info['base_tag']
            values = list(self.tree.item(item_id, "values"))
            if len(values) >= 9:
                values[8] = "▶ AGORA" if is_active else ""
            self.tree.item(item_id, values=values,
                           tags=(tag, info['model_id'], info['provider'], info['group']))

    def _poll_active(self):
        """Atualiza a cada 10s quais modelos estao em uso agora."""
        try:
            if self.root.winfo_exists():
                active = get_active_models()
                if active != self.active_models:
                    self.active_models = active
                    self._apply_active_styles()
        except Exception:
            pass
        try:
            self.root.after(10000, self._poll_active)
        except Exception:
            pass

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
        self.status_var.set("Consultando modelo mais disponível...")
        self.root.update_idletasks()
        best = get_most_available_model(force_refresh=True)
        if best:
            copy_to_clipboard(best["full_id"])
            self.status_var.set(f"Copiado (melhor FREE): {best['full_id']}  [{best['name']} {best['score']}/100]")

    def _selected(self):
        selection = self.tree.selection()
        if not selection:
            return None
        tags = self.tree.item(selection[0])['tags']
        if len(tags) < 3:
            return None
        return tags[2], tags[1]  # provider, model_id

    def copy_model_id(self):
        selected = self._selected()
        if selected:
            provider, model_id = selected
            full_id = f"{provider}/{model_id}"
            copy_to_clipboard(full_id)
            self.status_var.set(f"Copiado: {full_id}")

    def set_as_default(self):
        selected = self._selected()
        if selected:
            provider, model_id = selected
            success, msg = set_default_model(provider, model_id)
            if success:
                self.status_var.set(msg)
                messagebox.showinfo("Sucesso", msg, parent=self.root)
                self.populate_tree()
            else:
                messagebox.showerror("Erro", msg, parent=self.root)

    def show_details(self):
        selected = self._selected()
        if not selected:
            return
        provider, model_id = selected

        model_data = None
        for m in self.models:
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
        self.populate_tree(force_refresh=True)

    def on_close(self):
        self.root.destroy()


def main():
    root = tk.Tk()
    ModelWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
