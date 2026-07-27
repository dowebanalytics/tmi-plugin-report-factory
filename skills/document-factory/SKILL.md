---
name: document-factory
description: Esporta un documento Markdown in HTML/PDF (via Playwright) e/o DOCX/Google Doc brandizzato, con tema token-driven per profilo `company/stile` (es. TMI/tecnico, TMI/commerciale) e preflight bloccante. Attivala quando l'utente chiede un export brandizzato PDF/DOCX/Google Doc a partire da un Markdown o da un documento sorgente (Google Doc, Word, testo), distinto per tipo di documento (tecnico vs commerciale).
allowed-tools: Read, Write, Edit, Bash, Grep, Glob
---

# document-factory — regole operative

## Quando attivarsi

L'utente chiede di esportare/brandizzare un documento in PDF, HTML, DOCX o Google Doc,
specificando o lasciando dedurre il **tipo di documento** (tecnico vs commerciale). La
sorgente può essere un `.md`, ma anche un Google Doc / Word / testo incollato: in quel
caso **prima** ricostruisci un Markdown pulito, **poi** lancia il motore.

Se non è chiaro quale profilo usare, **chiedilo** — non indovinare.

## Pipeline (cosa fare)

1. **Ottieni il contenuto**. Se la sorgente non è già Markdown (Google Doc, Word,
   incollato), leggila e **ricostruisci un `.md` pulito** con front-matter YAML
   (`title`, `subtitle`, `client`, `eyebrow`, `period`, `version`, `date`, `cover`).
   Sistema ciò che l'export ha sfasato: tabelle in GFM, underscore, emoji, blocchi
   parametri/hit come code block, note/avvisi come callout `> [!NOTA]`/`[!ATTENZIONE]`.
   **Non inventare dati**: se un valore è illeggibile, segnalalo, non riempirlo.
2. **Scegli il profilo** (`company/stile`). Deducibile dal contesto: "audit/verifica/doc
   tecnica" → `TMI/tecnico`; "proposta/offerta al cliente" → `TMI/commerciale`. Se ambiguo, chiedi.
3. **Lancia il motore** col comando canonico di [HOW-TO.md](HOW-TO.md).
4. **Verifica**: se `build.py` esce in errore, il preflight ha rifiutato la consegna →
   i file NON sono in `--out-dir`. Correggi e rilancia. Su richiesta, apri l'HTML in un
   browser e fai uno screenshot per la conferma visiva.
5. **Consegna** i path all'utente. Per il Google Doc, segui HOW-TO.md §"Output Google Doc".

## Regole

1. **Il comando canonico vive in [HOW-TO.md](HOW-TO.md)** — leggilo prima di ogni
   esecuzione e seguilo così com'è scritto. Non copiarlo altrove: se cambia, si aggiorna
   solo lì.
2. **Preflight è un gate reale**: file consegnati SOLO se `build.py` esce senza errore.
   Non presentare come deliverable i file nella cartella temporanea dell'errore.
3. **Profilo obbligatorio** (forma `company/stile`): nessun default silenzioso.
4. **Google Doc**: richiede prima un `.docx`, poi upload col tool MCP `Google_Drive`.
   Non caricare l'HTML come Google Doc (perde font/CSS).
5. **Nessuna dipendenza da LibreOffice**. Il DOCX passa dal motore Node vendored
   (`vendor/tmi-document-formatter`), il PDF da Playwright.
6. **Blocchi avanzati** (metric card, tabelle raggruppate, finding con severità) non
   supportati in v1: non improvvisare markup HTML ad-hoc nel Markdown.

## Delega all'agente

Per un'esecuzione autonoma end-to-end (sorgente → MD → build → verifica → consegna) puoi
delegare all'agente **document-factory** (in `agents/`) o usare il comando `/document-factory`.

## File di riferimento

- [HOW-TO.md](HOW-TO.md) — comando canonico, setup, esempi, Google Doc, scheda profilo.
- `profiles/<company>/<stile>/example.md` — esempio di riferimento per ciascun profilo.
