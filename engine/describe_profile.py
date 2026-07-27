#!/usr/bin/env python3
"""Scheda profilo — genera una style-guide HTML leggibile da un tokens.json.

Mostra, senza dover aprire il JSON: palette (con uso), tipografia (resa in
Montserrat reale), callout renderizzati, stile copertina/tabelle, tono di voce
e quando usare il profilo. La pagina *indossa* la palette del profilo che
documenta (accento = colore primary), così un colpo d'occhio basta a capirlo.

Uso:
    python engine/describe_profile.py --list
    python engine/describe_profile.py --profile tecnico --out scheda.html
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import profile_paths  # noqa: E402
import theme  # noqa: E402  (valida i token contro lo schema)

ENGINE_DIR = Path(__file__).resolve().parent
FACTORY_DIR = ENGINE_DIR.parent
PROFILES_DIR = FACTORY_DIR / "profiles"
# Font Montserrat imbarcati sotto vendor/ (usati solo dalla scheda profilo).
# Sovrascrivibile con DOCUMENT_FACTORY_FONTS_DIR.
FONTS_DIR = Path(os.environ.get("DOCUMENT_FACTORY_FONTS_DIR")
                 or (FACTORY_DIR / "vendor" / "tmi-document-formatter" / "fonts"))

# pesi Montserrat embeddati (screen-fidelity col font reale del profilo)
FONT_WEIGHTS = {400: "Montserrat-Regular.ttf", 600: "Montserrat-SemiBold.ttf", 700: "Montserrat-Bold.ttf"}
# range Latin esteso + simboli usati (●○⚠ → — · virgolette curve)
SUBSET_UNICODES = list(range(0x20, 0x250)) + [
    0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2192, 0x25CF, 0x25CB, 0x26A0, 0x00B7
]


def pt_to_px(pt: float) -> int:
    return round(float(pt) * 96 / 72)


def embed_font_faces() -> str:
    """@font-face con woff2 subset in data URI. Silenzioso se i font mancano."""
    try:
        from fontTools.subset import Options, Subsetter
        from fontTools.ttLib import TTFont
    except Exception:
        return ""
    faces = []
    for wght, fname in FONT_WEIGHTS.items():
        fpath = FONTS_DIR / fname
        if not fpath.exists():
            continue
        try:
            font = TTFont(str(fpath))
            opt = Options()
            opt.flavor = "woff2"
            opt.desubroutinize = True
            opt.notdef_outline = True
            opt.recalc_bounds = True
            ss = Subsetter(options=opt)
            ss.populate(unicodes=SUBSET_UNICODES)
            ss.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff2"
            font.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            faces.append(
                "@font-face{font-family:'Montserrat';font-style:normal;font-weight:%d;"
                "font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2');}" % (wght, b64)
            )
        except Exception:
            continue
    return "\n".join(faces)


def load_profiles() -> dict[str, dict]:
    """{'company/stile': tokens} per tutti i profili trovati (scan 2 livelli)."""
    out = {}
    for company, style in profile_paths.list_profiles(PROFILES_DIR):
        tj = profile_paths.style_dir(PROFILES_DIR, company, style) / "tokens.json"
        out[f"{company}/{style}"] = json.loads(tj.read_text(encoding="utf-8"))
    return out


def _logo_svg_inline(name: str, tok: dict) -> str:
    """SVG del logo (risolto stile->company) inline con classe .mock-logo, o ''."""
    logo_name = (tok.get("assets") or {}).get("logo")
    if not logo_name:
        return ""
    company, style = profile_paths.split_profile(name)
    p = profile_paths.resolve_asset(PROFILES_DIR, company, style, logo_name)
    if p is None or p.suffix.lower() != ".svg":
        return ""
    raw = p.read_text(encoding="utf-8")
    raw = raw[raw.find("<svg"):]
    # riflette la prominenza dal token cover.logo.heightMm (scala schermo)
    h_mm = (tok.get("components", {}).get("cover", {}).get("logo", {}) or {}).get("heightMm")
    h_px = round(float(h_mm) * 3.2) if h_mm else 30
    return raw.replace("<svg", f'<svg class="mock-logo" style="height:{h_px}px"', 1)


def esc(s: str) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def cmd_list(profiles: dict) -> None:
    print("Profili document-factory disponibili:\n")
    for name, tok in profiles.items():
        pm = tok.get("profileMeta", {})
        print(f"  * {name}  -  {pm.get('tagline', '')}")
        if pm.get("keywords"):
            print(f"      keyword: {', '.join(pm['keywords'])}")
        for w in pm.get("whenToUse", []):
            print(f"      - {w}")
        print()
    print("Genera la scheda visuale:  python engine/describe_profile.py --profile <nome> --out scheda.html")


def _render_body(name: str, tok: dict) -> str:
    """Costruisce il corpo (masthead + sezioni) di un profilo, senza <style>."""
    colors = tok["colors"]
    pm = tok.get("profileMeta", {})
    fonts = tok.get("fonts", {})
    typo = tok.get("typography", {})
    callouts = tok.get("components", {}).get("callouts", {})
    cover = tok.get("components", {}).get("cover", {})

    def hexof(cname: str) -> str:
        c = colors.get(cname)
        return "#" + c["hex"] if c else "#000000"

    primary = hexof("primary")
    company, style = profile_paths.split_profile(name)
    display = pm.get("displayName", style.capitalize())
    logo_html = _logo_svg_inline(name, tok)
    eyebrow_txt = f"document-factory · {company}"

    # ---- Palette swatches ----
    sw = []
    for cname, spec in colors.items():
        hx = "#" + spec["hex"]
        usage = esc(spec.get("usage", ""))
        sw.append(
            f'<div class="sw"><div class="chip" style="background:{hx}"></div>'
            f'<div class="sw-b"><div class="sw-n">{esc(cname)}</div>'
            f'<div class="sw-h">{hx.upper()}</div>'
            f'<div class="sw-u">{usage}</div></div></div>'
        )
    palette_html = "\n".join(sw)

    # ---- Typography scale ----
    order = [("h1", "Titolo H1"), ("h2", "Titolo H2"), ("h3", "Titolo H3"),
             ("h4", "Titolo H4"), ("body", "Testo corpo")]
    ty = []
    for key, lbl in order:
        spec = typo.get(key)
        if not spec:
            continue
        px = pt_to_px(spec["sizePt"])
        col = hexof(spec.get("color", "body"))
        wght = {"bold": 700, "semibold": 600, "regular": 400}.get(spec.get("weight", "regular"), 400)
        tt = "text-transform:uppercase;letter-spacing:.06em;" if spec.get("textTransform") == "uppercase" else ""
        sample = "Audit tracking GA4 — sito e-commerce" if key != "body" else (
            "Corpo del documento: frasi chiare, terminologia precisa, "
            "misura di riga vicina ai 90 caratteri per la stampa.")
        ty.append(
            f'<div class="ty-row"><div class="ty-meta"><span class="ty-k">{key}</span>'
            f'<span class="ty-s">{spec["sizePt"]} pt · {wght}</span></div>'
            f'<div class="ty-sample" style="font-size:{px}px;color:{col};font-weight:{wght};{tt}line-height:1.15">{esc(sample)}</div></div>'
        )
    typo_html = "\n".join(ty)

    # ---- Callouts ----
    variant_lbl = {"nota": "NOTA", "consiglio": "CONSIGLIO", "attenzione": "ATTENZIONE", "pericolo": "PERICOLO"}
    sample_txt = {
        "nota": "Contesto utile ma non bloccante — verifiche condotte in staging.",
        "consiglio": "Azione consigliata per migliorare l'implementazione.",
        "attenzione": "Rischio concreto: tag attivo prima del consenso.",
        "pericolo": "Problema bloccante per la conformità — va risolto subito.",
    }
    co = []
    for variant, spec in callouts.items():
        fg = hexof(spec["fg"])
        bg = hexof(spec["bg"])
        icon = spec.get("icon") or ""
        label = (f"{icon} " if icon else "") + variant_lbl.get(variant, variant.upper())
        co.append(
            f'<div class="callout" style="background:{bg};border-left:5px solid {fg}">'
            f'<div class="callout-l" style="color:{fg}">{esc(label)}</div>'
            f'<div class="callout-t">{esc(sample_txt.get(variant, ""))}</div></div>'
        )
    callout_html = "\n".join(co)

    # ---- When to use / keywords ----
    when = "\n".join(f"<li>{esc(w)}</li>" for w in pm.get("whenToUse", []))
    kws = "\n".join(f'<span class="kw">{esc(k)}</span>' for k in pm.get("keywords", []))

    # ---- Cover meta preview ----
    diag = cover.get("diagonalDecoration", {})
    diag_colors = diag.get("colors", [])
    diag_hex = [hexof(c) for c in diag_colors]
    diag_grad = (f"linear-gradient(135deg,{diag_hex[0]} 0%,{diag_hex[0]} 50%,{diag_hex[1]} 50%,{diag_hex[1]} 100%)"
                 if len(diag_hex) >= 2 else primary)

    # ---- mini table sample ----
    tbl_head = hexof("primary")
    tbl_alt = hexof("lightBg")
    white = hexof("white")
    body_col = hexof("body")

    return _BODY.format(
        display=esc(display), name=esc(name), tagline=esc(pm.get("tagline", "")),
        logo=logo_html, eyebrow_txt=esc(eyebrow_txt),
        personality=esc(pm.get("personality", "")), tono=esc(pm.get("tono", "")),
        font_sans=esc(fonts.get("sans", "—")), font_mono=esc(fonts.get("mono", "—")),
        cover_default=esc(pm.get("coverDefault", "minimal")), ncolors=len(colors),
        when=when, kws=kws, palette=palette_html, typo=typo_html, callouts=callout_html,
        diag_grad=diag_grad, tbl_head=tbl_head, tbl_alt=tbl_alt, white=white, body_col=body_col,
        title_size=pt_to_px(cover.get("title", {}).get("sizePt", 23)),
    )


_CSS = """
:root{
  --accent:__PRIMARY__; --accent-dk:__PRIMARY_DARK__;
  --heading:#1a1c20; --ink:#1a1c20; --muted:#5b616b;
  --bg:#ffffff; --panel:#f6f7f9; --line:#e6e8ec; --card:#ffffff;
  /* superficie "carta": sempre chiara (le anteprime di output stanno su carta bianca),
     NON ridefinita nei blocchi dark -> resta leggibile in entrambi i temi */
  --paper:#ffffff; --paper-ink:#17181c; --paper-muted:#5b616b; --paper-line:#e6e8ec;
}
@media (prefers-color-scheme:dark){
  :root{ --ink:#e9eaed; --heading:#f3f4f6; --muted:#9aa0ab;
    --bg:#111318; --panel:#181b21; --line:#282c34; --card:#1c1f26; }
}
:root[data-theme="light"]{ --ink:#1a1c20; --heading:#1a1c20; --muted:#5b616b;
  --bg:#ffffff; --panel:#f6f7f9; --line:#e6e8ec; --card:#ffffff; }
:root[data-theme="dark"]{ --ink:#e9eaed; --heading:#f3f4f6; --muted:#9aa0ab;
  --bg:#111318; --panel:#181b21; --line:#282c34; --card:#1c1f26; }

*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:'Montserrat',system-ui,-apple-system,'Segoe UI',sans-serif;line-height:1.5;}
.wrap{max-width:1020px;margin:0 auto;padding:0 24px 72px;}
a{color:var(--accent)}

.masthead{background:var(--accent);color:#fff;padding:48px 24px 40px;margin-bottom:40px;
  border-bottom:6px solid var(--accent-dk);}
.masthead .mw{max-width:1020px;margin:0 auto}
.eyebrow{font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;opacity:.82;margin:0 0 10px}
.masthead h1{font-size:clamp(38px,7vw,64px);font-weight:700;margin:0;line-height:1.02;text-wrap:balance;letter-spacing:-.01em}
.masthead .tag{font-size:18px;font-weight:500;opacity:.95;margin:12px 0 22px}
.facts{display:flex;flex-wrap:wrap;gap:10px}
.fact{background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.28);
  border-radius:999px;padding:6px 14px;font-size:13px;font-weight:600}
.fact b{font-weight:700}

section{margin:0 0 44px}
.h{display:flex;align-items:baseline;gap:12px;margin:0 0 18px;padding-bottom:10px;border-bottom:1px solid var(--line)}
.h .n{font-size:12px;font-weight:700;color:var(--accent);font-variant-numeric:tabular-nums}
.h h2{font-size:22px;font-weight:700;color:var(--heading);margin:0;letter-spacing:-.01em}
.lead{color:var(--muted);max-width:62ch;margin:-6px 0 20px;font-size:15.5px}

.grid2{display:grid;grid-template-columns:1fr 1fr;gap:20px}
@media(max-width:720px){.grid2{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px}
.card h3{margin:0 0 8px;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}
.tono{font-size:16px;line-height:1.6;color:var(--ink);margin:0}
.persona{font-size:15px;color:var(--muted);margin:0}

.when{list-style:none;margin:0;padding:0}
.when li{position:relative;padding:9px 0 9px 26px;border-bottom:1px solid var(--line);font-size:15px}
.when li:last-child{border-bottom:0}
.when li::before{content:"";position:absolute;left:2px;top:16px;width:9px;height:9px;border-radius:2px;background:var(--accent)}
.kws{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
.kw{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:5px 12px;
  font-size:13px;font-weight:600;color:var(--accent)}

.palette{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
@media(max-width:720px){.palette{grid-template-columns:1fr}}
.sw{display:flex;gap:14px;align-items:flex-start;background:var(--paper);
  border:1px solid var(--paper-line);border-radius:12px;padding:12px}
.chip{width:52px;height:52px;border-radius:9px;flex:0 0 auto;
  box-shadow:0 0 0 1px rgba(130,130,130,.55), inset 0 0 0 1px rgba(255,255,255,.18)}
.sw-n{font-weight:700;font-size:14px;color:var(--paper-ink)}
.sw-h{font-family:'Courier New',monospace;font-size:12.5px;color:var(--accent-dk);font-weight:700;margin:1px 0 4px}
.sw-u{font-size:12.5px;color:var(--paper-muted);line-height:1.35}

.paper{background:var(--paper);border:1px solid var(--paper-line);border-radius:14px;padding:6px 24px}
.ty-row{display:grid;grid-template-columns:130px 1fr;gap:20px;align-items:baseline;
  padding:16px 0;border-bottom:1px solid var(--paper-line)}
.ty-row:last-child{border-bottom:0}
@media(max-width:640px){.ty-row{grid-template-columns:1fr;gap:4px}}
.ty-k{display:block;font-weight:700;font-size:13px;color:var(--accent);text-transform:uppercase;letter-spacing:.05em}
.ty-s{display:block;font-size:12px;color:var(--paper-muted);font-variant-numeric:tabular-nums;margin-top:2px}
.ty-sample{color:var(--paper-ink);text-wrap:balance}

.callouts{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:720px){.callouts{grid-template-columns:1fr}}
.callout{border-radius:0 10px 10px 0;padding:14px 16px}
.callout-l{font-size:12px;font-weight:700;letter-spacing:.05em;margin-bottom:5px}
.callout-t{font-size:14px;color:#333;line-height:1.45}

.cover-prev{display:grid;grid-template-columns:1.3fr 1fr;gap:20px;align-items:stretch}
@media(max-width:720px){.cover-prev{grid-template-columns:1fr}}
.mock{position:relative;overflow:hidden;background:var(--paper);border:1px solid var(--paper-line);
  border-radius:12px;padding:26px;min-height:220px}
.mock-logo{height:34px;width:auto;display:block;margin-bottom:18px}
.mock .tag{display:inline-block;background:var(--accent);color:#fff;font-size:11px;font-weight:700;
  text-transform:uppercase;letter-spacing:.05em;padding:4px 10px;border-radius:3px}
.mock .mt{font-weight:700;color:var(--paper-ink);margin:16px 0 6px;line-height:1.1}
.mock .msub{color:var(--paper-muted);font-size:14px;margin:0 0 16px}
.mock .client{border-left:4px solid var(--accent);padding-left:10px;font-weight:700;color:var(--paper-ink)}
.mock .meta{display:flex;gap:22px;margin-top:14px}
.mock .meta div span{display:block}
.mock .meta .l{font-size:9px;font-weight:700;text-transform:uppercase;color:var(--paper-muted);letter-spacing:.05em}
.mock .meta .v{font-size:13px;font-weight:700;color:var(--paper-ink)}
.mock .diag{position:absolute;right:-1px;bottom:-1px;width:150px;height:110px;
  clip-path:polygon(100% 0,100% 100%,0 100%)}

.tbl{width:100%;border-collapse:collapse;font-size:13px;overflow:hidden;border-radius:10px;
  border:1px solid var(--paper-line);background:var(--paper)}
.tbl th{color:#fff;text-align:left;padding:9px 12px;font-size:11px;text-transform:uppercase;letter-spacing:.04em}
.tbl td{padding:8px 12px;border-top:1px solid var(--paper-line);color:var(--paper-ink)}

.foot{margin-top:56px;padding-top:20px;border-top:1px solid var(--line);color:var(--muted);font-size:13px}
.foot code{font-family:'Courier New',monospace;background:var(--panel);padding:2px 6px;border-radius:5px;color:var(--accent)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
@media(prefers-reduced-motion:no-preference){section{animation:rise .5s ease both}}
@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
"""

_BODY = """<header class="masthead">
  <div class="mw">
    <p class="eyebrow">{eyebrow_txt}</p>
    <h1>{display}</h1>
    <p class="tag">{tagline}</p>
    <div class="facts">
      <span class="fact">Font&nbsp;<b>{font_sans}</b></span>
      <span class="fact">Mono&nbsp;<b>{font_mono}</b></span>
      <span class="fact"><b>{ncolors}</b>&nbsp;colori</span>
      <span class="fact">Copertina&nbsp;<b>{cover_default}</b></span>
    </div>
  </div>
</header>

<div class="wrap">

  <section>
    <div class="h"><span class="n">01</span><h2>Quando usarlo</h2></div>
    <div class="grid2">
      <ul class="when">{when}</ul>
      <div class="card">
        <h3>Keyword di attivazione</h3>
        <p class="persona">{personality}</p>
        <div class="kws">{kws}</div>
      </div>
    </div>
  </section>

  <section>
    <div class="h"><span class="n">02</span><h2>Tono di voce</h2></div>
    <div class="card"><p class="tono">{tono}</p></div>
  </section>

  <section>
    <div class="h"><span class="n">03</span><h2>Palette</h2></div>
    <p class="lead">Ogni colore ha un nome-chiave fisso (condiviso con l'output DOCX) e un uso preciso. Per cambiare il tema, si tocca solo l'hex nel tokens.json.</p>
    <div class="palette">{palette}</div>
  </section>

  <section>
    <div class="h"><span class="n">04</span><h2>Tipografia</h2></div>
    <p class="lead">Resa nel font reale del profilo. La dimensione è in punti (pt) come in stampa; la gerarchia H1→H4 non salta mai un livello.</p>
    <div class="paper">{typo}</div>
  </section>

  <section>
    <div class="h"><span class="n">05</span><h2>Callout</h2></div>
    <p class="lead">Riquadri di avviso in stile GitHub (<code>&gt; [!NOTA]</code>, <code>[!ATTENZIONE]</code>…). Colore e icona vengono dai token; il titolo custom sul marker diventa l'etichetta.</p>
    <div class="callouts">{callouts}</div>
  </section>

  <section>
    <div class="h"><span class="n">06</span><h2>Copertina &amp; tabelle</h2></div>
    <div class="cover-prev">
      <div class="mock">
        {logo}
        <span class="tag">Eyebrow</span>
        <div class="mt" style="font-size:{title_size}px">Titolo del documento</div>
        <p class="msub">Sottotitolo descrittivo</p>
        <div class="client">Nome cliente</div>
        <div class="meta">
          <div><span class="l">Data</span><span class="v">20/07/2026</span></div>
          <div><span class="l">Periodo</span><span class="v">Giugno 2026</span></div>
          <div><span class="l">Versione</span><span class="v">1.0</span></div>
        </div>
        <div class="diag" style="background:{diag_grad}"></div>
      </div>
      <div>
        <table class="tbl">
          <thead><tr><th style="background:{tbl_head}">Area</th><th style="background:{tbl_head}">Stato</th></tr></thead>
          <tbody>
            <tr><td>Consent Mode v2</td><td>Bloccato</td></tr>
            <tr style="background:{tbl_alt}"><td>Enhanced Measurement</td><td>OK</td></tr>
            <tr><td>Server-side GTM</td><td>In corso</td></tr>
          </tbody>
        </table>
        <p class="lead" style="margin-top:14px">Header tabella e rettangolo eyebrow usano <b>primary</b>; le righe alterne usano <b>lightBg</b>. La decorazione diagonale di copertina combina i due accenti del profilo.</p>
      </div>
    </div>
  </section>

  <div class="foot">
    Scheda generata da <code>profiles/{name}/tokens.json</code> · document-factory.
    Per modificare colori, font o callout si edita quel file, non questa pagina.
    Rigenera con <code>python engine/describe_profile.py --profile {name}</code>.
  </div>

</div>
"""


_TAB_CSS = """
.tabbar{position:sticky;top:0;z-index:20;display:flex;gap:2px;background:var(--bg);
  border-bottom:1px solid var(--line);padding:0 12px;overflow-x:auto}
.tab{appearance:none;background:none;border:0;border-bottom:3px solid transparent;
  padding:15px 20px;margin-bottom:-1px;font:inherit;font-weight:700;font-size:15px;
  color:var(--muted);cursor:pointer;white-space:nowrap}
.tab:hover{color:var(--ink)}
.tab.active{color:var(--tab,var(--accent));border-bottom-color:var(--tab,var(--accent))}
.panel{display:none}
.panel.active{display:block;animation:rise .4s ease both}
"""

_TAB_JS = """<script>
(function(){
  var tabs=[].slice.call(document.querySelectorAll('.tab'));
  var panels=[].slice.call(document.querySelectorAll('.panel'));
  tabs.forEach(function(t){t.addEventListener('click',function(){
    var id=t.getAttribute('data-target');
    tabs.forEach(function(x){var on=x===t;x.classList.toggle('active',on);x.setAttribute('aria-selected',on?'true':'false');});
    panels.forEach(function(p){p.classList.toggle('active',p.id===id);});
    window.scrollTo({top:0});
  });});
})();
</script>"""


def _profile_css(tok: dict) -> str:
    def hx(n):
        c = tok["colors"].get(n)
        return "#" + c["hex"] if c else "#000000"
    return _CSS.replace("__PRIMARY__", hx("primary")).replace("__PRIMARY_DARK__", hx("primaryDark"))


def build_html(name: str, tok: dict) -> str:
    """Pagina singola: <style> (font + css del profilo) + corpo."""
    return f"<style>\n{embed_font_faces()}\n{_profile_css(tok)}\n</style>\n{_render_body(name, tok)}"


def build_combined(profiles: dict) -> str:
    """Un'unica pagina con una tab per profilo; l'accento cambia per pannello."""
    def hx(tok, n):
        c = tok["colors"].get(n)
        return "#" + c["hex"] if c else "#000000"
    first = next(iter(profiles.values()))
    css = _profile_css(first)  # accento default; ogni pannello lo sovrascrive inline
    tabs, panels = [], []
    for idx, (name, tok) in enumerate(profiles.items()):
        pm = tok.get("profileMeta", {})
        prim, primd = hx(tok, "primary"), hx(tok, "primaryDark")
        disp = esc(pm.get("displayName", name.capitalize()))
        a = " active" if idx == 0 else ""
        sel = "true" if idx == 0 else "false"
        tabs.append(
            f'<button class="tab{a}" style="--tab:{prim}" role="tab" aria-selected="{sel}" '
            f'data-target="p-{esc(name)}">{disp}</button>'
        )
        panels.append(
            f'<div class="panel{a}" id="p-{esc(name)}" role="tabpanel" '
            f'style="--accent:{prim};--accent-dk:{primd}">{_render_body(name, tok)}</div>'
        )
    tabbar = '<div class="tabbar" role="tablist">' + "".join(tabs) + "</div>"
    return (f"<style>\n{embed_font_faces()}\n{css}\n{_TAB_CSS}\n</style>\n"
            f"{tabbar}\n" + "\n".join(panels) + f"\n{_TAB_JS}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Scheda profilo document-factory (style guide HTML)")
    ap.add_argument("--profile", help="Nome profilo (cartella sotto profiles/)")
    ap.add_argument("--all", action="store_true", help="Pagina unica con tutti i profili a tab")
    ap.add_argument("--out", type=Path, help="Path HTML di output")
    ap.add_argument("--list", action="store_true", help="Elenca i profili disponibili")
    args = ap.parse_args()

    profiles = load_profiles()
    if not profiles:
        raise SystemExit(f"Nessun profilo in {PROFILES_DIR}")

    if args.list or (not args.profile and not args.all):
        cmd_list(profiles)
        return

    if args.all:
        for name in profiles:  # valida tutti i token (stesso gate del build)
            theme.load_tokens(PROFILES_DIR / name / "tokens.json")
        html = build_combined(profiles)
        out = args.out or (ENGINE_DIR.parent / "scheda-profili.html")
        out.write_text(html, encoding="utf-8")
        print(f"OK — scheda profili (tab): {out}  [{', '.join(profiles)}]")
        return

    if args.profile not in profiles:
        raise SystemExit(f"Profilo '{args.profile}' non trovato. Disponibili: {', '.join(profiles)}")

    company, style = profile_paths.split_profile(args.profile)
    theme.load_tokens(profile_paths.style_dir(PROFILES_DIR, company, style) / "tokens.json")  # gate token
    html = build_html(args.profile, profiles[args.profile])
    out = args.out or (ENGINE_DIR.parent / f"scheda-profilo-{company}-{style}.html")
    out.write_text(html, encoding="utf-8")
    print(f"OK — scheda profilo: {out}")


if __name__ == "__main__":
    main()
