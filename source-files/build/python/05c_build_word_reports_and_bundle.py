import csv
import importlib.util
import json
import pathlib
import re
import shutil
import sys
import urllib.parse
import zipfile

import docx
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parents[1]
DST_DIR = BASE_DIR.parent / "academic management"
sys.path.insert(0, str(SCRIPT_DIR))

from manuscript_content import BLOCKS, METADATA
from manuscript_refs_and_tables import REF_DB, build_all_tables

spec04 = importlib.util.spec_from_file_location("b04m", SCRIPT_DIR / "04_build_latex_and_word.py")
b04 = importlib.util.module_from_spec(spec04)
spec04.loader.exec_module(b04)

spec05 = importlib.util.spec_from_file_location("b05m", SCRIPT_DIR / "05_build_highlighted_report.py")
b05 = importlib.util.module_from_spec(spec05)
spec05.loader.exec_module(b05)

STEM = "行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径"
BUNDLE_NAME = "粤港澳大湾区高校科技传播研究_协同共享包.zip"
REPORT_FIG_DIR = BASE_DIR / "build" / "latex" / "report" / "figures"
EVID_DIR = REPORT_FIG_DIR / "evidence"
CODE_DIR = REPORT_FIG_DIR / "code_evidence"
PROJ_DIR = REPORT_FIG_DIR / "projects"
MAIN_FIG_DIR = BASE_DIR / "build" / "latex" / "journal" / "figures"

CODE_EVID_MAP = {
    "2.3": ("对应第 2.3 节与表 4：加权网络构建、强度、中心性、密度与 Louvain 划分代码及结果", "code_sec23.png"),
    "3.2": ("对应第 3.2 节与表 7、表 8：7 类合作方分组检验、46 项逐一移除与港科大单年联系检验代码及运行结果", "code_sec31.png"),
    "4.1": ("对应表 10：节点强度、中心性、密度、Louvain 划分、零模型与情景指标代码及结果", "code_sec41.png"),
    "4.2": ("对应第 4.2 节与独立复核：QAP 矩阵重排、子网随机拆分及 Python 96 项交叉复核代码及运行结果", "code_sec43.png"),
    "4.4": ("对应第 4.4 节与表 11：经费或专用设施依托检验、55 组合多重比较校正与港粤差距拆解代码及运行结果", "code_sec42.png"),
}
TABLE_CODE_MAP = {
    "T_CARRIER_FAM": ("对应表 5 与表 6：非人载体分布、同项搭配矩阵、Curveball 万次零模型、23436 方案枚举与同类高校内重排代码及运行结果", "code_sec32.png"),
}
FIG_CODE_MAP = {
    "fig1_relational_translation.png": ("对应图 1：人类行动者协同网络布局、标签防碰撞校验与黑白出图代码及运行结果", "code_fig1.png"),
    "fig3_synergy_network.png": ("对应图 4：完整协同网络三环布局、曲弧共办连线与散点绘图代码及运行结果", "code_fig4.png"),
}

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


def init_orig_doc():
    doc = docx.Document()
    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.54)
        sec.bottom_margin = Cm(2.54)
        sec.left_margin = Cm(3.17)
        sec.right_margin = Cm(3.17)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    return doc


def set_cell_box_border(cell, color="666666", sz="6"):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="70" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/>'
        f'<w:left w:w="90" w:type="dxa"/><w:right w:w="90" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def set_cell_noborder(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/><w:left w:val="none"/>'
        f'<w:bottom w:val="none"/><w:right w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)


def add_hl_para_with_cites(doc, raw_text, cite_map, size_pt=12.0, fli_pt=24.0, line_spacing=1.25):
    p = doc.add_paragraph()
    b04.enable_cjk_kinsoku(p)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Pt(fli_pt)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = line_spacing

    hl_tokens = re.split(r"(\[\[HL:.*?\]\])", raw_text)
    for htok in hl_tokens:
        if not htok:
            continue
        is_hl = htok.startswith("[[HL:") and htok.endswith("]]")
        seg = htok[5:-2] if is_hl else htok
        parts = b04.CITE_RE.split(seg)
        for idx, part in enumerate(parts):
            if not part:
                continue
            if idx % 2 == 1:
                keys = [x.strip().lstrip("@") for x in part.split(";")]
                nums = sorted(set(cite_map[k] for k in keys))
                r = p.add_run(b04.format_num_ranges(nums))
                r.font.superscript = True
                b04.set_run_font(r, "宋体", "Times New Roman", size_pt=size_pt)
                if is_hl:
                    r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            else:
                r = p.add_run(part)
                b04.set_run_font(r, "宋体", "Times New Roman", size_pt=size_pt)
                if is_hl:
                    r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return p


def fill_evid_cell(cell, letter, ref_tag, png_name, quote_text, img_w_cm):
    set_cell_box_border(cell)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(2)
    b04.set_run_font(p0.add_run(ref_tag), "宋体", "Times New Roman", size_pt=9.0, bold=True)

    img_path = EVID_DIR / png_name
    if img_path.exists():
        pi = cell.add_paragraph()
        pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pi.paragraph_format.space_before = Pt(0)
        pi.paragraph_format.space_after = Pt(3)
        pi.add_run().add_picture(str(img_path), width=Cm(img_w_cm))

    pq = cell.add_paragraph()
    b04.enable_cjk_kinsoku(pq)
    pq.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pq.paragraph_format.space_before = Pt(0)
    pq.paragraph_format.space_after = Pt(0)
    pq.paragraph_format.line_spacing = 1.18
    b04.set_run_font(pq.add_run(f"{letter}. "), "宋体", "Times New Roman", size_pt=9.0, bold=True)
    b04.set_run_font(pq.add_run(quote_text), "宋体", "Times New Roman", size_pt=9.0)


def add_evid_group_word(doc, raw_para_text, cite_keys, cite_map, evid_manifest):
    items = []
    for k in cite_keys:
        ek = b05.resolve_evid_key("", raw_para_text, k)
        if ek and ek in evid_manifest:
            qt = b05.extract_body_quote_for_key(raw_para_text, k)
            items.append((f"[{cite_map[k]}]", evid_manifest[ek]["png"], qt))
    letters = "abcdefghijklmnopqrstuvwxyz"
    i = 0
    while i < len(items):
        rem = len(items) - i
        if rem == 1:
            t = doc.add_table(rows=1, cols=1)
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            t.columns[0].width = Cm(10.0)
            c = t.cell(0, 0)
            c.width = Cm(10.0)
            rtag, png_nm, qt = items[i]
            fill_evid_cell(c, letters[i], rtag, png_nm, qt, 9.4)
            i += 1
        else:
            t = doc.add_table(rows=1, cols=3)
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            widths = [Cm(7.1), Cm(0.46), Cm(7.1)]
            for ci, w in enumerate(widths):
                t.columns[ci].width = w
                t.cell(0, ci).width = w
            set_cell_noborder(t.cell(0, 1))
            r1, p1, q1 = items[i]
            r2, p2, q2 = items[i + 1]
            fill_evid_cell(t.cell(0, 0), letters[i], r1, p1, q1, 6.6)
            fill_evid_cell(t.cell(0, 2), letters[i + 1], r2, p2, q2, 6.6)
            i += 2
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(4)


def add_code_card_pair_word(doc, title_c, fn_c):
    img_path = CODE_DIR / fn_c
    if not img_path.exists():
        return
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.columns[0].width = Cm(14.66)
    c = t.cell(0, 0)
    c.width = Cm(14.66)
    set_cell_box_border(c)
    p0 = c.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(3)
    b04.set_run_font(p0.add_run(title_c), "宋体", "Times New Roman", size_pt=9.0, bold=True)
    pi = c.add_paragraph()
    pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pi.paragraph_format.space_before = Pt(0)
    pi.paragraph_format.space_after = Pt(0)
    pi.add_run().add_picture(str(img_path), width=Cm(14.1))
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_code_card_word(doc, sub_num):
    if sub_num not in CODE_EVID_MAP:
        return
    title_c, fn_c = CODE_EVID_MAP[sub_num]
    add_code_card_pair_word(doc, title_c, fn_c)


def fill_inline_proj_cell(cell, pid, fn_p, hdr_text, url_raw, img_w_cm=6.5):
    set_cell_box_border(cell)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    url_disp = urllib.parse.unquote(url_raw.strip())
    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(2)
    p0.paragraph_format.line_spacing = 1.12
    b04.set_run_font(p0.add_run(f"[{pid}] "), "宋体", "Times New Roman", size_pt=8.2, bold=True)
    b04.set_run_font(p0.add_run(hdr_text), "宋体", "Times New Roman", size_pt=8.2)
    shot = PROJ_DIR / fn_p
    if shot.exists() and shot.stat().st_size > 2000:
        pi = cell.add_paragraph()
        pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pi.paragraph_format.space_before = Pt(1)
        pi.paragraph_format.space_after = Pt(2)
        pi.add_run().add_picture(str(shot), width=Cm(img_w_cm))
    pu = cell.add_paragraph()
    pu.paragraph_format.space_before = Pt(0)
    pu.paragraph_format.space_after = Pt(0)
    pu.paragraph_format.line_spacing = 1.05
    b04.set_run_font(pu.add_run(url_disp), "宋体", "Times New Roman", size_pt=6.8)


def add_inline_proj_group_word(doc, specs):
    for idx in range(0, len(specs), 2):
        if idx + 1 < len(specs):
            t = doc.add_table(rows=1, cols=3)
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            widths = [Cm(7.1), Cm(0.46), Cm(7.1)]
            for ci, w in enumerate(widths):
                t.columns[ci].width = w
                t.cell(0, ci).width = w
            set_cell_noborder(t.cell(0, 1))
            fill_inline_proj_cell(t.cell(0, 0), *specs[idx], img_w_cm=6.5)
            fill_inline_proj_cell(t.cell(0, 2), *specs[idx + 1], img_w_cm=6.5)
        else:
            t = doc.add_table(rows=1, cols=1)
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            t.columns[0].width = Cm(9.2)
            t.cell(0, 0).width = Cm(9.2)
            fill_inline_proj_cell(t.cell(0, 0), *specs[idx], img_w_cm=8.5)
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(3)


def add_report_part1_body(doc, tables, cite_map, evid_manifest):
    proj_csv = BASE_DIR / "data" / "coded_dataset" / "01_gba_46_projects_coding.csv"
    proj_by_id = {r["id"]: r for r in csv.DictReader(open(proj_csv, encoding="utf-8-sig"))}
    sec21_window_specs = [
        ("P18", "P18_prep2020.png", "澳门科技大学，就澳门科普卫星相关活动签署关于澳门科普卫星创意、设计、研究的谅解备忘录，2020年11月筹备记录", "https://www.must.edu.mo/id-13630/article/view/id-20091.html?locale=zh_CN"),
        ("P10", "P10_2021.png", "南方科技大学，理学院党委“两颗种子”计划第一课开讲，2021年3月启动记录", "https://newshub.sustech.edu.cn/html/202012/39828.html"),
        ("P03", "P03_2026.png", "广东工业大学，2026年穗港中学生科技创新工作坊，香港林大辉中学参与，2026年续办记录", "https://cxcy.gdut.edu.cn/info/1080/3770.htm"),
        ("P28", "P28.png", "深圳大学，实验动物科普教育基地连续两年亮相西丽湖论坛Open Day校园开放日，2025至2026年续办记录", "https://med.szu.edu.cn/xwzx/xbxw/content_12437"),
        ("P46", "P46_2026.png", "澳门大学，中华医药研究院2026年开放日活动，2026年1月续办记录", "https://sklmqcm.um.edu.mo/20260116n/?lang=zh-hant"),
    ]
    sec21_cross_specs = [
        (pid, f"{pid}.png", f"{proj_by_id[pid]['university']}，{re.sub(r'（([^）]+)）', r' \1', proj_by_id[pid]['title'])}，{proj_by_id[pid]['years']}", proj_by_id[pid]["official_url"].strip())
        for pid in ("P05", "P06", "P23", "P35", "P41")
    ]
    pt = doc.add_paragraph()
    pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pt.paragraph_format.space_before = Pt(4)
    pt.paragraph_format.space_after = Pt(10)
    pt.paragraph_format.line_spacing = 1.25
    b04.set_run_font(pt.add_run(METADATA["title_cn"]), "黑体", "Times New Roman", size_pt=18.0, bold=True)

    pabs = doc.add_paragraph()
    b04.enable_cjk_kinsoku(pabs)
    pabs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pabs.paragraph_format.first_line_indent = Pt(24)
    pabs.paragraph_format.line_spacing = 1.25
    pabs.paragraph_format.space_after = Pt(3)
    b04.set_run_font(pabs.add_run("摘要："), "宋体", "Times New Roman", size_pt=12.0, bold=True)
    b04.set_run_font(pabs.add_run(METADATA["abstract_cn"]), "宋体", "Times New Roman", size_pt=12.0)

    pkw = doc.add_paragraph()
    b04.enable_cjk_kinsoku(pkw)
    pkw.paragraph_format.first_line_indent = Pt(24)
    pkw.paragraph_format.line_spacing = 1.25
    pkw.paragraph_format.space_after = Pt(8)
    b04.set_run_font(pkw.add_run("关键词："), "宋体", "Times New Roman", size_pt=12.0, bold=True)
    b04.set_run_font(pkw.add_run(METADATA["keywords_cn"]), "宋体", "Times New Roman", size_pt=12.0)

    pet = doc.add_paragraph()
    pet.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pet.paragraph_format.space_before = Pt(4)
    pet.paragraph_format.space_after = Pt(4)
    pet.paragraph_format.line_spacing = 1.20
    b04.set_run_font(pet.add_run(METADATA["title_en"]), "宋体", "Times New Roman", size_pt=11.5, bold=True)

    peabs = doc.add_paragraph()
    peabs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    peabs.paragraph_format.line_spacing = 1.20
    peabs.paragraph_format.space_after = Pt(4)
    b04.set_run_font(peabs.add_run("Abstract: "), "宋体", "Times New Roman", size_pt=10.5, bold=True)
    b04.set_run_font(peabs.add_run(METADATA["abstract_en"]), "宋体", "Times New Roman", size_pt=10.5)

    pekw = doc.add_paragraph()
    pekw.paragraph_format.line_spacing = 1.20
    pekw.paragraph_format.space_after = Pt(10)
    b04.set_run_font(pekw.add_run("Key words: "), "宋体", "Times New Roman", size_pt=10.5, bold=True)
    b04.set_run_font(pekw.add_run(METADATA["keywords_en"]), "宋体", "Times New Roman", size_pt=10.5)

    fig_num = 0
    cur_sub = None
    for blk in BLOCKS:
        tp = blk["type"]
        if tp == "appendix_heading":
            break
        if tp == "section":
            if cur_sub is not None:
                add_code_card_word(doc, cur_sub)
                cur_sub = None
            ph = doc.add_paragraph()
            ph.paragraph_format.space_before = Pt(12)
            ph.paragraph_format.space_after = Pt(4)
            ph.paragraph_format.line_spacing = 1.25
            ph.paragraph_format.keep_with_next = True
            b04.set_run_font(ph.add_run(f"{blk['num']} {blk['title']}"), "宋体", "Times New Roman", size_pt=12.0, bold=True)
        elif tp == "subsection":
            if cur_sub is not None:
                add_code_card_word(doc, cur_sub)
            cur_sub = blk["num"]
            ph = doc.add_paragraph()
            ph.paragraph_format.space_before = Pt(8)
            ph.paragraph_format.space_after = Pt(2)
            ph.paragraph_format.line_spacing = 1.25
            ph.paragraph_format.keep_with_next = True
            b04.set_run_font(ph.add_run(f"{blk['num']} {blk['title']}"), "宋体", "Times New Roman", size_pt=12.0, bold=True)
        elif tp == "para":
            add_hl_para_with_cites(doc, blk["text"], cite_map, size_pt=12.0, fli_pt=24.0, line_spacing=1.25)
            p_keys = []
            for m in b04.CITE_RE.finditer(blk["text"]):
                for k in [x.strip().lstrip("@") for x in m.group(1).split(";")]:
                    if k not in p_keys:
                        p_keys.append(k)
            if p_keys:
                add_evid_group_word(doc, blk["text"], p_keys, cite_map, evid_manifest)
            if "澳门科普卫星项目在2020至2021年的筹备记录" in blk["text"]:
                add_inline_proj_group_word(doc, sec21_window_specs)
            if "P05、P06、P23、P35和P41为粤港澳跨地区联合组织的科技传播项目" in blk["text"]:
                add_inline_proj_group_word(doc, sec21_cross_specs)
        elif tp == "table":
            tbl_obj = tables[blk["key"]]
            b04.add_three_line_table(doc, tbl_obj, total_width_cm=14.66, cite_map=cite_map)
            t_cite_rows = []
            t_keys = []
            for row in tbl_obj.get("rows", []):
                for cell in row:
                    cs = str(cell)
                    if b04.CITE_RE.search(cs):
                        t_cite_rows.append(cs if cs.endswith("。") else cs + "。")
                        for m in b04.CITE_RE.finditer(cs):
                            for k in [x.strip().lstrip("@") for x in m.group(1).split(";")]:
                                if k not in t_keys:
                                    t_keys.append(k)
            if t_keys:
                add_evid_group_word(doc, "".join(t_cite_rows), t_keys, cite_map, evid_manifest)
            if blk["key"] in TABLE_CODE_MAP:
                add_code_card_pair_word(doc, *TABLE_CODE_MAP[blk["key"]])
        elif tp == "figure":
            fig_num += 1
            img_path = MAIN_FIG_DIR / blk["file"]
            pi = doc.add_paragraph()
            pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pi.paragraph_format.space_before = Pt(8)
            pi.paragraph_format.space_after = Pt(2)
            pi.paragraph_format.keep_with_next = True
            pi.add_run().add_picture(str(img_path), width=Cm(blk.get("width_cm", 14.5)))

            pfcap = doc.add_paragraph()
            pfcap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pfcap.paragraph_format.space_before = Pt(2)
            pfcap.paragraph_format.space_after = Pt(2 if blk.get("note") else 8)
            pfcap.paragraph_format.line_spacing = 1.25
            b04.set_run_font(pfcap.add_run(f"图 {fig_num}  {blk['caption']}"), "宋体", "Times New Roman", size_pt=10.5, bold=True)
            if blk.get("note"):
                pfn = doc.add_paragraph()
                b04.enable_cjk_kinsoku(pfn)
                pfn.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                pfn.paragraph_format.space_before = Pt(0)
                pfn.paragraph_format.space_after = Pt(8)
                pfn.paragraph_format.line_spacing = 1.15
                b04.set_run_font(pfn.add_run("注："), "宋体", "Times New Roman", size_pt=9.5, bold=True)
                b04.set_run_font(pfn.add_run(blk["note"][2:]), "宋体", "Times New Roman", size_pt=9.5)
            if blk["file"] in FIG_CODE_MAP:
                add_code_card_pair_word(doc, *FIG_CODE_MAP[blk["file"]])
    if cur_sub is not None:
        add_code_card_word(doc, cur_sub)


def fill_proj_cell(cell, pr):
    set_cell_box_border(cell)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    pid = pr["id"]
    clean_title = re.sub(r"（([^）]+)）", r" \1", pr["title"])
    hdr = f"{pr['university']}，{clean_title}，{pr['years']}"
    url_disp = urllib.parse.unquote(pr["official_url"].strip())

    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(2)
    p0.paragraph_format.line_spacing = 1.12
    b04.set_run_font(p0.add_run(f"[{pid}] "), "宋体", "Times New Roman", size_pt=8.2, bold=True)
    b04.set_run_font(p0.add_run(hdr), "宋体", "Times New Roman", size_pt=8.2)

    shot = PROJ_DIR / f"{pid}.png"
    if shot.exists() and shot.stat().st_size > 2000:
        pi = cell.add_paragraph()
        pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pi.paragraph_format.space_before = Pt(1)
        pi.paragraph_format.space_after = Pt(2)
        pi.add_run().add_picture(str(shot), width=Cm(6.5))
    else:
        fb = CLEAN_FALLBACK_EXCERPTS.get(pid, f"官网页面暂不可访问，公开编码记录涉及载体：{pr.get('named_tech', '')}。")
        pf = cell.add_paragraph()
        pf.paragraph_format.space_before = Pt(1)
        pf.paragraph_format.space_after = Pt(2)
        pf.paragraph_format.line_spacing = 1.12
        b04.set_run_font(pf.add_run(fb), "宋体", "Times New Roman", size_pt=7.8)

    pu = cell.add_paragraph()
    pu.paragraph_format.space_before = Pt(0)
    pu.paragraph_format.space_after = Pt(0)
    pu.paragraph_format.line_spacing = 1.05
    b04.set_run_font(pu.add_run(url_disp), "宋体", "Times New Roman", size_pt=6.8)


def add_report_part2_body(doc, tables, cite_order, start_page_break=False):
    if start_page_break:
        doc.add_page_break()
    ph = doc.add_paragraph()
    ph.paragraph_format.space_before = Pt(6)
    ph.paragraph_format.space_after = Pt(4)
    ph.paragraph_format.keep_with_next = True
    b04.set_run_font(ph.add_run("附录 A  项目编码索引"), "宋体", "Times New Roman", size_pt=12.0, bold=True)
    b04.add_three_line_table(doc, tables["A1"], total_width_cm=14.66)

    psh = doc.add_paragraph()
    psh.paragraph_format.space_before = Pt(10)
    psh.paragraph_format.space_after = Pt(6)
    psh.paragraph_format.keep_with_next = True
    b04.set_run_font(psh.add_run("附  46项科技传播项目高校官网 P01—P46"), "宋体", "Times New Roman", size_pt=12.0, bold=True)

    proj_csv = BASE_DIR / "data" / "coded_dataset" / "01_gba_46_projects_coding.csv"
    proj_rows = list(csv.DictReader(open(proj_csv, encoding="utf-8-sig")))
    for idx in range(0, len(proj_rows), 2):
        t = doc.add_table(rows=1, cols=3)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        widths = [Cm(7.1), Cm(0.46), Cm(7.1)]
        for ci, w in enumerate(widths):
            t.columns[ci].width = w
            t.cell(0, ci).width = w
        set_cell_noborder(t.cell(0, 1))
        fill_proj_cell(t.cell(0, 0), proj_rows[idx])
        if idx + 1 < len(proj_rows):
            fill_proj_cell(t.cell(0, 2), proj_rows[idx + 1])
        else:
            set_cell_noborder(t.cell(0, 2))
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(3)

    prh = doc.add_paragraph()
    prh.paragraph_format.space_before = Pt(12)
    prh.paragraph_format.space_after = Pt(4)
    prh.paragraph_format.keep_with_next = True
    b04.set_run_font(prh.add_run("参考文献："), "宋体", "Times New Roman", size_pt=12.0, bold=True)
    for idx, k in enumerate(cite_order, start=1):
        pr = doc.add_paragraph()
        b04.enable_cjk_kinsoku(pr)
        pr.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pr.paragraph_format.left_indent = Pt(21)
        pr.paragraph_format.first_line_indent = Pt(-21)
        pr.paragraph_format.line_spacing = 1.20
        pr.paragraph_format.space_after = Pt(1.5)
        b04.set_run_font(pr.add_run(f"[{idx}] {REF_DB[k]['bib']}"), "宋体", "Times New Roman", size_pt=10.5)


def build_blind_word_tables():
    icr_dir = BASE_DIR / "data" / "intercoder_reliability"
    manual_docx = icr_dir / "01_coding_manual.docx"
    if manual_docx.exists():
        shutil.copy2(manual_docx, icr_dir / "w_01_coding_manual.docx")

    for csv_name, out_name, doc_title in [
        ("02_blind_sample_15_for_coder2.csv", "w_02_blind_sample_15_for_coder2.docx", "双人独立盲评编码工作表：分层随机抽取 15 项"),
        ("03_blind_full_46_for_coder2.csv", "w_03_blind_full_46_for_coder2.docx", "双人独立盲评编码工作表：全样本 46 项"),
    ]:
        cp = icr_dir / csv_name
        if not cp.exists():
            continue
        rows = list(csv.DictReader(open(cp, encoding="utf-8-sig")))
        doc = init_orig_doc()
        pt = doc.add_paragraph()
        pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pt.paragraph_format.space_after = Pt(8)
        b04.set_run_font(pt.add_run(doc_title), "黑体", "Times New Roman", size_pt=14.0, bold=True)
        pn = doc.add_paragraph()
        pn.paragraph_format.space_after = Pt(6)
        b04.set_run_font(pn.add_run("填写说明：请对照 w_01_coding_manual.docx 与 raw_projects/ 原始文本独立填入 T、H、C、X、R、V、年数 w、经费 fund 与非人载体 N01—N10，亦可在同名 CSV 中填报后运行 07_intercoder_reliability.py 自动核算信度。"), "宋体", "Times New Roman", size_pt=9.5)

        t = doc.add_table(rows=1 + len(rows), cols=11)
        t.style = "Table Grid"
        hdrs = ["编号", "牵头高校与项目名称", "年份", "T", "H", "C", "X", "R", "V", "w/经费", "N01—N10"]
        for ci, h in enumerate(hdrs):
            p = t.rows[0].cells[ci].paragraphs[0]
            b04.set_run_font(p.add_run(h), "宋体", "Times New Roman", size_pt=8.5, bold=True)
        for ri, r in enumerate(rows, start=1):
            vals = [r["id"], f"{r['university']}，{re.sub(r'（([^）]+)）', r' \1', r['title'])}", r["years"], "", "", "", "", "", "", "", ""]
            for ci, v in enumerate(vals):
                p = t.rows[ri].cells[ci].paragraphs[0]
                b04.set_run_font(p.add_run(v), "宋体", "Times New Roman", size_pt=8.0)
        doc.save(str(icr_dir / out_name))


def write_bundle_readme(icr_dir):
    readme_md = BASE_DIR / "data" / "intercoder_reliability" / "README_协同研究与复现说明.md"
    lines = [
        "# 粤港澳大湾区高校科技传播研究协同共享包说明",
        "",
        "## 一、目录结构",
        "",
        "- `01_论文与研究报告/`：期刊单栏 PDF、全部对应 `w_` 前缀 Word 文档、完整高亮研究报告、上下拆分报告及只读基准原稿。",
        "- `02_双人独立编码盲评包/`：完整编码规则手册 Markdown 与 `w_` Word、分层随机抽取 15 项盲评表与全样本 46 项盲评表 CSV 与 `w_` Word，以及全部 46 项官方页面原始文本 `raw_projects/` 与 2026 回查文本 `raw_followup_2026/`。",
        "- `03_编码数据与分析结果/`：主编码 CSV、R 统计与零模型检验结果表、JSON 输出，以及 Gephi 兼容的 `.graphml` 网络文件与 UCINET 兼容的加权邻接矩阵 CSV。",
        "- `04_无注释分析与制图代码/`：全部无注释 Python 与 R 分析、绘图、复核与构建源码及 LaTeX 源稿。",
        "- `05_核心参考文献PDF/`：正文全部引用文献的原始 PDF 归档。",
        "",
        "## 二、双人独立编码与信度计算步骤",
        "",
        "1. 第二位研究者查阅 `02_双人独立编码盲评包/w_01_coding_manual.docx` 熟悉全部变量判定标准与排除说明。",
        "2. 依据 `02_双人独立编码盲评包/raw_projects/` 原始官网文本，在 `02_blind_sample_15_for_coder2.csv` 或全样本 46 项表中独立填报各列，全程不翻阅 `03_编码数据与分析结果/` 中的主编码表。",
        "3. 将填好的 CSV 发回并覆盖至 `data/intercoder_reliability/02_blind_sample_15_for_coder2.csv`，执行：",
        "   `python build/python/07_intercoder_reliability.py --evaluate data/intercoder_reliability/02_blind_sample_15_for_coder2.csv`",
        "4. 脚本将自动输出一致率、Cohen's κ、Gwet's AC1、Krippendorff's α、载体微平均与 Jaccard 相似系数，并生成分歧裁定表 `disagreement_adjudication_log.csv`。",
        "",
        "## 三、完整复现命令",
        "",
        "- R 加权网络与零模型检验分析：`Rscript build/r/03_translation_synergy_analysis.R`",
        "- R 独立 igraph 复核：`Rscript build/r/02_network_analysis.R`",
        "- R 黑白期刊图生成：`Rscript build/r/04_generate_figures.R`",
        "- Python 全稿 96 项数值交叉复核：`python build/python/06_verify_section34.py`",
        "- 同步生成全部 `w_` Word 文档并更新共享压缩包：`python build/python/05c_build_word_reports_and_bundle.py`",
    ]
    readme_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    doc = init_orig_doc()
    for ln in lines:
        if ln.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(8)
            b04.set_run_font(p.add_run(ln[2:]), "黑体", "Times New Roman", size_pt=15.0, bold=True)
        elif ln.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            b04.set_run_font(p.add_run(ln[3:]), "宋体", "Times New Roman", size_pt=12.0, bold=True)
        elif ln.strip():
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.25
            p.paragraph_format.space_after = Pt(2)
            b04.set_run_font(p.add_run(ln.replace("`", "")), "宋体", "Times New Roman", size_pt=11.0)
    doc.save(str(icr_dir / "w_README_协同研究与复现说明.docx"))


def build_share_zip():
    zip_path = BASE_DIR / BUNDLE_NAME
    icr_dir = BASE_DIR / "data" / "intercoder_reliability"
    write_bundle_readme(icr_dir)

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        def add_file(src, arc):
            if src.exists() and src.is_file():
                zf.write(src, arc)

        add_file(icr_dir / "README_协同研究与复现说明.md", "README_协同研究与复现说明.md")
        add_file(icr_dir / "w_README_协同研究与复现说明.docx", "w_README_协同研究与复现说明.docx")

        root_docs = [
            f"{STEM}_latex.pdf",
            f"{STEM}_word.docx",
            f"w_{STEM}_latex.docx",
            f"{STEM}_report.pdf",
            f"w_{STEM}_report.docx",
            f"1_{STEM}_report.pdf",
            f"w_1_{STEM}_report.docx",
            f"2_{STEM}_report.pdf",
            f"w_2_{STEM}_report.docx",
            f"{STEM}_original.docx",
        ]
        built_report = BASE_DIR / "build" / "latex" / "report" / f"{STEM}.pdf"
        for fn in root_docs:
            src_fp = BASE_DIR / fn
            if fn == f"{STEM}_report.pdf" and built_report.exists():
                if not src_fp.exists() or built_report.stat().st_mtime > src_fp.stat().st_mtime:
                    src_fp = built_report
            add_file(src_fp, f"01_论文与研究报告/{fn}")

        for fp in sorted(icr_dir.glob("*")):
            if fp.is_file() and not fp.name.startswith(("README_", "w_README_")):
                add_file(fp, f"02_双人独立编码盲评包/{fp.name}")
        for fp in sorted((BASE_DIR / "data" / "raw_projects").glob("*.txt")):
            add_file(fp, f"02_双人独立编码盲评包/raw_projects/{fp.name}")
        for fp in sorted((BASE_DIR / "data" / "raw_followup_2026").glob("*.txt")):
            add_file(fp, f"02_双人独立编码盲评包/raw_followup_2026/{fp.name}")

        for fp in sorted((BASE_DIR / "data" / "coded_dataset").glob("*.csv")):
            add_file(fp, f"03_编码数据与分析结果/coded_dataset/{fp.name}")
        for fp in sorted((BASE_DIR / "data" / "tables").glob("*.csv")):
            add_file(fp, f"03_编码数据与分析结果/tables/{fp.name}")
        for fp in sorted((BASE_DIR / "data" / "network_analysis").glob("*")):
            if fp.is_file():
                add_file(fp, f"03_编码数据与分析结果/network_analysis/{fp.name}")
        for fp in sorted((BASE_DIR / "data" / "network_analysis" / "section34").glob("*")):
            if fp.is_file():
                add_file(fp, f"03_编码数据与分析结果/network_analysis/section34/{fp.name}")

        for fp in sorted((BASE_DIR / "build" / "python").glob("*.py")):
            add_file(fp, f"04_无注释分析与制图代码/python/{fp.name}")
        for fp in sorted((BASE_DIR / "build" / "r").glob("*.R")):
            add_file(fp, f"04_无注释分析与制图代码/r/{fp.name}")
        add_file(BASE_DIR / "build" / "latex" / "journal" / f"{STEM}.tex", f"04_无注释分析与制图代码/latex/journal/{STEM}.tex")
        add_file(BASE_DIR / "build" / "latex" / "report" / f"{STEM}.tex", f"04_无注释分析与制图代码/latex/report/{STEM}.tex")

        for fp in sorted((BASE_DIR / "reference" / "core").glob("*.pdf")):
            add_file(fp, f"05_核心参考文献PDF/{fp.name}")

    print(f"Built shareable bundle -> {zip_path.name} ({zip_path.stat().st_size:,} B)")
    return zip_path


def main():
    cite_order, cite_map = b04.extract_citation_order(BLOCKS)
    tables = build_all_tables()
    evid_manifest = json.loads((EVID_DIR / "evidence_manifest.json").read_text(encoding="utf-8"))

    word_main = BASE_DIR / f"{STEM}_word.docx"
    if word_main.exists():
        shutil.copy2(word_main, BASE_DIR / f"w_{STEM}_latex.docx")
        print(f"Wrote w_{STEM}_latex.docx")

    doc_p1 = init_orig_doc()
    add_report_part1_body(doc_p1, tables, cite_map, evid_manifest)
    p1_out = BASE_DIR / f"w_1_{STEM}_report.docx"
    doc_p1.save(str(p1_out))
    print(f"Wrote {p1_out.name}")

    doc_p2 = init_orig_doc()
    add_report_part2_body(doc_p2, tables, cite_order, start_page_break=False)
    p2_out = BASE_DIR / f"w_2_{STEM}_report.docx"
    doc_p2.save(str(p2_out))
    print(f"Wrote {p2_out.name}")

    doc_full = init_orig_doc()
    add_report_part1_body(doc_full, tables, cite_map, evid_manifest)
    add_report_part2_body(doc_full, tables, cite_order, start_page_break=True)
    full_out = BASE_DIR / f"w_{STEM}_report.docx"
    doc_full.save(str(full_out))
    print(f"Wrote {full_out.name}")

    build_blind_word_tables()
    zip_path = build_share_zip()

    if DST_DIR.exists():
        built_report = BASE_DIR / "build" / "latex" / "report" / f"{STEM}.pdf"
        for fn in [
            f"{STEM}_latex.pdf",
            f"{STEM}_word.docx",
            f"{STEM}_report.pdf",
            f"1_{STEM}_report.pdf",
            f"2_{STEM}_report.pdf",
            f"w_{STEM}_latex.docx",
            f"w_{STEM}_report.docx",
            f"w_1_{STEM}_report.docx",
            f"w_2_{STEM}_report.docx",
            BUNDLE_NAME,
        ]:
            src_fp = BASE_DIR / fn
            if fn == f"{STEM}_report.pdf" and built_report.exists():
                if not src_fp.exists() or built_report.stat().st_mtime > src_fp.stat().st_mtime:
                    src_fp = built_report
            if src_fp.exists():
                shutil.copy2(src_fp, DST_DIR / fn)
        icr_dst = DST_DIR / "data" / "intercoder_reliability"
        icr_dst.mkdir(parents=True, exist_ok=True)
        for fp in (BASE_DIR / "data" / "intercoder_reliability").glob("*"):
            if fp.is_file():
                shutil.copy2(fp, icr_dst / fp.name)
        for fp in (BASE_DIR / "build" / "python").glob("*.py"):
            shutil.copy2(fp, DST_DIR / "build" / "python" / fp.name)
        for fp in (BASE_DIR / "build" / "r").glob("*.R"):
            shutil.copy2(fp, DST_DIR / "build" / "r" / fp.name)
        net_dst = DST_DIR / "data" / "network_analysis"
        net_dst.mkdir(parents=True, exist_ok=True)
        for fp in (BASE_DIR / "data" / "network_analysis").glob("*"):
            if fp.is_file():
                shutil.copy2(fp, net_dst / fp.name)
        s34_dst = net_dst / "section34"
        s34_dst.mkdir(parents=True, exist_ok=True)
        for fp in (BASE_DIR / "data" / "network_analysis" / "section34").glob("*"):
            if fp.is_file():
                shutil.copy2(fp, s34_dst / fp.name)
        print(f"Synced all w_*.docx, intercoder_reliability/, scripts, network files, and {BUNDLE_NAME} -> {DST_DIR.name}")


if __name__ == "__main__":
    main()
