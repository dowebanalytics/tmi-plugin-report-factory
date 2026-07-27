"""Risoluzione profili e asset per la struttura profiles/<company>/<stile>/.

Un profilo è identificato da `company/stile` (es. `TMI/tecnico`). Gli asset
(logo, ecc.) si risolvono con priorità:
  1. profiles/<company>/<stile>/assets/<file>   (override di stile)
  2. profiles/<company>/assets/<file>           (default della company)
Così una company condivide un logo tra i suoi stili, ma un singolo stile può
sovrascriverlo droppando il proprio file.
"""
from __future__ import annotations

from pathlib import Path


def split_profile(profile: str) -> tuple[str, str]:
    """'TMI/tecnico' -> ('TMI', 'tecnico'). Accetta separatore / o \\."""
    parts = [p for p in str(profile).replace("\\", "/").split("/") if p]
    if len(parts) != 2:
        raise ValueError(
            f"--profile deve essere nella forma 'company/stile' (es. TMI/tecnico); ricevuto '{profile}'."
        )
    return parts[0], parts[1]


def style_dir(profiles_dir: Path, company: str, style: str) -> Path:
    return profiles_dir / company / style


def resolve_asset(profiles_dir: Path, company: str, style: str, filename: str | None) -> Path | None:
    """Path del primo asset trovato (stile poi company), o None se assente/non trovato."""
    if not filename:
        return None
    for candidate in (
        profiles_dir / company / style / "assets" / filename,   # override di stile
        profiles_dir / company / "assets" / filename,           # default company
    ):
        if candidate.exists():
            return candidate
    return None


def list_profiles(profiles_dir: Path) -> list[tuple[str, str]]:
    """Tutte le coppie (company, stile) con un tokens.json, ordinate."""
    out: list[tuple[str, str]] = []
    if not profiles_dir.exists():
        return out
    for company in sorted(p for p in profiles_dir.iterdir() if p.is_dir()):
        for style in sorted(s for s in company.iterdir() if s.is_dir()):
            if (style / "tokens.json").exists():
                out.append((company.name, style.name))
    return out
