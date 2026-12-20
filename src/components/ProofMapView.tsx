import { ArrowUpRight, CheckCircle2, FileText, GitBranch } from 'lucide-react';
import type { OpenableDocument, PracticeState, StudyDataset } from '../types/study';

interface ProofMapViewProps {
  dataset: StudyDataset;
  practice: PracticeState;
  onJumpQuestion: (qid: string) => void;
  onOpenDocument: (doc: OpenableDocument, page?: number) => void;
}

export function ProofMapView({
  dataset,
  practice,
  onJumpQuestion,
  onOpenDocument,
}: ProofMapViewProps) {
  const qById = Object.fromEntries(dataset.questions.map((q) => [q.id, q]));
  const docByCode = Object.fromEntries(dataset.documents.map((d) => [d.docCode, d]));

  return (
    <div className="proofmap-layout">
      <section className="panel proofmap-hero">
        <div className="proofmap-hero__head">
          <GitBranch size={18} aria-hidden="true" />
          <h1>论文推导链、核心公式小步骤与待测补充问题导览</h1>
        </div>
        <p className="proofmap-hero__desc">
          将粤港澳大湾区高校科技传播行动者网络论文初稿与高亮佐证报告中的理论拆解、46 项样本编码、人与非人加权图投影、全局效率与 Louvain 模块度推导、双向剥离消融，以及当前尚待测量与补充的研究诊断按依赖顺序拆解为独立题目。点击题号直达对应练习卡片，点击页码可在站内打开对应原件。
        </p>
      </section>

      <div className="chain-list">
        {dataset.proofChains.map((chain) => {
          const allIds = chain.nodes.flatMap((n) => n.questionIds);
          const done = allIds.filter((id) => practice.doneKeys[id]).length;
          const pct = Math.round((done / Math.max(1, allIds.length)) * 100);

          return (
            <section key={chain.id} className="panel panel--framed chain-card">
              <header className="chain-card__head">
                <div className="chain-card__badges">
                  <span className="chain-code mono">{chain.code}</span>
                  <span className="meta-chip mono">
                    已练 {done} / {allIds.length} 题，完成度 {pct}%
                  </span>
                </div>
                <h2 className="chain-card__title">{chain.title}</h2>
                <p className="chain-card__summary">{chain.summary}</p>
              </header>

              <div className="chain-nodes">
                {chain.nodes.map((node, idx) => {
                  const nodeDone = node.questionIds.filter((id) => practice.doneKeys[id]).length;
                  const targetDoc = docByCode[node.docCode];
                  return (
                    <div key={`${chain.id}-${idx}`} className="chain-node">
                      <div className="chain-node__top">
                        <span className="chain-node__step mono">
                          STEP {String(idx + 1).padStart(2, '0')}
                        </span>
                        <strong className="chain-node__label">{node.label}</strong>
                        <span className="chain-node__stat mono">
                          {nodeDone}/{node.questionIds.length} 题，{node.docCode} p.{node.page}
                        </span>
                        {targetDoc && (
                          <button
                            type="button"
                            className="btn btn--quiet btn--xs"
                            onClick={() => onOpenDocument(targetDoc, node.page)}
                          >
                            <FileText size={12} aria-hidden="true" />
                            <span>打开原页</span>
                          </button>
                        )}
                      </div>

                      <div className="chain-node__pills">
                        {node.questionIds.map((qid) => {
                          const q = qById[qid];
                          if (!q) return null;
                          const isDone = Boolean(practice.doneKeys[qid]);
                          return (
                            <button
                              key={qid}
                              type="button"
                              className={isDone ? 'q-pill q-pill--done' : 'q-pill'}
                              onClick={() => onJumpQuestion(qid)}
                              title={q.title}
                            >
                              {isDone && <CheckCircle2 size={12} aria-hidden="true" />}
                              <span className="mono">{qid}</span>
                              <span className="q-pill__type">{q.type}</span>
                              <span className="q-pill__title">{q.title}</span>
                              <ArrowUpRight size={12} aria-hidden="true" />
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}
