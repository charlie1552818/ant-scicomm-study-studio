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
let missingSources = 0;
let missingStimuli = 0;
let unreferencedStimuli = 0;
const usedStimulusNames = new Set();
let missingProvenance = 0;
let missingQuotes = 0;
let badCodeLineRanges = 0;

for (const d of dataset.documents || []) {
  const rel = (d.pdfUrl || '').replace(/^\.\//, '');
  const full = path.join(root, 'public', rel);
  if (!rel || !fs.existsSync(full) || fs.statSync(full).size < 1000) {
    missingPdfs++;
    console.error('MISSING PDF DOC:', d.docCode, full);
  }
}

const sourceLineCounts = new Map();
for (const sf of dataset.sourceFiles || []) {
  const rel = (sf.url || '').replace(/^\.\//, '');
  const full = path.join(root, 'public', rel);
  if (!rel || !fs.existsSync(full) || fs.statSync(full).size < 10) {
    missingSources++;
    console.error('MISSING SOURCE FILE:', sf.filePath, full);
  } else {
    const lc = fs.readFileSync(full, 'utf8').split(/\r?\n/).length;
    sourceLineCounts.set(sf.filePath, lc);
  }
}

for (const q of dataset.questions) {
  // Check KaTeX outside fenced code blocks
  const texts = [
    q.title || '',
    (q.stemMarkdown || '').replace(/```[\s\S]*?```/g, ''),
    (q.answerMarkdown || '').replace(/```[\s\S]*?```/g, ''),
    ...(q.options || []).map((o) => (o.text || '').replace(/`[^`\n]+?`/g, '')),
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

  const hasPdfEv = Array.isArray(q.evidence) && q.evidence.length > 0;
  const hasCodeJump = Boolean(q.codeJump && q.codeJump.filePath);
  if (!hasPdfEv && !hasCodeJump) {
    missingProvenance++;
    console.error('MISSING PROVENANCE (no evidence & no codeJump):', q.id);
  }

  if (hasCodeJump) {
    const lc = sourceLineCounts.get(q.codeJump.filePath);
    if (!lc) {
      missingSources++;
      console.error('MISSING CODEJUMP FILE:', q.id, q.codeJump.filePath);
    } else if (
      q.codeJump.startLine < 1 ||
      q.codeJump.endLine > lc ||
      q.codeJump.startLine > q.codeJump.endLine
    ) {
      badCodeLineRanges++;
      console.error('BAD CODEJUMP LINES:', q.id, q.codeJump.filePath, q.codeJump.startLine, q.codeJump.endLine, lc);
    }
  }

  for (const simg of q.stemImages || []) {
    const rel = (simg.imageUrl || '').replace(/^\.\//, '');
    const full = path.join(root, 'public', rel);
    if (!rel || !fs.existsSync(full) || fs.statSync(full).size < 1000) {
      missingStimuli++;
      console.error('MISSING STIMULUS IMAGE:', q.id, full);
    } else {
      usedStimulusNames.add(path.basename(full));
    }
  }

  for (const ev of q.evidence || []) {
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

const stimDir = path.join(root, 'public', 'stimuli');
if (fs.existsSync(stimDir)) {
  for (const fn of fs.readdirSync(stimDir).filter((f) => f.endsWith('.png'))) {
    if (!usedStimulusNames.has(fn)) {
      unreferencedStimuli++;
      console.error('UNREFERENCED STIMULUS IMAGE:', fn);
    }
  }
}

const origCov = dataset.summary?.originalSentenceCoverage || 0;
if (origCov !== 156) {
  console.error(`EXPECTED 156/156 original sentence coverage, got ${origCov}`);
  process.exit(1);
}
const expectedRevised = JSON.parse(
  fs.readFileSync(path.join(root, 'scripts', 'revised_sentences_index.json'), 'utf8'),
).length;
const sentenceCov = dataset.summary?.revisedSentenceCoverage || 0;
if (sentenceCov !== expectedRevised) {
  console.error(`EXPECTED ${expectedRevised}/${expectedRevised} revised sentence coverage, got ${sentenceCov}`);
  process.exit(1);
}

console.log(
  `Verified ${dataset.papers.length} papers, ${dataset.questions.length} questions (${origCov}/156 orig + ${sentenceCov}/${expectedRevised} revised sentences), ` +
    `${(dataset.documents || []).length} PDFs, ${(dataset.sourceFiles || []).length} source files, ` +
    `${usedStimulusNames.size} stimuli (unreferenced=${unreferencedStimuli}), ` +
    `${formulas} KaTeX formulas (${katexErrors} errors), missingProvenance=${missingProvenance}, ` +
    `missingQuotes=${missingQuotes}, missingImages=${missingImages}, missingStimuli=${missingStimuli}, ` +
    `missingPdfs=${missingPdfs}, missingSources=${missingSources}, badCodeLineRanges=${badCodeLineRanges}.`,
);

if (
  katexErrors > 0 ||
  missingImages > 0 ||
  missingStimuli > 0 ||
  unreferencedStimuli > 0 ||
  missingProvenance > 0 ||
  missingQuotes > 0 ||
  missingPdfs > 0 ||
  missingSources > 0 ||
  badCodeLineRanges > 0
) {
  process.exit(1);
}
