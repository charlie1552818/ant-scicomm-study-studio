export type QuestionType =
  | '挖空选择题'
  | '单选题'
  | '多选题'
  | '推导与计算题'
  | '文献分析题'
  | '开放测量与补充题';

export type PaperGroup = 'original' | 'manuscript' | 'code' | 'reference' | 'lecture';

export type BankZone = 'original' | 'extended';

export interface EvidenceItem {
  sourceKind: PaperGroup;
  docCode: string;
  docTitle: string;
  page: number;
  totalPages: number;
  section: string;
  quote: string;
  whyRelevant: string;
  imageUrl: string;
  imageWidth: number;
  imageHeight: number;
  pdfUrl: string;
  matchStatus?: 'exact' | 'normalized' | 'scan' | 'fallback';
}

export interface StemImageItem {
  imageUrl: string;
  caption: string;
  docCode?: string;
  page?: number;
  width?: number;
  height?: number;
}

export type JumpBackTarget =
  | {
      kind: 'pdf';
      docCode: string;
      page: number;
      label: string;
      section?: string;
    }
  | {
      kind: 'code';
      filePath: string;
      fileTitle: string;
      language: string;
      startLine: number;
      endLine: number;
      highlightLines: number[];
      label: string;
    };

export interface CodeJumpTarget {
  filePath: string;
  fileTitle: string;
  language: string;
  startLine: number;
  endLine: number;
  highlightLines: number[];
  whyRelevant?: string;
}

export interface QuestionOption {
  key: string;
  text: string;
}

export interface StudyQuestion {
  id: string;
  paperId: number;
  paperCode: string;
  num: number;
  type: QuestionType;
  title: string;
  moduleTag: string;
  sectionTag: string;
  sentenceId?: string;
  difficulty: '基础' | '核心' | '进阶' | '困难';
  stemMarkdown: string;
  stemImages?: StemImageItem[];
  jumpBack?: JumpBackTarget;
  codeJump?: CodeJumpTarget;
  options: QuestionOption[];
  answerKeys: string[];
  answerMarkdown: string;
  evidence: EvidenceItem[];
}

export interface StudyPaper {
  id: number;
  code: string;
  refNum?: number;
  group: PaperGroup;
  track: string;
  title: string;
  subtitle: string;
  authors: string;
  venue: string;
  totalPages: number;
  docCode: string;
  pdfUrl: string;
  themeTag?: string;
  questionCount: number;
  mcqCount: number;
  openCount: number;
  questionIds: string[];
}

export interface OpenableDocument {
  docCode: string;
  group: PaperGroup;
  title: string;
  authors: string;
  venue: string;
  totalPages: number;
  sizeKb: number;
  pdfUrl: string;
  sourceNote: string;
  paperIds: number[];
}

export interface OpenableSourceFile {
  filePath: string;
  fileName: string;
  title: string;
  language: string;
  lineCount: number;
  sizeKb: number;
  url: string;
  paperIds: number[];
}

export interface LibraryCatalogBook {
  title: string;
  author: string;
  role: string;
  status: 'found' | 'login_required' | 'not_found' | 'pending';
  callNumber?: string;
  holdings?: string;
  ebookNote?: string;
  url?: string;
}

export interface ProofChainNode {
  label: string;
  page: number;
  docCode: string;
  questionIds: string[];
}

export interface ProofChain {
  id: string;
  code: string;
  title: string;
  summary: string;
  nodes: ProofChainNode[];
}

export interface StudyDataset {
  summary: {
    sourceTitle: string;
    totalPapers: number;
    originalPaperCount?: number;
    originalQuestionCount?: number;
    originalSentenceCoverage?: number;
    originalStimulusCount?: number;
    manuscriptPaperCount: number;
    codePaperCount?: number;
    referencePaperCount: number;
    lecturePaperCount: number;
    totalQuestions: number;
    typeCounts: Record<string, number>;
    totalEvidenceImages: number;
    totalStimulusImages?: number;
    totalSourceFiles?: number;
    revisedSentenceCoverage?: number;
    uniqueDocsCited: number;
  };
  documents: OpenableDocument[];
  sourceFiles?: OpenableSourceFile[];
  gdutLibraryCatalog: {
    portalUrl: string;
    checkedAt: string;
    loginEntryUrl?: string;
    loginNote: string;
    books: LibraryCatalogBook[];
  };
  papers: StudyPaper[];
  proofChains: ProofChain[];
  questions: StudyQuestion[];
}

export interface PdfDrawerTarget {
  docCode: string;
  docTitle: string;
  pdfUrl: string;
  page: number;
  totalPages: number;
  quote?: string;
  whyRelevant?: string;
  sourceKind?: PaperGroup;
}

export interface CodeDrawerTarget {
  filePath: string;
  fileTitle: string;
  language: string;
  url: string;
  startLine?: number;
  endLine?: number;
  highlightLines?: number[];
  whyRelevant?: string;
}

export type SelfRating = 'mastered' | 'fuzzy' | 'missed';

export interface AttemptRecord {
  ts: number;
  mode: 'instant' | 'exam';
  round?: number;
  selected?: string[];
  isCorrect?: boolean;
  selfRating?: SelfRating;
}

export interface PaperSubmission {
  id: string;
  paperId: number;
  paperCode: string;
  paperTitle: string;
  round: number;
  ts: number;
  totalQuestions: number;
  objectiveCorrect: number;
  objectiveTotal: number;
  openMastered: number;
  openRated: number;
  accuracyPct: number;
  elapsedSec?: number;
  wrongQuestionIds: string[];
}

export interface ResumePointer {
  paperId: number;
  paperCode: string;
  paperTitle: string;
  questionIdx: number;
  ts: number;
}

export interface PracticeState {
  doneKeys: Record<string, boolean>;
  bookmarkedKeys: Record<string, boolean>;
  selectedOptions: Record<string, string[]>;
  submittedKeys: Record<string, boolean>;
  selfNotes: Record<string, string>;
  selfDrafts: Record<string, string>;
  selfRatings: Record<string, SelfRating>;
  srsNextDue: Record<string, number>;
  srsStreak: Record<string, number>;
  attemptHistory: Record<string, AttemptRecord[]>;
  paperRounds: Record<string, number>;
  paperSubmissions: PaperSubmission[];
  lastResume?: ResumePointer;
}

export type AppView = 'original' | 'extended' | 'proofmap' | 'library';
