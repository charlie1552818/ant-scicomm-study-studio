# -*- coding: utf-8 -*-
r"""
研究报告版同源构建脚本（无绿字正式同步版）：
- 读取统一信源 manuscript_content.py、manuscript_refs_and_tables.py 与 evidence_manifest.json；
- 彻底移除松黛绿增补文字、绿色引注与绿色附录 B；
- 正文凡出现文献引用的段落后，紧跟展示对应的本地浏览器归档 PDF 原件黄色高亮完整上下文佐证截图（逐篇核验）；
- 按新重构章节结构生成 build/latex/report/sections/*.tex：
  00_abstract / 01_introduction / 02_literature_theory / 03_methodology /
  04_translation_mechanism (3.1 关系转译 + 3.2 知识转译) /
  05_collaborative_features (4.1-4.3 协同特征) /
  06_optimization_and_conclusion (5 仅一级标题占位) /
  07_references / 08_appendix (附表 A1 46 项索引)
"""

import importlib.util
import json
import pathlib
import re
import sys

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from manuscript_refs_and_tables import BASE_DIR, REF_DB, build_all_tables
from manuscript_content import BLOCKS, METADATA

spec = importlib.util.spec_from_file_location("b04", SCRIPT_DIR / "04_build_latex_and_word.py")
b04 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b04)

CITE_RE = b04.CITE_RE
extract_citation_order = b04.extract_citation_order
tex_escape = b04.tex_escape
render_para_tex = b04.render_para_tex

REPORT_DIR = BASE_DIR / "build" / "latex" / "report"
SEC_DIR = REPORT_DIR / "sections"
EVID_DIR = REPORT_DIR / "figures" / "evidence"
SEC_DIR.mkdir(parents=True, exist_ok=True)


def extract_body_quote_for_key(raw_para_text, key):
    clauses = [c.strip() for c in re.split(r"(?<=[。；])", raw_para_text) if c.strip()]
    target_clause = None
    key_pat = re.compile(rf"@{re.escape(key)}\b")
    for cl in clauses:
        if key_pat.search(cl):
            target_clause = cl
            break
    if not target_clause:
        target_clause = raw_para_text
    quote = CITE_RE.sub("", target_clause).strip().rstrip("；，、")
    if not quote.endswith("。"):
        quote += "。"
    return quote


def make_report_table(tbl, label_key):
    ncols = len(tbl["headers"])
    col_specs = []
    for w, al in zip(tbl["widths"], tbl["aligns"]):
        hsize_val = round(w * ncols, 3)
        align_cmd = r"\centering\arraybackslash" if al == "c" else r"\raggedright\arraybackslash"
        col_specs.append(f">{{\\hsize={hsize_val}\\hsize {align_cmd}}}X")
    spec_str = "@{}" + "".join(col_specs) + "@{}"

    tbl_num = tbl["id"].replace("表", "").replace("附", "").strip()
    fsize = r"\fontsize{7.4bp}{10.0bp}\selectfont" if ncols >= 9 else r"\fontsize{8.0bp}{10.8bp}\selectfont"
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        f"\\renewcommand{{\\thetable}}{{{tbl_num}}}",
        f"\\caption{{{tex_escape(tbl['title'])}}}\\label{{tab:{label_key}}}",
        fsize,
        r"\setlength{\tabcolsep}{2.2pt}",
        r"\renewcommand{\arraystretch}{1.08}",
        f"\\begin{{tabularx}}{{\\linewidth}}{{{spec_str}}}",
        r"\toprule",
        " & ".join(f"\\textbf{{{tex_escape(h)}}}" for h in tbl["headers"]) + r" \\",
        r"\midrule",
    ]
    for ri, row in enumerate(tbl["rows"]):
        is_total = (label_key in ("T2", "T9") and ri == len(tbl["rows"]) - 1)
        if is_total:
            lines.append(r"\midrule")
            lines.append(" & ".join(f"\\textbf{{{tex_escape(c)}}}" for c in row) + r" \\")
        else:
            lines.append(" & ".join(tex_escape(c) for c in row) + r" \\")
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabularx}")
    if tbl.get("note"):
        lines.append(f"\\tabnote{{{tex_escape(tbl['note'])}}}")
    lines.append(r"\end{table}")
    return "\n".join(lines)


# 同一文献在不同章节或语境支撑不同术语与论点时，精确映射对应的原文高亮截图
def resolve_evid_key(sec_label, raw_para_text, key):
    if key == "aka2025":
        if any(w in raw_para_text for w in ("问题呈现", "表征", "四个阶段", "利益赋予")):
            return "ev_aka2025_tr"
        return "ev_aka2025"
    if key == "callon1986":
        if sec_label in ("文献与理论部分", "转译机制部分"):
            return "ev_callon1986_tr"
        return "ev_callon1986_ev"
    if key == "neal2022":
        if "高网络密度" in raw_para_text or "高密度" in raw_para_text:
            return "ev_neal2022_density"
        if "最大连通子图" in raw_para_text or "连通分支" in raw_para_text:
            return "ev_neal2022_comp"
        if "多重比较" in raw_para_text or "校正后" in raw_para_text:
            return "ev_neal2022_mtc"
        return "ev_neal2022"
    if key == "strona2014":
        if "Curveball" in raw_para_text:
            return "ev_strona2014"
        return "ev_strona2014_mod"
    return REF_DB[key].get("evid_key")


def make_evidence_block(raw_para_text, cite_keys, evid_manifest, group_title, evid_label, sec_label="", used_evids=None):
    present = []
    for k in cite_keys:
        ek = resolve_evid_key(sec_label, raw_para_text, k)
        assert ek and ek in evid_manifest, f"Missing evidence crop for: {k} -> {ek}"
        if used_evids is not None:
            used_evids.add(ek)
        quote = extract_body_quote_for_key(raw_para_text, k)
        present.append((k, evid_manifest[ek], quote))

    out = []
    letters = "abcdefghijklmnopqrstuvwxyz"
    n = len(present)
    cite_all = ",".join(k for k, _, _ in present)
    cap_full = f"{tex_escape(group_title)}\\cite{{{cite_all}}}。"

    i = 0
    while i < n:
        rem = n - i
        if rem == 1:
            k, info, qt = present[i]
            sub = f"文献\\,\\cite{{{k}}}\\,第\\,{info['page']}\\,页，对应正文：“{tex_escape(qt)}”"
            out.append(f"\\evidsinglecap{{0.62}}{{{letters[i]}}}{{{info['png']}}}{{{sub}}}{{{cap_full}}}{{{evid_label}}}")
            i += 1
        elif rem == 2:
            (k1, i1, q1), (k2, i2, q2) = present[i], present[i + 1]
            s1 = f"文献\\,\\cite{{{k1}}}\\,第\\,{i1['page']}\\,页，对应正文：“{tex_escape(q1)}”"
            s2 = f"文献\\,\\cite{{{k2}}}\\,第\\,{i2['page']}\\,页，对应正文：“{tex_escape(q2)}”"
            out.append(f"\\evidpaircap{{{letters[i]}}}{{{i1['png']}}}{{{s1}}}{{{letters[i+1]}}}{{{i2['png']}}}{{{s2}}}{{{cap_full}}}{{{evid_label}}}")
            i += 2
        else:
            (k1, i1, q1), (k2, i2, q2) = present[i], present[i + 1]
            s1 = f"文献\\,\\cite{{{k1}}}\\,第\\,{i1['page']}\\,页，对应正文：“{tex_escape(q1)}”"
            s2 = f"文献\\,\\cite{{{k2}}}\\,第\\,{i2['page']}\\,页，对应正文：“{tex_escape(q2)}”"
            out.append(f"\\evidpair{{{letters[i]}}}{{{i1['png']}}}{{{s1}}}{{{letters[i+1]}}}{{{i2['png']}}}{{{s2}}}")
            i += 2
    return "\n".join(out)


def write_section(fname, content):
    p = SEC_DIR / fname
    p.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"  Wrote sections/{fname}")


def main():
    # Clean stale old section files first
    for stale in ("04_empirical_results.tex", "05_mechanism_and_paths.tex", "06_conclusion.tex"):
        sp = SEC_DIR / stale
        if sp.exists():
            sp.unlink()

    cite_order, _ = extract_citation_order(BLOCKS)
    tables = build_all_tables()
    evid_manifest = json.loads((EVID_DIR / "evidence_manifest.json").read_text(encoding="utf-8"))

    # 1. Abstract
    sec00 = f"""\\noindent{{\\color{{TitleBlue}}\\cjksemibold 摘要：}}{tex_escape(METADATA['abstract_cn'])}

\\noindent{{\\color{{TitleBlue}}\\cjksemibold 关键词：}}{tex_escape(METADATA['keywords_cn'])}

\\noindent{{\\color{{TitleBlue}}\\cjksemibold 中图分类号：}}{tex_escape(METADATA['clc'])}\\qquad{{\\color{{TitleBlue}}\\cjksemibold 文献标志码：}}{tex_escape(METADATA['doccode'])}

\\vspace{{0.3em}}
\\noindent{{\\small\\color{{TitleBlue}}\\helvbold Abstract: }}{{\\small\\helvfont {tex_escape(METADATA['abstract_en'])}}}

\\noindent{{\\small\\color{{TitleBlue}}\\helvbold Key words: }}{{\\small\\helvfont {tex_escape(METADATA['keywords_en'])}}}"""
    write_section("00_abstract.tex", sec00)

    # 2. Partition BLOCKS cleanly into modular sections
    sec_buckets = {"0": [], "1": [], "2": [], "3": [], "4": [], "5": []}
    cur_bucket = "0"
    for blk in BLOCKS:
        tp = blk["type"]
        if tp == "appendix_heading":
            break
        if tp == "section":
            cur_bucket = blk["num"]
        sec_buckets[cur_bucket].append(blk)

    evid_seq = 0
    fig_seq = 0
    shown_evid_keys = set()
    used_evid_crops = set()

    def render_bucket(blks, sec_label_cn, is_intro=False):
        nonlocal evid_seq, fig_seq
        lines = []
        para_idx = 0
        for blk in blks:
            tp = blk["type"]
            if tp == "section":
                lines.append(r"\sectionsep")
                if is_intro:
                    lines.append(r"\section*{引言}")
                    lines.append(r"\addcontentsline{toc}{section}{引言}")
                else:
                    lines.append(f"\\section{{{tex_escape(blk['title'])}}}")
                lines.append("")
            elif tp == "subsection":
                lines.append(f"\\subsection{{{tex_escape(blk['title'])}}}")
                lines.append("")
            elif tp == "para":
                para_idx += 1
                lines.append(render_para_tex(blk["text"]))
                lines.append("")
                p_keys = []
                for m in CITE_RE.finditer(blk["text"]):
                    for k in [x.strip().lstrip("@") for x in m.group(1).split(";")]:
                        if k not in p_keys:
                            p_keys.append(k)
                # 凡存在文献引用的段落，紧跟其对应的集中高亮佐证截图
                if p_keys:
                    evid_seq += 1
                    for k in p_keys:
                        shown_evid_keys.add(k)
                    grp_title = f"{sec_label_cn}第{para_idx}段引用文献原文高亮佐证"
                    lines.append(make_evidence_block(
                        blk["text"], p_keys, evid_manifest,
                        grp_title, f"evid:grp{evid_seq}", sec_label_cn, used_evids=used_evid_crops
                    ))
                    lines.append("")
            elif tp == "table":
                lines.append(make_report_table(tables[blk["key"]], blk["key"]))
                lines.append("")
            elif tp == "figure":
                fig_seq += 1
                lines.append(r"\begin{figure}[htbp]")
                lines.append(r"\centering")
                lines.append(f"\\includegraphics[width=0.96\\linewidth]{{figures/{blk['file']}}}")
                lines.append(f"\\caption{{{tex_escape(blk['caption'])}}}\\label{{fig:fig{fig_seq}}}")
                if blk.get("note"):
                    lines.append(f"\\tabnote{{{tex_escape(blk['note'])}}}")
                lines.append(r"\end{figure}")
                lines.append("")
        return "\n".join(lines)

    write_section("01_introduction.tex", render_bucket(sec_buckets["0"], "引言", is_intro=True))
    write_section("02_literature_theory.tex", render_bucket(sec_buckets["1"], "文献与理论部分"))
    write_section("03_methodology.tex", render_bucket(sec_buckets["2"], "研究设计与方法部分"))
    write_section("04_translation_mechanism.tex", render_bucket(sec_buckets["3"], "转译机制部分"))
    write_section("05_collaborative_features.tex", render_bucket(sec_buckets["4"], "协同特征部分"))
    write_section("06_optimization_and_conclusion.tex", render_bucket(sec_buckets["5"], "优化路径部分"))

    missing_evid = [k for k in cite_order if k not in shown_evid_keys]
    assert not missing_evid, f"Cited refs without body evidence figure: {missing_evid}"
    unused_crops = sorted(set(evid_manifest.keys()) - used_evid_crops)
    assert not unused_crops, f"Evidence crops not embedded in report: {unused_crops}"

    # 3. References (strictly verified original local PDFs, clean black styling)
    ref_lines = [r"\sectionsep", r"\begin{thebibliography}{" + str(len(cite_order)) + "}"]
    for k in cite_order:
        ref_lines.append(f"\\bibitem{{{k}}} {tex_escape(REF_DB[k]['bib'])}")
    ref_lines.append(r"\end{thebibliography}")
    write_section("07_references.tex", "\n".join(ref_lines))

    # 4. Appendix A (46-project clean longtable; NO Appendix B!)
    a1 = tables["A1"]
    app_lines = [
        r"\clearpage",
        r"\sectionsep",
        r"\section*{附录 A\quad 46 项高校科技传播项目编码与资料索引}",
        r"\addcontentsline{toc}{section}{附录 A：46 项高校科技传播项目编码与资料索引}",
        "",
        r"附录按项目编号依次汇总粤港澳大湾区11所高校46项科技传播项目的地区与高校类型、观测年份与持续年数权重、项目名称、可确认编码特征及动员的非人行动者类别。全部46份官网原始网页档案、自动化文本分析表与网络连边矩阵均完整留存于配套数据目录，可供逐项复核。",
        "",
        r"{\fontsize{7.8bp}{10.6bp}\selectfont\cjkxihei",
        r"\setlength{\tabcolsep}{2.4pt}",
        r"\renewcommand{\arraystretch}{1.04}\setlength{\LTpost}{2pt}",
        r"\begin{longtable}{@{}c l c c p{4.2cm} p{2.9cm} c@{}}",
        r"\caption*{{\fontsize{11.5}{15}\selectfont\color{TitleBlue}\helvbold\cjktabfont 附表\,A1\quad 粤港澳大湾区11所高校46项公开科技传播项目编码信息索引}}\\",
        r"\toprule",
        r"\textbf{编号} & \textbf{高校} & \textbf{地区与类型} & \textbf{年份与权} & \textbf{科普项目名称} & \textbf{可确认特征} & \textbf{非人载体} \\",
        r"\midrule",
        r"\endfirsthead",
        r"\multicolumn{7}{@{}l}{{\small\color{NoteGray}续附表\,A1}}\\",
        r"\toprule",
        r"\textbf{编号} & \textbf{高校} & \textbf{地区与类型} & \textbf{年份与权} & \textbf{科普项目名称} & \textbf{可确认特征} & \textbf{非人载体} \\",
        r"\midrule",
        r"\endhead",
        r"\bottomrule",
        r"\endfoot",
    ]
    for r in a1["rows"]:
        app_lines.append(" & ".join(tex_escape(c) for c in r) + r" \\")
    app_lines.extend([
        r"\end{longtable}}",
        f"\\tabnote{{{tex_escape(a1['note'])}}}",
    ])
    write_section("08_appendix.tex", "\n".join(app_lines))
    print(f"Report sections generated cleanly: {evid_seq} citation-paragraph evidence groups covering {len(shown_evid_keys)}/{len(REF_DB)} local PDFs, zero green text, zero Appendix B.")


if __name__ == "__main__":
    main()
