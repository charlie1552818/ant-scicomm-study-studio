# -*- coding: utf-8 -*-
"""
Build public/mock-exams.json and cropped yellow-highlighted original PDF excerpts
for ant-scicomm-study-studio.
Covers:
  - 2 main manuscripts (manuscript_latex.pdf, manuscript_report.pdf)
  - 7 local core references (R01-R07)
  - 7 legal open-access textbook chapters & lecture/method papers (L01-L07)
"""

import json
import os
import pathlib
import re
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB_DIR = ROOT / "public"
DOCS_DIR = PUB_DIR / "docs"
EXCERPTS_DIR = PUB_DIR / "excerpts"
EXCERPTS_DIR.mkdir(parents=True, exist_ok=True)

DOC_REGISTRY = [
    {
        "docCode": "M_LATEX",
        "group": "manuscript",
        "title": "行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径（期刊排版初稿）",
        "authors": "匿名研究稿",
        "venue": "《科技管理研究》排版初稿，14 页",
        "relPath": "docs/main/manuscript_latex.pdf",
        "sourceNote": "包含双轨转译机制、11 校 46 项编码、异质加权网络可视化、双向消融、三法域分层比较与附表 A1。",
    },
    {
        "docCode": "M_REPORT",
        "group": "manuscript",
        "title": "行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径（文献高亮佐证报告）",
        "authors": "匿名研究报告",
        "venue": "带原文高亮佐证研究报告，26 页",
        "relPath": "docs/main/manuscript_report.pdf",
        "sourceNote": "正文全部引文段落后紧跟本地原件黄色高亮截图，便于逐段对照核验。",
    },
    {
        "docCode": "R01",
        "group": "reference",
        "title": "粤港澳大湾区科普资源的共建共享实践探索",
        "authors": "李邱荔",
        "venue": "科技与金融, 2024(11): 97-100, 105",
        "relPath": "docs/refs/R01_li_2024_gba_science_museums.pdf",
        "sourceNote": "本地核心参考文献 [1]，梳理大湾区科技馆联盟 17 家成员、馆政馆企资金开源节流与绩效管理。",
    },
    {
        "docCode": "R02",
        "group": "reference",
        "title": "“政产学研用”五位一体的科技馆大科普协同创新实践",
        "authors": "邱银忠, 张娜, 卢昱, 等",
        "venue": "广东科技, 2024, 33(4): 90-93",
        "relPath": "docs/refs/R02_qiu_2024_five_in_one_collab.pdf",
        "sourceNote": "本地核心参考文献 [2]，阐释三螺旋向政产学研用五位一体演进、机电互动与三大联合展览实践。",
    },
    {
        "docCode": "R03",
        "group": "reference",
        "title": "高质量展览创新助力现代科技馆体系建设——以广东科学中心展览研发创新实践为例",
        "authors": "卢金贵, 邱银忠, 胡华, 等",
        "venue": "自然科学博物馆研究, 2022(1): 39-43",
        "relPath": "docs/refs/R03_lu_2022_high_quality_exhibition.pdf",
        "sourceNote": "本地核心参考文献 [3]，分析实体科技馆核心地位、科技知识点向展示点转化及地方标准 DB44/T1422。",
    },
    {
        "docCode": "R04",
        "group": "reference",
        "title": "大科普生态系统构建模式与机制：广东科学中心创新实践视角",
        "authors": "张娜, 邱银忠, 宋晓阳, 等",
        "venue": "科技管理研究, 2023, 43(14): 234-240",
        "relPath": "docs/refs/R04_zhang_2023_mega_scipop_ecosystem.pdf",
        "sourceNote": "本地核心参考文献 [4]，界定四化与五大内涵、横向聚合/纵向深化/纵横拓展三向度及四动学习机制。",
    },
    {
        "docCode": "R05",
        "group": "reference",
        "title": "青年学生的核电认知、态度及核电科普偏好——基于广州大学城的调查",
        "authors": "邓理峰, 涂胜彬",
        "venue": "科普研究, 2016, 11(1): 69-74, 81",
        "relPath": "docs/refs/R05_deng_2016_youth_nuclear_scicomm.pdf",
        "sourceNote": "本地核心参考文献 [5]，基于广州大学城 10 校 1193 份问卷实证邻避效应、效益中介与科普形式偏好。",
    },
    {
        "docCode": "R06",
        "group": "reference",
        "title": "Actor-network theory-based applications in sustainability: A systematic literature review",
        "authors": "Kadia Georges Aka",
        "venue": "Cleaner Production Letters, 2025, 8: 100084",
        "relPath": "docs/refs/R06_aka_2025_ant_sustainability_review.pdf",
        "sourceNote": "本地核心参考文献 [6]，综述 ANT 异质性与对称性原则、社会技术图谱法及 197 篇文献科学计量格局。",
    },
    {
        "docCode": "R07",
        "group": "reference",
        "title": "The Sociology of an Actor-Network: The Case of the Electric Vehicle",
        "authors": "Michel Callon",
        "venue": "Mapping the Dynamics of Science and Technology, Macmillan, 1986: 19-34",
        "relPath": "docs/refs/R07_callon_1986_electric_vehicle_ant.pdf",
        "sourceNote": "本地核心参考文献 [7]，通过法国电力公司电动车案例奠定行动者世界、转译、必经点、简化与并置原典。",
    },
    {
        "docCode": "L01",
        "group": "lecture",
        "title": "Networks, Crowds, and Markets — Chapter 2: Graphs",
        "authors": "David Easley & Jon Kleinberg",
        "venue": "Cornell University 公开课程教材预印本",
        "relPath": "docs/lectures/easley_kleinberg_ch02_graphs.pdf",
        "sourceNote": "合法公开课程教材第 2 章，严格定义图连通性、连通分量、巨分量 LCC、路径长度与广度优先搜索距离。",
    },
    {
        "docCode": "L02",
        "group": "lecture",
        "title": "Networks, Crowds, and Markets — Chapter 3: Strong and Weak Ties",
        "authors": "David Easley & Jon Kleinberg",
        "venue": "Cornell University 公开课程教材预印本",
        "relPath": "docs/lectures/easley_kleinberg_ch03_ties_structural_holes.pdf",
        "sourceNote": "合法公开课程教材第 3 章，系统阐释强弱连接、局部桥、嵌入度、Burt 结构洞、社会资本与 Girvan-Newman 介数分裂。",
    },
    {
        "docCode": "L03",
        "group": "lecture",
        "title": "Efficient Behavior of Small-World Networks",
        "authors": "Vito Latora & Massimo Marchiori",
        "venue": "arXiv:cond-mat/0101396 (PRL 2001 开放预印本)",
        "relPath": "docs/lectures/latora_marchiori_2001_global_efficiency.pdf",
        "sourceNote": "全局效率 E_glob 与局部效率方法原典，证明该指标可自然处理加权与非连通断裂网络。",
    },
    {
        "docCode": "L04",
        "group": "lecture",
        "title": "Analysis of Weighted Networks",
        "authors": "M. E. J. Newman",
        "venue": "arXiv:cond-mat/0407503 (PRE 2004 开放预印本)",
        "relPath": "docs/lectures/newman_2004_weighted_networks.pdf",
        "sourceNote": "加权网络经典方法论，建立多重图映射、加权节点强度、逆权距离讨论与加权社区模块度基础。",
    },
    {
        "docCode": "L05",
        "group": "lecture",
        "title": "Fast Unfolding of Communities in Large Networks",
        "authors": "Vincent D. Blondel, Jean-Loup Guillaume, Renaud Lambiotte & Etienne Lefebvre",
        "venue": "arXiv:0803.0476 (JSTAT 2008 Louvain 算法原典)",
        "relPath": "docs/lectures/blondel_2008_louvain_communities.pdf",
        "sourceNote": "Louvain 社区发现算法原典，给出加权模块度 Q 公式、节点局部迁移增益 Delta Q 与两阶段层级迭代流程。",
    },
    {
        "docCode": "L06",
        "group": "lecture",
        "title": "Modularity and Community Structure in Networks",
        "authors": "M. E. J. Newman",
        "venue": "arXiv:physics/0602124 (PNAS 2006 开放预印本)",
        "relPath": "docs/lectures/newman_2006_modularity_community.pdf",
        "sourceNote": "模块度矩阵 B_ij 与随机零模型理论原典，奠定模块度谱分解与社区显著性判读基础。",
    },
    {
        "docCode": "L07",
        "group": "lecture",
        "title": "Notes on the Theory of the Actor Network: Ordering, Strategy and Heterogeneity",
        "authors": "John Law",
        "venue": "Centre for Science Studies, Lancaster University 公开讲义",
        "relPath": "docs/lectures/law_1992_notes_on_ant_lancaster.pdf",
        "sourceNote": "兰卡斯特大学行动者网络经典导论讲义，阐释异质工程、点化、排序过程、持久材料与不可变移动物。",
    },
]

DOC_BY_CODE = {d["docCode"]: d for d in DOC_REGISTRY}


def merge_same_line_rects(rects, y_tol=4.0):
    if not rects:
        return []
    ordered = sorted(rects, key=lambda r: (round(r.y0 / y_tol), r.x0))
    merged = [pymupdf.Rect(ordered[0])]
    for rc in ordered[1:]:
        last = merged[-1]
        if abs(rc.y0 - last.y0) <= y_tol and abs(rc.y1 - last.y1) <= y_tol + 2:
            merged[-1] = pymupdf.Rect(
                min(last.x0, rc.x0),
                min(last.y0, rc.y0),
                max(last.x1, rc.x1),
                max(last.y1, rc.y1),
            )
        else:
            merged.append(pymupdf.Rect(rc))
    return merged


def apply_pil_amber_highlights(img_rgb, clip_rect, hl_rects, scale):
    base = img_rgb.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for rc in merge_same_line_rects(hl_rects):
        px0 = max(0, int((rc.x0 - clip_rect.x0 - 2) * scale))
        py0 = max(0, int((rc.y0 - clip_rect.y0 - 2) * scale))
        px1 = min(base.width, int((rc.x1 - clip_rect.x0 + 2) * scale))
        py1 = min(base.height, int((rc.y1 - clip_rect.y0 + 2) * scale))
        if px1 > px0 and py1 > py0:
            draw.rectangle(
                [px0, py0, px1, py1],
                fill=(255, 224, 92, 118),
                outline=(184, 94, 6, 190),
                width=1,
            )
    return Image.alpha_composite(base, overlay).convert("RGB")


def trim_sliced_text_rows(img):
    arr = np.asarray(img.convert("L"))
    h, w = arr.shape
    if h < 40 or w < 40:
        return img
    mid = arr[:, int(w * 0.04):int(w * 0.96)]
    bg = np.percentile(mid, 88, axis=1)
    ink = (mid < (bg[:, None] - 26)).mean(axis=1)
    top = 0
    while top < min(52, h // 5) and ink[top] > 0.0025:
        top += 1
    bot = h - 1
    while bot > max(h - 52, h * 4 // 5) and ink[bot] > 0.0025:
        bot -= 1
    if top > 0 or bot < h - 1:
        top = min(h - 1, top + 2) if top > 0 else 0
        bot = max(0, bot - 2) if bot < h - 1 else h - 1
        if bot - top > h * 0.55:
            return img.crop((0, top, w, bot + 1))
    return img


def snap_clip_to_lines(page, raw_y0, raw_y1, hl_y0, hl_y1):
    pr = page.rect
    line_ys = []
    for b in page.get_text("dict").get("blocks", []):
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            _, ly0, _, ly1 = ln["bbox"]
            if ly1 - ly0 >= 4.5 and ly0 >= pr.y0 + 1 and ly1 <= pr.y1 - 1:
                line_ys.append((ly0, ly1))
    if not line_ys:
        return max(pr.y0 + 2, raw_y0), min(pr.y1 - 2, raw_y1)
    kept = [
        (ly0, ly1)
        for (ly0, ly1) in line_ys
        if (ly0 >= raw_y0 - 2 or (ly1 >= hl_y0 - 2 and ly0 <= hl_y1 + 2))
        and (ly1 <= raw_y1 + 2 or (ly1 >= hl_y0 - 2 and ly0 <= hl_y1 + 2))
    ]
    if not kept:
        return max(pr.y0 + 2, raw_y0), min(pr.y1 - 2, raw_y1)
    y0 = max(pr.y0 + 2, min(min(ly0 for ly0, _ in kept), hl_y0) - 6)
    y1 = min(pr.y1 - 2, max(max(ly1 for _, ly1 in kept), hl_y1) + 6)
    for _ in range(2):
        for ly0, ly1 in line_ys:
            if ly0 - 2 <= y0 <= ly1 + 2:
                y0 = max(pr.y0 + 2, ly0 - 5)
            if ly0 - 2 <= y1 <= ly1 + 2:
                y1 = min(pr.y1 - 2, ly1 + 5)
    above = [ly1 for ly0, ly1 in line_ys if ly1 <= y0 + 1]
    in_top = [ly0 for ly0, ly1 in line_ys if ly0 >= y0 - 1]
    if above and in_top:
        prev_bot, next_top = max(above), min(in_top)
        if next_top > prev_bot:
            y0 = (prev_bot + next_top) / 2.0
    below = [ly0 for ly0, ly1 in line_ys if ly0 >= y1 - 1]
    in_bot = [ly1 for ly0, ly1 in line_ys if ly1 <= y1 + 1]
    if below and in_bot:
        prev_bot, next_top = max(in_bot), min(below)
        if next_top > prev_bot:
            y1 = (prev_bot + next_top) / 2.0
    return y0, y1


class PdfCache:
    def __init__(self):
        self._docs = {}

    def get(self, doc_code):
        if doc_code not in self._docs:
            meta = DOC_BY_CODE[doc_code]
            self._docs[doc_code] = pymupdf.open(PUB_DIR / meta["relPath"])
        return self._docs[doc_code]

    def close_all(self):
        for d in self._docs.values():
            d.close()
        self._docs.clear()


def crop_evidence(cache, doc_code, page_hint, anchors, out_png, scan_box=None):
    """
    Crop a full-context highlighted paragraph from doc_code PDF.
    scan_box: optional (x0f, y0f, x1f, y1f, hx0f, hy0f, hx1f, hy1f) for scanned PDFs like R07.
    Returns (matched_page_1based, total_pages, width, height, match_status).
    """
    doc = cache.get(doc_code)
    n_pages = len(doc)
    scale = 2.0

    if scan_box is not None:
        pi = max(0, min(n_pages - 1, (page_hint or 1) - 1))
        page = doc[pi]
        r = page.rect
        x0f, y0f, x1f, y1f, hx0f, hy0f, hx1f, hy1f = scan_box
        clip = pymupdf.Rect(r.width * x0f, r.height * y0f, r.width * x1f, r.height * y1f)
        hl_rects = [pymupdf.Rect(r.width * hx0f, r.height * hy0f, r.width * hx1f, r.height * hy1f)]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        img = apply_pil_amber_highlights(img, clip, hl_rects, scale)
        img = ImageOps.expand(img, border=2, fill="#9B8E78")
        img.save(out_png)
        return pi + 1, n_pages, img.width, img.height, "scan"

    order = []
    if page_hint and 1 <= page_hint <= n_pages:
        h = page_hint - 1
        order.extend([p for p in [h, h - 1, h + 1, h + 2] if 0 <= p < n_pages])
    for pi in range(n_pages):
        if pi not in order:
            order.append(pi)

    best_pi = None
    best_rects = []
    status = "fallback"

    for anc in anchors:
        if not anc:
            continue
        for pi in order:
            rects = doc[pi].search_for(anc)
            if rects:
                best_pi = pi
                r0 = rects[0]
                best_rects = [rc for rc in rects if abs(rc.y0 - r0.y0) <= 135][:4]
                status = "exact"
                break
        if best_rects:
            break

    if best_pi is None:
        # Try shorter whitespace-split sub-phrases
        for anc in anchors:
            tokens = [t for t in re.split(r"\s+", anc.strip()) if len(t) >= 4]
            for tok in tokens[:3]:
                for pi in order:
                    rects = doc[pi].search_for(tok)
                    if rects:
                        best_pi = pi
                        r0 = rects[0]
                        best_rects = [rc for rc in rects if abs(rc.y0 - r0.y0) <= 110][:3]
                        status = "normalized"
                        break
                if best_rects:
                    break
            if best_rects:
                break

    if best_pi is None or not best_rects:
        best_pi = max(0, min(n_pages - 1, (page_hint or 1) - 1))
        pr = doc[best_pi].rect
        best_rects = [pymupdf.Rect(pr.width * 0.08, pr.height * 0.22, pr.width * 0.92, pr.height * 0.36)]
        status = "fallback"

    page = doc[best_pi]
    pr = page.rect
    hl_y0 = min(rc.y0 for rc in best_rects)
    hl_y1 = max(rc.y1 for rc in best_rects)
    raw_y0 = max(pr.y0 + 2, hl_y0 - 85)
    raw_y1 = min(pr.y1 - 2, hl_y1 + 120)
    if (raw_y1 - raw_y0) < 200:
        extra = (200 - (raw_y1 - raw_y0)) / 2.0
        raw_y0 = max(pr.y0 + 2, raw_y0 - extra)
        raw_y1 = min(pr.y1 - 2, raw_y1 + extra)
    if (raw_y1 - raw_y0) > 310:
        raw_y0 = max(pr.y0 + 2, hl_y0 - 85)
        raw_y1 = min(pr.y1 - 2, hl_y0 + 210)

    y0, y1 = snap_clip_to_lines(page, raw_y0, raw_y1, hl_y0, hl_y1)
    clip = pymupdf.Rect(pr.x0 + 2, y0, pr.x1 - 2, y1)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip, alpha=False)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    img = apply_pil_amber_highlights(img, clip, best_rects, scale)
    img = trim_sliced_text_rows(img)
    img = ImageOps.expand(img, border=2, fill="#9B8E78")
    img.save(out_png)
    return best_pi + 1, n_pages, img.width, img.height, status


def load_gdut_catalog():
    cat_path = ROOT / "scripts" / "gdut_library_catalog.json"
    if cat_path.exists():
        return json.loads(cat_path.read_text(encoding="utf-8"))
    return {
        "portalUrl": "https://library.gdut.edu.cn/",
        "checkedAt": "2026-12-20",
        "loginEntryUrl": "https://library.gdut.edu.cn/",
        "loginNote": "正在同步广东工业大学图书馆馆藏目录与电子书登录入口信息。",
        "books": [],
    }


def main():
    from q_manuscript import MANUSCRIPT_PAPERS, MANUSCRIPT_QUESTIONS, PROOF_CHAINS
    from q_references import REFERENCE_PAPERS, REFERENCE_QUESTIONS
    from q_lectures import LECTURE_PAPERS, LECTURE_QUESTIONS

    all_papers_spec = MANUSCRIPT_PAPERS + REFERENCE_PAPERS + LECTURE_PAPERS
    all_questions_spec = MANUSCRIPT_QUESTIONS + REFERENCE_QUESTIONS + LECTURE_QUESTIONS

    # Clean old excerpts
    for f in EXCERPTS_DIR.glob("*.png"):
        f.unlink()

    cache = PdfCache()
    # Populate openable documents metadata
    documents = []
    paper_ids_by_doc = {}
    for p in all_papers_spec:
        paper_ids_by_doc.setdefault(p["docCode"], []).append(p["id"])

    for d in DOC_REGISTRY:
        pdf_file = PUB_DIR / d["relPath"]
        assert pdf_file.exists(), f"Missing staged PDF: {pdf_file}"
        pdf_doc = cache.get(d["docCode"])
        documents.append(
            {
                "docCode": d["docCode"],
                "group": d["group"],
                "title": d["title"],
                "authors": d["authors"],
                "venue": d["venue"],
                "totalPages": len(pdf_doc),
                "sizeKb": max(1, pdf_file.stat().st_size // 1024),
                "pdfUrl": f"./{d['relPath']}",
                "sourceNote": d["sourceNote"],
                "paperIds": paper_ids_by_doc.get(d["docCode"], []),
            }
        )

    doc_pages_map = {d["docCode"]: d["totalPages"] for d in documents}
    doc_url_map = {d["docCode"]: d["pdfUrl"] for d in documents}
    doc_title_map = {d["docCode"]: d["title"] for d in documents}
    doc_group_map = {d["docCode"]: d["group"] for d in documents}

    # Build questions & crop highlighted excerpts
    built_questions = []
    status_counts = {"exact": 0, "normalized": 0, "scan": 0, "fallback": 0}
    total_images = 0
    cited_docs = set()

    for q in all_questions_spec:
        ev_items = []
        for idx, ev in enumerate(q["evidence"]):
            dc = ev["docCode"]
            cited_docs.add(dc)
            img_name = f"{q['id']}_ev{idx + 1}.png"
            out_png = EXCERPTS_DIR / img_name
            pg, tot, w, h, st = crop_evidence(
                cache,
                dc,
                ev.get("page", 1),
                ev.get("anchors", []),
                out_png,
                scan_box=ev.get("scanBox"),
            )
            status_counts[st] = status_counts.get(st, 0) + 1
            total_images += 1
            ev_items.append(
                {
                    "sourceKind": doc_group_map[dc],
                    "docCode": dc,
                    "docTitle": doc_title_map[dc],
                    "page": pg,
                    "totalPages": tot,
                    "section": ev.get("section", ""),
                    "quote": ev["quote"],
                    "whyRelevant": ev["whyRelevant"],
                    "imageUrl": f"./excerpts/{img_name}",
                    "imageWidth": w,
                    "imageHeight": h,
                    "pdfUrl": doc_url_map[dc],
                    "matchStatus": st,
                }
            )
        built_questions.append(
            {
                "id": q["id"],
                "paperId": q["paperId"],
                "paperCode": q["paperCode"],
                "num": q["num"],
                "type": q["type"],
                "title": q["title"],
                "moduleTag": q["moduleTag"],
                "sectionTag": q["sectionTag"],
                "difficulty": q["difficulty"],
                "stemMarkdown": q["stemMarkdown"],
                "options": q.get("options", []),
                "answerKeys": q.get("answerKeys", []),
                "answerMarkdown": q["answerMarkdown"],
                "evidence": ev_items,
            }
        )

    cache.close_all()

    # Build papers list with dynamic counts
    built_papers = []
    for p in all_papers_spec:
        pqs = [q for q in built_questions if q["paperId"] == p["id"]]
        mcq_n = sum(1 for q in pqs if q["type"] in ("单选题", "多选题"))
        built_papers.append(
            {
                "id": p["id"],
                "code": p["code"],
                "refNum": p.get("refNum"),
                "group": p["group"],
                "track": p["track"],
                "title": p["title"],
                "subtitle": p["subtitle"],
                "authors": p["authors"],
                "venue": p["venue"],
                "totalPages": doc_pages_map[p["docCode"]],
                "docCode": p["docCode"],
                "pdfUrl": doc_url_map[p["docCode"]],
                "themeTag": p.get("themeTag", ""),
                "questionCount": len(pqs),
                "mcqCount": mcq_n,
                "openCount": len(pqs) - mcq_n,
                "questionIds": [q["id"] for q in pqs],
            }
        )

    type_counts = {}
    for q in built_questions:
        type_counts[q["type"]] = type_counts.get(q["type"], 0) + 1

    dataset = {
        "summary": {
            "sourceTitle": "行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径",
            "totalPapers": len(built_papers),
            "manuscriptPaperCount": sum(1 for p in built_papers if p["group"] == "manuscript"),
            "referencePaperCount": sum(1 for p in built_papers if p["group"] == "reference"),
            "lecturePaperCount": sum(1 for p in built_papers if p["group"] == "lecture"),
            "totalQuestions": len(built_questions),
            "typeCounts": type_counts,
            "totalEvidenceImages": total_images,
            "uniqueDocsCited": len(cited_docs),
        },
        "documents": documents,
        "gdutLibraryCatalog": load_gdut_catalog(),
        "papers": built_papers,
        "proofChains": PROOF_CHAINS,
        "questions": built_questions,
    }

    out_json = PUB_DIR / "mock-exams.json"
    out_json.write_text(json.dumps(dataset, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"BUILT mock-exams.json: {len(built_papers)} papers, {len(built_questions)} questions, "
        f"{len(documents)} openable PDFs, {total_images} highlighted crops. Match stats: {status_counts}"
    )


if __name__ == "__main__":
    main()
