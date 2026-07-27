#!/usr/bin/env node
/**
 * Adapter DOCX — Guida di Formattazione Documenti v2
 *
 * Legge tokens/design-tokens.json + un content.json (schema/content.schema.json)
 * e produce un .docx usando SOLO i token dichiarati. Nessuno stile ad-hoc:
 * qualunque colore/font/dimensione qui dentro proviene da tokens.json.
 *
 * Uso:
 *   node docx_adapter.js <content.json> <output.docx> [tokens.json]
 */
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  Header, Footer, PageNumber, LevelFormat, ImageRun,
  PageBreak, VerticalAlign, UnderlineType,
} = require('docx');

// ---------- CLI args ----------
const [, , contentPath, outputPath, tokensPathArg] = process.argv;
if (!contentPath || !outputPath) {
  console.error('Uso: node docx_adapter.js <content.json> <output.docx> [tokens.json]');
  process.exit(1);
}
const tokensPath = tokensPathArg || path.join(__dirname, '..', 'tokens', 'design-tokens.json');
const TOKENS = JSON.parse(fs.readFileSync(tokensPath, 'utf8'));
const CONTENT = JSON.parse(fs.readFileSync(contentPath, 'utf8'));

// ---------- Helpers sui token ----------
function col(name) {
  const c = TOKENS.colors[name];
  if (!c) throw new Error(`Token colore mancante: "${name}". Nessuno stile ad-hoc consentito: aggiungilo a tokens/design-tokens.json.`);
  return c.hex;
}
function font(key) { return TOKENS.fonts[key]; }
function pt2half(p) { return Math.round(p * 2); } // pt -> size (half-points, docx)
function pt2eighths(p) { return Math.round(p * 8); } // pt -> border size (eighths of punto)
function pt2dxa(p) { return Math.round(p * 20); } // pt -> dxa (spacing)
const TY = TOKENS.typography;
const CMP = TOKENS.components;
const CONTENT_WIDTH = TOKENS.layout.contentWidthDXA;

function weight(w) { return w === 'bold' || w === 'semibold'; }

// Logo (PNG) opzionale: reso solo se meta.logoPath è impostato e il file esiste.
// Non tocca gli altri consumatori del motore (che non passano logoPath).
function pngSize(buf) { return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) }; } // IHDR
function logoImage(logoPath, heightPx) {
  if (!logoPath || !fs.existsSync(logoPath)) return null;
  const data = fs.readFileSync(logoPath);
  let w = 3.5, h = 1;
  try { const s = pngSize(data); if (s.w && s.h) { w = s.w; h = s.h; } } catch (e) { /* ratio di default */ }
  return new ImageRun({
    type: 'png', data,
    transformation: { width: Math.round(heightPx * (w / h)), height: heightPx },
    altText: { name: 'logo', title: 'Logo', description: 'Logo aziendale' },
  });
}

// ---------- Blocchi di base ----------
function heading(level, text) {
  const spec = TY[level];
  const headingLevelMap = { h1: HeadingLevel.HEADING_1, h2: HeadingLevel.HEADING_2, h3: HeadingLevel.HEADING_3, h4: HeadingLevel.HEADING_4 };
  const displayText = spec.textTransform === 'uppercase' ? text.toUpperCase() : text;
  const paraOpts = {
    heading: headingLevelMap[level],
    spacing: { before: level === 'h1' ? 420 : 220, after: level === 'h1' ? 220 : 110 },
    children: [new TextRun({ text: displayText, bold: weight(spec.weight), size: pt2half(spec.sizePt), color: col(spec.color), font: font(spec.font) })],
  };
  if (level === 'h1') {
    paraOpts.indent = { left: CMP.h1Style.indentTwips };
    paraOpts.border = { left: { style: BorderStyle.SINGLE, size: pt2eighths(CMP.h1Style.borderLeft.widthPt), color: col(CMP.h1Style.borderLeft.color), space: 10 } };
  }
  return new Paragraph(paraOpts);
}
function paragraph(text) {
  const spec = TY.body;
  return new Paragraph({
    spacing: { after: pt2dxa(spec.spacingAfterPt), before: pt2dxa(spec.spacingBeforePt), line: Math.round(spec.lineHeight * 240) },
    children: [new TextRun({ text, size: pt2half(spec.sizePt), color: col(spec.color), font: font(spec.font) })],
  });
}
function paragraphMixed(parts) {
  const spec = TY.body;
  const codeSpec = TY.codeInline;
  const children = parts.map(p => {
    if (p.code) {
      return new TextRun({
        text: p.text, font: font(codeSpec.font), size: pt2half(codeSpec.sizePt), color: col(codeSpec.color),
        underline: { type: UnderlineType.DASH, color: col(codeSpec.underlineColor) },
      });
    }
    return new TextRun({ text: p.text, size: pt2half(spec.sizePt), color: col(spec.color), font: font(spec.font), bold: !!p.bold });
  });
  return new Paragraph({ spacing: { after: pt2dxa(spec.spacingAfterPt), line: Math.round(spec.lineHeight * 240) }, children });
}
// Parsa **grassetto** e `codice` inline in un testo semplice -> [{text,bold?,code?}]
function mdInline(text) {
  const t = String(text == null ? '' : text);
  const parts = []; const re = /(\*\*([^*]+)\*\*|`([^`]+)`)/g; let last = 0, m;
  while ((m = re.exec(t))) {
    if (m.index > last) parts.push({ text: t.slice(last, m.index) });
    if (m[2] !== undefined) parts.push({ text: m[2], bold: true });
    else parts.push({ text: m[3], code: true });
    last = re.lastIndex;
  }
  if (last < t.length) parts.push({ text: t.slice(last) });
  return parts.length ? parts : [{ text: '' }];
}
// Runs DOCX da un testo con markup inline; forceBold forza il grassetto (celle header).
function inlineRunsDocx(text, spec, forceBold) {
  const codeSpec = TY.codeInline;
  return mdInline(text).map(p => {
    if (p.code) return new TextRun({ text: p.text, font: font(codeSpec.font), size: pt2half(spec.sizePt), color: col(codeSpec.color), underline: { type: UnderlineType.DASH, color: col(codeSpec.underlineColor) } });
    return new TextRun({ text: p.text, size: pt2half(spec.sizePt), color: col(spec.color), font: font(spec.font), bold: !!forceBold || !!p.bold });
  });
}
function bulletList(items) {
  return items.map(it => {
    const isObj = typeof it === 'object';
    const text = isObj ? it.text : it;
    const level = isObj ? (it.level || 0) : 0;
    return new Paragraph({
      numbering: { reference: 'stile-bullets', level },
      spacing: { after: 90, line: 280 },
      children: inlineRunsDocx(text, TY.body),
    });
  });
}
function numberedList(items) {
  return items.map(it => new Paragraph({
    numbering: { reference: 'stile-numbers', level: 0 },
    spacing: { after: 90, line: 280 },
    children: inlineRunsDocx(typeof it === 'object' ? it.text : it, TY.body),
  }));
}
function cell(text, { bold = false, color = col(TY.tableCell.color), fill = null, width = 2000, align = AlignmentType.LEFT, columnSpan } = {}) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    columnSpan,
    shading: fill ? { type: ShadingType.CLEAR, fill } : undefined,
    verticalAlign: VerticalAlign.CENTER,
    margins: { top: 100, bottom: 100, left: 120, right: 120 },
    children: [new Paragraph({ alignment: align, children: mdInline(text).map(p => new TextRun({ text: p.text, bold: bold || !!p.bold, size: pt2half(TY.tableCell.sizePt), color, font: font(TY.tableCell.font) })) })],
  });
}
function table(headers, rows) {
  const n = headers.length;
  const colWidth = Math.floor(CONTENT_WIDTH / n);
  const widths = headers.map((_, i) => (i === n - 1 ? CONTENT_WIDTH - colWidth * (n - 1) : colWidth));
  const headerRow = new TableRow({ tableHeader: true, children: headers.map((h, i) => cell(h, { bold: true, fill: col(CMP.tableHeader.bg), color: col(CMP.tableHeader.text), width: widths[i] })) });
  const dataRows = rows.map((r, ri) => new TableRow({ children: r.map((v, i) => cell(v, { fill: ri % 2 === 1 ? col(CMP.tableAltRow.bg) : null, width: widths[i] })) }));
  return new Table({ width: { size: CONTENT_WIDTH, type: WidthType.DXA }, columnWidths: widths, rows: [headerRow, ...dataRows] });
}
function groupRow(label, span) {
  return new TableRow({ children: [new TableCell({
    width: { size: CONTENT_WIDTH, type: WidthType.DXA }, columnSpan: span,
    shading: { type: ShadingType.CLEAR, fill: col(CMP.groupRow.bg) },
    margins: { top: 80, bottom: 80, left: 150, right: 150 },
    children: [new Paragraph({ children: [new TextRun({ text: label.toUpperCase(), bold: true, size: pt2half(TY.h4.sizePt) + 2, color: col(CMP.groupRow.text), font: font(TY.body.font) })] })],
  })] });
}
function groupedTable(headers, groups, totalRow) {
  const n = headers.length;
  const colWidth = Math.floor(CONTENT_WIDTH / n);
  const widths = headers.map((_, i) => (i === n - 1 ? CONTENT_WIDTH - colWidth * (n - 1) : colWidth));
  const headerRow = new TableRow({ tableHeader: true, children: headers.map((h, i) => cell(h, { bold: true, fill: col(CMP.tableHeader.bg), color: col(CMP.tableHeader.text), width: widths[i], align: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER })) });
  const rows = [headerRow];
  groups.forEach(g => {
    rows.push(groupRow(g.label, n));
    g.rows.forEach(r => {
      rows.push(new TableRow({ children: r.map((v, i) => {
        const isObj = typeof v === 'object';
        const text = isObj ? v.text : v;
        const statusColor = isObj && v.status ? col(CMP.statusBadge[v.status].color) : undefined;
        return cell(text, { width: widths[i], align: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER, bold: !!statusColor, color: statusColor });
      }) }));
    });
  });
  if (totalRow) {
    rows.push(new TableRow({ children: totalRow.map((v, i) => cell(v, { bold: true, fill: col(CMP.totalRow.bg), width: widths[i], align: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER })) }));
  }
  return new Table({ width: { size: CONTENT_WIDTH, type: WidthType.DXA }, columnWidths: widths, rows });
}
function callout(variant, title, text) {
  const spec = CMP.callouts[variant];
  if (!spec) throw new Error(`Variant callout sconosciuta: "${variant}". Valori ammessi: ${Object.keys(CMP.callouts).join(', ')}`);
  const label = (title || variant.toUpperCase()) + (spec.icon ? '' : '');
  const labelText = spec.icon ? `${spec.icon} ${label}` : label;
  const fg = col(spec.fg);
  const bg = col(spec.bg);
  return new Table({
    width: { size: CONTENT_WIDTH, type: WidthType.DXA }, columnWidths: [CONTENT_WIDTH],
    borders: {
      top: { style: BorderStyle.SINGLE, size: 4, color: fg }, bottom: { style: BorderStyle.SINGLE, size: 4, color: fg },
      left: { style: BorderStyle.SINGLE, size: 24, color: fg }, right: { style: BorderStyle.SINGLE, size: 4, color: fg },
    },
    rows: [new TableRow({ children: [new TableCell({
      width: { size: CONTENT_WIDTH, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: bg },
      margins: { top: 140, bottom: 140, left: 200, right: 200 },
      children: [
        new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: labelText.toUpperCase(), bold: true, size: 20, color: fg, font: font(TY.body.font) })] }),
        new Paragraph({ children: [new TextRun({ text, size: 20, color: col(TY.body.color), font: font(TY.body.font) })] }),
      ],
    })] })],
  });
}
function gapCell(width = 140) {
  return new TableCell({ width: { size: width, type: WidthType.DXA }, borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } }, children: [new Paragraph({ children: [] })] });
}
function pillCell(text, spec, width) {
  const fg = col(spec.fg), bg = col(spec.bg), border = col(spec.border);
  return new TableCell({
    width: { size: width, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: bg },
    borders: { top: { style: BorderStyle.SINGLE, size: 4, color: border }, bottom: { style: BorderStyle.SINGLE, size: 4, color: border }, left: { style: BorderStyle.SINGLE, size: 4, color: border }, right: { style: BorderStyle.SINGLE, size: 4, color: border } },
    margins: { top: 60, bottom: 60, left: 160, right: 160 }, verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text, bold: true, size: 16, color: fg, font: font(TY.body.font) })] })],
  });
}
function chipsRow(variant, items) {
  const spec = variant === 'categoria' ? CMP.chipOutlineCategory : CMP.chipOutlineTag;
  const cells = []; const widths = [];
  items.forEach((text, i) => {
    const w = 900 + text.length * 95;
    cells.push(pillCell(text, spec, w)); widths.push(w);
    if (i < items.length - 1) { cells.push(gapCell(140)); widths.push(140); }
  });
  const used = widths.reduce((a, b) => a + b, 0);
  if (used < CONTENT_WIDTH) { cells.push(gapCell(CONTENT_WIDTH - used)); widths.push(CONTENT_WIDTH - used); }
  return new Table({ width: { size: CONTENT_WIDTH, type: WidthType.DXA }, columnWidths: widths, borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE }, insideHorizontal: { style: BorderStyle.NONE }, insideVertical: { style: BorderStyle.NONE } }, rows: [new TableRow({ children: cells })] });
}
function rectTag(text, widthDxa = 3200) {
  return new Table({
    width: { size: widthDxa, type: WidthType.DXA }, columnWidths: [widthDxa],
    borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } },
    rows: [new TableRow({ children: [new TableCell({
      width: { size: widthDxa, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: col(CMP.rectTag.bg) },
      margins: { top: 90, bottom: 90, left: 220, right: 220 },
      children: [new Paragraph({ children: [new TextRun({ text: text.toUpperCase(), bold: true, size: 17, color: col(CMP.rectTag.text), font: font(TY.body.font) })] })],
    })] })],
  });
}
function metricCardCell(label, value, width) {
  const spec = CMP.metricCard;
  return new TableCell({
    width: { size: width, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: col(spec.bg) },
    borders: { top: { style: BorderStyle.SINGLE, size: 4, color: col(spec.border) }, bottom: { style: BorderStyle.SINGLE, size: 4, color: col(spec.border) }, left: { style: BorderStyle.SINGLE, size: 4, color: col(spec.border) }, right: { style: BorderStyle.SINGLE, size: 4, color: col(spec.border) } },
    margins: { top: 160, bottom: 160, left: 220, right: 220 },
    children: [
      new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: label.toUpperCase(), bold: true, size: pt2half(spec.label.sizePt), color: col(spec.label.color), font: font(TY.body.font) })] }),
      new Paragraph({ children: [new TextRun({ text: value, bold: true, size: pt2half(spec.value.sizePt), color: col(spec.value.color), font: font(TY.body.font) })] }),
    ],
  });
}
function metricCards(items) {
  const gap = 300;
  const w = Math.floor((CONTENT_WIDTH - gap * (items.length - 1)) / items.length);
  const cells = []; const widths = [];
  items.forEach((it, i) => {
    cells.push(metricCardCell(it.label, it.value, w)); widths.push(w);
    if (i < items.length - 1) { cells.push(gapCell(gap)); widths.push(gap); }
  });
  return new Table({ width: { size: CONTENT_WIDTH, type: WidthType.DXA }, columnWidths: widths, borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE }, insideHorizontal: { style: BorderStyle.NONE }, insideVertical: { style: BorderStyle.NONE } }, rows: [new TableRow({ children: cells })] });
}
// Righe di codice come run separati: un <w:br/> per riga (i \n in un singolo run
// non vanno a capo in OOXML) + indentazione iniziale via nbsp (gli spazi iniziali
// collasserebbero). In monospace il nbsp ha la stessa larghezza dello spazio.
function codeRuns(code, color) {
  const lines = String(code).replace(/\r\n/g, '\n').split('\n');
  return lines.map((line, i) => {
    const preserved = line.replace(/\t/g, '  ').replace(/^ +/, m => ' '.repeat(m.length));
    return new TextRun({
      text: preserved,
      break: i === 0 ? 0 : 1,
      size: pt2half(TY.codeBlock.sizePt), color, font: font(TY.codeBlock.font),
    });
  });
}
function codeBlock(variant, code) {
  if (variant === 'chiaro') {
    return new Table({
      width: { size: CONTENT_WIDTH, type: WidthType.DXA }, columnWidths: [CONTENT_WIDTH],
      borders: { top: { style: BorderStyle.SINGLE, size: 4, color: col('border') }, bottom: { style: BorderStyle.SINGLE, size: 4, color: col('border') }, left: { style: BorderStyle.SINGLE, size: 28, color: col('primary') }, right: { style: BorderStyle.SINGLE, size: 4, color: col('border') } },
      rows: [new TableRow({ children: [new TableCell({
        width: { size: CONTENT_WIDTH, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: col('lightBg') },
        margins: { top: 140, bottom: 140, left: 220, right: 220 },
        children: [new Paragraph({ children: codeRuns(code, col('ink')) })],
      })] })],
    });
  }
  return new Paragraph({ spacing: { after: 60 }, shading: { type: ShadingType.CLEAR, fill: col('ink') }, children: codeRuns(code, col('codeOnDark')) });
}
function spacer(h = 120) { return new Paragraph({ spacing: { after: h }, children: [] }); }

// Blocchi dominio-audit (profilo Quick Check-up): severità mappata sui token
// semantici v2 (critical->danger, warning->warning, success->success, info->info).
const SEVERITY = { critical: 'danger', warning: 'warning', success: 'success', info: 'info' };
function sevCol(sev) { return col(SEVERITY[sev] || 'info'); }

function finding(b) {
  const c = sevCol(b.severity);
  const out = [];
  out.push(new Paragraph({
    spacing: { before: 160, after: 60 },
    children: [
      new TextRun({ text: '● ', color: c, size: pt2half(TY.h3.sizePt), font: font(TY.body.font) }),
      new TextRun({ text: b.title, bold: true, size: pt2half(TY.h3.sizePt), color: col('headingText'), font: font(TY.body.font) }),
    ],
  }));
  (b.blocks || []).forEach(nb => { out.push(...renderBlock(nb)); });
  out.push(spacer(120));
  return out;
}

function scorecard(b) {
  const c = sevCol(b.severity);
  const spec = CMP.metricCard;
  return new Table({
    width: { size: CONTENT_WIDTH, type: WidthType.DXA }, columnWidths: [CONTENT_WIDTH],
    borders: {
      top: { style: BorderStyle.SINGLE, size: 4, color: col(spec.border) }, bottom: { style: BorderStyle.SINGLE, size: 4, color: col(spec.border) },
      left: { style: BorderStyle.SINGLE, size: 24, color: c }, right: { style: BorderStyle.SINGLE, size: 4, color: col(spec.border) },
    },
    rows: [new TableRow({ children: [new TableCell({
      width: { size: CONTENT_WIDTH, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: col(spec.bg) },
      margins: { top: 160, bottom: 160, left: 220, right: 220 },
      children: [
        new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: String(b.label || '').toUpperCase(), bold: true, size: pt2half(spec.label.sizePt), color: col(spec.label.color), font: font(TY.body.font) })] }),
        new Paragraph({ children: [new TextRun({ text: `${b.score}/${b.max}`, bold: true, size: pt2half(24), color: c, font: font(TY.body.font) })] }),
      ],
    })] })],
  });
}

function tocBlock() {
  const heads = CONTENT.sections.filter(s => s.type === 'h1' || s.type === 'h2');
  return heads.map(hd => new Paragraph({
    indent: { left: hd.type === 'h2' ? 300 : 0 }, spacing: { after: 40 },
    children: [
      new TextRun({ text: hd.type === 'h2' ? '– ' : '▪ ', color: col('primary'), size: pt2half(TY.body.sizePt), font: font(TY.body.font) }),
      new TextRun({ text: hd.text, size: pt2half(TY.body.sizePt), color: col('body'), font: font(TY.body.font) }),
    ],
  }));
}

// ---------- Dispatcher blocchi sezione ----------
// Dimensioni immagine da buffer (PNG + JPEG); null se non riconosciuto.
function imageSize(buf) {
  if (buf.length > 24 && buf.readUInt32BE(0) === 0x89504E47) return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
  if (buf.length > 4 && buf[0] === 0xFF && buf[1] === 0xD8) {
    let o = 2;
    while (o + 9 < buf.length) {
      if (buf[o] !== 0xFF) { o++; continue; }
      const mk = buf[o + 1];
      if (mk >= 0xC0 && mk <= 0xCF && mk !== 0xC4 && mk !== 0xC8 && mk !== 0xCC) return { h: buf.readUInt16BE(o + 5), w: buf.readUInt16BE(o + 7) };
      o += 2 + buf.readUInt16BE(o + 2);
    }
  }
  return null;
}
// Blocco immagine: immagine centrata (fit alla larghezza colonna) + didascalia opzionale.
function imageBlock(b) {
  let data;
  try { data = fs.readFileSync(b.src); }
  catch (e) { return [paragraph(`[immagine non trovata: ${b.src}]`)]; }
  const dim = imageSize(data) || { w: 1200, h: 675 };
  const maxPx = Math.round(CONTENT_WIDTH / 15); // twips -> px (96 dpi: 1px = 15 twips)
  let wPx = b.widthIn ? Math.round(b.widthIn * 96) : dim.w;
  if (wPx > maxPx) wPx = maxPx;
  const hPx = Math.max(1, Math.round(wPx * dim.h / dim.w));
  const type = (data[0] === 0xFF && data[1] === 0xD8) ? 'jpg' : 'png';
  const out = [new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 80, after: b.caption ? 40 : 160 },
    children: [new ImageRun({ type, data, transformation: { width: wPx, height: hPx }, altText: { name: 'immagine', title: b.caption || 'immagine', description: b.caption || 'immagine' } })],
  })];
  if (b.caption) {
    const cs = TY.caption || TY.body;
    out.push(new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { after: 180 },
      children: [new TextRun({ text: b.caption, italics: !!cs.italic, size: pt2half(cs.sizePt), color: col(cs.color), font: font(cs.font) })],
    }));
  }
  return out;
}
function renderBlock(b) {
  switch (b.type) {
    case 'h1': case 'h2': case 'h3': case 'h4':
      return [heading(b.type, b.text)];
    case 'paragraph':
      return [b.mixed ? paragraphMixed(b.mixed) : paragraph(b.text || '')];
    case 'bulletList':
      return bulletList(b.items);
    case 'numberedList':
      return numberedList(b.items);
    case 'table':
      return [table(b.headers, b.rows), spacer(160)];
    case 'groupedTable':
      return [groupedTable(b.headers, b.groups, b.totalRow), spacer(160)];
    case 'callout':
      return [callout(b.variant, b.title, b.text), spacer(80)];
    case 'chipsRow':
      return [chipsRow(b.variant, b.items), spacer(140)];
    case 'rectTag':
      return [rectTag(b.text)];
    case 'metricCards':
      return [metricCards(b.items), spacer(160)];
    case 'codeBlock':
      return [codeBlock(b.variant || 'scuro', b.code), spacer(140)];
    case 'finding':
      return finding(b);
    case 'scorecard':
      return [scorecard(b), spacer(140)];
    case 'toc':
      return [...tocBlock(), spacer(160)];
    case 'pageBreak':
      return [new Paragraph({ children: [new PageBreak()] })];
    case 'image':
      return imageBlock(b);
    default:
      throw new Error(`Tipo di blocco non supportato dall'adapter DOCX: "${b.type}". Nessuno stile ad-hoc: estendi lo schema e l'adapter, non improvvisare markup.`);
  }
}

// ---------- Copertina ----------
function metaPlainCell(label, value, width) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } },
    children: [
      new Paragraph({ spacing: { after: 30 }, children: [new TextRun({ text: label.toUpperCase(), bold: true, size: pt2half(CMP.cover.metaRow.label.sizePt), color: col(CMP.cover.metaRow.label.color), font: font(TY.body.font) })] }),
      new Paragraph({ children: [new TextRun({ text: value, bold: true, size: pt2half(CMP.cover.metaRow.value.sizePt), color: col(CMP.cover.metaRow.value.color), font: font(TY.body.font) })] }),
    ],
  });
}
// meta.cover: "minimal" (default) = solo titolo + sottotitolo (output cliente);
// "full" = copertina completa (rectTag, scope, meta row, categorie, formati,
// diagonale) su pagina dedicata (template/showcase); "none" = nessun blocco.
function buildCover(meta, categories, formatsChips) {
  const mode = meta.cover || 'minimal';
  if (mode === 'none') return [];
  const full = mode === 'full';
  const children = [];
  const coverLogo = logoImage(meta.logoPath, meta.coverLogoHeightPx || 46);
  if (coverLogo) children.push(new Paragraph({ spacing: { after: 160 }, children: [coverLogo] }));
  children.push(spacer(coverLogo ? 60 : 200));
  if (full) children.push(rectTag(meta.coverTag || 'Documento', 3600));
  children.push(new Paragraph({ spacing: { before: full ? 260 : 40, after: 80 }, children: [new TextRun({ text: meta.title, bold: true, size: pt2half(CMP.cover.title.sizePt), color: col(CMP.cover.title.color), font: font(TY.body.font) })] }));
  if (meta.subtitle) children.push(new Paragraph({ spacing: { after: full ? 220 : 120 }, children: [new TextRun({ text: meta.subtitle, size: pt2half(CMP.cover.subtitle.sizePt), color: col(CMP.cover.subtitle.color), font: font(TY.body.font) })] }));

  if (!full) {
    // minimal: filetto di chiusura, poi il contenuto scorre nella stessa pagina.
    children.push(new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, size: pt2eighths(0.75), color: col('primary'), space: 6 } }, spacing: { after: 240 } }));
    return children;
  }

  if (meta.scope) {
    children.push(new Paragraph({
      indent: { left: 200 },
      border: { left: { style: BorderStyle.SINGLE, size: pt2eighths(CMP.cover.scopeBar.borderLeft.widthPt), color: col(CMP.cover.scopeBar.borderLeft.color), space: 10 } },
      spacing: { before: 120, after: 260 },
      children: [new TextRun({ text: meta.scope, bold: true, size: pt2half(CMP.cover.scopeBar.text.sizePt), color: col(CMP.cover.scopeBar.text.color), font: font(TY.body.font) })],
    }));
  }
  const metaCols = [['Data documento', meta.date || '']];
  if (meta.period) metaCols.push(['Periodo', meta.period]);
  metaCols.push(['Versione', meta.version || '1.0']);
  const colW = Math.floor(CONTENT_WIDTH / metaCols.length);
  children.push(new Table({
    width: { size: CONTENT_WIDTH, type: WidthType.DXA }, columnWidths: metaCols.map(() => colW),
    borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } },
    rows: [new TableRow({ children: metaCols.map(([l, v]) => metaPlainCell(l, v, colW)) })],
  }));
  children.push(spacer(500));
  if (categories && categories.length) {
    children.push(new Paragraph({ spacing: { before: 220, after: 100 }, children: [new TextRun({ text: 'Categorie di documento', bold: true, size: pt2half(TY.h3.sizePt), color: col(TY.h3.color), font: font(TY.body.font) })] }));
    children.push(chipsRow('categoria', categories));
  }
  if (formatsChips && formatsChips.length) {
    children.push(spacer(160));
    children.push(new Paragraph({ spacing: { after: 100 }, children: [new TextRun({ text: 'Formati di output', bold: true, size: pt2half(TY.h3.sizePt), color: col(TY.h3.color), font: font(TY.body.font) })] }));
    children.push(chipsRow('tag', formatsChips));
  }
  children.push(spacer(400));
  const diagonalPath = path.join(__dirname, 'assets', 'diagonal-accent.png');
  if (fs.existsSync(diagonalPath)) {
    const img = new ImageRun({ type: 'png', data: fs.readFileSync(diagonalPath), transformation: { width: 420, height: 252 }, altText: { name: 'decorazione', title: 'Decorazione diagonale', description: 'Decorazione diagonale di copertina' } });
    children.push(new Paragraph({ alignment: AlignmentType.RIGHT, children: [img] }));
  }
  children.push(new Paragraph({ children: [new PageBreak()] }));
  return children;
}

// ---------- Header / Footer ----------
function buildHeader(meta) {
  const spec = CMP.runningHeader;
  const nameRun = new TextRun({ text: (meta.title || '').toUpperCase(), bold: true, size: pt2half(spec.docNameStyle.sizePt), color: col(spec.docNameStyle.color), font: font(TY.body.font) });
  const verRun = new TextRun({ text: `v${meta.version || '1.0'}`, size: pt2half(spec.subtitleStyle.sizePt), color: col(spec.subtitleStyle.color), font: font(TY.body.font) });
  const ruleBottom = { style: BorderStyle.SINGLE, size: pt2eighths(spec.ruleBelow.widthPt), color: col(spec.ruleBelow.color), space: 4 };
  const logo = logoImage(meta.logoPath, 15);

  if (!logo) {
    return new Header({ children: [
      new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { after: 20 }, children: [nameRun] }),
      new Paragraph({ alignment: AlignmentType.RIGHT, border: { bottom: ruleBottom }, spacing: { after: 40 }, children: [verRun] }),
    ] });
  }

  // Con logo: tabella [logo a sinistra | nome+versione a destra], filetto sotto la riga.
  const noB = { style: BorderStyle.NONE };
  const cellB = { top: noB, left: noB, right: noB, bottom: ruleBottom };
  const half = Math.floor(CONTENT_WIDTH / 2);
  const table = new Table({
    width: { size: CONTENT_WIDTH, type: WidthType.DXA }, columnWidths: [half, CONTENT_WIDTH - half],
    borders: { top: noB, left: noB, right: noB, bottom: noB, insideHorizontal: noB, insideVertical: noB },
    rows: [new TableRow({ children: [
      new TableCell({ width: { size: half, type: WidthType.DXA }, borders: cellB, margins: { bottom: 40 }, verticalAlign: VerticalAlign.BOTTOM, children: [new Paragraph({ children: [logo] })] }),
      new TableCell({ width: { size: CONTENT_WIDTH - half, type: WidthType.DXA }, borders: cellB, margins: { bottom: 40 }, verticalAlign: VerticalAlign.BOTTOM, children: [
        new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { after: 10 }, children: [nameRun] }),
        new Paragraph({ alignment: AlignmentType.RIGHT, children: [verRun] }),
      ] }),
    ] })],
  });
  return new Header({ children: [table] });
}
function buildFooter(meta) {
  const spec = CMP.footer;
  return new Footer({ children: [new Paragraph({
    tabStops: [{ type: 'right', position: CONTENT_WIDTH }],
    border: { top: { style: BorderStyle.SINGLE, size: pt2eighths(spec.ruleAbove.widthPt), color: col(spec.ruleAbove.color), space: 6 } },
    children: [
      new TextRun({ text: `${meta.title || 'Documento'}\t`, size: pt2half(spec.left.sizePt), color: col(spec.left.color), font: font(TY.body.font) }),
      new TextRun({ text: 'Pag. ', size: pt2half(spec.right.sizePt), color: col(spec.right.color), font: font(TY.body.font) }),
      new TextRun({ children: [PageNumber.CURRENT], size: pt2half(spec.right.sizePt), color: col(spec.right.color), font: font(TY.body.font) }),
      new TextRun({ text: ' / ', size: pt2half(spec.right.sizePt), color: col(spec.right.color), font: font(TY.body.font) }),
      new TextRun({ children: [PageNumber.TOTAL_PAGES], size: pt2half(spec.right.sizePt), color: col(spec.right.color), font: font(TY.body.font) }),
    ],
  })] });
}

// ---------- Numbering ----------
const numbering = {
  config: [
    { reference: 'stile-bullets', levels: [
      { level: 0, format: LevelFormat.BULLET, text: CMP.bulletList.level0.marker, alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 260 } }, run: { color: col(CMP.bulletList.level0.color), font: font(TY.body.font) } } },
      { level: 1, format: LevelFormat.BULLET, text: CMP.bulletList.level1.marker, alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 260 } }, run: { color: col(CMP.bulletList.level1.color), font: font(TY.body.font) } } },
    ] },
    { reference: 'stile-numbers', levels: [
      { level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 300 } }, run: { color: col(CMP.numberedList.color), bold: weight(CMP.numberedList.weight), font: font(TY.body.font) } } },
    ] },
  ],
};

// ---------- Assemblaggio documento ----------
const meta = CONTENT.meta;
const bodyChildren = [];
CONTENT.sections.forEach(b => bodyChildren.push(...renderBlock(b)));

const doc = new Document({
  numbering,
  styles: { default: { document: { run: { font: font(TY.body.font), size: pt2half(TY.body.sizePt), color: col(TY.body.color) } } } },
  sections: [
    {
      properties: { page: { size: { width: TOKENS.layout.pageWidthTwips, height: TOKENS.layout.pageHeightTwips }, margin: { top: TOKENS.layout.pageMarginTwips, bottom: TOKENS.layout.pageMarginTwips, left: TOKENS.layout.pageMarginTwips, right: TOKENS.layout.pageMarginTwips } } },
      headers: { default: buildHeader(meta) },
      footers: { default: buildFooter(meta) },
      children: buildCover(meta, CONTENT.categories, CONTENT.formatsChips),
    },
    {
      properties: { page: { size: { width: TOKENS.layout.pageWidthTwips, height: TOKENS.layout.pageHeightTwips }, margin: { top: TOKENS.layout.pageMarginTwips, bottom: TOKENS.layout.pageMarginTwips, left: TOKENS.layout.pageMarginTwips, right: TOKENS.layout.pageMarginTwips } } },
      headers: { default: buildHeader(meta) },
      footers: { default: buildFooter(meta) },
      children: bodyChildren,
    },
  ],
});

Packer.toBuffer(doc).then(buf => {
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  fs.writeFileSync(outputPath, buf);
  console.log(`OK: ${outputPath}`);
}).catch(err => {
  console.error('ERRORE adapter DOCX:', err.message);
  process.exit(1);
});
