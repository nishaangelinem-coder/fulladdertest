// ---------------------------------------------------------------------------
// build_revised.js — generates the revised manuscript.
//
// Every measured figure is drawn from results/*.log. Figures that depend on
// Vivado, a board, or RTL that was not supplied retain their [D#] tag.
// ---------------------------------------------------------------------------
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  WidthType, AlignmentType, HeadingLevel, BorderStyle, ShadingType,
  PositionalTab, PositionalTabAlignment, PositionalTabLeader, TabStopType,
} = require('docx');
const fs = require('fs');

const TW = 9360;                       // 6.5 in at 1440 DXA/in

// ------------------------------------------------------------------ helpers
const P = (text, opt = {}) => new Paragraph({
  alignment: opt.align || AlignmentType.JUSTIFIED,
  spacing: { after: opt.after ?? 120, line: opt.line ?? 276 },
  indent: opt.indent,
  children: runs(text, opt),
});

// Inline markup: *italic*, **bold**
function runs(text, opt = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), size: opt.size || 20 }));
    const tok = m[0];
    if (tok.startsWith('**')) out.push(new TextRun({ text: tok.slice(2, -2), bold: true, size: opt.size || 20 }));
    else out.push(new TextRun({ text: tok.slice(1, -1), italics: true, size: opt.size || 20 }));
    last = re.lastIndex;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), size: opt.size || 20 }));
  return out.length ? out : [new TextRun({ text: '', size: opt.size || 20 })];
}

const H1 = (t) => new Paragraph({
  heading: HeadingLevel.HEADING_1, spacing: { before: 320, after: 160 },
  children: [new TextRun({ text: t, bold: true, size: 26 })],
});
const H2 = (t) => new Paragraph({
  heading: HeadingLevel.HEADING_2, spacing: { before: 260, after: 130 },
  children: [new TextRun({ text: t, bold: true, size: 22 })],
});
const H3 = (t) => new Paragraph({
  heading: HeadingLevel.HEADING_3, spacing: { before: 220, after: 110 },
  children: [new TextRun({ text: t, bold: true, italics: true, size: 20 })],
});

// Numbered display equation: centred body, right-aligned number.
const EQ = (body, num) => new Paragraph({
  alignment: AlignmentType.LEFT,
  spacing: { before: 120, after: 140 },
  tabStops: [{ type: TabStopType.RIGHT, position: TW }],
  children: [
    new TextRun({ text: '\t', size: 20 }),
    new TextRun({ text: body, italics: true, size: 20 }),
    new TextRun({
      children: [new PositionalTab({
        alignment: PositionalTabAlignment.RIGHT,
        relativeTo: 'margin', leader: PositionalTabLeader.NONE,
      })], size: 20,
    }),
    new TextRun({ text: num ? `(${num})` : '', size: 20 }),
  ],
});

const CAP = (t) => new Paragraph({
  spacing: { before: 180, after: 80 },
  children: runs(t, { size: 18 }),
});

const NOTE = (t) => new Paragraph({
  spacing: { before: 60, after: 160 },
  alignment: AlignmentType.JUSTIFIED,
  children: runs(t, { size: 18 }),
});

const BUL = (t) => new Paragraph({
  spacing: { after: 100, line: 276 },
  alignment: AlignmentType.JUSTIFIED,
  indent: { left: 360, hanging: 180 },
  children: [new TextRun({ text: '— ', size: 20 }), ...runs(t)],
});

const CODE = (lines) => lines.map((l) => new Paragraph({
  spacing: { after: 0, line: 240 },
  indent: { left: 240 },
  children: [new TextRun({ text: l === '' ? ' ' : l, font: 'Consolas', size: 16 })],
}));

// Table. rows[0] is the header. widths must sum to TW.
function TBL(widths, rows, opt = {}) {
  const mk = (cells, isHdr) => new TableRow({
    tableHeader: !!isHdr,
    children: cells.map((c, i) => new TableCell({
      width: { size: widths[i], type: WidthType.DXA },
      shading: isHdr ? { type: ShadingType.CLEAR, fill: 'E8E8E8' } : undefined,
      margins: { top: 60, bottom: 60, left: 90, right: 90 },
      children: [new Paragraph({
        alignment: i === 0 ? AlignmentType.LEFT : (opt.center === false ? AlignmentType.LEFT : AlignmentType.CENTER),
        spacing: { after: 0, line: 240 },
        children: [new TextRun({ text: String(c), bold: !!isHdr, size: 17 })],
      })],
    })),
  });
  return new Table({
    columnWidths: widths,
    width: { size: TW, type: WidthType.DXA },
    borders: {
      top:    { style: BorderStyle.SINGLE, size: 6, color: '000000' },
      bottom: { style: BorderStyle.SINGLE, size: 6, color: '000000' },
      left:   { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE },
      insideHorizontal: { style: BorderStyle.SINGLE, size: 2, color: 'BFBFBF' },
      insideVertical:   { style: BorderStyle.NONE },
    },
    rows: [mk(rows[0], true), ...rows.slice(1).map((r) => mk(r, false))],
  });
}

module.exports = { P, H1, H2, H3, EQ, CAP, NOTE, BUL, CODE, TBL, TW,
                   Document, Packer, Paragraph, TextRun, AlignmentType };
