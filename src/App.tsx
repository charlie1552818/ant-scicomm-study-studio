import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  BookOpenCheck,
  Check,
  CloudMoon,
  GitBranch,
  Keyboard,
  Layers,
  Library,
  Moon,
  RefreshCw,
  Search,
  Sun,
  Waves,
  X,
} from 'lucide-react';
import type {
  AppView,
  CodeDrawerTarget,
  EvidenceItem,
  OpenableDocument,
  OpenableSourceFile,
  PdfDrawerTarget,
  PracticeState,
  StudyDataset,
} from './types/study';
import { loadPracticeState, savePracticeState } from './utils/storage';
import {
  THEME_CYCLE,
  THEME_META,
  applyThemeToDom,
  cycleThemeManually,
  loadEffectiveTheme,
  type EffectiveThemeResult,
} from './utils/themeSchedule';
import { CodeReaderDrawer } from './components/CodeReaderDrawer';
import { LibraryView } from './components/LibraryView';
import { LightboxModal } from './components/LightboxModal';
import { MockExamBank } from './components/MockExamBank';
import { PdfReaderDrawer } from './components/PdfReaderDrawer';
import { ProofMapView } from './components/ProofMapView';

const NAV_ITEMS: Array<{
  id: AppView;
  label: string;
  shortLabel: string;
  icon: typeof BookOpenCheck;
}> = [
  { id: 'original', label: '原稿考题', shortLabel: '原稿', icon: BookOpenCheck },
  { id: 'extended', label: '拓展题库', shortLabel: '拓展', icon: Layers },
  { id: 'proofmap', label: '推导链与待测问题', shortLabel: '推导', icon: GitBranch },
  { id: 'library', label: '原件与源码库', shortLabel: '原件', icon: Library },
];

function readInitialView(): AppView {
  if (typeof window === 'undefined') return 'original';
  const v = new URLSearchParams(window.location.search).get('view');
  if (v === 'original' || v === 'extended' || v === 'proofmap' || v === 'library') return v;
  if (v === 'mockbank') return 'original';
  return 'original';
}

function MiniProgressRing({ value, max, size = 20 }: { value: number; max: number; size?: number }) {
  const strokeWidth = 2.5;
  const pct = max > 0 ? Math.max(0, Math.min(1, value / max)) : 0;
  const r = (size - strokeWidth) / 2;
  const c = 2 * Math.PI * r;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="var(--color-border-strong)"
        strokeWidth={strokeWidth}
      />
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="var(--color-accent)"
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={c}
        strokeDashoffset={c * (1 - pct)}
        transform={`rotate(-90 ${size / 2} ${size / 2})`}
      />
    </svg>
  );
}

export function App() {
  const [themeState, setThemeState] = useState<EffectiveThemeResult>(() => loadEffectiveTheme());
  const theme = themeState.theme;
  const [globalToast, setGlobalToast] = useState<string | null>(null);
  const [swWaitingWorker, setSwWaitingWorker] = useState<ServiceWorker | null>(null);
  const [scrolled, setScrolled] = useState(false);
  const [mobileQuizFocus, setMobileQuizFocus] = useState(false);
  const [shortcutsOpen, setShortcutsOpen] = useState(false);

  const [view, setView] = useState<AppView>(() => readInitialView());
  const [dataset, setDataset] = useState<StudyDataset | null>(null);
  const [dataError, setDataError] = useState<string | null>(null);
  const [practice, setPractice] = useState<PracticeState>(() => loadPracticeState());
  const [zoomItem, setZoomItem] = useState<EvidenceItem | null>(null);
  const [drawerTarget, setDrawerTarget] = useState<PdfDrawerTarget | null>(null);
  const [codeTarget, setCodeTarget] = useState<CodeDrawerTarget | null>(null);
  const [jumpQuestionId, setJumpQuestionId] = useState<string | null>(null);
  const [jumpPaperId, setJumpPaperId] = useState<number | null>(null);
  const [jumpTab, setJumpTab] = useState<'srs' | null>(null);
  const [quickOpen, setQuickOpen] = useState(false);
  const [quickQuery, setQuickQuery] = useState('');

  useEffect(() => {
    applyThemeToDom(theme);
  }, [theme]);

  useEffect(() => {
    const syncByBeijingClock = () => {
      const next = loadEffectiveTheme();
      setThemeState((prev) => {
        if (prev.theme !== next.theme) {
          const root = document.documentElement;
          root.classList.add('theme-switching');
          applyThemeToDom(next.theme);
          window.requestAnimationFrame(() => {
            window.requestAnimationFrame(() => {
              root.classList.remove('theme-switching');
            });
          });
          setGlobalToast(
            `北京时间 ${next.scheduled.timeLabel}（${next.scheduled.slotLabel}），已自动切换至：${THEME_META[next.theme].label}`,
          );
          window.setTimeout(() => setGlobalToast(null), 3000);
          return next;
        }
        if (
          prev.isManual !== next.isManual ||
          prev.scheduled.slotKey !== next.scheduled.slotKey ||
          prev.scheduled.timeLabel !== next.scheduled.timeLabel
        ) {
          return next;
        }
        return prev;
      });
    };

    const timerId = window.setInterval(syncByBeijingClock, 20000);
    const onVisibility = () => {
      if (document.visibilityState === 'visible') syncByBeijingClock();
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => {
      window.clearInterval(timerId);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, []);

  useEffect(() => {
    const onSwUpdate = (ev: Event) => {
      const customEv = ev as CustomEvent<{ waiting?: ServiceWorker }>;
      if (customEv.detail?.waiting) setSwWaitingWorker(customEv.detail.waiting);
    };
    window.addEventListener('ant-scicomm-sw-update', onSwUpdate);
    return () => window.removeEventListener('ant-scicomm-sw-update', onSwUpdate);
  }, []);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 4);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => {
    if (view !== 'original' && view !== 'extended') setMobileQuizFocus(false);
  }, [view]);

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
        setShortcutsOpen(false);
        setQuickOpen((v) => !v);
      } else if (
        e.key === '?' &&
        !e.ctrlKey &&
        !e.metaKey &&
        !e.altKey &&
        !['INPUT', 'TEXTAREA', 'SELECT'].includes((e.target as HTMLElement | null)?.tagName || '')
      ) {
        e.preventDefault();
        setQuickOpen(false);
        setShortcutsOpen((v) => !v);
      } else if (e.key === 'Escape') {
        if (quickOpen) setQuickOpen(false);
        if (shortcutsOpen) setShortcutsOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [quickOpen, shortcutsOpen]);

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

  const originalDataset = useMemo<StudyDataset | null>(() => {
    if (!dataset) return null;
    const papers = dataset.papers.filter((p) => p.group === 'original');
    const paperIds = new Set(papers.map((p) => p.id));
    const questions = dataset.questions.filter((q) => paperIds.has(q.paperId));
    return {
      ...dataset,
      papers,
      questions,
    };
  }, [dataset]);

  const extendedDataset = useMemo<StudyDataset | null>(() => {
    if (!dataset) return null;
    const papers = dataset.papers.filter((p) => p.group !== 'original');
    const paperIds = new Set(papers.map((p) => p.id));
    const questions = dataset.questions.filter((q) => paperIds.has(q.paperId));
    return {
      ...dataset,
      papers,
      questions,
    };
  }, [dataset]);

  const handleJumpQuestion = useCallback(
    (qid: string) => {
      const targetQ = dataset?.questions.find((q) => q.id === qid);
      const targetPaper = targetQ ? dataset?.papers.find((p) => p.id === targetQ.paperId) : null;
      switchView(targetPaper?.group === 'original' ? 'original' : 'extended');
      setJumpQuestionId(qid);
    },
    [dataset, switchView],
  );

  const handleSelectPaperFromLibrary = useCallback(
    (paperId: number) => {
      const targetPaper = dataset?.papers.find((p) => p.id === paperId);
      switchView(targetPaper?.group === 'original' ? 'original' : 'extended');
      setJumpPaperId(paperId);
    },
    [dataset, switchView],
  );

  const handleOpenEvidencePdf = useCallback((ev: EvidenceItem) => {
    if (!ev.pdfUrl) return;
    setCodeTarget(null);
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
    setCodeTarget(null);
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

  const handleOpenCodeJump = useCallback((target: CodeDrawerTarget) => {
    setDrawerTarget(null);
    setCodeTarget(target);
  }, []);

  const handleOpenSourceFile = useCallback((sf: OpenableSourceFile) => {
    setDrawerTarget(null);
    setCodeTarget({
      filePath: sf.filePath,
      fileTitle: `${sf.fileName} · ${sf.title}`,
      language: sf.language,
      url: sf.url,
      whyRelevant: sf.title,
    });
  }, []);

  const handleToggleTheme = useCallback(() => {
    const root = document.documentElement;
    root.classList.add('theme-switching');
    const next = cycleThemeManually(themeState.theme);
    applyThemeToDom(next.theme);
    setThemeState(next);
    setGlobalToast(
      next.isManual
        ? `已手动切换至：${THEME_META[next.theme].label}（当前时段内有效，下一北京时间时段自动恢复）`
        : `已恢复当前北京时间自动主题：${THEME_META[next.theme].label}`,
    );
    window.setTimeout(() => setGlobalToast(null), 2600);
    window.requestAnimationFrame(() => {
      window.requestAnimationFrame(() => {
        root.classList.remove('theme-switching');
      });
    });
  }, [themeState.theme]);

  const quickResults = useMemo(() => {
    const kw = quickQuery.trim().toLowerCase();
    if (!kw || !dataset) return { qs: [], papers: [], docs: [], codes: [] };
    const qs = dataset.questions
      .filter(
        (q) =>
          q.id.toLowerCase().includes(kw) ||
          q.title.toLowerCase().includes(kw) ||
          q.moduleTag.toLowerCase().includes(kw) ||
          q.sectionTag.toLowerCase().includes(kw) ||
          (q.sentenceId && q.sentenceId.toLowerCase().includes(kw)) ||
          (q.codeJump && q.codeJump.filePath.toLowerCase().includes(kw)) ||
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
    const codes = (dataset.sourceFiles || [])
      .filter(
        (sf) =>
          sf.fileName.toLowerCase().includes(kw) ||
          sf.filePath.toLowerCase().includes(kw) ||
          sf.title.toLowerCase().includes(kw),
      )
      .slice(0, 5);
    return { qs, papers, docs, codes };
  }, [quickQuery, dataset]);

  const topbarStats = useMemo(() => {
    const scopeDs = view === 'extended' ? extendedDataset : view === 'original' ? originalDataset : dataset;
    const total = scopeDs?.questions.length || 0;
    const now = Date.now();
    let done = 0;
    let due = 0;
    let origDue = 0;
    if (scopeDs) {
      for (const q of scopeDs.questions) {
        if (practice.doneKeys[q.id]) done++;
      }
    }
    if (dataset) {
      const origPids = new Set(dataset.papers.filter((p) => p.group === 'original').map((p) => p.id));
      for (const q of dataset.questions) {
        const nextDue = practice.srsNextDue[q.id];
        if (nextDue !== undefined && nextDue <= now) {
          due++;
          if (origPids.has(q.paperId)) origDue++;
        }
      }
    }
    const pct = total > 0 ? Math.round((done / total) * 100) : 0;
    return { total, done, due, origDue, pct };
  }, [view, originalDataset, extendedDataset, dataset, practice.doneKeys, practice.srsNextDue]);

  const nextTheme = THEME_CYCLE[(THEME_CYCLE.indexOf(theme) + 1) % THEME_CYCLE.length];
  const themeTooltip = `当前：${THEME_META[theme].label}（${
    themeState.isManual ? '手动覆盖' : '自动'
  } · 北京时间 ${themeState.scheduled.timeLabel} ${themeState.scheduled.slotLabel}）· 点击切换至「${
    THEME_META[nextTheme].short
  }」`;

  return (
    <div className={mobileQuizFocus ? 'app-shell app-shell--quiz-focus' : 'app-shell'}>
      {globalToast && (
        <div className="toast-notice" role="status" aria-live="polite">
          <Check size={15} aria-hidden="true" />
          <span>{globalToast}</span>
        </div>
      )}

      <header className={scrolled ? 'topbar topbar--scrolled' : 'topbar'}>
        <div className="topbar__inner">
          <div className="brand-wrap">
            <button
              type="button"
              className="brand-link"
              onClick={() => switchView('original')}
            >
              <span className="brand-stamp" aria-hidden="true">
                <svg width="19" height="19" viewBox="0 0 24 24" fill="none">
                  <path
                    d="M9.8 6.5H15M6.5 9.8V15M17.5 9V14.2M9 17.5H14.2M8.9 8.9L15.1 15.1"
                    stroke="currentColor"
                    strokeWidth="2"
                  />
                  <circle cx="6.5" cy="6.5" r="3.5" fill="currentColor" />
                  <rect x="15" y="4" width="5" height="5" stroke="currentColor" strokeWidth="2" />
                  <rect x="4" y="15" width="5" height="5" stroke="currentColor" strokeWidth="2" />
                  <circle cx="17.5" cy="17.5" r="3.5" fill="currentColor" />
                </svg>
              </span>
              <span className="brand-title">行动者网络</span>
            </button>
          </div>

          <nav className="primary-tabs" role="tablist" aria-label="主功能导航">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const selected = view === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  role="tab"
                  aria-selected={selected}
                  className="primary-tab"
                  onClick={() => switchView(item.id)}
                >
                  <Icon size={15} aria-hidden="true" />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>

          <div className="topbar__actions">
            <button
              type="button"
              className="topbar-search-btn"
              onClick={() => setQuickOpen(true)}
              title="全局检索题目、公式、原文引句、本地原件与源码"
            >
              <Search size={14} aria-hidden="true" />
              <span className="hide-mobile">搜索</span>
              <kbd className="kbd mono hide-mobile">Ctrl K</kbd>
            </button>

            {topbarStats.due > 0 && (
              <button
                type="button"
                className="srs-due-pill num"
                onClick={() => {
                  switchView(topbarStats.origDue > 0 ? 'original' : 'extended');
                  setJumpTab('srs');
                }}
                title="点击前往今日待复习题目"
              >
                待复习 {topbarStats.due}
              </button>
            )}

            {topbarStats.total > 0 && (
              <button
                type="button"
                className="progress-widget hide-mobile"
                onClick={() => switchView(view === 'extended' ? 'extended' : 'original')}
                title={`已练习 ${topbarStats.done}/${topbarStats.total} · ${topbarStats.pct}%`}
              >
                <MiniProgressRing value={topbarStats.done} max={topbarStats.total} />
                <span className="progress-widget__pair num">
                  <strong>
                    {topbarStats.done}/{topbarStats.total}
                  </strong>
                  <span>· {topbarStats.pct}%</span>
                </span>
              </button>
            )}

            <button
              type="button"
              className="icon-btn hide-mobile"
              aria-label="键盘快捷键速查"
              title="键盘快捷键速查"
              onClick={() => setShortcutsOpen(true)}
            >
              <Keyboard size={15} aria-hidden="true" />
            </button>

            <button
              type="button"
              className="theme-cycle-btn"
              aria-label={themeTooltip}
              title={themeTooltip}
              onClick={handleToggleTheme}
            >
              {theme === 'suncoast' ? (
                <Waves size={16} aria-hidden="true" />
              ) : theme === 'suncoast-dark' ? (
                <CloudMoon size={16} aria-hidden="true" />
              ) : theme === 'light' ? (
                <Sun size={16} aria-hidden="true" />
              ) : (
                <Moon size={16} aria-hidden="true" />
              )}
              <span>{THEME_META[theme].short}</span>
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
          <div className="panel empty-state">
            正在加载原稿考题与拓展题库数据…
          </div>
        )}

        {originalDataset && view === 'original' && (
          <MockExamBank
            key="original"
            zone="original"
            dataset={originalDataset}
            practice={practice}
            onChangePractice={handleChangePractice}
            onZoomEvidence={setZoomItem}
            onOpenEvidencePdf={handleOpenEvidencePdf}
            onOpenDocument={handleOpenDocument}
            onOpenCodeJump={handleOpenCodeJump}
            jumpQuestionId={jumpQuestionId}
            onClearJump={() => setJumpQuestionId(null)}
            jumpPaperId={jumpPaperId}
            onClearJumpPaper={() => setJumpPaperId(null)}
            jumpTab={jumpTab}
            onClearJumpTab={() => setJumpTab(null)}
            onQuizFocusChange={setMobileQuizFocus}
          />
        )}

        {extendedDataset && view === 'extended' && (
          <MockExamBank
            key="extended"
            zone="extended"
            dataset={extendedDataset}
            practice={practice}
            onChangePractice={handleChangePractice}
            onZoomEvidence={setZoomItem}
            onOpenEvidencePdf={handleOpenEvidencePdf}
            onOpenDocument={handleOpenDocument}
            onOpenCodeJump={handleOpenCodeJump}
            jumpQuestionId={jumpQuestionId}
            onClearJump={() => setJumpQuestionId(null)}
            jumpPaperId={jumpPaperId}
            onClearJumpPaper={() => setJumpPaperId(null)}
            jumpTab={jumpTab}
            onClearJumpTab={() => setJumpTab(null)}
            onQuizFocusChange={setMobileQuizFocus}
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
            onOpenSourceFile={handleOpenSourceFile}
          />
        )}
      </main>

      <nav className="mobile-bottom-nav" role="tablist" aria-label="移动端主导航">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const selected = view === item.id;
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={selected}
              className="mobile-bottom-nav__btn"
              onClick={() => switchView(item.id)}
            >
              <Icon size={20} aria-hidden="true" />
              <span>{item.shortLabel}</span>
            </button>
          );
        })}
      </nav>

      <LightboxModal
        item={zoomItem}
        onClose={() => setZoomItem(null)}
        onOpenPdf={handleOpenEvidencePdf}
      />

      <PdfReaderDrawer target={drawerTarget} onClose={() => setDrawerTarget(null)} />

      <CodeReaderDrawer target={codeTarget} onClose={() => setCodeTarget(null)} />

      {/* Ctrl+K Quick Jump Modal */}
      {quickOpen && (
        <div
          className="modal-scrim"
          onClick={() => setQuickOpen(false)}
          role="dialog"
          aria-modal="true"
          aria-label="全局题库、文献与源码检索"
        >
          <div className="panel panel--framed quick-modal" onClick={(e) => e.stopPropagation()}>
            <div className="quick-modal__bar">
              <Search size={16} aria-hidden="true" />
              <input
                autoFocus
                type="search"
                className="quick-modal__input"
                placeholder="检索题目、句号 S001、Curveball、Latour、Kitagawa、P23 或本地源码文件名…"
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
                  输入关键词直达对应挖空题目、图表素材卷、本地文献 PDF，或直接打开 R/Python 源码文件定位到具体行。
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

                  {quickResults.codes.length > 0 && (
                    <div className="quick-group">
                      <div className="quick-group__title">站内打开本地源码</div>
                      {quickResults.codes.map((sf) => (
                        <button
                          key={sf.filePath}
                          type="button"
                          className="quick-row"
                          onClick={() => {
                            setQuickOpen(false);
                            handleOpenSourceFile(sf);
                          }}
                        >
                          <span className="mono quick-row__id">{sf.language.toUpperCase()}</span>
                          <span className="quick-row__text">
                            {sf.fileName} · {sf.title}
                          </span>
                          <span className="meta-chip mono">{sf.lineCount} 行</span>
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
                    quickResults.codes.length === 0 &&
                    quickResults.docs.length === 0 && (
                      <p className="quick-modal__hint">没有找到匹配结果，请更换关键词重试。</p>
                    )}
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Shortcuts Help Modal */}
      {shortcutsOpen && (
        <div
          className="modal-scrim"
          onClick={() => setShortcutsOpen(false)}
          role="dialog"
          aria-modal="true"
          aria-label="键盘快捷键速查"
        >
          <div className="shortcuts-modal" onClick={(e) => e.stopPropagation()}>
            <div className="shortcuts-modal__head">
              <strong>键盘快捷键速查</strong>
              <button
                type="button"
                className="icon-btn icon-btn--sm"
                aria-label="关闭快捷键帮助"
                onClick={() => setShortcutsOpen(false)}
              >
                <X size={15} aria-hidden="true" />
              </button>
            </div>
            <div className="shortcuts-list">
              <div className="shortcuts-row">
                <span>选择题快速作答</span>
                <kbd className="kbd mono">A - D / 1 - 4</kbd>
              </div>
              <div className="shortcuts-row">
                <span>上一题 / 下一题</span>
                <kbd className="kbd mono">← / →</kbd>
              </div>
              <div className="shortcuts-row">
                <span>全局搜索题目、文献与本地源码</span>
                <kbd className="kbd mono">Ctrl + K</kbd>
              </div>
              <div className="shortcuts-row">
                <span>切换快捷键帮助弹窗</span>
                <kbd className="kbd mono">?</kbd>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* PWA Update Toast */}
      {swWaitingWorker && (
        <div className="sw-update-toast" role="status" aria-live="polite">
          <span>发现新版本内容已就绪</span>
          <button
            type="button"
            className="btn btn--primary btn--xs"
            onClick={() => swWaitingWorker.postMessage({ type: 'SKIP_WAITING' })}
          >
            <RefreshCw size={13} aria-hidden="true" />
            <span>点击刷新</span>
          </button>
          <button
            type="button"
            className="icon-btn icon-btn--sm"
            aria-label="稍后刷新"
            onClick={() => setSwWaitingWorker(null)}
          >
            <X size={14} aria-hidden="true" />
          </button>
        </div>
      )}
    </div>
  );
}

export default App;
