import { useEffect, useMemo, useRef, useState } from 'react';
import { Check, Code2, Copy, Download, ExternalLink, X } from 'lucide-react';
import type { CodeDrawerTarget } from '../types/study';

interface CodeReaderDrawerProps {
  target: CodeDrawerTarget | null;
  onClose: () => void;
}

export function CodeReaderDrawer({ target, onClose }: CodeReaderDrawerProps) {
  const [content, setContent] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<boolean>(false);
  const targetRowRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!target) return;
    let active = true;
    setLoading(true);
    setError(null);
    setContent('');
    setCopied(false);

    fetch(target.url)
      .then((res) => {
        if (!res.ok) throw new Error(`源码文件加载失败，状态码 ${res.status}`);
        return res.text();
      })
      .then((txt) => {
        if (active) {
          setContent(txt);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : '源码文件加载失败');
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [target]);

  useEffect(() => {
    if (!target) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [target, onClose]);

  const lines = useMemo(() => (content ? content.split(/\r?\n/) : []), [content]);

  const hlSet = useMemo(() => {
    const s = new Set<number>();
    if (!target) return s;
    if (target.highlightLines && target.highlightLines.length > 0) {
      for (const ln of target.highlightLines) s.add(ln);
    } else if (target.startLine && target.endLine) {
      for (let i = target.startLine; i <= target.endLine; i++) s.add(i);
    }
    return s;
  }, [target]);

  const rangeSet = useMemo(() => {
    const s = new Set<number>();
    if (target?.startLine && target?.endLine) {
      for (let i = target.startLine; i <= target.endLine; i++) s.add(i);
    }
    return s;
  }, [target]);

  const anchorLine = target?.startLine ?? 1;

  useEffect(() => {
    if (!loading && lines.length > 0 && targetRowRef.current) {
      window.requestAnimationFrame(() => {
        targetRowRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      });
    }
  }, [loading, lines.length, anchorLine, target?.filePath]);

  if (!target) return null;

  const handleCopySnippet = async () => {
    if (lines.length === 0) return;
    const textToCopy =
      target.startLine && target.endLine
        ? lines.slice(target.startLine - 1, target.endLine).join('\n')
        : content;
    try {
      await navigator.clipboard.writeText(textToCopy);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      // ignore clipboard denial
    }
  };

  const rangeLabel =
    target.startLine && target.endLine
      ? target.startLine === target.endLine
        ? `第 ${target.startLine} 行`
        : `第 ${target.startLine} 至 ${target.endLine} 行`
      : `共 ${lines.length} 行`;

  return (
    <div
      className="drawer-scrim"
      role="dialog"
      aria-modal="true"
      aria-label={`站内源码位置跳回：${target.fileTitle}`}
      onClick={onClose}
    >
      <aside className="drawer-panel drawer-panel--code" onClick={(e) => e.stopPropagation()}>
        <header className="drawer-head">
          <div className="drawer-head__info">
            <div className="drawer-head__badges">
              <span className="source-pill source-pill--code">本地源码定位</span>
              <span className="meta-chip mono">{target.language.toUpperCase()}</span>
              <span className="meta-chip mono">{rangeLabel}</span>
            </div>
            <h2 className="drawer-head__title">{target.fileTitle}</h2>
            <div className="code-drawer__path mono">{target.filePath}</div>
          </div>

          <button type="button" className="icon-btn" onClick={onClose} aria-label="关闭源码查看抽屉">
            <X size={18} aria-hidden="true" />
          </button>
        </header>

        {target.whyRelevant && (
          <div className="drawer-context">
            <div className="drawer-context__why">
              <span className="drawer-context__tag">考点定位说明</span>
              <span>{target.whyRelevant}</span>
            </div>
          </div>
        )}

        <div className="drawer-toolbar">
          <div className="drawer-toolbar__group">
            <Code2 size={15} aria-hidden="true" />
            <span className="mono code-drawer__stat">
              总行数 {lines.length} · 焦点 {rangeLabel}
            </span>
          </div>

          <div className="drawer-toolbar__group">
            <button
              type="button"
              className="btn btn--secondary btn--sm"
              disabled={lines.length === 0}
              onClick={() => void handleCopySnippet()}
            >
              {copied ? <Check size={14} aria-hidden="true" /> : <Copy size={14} aria-hidden="true" />}
              <span>{copied ? '已复制代码段' : target.startLine ? '复制焦点代码段' : '复制全文'}</span>
            </button>
            <a
              className="btn btn--secondary btn--sm"
              href={target.url}
              target="_blank"
              rel="noreferrer"
            >
              <ExternalLink size={14} aria-hidden="true" />
              <span>新标签打开</span>
            </a>
            <a
              className="btn btn--secondary btn--sm"
              href={target.url}
              download={target.filePath.split('/').pop() || 'source.txt'}
            >
              <Download size={14} aria-hidden="true" />
              <span>下载源码</span>
            </a>
          </div>
        </div>

        <div className="drawer-body drawer-body--code">
          {loading && <div className="code-drawer__state">正在加载本地源码文件…</div>}
          {error && <div className="pdf-error-box">{error}</div>}
          {!loading && !error && lines.length > 0 && (
            <div className="code-viewer mono" role="region" aria-label="带行号源码视图">
              {lines.map((ln, idx) => {
                const lineNo = idx + 1;
                const isHl = hlSet.has(lineNo);
                const isInRange = rangeSet.has(lineNo);
                const isAnchor = lineNo === anchorLine;
                const rowCls = isHl
                  ? 'code-line code-line--hl'
                  : isInRange
                    ? 'code-line code-line--range'
                    : 'code-line';
                return (
                  <div
                    key={lineNo}
                    ref={isAnchor ? targetRowRef : undefined}
                    className={rowCls}
                    data-line={lineNo}
                  >
                    <span className="code-line__num">{lineNo}</span>
                    <span className="code-line__text">{ln || ' '}</span>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}
