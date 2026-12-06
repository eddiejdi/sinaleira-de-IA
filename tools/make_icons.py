#!/usr/bin/env python3
"""
Gera os icones do app (PNG em varios tamanhos + SVG escalavel).

    python3 tools/make_icons.py

Saida: assets/icons/sinaleira-de-IA-<tamanho>.png  e  assets/icons/sinaleira-de-IA.svg

O desenho e o mesmo do icone da bandeja (circulo verde + "S" branco), entao
menu, area de trabalho e bandeja ficam visualmente iguais.
"""
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets" / "icons"
SIZES = (16, 24, 32, 48, 64, 128, 256)

GREEN = (76, 175, 80, 255)      # #4CAF50
GREEN_DARK = (56, 142, 60, 255)  # #388E3C
WHITE = (255, 255, 255, 255)

FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
)


def find_font():
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return path
    return None


def render(size: int, font_path):
    scale = 4  # superamostragem para bordas suaves
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # anel escuro + disco verde
    margin = max(1, int(s * 0.03))
    draw.ellipse([margin, margin, s - margin, s - margin], fill=GREEN_DARK)
    ring = max(1, int(s * 0.06))
    draw.ellipse([margin + ring, margin + ring, s - margin - ring, s - margin - ring], fill=GREEN)

    font = None
    if font_path:
        try:
            font = ImageFont.truetype(font_path, int(s * 0.58))
        except Exception:
            font = None
    if font is None:
        font = ImageFont.load_default()
    draw.text((s / 2, s / 2), "S", fill=WHITE, font=font, anchor="mm")

    return img.resize((size, size), Image.LANCZOS)


def svg_scalable() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
  <circle cx="128" cy="128" r="120" fill="#388E3C"/>
  <circle cx="128" cy="128" r="105" fill="#4CAF50"/>
  <text x="128" y="128" text-anchor="middle" dominant-baseline="central"
        font-family="DejaVu Sans, Verdana, Helvetica, sans-serif" font-size="150"
        font-weight="bold" fill="#FFFFFF">S</text>
</svg>
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    font_path = find_font()
    for size in SIZES:
        path = OUT / f"sinaleira-de-IA-{size}.png"
        render(size, font_path).save(path)
        print(f"gerado: {path}")
    svg = OUT / "sinaleira-de-IA.svg"
    svg.write_text(svg_scalable(), encoding="utf-8")
    print(f"gerado: {svg}")


if __name__ == "__main__":
    main()
