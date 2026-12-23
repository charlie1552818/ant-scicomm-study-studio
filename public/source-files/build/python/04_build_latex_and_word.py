# -*- coding: utf-8 -*-
"""
三稿同源构建与质量审计引擎（学术管理目录正式版）：
1. 对 manuscript_content.py 与全部表格执行全项硬门禁审计：
   - 零防御性表达（而非 / 不是……而是 / 并非 / 并不是）、零拟人禁用词（擅长）、零禁用词（基线）
   - 零小括号 () / （） 与零【】门禁（中文正文、标题、图题、表题、表注全覆盖）
   - 100% 本地浏览器归档 PDF 存在性与零未使用文献门禁（严格仅用 reference/core/ 已归档原件）
   - 零绿色文字门禁（全黑正文字体，彻底清除 PINE_RGB）
2. 按正文首次出现顺序自动生成 GB/T 7714 顺序编码（[1]..[N]）
3. 生成 build/latex/journal/ 双栏《科技管理研究》(stmr.cls) .tex
4. 直接同步生成根目录 Word 工作稿：
   academic management/行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径_word.docx
   （绝不触碰只读的 *_original.docx！）
"""

import argparse
import pathlib
import re
import sys

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

from manuscript_refs_and_tables import BASE_DIR, REF_DB, REF_DIR, build_all_tables
from manuscript_content import BLOCKS, METADATA

OUT_STEM = "行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径"
LATEX_DIR = BASE_DIR / "build" / "latex" / "journal"
FIG_DIR = LATEX_DIR / "figures"
LATEX_DIR.mkdir(parents=True, exist_ok=True)

CITE_RE = re.compile(r"\[@([^\]]+)\]")
P_RE = re.compile(r"(?<![A-Za-z\\])p(?=[=<值])")  # 统计量 p 排斜体
BLACK_RGB = (0x00, 0x00, 0x00)


def extract_citation_order(blocks):
    order = []
    seen = set()
    for blk in blocks:
        if blk["type"] != "para":
            continue
        for m in CITE_RE.finditer(blk["text"]):
            keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
            for k in keys:
                if k not in REF_DB:
                    raise KeyError(f"Unknown citation key: {k}")
                if k not in seen:
                    seen.add(k)
                    order.append(k)
    return order, {k: i + 1 for i, k in enumerate(order)}


def format_num_ranges(nums):
    nums = sorted(set(nums))
    ranges = []
    start = prev = nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
        else:
            ranges.append(f"{start}-{prev}" if prev - start >= 2 else (f"{start},{prev}" if prev == start + 1 else f"{start}"))
            start = prev = n
    ranges.append(f"{start}-{prev}" if prev - start >= 2 else (f"{start},{prev}" if prev == start + 1 else f"{start}"))
    return "[" + ",".join(ranges) + "]"


def run_quality_audits(metadata, blocks, tables, cite_order, strict=False):
    prose_items = [
        ("title_cn", metadata["title_cn"]),
        ("abstract_cn", metadata["abstract_cn"]),
    ]
    for idx, b in enumerate(blocks):
        if b["type"] == "para":
            prose_items.append((f"para#{idx}", b["text"]))
        elif b["type"] in ("section", "subsection", "appendix_heading"):
            prose_items.append((f"{b['type']}#{idx}", b["title"]))
        elif b["type"] == "figure":
            prose_items.append((f"fig_cap#{idx}", b["caption"]))
            if b.get("note"):
                prose_items.append((f"fig_note#{idx}", b["note"]))

    for tk, tbl in tables.items():
        prose_items.append((f"tab_{tk}_title", tbl["title"]))
        if tbl.get("note"):
            prose_items.append((f"tab_{tk}_note", tbl["note"]))

    forbidden_punct_re = re.compile(r"[()（）【】]")
    defensive_re = re.compile(r"而非|不是[^。；，]{0,20}而是|并非|并不是|基线|擅长")
    punct_hits = []
    defensive_hits = []
    for loc, txt in prose_items:
        txt_no_cite = CITE_RE.sub("", txt)
        m_p = forbidden_punct_re.findall(txt_no_cite)
        if m_p:
            punct_hits.append((loc, m_p, txt_no_cite[:90]))
        m_d = defensive_re.findall(txt_no_cite)
        if m_d:
            defensive_hits.append((loc, m_d, txt_no_cite[:90]))

    def cn_len(s):
        return len(re.sub(r"\[@[^\]]+\]|\s+", "", s))

    abs_len = cn_len(metadata["abstract_cn"])
    body_len = sum(cn_len(b["text"]) for b in blocks if b["type"] == "para")

    missing_pdfs = []
    for k in cite_order:
        p = REF_DIR / REF_DB[k]["pdf"]
        if not p.exists() or p.stat().st_size == 0:
            missing_pdfs.append((k, REF_DB[k]["pdf"]))

    unused_refs = [k for k in REF_DB if k not in cite_order]

    print("=== MANUSCRIPT QUALITY AUDIT (ZERO-GREEN / STRICT MODE) ===")
    print(f"  Abstract length (chars):     {abs_len}")
    print(f"  Total body prose length:     {body_len} chars")
    print(f"  Cited unique refs:           {len(cite_order)} / {len(REF_DB)} in REF_DB")
    print(f"  Unused refs ({len(unused_refs)}):             {unused_refs}")
    print(f"  Missing local PDFs ({len(missing_pdfs)}):      {missing_pdfs}")
    print(f"  Parentheses/【】 hits ({len(punct_hits)}):    {punct_hits[:6]}")
    print(f"  Defensive/banned hits ({len(defensive_hits)}):   {defensive_hits[:6]}")

    if strict:
        assert len(missing_pdfs) == 0, f"[STRICT] Missing local PDFs: {missing_pdfs}"
        assert len(unused_refs) == 0, f"[STRICT] Unused refs: {unused_refs}"
        assert len(punct_hits) == 0, f"[STRICT] Parentheses/【】 found: {punct_hits}"
        assert len(defensive_hits) == 0, f"[STRICT] Defensive/banned phrases found: {defensive_hits}"
        print("  >> ALL STRICT QUALITY GATES PASSED (0 VIOLATIONS)!\n")


def tex_escape(s):
    s = str(s)
    s = s.replace("\\", r"\textbackslash{}")
    s = s.replace("&", r"\&")
    s = s.replace("%", r"\%")
    s = s.replace("$", r"\$")
    s = s.replace("#", r"\#")
    s = s.replace("_", r"\_")
    s = s.replace("{", r"\{")
    s = s.replace("}", r"\}")
    s = s.replace("φ", r"$\varphi$")
    s = s.replace("≥", r"$\ge$")
    s = s.replace("≤", r"$\le$")
    s = s.replace("×", r"$\times$")
    s = P_RE.sub(r"\\textit{p}", s)
    return s


def render_para_tex(text):
    parts = []
    pos = 0
    for m in CITE_RE.finditer(text):
        seg = text[pos:m.start()]
        if seg:
            parts.append(tex_escape(seg))
        keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
        parts.append(f"\\cite{{{','.join(keys)}}}")
        pos = m.end()
    tail = text[pos:]
    if tail:
        parts.append(tex_escape(tail))
    return "".join(parts)


def make_tex_table(tbl, label_key, rows_override=None, title_override=None, show_note=True):
    rows = rows_override if rows_override is not None else tbl["rows"]
    title = title_override if title_override is not None else tbl["title"]
    ncols = len(tbl["headers"])
    col_specs = []
    for w, al in zip(tbl["widths"], tbl["aligns"]):
        hsize_val = round(w * ncols, 3)
        align_cmd = r"\centering\arraybackslash" if al == "c" else r"\raggedright\arraybackslash"
        col_specs.append(f">{{\\hsize={hsize_val}\\hsize {align_cmd}}}X")
    spec = "@{}" + "".join(col_specs) + "@{}"

    tbl_num = tbl["id"].replace("表", "").replace("附", "").strip()
    lines = [
        r"\begin{table*}[htbp]",
        r"\centering",
        f"\\renewcommand{{\\thetable}}{{{tbl_num}}}",
        f"\\caption{{{tex_escape(title)}}}",
        f"\\label{{tab:{label_key}}}",
        r"\stmrtablesize",
        r"\setlength{\tabcolsep}{3.0pt}",
        f"\\begin{{tabularx}}{{\\textwidth}}{{{spec}}}",
        r"\toprule",
        " & ".join(f"\\textbf{{{tex_escape(h)}}}" for h in tbl["headers"]) + r" \\",
        r"\midrule",
    ]
    for ri, row in enumerate(rows):
        is_total = (label_key in ("T2", "T9") and ri == len(rows) - 1)
        if is_total:
            lines.append(r"\midrule")
            lines.append(" & ".join(f"\\textbf{{{tex_escape(c)}}}" for c in row) + r" \\")
        else:
            lines.append(" & ".join(tex_escape(c) for c in row) + r" \\")
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabularx}")
    if show_note and tbl.get("note"):
        lines.append(f"\\stmrtablenote{{{tex_escape(tbl['note'])}}}")
    lines.append(r"\end{table*}")
    return "\n".join(lines)


def build_latex(metadata, blocks, tables, cite_order):
    out = [
        r"% !TEX program = xelatex",
        r"\documentclass{stmr}",
        r"\xeCJKsetup{AllowBreakBetweenPuncts=false}",
        r"\atColsBreak={\vskip 4.07bp}% 末页平衡两栏时补足原分栏处丢失的行距",
        "",
        f"\\stmrcntitle{{{tex_escape(metadata['title_cn'])}}}",
        f"\\stmrcnauthor{{{tex_escape(metadata['author_cn'])}}}",
        f"\\stmrcnaffil{{{tex_escape(metadata['affil_cn'])}}}",
        f"\\stmrcnabstract{{{tex_escape(metadata['abstract_cn'])}}}",
        f"\\stmrcnkeywords{{{tex_escape(metadata['keywords_cn'])}}}",
        f"\\stmrclc{{{tex_escape(metadata['clc'])}}}",
        f"\\stmrdoccode{{{tex_escape(metadata['doccode'])}}}",
        f"\\stmrentitle{{{tex_escape(metadata['title_en'])}}}",
        f"\\stmrenauthor{{{tex_escape(metadata['author_en'])}}}",
        f"\\stmrenaffil{{{tex_escape(metadata['affil_en'])}}}",
        f"\\stmrenabstract{{{tex_escape(metadata['abstract_en'])}}}",
        f"\\stmrenkeywords{{{tex_escape(metadata['keywords_en'])}}}",
        f"\\stmrrunninghead{{{tex_escape(metadata['running_head'])}}}",
        f"\\stmrfund{{{tex_escape(metadata['fund'])}}}",
        f"\\stmrauthorbio{{{tex_escape(metadata['author_bio'])}}}",
        "",
        r"\begin{document}",
        r"\twocolumn[\stmrtitleblock]",
        r"\setcounter{section}{-1}",
        "",
    ]

    fig_idx = 0
    for blk in blocks:
        tp = blk["type"]
        if tp == "section":
            out.append(f"\\section{{{tex_escape(blk['title'])}}}")
            out.append("")
        elif tp == "subsection":
            out.append(f"\\subsection{{{tex_escape(blk['title'])}}}")
            out.append("")
        elif tp == "appendix_heading":
            # 附录标题接排，附表 A1 以通栏浮动体置于文末两页，避免强制换页留白
            out.append(f"\\section*{{{tex_escape(blk['title'])}}}")
            out.append("")
        elif tp == "para":
            out.append(render_para_tex(blk["text"]))
            out.append("")
        elif tp == "table":
            k = blk["key"]
            if k == "A1":
                # 46 rows -> split cleanly into two full-width pages (P01-P23 and P24-P46) in two-column stmr journal layout!
                tbl = tables["A1"]
                out.append(r"\renewcommand{\tablename}{附表}")
                out.append(r"\renewcommand{\thetable}{A1}")
                out.append(make_tex_table(tbl, "A1a", rows_override=tbl["rows"][:23],
                                          title_override=tbl["title"] + "上", show_note=False))
                out.append("")
                out.append(make_tex_table(tbl, "A1b", rows_override=tbl["rows"][23:],
                                          title_override=tbl["title"] + "续", show_note=True))
                out.append(r"\renewcommand{\tablename}{表}")
                out.append(r"\renewcommand{\thetable}{\arabic{table}}")
                out.append("")
            else:
                out.append(make_tex_table(tables[k], k))
                out.append("")
        elif tp == "figure":
            fig_idx += 1
            out.append(r"\begin{figure*}[htbp]")
            out.append(r"\centering")
            out.append(f"\\includegraphics[width={blk['width_tex']}]{{figures/{blk['file']}}}")
            out.append(f"\\caption{{{tex_escape(blk['caption'])}}}")
            out.append(f"\\label{{fig:fig{fig_idx}}}")
            if blk.get("note"):
                out.append(f"\\stmrtablenote{{{tex_escape(blk['note'])}}}")
            out.append(r"\end{figure*}")
            out.append("")

    out.append(r"\begin{thebibliography}{" + str(len(cite_order)) + "}")
    for k in cite_order:
        out.append(f"\\bibitem{{{k}}} {tex_escape(REF_DB[k]['bib'])}")
    out.append(r"\end{thebibliography}")
    out.append(r"\end{document}")

    tex_path = LATEX_DIR / f"{OUT_STEM}.tex"
    tex_path.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote Journal LaTeX -> {tex_path}")
    return tex_path


# ==============================================================================
# WORD GENERATOR (Single-Column Clean Black Draft -> Root *_word.docx)
# ==============================================================================
def enable_cjk_kinsoku(p):
    pPr = p._p.get_or_add_pPr()
    for tag, val in [("w:kinsoku", "1"), ("w:overflowPunct", "1"), ("w:topLinePunct", "0"),
                     ("w:autoSpaceDE", "1"), ("w:autoSpaceDN", "1")]:
        old = pPr.find(qn(tag))
        if old is not None:
            pPr.remove(old)
        el = OxmlElement(tag)
        el.set(qn("w:val"), val)
        pPr.append(el)


def set_run_font(run, ea_font="宋体", ascii_font="Times New Roman", size_pt=12.0, bold=False, italic=False, superscript=False):
    run.font.name = ascii_font
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.superscript = superscript
    run.font.color.rgb = RGBColor(*BLACK_RGB)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), ea_font)
    rFonts.set(qn("w:cs"), ascii_font)
    lang = rPr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rPr.append(lang)
    lang.set(qn("w:val"), "en-US")
    lang.set(qn("w:eastAsia"), "zh-CN")


def add_text_runs(p, seg, size_pt, bold=False):
    """写入文本，统计量 p 以斜体呈现。"""
    pos = 0
    for m in P_RE.finditer(seg):
        if m.start() > pos:
            set_run_font(p.add_run(seg[pos:m.start()]), "宋体", "Times New Roman", size_pt=size_pt, bold=bold)
        set_run_font(p.add_run("p"), "宋体", "Times New Roman", size_pt=size_pt, bold=bold, italic=True)
        pos = m.end()
    if pos < len(seg):
        set_run_font(p.add_run(seg[pos:]), "宋体", "Times New Roman", size_pt=size_pt, bold=bold)


def add_para_with_cites(doc, text, cite_map, size_pt=12.0, fli_pt=24.0, line_spacing=1.25):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    enable_cjk_kinsoku(p)
    pf = p.paragraph_format
    pf.first_line_indent = Pt(fli_pt)
    pf.line_spacing = line_spacing
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pos = 0
    for m in CITE_RE.finditer(text):
        seg = text[pos:m.start()]
        if seg:
            add_text_runs(p, seg, size_pt)
        keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
        nums = [cite_map[k] for k in keys]
        set_run_font(p.add_run(format_num_ranges(nums)), "宋体", "Times New Roman", size_pt=size_pt, superscript=True)
        pos = m.end()
    tail = text[pos:]
    if tail:
        add_text_runs(p, tail, size_pt)
    return p


def set_cell_borders(cell, top=None, bottom=None, left="nil", right="nil"):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is not None:
        tcPr.remove(tcBorders)
    tcBorders = OxmlElement("w:tcBorders")
    for side, spec in [("top", top), ("left", left), ("bottom", bottom), ("right", right)]:
        el = OxmlElement(f"w:{side}")
        if spec is None or spec == "nil":
            el.set(qn("w:val"), "nil")
        else:
            val, sz = spec
            el.set(qn("w:val"), val)
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
        tcBorders.append(el)
    tcPr.append(tcBorders)


def set_cell_margins(cell, top=50, bottom=50, left=60, right=60):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def add_three_line_table(doc, tbl, total_width_cm=14.66):
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_before = Pt(8)
    pc.paragraph_format.space_after = Pt(4)
    pc.paragraph_format.line_spacing = 1.25
    pc.paragraph_format.keep_with_next = True
    set_run_font(pc.add_run(f"{tbl['id']}  {tbl['title']}"), "宋体", "Times New Roman", size_pt=10.5, bold=True)

    nrows = 1 + len(tbl["rows"])
    ncols = len(tbl["headers"])
    wtbl = doc.add_table(rows=nrows, cols=ncols)
    wtbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    wtbl.autofit = False

    tblPr = wtbl._tbl.tblPr
    tb = tblPr.find(qn("w:tblBorders"))
    if tb is not None:
        tblPr.remove(tb)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="nil"/><w:left w:val="nil"/><w:bottom w:val="nil"/>'
        '<w:right w:val="nil"/><w:insideH w:val="nil"/><w:insideV w:val="nil"/>'
        '</w:tblBorders>'
    ))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))

    col_widths_cm = [round(total_width_cm * w, 3) for w in tbl["widths"]]
    font_sz = 8.0 if ncols >= 9 else 9.0

    hdr_row = wtbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))
    for ci, htext in enumerate(tbl["headers"]):
        cell = hdr_row.cells[ci]
        cell.width = Cm(col_widths_cm[ci])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_borders(cell, top=("single", 9), bottom=("single", 6))
        set_cell_margins(cell, top=55, bottom=55, left=45, right=45)
        p = cell.paragraphs[0]
        enable_cjk_kinsoku(p)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if tbl["aligns"][ci] == "c" else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.12
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        set_run_font(p.add_run(htext), "宋体", "Times New Roman", size_pt=font_sz, bold=True)

    has_total = tbl["id"] in ("表 2", "表 9")
    keep_whole = (len(tbl["rows"]) <= 7)
    for ri, rdata in enumerate(tbl["rows"]):
        row = wtbl.rows[ri + 1]
        rPr = row._tr.get_or_add_trPr()
        rPr.append(OxmlElement("w:cantSplit"))
        is_last = (ri == len(tbl["rows"]) - 1)
        is_tot_row = (has_total and is_last)
        for ci, val in enumerate(rdata):
            cell = row.cells[ci]
            cell.width = Cm(col_widths_cm[ci])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            top_b = ("single", 6) if is_tot_row else None
            bot_b = ("single", 9) if is_last else None
            set_cell_borders(cell, top=top_b, bottom=bot_b)
            set_cell_margins(cell, top=34, bottom=34, left=45, right=45)
            p = cell.paragraphs[0]
            enable_cjk_kinsoku(p)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if tbl["aligns"][ci] == "c" else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.12
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            if keep_whole or is_last:
                p.paragraph_format.keep_with_next = True
            set_run_font(p.add_run(str(val)), "宋体", "Times New Roman", size_pt=font_sz, bold=is_tot_row)

    if tbl.get("note"):
        pn = doc.add_paragraph()
        enable_cjk_kinsoku(pn)
        pn.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pn.paragraph_format.space_before = Pt(2)
        pn.paragraph_format.space_after = Pt(6)
        pn.paragraph_format.line_spacing = 1.12
        note_text = tbl["note"]
        if note_text.startswith("注："):
            set_run_font(pn.add_run("注："), "宋体", "Times New Roman", size_pt=9.0, bold=True)
            set_run_font(pn.add_run(note_text[2:]), "宋体", "Times New Roman", size_pt=9.0, bold=False)
        else:
            set_run_font(pn.add_run(note_text), "宋体", "Times New Roman", size_pt=9.0)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    set_run_font(r, "宋体", "Times New Roman", size_pt=9.5)
    for xml_frag in [
        r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'),
        r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls('w'),
        r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'),
        r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'),
    ]:
        r._r.append(parse_xml(xml_frag))


def word_order(blocks):
    """Word 图表不浮动：按各块的 word_move 前后移动，避免图表换页造成大片留白；LaTeX 版不受影响。"""
    seq = list(blocks)
    for blk in blocks:
        if blk.get("word_move"):
            i = next(n for n, b in enumerate(seq) if b is blk)
            seq.insert(i + blk["word_move"], seq.pop(i))
    return seq


def build_word(metadata, blocks, tables, cite_order, cite_map):
    doc = docx.Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(3.17)
    sec.right_margin = Cm(3.17)
    add_page_number_footer(sec)

    settings_el = doc.settings.element
    tfl = settings_el.find(qn("w:themeFontLang"))
    if tfl is not None:
        settings_el.remove(tfl)
    tfl = OxmlElement("w:themeFontLang")
    tfl.set(qn("w:val"), "en-US")
    tfl.set(qn("w:eastAsia"), "zh-CN")
    settings_el.append(tfl)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12.0)
    n_pPr = normal._element.get_or_add_pPr()
    for tag, val in [("w:kinsoku", "1"), ("w:overflowPunct", "1"), ("w:topLinePunct", "0"),
                     ("w:autoSpaceDE", "1"), ("w:autoSpaceDN", "1")]:
        el = OxmlElement(tag)
        el.set(qn("w:val"), val)
        n_pPr.append(el)
    n_rPr = normal._element.get_or_add_rPr()
    n_lang = OxmlElement("w:lang")
    n_lang.set(qn("w:val"), "en-US")
    n_lang.set(qn("w:eastAsia"), "zh-CN")
    n_rPr.append(n_lang)

    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""

    pt = doc.add_paragraph()
    pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    enable_cjk_kinsoku(pt)
    pt.paragraph_format.line_spacing = 1.22
    pt.paragraph_format.space_before = Pt(0)
    pt.paragraph_format.space_after = Pt(8)
    set_run_font(pt.add_run("行动者网络视域下粤港澳大湾区高校科技传播的\n转译机制、协同特征与优化路径"),
                 "黑体", "Times New Roman", size_pt=18.0, bold=True)

    pabs = doc.add_paragraph()
    enable_cjk_kinsoku(pabs)
    pabs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pabs.paragraph_format.first_line_indent = Pt(24)
    pabs.paragraph_format.line_spacing = 1.18
    pabs.paragraph_format.space_after = Pt(4)
    set_run_font(pabs.add_run("摘要："), "宋体", "Times New Roman", size_pt=11.0, bold=True)
    set_run_font(pabs.add_run(metadata["abstract_cn"]), "宋体", "Times New Roman", size_pt=11.0)

    pkw = doc.add_paragraph()
    enable_cjk_kinsoku(pkw)
    pkw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pkw.paragraph_format.first_line_indent = Pt(24)
    pkw.paragraph_format.line_spacing = 1.18
    pkw.paragraph_format.space_after = Pt(8)
    set_run_font(pkw.add_run("关键词："), "宋体", "Times New Roman", size_pt=11.0, bold=True)
    set_run_font(pkw.add_run(metadata["keywords_cn"]), "宋体", "Times New Roman", size_pt=11.0)

    pet = doc.add_paragraph()
    pet.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pet.paragraph_format.space_before = Pt(2)
    pet.paragraph_format.space_after = Pt(4)
    pet.paragraph_format.line_spacing = 1.15
    set_run_font(pet.add_run(metadata["title_en"]), "宋体", "Times New Roman", size_pt=11.5, bold=True)

    peabs = doc.add_paragraph()
    peabs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    peabs.paragraph_format.line_spacing = 1.14
    peabs.paragraph_format.space_after = Pt(4)
    set_run_font(peabs.add_run("Abstract: "), "宋体", "Times New Roman", size_pt=10.0, bold=True)
    set_run_font(peabs.add_run(metadata["abstract_en"]), "宋体", "Times New Roman", size_pt=10.0)

    pekw = doc.add_paragraph()
    pekw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pekw.paragraph_format.line_spacing = 1.14
    pekw.paragraph_format.space_after = Pt(10)
    set_run_font(pekw.add_run("Key words: "), "宋体", "Times New Roman", size_pt=10.0, bold=True)
    set_run_font(pekw.add_run(metadata["keywords_en"]), "宋体", "Times New Roman", size_pt=10.0)

    fig_num = 0
    for blk in word_order(blocks):
        tp = blk["type"]
        if tp == "section":
            ph = doc.add_paragraph()
            ph.paragraph_format.space_before = Pt(10)
            ph.paragraph_format.space_after = Pt(4)
            ph.paragraph_format.line_spacing = 1.25
            ph.paragraph_format.keep_with_next = True
            set_run_font(ph.add_run(f"{blk['num']} {blk['title']}"), "宋体", "Times New Roman", size_pt=12.0, bold=True)
        elif tp == "subsection":
            ph = doc.add_paragraph()
            ph.paragraph_format.space_before = Pt(6)
            ph.paragraph_format.space_after = Pt(2)
            ph.paragraph_format.line_spacing = 1.25
            ph.paragraph_format.keep_with_next = True
            set_run_font(ph.add_run(f"{blk['num']} {blk['title']}"), "宋体", "Times New Roman", size_pt=12.0, bold=True)
        elif tp == "appendix_heading":
            ph = doc.add_paragraph()
            ph.paragraph_format.space_before = Pt(12)
            ph.paragraph_format.space_after = Pt(4)
            ph.paragraph_format.line_spacing = 1.25
            ph.paragraph_format.keep_with_next = True
            set_run_font(ph.add_run(blk["title"]), "宋体", "Times New Roman", size_pt=12.0, bold=True)
        elif tp == "para":
            add_para_with_cites(doc, blk["text"], cite_map, size_pt=12.0, fli_pt=24.0, line_spacing=1.25)
        elif tp == "table":
            add_three_line_table(doc, tables[blk["key"]], total_width_cm=14.66)
        elif tp == "figure":
            fig_num += 1
            img_path = FIG_DIR / blk["file"]
            assert img_path.exists(), f"Missing figure: {img_path}"
            pi = doc.add_paragraph()
            pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pi.paragraph_format.space_before = Pt(8)
            pi.paragraph_format.space_after = Pt(2)
            pi.paragraph_format.keep_with_next = True
            pi.add_run().add_picture(str(img_path), width=Cm(14.6))

            pfcap = doc.add_paragraph()
            pfcap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pfcap.paragraph_format.space_before = Pt(2)
            pfcap.paragraph_format.space_after = Pt(2 if blk.get("note") else 8)
            pfcap.paragraph_format.line_spacing = 1.25
            set_run_font(pfcap.add_run(f"图 {fig_num}  {blk['caption']}"), "宋体", "Times New Roman", size_pt=10.5, bold=True)
            if blk.get("note"):
                pfcap.paragraph_format.keep_with_next = True
                pfn = doc.add_paragraph()
                enable_cjk_kinsoku(pfn)
                pfn.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                pfn.paragraph_format.space_before = Pt(0)
                pfn.paragraph_format.space_after = Pt(8)
                pfn.paragraph_format.line_spacing = 1.12
                set_run_font(pfn.add_run("注："), "宋体", "Times New Roman", size_pt=9.0, bold=True)
                add_text_runs(pfn, blk["note"][2:], 9.0)

    prh = doc.add_paragraph()
    prh.paragraph_format.space_before = Pt(12)
    prh.paragraph_format.space_after = Pt(4)
    prh.paragraph_format.line_spacing = 1.25
    prh.paragraph_format.keep_with_next = True
    set_run_font(prh.add_run("参考文献："), "宋体", "Times New Roman", size_pt=12.0, bold=True)

    for idx, k in enumerate(cite_order, start=1):
        pr = doc.add_paragraph()
        enable_cjk_kinsoku(pr)
        pr.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pr.paragraph_format.left_indent = Pt(21)
        pr.paragraph_format.first_line_indent = Pt(-21)
        pr.paragraph_format.line_spacing = 1.20
        pr.paragraph_format.space_before = Pt(0)
        pr.paragraph_format.space_after = Pt(1.5)
        set_run_font(pr.add_run(f"[{idx}] {REF_DB[k]['bib']}"), "宋体", "Times New Roman", size_pt=10.5)

    docx_path = BASE_DIR / f"{OUT_STEM}_word.docx"
    doc.save(str(docx_path))
    print(f"Wrote Synced Root Word -> {docx_path}")
    return docx_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true", help="Enforce all zero-violation quality gates")
    args = parser.parse_args()
    cite_order, cite_map = extract_citation_order(BLOCKS)
    tables = build_all_tables()
    run_quality_audits(METADATA, BLOCKS, tables, cite_order, strict=args.strict)
    build_latex(METADATA, BLOCKS, tables, cite_order)
    build_word(METADATA, BLOCKS, tables, cite_order, cite_map)
