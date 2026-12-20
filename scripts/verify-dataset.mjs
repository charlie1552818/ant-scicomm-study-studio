import fs from 'node:fs';
import path from 'node:path';
import katex from 'katex';

const root = process.cwd();
const dataPath = path.join(root, 'public', 'mock-exams.json');
if (!fs.existsSync(dataPath)) {
  console.error('Missing public/mock-exams.json');
  process.exit(1);
}
const dataset = JSON.parse(fs.readFileSync(dataPath, 'utf8'));

let formulas = 0;
let katexErrors = 0;
let missingImages = 0;
let missingPdfs = 0;
let missingEvidence = 0;
let missingQuotes = 0;

for (const d of dataset.documents || []) {
  const rel = (d.pdfUrl || '').replace(/^\.\//, '');
  const full = path.join(root, 'public', rel);
  if (!rel || !fs.existsSync(full) || fs.statSync(full).size < 1000) {
    missingPdfs++;
    console.error('MISSING PDF DOC:', d.docCode, full);
  }
}

for (const q of dataset.questions) {
  const texts = [
    q.title || '',
    q.stemMarkdown || '',
    q.answerMarkdown || '',
    ...(q.options || []).map((o) => o.text || ''),
    ...(q.evidence || []).map((e) => e.whyRelevant || ''),
  ];
  for (const t of texts) {
    const re = /\$\$([\s\S]*?)\$\$|\$([^$\n]+?)\$/g;
    let match;
    while ((match = re.exec(t)) !== null) {
      formulas++;
      const tex = match[1] !== undefined ? match[1] : match[2];
      const disp = match[1] !== undefined;
      try {
        katex.renderToString(tex, { displayMode: disp, throwOnError: true, strict: 'ignore' });
      } catch (err) {
        katexErrors++;
        console.error('KATEX ERR:', q.id, err.message, '| TEX:', tex.slice(0, 120));
      }
    }
  }
  if (!Array.isArray(q.evidence) || q.evidence.length === 0) {
    missingEvidence++;
    console.error('MISSING EVIDENCE:', q.id);
    continue;
  }
  for (const ev of q.evidence) {
    if (!ev.quote || !ev.quote.trim()) {
      missingQuotes++;
      console.error('MISSING QUOTE:', q.id, ev.docCode);
    }
    if (!ev.imageUrl) {
      missingImages++;
      console.error('MISSING IMAGE URL:', q.id, ev.docCode);
      continue;
    }
    const rel = ev.imageUrl.replace(/^\.\//, '');
    const full = path.join(root, 'public', rel);
    if (!fs.existsSync(full) || fs.statSync(full).size < 1000) {
      missingImages++;
      console.error('MISSING/EMPTY IMAGE:', q.id, full);
    }
    if (ev.pdfUrl) {
      const pdfFull = path.join(root, 'public', ev.pdfUrl.replace(/^\.\//, ''));
      if (!fs.existsSync(pdfFull)) {
        missingPdfs++;
        console.error('MISSING EV PDF:', q.id, pdfFull);
      }
    }
  }
}

console.log(
  `Verified ${dataset.papers.length} papers, ${dataset.questions.length} questions, ${(dataset.documents || []).length} openable PDFs, ${formulas} KaTeX formulas (${katexErrors} errors), missingEvidence=${missingEvidence}, missingQuotes=${missingQuotes}, missingImages=${missingImages}, missingPdfs=${missingPdfs}.`,
);
if (katexErrors > 0 || missingImages > 0 || missingEvidence > 0 || missingQuotes > 0 || missingPdfs > 0) {
  process.exit(1);
}
