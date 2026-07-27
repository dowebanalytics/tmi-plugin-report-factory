#!/usr/bin/env node
/**
 * Intake — Markdown -> content.json (schema/content.schema.json)
 *
 * Converte un markdown "normale" nel content.json del motore, senza dipendenze
 * esterne. Copre il sottoinsieme usato nei report (heading, paragrafi con
 * grassetto/codice inline, liste, tabelle, blocchi di codice, alert GitHub ->
 * callout, interruzione pagina). I blocchi avanzati senza equivalente markdown
 * (metricCards, groupedTable, chipsRow, rectTag) restano da scrivere a mano nel
 * content.json: l'intake copre l'80%, il template.json mostra il resto.
 *
 * Front-matter YAML (opzionale, in testa tra --- ---): title, subtitle, cover,
 * docType, version, date, scope, coverTag, author, tono, categories,
 * formatsChips. Se manca `title`, usa il primo `# H1` del corpo.
 *
 * Uso:
 *   node intake.js input.md [output.content.json]
 * Come modulo:
 *   const { intakeText, intakeFile } = require('./intake');
 */
'use strict';
const fs = require('fs');
const path = require('path');

const ALERT = {
  // inglese (GitHub-style)
  NOTE: 'nota', TIP: 'consiglio', IMPORTANT: 'nota', WARNING: 'attenzione', CAUTION: 'pericolo',
  // italiano (stesse varianti di document-factory/content.py)
  NOTA: 'nota', CONSIGLIO: 'consiglio', IMPORTANTE: 'nota', ATTENZIONE: 'attenzione', PERICOLO: 'pericolo',
};
const ARRAY_KEYS = new Set(['categories', 'formatsChips']);
const META_KEYS = new Set(['title', 'subtitle', 'cover', 'docType', 'version', 'date', 'scope', 'coverTag', 'author', 'tono']);

function stripQuotes(s) { return s.replace(/^["']|["']$/g, ''); }

function parseFrontMatter(text) {
  const out = { meta: {}, categories: null, formatsChips: null, body: text };
  const m = text.match(/^﻿?---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
  if (!m) return out;
  out.body = m[2];
  m[1].split(/\r?\n/).forEach(line => {
    const mm = line.match(/^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$/);
    if (!mm) return;
    const key = mm[1].trim();
    let val = mm[2].trim();
    if (ARRAY_KEYS.has(key)) {
      val = val.replace(/^\[|\]$/g, '');
      out[key] = val.split(',').map(s => stripQuotes(s.trim())).filter(Boolean);
    } else if (META_KEYS.has(key)) {
      out.meta[key] = stripQuotes(val);
    }
  });
  return out;
}

// Normalizza il testo inline: toglie le parentesi angolari degli autolink
// (<https://...> -> https://...) e gli escape Markdown (backslash prima di una
// punteggiatura: \. \> \_ \= \* ...).
function deEscape(s) {
  return String(s)
    .replace(/<((?:https?|mailto):[^>\s]+)>/g, '$1')
    .replace(/\\([^0-9A-Za-z\s])/g, '$1');
}

// Risolve il path di un'immagine relativo alla cartella del markdown (il DOCX legge
// il file dal disco). URL http/https e data: restano invariati.
function resolveSrc(src, baseDir) {
  if (/^(https?:|data:)/i.test(src)) return src;
  return baseDir ? path.resolve(baseDir, src) : src;
}

// Parsa **grassetto** e `codice` inline -> {text} oppure {mixed:[...]}
function inlineRuns(text) {
  const runs = [];
  const re = /(\*\*([^*]+)\*\*|`([^`]+)`)/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) runs.push({ text: deEscape(text.slice(last, m.index)) });
    if (m[2] !== undefined) runs.push({ text: deEscape(m[2]), bold: true });
    else runs.push({ text: m[3], code: true });
    last = re.lastIndex;
  }
  if (last < text.length) runs.push({ text: deEscape(text.slice(last)) });
  if (runs.length === 0) return { text: '' };
  if (runs.length === 1 && !runs[0].bold && !runs[0].code) return { text: runs[0].text };
  return { mixed: runs };
}

function isTableSep(line) {
  return /^\s*\|?[\s:|-]*-[\s:|-]*\|?\s*$/.test(line) && line.includes('-');
}
function splitRow(line) {
  let s = line.trim();
  if (s.startsWith('|')) s = s.slice(1);
  if (s.endsWith('|')) s = s.slice(0, -1);
  return s.split('|').map(c => deEscape(c.trim()));
}

function intakeText(md, baseDir) {
  const { meta, categories, formatsChips, body } = parseFrontMatter(md);
  const lines = body.replace(/\r\n/g, '\n').split('\n');
  const sections = [];
  let i = 0;

  const flushParagraph = (buf) => {
    const text = buf.join(' ').trim();
    if (text) sections.push(Object.assign({ type: 'paragraph' }, inlineRuns(text)));
  };

  let para = [];
  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    // riga vuota -> chiude paragrafo
    if (trimmed === '') { flushParagraph(para); para = []; i++; continue; }

    // blocco di codice fenced
    const fence = trimmed.match(/^```(\w+)?\s*$/);
    if (fence) {
      flushParagraph(para); para = [];
      const code = [];
      i++;
      while (i < lines.length && !/^```\s*$/.test(lines[i].trim())) { code.push(lines[i]); i++; }
      i++; // salta la fence di chiusura
      sections.push({ type: 'codeBlock', variant: 'scuro', code: code.join('\n') });
      continue;
    }

    // interruzione di pagina / thematic break
    if (/^(---|\*\*\*|___)\s*$/.test(trimmed)) {
      flushParagraph(para); para = [];
      sections.push({ type: 'pageBreak' });
      i++; continue;
    }

    // heading
    const h = trimmed.match(/^(#{1,4})\s+(.*)$/);
    if (h) {
      flushParagraph(para); para = [];
      sections.push({ type: 'h' + h[1].length, text: deEscape(h[2].trim()) });
      i++; continue;
    }

    // alert GitHub -> callout (> [!NOTE] ...)
    const alert = trimmed.match(/^>\s*\[!(\w+)\]\s*(.*)$/);
    if (alert && ALERT[alert[1].toUpperCase()]) {
      flushParagraph(para); para = [];
      const variant = ALERT[alert[1].toUpperCase()];
      const title = alert[2].trim(); // testo sulla stessa riga del marker = titolo
      const parts = [];
      i++;
      while (i < lines.length && /^>\s?/.test(lines[i])) { parts.push(lines[i].replace(/^>\s?/, '').trim()); i++; }
      const text = parts.join(' ').trim();
      const callout = { type: 'callout', variant, text: text || title };
      if (title && text) callout.title = title;
      sections.push(callout);
      continue;
    }
    // blockquote semplice -> callout nota
    if (/^>\s?/.test(trimmed)) {
      flushParagraph(para); para = [];
      const parts = [];
      while (i < lines.length && /^>\s?/.test(lines[i].trim())) { parts.push(lines[i].trim().replace(/^>\s?/, '').trim()); i++; }
      sections.push({ type: 'callout', variant: 'nota', text: parts.join(' ').trim() });
      continue;
    }

    // tabella (riga con | seguita da separatore)
    if (trimmed.includes('|') && i + 1 < lines.length && isTableSep(lines[i + 1])) {
      flushParagraph(para); para = [];
      const headers = splitRow(lines[i]);
      i += 2;
      const rows = [];
      while (i < lines.length && lines[i].trim().includes('|') && lines[i].trim() !== '') {
        rows.push(splitRow(lines[i]));
        i++;
      }
      sections.push({ type: 'table', headers, rows });
      continue;
    }

    // lista non ordinata (con annidamento a indentazione)
    if (/^(\s*)[-*]\s+/.test(line)) {
      flushParagraph(para); para = [];
      const items = [];
      while (i < lines.length && /^(\s*)[-*]\s+/.test(lines[i])) {
        const mm = lines[i].match(/^(\s*)[-*]\s+(.*)$/);
        const level = mm[1].length >= 2 ? 1 : 0;
        const txt = deEscape(mm[2].trim());
        items.push(level ? { text: txt, level: 1 } : txt);
        i++;
      }
      sections.push({ type: 'bulletList', items });
      continue;
    }

    // lista ordinata
    if (/^\s*\d+\.\s+/.test(line)) {
      flushParagraph(para); para = [];
      const items = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(deEscape(lines[i].replace(/^\s*\d+\.\s+/, '').trim()));
        i++;
      }
      sections.push({ type: 'numberedList', items });
      continue;
    }

    // immagine: markdown ![didascalia](path "title") oppure <img src="..."> su una riga
    const imgMd = trimmed.match(/^!\[([^\]]*)\]\((\S+?)(?:\s+"([^"]*)")?\)$/);
    if (imgMd) {
      flushParagraph(para); para = [];
      sections.push({ type: 'image', src: resolveSrc(imgMd[2], baseDir), caption: deEscape((imgMd[3] || imgMd[1] || '').trim()) });
      i++; continue;
    }
    const imgHtml = trimmed.match(/^<img\b[^>]*>$/i);
    if (imgHtml) {
      const srcM = trimmed.match(/\bsrc\s*=\s*["']([^"']+)["']/i);
      if (srcM) {
        flushParagraph(para); para = [];
        const altM = trimmed.match(/\balt\s*=\s*["']([^"']*)["']/i);
        const wM = trimmed.match(/width\s*:\s*([\d.]+)\s*in/i);
        const blk = { type: 'image', src: resolveSrc(srcM[1], baseDir), caption: altM ? deEscape(altM[1].trim()) : '' };
        if (wM) blk.widthIn = parseFloat(wM[1]);
        sections.push(blk);
        i++; continue;
      }
    }

    // altrimenti: riga di paragrafo
    para.push(trimmed);
    i++;
  }
  flushParagraph(para);

  // Titolo: front-matter oppure primo H1 del corpo (che poi tolgo dalle sezioni)
  if (!meta.title) {
    const idx = sections.findIndex(s => s.type === 'h1');
    if (idx !== -1) { meta.title = sections[idx].text; sections.splice(idx, 1); }
    else meta.title = 'Documento';
  }

  const content = { meta };
  if (categories && categories.length) content.categories = categories;
  if (formatsChips && formatsChips.length) content.formatsChips = formatsChips;
  content.sections = sections;
  return content;
}

function intakeFile(mdPath) {
  return intakeText(fs.readFileSync(mdPath, 'utf8'), path.dirname(mdPath));
}

module.exports = { intakeText, intakeFile };

// CLI
if (require.main === module) {
  const inPath = process.argv[2];
  if (!inPath) { console.error('Uso: node intake.js input.md [output.content.json]'); process.exit(2); }
  const outPath = process.argv[3] || inPath.replace(/\.md$/i, '') + '.content.json';
  const content = intakeFile(inPath);
  fs.writeFileSync(outPath, JSON.stringify(content, null, 2), 'utf8');
  console.log(`OK: ${outPath} (${content.sections.length} blocchi)`);
}
