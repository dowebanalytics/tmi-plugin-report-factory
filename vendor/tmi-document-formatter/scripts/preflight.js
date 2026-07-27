#!/usr/bin/env node
/**
 * Preflight — Guida di Formattazione Documenti v2
 *
 * Blocco OBBLIGATORIO prima di consegnare qualunque output della skill.
 * Se anche un solo controllo fallisce, il preflight esce con codice != 0
 * e l'output NON deve essere consegnato all'utente.
 *
 * Controlli:
 *  1. Colori e font: ogni colore/font nel file generato deve essere tra i
 *     token ammessi (tokens.allowedColorHex / tokens.allowedFonts).
 *  2. Gerarchia titoli: nessun salto di livello in content.json (H2->H4 ecc.).
 *  3. Larghezza tabelle e margini: colonne che sommano alla larghezza pagina,
 *     margini di pagina conformi al layout dei token (solo DOCX).
 *  4. Componenti obbligatori: intestazione, piè di pagina con numerazione,
 *     tag/badge di copertina (solo DOCX/PPTX/XLSX dove applicabile).
 *
 * Uso:
 *   node preflight.js --content <content.json> --tokens <tokens.json> --outputs <f1.docx,f2.pdf,f3.pptx,...>
 *
 * Exit code 0 = conforme, si può consegnare.
 * Exit code 1 = NON conforme, consegna vietata.
 */
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

function parseArgs() {
  const args = process.argv.slice(2);
  const out = { outputs: [] };
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--content') out.content = args[++i];
    else if (args[i] === '--tokens') out.tokens = args[++i];
    else if (args[i] === '--outputs') out.outputs = args[++i].split(',').map(s => s.trim()).filter(Boolean);
  }
  return out;
}

const ARGS = parseArgs();
if (!ARGS.content || !ARGS.tokens || ARGS.outputs.length === 0) {
  console.error('Uso: node preflight.js --content <content.json> --tokens <tokens.json> --outputs <f1,f2,...>');
  process.exit(2);
}

const TOKENS = JSON.parse(fs.readFileSync(ARGS.tokens, 'utf8'));
const CONTENT = JSON.parse(fs.readFileSync(ARGS.content, 'utf8'));
const ALLOWED_COLORS = new Set(TOKENS.allowedColorHex.map(h => h.toUpperCase()));
const ALLOWED_FONTS = new Set(TOKENS.fonts ? Object.values(TOKENS.fonts) : TOKENS.allowedFonts);

const errors = [];
const warnings = [];

// ---------- 1. Struttura content.json: gerarchia titoli ----------
function checkHeadingHierarchy() {
  const order = { h1: 1, h2: 2, h3: 3, h4: 4 };
  let last = 0;
  CONTENT.sections.forEach((b, i) => {
    if (!['h1', 'h2', 'h3', 'h4'].includes(b.type)) return;
    const lvl = order[b.type];
    if (last !== 0 && lvl > last + 1) {
      errors.push(`Gerarchia titoli: blocco #${i} "${b.text}" è ${b.type.toUpperCase()} ma il titolo precedente era di livello ${last} — salto non consentito (es. H2 seguito da H4).`);
    }
    last = lvl;
  });
}

// ---------- 2. Struttura content.json: variant/status validi ----------
function checkVariantsAndStatus() {
  const validCallouts = new Set(Object.keys(TOKENS.components.callouts));
  const validStatus = new Set(Object.keys(TOKENS.components.statusBadge));
  CONTENT.sections.forEach((b, i) => {
    if (b.type === 'callout' && !validCallouts.has(b.variant)) {
      errors.push(`Blocco #${i}: variant callout "${b.variant}" non è tra i token ammessi (${[...validCallouts].join(', ')}).`);
    }
    if (b.type === 'chipsRow' && !['categoria', 'tag'].includes(b.variant)) {
      errors.push(`Blocco #${i}: variant chipsRow "${b.variant}" non ammessa (categoria|tag).`);
    }
    if ((b.type === 'finding' || b.type === 'scorecard') && !['critical', 'warning', 'success', 'info'].includes(b.severity)) {
      errors.push(`Blocco #${i} (${b.type}): severity "${b.severity}" non ammessa (critical|warning|success|info).`);
    }
    if (b.type === 'groupedTable') {
      b.groups.forEach(g => g.rows.forEach(r => r.forEach(v => {
        if (typeof v === 'object' && v.status && !validStatus.has(v.status)) {
          errors.push(`groupedTable: status "${v.status}" non è tra i token ammessi (${[...validStatus].join(', ')}).`);
        }
      })));
    }
    if (b.type === 'table' || b.type === 'groupedTable') {
      const n = b.headers.length;
      const rows = b.type === 'table' ? b.rows : b.groups.flatMap(g => g.rows);
      rows.forEach((r, ri) => { if (r.length !== n) errors.push(`Blocco #${i}, riga ${ri}: ${r.length} celle ma l'intestazione ne ha ${n}.`); });
    }
  });
}

// ---------- helper: shell unzip -p ----------
function unzipText(archive, entry) {
  try { return execFileSync('unzip', ['-p', archive, entry], { encoding: 'utf8' }); }
  catch (e) { return null; }
}
function unzipList(archive) {
  try { return execFileSync('unzip', ['-Z1', archive], { encoding: 'utf8' }).split('\n').filter(Boolean); }
  catch (e) { return []; }
}

// ---------- 3. Validazione DOCX ----------
function checkDocx(file) {
  const xmlFiles = unzipList(file).filter(n => /word\/(document|header\d*|footer\d*)\.xml$/.test(n));
  if (xmlFiles.length === 0) { errors.push(`${file}: impossibile leggere il contenuto XML del docx.`); return; }
  let allXml = '';
  let hasHeader = false, hasFooter = false, hasPageNum = false;
  xmlFiles.forEach(n => {
    const xml = unzipText(file, n) || '';
    allXml += xml;
    if (/header\d*\.xml$/.test(n) && xml.trim().length > 200) hasHeader = true;
    if (/footer\d*\.xml$/.test(n)) { if (xml.trim().length > 200) hasFooter = true; if (/PAGE|NUMPAGES/.test(xml)) hasPageNum = true; }
  });

  // colori: w:color w:val="XXXXXX" e fill="XXXXXX"
  const colorMatches = [...allXml.matchAll(/(?:w:color w:val|w:fill|fill)="([0-9A-Fa-f]{6})"/g)].map(m => m[1].toUpperCase());
  const badColors = [...new Set(colorMatches)].filter(c => c !== 'AUTO' && !ALLOWED_COLORS.has(c));
  if (badColors.length) errors.push(`${file}: colori fuori dai token trovati nel DOCX: ${badColors.join(', ')}`);

  // font: w:rFonts w:ascii="..."
  const fontMatches = [...allXml.matchAll(/w:(?:ascii|hAnsi)="([^"]+)"/g)].map(m => m[1]);
  const badFonts = [...new Set(fontMatches)].filter(f => !ALLOWED_FONTS.has(f));
  if (badFonts.length) errors.push(`${file}: font fuori dai token trovati nel DOCX: ${badFonts.join(', ')}`);

  // componenti obbligatori
  if (!hasHeader) errors.push(`${file}: intestazione (header) mancante o vuota.`);
  if (!hasFooter) errors.push(`${file}: piè di pagina (footer) mancante o vuoto.`);
  if (!hasPageNum) errors.push(`${file}: piè di pagina senza numerazione di pagina (campo PAGE/NUMPAGES).`);

  // margini pagina
  const marginMatch = allXml.match(/<w:pgMar[^>]*w:top="(\d+)"[^>]*w:right="(\d+)"[^>]*w:bottom="(\d+)"[^>]*w:left="(\d+)"/);
  if (marginMatch) {
    const [, top, , , left] = marginMatch.map(Number);
    const expected = TOKENS.layout.pageMarginTwips;
    if (Math.abs(top - expected) > 5 || Math.abs(left - expected) > 5) {
      errors.push(`${file}: margini pagina (${top}/${left} twips) diversi da quelli previsti dai token (${expected} twips ≈ ${TOKENS.layout.pageMarginCm}cm).`);
    }
  } else {
    warnings.push(`${file}: impossibile individuare i margini pagina (w:pgMar) per il controllo automatico.`);
  }

  // larghezza tabelle: somma gridCol per ogni tbl deve essere <= contentWidth (+tolleranza 20dxa)
  const tables = allXml.split('<w:tbl>').slice(1);
  tables.forEach((t, i) => {
    const body = t.split('</w:tbl>')[0];
    const cols = [...body.matchAll(/<w:gridCol w:w="(\d+)"/g)].map(m => Number(m[1]));
    if (cols.length) {
      const sum = cols.reduce((a, b) => a + b, 0);
      if (sum > TOKENS.layout.contentWidthDXA + 20) {
        errors.push(`${file}: tabella #${i + 1} larga ${sum} DXA, oltre la larghezza contenuto consentita (${TOKENS.layout.contentWidthDXA} DXA).`);
      }
    }
  });
}

// ---------- 4. Validazione HTML ----------
function checkHtml(file) {
  const html = fs.readFileSync(file, 'utf8');
  const hexes = [...html.matchAll(/#([0-9A-Fa-f]{6})\b/g)].map(m => m[1].toUpperCase());
  const badColors = [...new Set(hexes)].filter(c => !ALLOWED_COLORS.has(c));
  if (badColors.length) errors.push(`${file}: colori fuori dai token trovati nell'HTML: ${badColors.join(', ')}`);
  const fontFamilies = [...html.matchAll(/font-family:\s*'([^',]+)'/g)].map(m => m[1]);
  const badFonts = [...new Set(fontFamilies)].filter(f => !ALLOWED_FONTS.has(f));
  if (badFonts.length) errors.push(`${file}: font fuori dai token trovati nell'HTML: ${badFonts.join(', ')}`);
  if (!/class="page-footer"/.test(html)) errors.push(`${file}: piè di pagina (.page-footer) mancante.`);
  if ((CONTENT.meta.cover || 'minimal') === 'full' && CONTENT.meta.coverTag && !/class="rect-tag"/.test(html)) errors.push(`${file}: tag di copertina mancante nonostante meta.coverTag sia impostato con cover:"full".`);
}

// ---------- 5. Validazione PPTX ----------
function checkPptx(file) {
  const entries = unzipList(file).filter(n => /ppt\/slides\/slide\d+\.xml$/.test(n));
  if (!entries.length) { errors.push(`${file}: nessuna slide trovata nel pptx.`); return; }
  let allXml = '';
  entries.forEach(n => { allXml += unzipText(file, n) || ''; });
  const colorMatches = [...allXml.matchAll(/srgbClr val="([0-9A-Fa-f]{6})"/g)].map(m => m[1].toUpperCase());
  const badColors = [...new Set(colorMatches)].filter(c => !ALLOWED_COLORS.has(c));
  if (badColors.length) errors.push(`${file}: colori fuori dai token trovati nel PPTX: ${badColors.join(', ')}`);
  const fontMatches = [...allXml.matchAll(/typeface="([^"]+)"/g)].map(m => m[1]).filter(f => !f.startsWith('+'));
  const badFonts = [...new Set(fontMatches)].filter(f => !ALLOWED_FONTS.has(f));
  if (badFonts.length) errors.push(`${file}: font fuori dai token trovati nel PPTX: ${badFonts.join(', ')}`);
}

// ---------- 6. Validazione XLSX ----------
function checkXlsx(file) {
  const stylesXml = unzipText(file, 'xl/styles.xml') || '';
  const colorMatches = [...stylesXml.matchAll(/rgb="(?:FF)?([0-9A-Fa-f]{6})"/g)].map(m => m[1].toUpperCase());
  const badColors = [...new Set(colorMatches)].filter(c => c !== '000000' && c !== 'FFFFFF' && !ALLOWED_COLORS.has(c));
  const reallyBad = badColors.filter(c => !ALLOWED_COLORS.has(c));
  if (reallyBad.length) errors.push(`${file}: colori fuori dai token trovati nell'XLSX: ${reallyBad.join(', ')}`);
  const fontMatches = [...stylesXml.matchAll(/<name val="([^"]+)"/g)].map(m => m[1]);
  const badFonts = [...new Set(fontMatches)].filter(f => !ALLOWED_FONTS.has(f) && f !== 'Calibri');
  if (badFonts.length) errors.push(`${file}: font fuori dai token trovati nell'XLSX (oltre al default Calibri non stilizzato): ${badFonts.join(', ')}`);
}

// ---------- 7. Validazione Markdown (basica) ----------
function checkMd(file) {
  const md = fs.readFileSync(file, 'utf8');
  const hexes = [...md.matchAll(/#([0-9A-Fa-f]{6})\b/g)].map(m => m[1].toUpperCase());
  const badColors = hexes.filter(c => c !== TOKENS.colors.primary.hex.toUpperCase() && !ALLOWED_COLORS.has(c));
  if (badColors.length) warnings.push(`${file}: hex color-like string nel markdown non riconosciuto come token: ${badColors.join(', ')} (verificare non sia testo libero legittimo).`);
}

// ---------- 8. Validazione PDF (integrità, eredita dal DOCX) ----------
function checkPdf(file) {
  const stat = fs.existsSync(file) ? fs.statSync(file) : null;
  if (!stat || stat.size < 2000) errors.push(`${file}: PDF assente o troppo piccolo, probabile conversione fallita.`);
}

// ================= Esecuzione =================
checkHeadingHierarchy();
checkVariantsAndStatus();

ARGS.outputs.forEach(file => {
  if (!fs.existsSync(file)) { errors.push(`File di output dichiarato ma non trovato: ${file}`); return; }
  const ext = path.extname(file).toLowerCase();
  if (ext === '.docx') checkDocx(file);
  else if (ext === '.html') checkHtml(file);
  else if (ext === '.md') checkMd(file);
  else if (ext === '.pptx') checkPptx(file);
  else if (ext === '.xlsx') checkXlsx(file);
  else if (ext === '.pdf') checkPdf(file);
  else warnings.push(`Estensione non riconosciuta dal preflight, nessun controllo eseguito: ${file}`);
});

// ================= Esito =================
console.log('--- PREFLIGHT — Guida di Formattazione Documenti v2 ---');
console.log(`Content:  ${ARGS.content}`);
console.log(`Tokens:   ${ARGS.tokens} (v${TOKENS.version})`);
console.log(`Outputs:  ${ARGS.outputs.join(', ')}`);
console.log('');

if (warnings.length) {
  console.log(`Avvisi (non bloccanti, ${warnings.length}):`);
  warnings.forEach(w => console.log(`  ⚠ ${w}`));
  console.log('');
}

if (errors.length) {
  console.log(`FALLITO — ${errors.length} violazione/i trovate. CONSEGNA VIETATA.`);
  errors.forEach(e => console.log(`  ✗ ${e}`));
  process.exit(1);
} else {
  console.log('OK — tutti i controlli superati. Consegna consentita.');
  process.exit(0);
}
