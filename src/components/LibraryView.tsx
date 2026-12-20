import { useMemo, useState } from 'react';
import { ArrowUpRight, BookMarked, BookOpenCheck, ExternalLink, FileText, Library } from 'lucide-react';
import type { OpenableDocument, PaperGroup, PracticeState, StudyDataset } from '../types/study';

interface LibraryViewProps {
  dataset: StudyDataset;
  practice: PracticeState;
  onSelectPaper: (paperId: number) => void;
  onOpenDocument: (doc: OpenableDocument, page?: number) => void;
}

export function LibraryView({
  dataset,
  practice,
  onSelectPaper,
  onOpenDocument,
}: LibraryViewProps) {
  const [groupFilter, setGroupFilter] = useState<'all' | PaperGroup>('all');
  const [query, setQuery] = useState('');

  const filteredDocs = useMemo(() => {
    const kw = query.trim().toLowerCase();
    return dataset.documents.filter((d) => {
      if (groupFilter !== 'all' && d.group !== groupFilter) return false;
      if (!kw) return true;
      return (
        d.docCode.toLowerCase().includes(kw) ||
        d.title.toLowerCase().includes(kw) ||
        d.authors.toLowerCase().includes(kw) ||
        d.venue.toLowerCase().includes(kw) ||
        d.sourceNote.toLowerCase().includes(kw)
      );
    });
  }, [dataset.documents, groupFilter, query]);

  const filteredPapers = useMemo(() => {
    const kw = query.trim().toLowerCase();
    return dataset.papers.filter((p) => {
      if (groupFilter !== 'all' && p.group !== groupFilter) return false;
      if (!kw) return true;
      return (
        p.code.toLowerCase().includes(kw) ||
        p.title.toLowerCase().includes(kw) ||
        p.subtitle.toLowerCase().includes(kw) ||
        p.authors.toLowerCase().includes(kw) ||
        p.venue.toLowerCase().includes(kw)
      );
    });
  }, [dataset.papers, groupFilter, query]);

  const catalog = dataset.gdutLibraryCatalog;

  return (
    <div className="library-layout">
      <section className="panel proofmap-hero">
        <div className="proofmap-hero__head">
          <Library size={18} aria-hidden="true" />
          <h1>全部 {dataset.documents.length} 份站内原件库与 {dataset.papers.length} 套精研题库索引</h1>
        </div>
        <p className="proofmap-hero__desc">
          站内完整收录主论文初稿与高亮佐证报告 2 份、本地核心参考文献 7 篇以及合法公开的经典教材章节与方法原典讲义 7 份。所有原件均可在站内直接翻页阅读、缩放并定位至具体出题页。
        </p>

        <div className="library-controls">
          <div className="chip-row" role="tablist" aria-label="按原件类别筛选">
            {(
              [
                { id: 'all', label: `全部 ${dataset.documents.length} 份` },
                { id: 'manuscript', label: '主论文与报告' },
                { id: 'reference', label: '本地核心文献 7 篇' },
                { id: 'lecture', label: '公开教材与讲义 7 份' },
              ] as Array<{ id: 'all' | PaperGroup; label: string }>
            ).map((item) => (
              <button
                key={item.id}
                type="button"
                role="tab"
                aria-selected={groupFilter === item.id}
                className={groupFilter === item.id ? 'filter-chip filter-chip--active' : 'filter-chip'}
                onClick={() => setGroupFilter(item.id)}
              >
                {item.label}
              </button>
            ))}
          </div>

          <input
            type="search"
            className="search-input library-search"
            placeholder="按编号、作者、期刊、讲义名称或关键词筛选，例如：Callon、Law、Newman、Blondel、李邱荔…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
      </section>

      {/* Openable PDF Documents Shelf */}
      <section className="panel library-table-wrap">
        <div className="library-sec-head">
          <FileText size={15} aria-hidden="true" />
          <h2>站内可打开原件 PDF 台账</h2>
          <span className="meta-chip mono">{filteredDocs.length} 份原件</span>
        </div>
        <table className="ledger-table">
          <thead>
            <tr>
              <th scope="col">编号</th>
              <th scope="col">原件标题与知识定位</th>
              <th scope="col">作者与出处</th>
              <th scope="col" className="num">
                页数 / 体积
              </th>
              <th scope="col">操作</th>
            </tr>
          </thead>
          <tbody>
            {filteredDocs.map((d) => {
              const badgeCls =
                d.group === 'manuscript'
                  ? 'source-pill source-pill--main'
                  : d.group === 'lecture'
                    ? 'source-pill source-pill--lecture'
                    : 'source-pill source-pill--ref';
              return (
                <tr key={d.docCode}>
                  <td>
                    <span className={`${badgeCls} mono`}>{d.docCode}</span>
                  </td>
                  <td>
                    <div className="lib-title">{d.title}</div>
                    <div className="lib-sub">{d.sourceNote}</div>
                  </td>
                  <td>
                    <div className="lib-author">{d.authors}</div>
                    <div className="lib-venue mono">{d.venue}</div>
                  </td>
                  <td className="num mono">
                    {d.totalPages} 页
                    <div className="lib-sub">{d.sizeKb} KB</div>
                  </td>
                  <td>
                    <div className="lib-actions">
                      <button
                        type="button"
                        className="btn btn--primary btn--xs"
                        onClick={() => onOpenDocument(d, 1)}
                      >
                        <FileText size={12} aria-hidden="true" />
                        <span>站内阅读</span>
                      </button>
                      {d.paperIds.length > 0 && (
                        <button
                          type="button"
                          className="btn btn--secondary btn--xs"
                          onClick={() => onSelectPaper(d.paperIds[0])}
                        >
                          <BookOpenCheck size={12} aria-hidden="true" />
                          <span>刷对应卷</span>
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>

      {/* GDUT Library Classic Books Catalog */}
      <section className="panel library-table-wrap">
        <div className="library-sec-head">
          <BookMarked size={15} aria-hidden="true" />
          <h2>广东工业大学图书馆经典著作与教材检索核实台账</h2>
          <span className="meta-chip mono">核查时间 {catalog.checkedAt}</span>
          <a
            className="btn btn--secondary btn--xs lib-portal-link"
            href={catalog.loginEntryUrl || catalog.portalUrl}
            target="_blank"
            rel="noreferrer"
          >
            <span>打开广工图书馆检索 / 登录入口</span>
            <ExternalLink size={12} aria-hidden="true" />
          </a>
        </div>
        <p className="library-sec-note">{catalog.loginNote}</p>
        <table className="ledger-table">
          <thead>
            <tr>
              <th scope="col">经典著作与教材</th>
              <th scope="col">对应知识基础</th>
              <th scope="col">检索状态</th>
              <th scope="col">索书号与馆藏 / 电子书说明</th>
              <th scope="col">入口</th>
            </tr>
          </thead>
          <tbody>
            {catalog.books.map((bk, idx) => (
              <tr key={idx}>
                <td>
                  <div className="lib-title">{bk.title}</div>
                  <div className="lib-sub">{bk.author}</div>
                </td>
                <td>{bk.role}</td>
                <td>
                  <span
                    className={
                      bk.status === 'found'
                        ? 'verdict-pill verdict-pill--ok'
                        : bk.status === 'login_required'
                          ? 'verdict-pill verdict-pill--warn'
                          : 'meta-chip'
                    }
                  >
                    {bk.status === 'found'
                      ? '馆藏可查'
                      : bk.status === 'login_required'
                        ? '电子全文需登录'
                        : bk.status === 'not_found'
                          ? '暂未检出'
                          : '待核查'}
                  </span>
                </td>
                <td>
                  {bk.callNumber && <div className="mono lib-title">{bk.callNumber}</div>}
                  {bk.holdings && <div className="lib-sub">{bk.holdings}</div>}
                  {bk.ebookNote && <div className="lib-sub">{bk.ebookNote}</div>}
                </td>
                <td>
                  {bk.url ? (
                    <a className="btn btn--secondary btn--xs" href={bk.url} target="_blank" rel="noreferrer">
                      <span>检索页</span>
                      <ExternalLink size={12} aria-hidden="true" />
                    </a>
                  ) : (
                    <span className="mono lib-sub">暂无直连</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {/* All Papers Table */}
      <section className="panel library-table-wrap">
        <div className="library-sec-head">
          <BookOpenCheck size={15} aria-hidden="true" />
          <h2>全部 {filteredPapers.length} 套专题与文献刷题卷</h2>
        </div>
        <table className="ledger-table">
          <thead>
            <tr>
              <th scope="col">卷号</th>
              <th scope="col">套卷主题</th>
              <th scope="col">对应文献或章节</th>
              <th scope="col" className="num">
                题量
              </th>
              <th scope="col" className="num">
                进度
              </th>
              <th scope="col">操作</th>
            </tr>
          </thead>
          <tbody>
            {filteredPapers.map((p) => {
              const done = p.questionIds.filter((id) => practice.doneKeys[id]).length;
              const pct = Math.round((done / Math.max(1, p.questionCount)) * 100);
              return (
                <tr key={p.id}>
                  <td>
                    <span className="paper-card__code mono">{p.code}</span>
                  </td>
                  <td>
                    <div className="lib-title">{p.title}</div>
                    <div className="lib-sub">{p.subtitle}</div>
                  </td>
                  <td>
                    <div className="lib-author">{p.authors}</div>
                    <div className="lib-venue mono">
                      {p.venue} / {p.totalPages}p
                    </div>
                  </td>
                  <td className="num mono">
                    {p.questionCount} 题
                    <div className="lib-sub">
                      选{p.mcqCount} / 解{p.openCount}
                    </div>
                  </td>
                  <td className="num mono">
                    {done}/{p.questionCount}
                    <div className="lib-sub">{pct}%</div>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="btn btn--primary btn--xs"
                      onClick={() => onSelectPaper(p.id)}
                    >
                      <BookOpenCheck size={12} aria-hidden="true" />
                      <span>进入刷题</span>
                      <ArrowUpRight size={12} aria-hidden="true" />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
    </div>
  );
}
