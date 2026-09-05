const { Document, Packer } = require('docx');
const fs = require('fs');
const parts = ['a','b','c','d','e','f','g','h']
  .map((x) => require('./content_' + x + '.js'));
const children = [].concat(...parts);

const doc = new Document({
  creator: 'Nisha Angeline M.; Manikandan S. K.',
  title: 'A LUT-Bound Systolic IEEE-754 Mixed-Precision GEMM Datapath on Virtex UltraScale+',
  description: 'Revised manuscript',
  styles: {
    default: {
      document: { run: { font: 'Times New Roman', size: 20 } },
      heading1: { run: { font: 'Times New Roman', color: '000000' } },
      heading2: { run: { font: 'Times New Roman', color: '000000' } },
      heading3: { run: { font: 'Times New Roman', color: '000000' } },
    },
  },
  sections: [{
    properties: {
      page: {
        size: { width: 12240, height: 15840 },      // US Letter, DXA
        margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
      },
    },
    children,
  }],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync('Mixed_Precision_GEMM_UltraScalePlus_REVISED.docx', buf);
  console.log('written: Mixed_Precision_GEMM_UltraScalePlus_REVISED.docx',
              (buf.length / 1024).toFixed(1) + ' KB,', children.length, 'blocks');
});
