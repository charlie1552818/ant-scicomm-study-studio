import { useCallback, useEffect, useMemo, useState } from 'react';
import { BookOpenCheck, GitBranch, Library, Moon, Search, Sun, X } from 'lucide-react';
import type {
  AppView,
  EvidenceItem,
  OpenableDocument,
  PdfDrawerTarget,
  PracticeState,
  StudyDataset,
} from './types/study';
import {
  loadPracticeState,
  loadTheme,
  savePracticeState,
  saveTheme,
  type ThemeMode,
} from './utils/storage';
import { LibraryView } from './components/LibraryView';
import { LightboxModal } from './components/LightboxModal';
import { MockExamBank } from './components/MockExamBank';
import { PdfReaderDrawer } from './components/PdfReaderDrawer';
import { ProofMapView } from './components/ProofMapView';

function readInitialView(): AppView {
  if (typeof window === 'undefined') return 'mockbank';
  const v = new URLSearchParams(window.location.search).get('view');
  if (v === 'proofmap' || v === 'library' || v === 'mockbank') return v;
  return 'mockbank';
}

export function App() {
  const [theme, setTheme] = useState<ThemeMode>(() => loadTheme());
  const [view, setView] = useState<AppView>(() => readInitialView());
  const [dataset, setDataset] = useState<StudyDataset | null>(null);
  const [dataError, setDataError] = useState<string | null>(null);
  const [practice, setPractice] = useState<PracticeState>(() => loadPracticeState());
  const [zoomItem, setZoomItem] = useState<EvidenceItem | null>(null);
  const [drawerTarget, setDrawerTarget] = useState<PdfDrawerTarget | null>(null);
  const [jumpQuestionId, setJumpQuestionId] = useState<string | null>(null);
  const [jumpPaperId, setJumpPaperId] = useState<number | null>(null);
  const [quickOpen, setQuickOpen] = useState(false);
  const [quickQuery, setQuickQuery] = useState('');

  useEffect(() => {
    saveTheme(theme);
  }, [theme]);

  useEffect(() => {
    let active = true;
    fetch('./mock-exams.json')
      .then((r) => {
        if (!r.ok) throw new Error(`题库文件加载失败，状态码 ${r.status}`);
        return r.json() as Promise<StudyDataset>;
      })
      .then((d) => {
        if (active) setDataset(d);
      })
      .catch((err) => {
        if (active) setDataError(err instanceof Error ? err.message : '题库加载失败');
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setQuickOpen((v) => !v);
      } else if (e.key === 'Escape' && quickOpen) {
        setQuickOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [quickOpen]);

  const switchView = useCallback((next: AppView) => {
    setView(next);
    window.scrollTo({ top: 0, behavior: 'auto' });
    try {
      const url = new URL(window.location.href);
      url.searchParams.set('view', next);
      window.history.replaceState(null, '', url.toString());
    } catch {
      // ignore history errors
    }
  }, []);

  const handleChangePractice = useCallback((updater: (prev: PracticeState) => PracticeState) => {
    setPractice((prev) => {
      const next = updater(prev);
      savePracticeState(next);
      return next;
    });
  }, []);

  const handleJumpQuestion = useCallback(
    (qid: string) => {
      switchView('mockbank');
      setJumpQuestionId(qid);
    },
    [switchView],
  );

  const handleSelectPaperFromLibrary = useCallback(
    (paperId: number) => {
      switchView('mockbank');
      setJumpPaperId(paperId);
    },
    [switchView],
  );

  const handleOpenEvidencePdf = useCallback((ev: EvidenceItem) => {
    if (!ev.pdfUrl) return;
    setDrawerTarget({
      docCode: ev.docCode,
      docTitle: ev.docTitle,
      pdfUrl: ev.pdfUrl,
      page: ev.page,
      totalPages: ev.totalPages,
      quote: ev.quote,
      whyRelevant: ev.whyRelevant,
      sourceKind: ev.sourceKind,
    });
  }, []);

  const handleOpenDocument = useCallback((doc: OpenableDocument, page = 1) => {
    setDrawerTarget({
      docCode: doc.docCode,
      docTitle: doc.title,
      pdfUrl: doc.pdfUrl,
      page,
      totalPages: doc.totalPages,
      whyRelevant: doc.sourceNote,
      sourceKind: doc.group,
    });
  }, []);

  const quickResults = useMemo(() => {
    const kw = quickQuery.trim().toLowerCase();
    if (!kw || !dataset) return { qs: [], papers: [], docs: [] };
    const qs = dataset.questions
      .filter(
        (q) =>
          q.id.toLowerCase().includes(kw) ||
          q.title.toLowerCase().includes(kw) ||
          q.moduleTag.toLowerCase().includes(kw) ||
          q.sectionTag.toLowerCase().includes(kw) ||
          q.evidence.some((e) => e.quote.toLowerCase().includes(kw)),
      )
      .slice(0, 8);
    const papers = dataset.papers
      .filter(
        (p) =>
          p.code.toLowerCase().includes(kw) ||
          p.title.toLowerCase().includes(kw) ||
          p.subtitle.toLowerCase().includes(kw) ||
          p.authors.toLowerCase().includes(kw),
      )
      .slice(0, 5);
    const docs = dataset.documents
      .filter(
        (d) =>
          d.docCode.toLowerCase().includes(kw) ||
          d.title.toLowerCase().includes(kw) ||
          d.authors.toLowerCase().includes(kw),
      )
      .slice(0, 5);
    return { qs, papers, docs };
  }, [quickQuery, dataset]);

  const toggleTheme = () => setTheme((t) => (t === 'dark' ? 'light' : 'dark'));

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar__inner">
          <div className="brand-wrap">
            <button
              type="button"
              className="brand-link"
              onClick={() => switchView('mockbank')}
            >
              <span className="brand-stamp" aria-hidden="true">
                AN
              </span>
              <span className="brand-title">行动者网络科技传播题库</span>
            </button>
            <span className="brand-sub hide-mobile">GBA-ANT / 16 Openable Docs</span>
          </div>

          <nav className="topnav" aria-label="主功能导航">
            <button
              type="button"
              className={view === 'mockbank' ? 'topnav__btn topnav__btn--active' : 'topnav__btn'}
              onClick={() => switchView('mockbank')}
            >
              <BookOpenCheck size={15} aria-hidden="true" />
              <span>在线刷题</span>
            </button>
            <button
              type="button"
              className={view === 'proofmap' ? 'topnav__btn topnav__btn--active' : 'topnav__btn'}
              onClick={() => switchView('proofmap')}
            >
              <GitBranch size={15} aria-hidden="true" />
              <span>推导链与待测问题</span>
            </button>
            <button
              type="button"
              className={view === 'library' ? 'topnav__btn topnav__btn--active' : 'topnav__btn'}
              onClick={() => switchView('library')}
            >
              <Library size={15} aria-hidden="true" />
              <span>原件与讲义库</span>
            </button>
          </nav>

          <div className="topbar__actions">
            <button
              type="button"
              className="btn btn--secondary btn--sm"
              onClick={() => setQuickOpen(true)}
              title="全局检索题目、公式、原文引句与本地原件"
            >
              <Search size={14} aria-hidden="true" />
              <span className="hide-mobile">全局检索</span>
              <kbd className="kbd mono hide-mobile">Ctrl K</kbd>
            </button>

            <button
              type="button"
              className="icon-btn"
              aria-label={theme === 'dark' ? '切换浅色纸面模式' : '切换深色炭纸模式'}
              onClick={toggleTheme}
            >
              {theme === 'dark' ? (
                <Sun size={16} aria-hidden="true" />
              ) : (
                <Moon size={16} aria-hidden="true" />
              )}
            </button>
          </div>
        </div>
      </header>

      <main className="main-stage">
        {dataError && (
          <div className="panel pdf-error-box" role="alert">
            <p className="pdf-error-title">{dataError}</p>
          </div>
        )}

        {!dataset && !dataError && (
          <div className="panel empty-state">正在加载论文、7 篇核心文献与 7 份公开讲义完整题库…</div>
        )}

        {dataset && view === 'mockbank' && (
          <MockExamBank
            dataset={dataset}
            practice={practice}
            onChangePractice={handleChangePractice}
            onZoomEvidence={setZoomItem}
            onOpenEvidencePdf={handleOpenEvidencePdf}
            onOpenDocument={handleOpenDocument}
            jumpQuestionId={jumpQuestionId}
            onClearJump={() => setJumpQuestionId(null)}
            jumpPaperId={jumpPaperId}
            onClearJumpPaper={() => setJumpPaperId(null)}
          />
        )}

        {dataset && view === 'proofmap' && (
          <ProofMapView
            dataset={dataset}
            practice={practice}
            onJumpQuestion={handleJumpQuestion}
            onOpenDocument={handleOpenDocument}
          />
        )}

        {dataset && view === 'library' && (
          <LibraryView
            dataset={dataset}
            practice={practice}
            onSelectPaper={handleSelectPaperFromLibrary}
            onOpenDocument={handleOpenDocument}
          />
        )}
      </main>

      <LightboxModal
        item={zoomItem}
        onClose={() => setZoomItem(null)}
        onOpenPdf={handleOpenEvidencePdf}
      />

      <PdfReaderDrawer target={drawerTarget} onClose={() => setDrawerTarget(null)} />

      {/* Ctrl+K Quick Jump Modal */}
      {quickOpen && (
        <div
          className="modal-scrim"
          onClick={() => setQuickOpen(false)}
          role="dialog"
          aria-modal="true"
          aria-label="全局题库、文献与讲义检索"
        >
          <div className="panel panel--framed quick-modal" onClick={(e) => e.stopPropagation()}>
            <div className="quick-modal__bar">
              <Search size={16} aria-hidden="true" />
              <input
                autoFocus
                type="search"
                className="quick-modal__input"
                placeholder="检索题目、公式、原文引句或原件，例如：关系转译、EffW、Louvain、Burt、Callon、Law…"
                value={quickQuery}
                onChange={(e) => setQuickQuery(e.target.value)}
              />
              <button
                type="button"
                className="icon-btn icon-btn--sm"
                aria-label="关闭检索弹窗"
                onClick={() => setQuickOpen(false)}
              >
                <X size={15} aria-hidden="true" />
              </button>
            </div>

            <div className="quick-modal__body">
              {!quickQuery.trim() ? (
                <p className="quick-modal__hint">
                  输入关键词直达对应题目、参考文献套卷，或直接在站内打开对应本地 PDF 与公开课程讲义。
                </p>
              ) : (
                <>
                  {quickResults.qs.length > 0 && (
                    <div className="quick-group">
                      <div className="quick-group__title">匹配题目</div>
                      {quickResults.qs.map((q) => (
                        <button
                          key={q.id}
                          type="button"
                          className="quick-row"
                          onClick={() => {
                            setQuickOpen(false);
                            handleJumpQuestion(q.id);
                          }}
                        >
                          <span className="mono quick-row__id">{q.id}</span>
                          <span className="quick-row__text">{q.title}</span>
                          <span className="meta-chip">{q.type}</span>
                        </button>
                      ))}
                    </div>
                  )}

                  {quickResults.papers.length > 0 && (
                    <div className="quick-group">
                      <div className="quick-group__title">匹配套卷</div>
                      {quickResults.papers.map((p) => (
                        <button
                          key={p.id}
                          type="button"
                          className="quick-row"
                          onClick={() => {
                            setQuickOpen(false);
                            handleSelectPaperFromLibrary(p.id);
                          }}
                        >
                          <span className="mono quick-row__id">{p.code}</span>
                          <span className="quick-row__text">
                            {p.authors} / {p.title}
                          </span>
                          <span className="meta-chip">{p.questionCount} 题</span>
                        </button>
                      ))}
                    </div>
                  )}

                  {quickResults.docs.length > 0 && (
                    <div className="quick-group">
                      <div className="quick-group__title">站内打开原件 PDF</div>
                      {quickResults.docs.map((d) => (
                        <button
                          key={d.docCode}
                          type="button"
                          className="quick-row"
                          onClick={() => {
                            setQuickOpen(false);
                            handleOpenDocument(d, 1);
                          }}
                        >
                          <span className="mono quick-row__id">{d.docCode}</span>
                          <span className="quick-row__text">{d.title}</span>
                          <span className="meta-chip">{d.totalPages} 页</span>
                        </button>
                      ))}
                    </div>
                  )}

                  {quickResults.qs.length === 0 &&
                    quickResults.papers.length === 0 &&
                    quickResults.docs.length === 0 && (
                      <p className="quick-modal__hint">没有找到匹配结果，请更换关键词重试。</p>
                    )}
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
