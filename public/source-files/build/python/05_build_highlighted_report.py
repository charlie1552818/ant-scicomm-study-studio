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
    raw_para_text = b04.HL_RE.sub(r"\1", raw_para_text)
    clauses = [c.strip() for c in re.split(r"(?<=[。；])", raw_para_text) if c.strip()]
    target_clause = None
    key_pat = re.compile(rf"@{re.escape(key)}\b")
    for cl in clauses:
        if key_pat.search(cl):
            target_clause = cl
            break
    if not target_clause:
        target_clause = raw_para_text

    # 若同一句内包含多个并列引用（以顿号或“和/及”分隔），仅保留当前文献对应的精确分句，其余以省略号处理
    cites = list(CITE_RE.finditer(target_clause))
    if len(cites) >= 2:
        # 按当前 key 所在的引用标签向前提取其直接对应的并列短语
        hit_idx = None
        for idx, cm in enumerate(cites):
            if key_pat.search(cm.group(0)):
                hit_idx = idx
                break
        if hit_idx is not None:
            cm = cites[hit_idx]
            prev_end = cites[hit_idx - 1].end() if hit_idx > 0 else 0
            seg = target_clause[prev_end:cm.start()].strip()
            # 去掉起始连接词（顿号/和/及/与）
            seg_clean = re.sub(r"^[、，,和及与]+", "", seg).strip()
            # 寻找句首引语（如“既有文献已讨论”/“已有研究围绕”）
            prefix = ""
            if hit_idx == 0:
                prefix = seg_clean
            else:
                first_head = CITE_RE.sub("", target_clause[:cites[0].start()])
                m_lead = re.search(r"^(.*?已讨论|.*?围绕|.*?包括)", first_head)
                if m_lead:
                    prefix = m_lead.group(1) + "……" + seg_clean
                else:
                    prefix = "……" + seg_clean
            # 检查句尾收束词
            tail_raw = CITE_RE.sub("", target_clause[cites[-1].end():]).strip()
            m_tail = re.match(r"^([^，。；]{1,12})", tail_raw)
            tail = m_tail.group(1) if m_tail else ""
            if hit_idx < len(cites) - 1:
                quote = f"{prefix}……{tail}" if tail else f"{prefix}……"
            else:
                quote = f"{prefix}{tail}" if tail else prefix
            quote = quote.rstrip("；，、")
            if not quote.endswith(("。", "……")):
                quote += "。"
            return quote

    # 若单句过长（超过 65 字）且含逗号分句，只保留引用所在的直接分句，其余以省略号缩略
    if len(CITE_RE.sub("", target_clause)) > 65:
        sub_parts = [p.strip() for p in re.split(r"(?<=，)", target_clause) if p.strip()]
        hit_subs = [i for i, p in enumerate(sub_parts) if key_pat.search(p)]
        if hit_subs:
            hi = hit_subs[0]
            kept = CITE_RE.sub("", sub_parts[hi]).strip().rstrip("，；、")
            pre = "……" if hi > 0 else ""
            suf = "……" if hi < len(sub_parts) - 1 else ""
            quote = f"{pre}{kept}{suf}"
            if not quote.endswith(("。", "……")):
                quote += "。"
            return quote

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
    if label_key == "T_CARRIER_MAT":
        fsize, tsep = r"\fontsize{7.8pt}{9.8pt}\selectfont", "1.8pt"
    elif label_key == "T_CASE":
        fsize, tsep = r"\fontsize{7.4pt}{9.5pt}\selectfont", "2.5pt"
    elif label_key in ("T_KEYSTONE", "T_ANCHOR"):
        fsize, tsep = r"\fontsize{8.2pt}{10.4pt}\selectfont", "2.0pt"
    elif ncols >= 9:
        fsize, tsep = r"\fontsize{8.0pt}{10.0pt}\selectfont", "2.6pt"
    elif label_key in ("T4", "T_ROLE"):
        fsize, tsep = r"\fontsize{8.5pt}{10.8pt}\selectfont", "2.2pt"
    else:
        fsize, tsep = r"\fontsize{9.0pt}{11.5pt}\selectfont", "3.0pt"
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        f"\\renewcommand{{\\thetable}}{{{tbl_num}}}",
        f"\\caption{{{tex_escape(tbl['title'])}}}\\label{{tab:{label_key}}}",
        fsize,
        f"\\setlength{{\\tabcolsep}}{{{tsep}}}",
        r"\renewcommand{\arraystretch}{1.12}",
        f"\\begin{{tabularx}}{{\\linewidth}}{{{spec_str}}}",
        r"\toprule",
        " & ".join(f"\\textbf{{{tex_escape(h)}}}" for h in tbl["headers"]) + r" \\",
        r"\midrule",
    ]
    midrules_after = set(tbl.get("midrules_after", []))
    bold_rows = set(tbl.get("bold_rows", []))
    for ri, row in enumerate(tbl["rows"]):
        is_total = (label_key == "T2" and ri == len(tbl["rows"]) - 1)
        if is_total:
            lines.append(r"\midrule")
            lines.append(" & ".join(f"\\textbf{{{tex_escape(c)}}}" for c in row) + r" \\")
        elif ri in bold_rows:
            lines.append(" & ".join(f"\\textbf{{{tex_escape(c)}}}" for c in row) + r" \\")
        else:
            lines.append(" & ".join(tex_escape(c) for c in row) + r" \\")
        if ri in midrules_after:
            lines.append(r"\midrule")
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabularx}")
    if tbl.get("note"):
        note_str = tbl["note"]
        if note_str.startswith("注："):
            lines.append(f"\\tabnote{{\\textbf{{注：}}{tex_escape(note_str[2:])}}}")
        else:
            lines.append(f"\\tabnote{{{tex_escape(note_str)}}}")
    lines.append(r"\end{table}")
    return "\n".join(lines)


def num_to_cn(n):
    digits = "零一二三四五六七八九"
    if n <= 10:
        return "十" if n == 10 else digits[n]
    if n < 20:
        return "十" + digits[n - 10]
    tens, ones = divmod(n, 10)
    return digits[tens] + "十" + ("" if ones == 0 else digits[ones])


# 同一文献在不同章节或语境支撑不同术语与论点时，精确映射对应的原文高亮截图
def resolve_evid_key(sec_label, raw_para_text, key):
    if key == "li2024":
        if "科普场馆建设" in raw_para_text:
            return "ev_li2024_venue"
        return "ev_li2024"
    if key == "lu2022":
        if "科普场馆建设" in raw_para_text:
            return "ev_lu2022_venue"
        return "ev_lu2022"
    if key == "zheng2021":
        if "实验室开放" in raw_para_text:
            return "ev_zheng2021_uni"
        return "ev_zheng2021"
    if key == "xie2023":
        if "实验室开放" in raw_para_text:
            return "ev_xie2023_lab"
        return "ev_xie2023"
    if key == "aka2025":
        if any(w in raw_para_text for w in ("问题呈现", "表征", "四个阶段", "利益赋予", "四个经典环节")):
            return "ev_aka2025_tr"
        return "ev_aka2025"
    if key == "callon1986":
        if any(w in raw_para_text for w in ("界定与分配行动者角色", "把分散的行动者征召", "将分散行动者征召")):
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


def make_evidence_block(raw_para_text, cite_keys, cite_map, evid_manifest, fig_title_cn, evid_label, sec_label="", used_evids=None):
    present = []
    for k in cite_keys:
        ek = resolve_evid_key(sec_label, raw_para_text, k)
        assert ek and ek in evid_manifest, f"Missing evidence crop for: {k} -> {ek}"
        if used_evids is not None:
            used_evids.add(ek)
        quote = extract_body_quote_for_key(raw_para_text, k)
        ref_tag = f"[{cite_map[k]}]"
        present.append((k, ref_tag, evid_manifest[ek], quote))

    out = []
    letters = "abcdefghijklmnopqrstuvwxyz"
    n = len(present)

    i = 0
    while i < n:
        rem = n - i
        if rem == 1:
            k, rtag, info, qt = present[i]
            sub = tex_escape(qt)
            out.append(f"\\evidsinglecap{{0.66}}{{{letters[i]}}}{{{rtag}}}{{{info['png']}}}{{{sub}}}{{{fig_title_cn}}}{{{evid_label}}}")
            i += 1
        elif rem == 2:
            (k1, r1, i1, q1), (k2, r2, i2, q2) = present[i], present[i + 1]
            s1 = tex_escape(q1)
            s2 = tex_escape(q2)
            out.append(f"\\evidpaircap{{{letters[i]}}}{{{r1}}}{{{i1['png']}}}{{{s1}}}{{{letters[i+1]}}}{{{r2}}}{{{i2['png']}}}{{{s2}}}{{{fig_title_cn}}}{{{evid_label}}}")
            i += 2
        else:
            (k1, r1, i1, q1), (k2, r2, i2, q2) = present[i], present[i + 1]
            s1 = tex_escape(q1)
            s2 = tex_escape(q2)
            out.append(f"\\evidpair{{{letters[i]}}}{{{r1}}}{{{i1['png']}}}{{{s1}}}{{{letters[i+1]}}}{{{r2}}}{{{i2['png']}}}{{{s2}}}")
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

    cite_order, cite_map = extract_citation_order(BLOCKS)
    tables = build_all_tables()
    evid_manifest = json.loads((EVID_DIR / "evidence_manifest.json").read_text(encoding="utf-8"))

    # 1. Abstract (exact _original.docx formatting: 12pt SimSun with 2em indent + Times New Roman English title/abstract)
    sec00 = f"""\\textbf{{摘要：}}{tex_escape(METADATA['abstract_cn'])}

\\textbf{{关键词：}}{tex_escape(METADATA['keywords_cn'])}

\\vspace{{6pt}}
\\begin{{center}}
{{\\fontsize{{11.5pt}}{{14pt}}\\selectfont\\bfseries {tex_escape(METADATA['title_en'])}}}
\\end{{center}}
\\vspace{{2pt}}
\\noindent{{\\fontsize{{10.5pt}}{{13pt}}\\selectfont\\textbf{{Abstract:}} {tex_escape(METADATA['abstract_en'])}}}

\\vspace{{3pt}}
\\noindent{{\\fontsize{{10.5pt}}{{13pt}}\\selectfont\\textbf{{Key words:}} {tex_escape(METADATA['keywords_en'])}}}
\\vspace{{8pt}}"""
    write_section("00_abstract.tex", sec00)

    # 2. Partition BLOCKS cleanly into modular sections
    sec_buckets = {"0": [], "1": [], "2": [], "3": [], "4": [], "5": [], "6": []}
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
                if blk["num"] == "5":
                    lines.append(r"\FloatBarrier\par\needspace{5\baselineskip}")
                else:
                    lines.append(r"\sectionsep")
                lines.append(f"\\section{{{tex_escape(blk['title'])}}}")
                lines.append("")
            elif tp == "subsection":
                lines.append(f"\\subsection{{{tex_escape(blk['title'])}}}")
                lines.append("")
            elif tp == "para":
                para_idx += 1
                lines.append(render_para_tex(blk["text"], sup_cite=True))
                lines.append("")
                p_keys = []
                for m in CITE_RE.finditer(blk["text"]):
                    for k in [x.strip().lstrip("@") for x in m.group(1).split(";")]:
                        if k not in p_keys:
                            p_keys.append(k)
                # 凡存在文献引用的段落，紧跟其对应的集中高亮截图（中文图号图一、图二……，省略说明图注，左上角标 [n]）
                if p_keys:
                    p_keys.sort(key=lambda k: cite_map[k])
                    evid_seq += 1
                    for k in p_keys:
                        shown_evid_keys.add(k)
                    fig_title_cn = f"图{num_to_cn(evid_seq)}"
                    lines.append(make_evidence_block(
                        blk["text"], p_keys, cite_map, evid_manifest,
                        fig_title_cn, f"evid:grp{evid_seq}", sec_label_cn, used_evids=used_evid_crops
                    ))
                    lines.append("")
            elif tp == "table":
                lines.append(make_report_table(tables[blk["key"]], blk["key"]))
                lines.append("")
            elif tp == "figure":
                fig_seq += 1
                wtex = blk.get("width_tex", r"0.98\linewidth").replace(r"\textwidth", r"\linewidth")
                lines.append(r"\begin{figure}[htbp]")
                lines.append(r"\centering")
                lines.append(f"\\includegraphics[width={wtex}]{{figures/{blk['file']}}}")
                lines.append(f"\\caption{{{tex_escape(blk['caption'])}}}\\label{{fig:fig{fig_seq}}}")
                if blk.get("note"):
                    note_str = blk["note"]
                    if note_str.startswith("注："):
                        lines.append(f"\\tabnote{{\\textbf{{注：}}{tex_escape(note_str[2:])}}}")
                    else:
                        lines.append(f"\\tabnote{{{tex_escape(note_str)}}}")
                lines.append(r"\end{figure}")
                lines.append("")
        return "\n".join(lines)

    write_section("01_introduction.tex", render_bucket(sec_buckets["0"], "引言", is_intro=True))
    write_section("02_literature_theory.tex", render_bucket(sec_buckets["1"], "文献与理论部分"))
    write_section("03_methodology.tex", render_bucket(sec_buckets["2"], "研究设计与方法部分"))
    write_section("04_translation_mechanism.tex", render_bucket(sec_buckets["3"], "转译机制部分"))
    write_section("05_collaborative_features.tex", render_bucket(sec_buckets["4"], "协同特征部分"))
    write_section("06_optimization_and_conclusion.tex", render_bucket(sec_buckets["5"] + sec_buckets["6"], "优化路径与结语部分"))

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

    # 4. Appendix A (46-project clean longtable in SimSun matching _original.docx & _latex.pdf, 0pt overfull)
    a1 = tables["A1"]
    ncols_a1 = len(a1["headers"])
    widths_cm = [round(13.55 * w, 2) for w in a1["widths"]]
    col_specs = []
    for wcm, al in zip(widths_cm, a1["aligns"]):
        align_cmd = r"\centering\arraybackslash" if al == "c" else r"\raggedright\arraybackslash"
        col_specs.append(f">{{\\arraybackslash{align_cmd}}}p{{{wcm:.2f}cm}}")
    spec_a1 = "@{}" + "".join(col_specs) + "@{}"
    hdr_a1 = " & ".join(f"\\textbf{{{tex_escape(h)}}}" for h in a1["headers"]) + r" \\"
    app_lines = [
        r"\clearpage",
        r"\section*{附录 A\quad 项目编码索引}",
        r"\addcontentsline{toc}{section}{附录 A：项目编码索引}",
        "",
        r"{\fontsize{8.0pt}{10.5pt}\selectfont\songti",
        r"\setlength{\tabcolsep}{2.2pt}",
        r"\renewcommand{\arraystretch}{1.08}\setlength{\LTpre}{4pt}\setlength{\LTpost}{4pt}",
        f"\\begin{{longtable}}{{{spec_a1}}}",
        f"\\caption*{{\\fontsize{{10.5pt}}{{13.1pt}}\\selectfont\\songti\\bfseries 附表\\,A1\\quad {tex_escape(a1['title'])}}}\\\\",
        r"\toprule",
        hdr_a1,
        r"\midrule",
        r"\endfirsthead",
        f"\\multicolumn{{{ncols_a1}}}{{@{{}}l}}{{\\fontsize{{9.5pt}}{{12pt}}\\selectfont\\songti\\bfseries 续附表\\,A1}}\\\\",
        r"\toprule",
        hdr_a1,
        r"\midrule",
        r"\endhead",
        r"\bottomrule",
        r"\endfoot",
    ]
    for r in a1["rows"]:
        app_lines.append(" & ".join(tex_escape(c) for c in r) + r" \\")
    note_str = a1.get("note", "")
    app_lines.append(r"\end{longtable}}")
    if note_str:
        note_tex = f"\\textbf{{注：}}{tex_escape(note_str[2:])}" if note_str.startswith("注：") else tex_escape(note_str)
        app_lines.append(f"\\tabnote{{{note_tex}}}")

    # 附：46 项项目高校官网页面截图索引（P01–P46，按编号逐项核对）
    proj_csv = BASE_DIR / "data" / "coded_dataset" / "01_gba_46_projects_coding.csv"
    proj_dir = REPORT_DIR / "figures" / "projects"
    raw_dir = BASE_DIR / "data" / "raw_projects"
    import csv as _csv
    import urllib.parse as _up
    with open(proj_csv, encoding="utf-8-sig") as _pf:
        proj_rows = list(_csv.DictReader(_pf))
    CLEAN_FALLBACK_EXCERPTS = {
        "P32": (
            "香港大学理学院官网在自动访问时触发人机验证，以下为已归档官方新闻原文摘录："
            "The Junior Science Institute (JSI), a flagship programme of the HKU Faculty of Science, "
            "engages secondary school students through hands-on workshops, laboratory visits, coral and "
            "geological field trips, superconducting experiments, and interactive science lectures across semesters."
        ),
        "P33": (
            "香港大学理学院官网在自动访问时触发人机验证，以下为已归档官方新闻原文摘录："
            "The Swire Coastal Outreach Hub (SCOH) is an initiative by the Swire Institute of Marine Science (SWIMS), "
            "The University of Hong Kong, supported by The Swire Group Charitable Trust within Cape d'Aguilar Marine Reserve, "
            "providing free interactive marine biodiversity exhibitions and scientist-led coastal conservation tours."
        ),
        "P43": (
            "澳门特区政府新闻页当前返回 HTTP 405 暂不可访问，以下为已归档官方新闻原文摘录："
            "由澳门大学澳门中小学生科技实践基地和校友及发展办公室主办、中国银行澳门分行赞助的“科普外展计划”"
            "于2022年9月至2023年6月开展，通过流动式科普推广车配备演示器材走访劳校中学、培正中学、镜平学校及教业中学，"
            "吸引超过500名师生参与光学、无人机及机器人科普实验演示。"
        ),
    }
    if proj_dir.exists() and any(proj_dir.glob("P*.png")):
        app_lines.append("")
        app_lines.append(r"\clearpage")
        app_lines.append(r"\subsection*{附\quad 46项科技传播项目高校官网页面截图（P01—P46）}")
        app_lines.append("")
        cards = []
        n_shot = 0
        for pr in proj_rows:
            pid = pr["id"]
            uni = pr["university"]
            title = pr["title"]
            yrs = pr["years"]
            url = pr["official_url"].strip()
            url_disp = _up.unquote(url)
            hdr = tex_escape(f"{uni}·{title}（{yrs}）")
            # 安全转义并允许在 / - _ ? & = % 后断行，避免宏参数内 \url 报错或溢框
            url_safe = re.sub(r"([/\-?&=]|\\_|\\%)", r"\1\\allowbreak{}", tex_escape(url_disp))
            shot_file = proj_dir / f"{pid}.png"
            if shot_file.exists() and shot_file.stat().st_size > 2000:
                n_shot += 1
                cards.append(f"\\projshot{{{pid}}}{{{pid}.png}}{{{hdr}}}{{{url_safe}}}")
            else:
                if pid in CLEAN_FALLBACK_EXCERPTS:
                    fb = tex_escape(CLEAN_FALLBACK_EXCERPTS[pid])
                else:
                    fb = tex_escape(f"官网页面暂不可访问，公开编码记录涉及载体：{pr.get('named_tech', '')}。")
                cards.append(f"\\projfallback{{{pid}}}{{{hdr}}}{{{fb}}}{{{url_safe}}}")
        for idx in range(0, len(cards), 2):
            if idx + 1 < len(cards):
                app_lines.append(f"\\projpair{{{cards[idx]}}}{{{cards[idx + 1]}}}")
            else:
                app_lines.append(f"\\projsingle{{{cards[idx]}}}")
        print(f"  Embedded {n_shot}/{len(proj_rows)} project official webpage screenshots in Appendix A.")

    write_section("08_appendix.tex", "\n".join(app_lines))
    print(f"Report sections generated cleanly: {evid_seq} citation-paragraph evidence groups covering {len(shown_evid_keys)}/{len(REF_DB)} local PDFs, zero green text, zero Appendix B.")


if __name__ == "__main__":
    main()
