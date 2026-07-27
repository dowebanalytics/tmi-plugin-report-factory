"""HTML -> PDF via Playwright. Porting diretto di render_pdf()/build_footer()
da ~/.claude/skills/skill-tmi-export-pdf/scripts/build_report.py."""
from __future__ import annotations

from pathlib import Path


def build_footer(footer_text: str) -> str:
    return f"""
<div style="
    font-family: -apple-system, 'Segoe UI', sans-serif;
    font-size: 8pt;
    color: #6B7280;
    width: 100%;
    padding: 0 18mm;
    display: flex;
    justify-content: space-between;
    align-items: center;
    box-sizing: border-box;
">
    <span>{footer_text}</span>
    <span>Pag. <span class="pageNumber"></span> / <span class="totalPages"></span></span>
</div>
""".strip()


def build_header(logo_html: str, header_text: str) -> str:
    return f"""
<style>.pdf-header-logo {{ height: 14px; width: auto; display: block; }}</style>
<div style="
    font-family: -apple-system, 'Segoe UI', sans-serif;
    font-size: 8.5pt;
    color: #6B7280;
    width: 100%;
    padding: 0 18mm 6px;
    margin-top: 6px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    box-sizing: border-box;
    border-bottom: 1px solid #E4E4E9;
">
    <div>{logo_html}</div>
    <span>{header_text}</span>
</div>
""".strip()


MARGIN_TOP = "16mm"
MARGIN_BOTTOM = "16mm"


async def render_pdf(
    html_path: Path,
    pdf_path: Path,
    footer_text: str,
    header_logo_html: str,
    header_text: str,
    has_cover: bool,
) -> None:
    """La cover (se presente) non porta l'header ripetuto: solo le pagine di
    contenuto (dalla 2 in poi) lo mostrano. Playwright non ha un modo nativo
    per escludere una pagina dall'header_template globale, quindi stampiamo
    due volte lo stesso documento (page_ranges diversi, stesso margin.top
    così l'impaginazione — e quindi pageNumber/totalPages — resta identica
    tra le due stampe) e uniamo i PDF risultanti."""
    from playwright.async_api import async_playwright
    from pypdf import PdfReader, PdfWriter

    footer = build_footer(footer_text)
    margin = {"top": MARGIN_TOP, "right": "0", "bottom": MARGIN_BOTTOM, "left": "0"}

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(f"file://{html_path.resolve()}", wait_until="networkidle")
        await page.emulate_media(media="print")

        if not has_cover:
            await page.pdf(
                path=str(pdf_path),
                format="A4",
                print_background=True,
                display_header_footer=True,
                header_template=build_header(header_logo_html, header_text),
                footer_template=footer,
                margin=margin,
            )
            await browser.close()
            return

        cover_pdf = pdf_path.with_suffix(".cover.tmp.pdf")
        content_pdf = pdf_path.with_suffix(".content.tmp.pdf")
        await page.pdf(
            path=str(cover_pdf),
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template="<div></div>",
            footer_template=footer,
            margin=margin,
            page_ranges="1",
        )
        await page.pdf(
            path=str(content_pdf),
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template=build_header(header_logo_html, header_text),
            footer_template=footer,
            margin=margin,
            page_ranges="2-",
        )
        await browser.close()

    writer = PdfWriter()
    for part in (cover_pdf, content_pdf):
        for pg in PdfReader(str(part)).pages:
            writer.add_page(pg)
    with open(pdf_path, "wb") as f:
        writer.write(f)
    cover_pdf.unlink()
    content_pdf.unlink()
