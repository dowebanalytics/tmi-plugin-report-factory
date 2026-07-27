"""Carica un profilo di token (tokens.json) e genera il blocco CSS :root.

Stesso pattern di code/tmi-document-formatter/adapters/md_html_adapter.js
(col()/htmlCss()): i colori sono generati a runtime dai token, non hardcoded
in un file .css statico. Legge solo colors/fonts/components.callouts — i
campi layout/components-DOCX servono solo a docx_adapter.js e qui sono
ignorati.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import jsonschema

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema" / "tokens.schema.json"


def load_tokens(tokens_path: Path) -> dict:
    tokens = json.loads(Path(tokens_path).read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    try:
        jsonschema.validate(instance=tokens, schema=schema)
    except jsonschema.ValidationError as e:
        raise ValueError(f"{tokens_path} non conforme a {SCHEMA_PATH.name}: {e.message} (in {'/'.join(str(p) for p in e.path)})") from e
    return tokens


def _kebab(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower()


def build_root_css(tokens: dict) -> str:
    lines = [":root {"]
    for name, spec in tokens["colors"].items():
        lines.append(f"  --color-{_kebab(name)}: #{spec['hex']};")
    lines.append(f"  --font-sans: '{tokens['fonts']['sans']}', -apple-system, 'Segoe UI', sans-serif;")
    lines.append(f"  --font-mono: '{tokens['fonts']['mono']}', 'Courier New', monospace;")

    callouts = tokens.get("components", {}).get("callouts", {})
    for variant, spec in callouts.items():
        lines.append(f"  --callout-{variant}-fg: var(--color-{_kebab(spec['fg'])});")
        lines.append(f"  --callout-{variant}-bg: var(--color-{_kebab(spec['bg'])});")

    # Geometria copertina parametrizzata dai token (per-profilo): dimensione e
    # allineamento del logo. Assenti -> il CSS statico usa i propri fallback.
    cover_logo = tokens.get("components", {}).get("cover", {}).get("logo", {}) or {}
    if cover_logo.get("heightMm"):
        lines.append(f"  --cover-logo-height: {cover_logo['heightMm']}mm;")
    if cover_logo.get("align"):
        justify = "center" if cover_logo["align"] == "center" else "flex-start"
        lines.append(f"  --cover-header-justify: {justify};")

    lines.append("}")
    return "\n".join(lines)


def callout_icons(tokens: dict) -> dict:
    callouts = tokens.get("components", {}).get("callouts", {})
    return {variant: (spec.get("icon") or "") for variant, spec in callouts.items()}
