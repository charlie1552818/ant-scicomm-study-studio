import katex from 'katex';
import { Fragment, useMemo } from 'react';

function renderKatexHtml(tex: string, displayMode: boolean): string {
  try {
    return katex.renderToString(tex, {
      displayMode,
      throwOnError: false,
      strict: 'ignore',
    });
  } catch {
    return tex;
  }
}

interface InlinePart {
  kind: 'text' | 'math' | 'bold' | 'code' | 'blank';
  value: string;
}

function tokenizeInline(line: string): InlinePart[] {
  const parts: InlinePart[] = [];
  const re = /(【\s*_{3,}\s*】|\$[^$\n]+?\$|\*\*[^*\n]+?\*\*|`[^`\n]+?`)/g;
  let last = 0;
  let m: RegExpExecArray | null;
  while ((m = re.exec(line)) !== null) {
    if (m.index > last) {
      parts.push({ kind: 'text', value: line.slice(last, m.index) });
    }
    const tok = m[0];
    if (tok.startsWith('【') && tok.endsWith('】')) {
      parts.push({ kind: 'blank', value: '______' });
    } else if (tok.startsWith('$') && tok.endsWith('$')) {
      parts.push({ kind: 'math', value: tok.slice(1, -1) });
    } else if (tok.startsWith('**') && tok.endsWith('**')) {
      parts.push({ kind: 'bold', value: tok.slice(2, -2) });
    } else if (tok.startsWith('`') && tok.endsWith('`')) {
      parts.push({ kind: 'code', value: tok.slice(1, -1) });
    }
    last = m.index + tok.length;
  }
  if (last < line.length) {
    parts.push({ kind: 'text', value: line.slice(last) });
  }
  return parts;
}

function renderInlineNodes(text: string) {
  return tokenizeInline(text).map((part, idx) => {
    if (part.kind === 'blank') {
      return (
        <span key={idx} className="cloze-blank" aria-label="挖空位置">
          {part.value}
        </span>
      );
    }
    if (part.kind === 'math') {
      return (
        <span
          key={idx}
          className="math-inline"
          dangerouslySetInnerHTML={{ __html: renderKatexHtml(part.value, false) }}
        />
      );
    }
    if (part.kind === 'bold') {
      return <strong key={idx}>{renderInlineNodes(part.value)}</strong>;
    }
    if (part.kind === 'code') {
      return (
        <code key={idx} className="inline-code">
          {part.value}
        </code>
      );
    }
    return <Fragment key={idx}>{part.value}</Fragment>;
  });
}

function renderCodeWithBlanks(code: string) {
  const parts = code.split(/(【\s*_{3,}\s*】)/g);
  return parts.map((seg, idx) => {
    if (/^【\s*_{3,}\s*】$/.test(seg)) {
      return (
        <span key={idx} className="cloze-blank cloze-blank--code" aria-label="代码挖空位置">
          ______
        </span>
      );
    }
    return <Fragment key={idx}>{seg}</Fragment>;
  });
}

type BlockNode =
  | { kind: 'display-math'; tex: string }
  | { kind: 'code-block'; lang: string; code: string }
  | { kind: 'blockquote'; text: string }
  | { kind: 'heading'; text: string }
  | { kind: 'ol'; items: string[] }
  | { kind: 'ul'; items: string[] }
  | { kind: 'p'; text: string };

function parseBlocks(markdown: string): BlockNode[] {
  const blocks: BlockNode[] = [];
  // Split fenced code blocks first so internal symbols are never parsed as math/lists
  const topSegments = markdown.split(/(```[a-zA-Z0-9_-]*\r?\n[\s\S]*?```)/g);

  for (const topSeg of topSegments) {
    if (!topSeg) continue;
    const codeMatch = topSeg.match(/^```([a-zA-Z0-9_-]*)\r?\n([\s\S]*?)```$/);
    if (codeMatch) {
      blocks.push({
        kind: 'code-block',
        lang: codeMatch[1] || 'code',
        code: codeMatch[2].replace(/\r?\n$/, ''),
      });
      continue;
    }

    const segments = topSeg.split(/(\$\$[\s\S]*?\$\$)/g);
    for (const seg of segments) {
      if (!seg) continue;
      if (seg.startsWith('$$') && seg.endsWith('$$')) {
        blocks.push({ kind: 'display-math', tex: seg.slice(2, -2).trim() });
        continue;
      }

      const lines = seg.split(/\r?\n/);
      let i = 0;
      while (i < lines.length) {
        const raw = lines[i];
        const trimmed = raw.trim();
        if (!trimmed) {
          i++;
          continue;
        }

        if (/^#{1,4}\s+/.test(trimmed)) {
          blocks.push({ kind: 'heading', text: trimmed.replace(/^#{1,4}\s+/, '') });
          i++;
          continue;
        }

        if (/^>\s?/.test(trimmed)) {
          const qLines: string[] = [];
          while (i < lines.length && /^>\s?/.test(lines[i].trim())) {
            qLines.push(lines[i].trim().replace(/^>\s?/, ''));
            i++;
          }
          blocks.push({ kind: 'blockquote', text: qLines.join(' ') });
          continue;
        }

        if (/^\d+\.\s+/.test(trimmed)) {
          const items: string[] = [];
          while (i < lines.length) {
            const t = lines[i].trim();
            if (/^\d+\.\s+/.test(t)) {
              items.push(t.replace(/^\d+\.\s+/, ''));
              i++;
            } else if (t && !/^\s*[-*]\s+/.test(t) && items.length > 0 && /^\s{2,}/.test(lines[i])) {
              items[items.length - 1] += ' ' + t;
              i++;
            } else {
              break;
            }
          }
          blocks.push({ kind: 'ol', items });
          continue;
        }

        if (/^[-*]\s+/.test(trimmed)) {
          const items: string[] = [];
          while (i < lines.length) {
            const t = lines[i].trim();
            if (/^[-*]\s+/.test(t)) {
              items.push(t.replace(/^[-*]\s+/, ''));
              i++;
            } else {
              break;
            }
          }
          blocks.push({ kind: 'ul', items });
          continue;
        }

        const paraLines: string[] = [];
        while (i < lines.length) {
          const t = lines[i].trim();
          if (
            !t ||
            /^#{1,4}\s+/.test(t) ||
            /^>\s?/.test(t) ||
            /^\d+\.\s+/.test(t) ||
            /^[-*]\s+/.test(t)
          ) {
            break;
          }
          paraLines.push(t);
          i++;
        }
        if (paraLines.length > 0) {
          blocks.push({ kind: 'p', text: paraLines.join(' ') });
        }
      }
    }
  }

  return blocks;
}

interface RichMathMarkdownProps {
  content: string;
  inline?: boolean;
  className?: string;
}

export function RichMathMarkdown({ content, inline = false, className = '' }: RichMathMarkdownProps) {
  const blocks = useMemo(() => (inline ? null : parseBlocks(content)), [content, inline]);

  if (inline) {
    return <span className={`rich-math-inline ${className}`}>{renderInlineNodes(content)}</span>;
  }

  return (
    <div className={`rich-math ${className}`}>
      {blocks?.map((b, idx) => {
        if (b.kind === 'display-math') {
          return (
            <div
              key={idx}
              className="math-display"
              dangerouslySetInnerHTML={{ __html: renderKatexHtml(b.tex, true) }}
            />
          );
        }
        if (b.kind === 'code-block') {
          return (
            <div key={idx} className="rich-code-block">
              <div className="rich-code-block__lang mono">{b.lang}</div>
              <pre className="rich-code-block__pre mono">
                <code>{renderCodeWithBlanks(b.code)}</code>
              </pre>
            </div>
          );
        }
        if (b.kind === 'blockquote') {
          return (
            <blockquote key={idx} className="rich-math__quote">
              {renderInlineNodes(b.text)}
            </blockquote>
          );
        }
        if (b.kind === 'heading') {
          return (
            <h4 key={idx} className="rich-math__h">
              {renderInlineNodes(b.text)}
            </h4>
          );
        }
        if (b.kind === 'ol') {
          return (
            <ol key={idx} className="rich-math__ol">
              {b.items.map((item, j) => (
                <li key={j}>{renderInlineNodes(item)}</li>
              ))}
            </ol>
          );
        }
        if (b.kind === 'ul') {
          return (
            <ul key={idx} className="rich-math__ul">
              {b.items.map((item, j) => (
                <li key={j}>{renderInlineNodes(item)}</li>
              ))}
            </ul>
          );
        }
        return (
          <p key={idx} className="rich-math__p">
            {renderInlineNodes(b.text)}
          </p>
        );
      })}
    </div>
  );
}
