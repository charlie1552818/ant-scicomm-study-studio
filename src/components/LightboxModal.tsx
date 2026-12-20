import { useEffect } from 'react';
import { BookOpen, FileText, X } from 'lucide-react';
import type { EvidenceItem } from '../types/study';

interface LightboxModalProps {
  item: EvidenceItem | null;
  onClose: () => void;
  onOpenPdf?: (item: EvidenceItem) => void;
}

export function LightboxModal({ item, onClose, onOpenPdf }: LightboxModalProps) {
  useEffect(() => {
    if (!item) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [item, onClose]);

  if (!item) return null;

  return (
    <div
      className="modal-scrim"
      role="dialog"
      aria-modal="true"
      aria-label={`${item.docTitle} 第 ${item.page} 页高清高亮截图`}
      onClick={onClose}
    >
      <div className="panel panel--framed lightbox-card" onClick={(e) => e.stopPropagation()}>
        <header className="lightbox-card__head">
          <div className="lightbox-card__info">
            <BookOpen size={16} aria-hidden="true" />
            <strong>{item.docTitle}</strong>
            <span className="mono meta-chip">
              第 {item.page} / {item.totalPages} 页
            </span>
            {item.section && <span className="meta-chip">{item.section}</span>}
          </div>
          <div className="lightbox-card__actions">
            {onOpenPdf && item.pdfUrl && (
              <button
                type="button"
                className="btn btn--primary btn--sm"
                onClick={() => {
                  const target = item;
                  onClose();
                  onOpenPdf(target);
                }}
              >
                <FileText size={14} aria-hidden="true" />
                <span>在站内打开整本原件第 {item.page} 页</span>
              </button>
            )}
            <button
              type="button"
              className="icon-btn icon-btn--sm"
              aria-label="关闭高清截图弹窗"
              onClick={onClose}
            >
              <X size={16} aria-hidden="true" />
            </button>
          </div>
        </header>

        <div className="lightbox-card__stage">
          <img
            src={item.imageUrl}
            alt={`${item.docTitle} 第 ${item.page} 页高亮截图`}
            className="lightbox-card__img"
          />
        </div>

        <footer className="lightbox-card__foot">
          <div className="lightbox-card__quote-label">引用原文</div>
          <p className="lightbox-card__quote">{item.quote}</p>
          {item.whyRelevant && <p className="lightbox-card__why">{item.whyRelevant}</p>}
        </footer>
      </div>
    </div>
  );
}
