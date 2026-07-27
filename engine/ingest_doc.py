#!/usr/bin/env python3
"""Ingest da documento con immagini incorporate -> Markdown + cartella media.

A monte di build.py: quando la sorgente non è un Markdown ma un documento che
contiene già le immagini (Word .docx, Google Doc esportato in .docx, PDF), questo
step ne estrae i binari E ne preserva la posizione nel testo, producendo un `.md`
con riferimenti `![didascalia](assets/img/...)` pronti per document-factory.

- **.docx** (anche Google Doc esportato in .docx): usa **pandoc** (`--extract-media`),
  che mantiene l'ancoraggio immagine↔testo che un export solo-testo perde. Le immagini
  escono come `<img>`: qui vengono normalizzate in `![didascalia](path)` fondendo, se
  presente, la riga di didascalia adiacente.
- **.pdf**: usa **PyMuPDF** (fitz). La posizione è approssimata (testo + immagini per
  pagina), meno precisa del .docx — usare il .docx quando possibile.

Il Google Doc va prima scaricato in .docx: lo fa Claude col connettore Drive
(`download_file_content`, exportMimeType docx), poi passa il .docx a questo script.

Uso:
    python ingest_doc.py --source in.docx --out-dir ./ingested \\
        --title "..." --profile TMI/tecnico --cover full [--no-captions]

Output: <out-dir>/<md-name> (default draft.md) + <out-dir>/assets/img/...
Il .md e la cartella assets vanno tenuti insieme (i path immagine sono relativi al .md).
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
from pathlib import Path

FM_FIELDS = ["title", "subtitle", "client", "eyebrow", "target_url", "period", "version", "date", "cover", "profile"]


def _yaml_scalar(v: str) -> str:
    """Scalar YAML sempre fra doppi apici (robusto per ':' e apostrofi)."""
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


def build_front_matter(args: argparse.Namespace) -> str:
    lines = ["---"]
    for k in FM_FIELDS:
        v = getattr(args, k, None)
        if v:
            lines.append(f"{k}: {_yaml_scalar(v)}")
    if not args.title:
        lines.append("# TODO: aggiungi 'title:' — obbligatorio per build.py (o passalo con --title alla build)")
    lines.append("---")
    return "\n".join(lines)


def _is_caption_like(s: str) -> bool:
    """Riga verosimilmente didascalia (non contenuto): corta, non struttura, non frase."""
    if not s or len(s) > 110:
        return False
    if s[0] in "#-*>|!`<":
        return False
    if s.endswith((".", ":", ";")):  # una frase piena non è una didascalia
        return False
    return True


def normalize_images(text: str, captions: bool) -> tuple[str, int]:
    """Collassa i tag <img> multi-riga di pandoc e li converte in ![didascalia](src),
    fondendo (se abilitato) la riga-didascalia immediatamente precedente."""
    # 1) porta ogni <img ...> (anche spezzato su più righe) su una riga sola
    text = re.sub(r"<img\b[^>]*?>", lambda m: " ".join(m.group(0).split()), text, flags=re.DOTALL | re.IGNORECASE)

    out: list[str] = []
    merged = 0
    for line in text.split("\n"):
        s = line.strip()
        if not re.match(r"^<img\b[^>]*>$", s, re.IGNORECASE):
            out.append(line)
            continue
        src_m = re.search(r"""src\s*=\s*["']([^"']+)["']""", s, re.IGNORECASE)
        if not src_m:
            out.append(line)  # <img> senza src: lascia com'è
            continue
        src = src_m.group(1)
        alt_m = re.search(r"""alt\s*=\s*["']([^"']*)["']""", s, re.IGNORECASE)
        cap = (alt_m.group(1).strip() if alt_m else "")
        if captions and not cap:
            j = len(out) - 1
            while j >= 0 and out[j].strip() == "":
                j -= 1
            if j >= 0 and _is_caption_like(out[j].strip()):
                cap = out[j].strip()
                del out[j]
                merged += 1
        out.append(f"![{cap}]({src})")
    return "\n".join(out), merged


def ingest_docx(source: Path, out_dir: Path, md_out: Path, captions: bool) -> int:
    if shutil.which("pandoc") is None:
        raise SystemExit("ERRORE: pandoc non trovato sul PATH (necessario per l'ingest .docx). Installa pandoc.")
    # cwd = out_dir + media relativo -> pandoc scrive path immagine relativi al .md (portabili)
    subprocess.run(
        ["pandoc", str(source.resolve()), "-f", "docx", "-t", "gfm",
         "--extract-media=assets/img", "-o", md_out.name],
        check=True, cwd=str(out_dir),
    )
    text = md_out.read_text(encoding="utf-8")
    text, merged = normalize_images(text, captions)
    md_out.write_text(text, encoding="utf-8")
    n_imgs = text.count("![")
    print(f"pandoc: {n_imgs} immagini referenziate, {merged} didascalie fuse.")
    return n_imgs


def ingest_pdf(source: Path, out_dir: Path, md_out: Path) -> int:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise SystemExit("ERRORE: PyMuPDF (fitz) non installato (necessario per l'ingest .pdf).")
    media = out_dir / "assets" / "img"
    media.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(source))
    parts: list[str] = []
    n_imgs = 0
    for pno, page in enumerate(doc, 1):
        txt = page.get_text("text").strip()
        if txt:
            parts.append(txt)
        for i, img in enumerate(page.get_images(full=True), 1):
            xref = img[0]
            pix = fitz.Pixmap(doc, xref)
            if pix.n - pix.alpha >= 4:  # CMYK/altri -> RGB
                pix = fitz.Pixmap(fitz.csRGB, pix)
            rel = f"assets/img/p{pno:02d}-img{i:02d}.png"
            pix.save(str(out_dir / rel))
            parts.extend(["", f"![]({rel})", ""])
            n_imgs += 1
    md_out.write_text("\n\n".join(parts), encoding="utf-8")
    print(f"PyMuPDF: {n_imgs} immagini estratte (posizione approssimata — preferire .docx).")
    return n_imgs


def main() -> None:
    p = argparse.ArgumentParser(description="Ingest documento con immagini -> Markdown + media")
    p.add_argument("--source", required=True, type=Path, help="File sorgente: .docx o .pdf")
    p.add_argument("--out-dir", dest="out_dir", required=True, type=Path)
    p.add_argument("--md-name", dest="md_name", default="draft.md")
    p.add_argument("--no-captions", dest="captions", action="store_false",
                   help="Non fondere le righe-didascalia adiacenti nell'alt dell'immagine")
    for k in FM_FIELDS:
        p.add_argument(f"--{k.replace('_', '-')}", dest=k)
    args = p.parse_args()

    if not args.source.exists():
        raise SystemExit(f"ERRORE: sorgente non trovata: {args.source}")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    md_out = args.out_dir / args.md_name

    suffix = args.source.suffix.lower()
    if suffix == ".docx":
        ingest_docx(args.source, args.out_dir, md_out, args.captions)
    elif suffix == ".pdf":
        ingest_pdf(args.source, args.out_dir, md_out)
    else:
        raise SystemExit(f"ERRORE: formato non supportato: {suffix} (usa .docx o .pdf).")

    # front-matter in testa
    body = md_out.read_text(encoding="utf-8")
    md_out.write_text(build_front_matter(args) + "\n\n" + body, encoding="utf-8")
    print(f"OK: {md_out}")
    print("Rivedi il .md (front-matter, didascalie, gerarchia titoli), poi lancia build.py.")


if __name__ == "__main__":
    main()
