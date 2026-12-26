import argparse
import pathlib
import re
import sys

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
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
HL_RE = re.compile(r"\[\[HL:(.*?)\]\]", re.S)
P_RE = re.compile(r"(?<![A-Za-z\\])p(?=[=<值])")
BLACK_RGB = (0x00, 0x00, 0x00)

def extract_citation_order(blocks, tables=None):
    if tables is None:
        tables = build_all_tables()
    order = []
    seen = set()
    for blk in blocks:
        texts = []
        if blk["type"] == "para":
            texts.append(blk["text"])
        elif blk["type"] == "table" and blk["key"] in tables:
            tbl = tables[blk["key"]]
            for row in tbl.get("rows", []):
                texts.extend(str(c) for c in row)
            if tbl.get("note"):
                texts.append(str(tbl["note"]))
        for txt in texts:
            for m in CITE_RE.finditer(txt):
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

    english_term_paren_re = re.compile(r"[（(][A-Za-z0-9\s\-–—,/·，;:.]+[）)]")
    forbidden_punct_re = re.compile(r"[()（）【】]")
    defensive_re = re.compile(r"而非|不是[^。；，]{0,20}而是|并非|并不是|基线|擅长|人[—\-–]物")
    punct_hits = []
    defensive_hits = []
    for loc, txt in prose_items:
        txt_no_cite = HL_RE.sub(r"\1", CITE_RE.sub("", txt))
        txt_no_en_paren = english_term_paren_re.sub("", txt_no_cite)
        m_p = forbidden_punct_re.findall(txt_no_en_paren)
        if m_p:
            punct_hits.append((loc, m_p, txt_no_cite[:90]))
        m_d = defensive_re.findall(txt_no_cite)
        if m_d:
            defensive_hits.append((loc, m_d, txt_no_cite[:90]))

    body_quant_re = re.compile(r"\d+\.\d+|\d+\s*[%％]|百分点|(?<![A-Za-z])p\s*[=<]|(?<![A-Za-z])p值")
    body_jargon_re = re.compile(r"共现|两分组|分化程度|分类较粗|桥接|核心枢纽|枢纽|兼用|剔除通用类")
    body_quant_hits = []
    body_jargon_hits = []
    for idx, b in enumerate(blocks):
        if b["type"] == "para":
            t_clean = HL_RE.sub(r"\1", CITE_RE.sub("", b["text"]))
            mq = body_quant_re.findall(t_clean)
            if mq:
                body_quant_hits.append((f"para#{idx}", mq, t_clean[:80]))
            mj = body_jargon_re.findall(t_clean)
            if mj:
                body_jargon_hits.append((f"para#{idx}", mj, t_clean[:80]))

    strip_re = re.compile(r"\[@[^\]]+\]|\[\[HL:|\]\]|\s+")
    abs_len = len(strip_re.sub("", metadata["abstract_cn"]))
    body_len = sum(len(strip_re.sub("", b["text"])) for b in blocks if b["type"] == "para")
    abs_quant_hits = re.findall(r"\d+\.\d+|\d+\s*[%％]|p\s*[=<]|[%％]", metadata["abstract_cn"] + " " + metadata["abstract_en"], flags=re.I)

    missing_pdfs = []
    for k in cite_order:
        p = REF_DIR / REF_DB[k]["pdf"]
        if not p.exists() or p.stat().st_size == 0:
            missing_pdfs.append((k, REF_DB[k]["pdf"]))

    unused_refs = [k for k in REF_DB if k not in cite_order]

    print("=== MANUSCRIPT QUALITY AUDIT (ORIGINAL-TYPOGRAPHY / STRICT MODE) ===")
    print(f"  Abstract length (chars):     {abs_len}")
    print(f"  Abstract quant/pct hits:     {len(abs_quant_hits)} {abs_quant_hits[:6]}")
    print(f"  Body prose quant/p hits:     {len(body_quant_hits)} {body_quant_hits[:6]}")
    print(f"  Body prose jargon hits:      {len(body_jargon_hits)} {body_jargon_hits[:6]}")
    print(f"  Total body prose length:     {body_len} chars")
    print(f"  Cited unique refs:           {len(cite_order)} / {len(REF_DB)} in REF_DB")
    print(f"  Unused refs ({len(unused_refs)}):             {unused_refs}")
    print(f"  Missing local PDFs ({len(missing_pdfs)}):      {missing_pdfs}")
    print(f"  Parentheses/【】 hits ({len(punct_hits)}):    {punct_hits[:6]}")
    print(f"  Defensive/banned hits ({len(defensive_hits)}):   {defensive_hits[:6]}")

    if strict:
        assert 300 <= abs_len <= 500, f"[STRICT] Abstract length {abs_len} outside 300-500"
        assert len(abs_quant_hits) == 0, f"[STRICT] Quantitative metrics/% in abstract: {abs_quant_hits}"
        assert len(body_quant_hits) == 0, f"[STRICT] Quantitative metrics/p/% in body prose: {body_quant_hits}"
        assert len(body_jargon_hits) == 0, f"[STRICT] Banned jargon in body prose: {body_jargon_hits}"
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

def _render_cites_tex(text, sup_cite=True):
    parts = []
    pos = 0
    for m in CITE_RE.finditer(text):
        seg = text[pos:m.start()]
        if seg:
            parts.append(tex_escape(seg))
        keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
        if sup_cite:
            parts.append(f"\\upcite{{{','.join(keys)}}}")
        else:
            parts.append(f"\\cite{{{','.join(keys)}}}")
        pos = m.end()
    tail = text[pos:]
    if tail:
        parts.append(tex_escape(tail))
    return "".join(parts)

def render_para_tex(text, sup_cite=True):
    parts = []
    pos = 0
    for m in HL_RE.finditer(text):
        if m.start() > pos:
            parts.append(_render_cites_tex(text[pos:m.start()], sup_cite=sup_cite))
        inner = _render_cites_tex(m.group(1), sup_cite=sup_cite)
        parts.append(f"\\hlmod{{{inner}}}")
        pos = m.end()
    if pos < len(text):
        parts.append(_render_cites_tex(text[pos:], sup_cite=sup_cite))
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
    if label_key == "T_CARRIER_MAT":
        fsize, tsep = r"\fontsize{7.8pt}{9.8pt}\selectfont", "1.8pt"
    elif label_key == "T_CASE":
        fsize, tsep = r"\fontsize{7.4pt}{9.5pt}\selectfont", "2.5pt"
    elif label_key in ("T_KEYSTONE", "T_ANCHOR"):
        fsize, tsep = r"\fontsize{8.2pt}{10.4pt}\selectfont", "2.0pt"
    elif label_key == "T2":
        fsize, tsep = r"\fontsize{7.4pt}{9.4pt}\selectfont", "1.7pt"
    elif ncols >= 9:
        fsize, tsep = r"\fontsize{8.0pt}{10.0pt}\selectfont", "2.6pt"
    elif label_key == "T4":
        fsize, tsep = r"\fontsize{8.0pt}{10.2pt}\selectfont", "1.8pt"
    elif label_key == "T_ROLE":
        fsize, tsep = r"\fontsize{8.5pt}{10.8pt}\selectfont", "2.2pt"
    else:
        fsize, tsep = r"\fontsize{9.0pt}{11.5pt}\selectfont", "3.0pt"
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        f"\\renewcommand{{\\thetable}}{{{tbl_num}}}",
        f"\\caption{{{tex_escape(title)}}}",
        f"\\label{{tab:{label_key}}}",
        fsize,
        f"\\setlength{{\\tabcolsep}}{{{tsep}}}",
        r"\renewcommand{\arraystretch}{1.12}",
        f"\\begin{{tabularx}}{{\\textwidth}}{{{spec}}}",
        r"\toprule",
        " & ".join(tbl["tex_headers"] if tbl.get("tex_headers") else [f"\\textbf{{{tex_escape(h)}}}" for h in tbl["headers"]]) + r" \\",
        r"\midrule",
    ]
    midrules_after = set(tbl.get("midrules_after", []))
    bold_rows = set(tbl.get("bold_rows", []))
    for ri, row in enumerate(rows):
        is_total = (label_key == "T2" and ri == len(rows) - 1)
        if is_total:
            lines.append(r"\midrule")
            lines.append(" & ".join(f"\\textbf{{{render_para_tex(str(c), sup_cite=True)}}}" for c in row) + r" \\")
        elif ri in bold_rows:
            lines.append(" & ".join(f"\\textbf{{{render_para_tex(str(c), sup_cite=True)}}}" for c in row) + r" \\")
        else:
            lines.append(" & ".join(render_para_tex(str(c), sup_cite=True) for c in row) + r" \\")
        if ri in midrules_after:
            lines.append(r"\midrule")
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabularx}")
    if show_note and tbl.get("note"):
        note_str = tbl["note"]
        if note_str.startswith("注："):
            lines.append(f"\\origtabnote{{\\textbf{{注：}}{tex_escape(note_str[2:])}}}")
        else:
            lines.append(f"\\origtabnote{{{tex_escape(note_str)}}}")
    lines.append(r"\end{table}")
    return "\n".join(lines)

def make_tex_appendix_longtable(tbl):
    ncols = len(tbl["headers"])

    widths_cm = [round(13.55 * w, 2) for w in tbl["widths"]]
    col_specs = []
    for wcm, al in zip(widths_cm, tbl["aligns"]):
        align_cmd = r"\centering\arraybackslash" if al == "c" else r"\raggedright\arraybackslash"
        col_specs.append(f">{{\\arraybackslash{align_cmd}}}p{{{wcm:.2f}cm}}")
    spec = "@{}" + "".join(col_specs) + "@{}"

    hdr_line = " & ".join(f"\\textbf{{{tex_escape(h)}}}" for h in tbl["headers"]) + r" \\"
    lines = [
        r"{\fontsize{7.8pt}{9.8pt}\selectfont",
        r"\setlength{\tabcolsep}{2.2pt}",
        r"\renewcommand{\arraystretch}{1.02}",
        r"\setlength{\LTpre}{4pt}\setlength{\LTpost}{4pt}",
        f"\\begin{{longtable}}{{{spec}}}",
        f"\\caption*{{\\fontsize{{10.5pt}}{{13.1pt}}\\selectfont\\bfseries 附表\\,A1\\quad {tex_escape(tbl['title'])}}}\\\\",
        r"\toprule",
        hdr_line,
        r"\midrule",
        r"\endfirsthead",
        f"\\multicolumn{{{ncols}}}{{@{{}}l}}{{\\fontsize{{9.5pt}}{{12pt}}\\selectfont\\bfseries 续附表\\,A1}}\\\\",
        r"\toprule",
        hdr_line,
        r"\midrule",
        r"\endhead",
        r"\bottomrule",
        r"\endfoot",
    ]
    for row in tbl["rows"]:
        lines.append(" & ".join(tex_escape(c) for c in row) + r" \\")
    lines.append(r"\end{longtable}}")
    if tbl.get("note"):
        note_str = tbl["note"]
        if note_str.startswith("注："):
            lines.append(f"\\origtabnote{{\\textbf{{注：}}{tex_escape(note_str[2:])}}}")
        else:
            lines.append(f"\\origtabnote{{{tex_escape(note_str)}}}")
    return "\n".join(lines)

def build_latex(metadata, blocks, tables, cite_order):

    out = [
        r"% !TEX program = xelatex",
        r"\documentclass[a4paper,12pt,fontset=none]{ctexart}",
        r"\usepackage[a4paper,top=2.54cm,bottom=2.54cm,left=3.17cm,right=3.17cm]{geometry}",
        r"\usepackage{fontspec}",
        r"\setmainfont{Times New Roman}",
        r"\setsansfont{Times New Roman}",
        r"\setmonofont{Times New Roman}",
        r"\setCJKmainfont[BoldFont=SimSun,BoldFeatures={FakeBold=2.2},ItalicFont=SimSun]{SimSun}",
        r"\setCJKsansfont[BoldFont=SimHei,BoldFeatures={FakeBold=2.0}]{SimHei}",
        r"\setCJKmonofont[BoldFont=SimSun,BoldFeatures={FakeBold=2.2}]{SimSun}",
        r"\newCJKfontfamily\heiti[BoldFont=SimHei,BoldFeatures={FakeBold=2.0}]{SimHei}",
        r"\newCJKfontfamily\songti[BoldFont=SimSun,BoldFeatures={FakeBold=2.2}]{SimSun}",
        r"\xeCJKsetup{AllowBreakBetweenPuncts=false}",
        r"\usepackage{amsmath,amssymb}",
        r"\usepackage{xcolor}",
        r"\usepackage{zref-savepos,zref-abspage}",
        r"\usepackage{tikz}",
        r"\definecolor{hlY}{HTML}{FFF3A1}",
        r"\newcounter{hlcnt}",
        r"\makeatletter",
        r"\gdef\hl@queue{}",
        r"\newcommand{\hlmod}[1]{%",
        r"  \stepcounter{hlcnt}%",
        r"  \edef\hl@id{\thehlcnt}%",
        r"  \leavevmode\zsavepos{hlS-\hl@id}\zref@labelbyprops{hlP-\hl@id}{abspage}%",
        r"  #1%",
        r"  \zsavepos{hlE-\hl@id}\zref@labelbyprops{hlQ-\hl@id}{abspage}%",
        r"  \edef\hl@do{\noexpand\hl@register{\hl@id}}%",
        r"  \hl@do",
        r"}",
        r"\newcommand{\hl@register}[1]{%",
        r"  \zref@ifrefundefined{hlS-#1}{}{% ",
        r"    \zref@ifrefundefined{hlE-#1}{}{% ",
        r"      \edef\hl@item{\noexpand\hl@draw%",
        r"        {\zref@extractdefault{hlP-#1}{abspage}{0}}%",
        r"        {\zref@extractdefault{hlQ-#1}{abspage}{0}}%",
        r"        {\zposx{hlS-#1}}{\zposy{hlS-#1}}%",
        r"        {\zposx{hlE-#1}}{\zposy{hlE-#1}}%",
        r"        {\the\dimexpr\baselineskip\relax}%",
        r"        {\the\dimexpr 3.17cm\relax}%",
        r"        {\the\dimexpr \paperwidth-3.17cm\relax}%",
        r"        {\the\dimexpr \paperheight-2.54cm-0.95em\relax}%",
        r"        {\the\dimexpr 2.54cm+0.25em\relax}}%",
        r"      \xdef\hl@queue{\unexpanded\expandafter{\hl@queue}\unexpanded\expandafter{\hl@item}}%",
        r"    }%",
        r"  }%",
        r"}",
        r"\newcommand{\hl@box}[4]{\fill[hlY] (#1, #2) rectangle (#3, #4);}",
        r"\newcommand{\hl@draw}[9]{%",
        r"  \def\hl@dpS{#1}\def\hl@dpE{#2}\def\hl@dxS{#3sp}\def\hl@dyS{#4sp}\def\hl@dxE{#5sp}\def\hl@dyE{#6sp}\def\hl@dls{#7}\def\hl@dxL{#8}\def\hl@dxR{#9}%",
        r"  \hl@draw@cont",
        r"}",
        r"\newcommand{\hl@draw@cont}[2]{%",
        r"  \def\hl@dyT{#1}\def\hl@dyB{#2}%",
        r"  \edef\hl@cur{\the\value{abspage}}%",
        r"  \ifnum\hl@dpS=\hl@cur\relax",
        r"    \ifnum\hl@dpE=\hl@cur\relax",
        r"      \ifdim\dimexpr\hl@dyS-\hl@dyE\relax<4pt",
        r"        \hl@box{\hl@dxS}{\dimexpr\hl@dyS-0.20em}{\hl@dxE}{\dimexpr\hl@dyS+0.92em}%",
        r"      \else",
        r"        \hl@box{\hl@dxS}{\dimexpr\hl@dyS-0.20em}{\hl@dxR}{\dimexpr\hl@dyS+0.92em}%",
        r"        \edef\hl@yc{\the\dimexpr\hl@dyS-\hl@dls\relax}%",
        r"        \@whiledim\dimexpr\hl@yc-\hl@dyE\relax>4pt\do{%",
        r"          \hl@box{\hl@dxL}{\dimexpr\hl@yc-0.20em}{\hl@dxR}{\dimexpr\hl@yc+0.92em}%",
        r"          \edef\hl@yc{\the\dimexpr\hl@yc-\hl@dls\relax}%",
        r"        }%",
        r"        \hl@box{\hl@dxL}{\dimexpr\hl@dyE-0.20em}{\hl@dxE}{\dimexpr\hl@dyE+0.92em}%",
        r"      \fi",
        r"    \else",
        r"      \hl@box{\hl@dxS}{\dimexpr\hl@dyS-0.20em}{\hl@dxR}{\dimexpr\hl@dyS+0.92em}%",
        r"      \edef\hl@yc{\the\dimexpr\hl@dyS-\hl@dls\relax}%",
        r"      \@whiledim\dimexpr\hl@yc\relax>\dimexpr\hl@dyB-4pt\relax\do{%",
        r"        \hl@box{\hl@dxL}{\dimexpr\hl@yc-0.20em}{\hl@dxR}{\dimexpr\hl@yc+0.92em}%",
        r"        \edef\hl@yc{\the\dimexpr\hl@yc-\hl@dls\relax}%",
        r"      }%",
        r"    \fi",
        r"  \else",
        r"    \ifnum\hl@dpE=\hl@cur\relax",
        r"      \edef\hl@yc{\the\dimexpr\hl@dyE+\hl@dls\relax}%",
        r"      \@whiledim\dimexpr\hl@yc\relax<\dimexpr\hl@dyT+4pt\relax\do{%",
        r"        \hl@box{\hl@dxL}{\dimexpr\hl@yc-0.20em}{\hl@dxR}{\dimexpr\hl@yc+0.92em}%",
        r"        \edef\hl@yc{\the\dimexpr\hl@yc+\hl@dls\relax}%",
        r"      }%",
        r"      \hl@box{\hl@dxL}{\dimexpr\hl@dyE-0.20em}{\hl@dxE}{\dimexpr\hl@dyE+0.92em}%",
        r"    \fi",
        r"  \fi",
        r"}",
        r"\AddToHook{shipout/background}{%",
        r"  \put(0,-\paperheight){%",
        r"    \begin{tikzpicture}[overlay, x=1pt, y=1pt]",
        r"      \hl@queue",
        r"    \end{tikzpicture}%",
        r"  }%",
        r"}",
        r"\makeatother",
        r"\usepackage{graphicx,booktabs,array,tabularx,longtable,caption,float,placeins,makecell}",
        r"\usepackage{cite}",
        r"\renewcommand{\citedash}{--}",
        r"\newcommand{\upcite}[1]{\textsuperscript{\cite{#1}}}",
        r"\usepackage[hidelinks]{hyperref}",
        r"\linespread{1.25}\selectfont",
        r"\setlength{\parindent}{2em}",
        r"\setlength{\parskip}{0pt}",
        r"\setlength{\emergencystretch}{3em}",
        r"\clubpenalty=10000\widowpenalty=10000",
        r"\setlength{\heavyrulewidth}{1.0pt}",
        r"\setlength{\lightrulewidth}{0.5pt}",
        r"\setlength{\cmidrulewidth}{0.5pt}",
        r"\pagestyle{plain}",
        r"\makeatletter\setlength{\@fptop}{0pt}\setlength{\@fpsep}{10pt}\setlength{\@fpbot}{0pt plus 1fil}\makeatother",
        r"\renewcommand{\topfraction}{0.92}\renewcommand{\bottomfraction}{0.85}\renewcommand{\textfraction}{0.06}\renewcommand{\floatpagefraction}{0.78}",
        r"\DeclareCaptionFont{origcap}{\fontsize{10.5pt}{13.1pt}\selectfont\rmfamily\songti\bfseries}",
        r"\captionsetup{font=origcap,labelfont=origcap,labelsep=quad,skip=4pt}",
        r"\captionsetup[table]{font=origcap,labelfont=origcap,position=top}",
        r"\captionsetup[figure]{font=origcap,labelfont=origcap,position=bottom}",
        r"\newcommand{\origtabnote}[1]{\par\vspace{3pt}{\normalfont\fontsize{9.5pt}{11.8pt}\selectfont\rmfamily\songti\leftskip=0pt\rightskip=0pt\parfillskip=0pt plus 1fil\noindent #1\par}}",
        r"\ctexset{",
        r"  section={",
        r"    format=\raggedright\fontsize{12pt}{15pt}\selectfont\rmfamily\songti\bfseries,",
        r"    aftername=\hspace{0.5em},",
        r"    beforeskip=10pt,",
        r"    afterskip=4pt",
        r"  },",
        r"  subsection={",
        r"    format=\raggedright\fontsize{12pt}{15pt}\selectfont\rmfamily\songti\bfseries,",
        r"    aftername=\hspace{0.5em},",
        r"    beforeskip=6pt,",
        r"    afterskip=2pt",
        r"  }",
        r"}",
        r"\makeatletter",
        r"\renewenvironment{thebibliography}[1]{%",
        r"  \FloatBarrier\par\vspace{12pt}\noindent{\normalfont\fontsize{12pt}{15pt}\selectfont\rmfamily\songti\bfseries 参考文献：}\par\vspace{4pt}%",
        r"  \list{\@biblabel{\@arabic\c@enumiv}}{%",
        r"    \fontsize{10.5pt}{13.1pt}\selectfont\songti",
        r"    \settowidth\labelwidth{\@biblabel{#1}}%",
        r"    \leftmargin\labelwidth\advance\leftmargin\labelsep",
        r"    \itemsep=0.6pt\parsep=0pt\topsep=0pt",
        r"    \usecounter{enumiv}\let\p@enumiv\@empty",
        r"    \renewcommand\theenumiv{\@arabic\c@enumiv}%",
        r"  }\sloppy\clubpenalty4000\widowpenalty4000",
        r"}{\endlist}",
        r"\makeatother",
        "",
        r"\begin{document}",
        r"\begin{center}",
        r"{\heiti\bfseries\fontsize{18pt}{22.5pt}\selectfont 行动者网络视域下粤港澳大湾区高校科技传播的\\转译机制、协同特征与优化路径}",
        r"\end{center}",
        r"\vspace{6pt}",
        "",
        f"\\textbf{{摘要：}}{tex_escape(metadata['abstract_cn'])}",
        "",
        f"\\textbf{{关键词：}}{tex_escape(metadata['keywords_cn'])}",
        "",
        r"\vspace{6pt}",
        r"\begin{center}",
        f"{{\\fontsize{{11.5pt}}{{14pt}}\\selectfont\\bfseries {tex_escape(metadata['title_en'])}}}",
        r"\end{center}",
        r"\vspace{2pt}",
        f"\\noindent{{\\fontsize{{10.5pt}}{{13pt}}\\selectfont\\textbf{{Abstract:}} {tex_escape(metadata['abstract_en'])}}}",
        "",
        r"\vspace{3pt}",
        f"\\noindent{{\\fontsize{{10.5pt}}{{13pt}}\\selectfont\\textbf{{Key words:}} {tex_escape(metadata['keywords_en'])}}}",
        r"\vspace{8pt}",
        "",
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
            out.append(r"\FloatBarrier")
            out.append(f"\\section*{{{tex_escape(blk['title'])}}}")
            out.append("")
        elif tp == "para":
            out.append(render_para_tex(blk["text"], sup_cite=True))
            out.append("")
        elif tp == "table":
            k = blk["key"]
            if k == "A1":
                out.append(make_tex_appendix_longtable(tables["A1"]))
                out.append("")
            else:
                out.append(make_tex_table(tables[k], k))
                out.append("")
        elif tp == "figure":
            fig_idx += 1
            wtex = blk.get("width_tex", r"0.98\textwidth")
            out.append(r"\begin{figure}[htbp]")
            out.append(r"\centering")
            out.append(f"\\includegraphics[width={wtex}]{{figures/{blk['file']}}}")
            out.append(f"\\caption{{{tex_escape(blk['caption'])}}}")
            out.append(f"\\label{{fig:fig{fig_idx}}}")
            if blk.get("note"):
                note_str = blk["note"]
                if note_str.startswith("注："):
                    out.append(f"\\origtabnote{{\\textbf{{注：}}{tex_escape(note_str[2:])}}}")
                else:
                    out.append(f"\\origtabnote{{{tex_escape(note_str)}}}")
            out.append(r"\end{figure}")
            out.append("")

    out.append(r"\begin{thebibliography}{" + str(len(cite_order)) + "}")
    for k in cite_order:
        out.append(f"\\bibitem{{{k}}} {tex_escape(REF_DB[k]['bib'])}")
    out.append(r"\end{thebibliography}")
    out.append(r"\end{document}")

    tex_path = LATEX_DIR / f"{OUT_STEM}.tex"
    tex_path.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote Original-Layout LaTeX -> {tex_path}")
    return tex_path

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

def set_run_font(run, ea_font="宋体", ascii_font="Times New Roman", size_pt=12.0, bold=False, italic=False, superscript=False, highlight=False):
    run.font.name = ascii_font
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.superscript = superscript
    run.font.color.rgb = RGBColor(*BLACK_RGB)
    if highlight:
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW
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

def add_text_runs(p, seg, size_pt, bold=False, highlight=False):

    pos = 0
    for m in P_RE.finditer(seg):
        if m.start() > pos:
            set_run_font(p.add_run(seg[pos:m.start()]), "宋体", "Times New Roman", size_pt=size_pt, bold=bold, highlight=highlight)
        set_run_font(p.add_run("p"), "宋体", "Times New Roman", size_pt=size_pt, bold=bold, italic=True, highlight=highlight)
        pos = m.end()
    if pos < len(seg):
        set_run_font(p.add_run(seg[pos:]), "宋体", "Times New Roman", size_pt=size_pt, bold=bold, highlight=highlight)

def _add_cites_segment(p, seg_text, cite_map, size_pt, highlight=False):
    pos = 0
    for m in CITE_RE.finditer(seg_text):
        seg = seg_text[pos:m.start()]
        if seg:
            add_text_runs(p, seg, size_pt, highlight=highlight)
        keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
        nums = [cite_map[k] for k in keys]
        set_run_font(p.add_run(format_num_ranges(nums)), "宋体", "Times New Roman", size_pt=size_pt, superscript=True, highlight=highlight)
        pos = m.end()
    tail = seg_text[pos:]
    if tail:
        add_text_runs(p, tail, size_pt, highlight=highlight)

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
    for m in HL_RE.finditer(text):
        if m.start() > pos:
            _add_cites_segment(p, text[pos:m.start()], cite_map, size_pt, highlight=False)
        _add_cites_segment(p, m.group(1), cite_map, size_pt, highlight=True)
        pos = m.end()
    if pos < len(text):
        _add_cites_segment(p, text[pos:], cite_map, size_pt, highlight=False)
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

def add_three_line_table(doc, tbl, total_width_cm=14.66, cite_map=None):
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
    font_sz = 7.5 if ncols >= 12 else (8.0 if ncols >= 9 else 8.5 if ncols >= 6 else 9.0)
    cell_lr = 24 if ncols >= 12 else 45

    hdr_row = wtbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))
    for ci, htext in enumerate(tbl["headers"]):
        cell = hdr_row.cells[ci]
        cell.width = Cm(col_widths_cm[ci])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_borders(cell, top=("single", 9), bottom=("single", 6))
        set_cell_margins(cell, top=55, bottom=55, left=cell_lr, right=cell_lr)
        p = cell.paragraphs[0]
        enable_cjk_kinsoku(p)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if tbl["aligns"][ci] == "c" else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.12
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        set_run_font(p.add_run(htext), "宋体", "Times New Roman", size_pt=font_sz, bold=True)

    has_total = (tbl["id"] == "表 2")
    midrules_after = set(tbl.get("midrules_after", []))
    bold_rows = set(tbl.get("bold_rows", []))
    keep_whole = (len(tbl["rows"]) <= 10)
    for ri, rdata in enumerate(tbl["rows"]):
        row = wtbl.rows[ri + 1]
        rPr = row._tr.get_or_add_trPr()
        rPr.append(OxmlElement("w:cantSplit"))
        is_last = (ri == len(tbl["rows"]) - 1)
        is_tot_row = (has_total and is_last)
        is_bold_row = is_tot_row or (ri in bold_rows)
        for ci, val in enumerate(rdata):
            cell = row.cells[ci]
            cell.width = Cm(col_widths_cm[ci])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            top_b = ("single", 6) if is_tot_row else None
            bot_b = ("single", 9) if is_last else (("single", 5) if ri in midrules_after else None)
            set_cell_borders(cell, top=top_b, bottom=bot_b)
            set_cell_margins(cell, top=34, bottom=34, left=cell_lr, right=cell_lr)
            p = cell.paragraphs[0]
            enable_cjk_kinsoku(p)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if tbl["aligns"][ci] == "c" else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.12
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            if keep_whole or is_last:
                p.paragraph_format.keep_with_next = True
            cell_str = str(val)
            if cite_map is not None and CITE_RE.search(cell_str):
                parts = re.split(r"(\[@[^\]]+\])", cell_str)
                for part in parts:
                    if not part:
                        continue
                    mc = CITE_RE.fullmatch(part)
                    if mc:
                        ks = [k.strip().lstrip("@") for k in mc.group(1).split(";")]
                        rc = p.add_run(format_num_ranges([cite_map[k] for k in ks]))
                        rc.font.superscript = True
                        set_run_font(rc, "宋体", "Times New Roman", size_pt=font_sz, bold=is_bold_row)
                    else:
                        set_run_font(p.add_run(part), "宋体", "Times New Roman", size_pt=font_sz, bold=is_bold_row)
            else:
                set_run_font(p.add_run(cell_str), "宋体", "Times New Roman", size_pt=font_sz, bold=is_bold_row)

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
    pabs.paragraph_format.line_spacing = 1.25
    pabs.paragraph_format.space_after = Pt(4)
    set_run_font(pabs.add_run("摘要："), "宋体", "Times New Roman", size_pt=12.0, bold=True)
    set_run_font(pabs.add_run(metadata["abstract_cn"]), "宋体", "Times New Roman", size_pt=12.0)

    pkw = doc.add_paragraph()
    enable_cjk_kinsoku(pkw)
    pkw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pkw.paragraph_format.first_line_indent = Pt(24)
    pkw.paragraph_format.line_spacing = 1.25
    pkw.paragraph_format.space_after = Pt(8)
    set_run_font(pkw.add_run("关键词："), "宋体", "Times New Roman", size_pt=12.0, bold=True)
    set_run_font(pkw.add_run(metadata["keywords_cn"]), "宋体", "Times New Roman", size_pt=12.0)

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
            add_three_line_table(doc, tables[blk["key"]], total_width_cm=14.66, cite_map=cite_map)
        elif tp == "figure":
            fig_num += 1
            img_path = FIG_DIR / blk["file"]
            assert img_path.exists(), f"Missing figure: {img_path}"
            pi = doc.add_paragraph()
            pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pi.paragraph_format.space_before = Pt(8)
            pi.paragraph_format.space_after = Pt(2)
            pi.paragraph_format.keep_with_next = True
            pi.add_run().add_picture(str(img_path), width=Cm(blk.get("width_cm", 14.6)))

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
