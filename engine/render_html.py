"""Jinja2 rendering: base.html + root_css (da theme.py) + base_css (statico)."""
from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def inline_logo(svg_path: Path | None, css_class: str) -> str:
    if svg_path is None or not svg_path.exists():
        return ""
    raw = svg_path.read_text(encoding="utf-8")
    if "<svg" in raw:
        if "class=" in raw:
            raw = raw.replace("<svg ", f'<svg class="{css_class}" ', 1)
        else:
            raw = raw.replace("<svg", f'<svg class="{css_class}"', 1)
    return raw


def render(doc: dict, body_html: str, root_css: str, logo_path: Path) -> str:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    base_css = (TEMPLATES_DIR / "style.css").read_text(encoding="utf-8")
    template = env.get_template("base.html")
    return template.render(
        doc=doc,
        body=body_html,
        root_css=root_css,
        base_css=base_css,
        logo_svg=inline_logo(logo_path, "cover-logo"),
        logo_small_svg=inline_logo(logo_path, "page-header-logo"),
    )
