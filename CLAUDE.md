# Document Factory — istruzioni per l'AI

Plugin **Claude Code** che trasforma un Markdown (o un documento sorgente) in un
documento brandizzato — HTML/PDF via Playwright, DOCX/Google Doc via un motore Node
vendored — con tema **token-driven** per profilo (`company/stile`) e **preflight
bloccante**. È un **progetto a sé** (repo privato `tag-manager-italia/tmi-plugin-document-factory`),
staccato da TMI-Brain: qui si sviluppa, TMI-Brain lo **consuma** via `/plugin install`.

## Leggi prima

- **[README.md](README.md)** — cos'è, architettura a livelli, installazione come plugin.
- **[skills/document-factory/HOW-TO.md](skills/document-factory/HOW-TO.md)** — **fonte unica**
  del comando canonico (build, setup, Google Doc, scheda profilo). Se cambia il motore,
  si aggiorna SOLO qui: non duplicare il comando altrove.
- **[skills/document-factory/SKILL.md](skills/document-factory/SKILL.md)** — regole operative
  (quando attivarsi, pipeline, gate).

## Architettura (dove tocco cosa)

| Livello | Cartella | Quando modificarlo |
|---|---|---|
| Skill (trigger + regole) | `skills/document-factory/` | cambia il comportamento/attivazione |
| Agent (esecutore) | `agents/document-factory.md` | cambia come l'agente pilota la pipeline |
| Command | `commands/document-factory.md` | cambia lo slash-command |
| Engine (il servizio) | `engine/*.py` | logica di rendering/preflight/parse |
| Template | `templates/{base.html,style.css}` | layout/geometria HTML-PDF (condiviso tra profili) |
| Token profili | `profiles/<company>/<stile>/tokens.json` | colori/font/tipografia/logo per profilo |
| Vendor DOCX | `vendor/tmi-document-formatter/` | **NON editare a mano** (vedi sotto) |

## Setup sviluppo (una tantum)

```bash
pip install -r requirements.txt
python -m playwright install chromium
cd vendor/tmi-document-formatter && npm install   # solo per DOCX
```

Su macOS/Linux il comando può essere `python3`/`pip3`. `unzip` (preflight DOCX) è nativo
su Mac/Linux; su Windows serve Git Bash.

## Testare una modifica

Rigenera sempre gli esempi e verifica che il **preflight passi** (se `build.py` esce con
errore, i file NON sono stati consegnati):

```bash
python engine/build.py --md profiles/TMI/tecnico/example.md \
  --profile TMI/tecnico --formats html,pdf,docx --out-dir ./output
python engine/build.py --md profiles/TMI/commerciale/example.md \
  --profile TMI/commerciale --formats html,pdf,docx --out-dir ./output
```

Conferma visiva: apri l'HTML in un browser (screenshot). `output/` è gitignorato.
Scheda profilo: `python engine/describe_profile.py --all --out output/schede.html`.

## Regole operative

1. **Preflight è un gate reale.** Non aggirarlo, non presentare file temporanei come
   deliverable. Se fallisce per colore/font fuori tema → l'hex non è in `allowedColorHex`
   del profilo; se per salto titoli → è il Markdown sorgente.
2. **NON editare `vendor/tmi-document-formatter/` a mano.** È un fork snello del motore
   `tag-manager-italia/tmi-document-formatter` (solo `intake.js` + `docx_adapter.js` +
   `preflight.js` + `fonts` + asset cover). Una modifica alla logica DOCX va fatta **upstream**
   e ri-vendorata, altrimenti diverge in silenzio. `node_modules/` non si committa.
3. **Profilo sempre esplicito** (`company/stile`): nessun default silenzioso nel motore.
4. **Aggiungere un profilo** = copiare un `tokens.json`, cambiare gli **hex** (mai i
   **nomi**-chiave colore: servono al motore DOCX), aggiornare `profileMeta`/`assets`,
   scrivere un `example.md`. Validare contro `schema/tokens.schema.json`. Nessuna modifica
   a `engine/` o `templates/`. **Nuova company** = `profiles/<COMPANY>/assets/` (logo `.svg`+`.png`)
   + uno o più stili.
5. **Aspetto per-profilo nei token, geometria nei template.** Il template HTML/PDF è
   condiviso: un profilo cambia colori/font/tipografia/prominenza-logo via token, non
   duplicando il template. Solo una struttura HTML radicalmente diversa giustifica un template dedicato.
6. **Path vendored/font** sovrascrivibili via env `DOCUMENT_FACTORY_FORMATTER_DIR` /
   `DOCUMENT_FACTORY_FONTS_DIR` — non re-hardcodarli.
7. **Cross-platform**: solo `pathlib`, niente binari Windows-only. `.gitattributes` forza LF.

## Git

Identità e convenzioni: `git config user.email "73821824+matteo-zambon@users.noreply.github.com"`,
`user.name "Matteo Zambon"`. Messaggi in inglese, Conventional Commits. Commit/push solo su
richiesta. Trailer sessione AI:

```
Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
```

## Rapporto con TMI-Brain

TMI-Brain **non contiene** questo codice (il vecchio `code/document-factory` è stato dismesso):
lo installa come plugin. Sviluppo qui, consumo lì. Il gemello `tmi-document-formatter` resta
un repo separato (di cui `vendor/` è un estratto per il solo path DOCX).
