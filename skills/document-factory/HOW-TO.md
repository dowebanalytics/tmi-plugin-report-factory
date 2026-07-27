# Come si usa document-factory (comando canonico)

Questo file è la **fonte unica** del comando da eseguire. La skill e il comando
`/document-factory` lo leggono invece di duplicarlo in prosa — se cambia qualcosa
nel motore, si aggiorna solo qui.

## Dove sta il motore

- **Plugin installato**: la root del plugin è in `${CLAUDE_PLUGIN_ROOT}`. Il motore
  è `${CLAUDE_PLUGIN_ROOT}/engine/build.py`.
- **Sviluppo nel repo**: lancia dai comandi qui sotto sostituendo
  `${CLAUDE_PLUGIN_ROOT}` con la root del repo (dove sono `engine/`, `profiles/`, `vendor/`).

## Setup (una tantum per macchina)

```bash
# 1) dipendenze Python (HTML/PDF)
pip install -r "${CLAUDE_PLUGIN_ROOT}/requirements.txt"
python -m playwright install chromium

# 2) SOLO se ti serve l'output DOCX/Google Doc: dipendenze Node del motore vendored
cd "${CLAUDE_PLUGIN_ROOT}/vendor/tmi-document-formatter" && npm install

# 3) SOLO per l'ingest da documento con immagini (vedi sotto):
#    - .docx  -> pandoc (binario esterno): https://pandoc.org/installing.html
#    - .pdf   -> PyMuPDF (opzionale):       pip install PyMuPDF
```

Requisiti runtime:
- **Python 3.9+** e **Chromium di Playwright** → sempre (HTML/PDF).
- **Node.js 18+** → solo per `docx`.
- **`unzip`** sul PATH → solo per `docx` (il preflight DOCX legge il file .docx come
  archivio zip). Presente di default su macOS/Linux; su Windows usa Git Bash o installalo.
- **Connector Google Drive** autorizzato nella sessione Claude → solo per il Google Doc.

**Nessun LibreOffice richiesto**: il PDF nasce dall'HTML via Playwright.

## Comando

```bash
python "${CLAUDE_PLUGIN_ROOT}/engine/build.py" \
  --md <percorso/al/documento.md> \
  --profile <company/stile> \
  --formats html,pdf,docx \
  --out-dir <cartella/di/output>
```

- `--md`: il Markdown sorgente, con front-matter YAML (`title`, `subtitle`, `client`,
  `eyebrow`, `target_url`, `period`, `version`, `date`, `cover: minimal|full|none`).
- `--profile`: profilo nella forma `company/stile` (di serie: `TMI/tecnico`, `TMI/commerciale`).
  Nessun default silenzioso: va sempre specificato.
- `--formats`: sottoinsieme di `html,pdf,docx`, separati da virgola.
- `--out-dir`: dove copiare i file finali (creata se non esiste). Se il preflight
  (gate di conformità) fallisce, **nessun file viene copiato qui** — l'errore indica
  la cartella temporanea con i file di debug.

Ogni flag di front-matter è sovrascrivibile da CLI con l'omonimo `--flag`
(es. `--title "..."`, `--client "..."`, `--date "Luglio 2026"`).

> **`date`**: se il front-matter non ha `date`, la copertina usa la data di oggi.
> Per bloccarla passa `date: <mese anno>` nel front-matter o `--date "..."`.

## Output Google Doc

Il motore produce solo file locali (`html`/`pdf`/`docx`). Per un **Google Doc**:

1. Genera il `.docx` (`--formats docx`).
2. Leggi il file prodotto e codificalo in base64.
3. Chiama il tool MCP `Google_Drive create_file` con:
   - `title`: nome del documento
   - `base64Content`: il contenuto codificato
   - `contentMimeType`: `application/vnd.openxmlformats-officedocument.wordprocessingml.document`
   - **non** impostare `disableConversionToGoogleType` (default = converte in Google Doc nativo)
4. Il risultato contiene l'URL del Google Doc creato — restituiscilo all'utente.

Questo step lo esegue Claude (serve il tool MCP), non lo script Python.

## Immagini nel documento

Il motore rende un **blocco immagine** in tutti i formati (HTML/PDF via `<figure>`+base64
inline; DOCX via `ImageRun` centrato + didascalia). Sintassi nel Markdown:

```markdown
![Didascalia del grafico](assets/img/fig-01.png)
```

- `src` **relativo alla cartella del `.md`** (o assoluto, o `http(s)`/`data:`). Per il DOCX
  il file viene letto dal disco; per il PDF viene **embeddato in base64** (Playwright non
  risolve i path relativi dalla cartella temporanea).
- L'**alt** diventa la didascalia (`<figcaption>` / paragrafo caption sotto l'immagine).
- Larghezza: fit alla colonna; un `<img style="width:Xin">` (es. da pandoc) viene rispettato.
- Le immagini **non** passano dal gate colore/font del preflight (sono raster, non testo).

### Ingest da documento con immagini incorporate

Quando la sorgente **non** è un Markdown ma un documento che contiene già le immagini
(Word `.docx`, Google Doc, PDF) e **non** hai i file immagine sciolti, usa `ingest_doc.py`:
estrae i binari **e** ne preserva la posizione nel testo, producendo un `.md` con
`![didascalia](assets/img/...)` pronto per la build.

```bash
python "${CLAUDE_PLUGIN_ROOT}/engine/ingest_doc.py" \
  --source documento.docx --out-dir ./ingested \
  --title "..." --client "..." --profile TMI/tecnico --cover full
# poi:
python "${CLAUDE_PLUGIN_ROOT}/engine/build.py" \
  --md ./ingested/draft.md --profile TMI/tecnico --formats html,pdf,docx --out-dir ./output
```

- **`.docx`** (anche Google Doc esportato in `.docx`): via **pandoc** (`--extract-media`),
  che mantiene l'ancoraggio immagine↔testo. Le `<img>` vengono normalizzate in `![](...)`,
  fondendo la riga-didascalia adiacente (disattiva con `--no-captions`).
- **`.pdf`**: via **PyMuPDF**; posizione approssimata (testo + immagini per pagina) — preferisci
  il `.docx` quando puoi.
- **Google Doc**: scaricalo **prima** in `.docx` col connettore Drive (`download_file_content`,
  `exportMimeType` docx — lo fa Claude), poi passa il `.docx` a `ingest_doc.py`. Il connettore
  in modalità testo **non** restituisce le immagini: l'export `.docx` sì.
- Output: `<out-dir>/draft.md` + `<out-dir>/assets/img/…`. **Tieni insieme** `.md` e `assets/`
  (i path sono relativi). **Rivedi sempre** il `draft.md` (front-matter, didascalie, gerarchia
  titoli) prima della build.

## Scheda profilo (style guide leggibile)

`describe_profile.py` genera una style guide HTML di un profilo — palette (con hex e
uso), tipografia resa in Montserrat reale, callout, copertina, tono e quando usarlo.

```bash
python "${CLAUDE_PLUGIN_ROOT}/engine/describe_profile.py" --list                 # elenca i profili (non crea file)
python "${CLAUDE_PLUGIN_ROOT}/engine/describe_profile.py" --profile TMI/tecnico --out scheda.html
python "${CLAUDE_PLUGIN_ROOT}/engine/describe_profile.py" --all --out schede.html # tutti i profili, a tab
```

L'HTML è self-contained (font + logo embeddati). Si può pubblicare come artifact.

## Profili e asset

I profili stanno in `profiles/<company>/<stile>/` (`tokens.json` + `example.md`), gli asset
condivisi in `profiles/<company>/assets/`. Un profilo è identificato da `company/stile`
(es. `TMI/tecnico`). Per aggiungerne uno: copia un `tokens.json` esistente, cambia gli
**hex** (mantieni i **nomi**-chiave colore — è ciò che lo rende compatibile col motore DOCX
vendored), aggiorna `profileMeta`/`assets`, scrivi un `example.md`. Nessuna modifica al motore.
