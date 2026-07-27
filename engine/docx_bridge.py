"""Ponte verso il motore DOCX vendored (vendor/tmi-document-formatter) per
l'output DOCX (prerequisito per Google Doc). Richiama SOLO intake.js +
docx_adapter.js + preflight.js — mai pdf_adapter.js, quindi nessuna dipendenza
da LibreOffice in questo path. Nessuna riscrittura della logica DOCX: è la
stessa identica pipeline di tmi-document-formatter, imbarcata sotto vendor/.

Tra intake e adapter, `_patch_meta` allinea il `meta` del content.json ai
nomi-campo attesi dalla cover di docx_adapter (coverTag/scope/date/period),
così il DOCX rispecchia la cover del PDF di document-factory. I callout
italiani (`> [!ATTENZIONE]`) sono gestiti da intake.js (alias IT aggiunti).

La posizione del motore vendored è sovrascrivibile con la variabile
d'ambiente DOCUMENT_FACTORY_FORMATTER_DIR (utile se lo si tiene fuori dal repo).
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

_DEFAULT_FORMATTER = Path(__file__).resolve().parents[1] / "vendor" / "tmi-document-formatter"
FORMATTER_DIR = Path(os.environ.get("DOCUMENT_FACTORY_FORMATTER_DIR") or _DEFAULT_FORMATTER)


def _patch_meta(content_json: Path, doc: dict, logo_path: Path | None = None) -> None:
    """Rimappa i nomi-campo di document-factory sulle chiavi della cover TDF."""
    data = json.loads(content_json.read_text(encoding="utf-8"))
    meta = data.setdefault("meta", {})
    meta["title"] = doc["title"]
    meta["cover"] = doc.get("cover", "minimal")
    if doc.get("subtitle"):
        meta["subtitle"] = doc["subtitle"]
    if doc.get("eyebrow"):
        meta["coverTag"] = doc["eyebrow"]   # rectTag di copertina (full)
    if doc.get("client"):
        meta["scope"] = doc["client"]       # scopeBar di copertina (full)
    if doc.get("date"):
        meta["date"] = doc["date"]
    if doc.get("period"):
        meta["period"] = doc["period"]      # colonna "Periodo" (condizionale)
    if doc.get("version"):
        meta["version"] = doc["version"]
    meta.pop("tono", None)                  # non più mostrato in cover
    if logo_path is not None:
        meta["logoPath"] = str(Path(logo_path).resolve())  # PNG per header/copertina DOCX
    h_mm = doc.get("cover_logo_height_mm")
    if h_mm:
        meta["coverLogoHeightPx"] = round(float(h_mm) * 96 / 25.4)  # mm -> px per ImageRun
    content_json.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def build_docx(md_path: Path, tokens_path: Path, out_docx_path: Path, tmp_dir: Path,
               doc: dict | None = None, logo_path: Path | None = None) -> None:
    if not FORMATTER_DIR.exists():
        raise FileNotFoundError(
            f"tmi-document-formatter non trovato in {FORMATTER_DIR} — necessario per l'output DOCX."
        )

    content_json = tmp_dir / "content.json"
    subprocess.run(
        ["node", str(FORMATTER_DIR / "scripts" / "intake.js"), str(md_path), str(content_json)],
        check=True,
    )
    if doc:
        _patch_meta(content_json, doc, logo_path)
    subprocess.run(
        [
            "node",
            str(FORMATTER_DIR / "adapters" / "docx_adapter.js"),
            str(content_json),
            str(out_docx_path),
            str(tokens_path),
        ],
        check=True,
    )
    subprocess.run(
        [
            "node",
            str(FORMATTER_DIR / "scripts" / "preflight.js"),
            "--content", str(content_json),
            "--tokens", str(tokens_path),
            "--outputs", str(out_docx_path),
        ],
        check=True,
    )
