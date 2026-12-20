import { BookOpen, FileText, Maximize2, Quote } from 'lucide-react';
import type { EvidenceItem } from '../types/study';
import { RichMathMarkdown } from './RichMathMarkdown';

interface EvidenceStripProps {
  questionId: string;
  evidence: EvidenceItem[];
  showImages: boolean;
  eagerFirst?: boolean;
  onZoomImage: (item: EvidenceItem) => void;
  onOpenPdf: (item: EvidenceItem) => void;
}

export function EvidenceStrip({
  questionId,
  evidence,
  showImages,
  eagerFirst = false,
  onZoomImage,
  onOpenPdf,
}: EvidenceStripProps) {
  if (!evidence || evidence.length === 0) return null;

  return (
    <div className="evidence-band" aria-label="原文引用、知识溯源与原件跳转">
      <div className="evidence-band__head">
        <div className="evidence-band__title">
          <BookOpen size={14} aria-hidden="true" />
          <span>原文溯源、讲义定位与原页高亮截图</span>
        </div>
        <span className="mono evidence-band__count">{evidence.length} 处原件定位</span>
      </div>

      <div className="evidence-list">
        {evidence.map((ev, idx) => {
          const pillCls =
            ev.sourceKind === 'manuscript'
              ? 'source-pill source-pill--main'
              : ev.sourceKind === 'lecture'
                ? 'source-pill source-pill--lecture'
                : 'source-pill source-pill--ref';
          const pillText =
            ev.sourceKind === 'manuscript'
              ? `主稿 ${ev.docCode}`
              : ev.sourceKind === 'lecture'
                ? `课程讲义 ${ev.docCode}`
                : `本地文献 ${ev.docCode}`;

          return (
            <div key={`${questionId}-ev-${idx}`} className="evidence-entry">
              <div className="evidence-entry__meta">
                <span className={pillCls}>{pillText}</span>
                <span className="evidence-entry__doc">{ev.docTitle}</span>
                <span className="mono evidence-entry__page">
                  第 {ev.page} / {ev.totalPages} 页
                </span>
                {ev.section && <span className="meta-chip">{ev.section}</span>}
                {ev.pdfUrl && (
                  <button
                    type="button"
                    className="btn btn--secondary btn--xs evidence-open-btn"
                    onClick={() => onOpenPdf(ev)}
                  >
                    <FileText size={12} aria-hidden="true" />
                    <span>站内打开原件第 {ev.page} 页</span>
                  </button>
                )}
              </div>

              <blockquote className="evidence-quote">
                <div className="evidence-quote__label">
                  <Quote size={12} aria-hidden="true" />
                  <span>定位原文</span>
                </div>
                <p className="evidence-quote__text">{ev.quote}</p>
              </blockquote>

              {ev.whyRelevant && (
                <div className="evidence-why">
                  <strong>知识基础对应：</strong>
                  <RichMathMarkdown content={ev.whyRelevant} inline />
                </div>
              )}

              {showImages && ev.imageUrl && (
                <div className="evidence-figure">
                  <button
                    type="button"
                    className="evidence-figure__btn"
                    onClick={() => onZoomImage(ev)}
                    aria-label={`放大查看 ${ev.docTitle} 第 ${ev.page} 页高亮原文截图`}
                  >
                    <img
                      src={ev.imageUrl}
                      alt={`${ev.docTitle} 第 ${ev.page} 页原文高亮截图`}
                      width={ev.imageWidth || undefined}
                      height={ev.imageHeight || undefined}
                      loading={eagerFirst && idx === 0 ? 'eager' : 'lazy'}
                      fetchPriority={eagerFirst && idx === 0 ? 'high' : undefined}
                      className="evidence-figure__img"
                    />
                    <span className="evidence-figure__zoom">
                      <Maximize2 size={13} aria-hidden="true" />
                      <span>点击放大原页高亮截图</span>
                    </span>
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
