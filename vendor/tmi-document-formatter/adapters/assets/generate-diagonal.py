#!/usr/bin/env python3
"""Rigenera adapters/assets/diagonal-accent.png a partire dai token (colori gold + primary).
Da rilanciare solo se tokens/design-tokens.json cambia i colori "gold" o "primary".
"""
import json
import os
import sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TOKENS_PATH = os.path.join(ROOT, "tokens", "design-tokens.json")

def hex_to_rgba(h, alpha=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)

def main():
    # Argomenti opzionali: [tokens.json] [output.png]. Default: token del repo ->
    # adapters/assets/diagonal-accent.png. Utile per rigenerare la diagonale per
    # un profilo token diverso o verso un percorso alternativo.
    tokens_path = sys.argv[1] if len(sys.argv) > 1 else TOKENS_PATH
    out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "diagonal-accent.png")
    with open(tokens_path, encoding="utf-8") as f:
        tokens = json.load(f)
    gold = tokens["colors"]["gold"]["hex"]
    primary = tokens["colors"]["primary"]["hex"]

    W, H = 1000, 600
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(W * 0.28, H), (W, H * 0.42), (W, H)], fill=hex_to_rgba(gold))
    d.polygon([(W * 0.46, H), (W, H * 0.62), (W, H)], fill=hex_to_rgba(primary))
    img.save(out_path)
    print(f"OK: {out_path}")

if __name__ == "__main__":
    main()
