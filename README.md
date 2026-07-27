# Document Factory

Trasforma un **Markdown** (o un documento sorgente: Google Doc, Word, testo) in un
**documento brandizzato** — HTML e PDF (via Playwright), DOCX e Google Doc — con un
**tema token-driven** diverso per **profilo** (`company/stile`, es. `TMI/tecnico`,
`TMI/commerciale`) e un **preflight bloccante** che rifiuta la consegna se qualcosa
esce dal tema (colore/font fuori whitelist, salto di livello nei titoli).

È confezionato come **plugin Claude Code**: si installa su un altro repo con un comando
e porta con sé skill, agente esecutore, comando slash e il motore.

## Architettura a livelli

| Livello | Cos'è | Dove |
|---|---|---|
| **Plugin** | il bundle installabile + manifest marketplace | `.claude-plugin/` |
| **Skill** | conoscenza + trigger (quando attivarsi, regole, gate) | `skills/document-factory/SKILL.md` |
| **Agent** | l'agente **esecutore** (autonomo: sorgente → MD → build → verifica → consegna) | `agents/document-factory.md` |
| **Command** | scorciatoia `/document-factory` | `commands/document-factory.md` |
| **Engine** | il **servizio** che rende (CLI Python) | `engine/` + `templates/` + `profiles/` |
| **Vendor** | motore DOCX Node imbarcato (fork snello di tmi-document-formatter) | `vendor/tmi-document-formatter/` |

## Installazione (in qualsiasi sessione Claude Code)

Il plugin si installa in **qualunque progetto/sessione Claude Code** — non serve clonarlo
a mano. Due passi: aggiungi il marketplace (questo repo), poi installa il plugin.

> **Repo privato.** È in `tag-manager-italia` come repo **privato**: la macchina che installa
> deve essere autenticata a GitHub con accesso all'organizzazione (`gh auth login`, oppure
> credenziali git valide). Senza accesso, `marketplace add` non riesce a clonare.

### A. Dentro una sessione Claude Code (slash command)

```text
/plugin marketplace add tag-manager-italia/tmi-plugin-document-factory
/plugin install document-factory@tmi-document-factory
```

- `tag-manager-italia/tmi-plugin-document-factory` = questo repo (accetta anche l'URL git completo
  `https://github.com/tag-manager-italia/tmi-plugin-document-factory.git`).
- `document-factory@tmi-document-factory` = `<nome-plugin>@<nome-marketplace>` (il marketplace si
  chiama `tmi-document-factory`, vedi `.claude-plugin/marketplace.json`).

Utile dopo l'install:
```text
/plugin list          # conferma che document-factory è installato e attivo
/reload-plugins       # ricarica i plugin nella sessione corrente (se non compare subito)
```

### B. Da terminale (CLI, non interattivo)

```bash
claude plugin marketplace add tag-manager-italia/tmi-plugin-document-factory
claude plugin install document-factory@tmi-document-factory
```

### C. Aggiornare all'ultima versione

```text
/plugin marketplace update          # rifà il fetch di questo repo
/plugin install document-factory@tmi-document-factory   # reinstalla l'ultima
```

Dopo l'install, esegui **una tantum** il setup del motore (sotto) sulla macchina che genera i documenti.

## Setup (una tantum)

```bash
# Python: HTML/PDF (sempre)
pip install -r requirements.txt
python -m playwright install chromium

# Node: solo per DOCX/Google Doc
cd vendor/tmi-document-formatter && npm install
```

> Su macOS/Linux il comando Python è spesso `python3` (e `pip3`). Su Windows `python`.

Requisiti runtime:
- **Python 3.9+** + **Chromium di Playwright** → HTML/PDF.
- **Node.js 18+** → DOCX.
- **`unzip`** sul PATH → DOCX (il preflight legge il .docx come zip). Nativo su
  macOS/Linux; su Windows usa Git Bash o installalo.
- **Connector Google Drive** in Claude → solo per il Google Doc.

Niente LibreOffice: il PDF nasce dall'HTML via Playwright. Testato su Windows;
codice cross-platform (pathlib, nessun binario Windows-only) → gira su macOS/Linux
con gli stessi requisiti.

## Uso

Da linguaggio naturale (skill/agente) oppure a riga di comando:

```bash
python engine/build.py \
  --md documento.md \
  --profile TMI/tecnico \
  --formats html,pdf,docx \
  --out-dir ./output
```

Comando canonico completo, front-matter, Google Doc e scheda profilo:
→ [skills/document-factory/HOW-TO.md](skills/document-factory/HOW-TO.md).

## Profili

`profiles/<company>/<stile>/` con `tokens.json` + `example.md`; asset condivisi in
`profiles/<company>/assets/`. Di serie: `TMI/tecnico` e `TMI/commerciale`. Aggiungerne uno
= copiare un `tokens.json`, cambiare gli **hex** (mantenendo i **nomi**-chiave colore, per
compatibilità col motore DOCX), aggiornare `profileMeta`/`assets`, scrivere un `example.md`.
Nessuna modifica al motore.

Scheda visuale di un profilo:
```bash
python engine/describe_profile.py --all --out schede.html
```

## Note di portabilità

- Il motore DOCX è **imbarcato** sotto `vendor/tmi-document-formatter/` (fork snello: solo
  `intake.js` + `docx_adapter.js` + `preflight.js` + `fonts/` + asset copertina). `node_modules`
  non è versionato: si installa con `npm install`.
- I path del motore vendored e dei font sono **sovrascrivibili** con le variabili d'ambiente
  `DOCUMENT_FACTORY_FORMATTER_DIR` e `DOCUMENT_FACTORY_FONTS_DIR` (utile per tenerli fuori dal repo).
- Il path **HTML/PDF è Python puro**: se non ti serve il DOCX, puoi ignorare Node/`unzip`.

## Provenienza

Motore "gemello" di `tmi-document-formatter` (di Guido Barbacci): stessa filosofia
(token JSON + preflight bloccante), ma con export PDF nativo via Playwright. Il path DOCX
riusa la pipeline di `tmi-document-formatter`, imbarcata qui sotto `vendor/`.

## Struttura

```
document-factory/
├── .claude-plugin/            # plugin.json + marketplace.json
├── skills/document-factory/   # SKILL.md + HOW-TO.md
├── agents/document-factory.md # agente esecutore
├── commands/document-factory.md
├── engine/                    # CLI Python: build.py + describe_profile.py + moduli
├── templates/                 # Jinja2 + CSS condivisi
├── schema/                    # JSON Schema dei token
├── profiles/TMI/{tecnico,commerciale}/  # tokens.json + example.md (+ assets/)
├── vendor/tmi-document-formatter/       # motore DOCX Node (fork snello)
└── requirements.txt
```
