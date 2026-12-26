import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  Award,
  Bookmark,
  Camera,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  Code2,
  Compass,
  Copy,
  Download,
  Eye,
  EyeOff,
  FileDown,
  FileSearch,
  FileText,
  Grid2x2,
  History,
  Layers,
  Maximize2,
  Pause,
  Play,
  RotateCcw,
  Send,
  Shuffle,
  Sparkles,
  Star,
  Timer,
  TrendingUp,
  Upload,
  X,
  XCircle,
} from 'lucide-react';
import type {
  BankZone,
  CodeDrawerTarget,
  EvidenceItem,
  OpenableDocument,
  PaperGroup,
  PaperSubmission,
  PracticeState,
  QuestionType,
  SelfRating,
  StemImageItem,
  StudyDataset,
  StudyPaper,
  StudyQuestion,
} from '../types/study';
import { computeNextSrsDue, createEmptyPracticeState } from '../utils/storage';
import { buildShuffledOptions, getSessionShuffleSalt } from '../utils/optionShuffle';
import {
  copyQuestionImageToClipboard,
  downloadQuestionImage,
  type SnapshotOptionItem,
} from '../utils/captureQuestionImage';
import { RichMathMarkdown } from './RichMathMarkdown';
import { EvidenceStrip } from './EvidenceStrip';

interface MockExamBankProps {
  zone: BankZone;
  dataset: StudyDataset;
  practice: PracticeState;
  onChangePractice: (updater: (prev: PracticeState) => PracticeState) => void;
  onZoomEvidence: (item: EvidenceItem) => void;
  onOpenEvidencePdf: (item: EvidenceItem) => void;
  onOpenDocument: (doc: OpenableDocument, page?: number) => void;
  onOpenCodeJump: (target: CodeDrawerTarget) => void;
  jumpQuestionId?: string | null;
  onClearJump?: () => void;
  jumpPaperId?: number | null;
  onClearJumpPaper?: () => void;
  jumpTab?: 'srs' | null;
  onClearJumpTab?: () => void;
  onQuizFocusChange?: (active: boolean) => void;
}

type BankTab = 'papers' | 'custom' | 'wrong' | 'bookmarks' | 'srs' | 'search';
type QuizMode = 'instant' | 'exam';
type PaperScope = 'all' | 'orig_text' | 'orig_visual' | PaperGroup;
type CustomBucket =
  | 'o_intro'
  | 'o_design_emp'
  | 'o_mech_path'
  | 'o_visual'
  | 'v_text'
  | 'v_visual'
  | 'code'
  | 'refs'
  | 'lectures';

const SHUFFLE_STORAGE_KEY = 'ant-scicomm-shuffle-v1';

const QUESTION_TYPES: QuestionType[] = [
  '挖空选择题',
  '单选题',
  '多选题',
  '推导与计算题',
  '文献分析题',
  '开放测量与补充题',
];

const ORIGINAL_BUCKETS: Array<{ id: CustomBucket; label: string; desc: string }> = [
  { id: 'o_intro', label: '原稿摘要、引言与理论 (O01-O02)', desc: '摘要至 1.3 节双重转译框架' },
  { id: 'o_design_emp', label: '原稿研究设计与 20 项实证 (O03-O04)', desc: '六校抽样、六项编码与 3.1-3.4 节' },
  { id: 'o_mech_path', label: '原稿机制、优化路径与结语 (O05-O06)', desc: '第 4 至 6 章与附录 A 说明' },
  { id: 'o_visual', label: '原稿全部 8 表 2 图素材 (O07-O08)', desc: '表 1-表 7、附表 A1、图 1 与图 2' },
];

const EXTENDED_BUCKETS: Array<{ id: CustomBucket; label: string; desc: string }> = [
  { id: 'v_text', label: '新版改写稿逐句挖空 (V01-V07)', desc: '摘要至附录 A 全文逐句覆盖' },
  { id: 'v_visual', label: '新版图表、证据图与诊断 (V08-V11)', desc: '三线表、高清图、文献证据图与开放诊断' },
  { id: 'code', label: '全部 10 份源码脚本 (C01-C03)', desc: 'R 统计绘图与 Python 复核管线' },
  { id: 'refs', label: '全部 10 篇核心文献 (R01-R10)', desc: '含 Latour、Strona 与 Neal 原典' },
  { id: 'lectures', label: '公开讲义与原典 (L01-L03)', desc: 'Law、Easley、Latora、Newman、Blondel' },
];

const RATING_LABELS: Record<SelfRating, string> = {
  mastered: '已掌握',
  fuzzy: '有点模糊',
  missed: '不会 (加入错题)',
};

function isObjective(q: StudyQuestion): boolean {
  return q.options.length > 0 && q.answerKeys.length > 0;
}

function arraysEqualAsSets(a: string[], b: string[]): boolean {
  if (a.length !== b.length) return false;
  const sa = [...a].sort().join(',');
  const sb = [...b].sort().join(',');
  return sa === sb;
}

function getGradeResult(
  q: StudyQuestion,
  practice: PracticeState,
): 'ungraded' | 'correct' | 'wrong' {
  if (!isObjective(q)) return 'ungraded';
  const sel = practice.selectedOptions[q.id] || [];
  const submitted = Boolean(practice.submittedKeys[q.id]);
  if (sel.length === 0 || !submitted) return 'ungraded';
  return arraysEqualAsSets(sel, q.answerKeys) ? 'correct' : 'wrong';
}

function isWrongQuestion(q: StudyQuestion, practice: PracticeState): boolean {
  if (getGradeResult(q, practice) === 'wrong') return true;
  if (practice.selfRatings[q.id] === 'missed') return true;
  const hist = practice.attemptHistory[q.id];
  if (hist && hist.length > 0) {
    const latest = hist[hist.length - 1];
    if (latest.isCorrect === false || latest.selfRating === 'missed') return true;
  }
  return false;
}

function shuffleArray<T>(arr: T[]): T[] {
  const copy = [...arr];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

function formatCountdown(sec: number): string {
  const s = Math.max(0, Math.floor(sec));
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
}

function formatTime(ts: number): string {
  const d = new Date(ts);
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  const dd = String(d.getDate()).padStart(2, '0');
  const hh = String(d.getHours()).padStart(2, '0');
  const mi = String(d.getMinutes()).padStart(2, '0');
  return `${mm}/${dd} ${hh}:${mi}`;
}

function downloadTextFile(filename: string, content: string, mime = 'text/markdown;charset=utf-8'): void {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function questionMatchesBucket(q: StudyQuestion, bucket: CustomBucket): boolean {
  if (bucket === 'o_intro') return ['O01', 'O02'].includes(q.paperCode);
  if (bucket === 'o_design_emp') return ['O03', 'O04'].includes(q.paperCode);
  if (bucket === 'o_mech_path') return ['O05', 'O06'].includes(q.paperCode);
  if (bucket === 'o_visual') return ['O07', 'O08'].includes(q.paperCode);
  if (bucket === 'v_text') return ['V01', 'V02', 'V03', 'V04', 'V05', 'V06', 'V07'].includes(q.paperCode);
  if (bucket === 'v_visual') return ['V08', 'V09', 'V10', 'V11'].includes(q.paperCode);
  if (bucket === 'code') return q.paperCode.startsWith('C');
  if (bucket === 'refs') return q.paperCode.startsWith('R');
  return q.paperCode.startsWith('L');
}

function AccuracyTrendChart({
  submissions,
  onStartFirstRound,
}: {
  submissions: PaperSubmission[];
  onStartFirstRound: () => void;
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const ordered = [...submissions].reverse().slice(-15);

  if (ordered.length === 0) {
    return (
      <div className="trend-empty">
        <TrendingUp size={22} aria-hidden="true" />
        <strong>还没有交卷记录</strong>
        <p>完成任意一轮刷题并点击右侧答题卡的「结算并记入历次正确率」，即可在这里追踪历次正确率曲线。</p>
        <button type="button" className="btn btn--primary btn--sm" onClick={onStartFirstRound}>
          <Play size={14} aria-hidden="true" />
          <span>进入第一题</span>
        </button>
      </div>
    );
  }

  const W = 720;
  const H = 200;
  const padL = 44;
  const padR = 24;
  const padT = 24;
  const padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;

  const xOf = (idx: number) =>
    ordered.length === 1 ? padL + innerW / 2 : padL + (idx / (ordered.length - 1)) * innerW;
  const yOf = (pct: number) => padT + innerH * (1 - Math.max(0, Math.min(100, pct)) / 100);

  const pts = ordered.map((s, i) => ({ x: xOf(i), y: yOf(s.accuracyPct), sub: s, idx: i + 1 }));
  const linePath = pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ');
  const areaPath =
    pts.length > 1
      ? `${linePath} L ${pts[pts.length - 1].x.toFixed(1)} ${(padT + innerH).toFixed(1)} L ${pts[0].x.toFixed(1)} ${(padT + innerH).toFixed(1)} Z`
      : '';
  const hovered = hoverIdx !== null ? pts[hoverIdx] : null;

  return (
    <div className="accuracy-chart-wrap">
      <svg viewBox={`0 0 ${W} ${H}`} className="accuracy-chart-svg" role="img" aria-label="历次刷题正确率走势图">
        <defs>
          <linearGradient id="accAreaGradAnt" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--color-accent)" stopOpacity="0.22" />
            <stop offset="100%" stopColor="var(--color-accent)" stopOpacity="0.01" />
          </linearGradient>
        </defs>
        {[0, 60, 85, 100].map((v) => {
          const y = yOf(v);
          const stroke =
            v === 85
              ? 'var(--color-success)'
              : v === 60
                ? 'var(--color-warning)'
                : 'var(--color-border)';
          return (
            <g key={v}>
              <line
                x1={padL}
                y1={y}
                x2={W - padR}
                y2={y}
                stroke={stroke}
                strokeWidth={v === 60 || v === 85 ? 1.1 : 0.9}
                strokeDasharray={v === 60 || v === 85 ? '4 4' : undefined}
                opacity={v === 60 || v === 85 ? 0.7 : 0.9}
              />
              <text
                x={padL - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="10.5"
                fill="var(--color-text-3)"
                fontFamily="var(--font-mono)"
              >
                {v}%
              </text>
            </g>
          );
        })}
        <text x={W - padR} y={yOf(85) - 5} textAnchor="end" fontSize="10" fill="var(--color-success)">
          优秀线 85%
        </text>
        <text x={W - padR} y={yOf(60) - 5} textAnchor="end" fontSize="10" fill="var(--color-warning)">
          及格线 60%
        </text>
        {areaPath && <path d={areaPath} fill="url(#accAreaGradAnt)" />}
        {pts.length > 1 && (
          <path
            d={linePath}
            fill="none"
            stroke="var(--color-accent)"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        )}
        {pts.map((p, i) => {
          const isHover = hoverIdx === i;
          return (
            <g
              key={p.sub.id}
              style={{ cursor: 'pointer' }}
              onMouseEnter={() => setHoverIdx(i)}
              onMouseLeave={() => setHoverIdx(null)}
            >
              <circle
                cx={p.x}
                cy={p.y}
                r={isHover ? 7 : 5}
                fill="var(--color-accent)"
                stroke="var(--color-surface)"
                strokeWidth="2.2"
              />
              <text
                x={p.x}
                y={Math.max(14, p.y - 11)}
                textAnchor="middle"
                fontSize="10.5"
                fontWeight="700"
                fill="var(--color-text)"
                fontFamily="var(--font-mono)"
              >
                {p.sub.accuracyPct}%
              </text>
              <text x={p.x} y={H - 12} textAnchor="middle" fontSize="10" fill="var(--color-text-3)">
                第{p.idx}次
              </text>
            </g>
          );
        })}
      </svg>
      {hovered && (
        <div className="chart-tooltip mono">
          <strong>{hovered.sub.paperTitle}</strong>
          <span>
            第 {hovered.sub.round || 1} 轮 · 正确率 {hovered.sub.accuracyPct}% · {formatTime(hovered.sub.ts)}
          </span>
        </div>
      )}
    </div>
  );
}

export function MockExamBank({
  zone,
  dataset,
  practice,
  onChangePractice,
  onZoomEvidence,
  onOpenEvidencePdf,
  onOpenDocument,
  onOpenCodeJump,
  jumpQuestionId,
  onClearJump,
  jumpPaperId,
  onClearJumpPaper,
  jumpTab,
  onClearJumpTab,
  onQuizFocusChange,
}: MockExamBankProps) {
  const zoneBuckets = zone === 'original' ? ORIGINAL_BUCKETS : EXTENDED_BUCKETS;
  const [tab, setTab] = useState<BankTab>('papers');
  const [paperScope, setPaperScope] = useState<PaperScope>('all');
  const [selectedPaperId, setSelectedPaperId] = useState<number>(dataset.papers[0]?.id ?? 1);
  const [mode, setMode] = useState<QuizMode>('instant');
  const [typeFilter, setTypeFilter] = useState<QuestionType | 'ALL'>('ALL');
  const [curIndex, setCurIndex] = useState<number>(0);

  const [shuffleEnabled, setShuffleEnabled] = useState<boolean>(() => {
    try {
      const raw = window.localStorage.getItem(SHUFFLE_STORAGE_KEY);
      return raw === null ? false : raw === '1';
    } catch {
      return false;
    }
  });
  const [sessionSalt] = useState<number>(() => getSessionShuffleSalt());
  const [retryNonceMap, setRetryNonceMap] = useState<Record<string, number>>({});

  const [paperGridOpen, setPaperGridOpen] = useState<boolean>(false);
  const [showDashboard, setShowDashboard] = useState<boolean>(false);
  const [showAnswerMap, setShowAnswerMap] = useState<Record<string, boolean>>({});
  const [historyOpenId, setHistoryOpenId] = useState<string | null>(null);
  const [mobileSheetOpen, setMobileSheetOpen] = useState<boolean>(false);
  const [lastSubmission, setLastSubmission] = useState<PaperSubmission | null>(null);
  const [expandedSubId, setExpandedSubId] = useState<string | null>(null);
  const [browseReturnActive, setBrowseReturnActive] = useState<boolean>(false);
  const [toastMsg, setToastMsg] = useState<string | null>(null);
  const [capturingId, setCapturingId] = useState<string | null>(null);
  const [copiedShotId, setCopiedShotId] = useState<string | null>(null);
  const shotFeedbackTimerRef = useRef<number | null>(null);

  // Exam countdown timer
  const [timerDurationMin, setTimerDurationMin] = useState<number>(30);
  const [timerRemainingSec, setTimerRemainingSec] = useState<number>(30 * 60);
  const [timerRunning, setTimerRunning] = useState<boolean>(false);
  const autoSubmitRef = useRef<() => void>(() => undefined);

  // Custom quiz generator state
  const [customBuckets, setCustomBuckets] = useState<CustomBucket[]>(() =>
    zone === 'original'
      ? ['o_intro', 'o_design_emp', 'o_mech_path', 'o_visual']
      : ['v_text', 'v_visual', 'code', 'refs', 'lectures'],
  );
  const [customOnlyObj, setCustomOnlyObj] = useState<boolean>(false);
  const [customShuffle, setCustomShuffle] = useState<boolean>(true);
  const [customCount, setCustomCount] = useState<number>(20);
  const [customSessionIds, setCustomSessionIds] = useState<string[]>([]);
  const [customSessionId, setCustomSessionId] = useState<number>(1001);
  const [customSessionTitle, setCustomSessionTitle] = useState<string>('自由组卷冲刺 #1');

  // Full-bank browse/search state
  const [searchText, setSearchText] = useState<string>('');
  const [browseType, setBrowseType] = useState<QuestionType | 'ALL'>('ALL');
  const [browseGroup, setBrowseGroup] = useState<PaperScope>('all');
  const [browseOnlyWrong, setBrowseOnlyWrong] = useState<boolean>(false);

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const quizAreaRef = useRef<HTMLDivElement | null>(null);
  const toastTimerRef = useRef<number | null>(null);

  const showToast = useCallback((msg: string) => {
    setToastMsg(msg);
    if (toastTimerRef.current) window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToastMsg(null), 2600);
  }, []);

  const handleCopyQuestionShot = useCallback(
    async (
      q: StudyQuestion,
      options: SnapshotOptionItem[],
      paperLabel?: string,
      positionLabel?: string,
      roundLabel?: string,
      orderLabel?: string,
    ) => {
      if (capturingId) return;
      setCapturingId(q.id);
      try {
        const result = await copyQuestionImageToClipboard({
          question: q,
          options,
          selectedOriginalKeys: practice.selectedOptions[q.id] || [],
          draftText: practice.selfDrafts[q.id] || '',
          paperLabel,
          positionLabel,
          roundLabel,
          orderLabel,
        });
        setCopiedShotId(q.id);
        if (shotFeedbackTimerRef.current) {
          window.clearTimeout(shotFeedbackTimerRef.current);
        }
        shotFeedbackTimerRef.current = window.setTimeout(() => {
          setCopiedShotId((prev) => (prev === q.id ? null : prev));
        }, 2200);
        if (result === 'copied') {
          showToast(`已将 ${q.id} 题目与我的作答截图复制到剪贴板，不含解析，可直接粘贴`);
        } else {
          showToast(`当前环境限制写入图片剪贴板，已自动下载 ${q.id} 题图 PNG`);
        }
      } catch {
        showToast('题图生成失败，请稍后重试');
      } finally {
        setCapturingId((prev) => (prev === q.id ? null : prev));
      }
    },
    [capturingId, practice.selectedOptions, practice.selfDrafts, showToast],
  );

  const handleDownloadQuestionShot = useCallback(
    async (
      q: StudyQuestion,
      options: SnapshotOptionItem[],
      paperLabel?: string,
      positionLabel?: string,
      roundLabel?: string,
      orderLabel?: string,
    ) => {
      if (capturingId) return;
      setCapturingId(q.id);
      try {
        await downloadQuestionImage({
          question: q,
          options,
          selectedOriginalKeys: practice.selectedOptions[q.id] || [],
          draftText: practice.selfDrafts[q.id] || '',
          paperLabel,
          positionLabel,
          roundLabel,
          orderLabel,
        });
        showToast(`已保存 ${q.id} 题目与我的作答 PNG，不含解析`);
      } catch {
        showToast('题图下载失败，请稍后重试');
      } finally {
        setCapturingId((prev) => (prev === q.id ? null : prev));
      }
    },
    [capturingId, practice.selectedOptions, practice.selfDrafts, showToast],
  );

  const qById = useMemo(() => {
    const map = new Map<string, StudyQuestion>();
    dataset.questions.forEach((q) => map.set(q.id, q));
    return map;
  }, [dataset.questions]);

  const docByCode = useMemo(() => {
    const map = new Map<string, OpenableDocument>();
    dataset.documents.forEach((d) => map.set(d.docCode, d));
    return map;
  }, [dataset.documents]);

  const handleJumpBackQuestion = useCallback(
    (q: StudyQuestion, revealed: boolean) => {
      const jb = q.jumpBack;
      if (jb && jb.kind === 'code') {
        onOpenCodeJump({
          filePath: jb.filePath,
          fileTitle: jb.fileTitle,
          language: jb.language,
          url: `./source-files/${jb.filePath}`,
          startLine: jb.startLine,
          endLine: jb.endLine,
          highlightLines: jb.highlightLines,
          whyRelevant: revealed ? q.codeJump?.whyRelevant : '源码原文位置定位（作答后可查看详细考点解析）',
        });
        return;
      }
      if (q.codeJump) {
        onOpenCodeJump({
          filePath: q.codeJump.filePath,
          fileTitle: q.codeJump.fileTitle,
          language: q.codeJump.language,
          url: `./source-files/${q.codeJump.filePath}`,
          startLine: q.codeJump.startLine,
          endLine: q.codeJump.endLine,
          highlightLines: q.codeJump.highlightLines,
          whyRelevant: revealed ? q.codeJump.whyRelevant : '源码原文位置定位（作答后可查看详细考点解析）',
        });
        return;
      }
      const targetCode = jb?.kind === 'pdf' ? jb.docCode : q.evidence[0]?.docCode;
      const targetPage = jb?.kind === 'pdf' ? jb.page : q.evidence[0]?.page || 1;
      if (revealed && q.evidence[0] && q.evidence[0].docCode === targetCode) {
        onOpenEvidencePdf(q.evidence[0]);
        return;
      }
      if (targetCode) {
        const doc = docByCode.get(targetCode);
        if (doc) {
          onOpenDocument(doc, targetPage);
        }
      }
    },
    [docByCode, onOpenCodeJump, onOpenDocument, onOpenEvidencePdf],
  );

  const handleZoomStimulus = useCallback(
    (simg: StemImageItem, q: StudyQuestion) => {
      const docCode = simg.docCode || 'M_LATEX';
      const doc = docByCode.get(docCode);
      const fakeEvidence: EvidenceItem = {
        sourceKind: doc?.group || 'manuscript',
        docCode,
        docTitle: doc?.title || '新版期刊排版稿',
        page: simg.page || 1,
        totalPages: doc?.totalPages || 10,
        section: `${q.id} 题干图表素材`,
        quote: simg.caption,
        whyRelevant: `点击右上角按钮可直接在站内打开新版期刊稿第 ${simg.page || 1} 页对照正文。`,
        imageUrl: simg.imageUrl,
        imageWidth: simg.width || 1200,
        imageHeight: simg.height || 800,
        pdfUrl: doc?.pdfUrl || './docs/main/manuscript_latex.pdf',
      };
      onZoomEvidence(fakeEvidence);
    },
    [docByCode, onZoomEvidence],
  );

  const paperMatchesScope = useCallback((p: StudyPaper, sc: PaperScope) => {
    if (sc === 'all') return true;
    if (sc === 'orig_text') return p.track === '原稿正文逐句';
    if (sc === 'orig_visual') return p.track === '原稿图表专题';
    return p.group === sc;
  }, []);

  const visiblePapers = useMemo(() => {
    if (paperScope === 'all') return dataset.papers;
    return dataset.papers.filter((p) => paperMatchesScope(p, paperScope));
  }, [dataset.papers, paperScope, paperMatchesScope]);

  const activePaper: StudyPaper = useMemo(() => {
    return (
      visiblePapers.find((p) => p.id === selectedPaperId) ||
      dataset.papers.find((p) => p.id === selectedPaperId) ||
      visiblePapers[0] ||
      dataset.papers[0]
    );
  }, [visiblePapers, dataset.papers, selectedPaperId]);

  const paperNav = useMemo(() => {
    const idx = visiblePapers.findIndex((p) => p.id === activePaper?.id);
    return {
      prev: idx > 0 ? visiblePapers[idx - 1] : null,
      next: idx >= 0 && idx < visiblePapers.length - 1 ? visiblePapers[idx + 1] : null,
    };
  }, [visiblePapers, activePaper]);

  const wrongQuestions = useMemo(
    () => dataset.questions.filter((q) => isWrongQuestion(q, practice)),
    [dataset.questions, practice],
  );

  const bookmarkedQuestions = useMemo(
    () => dataset.questions.filter((q) => Boolean(practice.bookmarkedKeys[q.id])),
    [dataset.questions, practice.bookmarkedKeys],
  );

  const srsDueQuestions = useMemo(() => {
    const now = Date.now();
    return dataset.questions.filter((q) => {
      const due = practice.srsNextDue[q.id];
      return typeof due === 'number' && due <= now;
    });
  }, [dataset.questions, practice.srsNextDue]);

  // Handle jump from ProofMap / Ctrl+K
  useEffect(() => {
    if (!jumpQuestionId) return;
    const q = qById.get(jumpQuestionId);
    if (q) {
      setTab('papers');
      setPaperScope('all');
      setSelectedPaperId(q.paperId);
      setTypeFilter('ALL');
      setBrowseReturnActive(false);
      setLastSubmission(null);
      const targetPaper = dataset.papers.find((p) => p.id === q.paperId);
      const qIdx = targetPaper ? targetPaper.questionIds.indexOf(q.id) : 0;
      setCurIndex(Math.max(0, qIdx));
      window.setTimeout(() => {
        quizAreaRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 60);
    }
    onClearJump?.();
  }, [jumpQuestionId, qById, dataset.papers, onClearJump]);

  // Handle jump from LibraryView
  useEffect(() => {
    if (!jumpPaperId) return;
    const target = dataset.papers.find((p) => p.id === jumpPaperId);
    if (target) {
      setTab('papers');
      setPaperScope('all');
      setSelectedPaperId(target.id);
      setTypeFilter('ALL');
      setCurIndex(0);
      setLastSubmission(null);
      setBrowseReturnActive(false);
      window.setTimeout(() => {
        quizAreaRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 60);
    }
    onClearJumpPaper?.();
  }, [jumpPaperId, dataset.papers, onClearJumpPaper]);

  // Active unfiltered deck info
  const rawDeck = useMemo<{
    deckKey: string;
    paperId: number;
    paperCode: string;
    title: string;
    questions: StudyQuestion[];
  }>(() => {
    if (tab === 'papers') {
      const qs = activePaper.questionIds
        .map((id) => qById.get(id))
        .filter((x): x is StudyQuestion => Boolean(x));
      return {
        deckKey: `paper-${activePaper.id}`,
        paperId: activePaper.id,
        paperCode: activePaper.code,
        title: `${activePaper.code} ${activePaper.title}`,
        questions: qs,
      };
    }
    if (tab === 'custom') {
      const qs = customSessionIds
        .map((id) => qById.get(id))
        .filter((x): x is StudyQuestion => Boolean(x));
      return {
        deckKey: `custom-${customSessionId}`,
        paperId: customSessionId,
        paperCode: 'CUSTOM',
        title: customSessionTitle,
        questions: qs,
      };
    }
    if (tab === 'wrong') {
      return {
        deckKey: 'wrong-book',
        paperId: -900,
        paperCode: 'WRONG',
        title: `错题本重做 (${wrongQuestions.length} 题)`,
        questions: wrongQuestions,
      };
    }
    if (tab === 'bookmarks') {
      return {
        deckKey: 'bookmarks',
        paperId: -901,
        paperCode: 'STAR',
        title: `收藏夹精练 (${bookmarkedQuestions.length} 题)`,
        questions: bookmarkedQuestions,
      };
    }
    if (tab === 'srs') {
      return {
        deckKey: 'srs-due',
        paperId: -902,
        paperCode: 'SRS',
        title: `间隔复习队列 (${srsDueQuestions.length} 题)`,
        questions: srsDueQuestions,
      };
    }
    return {
      deckKey: 'search',
      paperId: 0,
      paperCode: 'SEARCH',
      title: '全库检索',
      questions: [],
    };
  }, [
    tab,
    activePaper,
    qById,
    customSessionIds,
    customSessionId,
    customSessionTitle,
    wrongQuestions,
    bookmarkedQuestions,
    srsDueQuestions,
  ]);

  const typeCounts = useMemo(() => {
    const map: Record<string, number> = { ALL: rawDeck.questions.length };
    for (const t of QUESTION_TYPES) map[t] = 0;
    for (const q of rawDeck.questions) {
      map[q.type] = (map[q.type] || 0) + 1;
    }
    return map;
  }, [rawDeck.questions]);

  const activeQuestions = useMemo(() => {
    if (typeFilter === 'ALL') return rawDeck.questions;
    return rawDeck.questions.filter((q) => q.type === typeFilter);
  }, [rawDeck.questions, typeFilter]);

  const safeIndex = Math.max(0, Math.min(Math.max(0, activeQuestions.length - 1), curIndex));
  const currentQ: StudyQuestion | null = activeQuestions[safeIndex] ?? null;
  const currentRound = practice.paperRounds?.[rawDeck.deckKey] ?? 1;

  // Save resume pointer on paper tab
  useEffect(() => {
    if (tab === 'papers' && activePaper && activeQuestions.length > 0) {
      const prev = practice.lastResume;
      if (
        prev?.paperId === activePaper.id &&
        prev?.questionIdx === safeIndex
      ) {
        return;
      }
      onChangePractice((p) => ({
        ...p,
        lastResume: {
          paperId: activePaper.id,
          paperCode: activePaper.code,
          paperTitle: activePaper.title,
          questionIdx: safeIndex,
          ts: Date.now(),
        },
      }));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab, activePaper?.id, safeIndex]);

  // Handle jump from topbar SRS pill
  useEffect(() => {
    if (!jumpTab) return;
    setTab(jumpTab);
    setCurIndex(0);
    setLastSubmission(null);
    onClearJumpTab?.();
  }, [jumpTab, onClearJumpTab]);

  // Report phone quiz focus mode so mobile bottom nav yields space to sticky quiz bar
  useEffect(() => {
    onQuizFocusChange?.(tab !== 'search' && activeQuestions.length > 0);
    return () => onQuizFocusChange?.(false);
  }, [tab, activeQuestions.length, onQuizFocusChange]);

  // Reset collapsed attempt history when switching question
  useEffect(() => {
    setHistoryOpenId(null);
  }, [currentQ?.id]);

  // Shuffled options for current question
  const currentShuffled = useMemo(() => {
    if (!currentQ || currentQ.options.length === 0) return null;
    const retryNonce = retryNonceMap[currentQ.id] ?? 0;
    return buildShuffledOptions(
      currentQ.options,
      `${rawDeck.deckKey}:${currentQ.id}`,
      currentRound,
      retryNonce,
      sessionSalt,
      shuffleEnabled,
    );
  }, [currentQ, rawDeck.deckKey, currentRound, retryNonceMap, sessionSalt, shuffleEnabled]);

  // Live stats across entire bank + active deck
  const stats = useMemo(() => {
    const total = dataset.questions.length;
    const objTotalAll = dataset.questions.filter(isObjective).length;
    let attemptedUnique = 0;
    for (const q of dataset.questions) {
      const touched =
        Boolean(practice.doneKeys[q.id]) ||
        Boolean(practice.submittedKeys[q.id]) ||
        Boolean(practice.selfRatings[q.id]) ||
        (practice.selfDrafts[q.id]?.trim().length ?? 0) > 0;
      if (touched) attemptedUnique++;
    }

    const subs = practice.paperSubmissions || [];
    const totalRounds = subs.length;
    const latestAcc = totalRounds > 0 ? subs[0].accuracyPct : null;
    const avgAcc =
      totalRounds > 0
        ? Math.round(subs.reduce((s, item) => s + item.accuracyPct, 0) / totalRounds)
        : null;
    const bestAcc = totalRounds > 0 ? Math.max(...subs.map((s) => s.accuracyPct)) : null;

    // Active deck breakdown
    let deckObjTotal = 0;
    let deckObjDone = 0;
    let deckObjCorrect = 0;
    let deckObjWrong = 0;
    let deckObjPending = 0;
    let deckSubjTotal = 0;
    let deckSubjDone = 0;
    let deckSubjMastered = 0;
    let deckSubjFuzzy = 0;
    let deckSubjMissed = 0;
    let deckSubjUnrated = 0;

    for (const q of activeQuestions) {
      if (isObjective(q)) {
        deckObjTotal++;
        const g = getGradeResult(q, practice);
        const picked = (practice.selectedOptions[q.id]?.length ?? 0) > 0;
        if (g === 'correct') {
          deckObjDone++;
          deckObjCorrect++;
        } else if (g === 'wrong') {
          deckObjDone++;
          deckObjWrong++;
        } else if (picked) {
          deckObjPending++;
        }
      } else {
        deckSubjTotal++;
        const r = practice.selfRatings[q.id];
        const hasDraft = (practice.selfDrafts[q.id]?.trim().length ?? 0) > 0;
        const done =
          Boolean(r) ||
          Boolean(practice.doneKeys[q.id]) ||
          hasDraft ||
          Boolean(showAnswerMap[q.id]);
        if (done) deckSubjDone++;
        if (r === 'mastered') deckSubjMastered++;
        else if (r === 'fuzzy') deckSubjFuzzy++;
        else if (r === 'missed') deckSubjMissed++;
        else if (done) deckSubjUnrated++;
      }
    }

    const deckGradedCorrect = deckObjCorrect + deckSubjMastered;
    const deckGradedWrong = deckObjWrong + deckSubjMissed;
    const deckGradedFuzzy = deckSubjFuzzy;
    const deckGradedTotal = deckGradedCorrect + deckGradedWrong + deckGradedFuzzy;
    const deckLiveAccPct =
      deckGradedTotal > 0 ? Math.round((deckGradedCorrect / deckGradedTotal) * 100) : null;
    const deckTotalDone = deckObjDone + deckObjPending + deckSubjDone;

    return {
      total,
      objTotalAll,
      openTotalAll: total - objTotalAll,
      attemptedUnique,
      totalRounds,
      latestAcc,
      avgAcc,
      bestAcc,
      deckObjTotal,
      deckObjDone,
      deckObjCorrect,
      deckObjWrong,
      deckObjPending,
      deckSubjTotal,
      deckSubjDone,
      deckSubjMastered,
      deckSubjFuzzy,
      deckSubjMissed,
      deckSubjUnrated,
      deckGradedCorrect,
      deckGradedWrong,
      deckGradedFuzzy,
      deckLiveAccPct,
      deckTotalDone,
    };
  }, [dataset.questions, practice, activeQuestions, showAnswerMap]);

  // Weak-spot stats by type & bucket
  const weakSpotStats = useMemo(() => {
    type BucketRow = {
      key: string;
      label: string;
      total: number;
      attempted: number;
      correct: number;
      wrong: number;
      accPct: number | null;
      questionIds: string[];
      wrongIds: string[];
    };

    const byTypeMap = new Map<string, BucketRow>();
    const byBucketMap = new Map<string, BucketRow>();

    const ensure = (map: Map<string, BucketRow>, key: string, label: string): BucketRow => {
      let row = map.get(key);
      if (!row) {
        row = { key, label, total: 0, attempted: 0, correct: 0, wrong: 0, accPct: null, questionIds: [], wrongIds: [] };
        map.set(key, row);
      }
      return row;
    };

    for (const q of dataset.questions) {
      const tb = ensure(byTypeMap, q.type, q.type);
      const bMeta = zoneBuckets.find((b) => questionMatchesBucket(q, b.id)) ?? zoneBuckets[0];
      const mb = ensure(byBucketMap, bMeta.id, bMeta.label);

      const g = getGradeResult(q, practice);
      const r = practice.selfRatings[q.id];
      const ok = g === 'correct' || r === 'mastered';
      const err = g === 'wrong' || r === 'missed' || r === 'fuzzy';

      for (const row of [tb, mb]) {
        row.total++;
        row.questionIds.push(q.id);
        if (ok) {
          row.attempted++;
          row.correct++;
        } else if (err) {
          row.attempted++;
          row.wrong++;
          row.wrongIds.push(q.id);
        }
      }
    }

    const sortRows = (map: Map<string, BucketRow>) =>
      Array.from(map.values())
        .map((r) => ({ ...r, accPct: r.attempted > 0 ? Math.round((r.correct / r.attempted) * 100) : null }))
        .sort((a, b) => {
          if (a.accPct !== null && b.accPct !== null) return a.accPct - b.accPct;
          if (a.accPct !== null) return -1;
          if (b.accPct !== null) return 1;
          return b.total - a.total;
        });

    return {
      byType: sortRows(byTypeMap),
      byBucket: sortRows(byBucketMap),
    };
  }, [dataset.questions, practice, zoneBuckets]);

  const deckWrongQuestions = useMemo(
    () =>
      activeQuestions.filter(
        (q) => getGradeResult(q, practice) === 'wrong' || practice.selfRatings[q.id] === 'missed',
      ),
    [activeQuestions, practice],
  );

  // Handlers
  const handleToggleShuffle = (next: boolean) => {
    setShuffleEnabled(next);
    try {
      window.localStorage.setItem(SHUFFLE_STORAGE_KEY, next ? '1' : '0');
    } catch {
      // ignore storage errors
    }
    showToast(next ? '已开启选项自动乱序，每轮重新排布选项顺序' : '已关闭乱序，恢复原题选项顺序');
  };

  const handlePickOption = useCallback(
    (q: StudyQuestion, originalKey: string) => {
      const alreadySubmitted = Boolean(practice.submittedKeys[q.id]);
      if (alreadySubmitted) return;
      const isMulti = q.type === '多选题' || q.answerKeys.length > 1;

      onChangePractice((prev) => {
        const prevSel = prev.selectedOptions[q.id] || [];
        const nextSel = isMulti
          ? prevSel.includes(originalKey)
            ? prevSel.filter((k) => k !== originalKey)
            : [...prevSel, originalKey].sort()
          : [originalKey];

        const nextState: PracticeState = {
          ...prev,
          selectedOptions: { ...prev.selectedOptions, [q.id]: nextSel },
        };

        if (mode === 'instant' && !isMulti) {
          const correct = arraysEqualAsSets(nextSel, q.answerKeys);
          const srs = computeNextSrsDue(correct ? 'correct' : 'wrong', prev.srsStreak[q.id] || 0);
          nextState.submittedKeys = { ...prev.submittedKeys, [q.id]: true };
          nextState.doneKeys = { ...prev.doneKeys, [q.id]: true };
          nextState.srsNextDue = { ...prev.srsNextDue, [q.id]: srs.nextDue };
          nextState.srsStreak = { ...prev.srsStreak, [q.id]: srs.nextStreak };
          nextState.attemptHistory = {
            ...prev.attemptHistory,
            [q.id]: [
              ...(prev.attemptHistory[q.id] || []),
              { ts: Date.now(), mode: 'instant', round: currentRound, selected: nextSel, isCorrect: correct },
            ],
          };
        }
        return nextState;
      });
    },
    [practice.submittedKeys, mode, currentRound, onChangePractice],
  );

  const handleSubmitMulti = useCallback(
    (q: StudyQuestion) => {
      const picked = practice.selectedOptions[q.id] || [];
      if (picked.length === 0 || practice.submittedKeys[q.id]) return;
      const correct = arraysEqualAsSets(picked, q.answerKeys);
      onChangePractice((prev) => {
        const srs = computeNextSrsDue(correct ? 'correct' : 'wrong', prev.srsStreak[q.id] || 0);
        return {
          ...prev,
          submittedKeys: { ...prev.submittedKeys, [q.id]: true },
          doneKeys: { ...prev.doneKeys, [q.id]: true },
          srsNextDue: { ...prev.srsNextDue, [q.id]: srs.nextDue },
          srsStreak: { ...prev.srsStreak, [q.id]: srs.nextStreak },
          attemptHistory: {
            ...prev.attemptHistory,
            [q.id]: [
              ...(prev.attemptHistory[q.id] || []),
              { ts: Date.now(), mode, round: currentRound, selected: picked, isCorrect: correct },
            ],
          },
        };
      });
    },
    [practice.selectedOptions, practice.submittedKeys, mode, currentRound, onChangePractice],
  );

  const handleRateSubjective = useCallback(
    (q: StudyQuestion, rating: SelfRating) => {
      onChangePractice((prev) => {
        const srs = computeNextSrsDue(
          rating === 'mastered' ? 'correct' : rating === 'fuzzy' ? 'fuzzy' : 'wrong',
          prev.srsStreak[q.id] || 0,
        );
        return {
          ...prev,
          doneKeys: { ...prev.doneKeys, [q.id]: true },
          submittedKeys: { ...prev.submittedKeys, [q.id]: true },
          selfRatings: { ...prev.selfRatings, [q.id]: rating },
          srsNextDue: { ...prev.srsNextDue, [q.id]: srs.nextDue },
          srsStreak: { ...prev.srsStreak, [q.id]: srs.nextStreak },
          attemptHistory: {
            ...prev.attemptHistory,
            [q.id]: [
              ...(prev.attemptHistory[q.id] || []),
              { ts: Date.now(), mode, round: currentRound, selfRating: rating },
            ],
          },
        };
      });
      setShowAnswerMap((m) => ({ ...m, [q.id]: true }));
    },
    [mode, currentRound, onChangePractice],
  );

  const handleResetQuestion = useCallback(
    (q: StudyQuestion) => {
      onChangePractice((prev) => {
        const nextSel = { ...prev.selectedOptions };
        const nextSub = { ...prev.submittedKeys };
        const nextDone = { ...prev.doneKeys };
        const nextRating = { ...prev.selfRatings };
        delete nextSel[q.id];
        delete nextSub[q.id];
        delete nextDone[q.id];
        delete nextRating[q.id];
        return {
          ...prev,
          selectedOptions: nextSel,
          submittedKeys: nextSub,
          doneKeys: nextDone,
          selfRatings: nextRating,
        };
      });
      setShowAnswerMap((m) => ({ ...m, [q.id]: false }));
      setRetryNonceMap((m) => ({ ...m, [q.id]: (m[q.id] ?? 0) + 1 }));
      showToast('已重置当前题目状态，可直接重新作答');
    },
    [onChangePractice, showToast],
  );

  const handleSubmitDeckNow = useCallback(() => {
    if (activeQuestions.length === 0) return;
    const elapsedSec =
      mode === 'exam' && timerDurationMin * 60 > timerRemainingSec
        ? timerDurationMin * 60 - timerRemainingSec
        : undefined;
    setTimerRunning(false);

    let objTotal = 0;
    let objCorrect = 0;
    let openRated = 0;
    let openMastered = 0;
    const wrongIds: string[] = [];

    const nextSubmitted = { ...practice.submittedKeys };
    const nextDone = { ...practice.doneKeys };
    const nextDue = { ...practice.srsNextDue };
    const nextStreak = { ...practice.srsStreak };
    const nextHist = { ...practice.attemptHistory };
    const revealAll: Record<string, boolean> = { ...showAnswerMap };

    for (const q of activeQuestions) {
      revealAll[q.id] = true;
      if (isObjective(q)) {
        objTotal++;
        const picked = practice.selectedOptions[q.id] || [];
        const ok = arraysEqualAsSets(picked, q.answerKeys);
        if (ok) objCorrect++;
        else wrongIds.push(q.id);
        if (!nextSubmitted[q.id] && picked.length > 0) {
          nextSubmitted[q.id] = true;
          nextDone[q.id] = true;
          const srs = computeNextSrsDue(ok ? 'correct' : 'wrong', nextStreak[q.id] || 0);
          nextDue[q.id] = srs.nextDue;
          nextStreak[q.id] = srs.nextStreak;
          nextHist[q.id] = [
            ...(nextHist[q.id] || []),
            { ts: Date.now(), mode, round: currentRound, selected: picked, isCorrect: ok },
          ];
        }
      } else {
        const rating = practice.selfRatings[q.id];
        if (rating) {
          openRated++;
          if (rating === 'mastered') openMastered++;
          if (rating === 'missed') wrongIds.push(q.id);
        }
      }
    }

    const denom = objTotal + openRated;
    const numer = objCorrect + openMastered;
    const accuracyPct = denom > 0 ? Math.round((numer / denom) * 100) : 0;

    const submission: PaperSubmission = {
      id: `${rawDeck.deckKey}-r${currentRound}-${Date.now()}`,
      paperId: rawDeck.paperId,
      paperCode: rawDeck.paperCode,
      paperTitle: rawDeck.title,
      round: currentRound,
      ts: Date.now(),
      totalQuestions: activeQuestions.length,
      objectiveCorrect: objCorrect,
      objectiveTotal: objTotal,
      openMastered,
      openRated,
      accuracyPct,
      elapsedSec,
      wrongQuestionIds: wrongIds,
    };

    onChangePractice((prev) => ({
      ...prev,
      submittedKeys: nextSubmitted,
      doneKeys: nextDone,
      srsNextDue: nextDue,
      srsStreak: nextStreak,
      attemptHistory: nextHist,
      paperSubmissions: [submission, ...(prev.paperSubmissions || [])].slice(0, 40),
    }));
    setShowAnswerMap(revealAll);
    setLastSubmission(submission);
    showToast(`已结算第 ${currentRound} 轮，正确率 ${accuracyPct}%`);
  }, [
    activeQuestions,
    mode,
    timerDurationMin,
    timerRemainingSec,
    practice,
    showAnswerMap,
    rawDeck,
    currentRound,
    onChangePractice,
    showToast,
  ]);

  autoSubmitRef.current = handleSubmitDeckNow;

  const handleStartNewRound = useCallback(() => {
    if (activeQuestions.length === 0) return;
    const nextRound = currentRound + 1;
    onChangePractice((prev) => {
      const nextSel = { ...prev.selectedOptions };
      const nextSub = { ...prev.submittedKeys };
      const nextDone = { ...prev.doneKeys };
      const nextRating = { ...prev.selfRatings };
      for (const q of activeQuestions) {
        delete nextSel[q.id];
        delete nextSub[q.id];
        delete nextDone[q.id];
        delete nextRating[q.id];
      }
      return {
        ...prev,
        selectedOptions: nextSel,
        submittedKeys: nextSub,
        doneKeys: nextDone,
        selfRatings: nextRating,
        paperRounds: { ...(prev.paperRounds || {}), [rawDeck.deckKey]: nextRound },
      };
    });
    setShowAnswerMap({});
    setLastSubmission(null);
    setCurIndex(0);
    setTimerRunning(false);
    setTimerRemainingSec(timerDurationMin * 60);
    showToast(`已开启第 ${nextRound} 轮重刷`);
  }, [activeQuestions, currentRound, rawDeck.deckKey, timerDurationMin, onChangePractice, showToast]);

  const handleLaunchDrill = useCallback(
    (
      ids: string[],
      title: string,
      fromBrowse = false,
      opts?: { resetForRedo?: boolean; shuffleOrder?: boolean },
    ) => {
      if (ids.length === 0) {
        showToast('目标集合暂无题目');
        return;
      }
      const orderedIds = opts?.shuffleOrder ? shuffleArray(ids) : [...ids];
      if (opts?.resetForRedo) {
        onChangePractice((prev) => {
          const nextSel = { ...prev.selectedOptions };
          const nextSub = { ...prev.submittedKeys };
          const nextDone = { ...prev.doneKeys };
          const nextRating = { ...prev.selfRatings };
          for (const id of orderedIds) {
            delete nextSel[id];
            delete nextSub[id];
            delete nextDone[id];
            delete nextRating[id];
          }
          return {
            ...prev,
            selectedOptions: nextSel,
            submittedKeys: nextSub,
            doneKeys: nextDone,
            selfRatings: nextRating,
          };
        });
        setRetryNonceMap((prev) => {
          const next = { ...prev };
          for (const id of orderedIds) {
            next[id] = (next[id] ?? 0) + 1;
          }
          return next;
        });
      }
      const nextSid = customSessionId + 1;
      setCustomSessionId(nextSid);
      setCustomSessionIds(orderedIds);
      setCustomSessionTitle(title);
      setTypeFilter('ALL');
      setBrowseReturnActive(fromBrowse);
      setTab('custom');
      setCurIndex(0);
      setLastSubmission(null);
      setShowAnswerMap({});
      if (opts?.resetForRedo) {
        showToast(`已清空 ${orderedIds.length} 道错题的旧作答，开始错题重做`);
      }
      window.setTimeout(() => {
        quizAreaRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 60);
    },
    [customSessionId, onChangePractice, showToast],
  );

  const handleStartWrongRedo = useCallback(
    (shuffleOrder = false) => {
      if (wrongQuestions.length === 0) {
        showToast('错题本当前为空，暂无需要重做的错题');
        return;
      }
      handleLaunchDrill(
        wrongQuestions.map((q) => q.id),
        `${shuffleOrder ? '乱序' : ''}错题重做 (${wrongQuestions.length} 题)`,
        false,
        { resetForRedo: true, shuffleOrder },
      );
    },
    [wrongQuestions, handleLaunchDrill, showToast],
  );

  const handleGenerateCustomQuiz = () => {
    let pool = dataset.questions.filter((q) =>
      customBuckets.some((b) => questionMatchesBucket(q, b)),
    );
    if (customOnlyObj) {
      pool = pool.filter(isObjective);
    }
    if (pool.length === 0) {
      showToast('当前勾选条件下没有符合题型，请调整筛选');
      return;
    }
    const ordered = customShuffle ? shuffleArray(pool) : pool;
    const picked = customCount === 0 ? ordered : ordered.slice(0, customCount);
    handleLaunchDrill(
      picked.map((q) => q.id),
      `自由组卷冲刺 (${picked.length} 题)`,
      false,
    );
    showToast(`已生成自由组卷，共 ${picked.length} 题`);
  };

  const handleCopyTutorPrompt = async (q: StudyQuestion) => {
    const evLines = q.evidence
      .map((e) => `- [${e.docCode} 第 ${e.page} 页 ${e.section}] ${e.quote}`)
      .join('\n');
    const optLines = q.options.map((o) => `${o.key}. ${o.text}`).join('\n');
    const prompt = [
      `请围绕以下研究题目进行深层讲解与延伸追问：`,
      `【题号与卷别】${q.id} (${q.paperCode} · ${q.type} · ${q.moduleTag})`,
      `【标题】${q.title}`,
      `【题干】\n${q.stemMarkdown}`,
      optLines ? `【选项】\n${optLines}` : '',
      `【参考解析】\n${q.answerMarkdown}`,
      `【原文溯源】\n${evLines}`,
    ]
      .filter(Boolean)
      .join('\n\n');
    try {
      await navigator.clipboard.writeText(prompt);
      showToast('已复制精讲提问词至剪贴板');
    } catch {
      showToast('复制失败，请检查浏览器剪贴板权限');
    }
  };

  const handleExportWrongBook = () => {
    if (wrongQuestions.length === 0) {
      showToast('错题本当前为空，暂无可导出题目');
      return;
    }
    const lines = [
      `# 粤港澳大湾区高校科技传播行动者网络研究 · 错题本导出`,
      ``,
      `导出时间：${new Date().toLocaleString()}，共 ${wrongQuestions.length} 题`,
      ``,
      ...wrongQuestions.flatMap((q, idx) => [
        `## ${idx + 1}. [${q.id}] ${q.title} (${q.type})`,
        ``,
        q.stemMarkdown,
        ``,
        ...q.options.map((o) => `- **${o.key}.** ${o.text}`),
        ``,
        `### 参考解答`,
        ``,
        q.answerMarkdown,
        ``,
        `### 原文依据`,
        ...q.evidence.map((e) => `- ${e.docCode} 第 ${e.page} 页：${e.quote}`),
        ``,
      ]),
    ].join('\n');
    downloadTextFile(
      `ant-scicomm-wrong-book-${new Date().toISOString().slice(0, 10)}.md`,
      lines,
    );
    showToast(`已导出错题本 Markdown，共 ${wrongQuestions.length} 题`);
  };

  const handleExportBackup = () => {
    downloadTextFile(
      `ant-scicomm-practice-${new Date().toISOString().slice(0, 10)}.json`,
      JSON.stringify(practice, null, 2),
      'application/json;charset=utf-8',
    );
    showToast('已导出本地刷题进度 JSON');
  };

  const handleImportBackup = (file: File) => {
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = JSON.parse(String(reader.result)) as Partial<PracticeState>;
        onChangePractice(() => ({
          ...createEmptyPracticeState(),
          ...parsed,
        }));
        showToast('已成功恢复刷题进度');
      } catch {
        showToast('导入失败：JSON 文件格式无效');
      }
    };
    reader.readAsText(file, 'utf-8');
  };

  // Countdown effect
  useEffect(() => {
    if (mode !== 'exam' || !timerRunning) return;
    const id = window.setInterval(() => {
      setTimerRemainingSec((prev) => {
        if (prev <= 1) {
          window.clearInterval(id);
          setTimerRunning(false);
          autoSubmitRef.current();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(id);
  }, [mode, timerRunning]);

  // Keyboard shortcuts: Left / Right to switch questions, A-D / 1-4 to select option
  useEffect(() => {
    if (tab === 'search' || !currentQ) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const target = e.target as HTMLElement | null;
      if (
        target &&
        (target.tagName === 'INPUT' ||
          target.tagName === 'TEXTAREA' ||
          target.tagName === 'SELECT' ||
          target.isContentEditable)
      ) {
        return;
      }
      if (document.querySelector('[role="dialog"][aria-modal="true"]')) return;

      if (e.key === 'ArrowLeft') {
        e.preventDefault();
        setCurIndex((i) => Math.max(0, i - 1));
        return;
      }
      if (e.key === 'ArrowRight') {
        e.preventDefault();
        setCurIndex((i) => Math.min(activeQuestions.length - 1, i + 1));
        return;
      }

      if (currentQ.options.length > 0 && currentShuffled && !practice.submittedKeys[currentQ.id]) {
        const upper = e.key.toUpperCase();
        const numMap: Record<string, number> = { '1': 0, '2': 1, '3': 2, '4': 3 };
        let origKey: string | null = null;
        if (upper in currentShuffled.displayToOrig) {
          origKey = currentShuffled.displayToOrig[upper];
        } else if (e.key in numMap) {
          const entry = currentShuffled.entries[numMap[e.key]];
          if (entry) origKey = entry.originalKey;
        }
        if (origKey) {
          e.preventDefault();
          handlePickOption(currentQ, origKey);
        }
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [tab, currentQ, currentShuffled, activeQuestions.length, practice.submittedKeys, handlePickOption]);

  // Browse search pool
  const browseResults = useMemo(() => {
    const kw = searchText.trim().toLowerCase();
    return dataset.questions.filter((q) => {
      if (browseType !== 'ALL' && q.type !== browseType) return false;
      if (browseGroup !== 'all') {
        const p = dataset.papers.find((x) => x.id === q.paperId);
        if (!p || !paperMatchesScope(p, browseGroup)) return false;
      }
      if (browseOnlyWrong && !isWrongQuestion(q, practice)) return false;
      if (!kw) return true;
      return (
        q.id.toLowerCase().includes(kw) ||
        q.title.toLowerCase().includes(kw) ||
        q.moduleTag.toLowerCase().includes(kw) ||
        q.sectionTag.toLowerCase().includes(kw) ||
        (q.sentenceId && q.sentenceId.toLowerCase().includes(kw)) ||
        (q.codeJump && q.codeJump.filePath.toLowerCase().includes(kw)) ||
        q.stemMarkdown.toLowerCase().includes(kw) ||
        q.answerMarkdown.toLowerCase().includes(kw) ||
        q.evidence.some(
          (ev) =>
            ev.docTitle.toLowerCase().includes(kw) ||
            ev.docCode.toLowerCase().includes(kw) ||
            ev.quote.toLowerCase().includes(kw),
        )
      );
    });
  }, [dataset.questions, dataset.papers, searchText, browseType, browseGroup, browseOnlyWrong, practice]);

  // Render Answer Sheet (used both in desktop sticky right rail and mobile bottom modal)
  const renderAnswerSheet = (onSelectCell?: () => void) => {
    const totalPct =
      activeQuestions.length > 0
        ? Math.round((stats.deckTotalDone / activeQuestions.length) * 100)
        : 0;

    return (
      <div className="sheet-card">
        <div className="sheet-card__head">
          <div>
            <strong>答题卡</strong>
            <span className="sheet-card__sub mono">
              {activeQuestions.length} 题 · 第 {currentRound} 轮
            </span>
          </div>
          {activeQuestions.length > 0 && (
            <span className="meta-chip mono">
              已做 {stats.deckTotalDone}/{activeQuestions.length}
            </span>
          )}
        </div>

        {/* Live Accuracy Strip */}
        {activeQuestions.length > 0 && (
          <div className="sheet-live-acc mono" aria-label="当前套卷实时正确率">
            <span className="sheet-live-acc__ok">对 {stats.deckGradedCorrect}</span>
            <span className="sheet-live-acc__err">错 {stats.deckGradedWrong}</span>
            {stats.deckGradedFuzzy > 0 && (
              <span className="sheet-live-acc__fuzzy">模糊 {stats.deckGradedFuzzy}</span>
            )}
            <strong
              className={
                stats.deckLiveAccPct === null
                  ? 'sheet-live-acc__pct'
                  : stats.deckLiveAccPct >= 80
                    ? 'sheet-live-acc__pct sheet-live-acc__pct--good'
                    : stats.deckLiveAccPct >= 60
                      ? 'sheet-live-acc__pct sheet-live-acc__pct--mid'
                      : 'sheet-live-acc__pct sheet-live-acc__pct--bad'
              }
            >
              实时 {stats.deckLiveAccPct !== null ? `${stats.deckLiveAccPct}%` : '-'}
            </strong>
          </div>
        )}

        {/* Progress Bar + Split Counters */}
        {activeQuestions.length > 0 && (
          <div className="sheet-progress">
            <div className="mini-progress">
              <span className="mini-progress__fill" style={{ width: `${totalPct}%` }} />
            </div>
            <div className="sheet-progress__meta mono">
              {stats.deckObjTotal > 0 && (
                <span>
                  客观 {stats.deckObjDone + stats.deckObjPending}/{stats.deckObjTotal}
                  {stats.deckObjDone > 0 || stats.deckObjPending > 0
                    ? ` (对${stats.deckObjCorrect} 错${stats.deckObjWrong}${stats.deckObjPending > 0 ? ` 待交${stats.deckObjPending}` : ''})`
                    : ''}
                </span>
              )}
              {stats.deckSubjTotal > 0 && (
                <span>
                  解析 {stats.deckSubjDone}/{stats.deckSubjTotal}
                  {stats.deckSubjDone > 0
                    ? ` (掌握${stats.deckSubjMastered} 模糊${stats.deckSubjFuzzy} 不会${stats.deckSubjMissed}${stats.deckSubjUnrated > 0 ? ` 待评${stats.deckSubjUnrated}` : ''})`
                    : ''}
                </span>
              )}
            </div>
          </div>
        )}

        {/* 5-Column Clickable Numbered Grid */}
        <div className="sheet-grid" role="list" aria-label="题号导航网格">
          {activeQuestions.map((q, idx) => {
            const isCurrent = idx === safeIndex;
            const obj = isObjective(q);
            const g = getGradeResult(q, practice);
            const picked = (practice.selectedOptions[q.id]?.length ?? 0) > 0;
            const rating = practice.selfRatings[q.id];
            const hasDraft = (practice.selfDrafts[q.id]?.trim().length ?? 0) > 0;
            const subjDone =
              !obj && (Boolean(rating) || Boolean(practice.doneKeys[q.id]) || hasDraft || Boolean(showAnswerMap[q.id]));
            const starred = Boolean(practice.bookmarkedKeys[q.id]);

            let cls = 'sheet-cell mono';
            if (isCurrent) cls += ' sheet-cell--active';
            if (g === 'correct' || rating === 'mastered') cls += ' sheet-cell--ok';
            else if (g === 'wrong' || rating === 'missed') cls += ' sheet-cell--wrong';
            else if (rating === 'fuzzy') cls += ' sheet-cell--fuzzy';
            else if (subjDone) cls += ' sheet-cell--done';
            else if (obj && picked) cls += ' sheet-cell--picked';

            return (
              <button
                key={q.id}
                type="button"
                role="listitem"
                className={cls}
                onClick={() => {
                  setCurIndex(idx);
                  onSelectCell?.();
                }}
                aria-label={`跳至第 ${idx + 1} 题 ${q.id}`}
                title={`${idx + 1}. [${q.id}] ${q.title}`}
              >
                <span>{idx + 1}</span>
                {starred && <span className="sheet-cell__star" aria-hidden="true">★</span>}
                {(g === 'correct' || rating === 'mastered') && (
                  <Check size={10} className="sheet-cell__mark" aria-hidden="true" />
                )}
                {(g === 'wrong' || rating === 'missed') && (
                  <X size={10} className="sheet-cell__mark" aria-hidden="true" />
                )}
                {rating === 'fuzzy' && <span className="sheet-cell__glyph">~</span>}
                {subjDone && !rating && <span className="sheet-cell__glyph sheet-cell__glyph--done">✎</span>}
                {obj && picked && g === 'ungraded' && <span className="sheet-cell__dot" />}
              </button>
            );
          })}
        </div>

        {/* Status Legend */}
        <div className="sheet-legend" aria-label="答题卡图例">
          <span className="sheet-legend__item">
            <span className="sheet-legend__dot sheet-legend__dot--ok">✓</span>正确/掌握
          </span>
          <span className="sheet-legend__item">
            <span className="sheet-legend__dot sheet-legend__dot--wrong">✕</span>错误/不会
          </span>
          <span className="sheet-legend__item">
            <span className="sheet-legend__dot sheet-legend__dot--fuzzy">~</span>模糊
          </span>
          <span className="sheet-legend__item">
            <span className="sheet-legend__dot sheet-legend__dot--done">✎</span>已作答
          </span>
          <span className="sheet-legend__item">
            <span className="sheet-legend__dot sheet-legend__dot--picked">•</span>待交
          </span>
          <span className="sheet-legend__item">
            <span className="sheet-legend__dot sheet-legend__dot--cur" />当前
          </span>
        </div>

        {/* Sheet Actions */}
        <div className="sheet-actions">
          <button
            type="button"
            className="btn btn--primary btn--sm btn--full"
            onClick={() => {
              handleSubmitDeckNow();
              onSelectCell?.();
            }}
          >
            <Send size={14} aria-hidden="true" />
            <span>{mode === 'exam' ? '整卷交卷并计分' : '结算并记入历次正确率'}</span>
          </button>

          {tab === 'wrong' && wrongQuestions.length > 0 && (
            <button
              type="button"
              className="btn btn--secondary btn--sm btn--full"
              onClick={() => {
                handleStartWrongRedo(false);
                onSelectCell?.();
              }}
            >
              <RotateCcw size={13} aria-hidden="true" />
              <span>一键清空并重做全部错题 ({wrongQuestions.length} 题)</span>
            </button>
          )}

          {tab !== 'wrong' && deckWrongQuestions.length > 0 && (
            <button
              type="button"
              className="btn btn--secondary btn--sm btn--full"
              onClick={() => {
                handleLaunchDrill(
                  deckWrongQuestions.map((q) => q.id),
                  `错题重做 · ${rawDeck.paperCode} (${deckWrongQuestions.length} 题)`,
                  false,
                  { resetForRedo: true },
                );
                onSelectCell?.();
              }}
            >
              <RotateCcw size={13} aria-hidden="true" />
              <span>重做当前错题 ({deckWrongQuestions.length} 题)</span>
            </button>
          )}

          <button
            type="button"
            className="btn btn--secondary btn--sm btn--full"
            onClick={() => {
              handleStartNewRound();
              onSelectCell?.();
            }}
          >
            <Play size={13} aria-hidden="true" />
            <span>开第 {currentRound + 1} 轮重刷</span>
          </button>
        </div>
      </div>
    );
  };

  return (
    <div className="bank-layout">
      {toastMsg && (
        <div className="toast-banner" role="status" aria-live="polite">
          {toastMsg}
        </div>
      )}

      <input
        ref={fileInputRef}
        type="file"
        accept="application/json"
        className="sr-only"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) handleImportBackup(f);
          e.target.value = '';
        }}
      />

      {/* 5-Card Architectural KPI Strip */}
      <section className="kpi-grid" aria-label="刷题统计概览">
        <div className="kpi-card">
          <span className="kpi-card__label">题库总规模</span>
          <strong className="kpi-card__val mono">{stats.total}</strong>
          <span className="kpi-card__sub">
            {dataset.papers.length} 套卷 / 客观 {stats.objTotalAll} / 解析 {stats.openTotalAll}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">已练习进度</span>
          <strong className="kpi-card__val mono">
            {stats.attemptedUnique} / {stats.total}
          </strong>
          <span className="kpi-card__sub">
            完成率 {Math.round((stats.attemptedUnique / Math.max(1, stats.total)) * 100)}% / 已交 {stats.totalRounds} 轮
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">最近与最高正确率</span>
          <strong className="kpi-card__val mono">
            {stats.latestAcc !== null ? `${stats.latestAcc}%` : '-'}
          </strong>
          <span className="kpi-card__sub">
            {stats.avgAcc !== null ? `均 ${stats.avgAcc}% / 最高 ${stats.bestAcc}%` : '完成首轮交卷后记录走势'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">错题与待复习</span>
          <strong className="kpi-card__val mono">{wrongQuestions.length}</strong>
          <span className="kpi-card__sub">
            SRS 到期 {srsDueQuestions.length} 题 / 收藏 {bookmarkedQuestions.length} 题
          </span>
          {wrongQuestions.length > 0 && (
            <button
              type="button"
              className="btn btn--secondary btn--xs kpi-card__action"
              onClick={() => handleStartWrongRedo(false)}
            >
              <RotateCcw size={12} aria-hidden="true" />
              <span>立即错题重做</span>
            </button>
          )}
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {zone === 'original' ? '原稿全文与图表覆盖' : '拓展原件与源码'}
          </span>
          <strong className="kpi-card__val mono">
            {zone === 'original'
              ? `${dataset.summary.originalSentenceCoverage || 156} 句`
              : dataset.documents.length + (dataset.sourceFiles?.length || 0)}
          </strong>
          <span className="kpi-card__sub">
            {zone === 'original'
              ? `1 份原稿 PDF / ${dataset.summary.originalStimulusCount || 10} 张原稿表图全覆盖`
              : `${dataset.documents.length} PDF / ${dataset.sourceFiles?.length || 0} 源码 / ${dataset.summary.revisedSentenceCoverage || 140} 句改写稿`}
          </span>
        </div>
      </section>

      {/* Collapsible Dashboard: Trend Chart + Weak Spot Analysis + History Table */}
      {showDashboard && (
        <section className="panel dashboard-panel" aria-label="刷题正确率走势与薄弱点分析">
          <AccuracyTrendChart
            submissions={practice.paperSubmissions || []}
            onStartFirstRound={() => {
              setTab('papers');
              setShowDashboard(false);
              quizAreaRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }}
          />

          <div className="weak-analysis-grid">
            <div className="weak-panel">
              <div className="weak-panel__head">
                <strong>按题型正确率分析</strong>
                <span className="weak-panel__hint">优先专练薄弱题型</span>
              </div>
              <div className="weak-panel__list">
                {weakSpotStats.byType.map((row) => (
                  <div key={row.key} className="weak-row">
                    <div className="weak-row__main">
                      <span className="weak-row__label">{row.label}</span>
                      <span className="weak-row__meta mono">
                        {row.attempted > 0
                          ? `对 ${row.correct}/${row.attempted} (${row.accPct}%) · 共 ${row.total} 题`
                          : `未作答 · 共 ${row.total} 题`}
                      </span>
                    </div>
                    <button
                      type="button"
                      className="btn btn--secondary btn--xs"
                      onClick={() => {
                        const rest = shuffleArray(row.questionIds.filter((id) => !row.wrongIds.includes(id)));
                        handleLaunchDrill(
                          [...row.wrongIds, ...rest].slice(0, 20),
                          `题型专练 · ${row.label}`,
                        );
                      }}
                    >
                      专练这一类
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="weak-panel">
              <div className="weak-panel__head">
                <strong>按专题模块正确率分析</strong>
                <span className="weak-panel__hint">按正确率从低到高排序</span>
              </div>
              <div className="weak-panel__list">
                {weakSpotStats.byBucket.map((row) => (
                  <div key={row.key} className="weak-row">
                    <div className="weak-row__main">
                      <span className="weak-row__label">{row.label}</span>
                      <span className="weak-row__meta mono">
                        {row.attempted > 0
                          ? `对 ${row.correct}/${row.attempted} (${row.accPct}%) · 共 ${row.total} 题`
                          : `未作答 · 共 ${row.total} 题`}
                      </span>
                    </div>
                    <button
                      type="button"
                      className="btn btn--secondary btn--xs"
                      onClick={() => {
                        const rest = shuffleArray(row.questionIds.filter((id) => !row.wrongIds.includes(id)));
                        handleLaunchDrill(
                          [...row.wrongIds, ...rest].slice(0, 20),
                          `模块专练 · ${row.label}`,
                        );
                      }}
                    >
                      专练这一类
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {(practice.paperSubmissions || []).length > 0 && (
            <div className="dash-table-wrap">
              <table className="ledger-table">
                <thead>
                  <tr>
                    <th>时间</th>
                    <th>套卷或自由组卷</th>
                    <th>轮次</th>
                    <th>答对 / 总题</th>
                    <th>正确率</th>
                    <th>错题</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  {practice.paperSubmissions.slice(0, 12).map((sub) => {
                    const isExpanded = expandedSubId === sub.id;
                    return (
                      <tr key={sub.id}>
                        <td className="mono">{formatTime(sub.ts)}</td>
                        <td>
                          <strong>{sub.paperTitle}</strong>
                        </td>
                        <td className="mono">第 {sub.round || 1} 轮</td>
                        <td className="mono">
                          {sub.objectiveCorrect}/{sub.objectiveTotal}
                          {sub.openRated > 0 ? ` · 解析 ${sub.openMastered}/${sub.openRated}` : ''}
                        </td>
                        <td>
                          <span
                            className={
                              sub.accuracyPct >= 85
                                ? 'verdict-pill verdict-pill--ok mono'
                                : sub.accuracyPct >= 60
                                  ? 'verdict-pill verdict-pill--warn mono'
                                  : 'verdict-pill verdict-pill--err mono'
                            }
                          >
                            {sub.accuracyPct}%
                          </span>
                        </td>
                        <td className="mono">{sub.wrongQuestionIds.length} 题</td>
                        <td>
                          <div className="lib-actions">
                            {sub.wrongQuestionIds.length > 0 && (
                              <button
                                type="button"
                                className="btn btn--secondary btn--xs"
                                onClick={() =>
                                  handleLaunchDrill(
                                    sub.wrongQuestionIds,
                                    `错题重做 · ${sub.paperCode} 第 ${sub.round || 1} 轮`,
                                    false,
                                    { resetForRedo: true },
                                  )
                                }
                              >
                                重刷错题
                              </button>
                            )}
                            {sub.wrongQuestionIds.length > 0 && (
                              <button
                                type="button"
                                className="btn btn--ghost btn--xs"
                                onClick={() => setExpandedSubId(isExpanded ? null : sub.id)}
                              >
                                {isExpanded ? '收起' : '预览'}
                              </button>
                            )}
                          </div>
                          {isExpanded && (
                            <div className="sub-wrong-preview">
                              {sub.wrongQuestionIds.slice(0, 8).map((wid) => {
                                const wq = qById.get(wid);
                                if (!wq) return null;
                                return (
                                  <div key={wid} className="sub-wrong-item">
                                    <span>
                                      [{wq.id}] {wq.title}
                                    </span>
                                    <span className="meta-chip mono">
                                      标答 {wq.answerKeys.join('') || '见解析'}
                                    </span>
                                  </div>
                                );
                              })}
                            </div>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* Unified Framed Sub-Tab & Control Bar */}
      <section className="panel bank-toolbar" ref={quizAreaRef} aria-label="刷题模式与操作栏">
        <div className="subtab-bar" role="tablist">
          {(
            [
              ['papers', '套卷刷题', dataset.papers.length, <Layers size={14} key="p" aria-hidden="true" />],
              ['custom', '自由组卷', null, <Shuffle size={14} key="c" aria-hidden="true" />],
              ['wrong', '错题本', wrongQuestions.length, <XCircle size={14} key="w" aria-hidden="true" />],
              ['bookmarks', '收藏夹', bookmarkedQuestions.length, <Bookmark size={14} key="b" aria-hidden="true" />],
              ['srs', 'SRS 复习', srsDueQuestions.length, <Sparkles size={14} key="s" aria-hidden="true" />],
              ['search', '全库检索', dataset.questions.length, <FileSearch size={14} key="q" aria-hidden="true" />],
            ] as Array<[BankTab, string, number | null, React.ReactNode]>
          ).map(([id, label, cnt, icon]) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={tab === id}
              className={tab === id ? 'subtab subtab--active' : 'subtab'}
              onClick={() => {
                setTab(id);
                setBrowseReturnActive(false);
                if (id !== 'search') {
                  setTypeFilter('ALL');
                  setCurIndex(0);
                  setLastSubmission(null);
                }
              }}
            >
              {icon}
              <span>{label}</span>
              {cnt !== null && <span className="pill-num mono">{cnt}</span>}
            </button>
          ))}
        </div>

        <div className="bank-toolbar__controls">
          {tab !== 'search' && (
            <div className="segmented" role="group" aria-label="判分模式">
              <button
                type="button"
                className={mode === 'instant' ? 'segmented__btn segmented__btn--active' : 'segmented__btn'}
                onClick={() => setMode('instant')}
              >
                即时判分
              </button>
              <button
                type="button"
                className={mode === 'exam' ? 'segmented__btn segmented__btn--active' : 'segmented__btn'}
                onClick={() => setMode('exam')}
              >
                整卷模考
              </button>
            </div>
          )}

          <button
            type="button"
            className={showDashboard ? 'btn btn--primary btn--sm' : 'btn btn--secondary btn--sm'}
            onClick={() => setShowDashboard((v) => !v)}
          >
            <TrendingUp size={14} aria-hidden="true" />
            <span>{showDashboard ? '收起走势' : `走势 (${stats.totalRounds})`}</span>
          </button>

          {practice.lastResume &&
            dataset.papers.some((p) => p.id === practice.lastResume?.paperId) &&
            (tab !== 'papers' || practice.lastResume.paperId !== activePaper.id) && (
              <button
                type="button"
                className="btn btn--secondary btn--sm"
                onClick={() => {
                  const r = practice.lastResume!;
                  setTab('papers');
                  setPaperScope('all');
                  setSelectedPaperId(r.paperId);
                  setTypeFilter('ALL');
                  setCurIndex(r.questionIdx);
                }}
              >
                继续 {practice.lastResume.paperCode} 第 {practice.lastResume.questionIdx + 1} 题
              </button>
            )}

          {wrongQuestions.length > 0 && (
            <button
              type="button"
              className="btn btn--primary btn--sm"
              onClick={() => handleStartWrongRedo(false)}
              title="清空全部错题旧作答并逐题重新作答"
            >
              <RotateCcw size={14} aria-hidden="true" />
              <span>错题重做 ({wrongQuestions.length})</span>
            </button>
          )}

          <button
            type="button"
            className="btn btn--secondary btn--sm"
            onClick={handleExportWrongBook}
            title="导出错题本 Markdown"
          >
            <FileDown size={14} aria-hidden="true" />
            <span>错题导出</span>
          </button>
          <button
            type="button"
            className="btn btn--secondary btn--sm"
            onClick={handleExportBackup}
            title="导出本地刷题进度 JSON"
          >
            <Download size={14} aria-hidden="true" />
            <span>导出进度</span>
          </button>
          <button
            type="button"
            className="btn btn--secondary btn--sm"
            onClick={() => fileInputRef.current?.click()}
            title="导入本地刷题进度 JSON"
          >
            <Upload size={14} aria-hidden="true" />
            <span>导入进度</span>
          </button>
        </div>
      </section>

      {/* Mode A: Paper Selector + Prev/Next Paper + Open PDF + Collapsible Grid */}
      {tab === 'papers' && (
        <section className="panel paper-selector-panel" aria-label="套卷选择与原件直达">
          <div className="paper-selector-top">
            <div className="chip-row" role="group" aria-label="按来源分组筛选套卷">
              {(zone === 'original'
                ? ([
                    { id: 'all', label: `全部原稿 (${dataset.papers.length} 卷)` },
                    {
                      id: 'orig_text',
                      label: `原稿正文逐句 (${dataset.papers.filter((p) => p.track === '原稿正文逐句').length} 卷)`,
                    },
                    {
                      id: 'orig_visual',
                      label: `原稿全部图表 (${dataset.papers.filter((p) => p.track === '原稿图表专题').length} 卷)`,
                    },
                  ] as Array<{ id: PaperScope; label: string }>)
                : ([
                    { id: 'all', label: `全部拓展 (${dataset.papers.length} 卷)` },
                    { id: 'manuscript', label: `新版改写稿 (${dataset.summary.manuscriptPaperCount} 卷)` },
                    { id: 'code', label: `源码脚本 (${dataset.summary.codePaperCount || 3} 卷)` },
                    { id: 'reference', label: `核心文献 (${dataset.summary.referencePaperCount} 卷)` },
                    { id: 'lecture', label: `公开讲义 (${dataset.summary.lecturePaperCount} 卷)` },
                  ] as Array<{ id: PaperScope; label: string }>)
              ).map((sc) => (
                <button
                  key={sc.id}
                  type="button"
                  className={paperScope === sc.id ? 'filter-chip filter-chip--active' : 'filter-chip'}
                  onClick={() => {
                    setPaperScope(sc.id);
                    const nextList =
                      sc.id === 'all' ? dataset.papers : dataset.papers.filter((p) => paperMatchesScope(p, sc.id));
                    if (nextList.length > 0 && !nextList.some((p) => p.id === selectedPaperId)) {
                      setSelectedPaperId(nextList[0].id);
                      setCurIndex(0);
                      setLastSubmission(null);
                    }
                  }}
                >
                  {sc.label}
                </button>
              ))}
            </div>

            <div className="paper-picker-nav">
              <button
                type="button"
                className="btn btn--secondary btn--sm"
                disabled={!paperNav.prev}
                onClick={() => {
                  if (!paperNav.prev) return;
                  setSelectedPaperId(paperNav.prev.id);
                  setCurIndex(0);
                  setLastSubmission(null);
                }}
              >
                <ArrowLeft size={14} aria-hidden="true" />
                <span>上一套</span>
              </button>

              <select
                className="paper-select"
                aria-label="选择专题套卷"
                value={activePaper.id}
                onChange={(e) => {
                  setSelectedPaperId(Number(e.target.value));
                  setCurIndex(0);
                  setLastSubmission(null);
                }}
              >
                {visiblePapers.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.code} · {p.title} ({p.questionCount} 题)
                  </option>
                ))}
              </select>

              <button
                type="button"
                className="btn btn--secondary btn--sm"
                disabled={!paperNav.next}
                onClick={() => {
                  if (!paperNav.next) return;
                  setSelectedPaperId(paperNav.next.id);
                  setCurIndex(0);
                  setLastSubmission(null);
                }}
              >
                <span>下一套</span>
                <ArrowRight size={14} aria-hidden="true" />
              </button>

              {docByCode.get(activePaper.docCode) && (
                <button
                  type="button"
                  className="btn btn--secondary btn--sm"
                  onClick={() => onOpenDocument(docByCode.get(activePaper.docCode)!, 1)}
                >
                  <FileText size={14} aria-hidden="true" />
                  <span>打开原件 PDF</span>
                </button>
              )}

              <button
                type="button"
                className={paperGridOpen ? 'btn btn--primary btn--sm' : 'btn btn--secondary btn--sm'}
                onClick={() => setPaperGridOpen((v) => !v)}
              >
                <Grid2x2 size={14} aria-hidden="true" />
                <span>{paperGridOpen ? '收起套卷网格' : `展开 ${visiblePapers.length} 套卷网格`}</span>
              </button>
            </div>
          </div>

          {paperGridOpen && (
            <div className="paper-grid" role="list">
              {visiblePapers.map((p) => {
                const done = p.questionIds.filter(
                  (id) =>
                    Boolean(practice.doneKeys[id]) ||
                    Boolean(practice.submittedKeys[id]) ||
                    Boolean(practice.selfRatings[id]),
                ).length;
                const pct = Math.round((done / Math.max(1, p.questionCount)) * 100);
                const active = p.id === activePaper.id;
                const r = practice.paperRounds?.[`paper-${p.id}`] ?? 1;
                return (
                  <button
                    key={p.id}
                    type="button"
                    role="listitem"
                    className={active ? 'paper-card paper-card--active' : 'paper-card'}
                    onClick={() => {
                      setSelectedPaperId(p.id);
                      setCurIndex(0);
                      setLastSubmission(null);
                    }}
                  >
                    <div className="paper-card__top">
                      <span className="paper-card__code mono">{p.code}</span>
                      <span className="paper-card__track">
                        第 {r} 轮 · {p.track}
                      </span>
                    </div>
                    <div className="paper-card__title">{p.title}</div>
                    <div className="paper-card__foot mono">
                      <span>
                        {done}/{p.questionCount} 题 (选{p.mcqCount} / 解{p.openCount})
                      </span>
                      <span>{pct}%</span>
                    </div>
                    <div className="paper-card__bar">
                      <div className="paper-card__fill" style={{ width: `${pct}%` }} />
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </section>
      )}

      {/* Mode B: Custom Quiz Generator */}
      {tab === 'custom' && (
        <section className="panel custom-gen-card" aria-label="自由组卷设置">
          <div className="custom-gen-card__head">
            <div>
              <h3>自定义模块与题量冲刺卷</h3>
              <p className="custom-gen-card__sub">
                勾选论文专题、本地文献或公开讲义模块，一键抽取可交卷计分的随机冲刺卷。
              </p>
            </div>
            <button type="button" className="btn btn--primary btn--sm" onClick={handleGenerateCustomQuiz}>
              <Shuffle size={14} aria-hidden="true" />
              <span>生成新一轮冲刺卷</span>
            </button>
          </div>

          <div className="chip-row">
            <button
              type="button"
              className={
                customBuckets.length === zoneBuckets.length
                  ? 'filter-chip filter-chip--active'
                  : 'filter-chip'
              }
              onClick={() => setCustomBuckets(zoneBuckets.map((b) => b.id))}
            >
              全选 {zoneBuckets.length} 大模块
            </button>
            {zoneBuckets.map((b) => {
              const on = customBuckets.includes(b.id);
              return (
                <button
                  key={b.id}
                  type="button"
                  className={on ? 'filter-chip filter-chip--active' : 'filter-chip'}
                  onClick={() =>
                    setCustomBuckets((prev) =>
                      on ? (prev.length > 1 ? prev.filter((x) => x !== b.id) : prev) : [...prev, b.id],
                    )
                  }
                >
                  {b.label}
                </button>
              );
            })}
          </div>

          <div className="custom-quiz-controls">
            <label className="toggle-label">
              <input
                type="checkbox"
                checked={customOnlyObj}
                onChange={(e) => setCustomOnlyObj(e.target.checked)}
              />
              <span>仅抽客观选择题 (自动判分)</span>
            </label>
            <label className="toggle-label">
              <input
                type="checkbox"
                checked={customShuffle}
                onChange={(e) => setCustomShuffle(e.target.checked)}
              />
              <span>随机打乱题序</span>
            </label>
            <div className="chip-row">
              <span className="filter-label">题量:</span>
              {[10, 20, 30, 0].map((cnt) => (
                <button
                  key={cnt}
                  type="button"
                  className={customCount === cnt ? 'filter-chip filter-chip--active' : 'filter-chip'}
                  onClick={() => setCustomCount(cnt)}
                >
                  {cnt === 0 ? '全部' : `${cnt} 题`}
                </button>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* Permanent Type Filter Bar + Option Shuffle Switch */}
      {tab !== 'search' && (
        <div className="panel type-filter-bar" aria-label="题型筛选与选项乱序">
          <div className="chip-row">
            <button
              type="button"
              className={typeFilter === 'ALL' ? 'filter-chip filter-chip--active' : 'filter-chip'}
              onClick={() => {
                setTypeFilter('ALL');
                setCurIndex(0);
              }}
            >
              全部题型 ({typeCounts.ALL})
            </button>
            {QUESTION_TYPES.filter((t) => (typeCounts[t] || 0) > 0 || typeFilter === t).map((t) => (
              <button
                key={t}
                type="button"
                className={typeFilter === t ? 'filter-chip filter-chip--active' : 'filter-chip'}
                onClick={() => {
                  setTypeFilter(t);
                  setCurIndex(0);
                }}
              >
                {t} ({typeCounts[t] || 0})
              </button>
            ))}
          </div>
          <label className="toggle-label">
            <input
              type="checkbox"
              checked={shuffleEnabled}
              onChange={(e) => handleToggleShuffle(e.target.checked)}
            />
            <Shuffle size={13} aria-hidden="true" />
            <span>选项自动乱序</span>
          </label>
        </div>
      )}

      {/* Exam Mode Countdown Timer Bar */}
      {tab !== 'search' && mode === 'exam' && (
        <div className="panel exam-timer-bar" role="region" aria-label="整卷模考计时器">
          <div className="exam-timer-bar__left">
            <Timer size={16} aria-hidden="true" />
            <strong>整卷模考倒计时</strong>
            <span
              className={
                timerRemainingSec <= 300
                  ? 'exam-timer-readout exam-timer-readout--warn mono'
                  : 'exam-timer-readout mono'
              }
            >
              {formatCountdown(timerRemainingSec)}
            </span>
          </div>
          <div className="exam-timer-bar__actions">
            <select
              className="paper-select paper-select--sm"
              aria-label="选择模考时长"
              value={timerDurationMin}
              disabled={timerRunning}
              onChange={(e) => {
                const mins = Number(e.target.value);
                setTimerDurationMin(mins);
                setTimerRemainingSec(mins * 60);
              }}
            >
              {[15, 30, 60, 90].map((m) => (
                <option key={m} value={m}>
                  {m} 分钟
                </option>
              ))}
            </select>
            <button
              type="button"
              className={timerRunning ? 'btn btn--secondary btn--sm' : 'btn btn--primary btn--sm'}
              onClick={() => setTimerRunning((r) => !r)}
            >
              {timerRunning ? <Pause size={14} aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
              <span>{timerRunning ? '暂停' : '开始计时'}</span>
            </button>
            <button
              type="button"
              className="btn btn--ghost btn--sm"
              onClick={() => {
                setTimerRunning(false);
                setTimerRemainingSec(timerDurationMin * 60);
              }}
            >
              <RotateCcw size={13} aria-hidden="true" />
              <span>重置</span>
            </button>
          </div>
        </div>
      )}

      {/* Submission Result Banner */}
      {lastSubmission && tab !== 'search' && (
        <section className="panel submission-banner" aria-label="交卷成绩单">
          <div className="submission-banner__top">
            <div className="submission-banner__title">
              <Award size={18} aria-hidden="true" />
              <strong>
                {lastSubmission.paperTitle} · 第 {lastSubmission.round} 轮成绩单
              </strong>
            </div>
            <div className="submission-banner__badges">
              <span
                className={
                  lastSubmission.accuracyPct >= 85
                    ? 'verdict-pill verdict-pill--ok mono'
                    : lastSubmission.accuracyPct >= 60
                      ? 'verdict-pill verdict-pill--warn mono'
                      : 'verdict-pill verdict-pill--err mono'
                }
              >
                正确率 {lastSubmission.accuracyPct}% (客观 {lastSubmission.objectiveCorrect}/
                {lastSubmission.objectiveTotal}
                {lastSubmission.openRated > 0
                  ? ` · 解析掌握 ${lastSubmission.openMastered}/${lastSubmission.openRated}`
                  : ''}
                )
              </span>
              {lastSubmission.elapsedSec !== undefined && (
                <span className="meta-chip mono">
                  <Clock size={12} aria-hidden="true" /> 用时 {formatCountdown(lastSubmission.elapsedSec)}
                </span>
              )}
            </div>
          </div>
          <div className="submission-banner__actions">
            <button type="button" className="btn btn--primary btn--sm" onClick={handleStartNewRound}>
              <Play size={14} aria-hidden="true" />
              <span>开第 {currentRound + 1} 轮再刷一遍</span>
            </button>
            {lastSubmission.wrongQuestionIds.length > 0 && (
              <button
                type="button"
                className="btn btn--secondary btn--sm"
                onClick={() =>
                  handleLaunchDrill(
                    lastSubmission.wrongQuestionIds,
                    `错题重做 · ${lastSubmission.paperCode} (${lastSubmission.wrongQuestionIds.length} 题)`,
                    false,
                    { resetForRedo: true },
                  )
                }
              >
                重刷 {lastSubmission.wrongQuestionIds.length} 道错题
              </button>
            )}
          </div>
        </section>
      )}

      {/* Mode C: Dedicated Wrong-Question Redo Bar */}
      {tab === 'wrong' && wrongQuestions.length > 0 && (
        <section className="panel wrong-redo-banner" aria-label="错题重做控制栏">
          <div className="wrong-redo-banner__info">
            <h3 className="wrong-redo-banner__title">
              错题本重做模式 · 当前共 {wrongQuestions.length} 道错题
            </h3>
            <p className="wrong-redo-banner__sub">
              下方错题默认保留上次判分状态供复查；点击右侧按钮可一键清空旧作答进入逐题重做，答对后自动移出错题本。
            </p>
          </div>
          <div className="wrong-redo-banner__actions">
            <button
              type="button"
              className="btn btn--primary btn--sm"
              onClick={() => handleStartWrongRedo(false)}
            >
              <RotateCcw size={14} aria-hidden="true" />
              <span>一键清空并重做全部 ({wrongQuestions.length} 题)</span>
            </button>
            <button
              type="button"
              className="btn btn--secondary btn--sm"
              onClick={() => handleStartWrongRedo(true)}
            >
              <Shuffle size={14} aria-hidden="true" />
              <span>乱序重做错题</span>
            </button>
            <button
              type="button"
              className="btn btn--secondary btn--sm"
              onClick={handleExportWrongBook}
            >
              <FileDown size={14} aria-hidden="true" />
              <span>导出错题本</span>
            </button>
          </div>
        </section>
      )}

      {/* MAIN INTERACTIVE SINGLE-QUESTION WORKBENCH + RIGHT STICKY ANSWER SHEET */}
      {tab !== 'search' && (
        <>
          {activeQuestions.length === 0 ? (
            <div className="panel empty-state">
              {tab === 'custom' ? (
                <>
                  <p>尚未生成自由组卷冲刺卷，点击下方按钮立即随机抽取。</p>
                  <button
                    type="button"
                    className="btn btn--primary btn--sm"
                    onClick={handleGenerateCustomQuiz}
                  >
                    <Shuffle size={14} aria-hidden="true" />
                    <span>生成 20 题随机冲刺卷</span>
                  </button>
                </>
              ) : tab === 'wrong' ? (
                <p>错题本目前为空。作答客观题答错或将解析题自评为「不会」后，题目会自动归集到这里。</p>
              ) : tab === 'bookmarks' ? (
                <p>收藏夹目前为空。点击题目右上角星标即可收藏重点推导题或待测问题。</p>
              ) : tab === 'srs' ? (
                <p>当前没有到期的间隔复习题目。</p>
              ) : (
                <>
                  <p>当前题型筛选下暂无题目。</p>
                  <button
                    type="button"
                    className="btn btn--primary btn--sm"
                    onClick={() => {
                      setTypeFilter('ALL');
                      setCurIndex(0);
                    }}
                  >
                    显示全部题型
                  </button>
                </>
              )}
            </div>
          ) : (
            <div className="quiz-layout">
              {currentQ && (() => {
                const obj = isObjective(currentQ);
                const isMulti = currentQ.type === '多选题' || currentQ.answerKeys.length > 1;
                const sel = practice.selectedOptions[currentQ.id] || [];
                const submitted = Boolean(practice.submittedKeys[currentQ.id]);
                const gradeNow = getGradeResult(currentQ, practice);
                const showAns = Boolean(showAnswerMap[currentQ.id]) || (obj && submitted);
                const rating = practice.selfRatings[currentQ.id];
                const draftText = practice.selfDrafts[currentQ.id] || '';
                const starred = Boolean(practice.bookmarkedKeys[currentQ.id]);
                const hist = practice.attemptHistory[currentQ.id] || [];
                const isHistOpen = historyOpenId === currentQ.id;

                const selDisplayLabels = currentShuffled
                  ? sel.map((k) => currentShuffled.origToDisplay[k] ?? k).sort()
                  : sel;
                const answerDisplayLabels = currentShuffled
                  ? currentQ.answerKeys.map((k) => currentShuffled.origToDisplay[k] ?? k).sort()
                  : currentQ.answerKeys;

                return (
                  <section className="panel quiz-main" aria-label="当前刷题作答区">
                    {/* Question Meta Header */}
                    <header className="quiz-card-head">
                      <div className="q-card__badges">
                        {browseReturnActive && tab === 'custom' && (
                          <button
                            type="button"
                            className="btn btn--secondary btn--xs"
                            onClick={() => {
                              setBrowseReturnActive(false);
                              setTab('search');
                            }}
                          >
                            <ArrowLeft size={13} aria-hidden="true" />
                            <span>返回全库检索</span>
                          </button>
                        )}
                        <span className="q-id mono">{currentQ.id}</span>
                        <span className={`type-badge type-badge--${currentQ.type}`}>
                          {currentQ.type}
                        </span>
                        <span className="meta-chip">{currentQ.moduleTag}</span>
                        <span className="meta-chip mono">{currentQ.sectionTag}</span>
                        <span className={`diff-badge diff-badge--${currentQ.difficulty}`}>
                          {currentQ.difficulty}
                        </span>
                      </div>

                      <div className="q-card__head-actions">
                        <button
                          type="button"
                          className={
                            copiedShotId === currentQ.id
                              ? 'btn btn--secondary btn--xs btn--shot-ok'
                              : 'btn btn--secondary btn--xs'
                          }
                          disabled={capturingId !== null}
                          title="把题干、选项与我的作答截图复制到剪贴板，不含解析，可直接粘贴"
                          onClick={() =>
                            void handleCopyQuestionShot(
                              currentQ,
                              currentShuffled
                                ? currentShuffled.entries.map((e) => ({
                                    displayKey: e.displayKey,
                                    originalKey: e.originalKey,
                                    text: e.item.text,
                                  }))
                                : currentQ.options.map((o) => ({
                                    displayKey: o.key,
                                    originalKey: o.key,
                                    text: o.text,
                                  })),
                              rawDeck.title,
                              `第 ${safeIndex + 1} / ${activeQuestions.length} 题`,
                              `第 ${currentRound} 轮`,
                              currentShuffled
                                ? currentShuffled.isShuffled
                                  ? '选项已乱序'
                                  : '原题顺序'
                                : undefined,
                            )
                          }
                        >
                          {copiedShotId === currentQ.id ? (
                            <Check size={13} aria-hidden="true" />
                          ) : (
                            <Camera size={13} aria-hidden="true" />
                          )}
                          <span>
                            {capturingId === currentQ.id
                              ? '截图中…'
                              : copiedShotId === currentQ.id
                                ? '已复制题图'
                                : '复制题图'}
                          </span>
                        </button>
                        <button
                          type="button"
                          className="icon-btn icon-btn--sm"
                          disabled={capturingId !== null}
                          aria-label="下载题图 PNG"
                          title="将题目、选项与我的作答导出为 PNG 文件（不含解析）"
                          onClick={() =>
                            void handleDownloadQuestionShot(
                              currentQ,
                              currentShuffled
                                ? currentShuffled.entries.map((e) => ({
                                    displayKey: e.displayKey,
                                    originalKey: e.originalKey,
                                    text: e.item.text,
                                  }))
                                : currentQ.options.map((o) => ({
                                    displayKey: o.key,
                                    originalKey: o.key,
                                    text: o.text,
                                  })),
                              rawDeck.title,
                              `第 ${safeIndex + 1} / ${activeQuestions.length} 题`,
                              `第 ${currentRound} 轮`,
                              currentShuffled
                                ? currentShuffled.isShuffled
                                  ? '选项已乱序'
                                  : '原题顺序'
                                : undefined,
                            )
                          }
                        >
                          <Download size={14} aria-hidden="true" />
                        </button>
                        <button
                          type="button"
                          className={starred ? 'icon-btn icon-btn--sm icon-btn--active' : 'icon-btn icon-btn--sm'}
                          aria-label={starred ? '取消收藏' : '收藏此题'}
                          title={starred ? '已收藏，点击取消' : '收藏此题'}
                          onClick={() =>
                            onChangePractice((prev) => ({
                              ...prev,
                              bookmarkedKeys: {
                                ...prev.bookmarkedKeys,
                                [currentQ.id]: !prev.bookmarkedKeys[currentQ.id],
                              },
                            }))
                          }
                        >
                          <Star size={15} fill={starred ? 'currentColor' : 'none'} aria-hidden="true" />
                        </button>
                        <button
                          type="button"
                          className="icon-btn icon-btn--sm"
                          aria-label="重做当前题"
                          title="重做当前题并重新排布选项"
                          onClick={() => handleResetQuestion(currentQ)}
                        >
                          <RotateCcw size={14} aria-hidden="true" />
                        </button>
                      </div>
                    </header>

                    {/* Focused Question Stem Box */}
                    <div className="stem-box">
                      <div className="stem-box__meta">
                        <div className="q-card__badges">
                          <span className="stem-pill mono">
                            第 {safeIndex + 1} / {activeQuestions.length} 题
                          </span>
                          <span className="meta-chip mono">第 {currentRound} 轮</span>
                          {currentShuffled && (
                            <span className="meta-chip">
                              {currentShuffled.isShuffled ? '选项已乱序' : '原题顺序'}
                            </span>
                          )}
                        </div>
                        <span className="kbd-tip mono">快捷键: A-D / 1-4 作答 · ← / → 切题</span>
                      </div>
                      <h2 className="q-card__title">{currentQ.title}</h2>
                      <div className="q-card__stem">
                        <RichMathMarkdown content={currentQ.stemMarkdown} />
                      </div>

                      {currentQ.stemImages && currentQ.stemImages.length > 0 && (
                        <div className="stem-stimuli" aria-label="题干图表素材">
                          {currentQ.stemImages.map((simg, sIdx) => (
                            <figure key={`${currentQ.id}-stim-${sIdx}`} className="stem-stimulus-card">
                              <button
                                type="button"
                                className="stem-stimulus-btn"
                                onClick={() => handleZoomStimulus(simg, currentQ)}
                                title="点击放大查看高清图表素材"
                              >
                                <img
                                  src={simg.imageUrl}
                                  alt={simg.caption}
                                  className="stem-stimulus-img"
                                  loading="eager"
                                />
                                <span className="stem-stimulus-zoom">
                                  <Maximize2 size={13} aria-hidden="true" />
                                  <span>点击放大高清图表素材</span>
                                </span>
                              </button>
                              <figcaption className="stem-stimulus-cap">{simg.caption}</figcaption>
                            </figure>
                          ))}
                        </div>
                      )}

                      {(currentQ.jumpBack || currentQ.codeJump || currentQ.evidence[0]) && (
                        <div className="jump-back-bar">
                          <button
                            type="button"
                            className="btn btn--secondary btn--xs btn--jump-back"
                            onClick={() => handleJumpBackQuestion(currentQ, showAns)}
                          >
                            {currentQ.jumpBack?.kind === 'code' || currentQ.codeJump ? (
                              <Code2 size={13} aria-hidden="true" />
                            ) : (
                              <Compass size={13} aria-hidden="true" />
                            )}
                            <span>
                              {currentQ.jumpBack?.label ||
                                (currentQ.evidence[0]
                                  ? `位置跳回 · ${currentQ.evidence[0].docCode} 第 ${currentQ.evidence[0].page} 页`
                                  : '位置跳回 · 查看原件')}
                            </span>
                          </button>
                          {currentQ.sentenceId && (
                            <span className="meta-chip mono">逐句定位 {currentQ.sentenceId}</span>
                          )}
                        </div>
                      )}
                    </div>

                    {/* Objective Options */}
                    {obj && currentShuffled && (
                      <div className="option-list" role="group" aria-label="题目选项">
                        {currentShuffled.entries.map(({ item: opt, originalKey, displayKey }) => {
                          const picked = sel.includes(originalKey);
                          const isKey = currentQ.answerKeys.includes(originalKey);
                          let cls = 'option-card';
                          if (submitted) cls += ' option-card--locked';
                          if (showAns && isKey) cls += ' option-card--correct';
                          else if (showAns && picked && !isKey) cls += ' option-card--wrong';
                          else if (picked) cls += ' option-card--selected';

                          return (
                            <button
                              key={`${currentQ.id}-${originalKey}-${displayKey}`}
                              type="button"
                              className={cls}
                              disabled={submitted}
                              aria-pressed={picked}
                              onClick={() => handlePickOption(currentQ, originalKey)}
                            >
                              <span className="option-card__bubble mono">{displayKey}</span>
                              <span className="option-card__text">
                                <RichMathMarkdown content={opt.text} inline />
                              </span>
                              {showAns && isKey && (
                                <CheckCircle2 size={17} className="option-card__status--ok" aria-hidden="true" />
                              )}
                              {showAns && picked && !isKey && (
                                <XCircle size={17} className="option-card__status--err" aria-hidden="true" />
                              )}
                            </button>
                          );
                        })}

                        {submitted && (
                          <div className="option-lock-bar" role="status">
                            <span
                              className={
                                gradeNow === 'correct'
                                  ? 'verdict-pill verdict-pill--ok'
                                  : 'verdict-pill verdict-pill--err'
                              }
                            >
                              {gradeNow === 'correct'
                                ? `回答正确，已选 ${selDisplayLabels.join('')}`
                                : `回答有误，你选了 ${selDisplayLabels.join('')}，正确答案为 ${answerDisplayLabels.join('')}`}
                            </span>
                            <button
                              type="button"
                              className="btn btn--ghost btn--xs"
                              onClick={() => handleResetQuestion(currentQ)}
                            >
                              <RotateCcw size={13} aria-hidden="true" />
                              <span>重做当前题</span>
                            </button>
                          </div>
                        )}

                        {isMulti && !submitted && mode === 'instant' && (
                          <div className="q-mcq-submit">
                            <button
                              type="button"
                              className="btn btn--primary btn--sm"
                              disabled={sel.length === 0}
                              onClick={() => handleSubmitMulti(currentQ)}
                            >
                              提交多选答案 (已选: {selDisplayLabels.join('') || '无'})
                            </button>
                          </div>
                        )}

                        {!submitted && !showAns && (
                          <div>
                            <button
                              type="button"
                              className="btn btn--ghost btn--xs"
                              onClick={() => setShowAnswerMap((m) => ({ ...m, [currentQ.id]: true }))}
                            >
                              <Eye size={13} aria-hidden="true" />
                              <span>提前查看解析</span>
                            </button>
                          </div>
                        )}
                      </div>
                    )}

                    {/* Subjective / Open Question Draft & Self-Rating */}
                    {!obj && (
                      <div className="q-open-box">
                        <div className="practice-draft-head">
                          <span className="q-hint">
                            草稿作答区，输入后自动在右侧答题卡标注「✎ 已作答」
                          </span>
                          {rating === 'mastered' ? (
                            <span className="verdict-pill verdict-pill--ok">✓ 已掌握</span>
                          ) : rating === 'fuzzy' ? (
                            <span className="verdict-pill verdict-pill--warn">~ 有点模糊</span>
                          ) : rating === 'missed' ? (
                            <span className="verdict-pill verdict-pill--err">✕ 不会 (已入错题本)</span>
                          ) : draftText.trim().length > 0 || showAns ? (
                            <span className="meta-chip">✎ 已作答，可点下方自评</span>
                          ) : null}
                        </div>
                        <textarea
                          className="q-draft-input"
                          rows={4}
                          placeholder={
                            currentQ.type === '开放测量与补充题'
                              ? '记录你的诊断思路、补充测量指标与实验方案，再核对参考研究设计…'
                              : '先写出你的推导步骤或文献要点，再查看标准答案并自评掌握度…'
                          }
                          value={draftText}
                          onChange={(e) => {
                            const val = e.target.value;
                            onChangePractice((prev) => ({
                              ...prev,
                              doneKeys: val.trim() ? { ...prev.doneKeys, [currentQ.id]: true } : prev.doneKeys,
                              selfDrafts: { ...prev.selfDrafts, [currentQ.id]: val },
                            }));
                          }}
                        />
                        <div className="q-open-actions">
                          <button
                            type="button"
                            className="btn btn--primary btn--sm"
                            onClick={() => {
                              const willShow = !showAns;
                              setShowAnswerMap((m) => ({ ...m, [currentQ.id]: willShow }));
                              if (willShow) {
                                onChangePractice((prev) => ({
                                  ...prev,
                                  doneKeys: { ...prev.doneKeys, [currentQ.id]: true },
                                }));
                              }
                            }}
                          >
                            {showAns ? <EyeOff size={14} aria-hidden="true" /> : <Eye size={14} aria-hidden="true" />}
                            <span>{showAns ? '隐藏标准答案与解析' : '查看标准答案与解析'}</span>
                          </button>

                          <div className="rating-group" role="group" aria-label="自我评估掌握程度">
                            {(['mastered', 'fuzzy', 'missed'] as SelfRating[]).map((r) => (
                              <button
                                key={r}
                                type="button"
                                className={
                                  rating === r
                                    ? `rate-btn rate-btn--${r === 'mastered' ? 'ok' : r === 'fuzzy' ? 'warn' : 'err'}`
                                    : 'rate-btn'
                                }
                                onClick={() => handleRateSubjective(currentQ, r)}
                              >
                                {RATING_LABELS[r]}
                              </button>
                            ))}
                          </div>
                        </div>
                      </div>
                    )}

                    {/* Revealed Answer & Full Evidence Strip */}
                    {showAns && (
                      <div className="answer-box">
                        <div className="answer-box__head">
                          <span>参考答案与完整推导解析</span>
                          <div className="answer-box__head-right">
                            {obj && currentShuffled?.isShuffled && (
                              <span className="verdict-pill verdict-pill--ok mono">
                                当前正确选项 {answerDisplayLabels.join('')} (原题 {currentQ.answerKeys.join('')})
                              </span>
                            )}
                            <button
                              type="button"
                              className="btn btn--secondary btn--xs"
                              onClick={() => void handleCopyTutorPrompt(currentQ)}
                            >
                              <Copy size={12} aria-hidden="true" />
                              <span>复制精讲提问词</span>
                            </button>
                          </div>
                        </div>

                        <div className="answer-box__body">
                          <RichMathMarkdown content={currentQ.answerMarkdown} />
                        </div>

                        {currentQ.codeJump && (
                          <div className="code-jump-card">
                            <div className="code-jump-card__head">
                              <div className="code-jump-card__meta">
                                <span className="source-pill source-pill--code mono">
                                  {currentQ.codeJump.language.toUpperCase()}
                                </span>
                                <strong className="mono">{currentQ.codeJump.filePath}</strong>
                                <span className="meta-chip mono">
                                  第 {currentQ.codeJump.startLine} 至 {currentQ.codeJump.endLine} 行
                                </span>
                              </div>
                              <button
                                type="button"
                                className="btn btn--primary btn--xs"
                                onClick={() => handleJumpBackQuestion(currentQ, true)}
                              >
                                <Code2 size={13} aria-hidden="true" />
                                <span>站内跳回源码高亮行</span>
                              </button>
                            </div>
                            {currentQ.codeJump.whyRelevant && (
                              <p className="code-jump-card__desc">{currentQ.codeJump.whyRelevant}</p>
                            )}
                          </div>
                        )}

                        {currentQ.evidence.length > 0 && (
                          <EvidenceStrip
                            questionId={currentQ.id}
                            evidence={currentQ.evidence}
                            showImages
                            eagerFirst
                            onZoomImage={onZoomEvidence}
                            onOpenPdf={onOpenEvidencePdf}
                          />
                        )}
                      </div>
                    )}

                    {/* Collapsed Attempt History */}
                    {hist.length > 0 && (
                      <div className="history-box">
                        <button
                          type="button"
                          className="btn btn--ghost btn--xs"
                          aria-expanded={isHistOpen}
                          onClick={() => setHistoryOpenId(isHistOpen ? null : currentQ.id)}
                        >
                          <History size={13} aria-hidden="true" />
                          <span>
                            历史作答 {hist.length} 次 · {isHistOpen ? '收起' : '默认折叠防剧透'}
                          </span>
                          {isHistOpen ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                        </button>
                        {isHistOpen && (
                          <ul className="attempt-list">
                            {[...hist].reverse().slice(0, 6).map((h, i) => (
                              <li key={i} className="attempt-list__row mono">
                                <span>{formatTime(h.ts)}</span>
                                <span className="meta-chip">第 {h.round || 1} 轮</span>
                                {h.selected && (
                                  <span
                                    className={
                                      h.isCorrect
                                        ? 'verdict-pill verdict-pill--ok'
                                        : 'verdict-pill verdict-pill--err'
                                    }
                                  >
                                    选 {h.selected.join('')} {h.isCorrect ? '✓' : '✕'}
                                  </span>
                                )}
                                {h.selfRating && (
                                  <span className="meta-chip">{RATING_LABELS[h.selfRating]}</span>
                                )}
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    )}

                    {/* Desktop Prev / Next Question Footer */}
                    <footer className="quiz-nav-footer">
                      <button
                        type="button"
                        className="btn btn--secondary btn--sm"
                        disabled={safeIndex <= 0}
                        onClick={() => setCurIndex((i) => Math.max(0, i - 1))}
                      >
                        <ArrowLeft size={15} aria-hidden="true" />
                        <span>上一题</span>
                      </button>

                      <span className="pager-count mono">
                        第 {safeIndex + 1} / {activeQuestions.length} 题
                      </span>

                      {safeIndex < activeQuestions.length - 1 ? (
                        <button
                          type="button"
                          className="btn btn--primary btn--sm"
                          onClick={() => setCurIndex((i) => Math.min(activeQuestions.length - 1, i + 1))}
                        >
                          <span>下一题</span>
                          <ArrowRight size={15} aria-hidden="true" />
                        </button>
                      ) : (
                        <button
                          type="button"
                          className="btn btn--primary btn--sm"
                          onClick={handleSubmitDeckNow}
                        >
                          <Send size={14} aria-hidden="true" />
                          <span>结算交卷</span>
                        </button>
                      )}
                    </footer>
                  </section>
                );
              })()}

              {/* Desktop Sticky Right Answer Sheet Rail */}
              <aside className="quiz-rail desktop-only-rail" aria-label="右侧题号答题卡">
                {renderAnswerSheet()}
              </aside>

              {/* Mobile Sticky Bottom Quiz Bar */}
              <div className="mobile-quiz-bar">
                <button
                  type="button"
                  className="btn btn--secondary btn--sm"
                  disabled={safeIndex <= 0}
                  onClick={() => setCurIndex((i) => Math.max(0, i - 1))}
                >
                  <ArrowLeft size={14} aria-hidden="true" />
                  <span>上一题</span>
                </button>
                <button
                  type="button"
                  className="btn btn--ghost btn--sm mono"
                  onClick={() => setMobileSheetOpen(true)}
                >
                  <Grid2x2 size={14} aria-hidden="true" />
                  <span>
                    答题卡 {safeIndex + 1}/{activeQuestions.length}
                  </span>
                </button>
                <button
                  type="button"
                  className="btn btn--primary btn--sm"
                  disabled={safeIndex >= activeQuestions.length - 1}
                  onClick={() => setCurIndex((i) => Math.min(activeQuestions.length - 1, i + 1))}
                >
                  <span>下一题</span>
                  <ArrowRight size={14} aria-hidden="true" />
                </button>
              </div>
            </div>
          )}
        </>
      )}

      {/* Mode F: Full-Bank Browse & Search */}
      {tab === 'search' && (
        <section className="browse-section" aria-label="全库检索列表">
          <div className="panel browse-controls">
            <input
              type="search"
              className="search-input"
              placeholder={`检索全库 ${dataset.questions.length} 道题的标题、句号 S001、公式、图表、源码文件名与原文引句…`}
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
            />
            <div className="browse-filter-row">
              <div className="chip-row">
                {(zone === 'original'
                  ? ([
                      ['all', '全部原稿'],
                      ['orig_text', '原稿正文逐句'],
                      ['orig_visual', '原稿全部图表'],
                    ] as Array<[PaperScope, string]>)
                  : ([
                      ['all', '全部来源'],
                      ['manuscript', '新版改写稿'],
                      ['code', '源码脚本'],
                      ['reference', '核心文献'],
                      ['lecture', '公开讲义'],
                    ] as Array<[PaperScope, string]>)
                ).map(([g, label]) => (
                  <button
                    key={g}
                    type="button"
                    className={browseGroup === g ? 'filter-chip filter-chip--active' : 'filter-chip'}
                    onClick={() => setBrowseGroup(g)}
                  >
                    {label}
                  </button>
                ))}
              </div>
              <div className="chip-row">
                <button
                  type="button"
                  className={browseType === 'ALL' ? 'filter-chip filter-chip--active' : 'filter-chip'}
                  onClick={() => setBrowseType('ALL')}
                >
                  全部题型
                </button>
                {QUESTION_TYPES.map((t) => (
                  <button
                    key={t}
                    type="button"
                    className={browseType === t ? 'filter-chip filter-chip--active' : 'filter-chip'}
                    onClick={() => setBrowseType(t)}
                  >
                    {t}
                  </button>
                ))}
              </div>
              <label className="toggle-label">
                <input
                  type="checkbox"
                  checked={browseOnlyWrong}
                  onChange={(e) => setBrowseOnlyWrong(e.target.checked)}
                />
                <span>只看错题</span>
              </label>
            </div>
            <div className="browse-summary mono">
              匹配 {browseResults.length} / {dataset.questions.length} 题
            </div>
          </div>

          <div className="browse-list">
            {browseResults.map((q) => (
              <article key={q.id} className="panel browse-card">
                <div className="browse-card__head">
                  <div className="q-card__badges">
                    <span className="q-id mono">{q.id}</span>
                    <span className={`type-badge type-badge--${q.type}`}>{q.type}</span>
                    <span className="meta-chip">{q.moduleTag}</span>
                    <span className="meta-chip mono">{q.sectionTag}</span>
                  </div>
                  <div className="lib-actions">
                    <button
                      type="button"
                      className={
                        copiedShotId === q.id
                          ? 'btn btn--secondary btn--xs btn--shot-ok'
                          : 'btn btn--secondary btn--xs'
                      }
                      disabled={capturingId !== null}
                      title="把题干、选项与我的作答截图复制到剪贴板，不含解析，可直接粘贴"
                      onClick={() => {
                        const p = dataset.papers.find((x) => x.id === q.paperId);
                        void handleCopyQuestionShot(
                          q,
                          q.options.map((o) => ({
                            displayKey: o.key,
                            originalKey: o.key,
                            text: o.text,
                          })),
                          p ? `${p.code} · ${p.title}` : undefined,
                        );
                      }}
                    >
                      {copiedShotId === q.id ? (
                        <Check size={12} aria-hidden="true" />
                      ) : (
                        <Camera size={12} aria-hidden="true" />
                      )}
                      <span>
                        {capturingId === q.id
                          ? '截图中…'
                          : copiedShotId === q.id
                            ? '已复制'
                            : '复制题图'}
                      </span>
                    </button>
                    {q.codeJump ? (
                      <button
                        type="button"
                        className="btn btn--secondary btn--xs"
                        onClick={() => handleJumpBackQuestion(q, true)}
                      >
                        <Code2 size={12} aria-hidden="true" />
                        <span>
                          源码 L{q.codeJump.startLine}-{q.codeJump.endLine}
                        </span>
                      </button>
                    ) : q.evidence[0] ? (
                      <button
                        type="button"
                        className="btn btn--secondary btn--xs"
                        onClick={() => onOpenEvidencePdf(q.evidence[0])}
                      >
                        <FileText size={12} aria-hidden="true" />
                        <span>原件第 {q.evidence[0].page} 页</span>
                      </button>
                    ) : null}
                    <button
                      type="button"
                      className="btn btn--primary btn--xs"
                      onClick={() => handleLaunchDrill([q.id], `单题精练 · ${q.id}`, true)}
                    >
                      <span>进入单题精练</span>
                      <ArrowRight size={12} aria-hidden="true" />
                    </button>
                  </div>
                </div>
                <h3 className="browse-card__title">{q.title}</h3>
                <div className="browse-card__stem">
                  <RichMathMarkdown content={q.stemMarkdown} />
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* Mobile Slide-Up Answer Sheet Modal */}
      {mobileSheetOpen && (
        <div
          className="modal-scrim"
          role="dialog"
          aria-modal="true"
          aria-label="移动端答题卡"
          onClick={() => setMobileSheetOpen(false)}
        >
          <div className="mobile-sheet-panel" onClick={(e) => e.stopPropagation()}>
            <div className="mobile-sheet-panel__head">
              <strong>答题卡导航</strong>
              <button
                type="button"
                className="icon-btn icon-btn--sm"
                aria-label="关闭答题卡"
                onClick={() => setMobileSheetOpen(false)}
              >
                <X size={15} aria-hidden="true" />
              </button>
            </div>
            {renderAnswerSheet(() => setMobileSheetOpen(false))}
          </div>
        </div>
      )}
    </div>
  );
}
