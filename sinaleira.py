#!/usr/bin/env python3
"""
Sinaleira de IA - Icone da bandeja do sistema (pystray)
A GUI roda em processo separado (sinaleira_gui.py) para evitar conflito
de dois Tkinter no mesmo processo, que quebra o menu no X11/Cinnamon.
Works on Windows, Linux, and macOS.
"""
import os
import sys
import platform
import tempfile
import subprocess
import threading
from pathlib import Path

import pystray
from PIL import Image, ImageDraw, ImageFont

from sinaleira_data import (
    get_most_available_model,
    copy_to_clipboard,
    stop_clip_server,
)

HERE = Path(__file__).resolve().parent
GUI_SCRIPT = HERE / "sinaleira_gui.py"
PID_FILE = Path(tempfile.gettempdir()) / "sinaleira_de_ia_gui.pid"


def create_tray_icon():
    """Create tray icon image (letter S on green circle)"""
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, 60, 60], fill=(76, 175, 80, 255))
    try:
        if platform.system() == "Windows":
            font_path = "C:/Windows/Fonts/arialbd.ttf"
        elif platform.system() == "Darwin":
            font_path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
        else:
            font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        font = ImageFont.truetype(font_path, 36)
    except Exception:
        font = ImageFont.load_default()
    draw.text((32, 32), "S", fill=(255, 255, 255, 255), font=font, anchor="mm")
    return img


def _gui_pid_alive():
    """Return True if a GUI process from a previous launch is still running"""
    try:
        if not PID_FILE.exists():
            return False
        pid = int(PID_FILE.read_text().strip())
    except Exception:
        return False
    if platform.system() == "Windows":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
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


def open_gui(icon=None, item=None):
    """Launch the GUI in a separate process (single instance)"""
    if _gui_pid_alive():
        return
    try:
        kwargs = {}
        if platform.system() == "Windows":
            kwargs["creationflags"] = 0x00000008 | 0x08000000  # DETACHED_PROCESS | CREATE_NO_WINDOW
        else:
            kwargs["start_new_session"] = True
        proc = subprocess.Popen([sys.executable, str(GUI_SCRIPT)], **kwargs)
        try:
            PID_FILE.write_text(str(proc.pid))
        except Exception:
            pass
    except Exception:
        pass


def copy_best_model(icon=None, item=None):
    """Copy the most stable FREE model ID to clipboard"""
    best = get_most_available_model(force_refresh=True)
    if not best:
        return
    copy_to_clipboard(best["full_id"])
    try:
        icon.notify(best["full_id"], f"Melhor FREE: {best['name']} ({best['score']}/100)")
    except Exception:
        pass


def quit_app(icon=None, item=None):
    """Quit the application completely (icon + GUI if open)"""
    # Try to also close GUI process if running
    try:
        if PID_FILE.exists():
            pid = int(PID_FILE.read_text().strip())
            if platform.system() == "Windows":
                subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
            else:
                os.kill(pid, 15)
            PID_FILE.unlink(missing_ok=True)
    except Exception:
        pass
    stop_clip_server()
    icon.stop()


def build_menu():
    return pystray.Menu(
        pystray.MenuItem("🤖 Mostrar Sinaleira de IA", open_gui, default=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("📋 Copiar Mais Disponível", copy_best_model),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("❌ Fechar", quit_app),
    )


def start_http_server():
    """Sobe o endpoint HTTP local (usado pelo homelab para escolher modelo FREE)."""
    try:
        from sinaleira_server import serve
        httpd = serve(block=False)
        return httpd
    except OSError as exc:
        print(f"[sinaleira] endpoint HTTP nao iniciado: {exc}", flush=True)
    except Exception as exc:
        print(f"[sinaleira] endpoint HTTP falhou: {exc}", flush=True)
    return None


def main():
    start_http_server()
    icon = pystray.Icon(
        "sinaleira_de_ia",
        create_tray_icon(),
        "Sinaleira de IA - Modelos Disponíveis",
        build_menu(),
    )
    icon.run()


if __name__ == "__main__":
    main()
