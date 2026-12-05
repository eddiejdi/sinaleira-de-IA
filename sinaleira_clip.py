#!/usr/bin/env python3
"""
Sinaleira de IA - Servidor de clipboard (fallback X11 sem xclip/xsel)
Fica residente, observa um arquivo de texto e mantem o clipboard do X11
sincronizado com o conteudo dele. O processo precisa continuar vivo porque
no X11 quem copia "possui" a selecao e precisa servi-la aos outros apps.
"""
import sys
import tkinter as tk
from pathlib import Path


def main():
    if len(sys.argv) < 2:
        sys.exit(1)
    path = Path(sys.argv[1])

    root = tk.Tk()
    root.withdraw()
    state = {"last": None}

    def tick():
        try:
            text = path.read_text(encoding="utf-8")
        except Exception:
            text = None
        if text is not None and text != state["last"]:
            state["last"] = text
            try:
                root.clipboard_clear()
                root.clipboard_append(text)
                root.update()
            except Exception:
                pass
        root.after(250, tick)

    root.after(200, tick)
    root.mainloop()


if __name__ == "__main__":
    main()
