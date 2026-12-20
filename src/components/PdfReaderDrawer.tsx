import { useEffect, useState } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Download,
  ExternalLink,
  FileText,
  X,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import type { PdfDrawerTarget } from '../types/study';
import { PdfSlideCanvas } from './PdfSlideCanvas';
import { RichMathMarkdown } from './RichMathMarkdown';

interface PdfReaderDrawerProps {
  target: PdfDrawerTarget | null;
  onClose: () => void;
}

export function PdfReaderDrawer({ target, onClose }: PdfReaderDrawerProps) {
  const [pageNum, setPageNum] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [pageInput, setPageInput] = useState('1');
  const [zoom, setZoom] = useState(1);

  useEffect(() => {
    if (!target) return;
    setPageNum(target.page);
    setPageInput(String(target.page));
    setTotalPages(target.totalPages);
    setZoom(1);
  }, [target]);

  useEffect(() => {
    if (!target) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
        return;
      }
      const el = e.target as HTMLElement | null;
      if (el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA')) return;
      if (e.key === 'ArrowLeft') {
        e.preventDefault();
        setPageNum((p) => {
          const next = Math.max(1, p - 1);
          setPageInput(String(next));
          return next;
        });
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        setPageNum((p) => {
          const next = Math.min(totalPages, p + 1);
          setPageInput(String(next));
          return next;
        });
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [target, onClose, totalPages]);

  if (!target) return null;

  const goPage = (n: number) => {
    const clamped = Math.max(1, Math.min(totalPages, n));
    setPageNum(clamped);
    setPageInput(String(clamped));
  };

  const kindLabel =
    target.sourceKind === 'manuscript'
      ? '主论文 / 报告'
      : target.sourceKind === 'lecture'
        ? '公开课程讲义与方法原典'
        : '本地核心参考文献';

  return (
    <div
      className="drawer-scrim"
      role="dialog"
      aria-modal="true"
      aria-label={`站内原件阅读器：${target.docTitle}`}
      onClick={onClose}
    >
      <aside className="drawer-panel" onClick={(e) => e.stopPropagation()}>
        <header className="drawer-head">
          <div className="drawer-head__info">
            <div className="drawer-head__badges">
              <span className="source-pill source-pill--main">{kindLabel}</span>
              <span className="meta-chip mono">{target.docCode}</span>
              <span className="meta-chip mono">
                第 {pageNum} / {totalPages} 页
              </span>
            </div>
            <h2 className="drawer-head__title">{target.docTitle}</h2>
          </div>

          <button type="button" className="icon-btn" onClick={onClose} aria-label="关闭原件阅读抽屉">
            <X size={18} aria-hidden="true" />
          </button>
        </header>

        {(target.whyRelevant || target.quote) && (
          <div className="drawer-context">
            {target.whyRelevant && (
              <div className="drawer-context__why">
                <span className="drawer-context__tag">本题知识依据</span>
                <RichMathMarkdown content={target.whyRelevant} inline />
              </div>
            )}
            {target.quote && <p className="drawer-context__quote">“{target.quote}”</p>}
          </div>
        )}

        <div className="drawer-toolbar">
          <div className="drawer-toolbar__group">
            <button
              type="button"
              className="icon-btn icon-btn--sm"
              disabled={pageNum <= 1}
              onClick={() => goPage(pageNum - 1)}
              aria-label="上一页"
              title="上一页"
            >
              <ChevronLeft size={15} aria-hidden="true" />
            </button>
            <form
              className="page-jump-form"
              onSubmit={(e) => {
                e.preventDefault();
                const parsed = Number.parseInt(pageInput, 10);
                if (Number.isFinite(parsed)) goPage(parsed);
              }}
            >
              <input
                type="number"
                min={1}
                max={totalPages}
                className="page-jump-input mono"
                value={pageInput}
                onChange={(e) => setPageInput(e.target.value)}
                aria-label="跳转页码"
              />
              <span className="mono page-jump-total">/ {totalPages}</span>
            </form>
            <button
              type="button"
              className="icon-btn icon-btn--sm"
              disabled={pageNum >= totalPages}
              onClick={() => goPage(pageNum + 1)}
              aria-label="下一页"
              title="下一页"
            >
              <ChevronRight size={15} aria-hidden="true" />
            </button>
          </div>

          <div className="drawer-toolbar__group">
            <button
              type="button"
              className="icon-btn icon-btn--sm"
              onClick={() => setZoom((z) => Math.max(0.65, Math.round((z - 0.15) * 100) / 100))}
              aria-label="缩小页面"
              title="缩小"
            >
              <ZoomOut size={15} aria-hidden="true" />
            </button>
            <button
              type="button"
              className="btn btn--quiet btn--sm mono"
              onClick={() => setZoom(1)}
              title="重置缩放"
            >
              {Math.round(zoom * 100)}%
            </button>
            <button
              type="button"
              className="icon-btn icon-btn--sm"
              onClick={() => setZoom((z) => Math.min(2.4, Math.round((z + 0.15) * 100) / 100))}
              aria-label="放大页面"
              title="放大"
            >
              <ZoomIn size={15} aria-hidden="true" />
            </button>

            <a
              className="btn btn--secondary btn--sm"
              href={`${target.pdfUrl}#page=${pageNum}`}
              target="_blank"
              rel="noreferrer"
            >
              <ExternalLink size={14} aria-hidden="true" />
              <span>新标签打开</span>
            </a>

            <a className="btn btn--secondary btn--sm" href={target.pdfUrl} download={`${target.docCode}.pdf`}>
              <Download size={14} aria-hidden="true" />
              <span>下载 PDF</span>
            </a>
          </div>
        </div>

        <div className="drawer-body">
          <PdfSlideCanvas
            pdfUrl={target.pdfUrl}
            pageNum={pageNum}
            zoom={zoom}
            onLoadedPageCount={(n) => setTotalPages(n)}
          />
          <div className="drawer-foot-note">
            <FileText size={13} aria-hidden="true" />
            <span>支持键盘左右方向键翻页、顶部输入页码直达与原件下载。</span>
          </div>
        </div>
      </aside>
    </div>
  );
}
