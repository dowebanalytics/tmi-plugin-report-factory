---
description: Trasforma un documento sorgente in un documento brandizzato HTML/PDF/DOCX/Google Doc con document-factory (profilo company/stile, preflight bloccante).
argument-hint: <sorgente .md|GoogleDoc|Word|testo> <profilo company/stile> [formati]
allowed-tools: Read, Write, Edit, Bash, Grep, Glob
---

Esegui la pipeline di **document-factory** sugli argomenti: `$ARGUMENTS`

Interpreta gli argomenti così:
- **1° = sorgente**: path a un `.md`, URL di un Google Doc, un `.docx`/testo. Se non è già
  Markdown, ricostruisci prima un `.md` pulito con front-matter (`title`, `subtitle`,
  `client`, `eyebrow`, `period`, `version`, `date`, `cover`), sistemando tabelle/underscore/
  emoji/callout. **Non inventare dati.**
- **2° = profilo** nella forma `company/stile` (es. `TMI/tecnico`, `TMI/commerciale`).
  Se manca e non è deducibile dal contesto, **chiedilo** — nessun default silenzioso.
- **3° = formati** (opzionale, default `html,pdf`): sottoinsieme di `html,pdf,docx`.

Poi:
1. Leggi [la HOW-TO della skill](../skills/document-factory/HOW-TO.md) — è la fonte unica
   del comando canonico e del setup. Seguila com'è scritta.
2. Lancia `python "${CLAUDE_PLUGIN_ROOT}/engine/build.py" --md <md> --profile <profilo>
   --formats <formati> --out-dir <cartella>`.
3. **Gate preflight**: se il comando esce in errore, i file NON sono stati consegnati —
   correggi e rilancia. Non presentare i file temporanei come deliverable.
4. Consegna i path finali. Per un Google Doc, segui HOW-TO §"Output Google Doc".

Per un'esecuzione autonoma più articolata puoi delegare all'agente `document-factory`.
