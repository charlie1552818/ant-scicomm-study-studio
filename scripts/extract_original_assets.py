# -*- coding: utf-8 -*-
"""
Extract all 10 visual stimuli (8 tables + 2 diagrams) from public/docs/main/manuscript_original.pdf
and segment every prose sentence from _original.docx into scripts/original_sentences_index.json
with verified PyMuPDF exact-match anchors on manuscript_original.pdf.
"""

import json
import pathlib
import re
import docx
import pymupdf
from PIL import Image, ImageOps

STUDIO_ROOT = pathlib.Path(__file__).resolve().parent.parent
ORIG_DOCX = pathlib.Path(
    r"C:\Users\Charl\Desktop\05_Coursework\Sophomore_Fall\Research\Wang_Haoyu\academic management - Copy\行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径_original.docx"
)
ORIG_PDF = STUDIO_ROOT / "public" / "docs" / "main" / "manuscript_original.pdf"
STIMULI_DIR = STUDIO_ROOT / "public" / "stimuli"
OUT_INDEX = STUDIO_ROOT / "scripts" / "original_sentences_index.json"

# Exact verified clip regions (page 1-indexed, x0, y0, x1, y1) from manuscript_original.pdf inspection
VISUAL_CROPS = [
    ("orig_table1.png", 4, 78, 594, 518, 745),
    ("orig_table2.png", 6, 78, 108, 518, 363),
    ("orig_table3.png", 7, 78, 88, 518, 247),
    ("orig_table4.png", 7, 78, 553, 518, 704),
    ("orig_table5.png", 8, 78, 107, 518, 679),
    ("orig_table6.png", 9, 78, 224, 518, 479),
    ("orig_table7.png", 10, 78, 185, 518, 453),
    ("orig_fig1.png", 10, 82, 605, 516, 681),
    ("orig_fig2.png", 11, 82, 146, 516, 692),
    ("orig_tableA1.png", 15, 78, 96, 518, 677),
]


def crop_all_visuals(pdf_doc):
    STIMULI_DIR.mkdir(parents=True, exist_ok=True)
    scale = 3.0
    for fname, pno, x0, y0, x1, y1 in VISUAL_CROPS:
        page = pdf_doc[pno - 1]
        pr = page.rect
        clip = pymupdf.Rect(
            max(pr.x0 + 2, x0),
            max(pr.y0 + 2, y0),
            min(pr.x1 - 2, x1),
            min(pr.y1 - 2, y1),
        )
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        img = ImageOps.expand(img, border=16, fill="white")
        img = ImageOps.expand(img, border=2, fill="#B8AA93")
        out_path = STIMULI_DIR / fname
        img.save(out_path)
        print(f"CROPPED {fname:18s} p.{pno:2d} -> {img.width}x{img.height}")


def split_chinese_sentences(text):
    text = text.strip()
    if not text:
        return []
    # Split on Chinese period / question / exclamation (keeping closing quotes attached)
    parts = re.split(r"(?<=[。！？])(?![”’）])", text)
    out = []
    for p in parts:
        p = p.strip()
        if p:
            out.append(p)
    return out


def find_best_anchor(pdf_doc, sentence, min_page_0idx):
    """
    Search monotonically from min_page_0idx forward (up to +2 pages, then fallback scan)
    for a distinctive pure Chinese substring (preferring unique hit on the target page)
    that returns exact PyMuPDF search_for() match.
    """
    s_clean = re.sub(r"^摘要：", "", sentence)
    s_clean = re.sub(r"\[\d+(?:[-—–,]\d+)*\]", "", s_clean)
    cjk_runs = re.findall(r"[\u4e00-\u9fff]{5,}", s_clean)
    candidates = []
    # Prefer longest distinctive CJK chunks sliced into 10-14 char windows
    for run in sorted(cjk_runs, key=len, reverse=True):
        if len(run) >= 12:
            candidates.append(run[:14])
            mid = len(run) // 2
            candidates.append(run[max(0, mid - 6) : mid + 6])
            candidates.append(run[-12:])
        elif len(run) >= 7:
            candidates.append(run)
    for run in cjk_runs:
        if len(run) >= 5 and run[:7] not in candidates:
            candidates.append(run[:7])
    seen = set()
    uniq_cands = []
    for c in candidates:
        if len(c) >= 5 and c not in seen:
            seen.add(c)
            uniq_cands.append(c)

    n_pages = len(pdf_doc)
    search_order = list(range(min_page_0idx, min(n_pages, min_page_0idx + 2)))
    for pi in range(n_pages):
        if pi not in search_order:
            search_order.append(pi)

    # First pass: prefer unique hit on the target page (len(rects) == 1)
    for pi in search_order:
        page = pdf_doc[pi]
        for cand in uniq_cands:
            hits = page.search_for(cand)
            if len(hits) == 1:
                return pi + 1, cand
    # Second pass: accept any hit
    for pi in search_order:
        page = pdf_doc[pi]
        for cand in uniq_cands:
            if page.search_for(cand):
                return pi + 1, cand
    return None, None


SECTION_HEADINGS = {
    "ABS": "摘要：", "0": "0 引言", "1": "1 高校科技传播研究", "1.1": "1.1 区域高校科技传播",
    "1.2": "1.2 行动者网络", "1.3": "1.3 转译框架", "2": "2 研究设计与资料编码",
    "2.1": "2.1 高校样本", "2.2": "2.2 统计单位", "2.3": "2.3 资料编码",
    "3": "3 实证结果", "3.1": "3.1 技术载体", "3.2": "3.2 校外组织",
    "3.3": "3.3 跨年度实施", "3.4": "3.4 科技传播项目", "4": "4 高校科技传播的双重转译",
    "4.1": "4.1 共同任务", "4.2": "4.2 跨法域主体", "4.3": "4.3 技术中介",
    "4.4": "4.4 异质主体", "5": "5 科技传播行动者网络", "5.1": "5.1 制度协同",
    "5.2": "5.2 主体协同", "5.3": "5.3 资源与评价", "6": "6 结语与展望", "APP_A": "附录A",
}


def extract_sentences(pdf_doc):
    d = docx.Document(ORIG_DOCX)
    paras = [p.text.strip() for p in d.paragraphs]

    sec_min_page = {}
    for sec_id, h in SECTION_HEADINGS.items():
        for pi in range(len(pdf_doc)):
            if pdf_doc[pi].search_for(h):
                sec_min_page[sec_id] = pi
                break

    # Map paragraph indices to sections (verified from original_dump.txt)
    section_map = [
        ("ABS", "中文摘要", [2]),
        ("0", "0 引言", [11, 12, 13, 14, 15]),
        ("1", "1 高校科技传播研究与行动者网络理论", [17]),
        ("1.1", "1.1 区域高校科技传播的研究进展", [19, 20, 21]),
        ("1.2", "1.2 行动者网络与科技传播的双重转译", [23, 24, 25, 26]),
        ("1.3", "1.3 转译框架与经验指标的衔接", [28]),
        ("2", "2 研究设计与资料编码", [32]),
        ("2.1", "2.1 高校样本与项目来源", [34, 35, 36, 37]),
        ("2.2", "2.2 统计单位与指标操作化", [39, 40]),
        ("2.3", "2.3 资料编码与过程追踪", [44, 45]),
        ("3", "3 实证结果：技术中介、组织征召与关系维系", [47]),
        ("3.1", "3.1 技术载体与公众互动的项目特征", [49, 53, 54]),
        ("3.2", "3.2 校外组织联结及粤港跨法域共办", [56, 59, 62]),
        ("3.3", "3.3 跨年度实施与合作伙伴延续", [64, 67]),
        ("3.4", "3.4 科技传播项目的转译过程", [69, 70, 73]),
        ("4", "4 高校科技传播的双重转译机制与网络维系", [75]),
        ("4.1", "4.1 共同任务驱动的组织联结机制", [77, 78]),
        ("4.2", "4.2 跨法域主体的组织协同机制", [80, 81]),
        ("4.3", "4.3 技术中介驱动的知识转译机制", [83, 84]),
        ("4.4", "4.4 异质主体的持续动员与网络维系机制", [86, 87]),
        ("5", "5 科技传播行动者网络的优化路径", [89]),
        ("5.1", "5.1 制度协同：建立跨校项目全周期档案", [91, 92]),
        ("5.2", "5.2 主体协同：完善角色分工与持续动员", [94, 95]),
        ("5.3", "5.3 资源与评价协同：促进资源复用与分层评价", [97, 98]),
        ("6", "6 结语与展望", [100, 101, 102, 103]),
        ("APP_A", "附录 A 项目资料索引说明", [107, 108]),
    ]

    records = []
    sid_num = 1
    cur_page_0 = 0
    unmatched = []

    for sec_id, sec_title, p_indices in section_map:
        if sec_id in sec_min_page and sec_min_page[sec_id] > cur_page_0:
            cur_page_0 = sec_min_page[sec_id]
        for p_idx in p_indices:
            txt = paras[p_idx]
            assert txt, f"Empty paragraph at P{p_idx}"
            if sec_id == "ABS" and txt.startswith("摘要："):
                txt = txt[len("摘要：") :].strip()
            sents = split_chinese_sentences(txt)
            for s in sents:
                page, anchor = find_best_anchor(pdf_doc, s, cur_page_0)
                if page is None:
                    unmatched.append((f"O_S{sid_num:03d}", sec_id, s))
                    page = cur_page_0 + 1
                    anchor = s[:10]
                else:
                    if page - 1 >= cur_page_0:
                        cur_page_0 = page - 1
                records.append(
                    {
                        "sid": f"O_S{sid_num:03d}",
                        "secId": sec_id,
                        "secTitle": sec_title,
                        "paraIdx": p_idx,
                        "page": page,
                        "anchor": anchor,
                        "clean": s,
                    }
                )
                sid_num += 1

    assert not unmatched, f"Unmatched original sentences: {unmatched}"
    OUT_INDEX.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"EXTRACTED {len(records)} original sentences -> {OUT_INDEX}")
    # Print section counts
    from collections import Counter
    cnt = Counter(r["secId"] for r in records)
    for sec_id, sec_title, _ in section_map:
        sids = [r["sid"] for r in records if r["secId"] == sec_id]
        pages = sorted({r["page"] for r in records if r["secId"] == sec_id})
        print(f"  {sec_id:6s} ({len(sids):2d} sents, {sids[0]}..{sids[-1]}, p.{pages[0]}-{pages[-1]}): {sec_title}")


def main():
    pdf_doc = pymupdf.open(ORIG_PDF)
    try:
        crop_all_visuals(pdf_doc)
        extract_sentences(pdf_doc)
    finally:
        pdf_doc.close()


if __name__ == "__main__":
    main()
