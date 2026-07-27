"""Gate di conformità brand per l'HTML generato — porting di checkHtml() in
code/tmi-document-formatter/scripts/preflight.js, con un fix: il regex
font-family qui cattura anche doppi apici e valori non quotati (l'originale
cattura solo 'font-family: \\'...\\'' single-quoted e perdeva il resto).

Exit 0 = OK, consegna permessa. Exit 1 = errori bloccanti, non copiare
l'output nella destinazione finale.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from theme import load_tokens

COLOR_RE = re.compile(r"#([0-9A-Fa-f]{6})\b")
FONT_RE = re.compile(r"""font-family:\s*['"]?([^'";,}\n]+)['"]?""")
SVG_RE = re.compile(r"<svg\b.*?</svg>", re.DOTALL)


def check_colors_fonts(html: str, tokens: dict) -> list[str]:
    errors = []
    # Il logo SVG inline ha i propri colori di brand fissi, indipendenti dal
    # profilo/tema: non fa parte del sistema di token e va escluso dallo scan.
    html_without_svg = SVG_RE.sub("", html)

    allowed_colors = {h.upper() for h in tokens.get("allowedColorHex", [])}
    found_colors = {m.upper() for m in COLOR_RE.findall(html_without_svg)}
    bad_colors = sorted(found_colors - allowed_colors)
    if bad_colors:
        errors.append(f"Colori fuori whitelist trovati nell'HTML: {', '.join(bad_colors)}")

    allowed_fonts = set(tokens.get("allowedFonts", []))
    found_fonts = {f.strip() for f in FONT_RE.findall(html)}
    # I riferimenti a variabili CSS (var(--font-sans)) sono già token-driven per
    # costruzione: solo un valore letterale non passato da tokens.json è un rischio.
    found_fonts = {f for f in found_fonts if not f.startswith("var(")}
    bad_fonts = sorted(f for f in found_fonts if f and f not in allowed_fonts)
    if bad_fonts:
        errors.append(f"Font fuori whitelist trovati nell'HTML: {', '.join(bad_fonts)}")
    return errors


def check_footer(html: str) -> list[str]:
    if 'class="page-footer"' not in html:
        return ["Piè di pagina (.page-footer) mancante nell'HTML."]
    return []


def check_heading_hierarchy(html: str) -> list[str]:
    levels = [int(l) for l in re.findall(r"<h([1-4])[ >]", html)]
    errors = []
    prev = 0
    for lvl in levels:
        if prev and lvl > prev + 1:
            errors.append(f"Salto di gerarchia intestazioni: h{prev} -> h{lvl} (manca un h{prev + 1} intermedio).")
        prev = lvl
    return errors


def run(html_path: Path, tokens_path: Path) -> list[str]:
    html = html_path.read_text(encoding="utf-8")
    tokens = load_tokens(tokens_path)
    errors: list[str] = []
    errors += check_colors_fonts(html, tokens)
    errors += check_footer(html)
    errors += check_heading_hierarchy(html)
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Gate di conformità brand per HTML")
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--tokens", required=True, type=Path)
    args = parser.parse_args()

    errors = run(args.html, args.tokens)
    if errors:
        print("PREFLIGHT FALLITO:", file=sys.stderr)
        for e in errors:
            print(f"  ✗ {e}", file=sys.stderr)
        sys.exit(1)
    print("Preflight OK.")


if __name__ == "__main__":
    main()
