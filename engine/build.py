#!/usr/bin/env python3
"""CLI: Markdown -> HTML/PDF/DOCX brandizzati per profilo (tecnico/commerciale/...).
Vedi ../HOW-TO.md per l'uso da skill.

Esempio:
    python build.py --md profiles/tecnico/example.md --profile tecnico \\
        --formats html,pdf --out-dir /tmp/df-test
"""
from __future__ import annotations

import argparse
import asyncio
import re
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import content as content_mod  # noqa: E402
import preflight as preflight_mod  # noqa: E402
import profile_paths  # noqa: E402
import render_html  # noqa: E402
import theme  # noqa: E402
from docx_bridge import build_docx  # noqa: E402
from render_pdf import render_pdf  # noqa: E402

ENGINE_DIR = Path(__file__).resolve().parent
FACTORY_DIR = ENGINE_DIR.parent
PROFILES_DIR = FACTORY_DIR / "profiles"


def slugify(text: str) -> str:
    s = text.lower()
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s).strip("-")
    return s or "documento"


def build_doc_context(meta: dict, args: argparse.Namespace) -> dict:
    doc = {
        "title": args.title or meta.get("title"),
        "subtitle": args.subtitle or meta.get("subtitle", ""),
        "client": args.client or meta.get("client", ""),
        "eyebrow": args.eyebrow or meta.get("eyebrow", "Report"),
        "target_url": args.target_url or meta.get("target_url", ""),
        "period": args.period or meta.get("period", ""),
        "version": args.version or meta.get("version", "1.0"),
        "cover": args.cover or meta.get("cover", "minimal"),
        "date": date.today().strftime("%d/%m/%Y"),
        "company_name": "TMI — Tag Manager Italia / In Risalto",
        "company_url": "https://tagmanageritalia.it",
        "company_tagline": (
            "Società di consulenza specializzata in Data Strategy, Data Governance, "
            "Digital Analytics e integrazione dell'AI nei processi di marketing, "
            "advertising e business intelligence"
        ),
    }
    if not doc["title"]:
        raise SystemExit("ERRORE: titolo mancante (--title o frontmatter 'title').")
    return doc


def main() -> None:
    parser = argparse.ArgumentParser(description="document-factory: Markdown -> HTML/PDF/DOCX brandizzati")
    parser.add_argument("--md", required=True, type=Path)
    parser.add_argument("--profile", required=True, help="Profilo nella forma company/stile (es. TMI/tecnico)")
    parser.add_argument("--formats", default="html,pdf", help="Elenco separato da virgole: html,pdf,docx")
    parser.add_argument("--out-dir", dest="out_dir", type=Path, required=True)
    parser.add_argument("--title")
    parser.add_argument("--subtitle")
    parser.add_argument("--client")
    parser.add_argument("--eyebrow")
    parser.add_argument("--target-url", dest="target_url")
    parser.add_argument("--period")
    parser.add_argument("--version")
    parser.add_argument("--cover", choices=["minimal", "full", "none"])
    parser.add_argument("--slug")
    parser.add_argument("--footer-text", dest="footer_text")
    args = parser.parse_args()

    formats = [f.strip() for f in args.formats.split(",") if f.strip()]
    try:
        company, style = profile_paths.split_profile(args.profile)
    except ValueError as e:
        raise SystemExit(f"ERRORE: {e}")
    tokens_path = profile_paths.style_dir(PROFILES_DIR, company, style) / "tokens.json"
    if not tokens_path.exists():
        raise SystemExit(f"ERRORE: profilo '{args.profile}' non trovato ({tokens_path} mancante).")

    tokens = theme.load_tokens(tokens_path)

    # Logo: nome dai token, file risolto (stile -> company). SVG per PDF/HTML,
    # PNG (sibling) per il DOCX (la libreria docx non accetta SVG).
    logo_name = (tokens.get("assets") or {}).get("logo")
    logo_svg = profile_paths.resolve_asset(PROFILES_DIR, company, style, logo_name)
    logo_png = None
    if logo_svg is not None:
        if logo_svg.suffix.lower() in (".png", ".jpg", ".jpeg"):
            logo_png = logo_svg
        else:
            logo_png = profile_paths.resolve_asset(PROFILES_DIR, company, style, logo_svg.stem + ".png")
    icons = theme.callout_icons(tokens)
    meta, body_html = content_mod.parse_document(args.md, icons)
    doc = build_doc_context(meta, args)
    # Geometria logo copertina dai token (il PDF la legge via CSS var da theme.py;
    # qui la passiamo al DOCX che la usa per dimensionare l'immagine del logo).
    _cover_logo = (tokens.get("components", {}).get("cover", {}) or {}).get("logo", {}) or {}
    doc["cover_logo_height_mm"] = _cover_logo.get("heightMm")

    name_for_slug = f"{doc['client']}-{doc['title']}" if doc["client"] else doc["title"]
    slug = args.slug or slugify(name_for_slug)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="document-factory-") as tmp:
        tmp_dir = Path(tmp)
        delivered = []

        if "html" in formats or "pdf" in formats:
            root_css = theme.build_root_css(tokens)
            html_str = render_html.render(doc, body_html, root_css, logo_svg)
            tmp_html = tmp_dir / f"{slug}.html"
            tmp_html.write_text(html_str, encoding="utf-8")

            errors = preflight_mod.run(tmp_html, tokens_path)
            if errors:
                print("PREFLIGHT HTML FALLITO — nessun file consegnato:", file=sys.stderr)
                for e in errors:
                    print(f"  ✗ {e}", file=sys.stderr)
                print(f"File temporanei (debug): {tmp_dir}", file=sys.stderr)
                sys.exit(1)

            if "html" in formats:
                final_html = args.out_dir / f"{slug}.html"
                shutil.copyfile(tmp_html, final_html)
                delivered.append(final_html)

            if "pdf" in formats:
                footer = args.footer_text or (f"{doc['client']} · {doc['title']}" if doc["client"] else doc["title"])
                header_logo_html = render_html.inline_logo(logo_svg, "pdf-header-logo")
                header_text = f"{doc['client']} · {doc['date']}" if doc["client"] else doc["date"]
                has_cover = doc["cover"] != "none"
                tmp_pdf = tmp_dir / f"{slug}.pdf"
                asyncio.run(render_pdf(tmp_html, tmp_pdf, footer, header_logo_html, header_text, has_cover))
                final_pdf = args.out_dir / f"{slug}.pdf"
                shutil.copyfile(tmp_pdf, final_pdf)
                delivered.append(final_pdf)

        if "docx" in formats:
            tmp_docx = tmp_dir / f"{slug}.docx"
            build_docx(args.md, tokens_path, tmp_docx, tmp_dir, doc, logo_png)
            final_docx = args.out_dir / f"{slug}.docx"
            shutil.copyfile(tmp_docx, final_docx)
            delivered.append(final_docx)

    print("OK — file consegnati:")
    for f in delivered:
        print(f"  {f}")


if __name__ == "__main__":
    main()
