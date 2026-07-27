"""Markdown -> HTML per document-factory.

Front-matter YAML + callout admonition (`> [!NOTA]`, `> [!ATTENZIONE]`, ...)
risolti prima della conversione Markdown->HTML: il testo interno del callout
passa comunque per il motore Markdown (grassetto/codice inline funzionano),
poi viene iniettato come blocco HTML grezzo nel documento.
"""
from __future__ import annotations

import base64
import mimetypes
import re
from pathlib import Path

import markdown as md
import yaml

ALERT_MAP = {
    "NOTE": "nota", "NOTA": "nota", "IMPORTANT": "nota",
    "TIP": "consiglio", "CONSIGLIO": "consiglio",
    "WARNING": "attenzione", "ATTENZIONE": "attenzione",
    "CAUTION": "pericolo", "PERICOLO": "pericolo",
}

MD_EXTENSIONS = ["tables", "fenced_code", "sane_lists", "attr_list", "md_in_html"]

_IMG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
_SRC_RE = re.compile(r"""src\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
_ALT_RE = re.compile(r"""alt\s*=\s*["']([^"']*)["']""", re.IGNORECASE)


def _embed_images(html: str, base_dir: Path | None) -> str:
    """Sostituisce il src delle immagini locali con un data URI base64: Playwright,
    che stampa il PDF da una cartella temporanea, non risolve i path relativi."""
    def repl(m: re.Match) -> str:
        tag = m.group(0)
        src_m = _SRC_RE.search(tag)
        if not src_m:
            return tag
        src = src_m.group(1)
        if src.startswith(("http://", "https://", "data:")) or base_dir is None:
            return tag
        p = Path(src)
        if not p.is_absolute():
            p = (base_dir / src).resolve()
        if not p.exists():
            return tag
        mime = mimetypes.guess_type(str(p))[0] or "image/png"
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        return _SRC_RE.sub(f'src="data:{mime};base64,{b64}"', tag, count=1)
    return _IMG_RE.sub(repl, html)


def _figurize(html: str) -> str:
    """Promuove `<p><img alt="didascalia"></p>` a `<figure>` con `<figcaption>`."""
    def repl(m: re.Match) -> str:
        tag = m.group(1)
        alt_m = _ALT_RE.search(tag)
        cap = alt_m.group(1).strip() if alt_m else ""
        figcap = f"<figcaption>{cap}</figcaption>" if cap else ""
        return f'<figure class="doc-figure">{tag}{figcap}</figure>'
    return re.sub(r"<p>\s*(<img\b[^>]*>)\s*</p>", repl, html, flags=re.IGNORECASE)


def parse_frontmatter(text: str) -> tuple[str, dict]:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end > 0:
            block = text[3:end]
            body = text[end + 4:].lstrip("\n")
            meta = yaml.safe_load(block) or {}
            return body, meta
    return text, {}


def _render_inline_markdown(text: str) -> str:
    html = md.markdown(text, extensions=["sane_lists"])
    if html.startswith("<p>") and html.endswith("</p>") and html.count("<p>") == 1:
        html = html[3:-4]
    return html


def _convert_admonitions(text: str, callout_icons: dict) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        m = re.match(r"^>\s*\[!(\w+)\]\s*(.*)$", lines[i])
        variant = ALERT_MAP.get(m.group(1).upper()) if m else None
        if m and variant:
            title = m.group(2).strip()
            parts = []
            i += 1
            while i < len(lines) and re.match(r"^>\s?", lines[i]):
                parts.append(re.sub(r"^>\s?", "", lines[i]))
                i += 1
            body_text = "\n".join(parts).strip()
            # Semantica GitHub-alert (identica a docx_adapter.callout): se c'è sia
            # un titolo custom sul marker sia un corpo, il titolo diventa la label
            # e il corpo il testo; altrimenti label = nome variante.
            if title and body_text:
                label_core = title
                inner_html = _render_inline_markdown(body_text)
            else:
                label_core = variant.upper()
                inner_html = _render_inline_markdown(body_text or title)
            icon = callout_icons.get(variant, "")
            label = f"{icon} {label_core}".strip()
            out.extend([
                "",
                f'<div class="callout {variant}">'
                f'<span class="callout-label">{label}</span>'
                f'<div class="callout-text">{inner_html}</div>'
                f"</div>",
                "",
            ])
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def render_markdown(body_text: str, callout_icons: dict, base_dir: Path | None = None) -> str:
    pre = _convert_admonitions(body_text, callout_icons)
    converter = md.Markdown(extensions=MD_EXTENSIONS, output_format="html5")
    html = converter.convert(pre)
    html = re.sub(r"<h1>.*?</h1>", "", html, count=1, flags=re.DOTALL)
    html = _figurize(html)
    html = _embed_images(html, base_dir)
    return html


def parse_document(md_path: Path, callout_icons: dict) -> tuple[dict, str]:
    raw = md_path.read_text(encoding="utf-8")
    body_text, meta = parse_frontmatter(raw)
    body_html = render_markdown(body_text, callout_icons, md_path.parent)
    return meta, body_html
