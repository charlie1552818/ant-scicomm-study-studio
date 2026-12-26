# -*- coding: utf-8 -*-
"""
正文引用文献原文高亮裁切引擎（严格限定于 reference/core/ 中经浏览器下载归档的 PDF 原件）：
- 数字版 PDF 全部采用 PyMuPDF 字框精确起止定位（start_phrase -> end_phrase）与行间隙自动对齐裁切，
  杜绝句首缺字、句尾越界、顶底半截字行；
- 扫描版 PDF 采用逐行实测像素行坐标精确标定；
- 全部 23 张截图均覆盖完整推导句段，输出至 build/latex/report/figures/evidence/ev_*.png。
"""

import json
import pathlib
import pymupdf
from PIL import Image, ImageDraw, ImageOps

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent.parent  # academic management/
REF_DIR = BASE_DIR / "reference"
EVID_OUT = BASE_DIR / "build" / "latex" / "report" / "figures" / "evidence"
EVID_OUT.mkdir(parents=True, exist_ok=True)


def get_lines_in_rect(page, col_rect):
    """返回指定区域内所有文本行 (y0, y1, x0, x1, text)，按 y0 排序。"""
    lines = []
    for b in page.get_text("dict").get("blocks", []):
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            x0, y0, x1, y1 = ln["bbox"]
            txt = "".join(s["text"] for s in ln["spans"]).strip()
            if not txt:
                continue
            cx = (x0 + x1) / 2.0
            cy = (y0 + y1) / 2.0
            if col_rect.x0 - 3 <= cx <= col_rect.x1 + 3 and col_rect.y0 - 3 <= cy <= col_rect.y1 + 3:
                lines.append((y0, y1, x0, x1, txt))
    lines.sort(key=lambda t: (round(t[0], 1), t[2]))
    return lines


def span_to_line_rects(page, col_rect, start_phrase, end_phrase, start_occ=0, end_occ=-1):
    """通过 PyMuPDF 精确搜索起止短语，在单栏范围内生成逐行无缝字框矩形列表。"""
    s_hits = page.search_for(start_phrase, clip=col_rect)
    assert s_hits, f"Start phrase not found: {start_phrase!r} in {col_rect}"
    e_hits = page.search_for(end_phrase, clip=col_rect)
    assert e_hits, f"End phrase not found: {end_phrase!r} in {col_rect}"

    sr = s_hits[start_occ]
    # 在 sr 之后找终点命中
    valid_e = [er for er in e_hits if er.y1 >= sr.y0 - 2 and (er.y0 > sr.y0 + 3 or er.x1 >= sr.x0)]
    assert valid_e, f"End phrase {end_phrase!r} not after start {start_phrase!r}"
    er = valid_e[end_occ]

    # 单行情形
    if abs(sr.y0 - er.y0) <= 5.0 and abs(sr.y1 - er.y1) <= 6.0:
        return [pymupdf.Rect(sr.x0, min(sr.y0, er.y0), er.x1, max(sr.y1, er.y1))]

    # 多行情形：按每行纵坐标中心 cy 精确筛出位于 [sr.y0, er.y1] 内的视觉行，避免紧行距下误选上下邻行
    raw_lines = get_lines_in_rect(page, col_rect)
    grouped = []
    for y0, y1, x0, x1, txt in raw_lines:
        cy = (y0 + y1) / 2.0
        if cy < sr.y0 - 0.5 or cy > er.y1 + 0.5:
            continue
        if grouped and abs(cy - (grouped[-1][0] + grouped[-1][1]) / 2.0) <= 4.0:
            g = grouped[-1]
            grouped[-1] = (min(g[0], y0), max(g[1], y1), min(g[2], x0), max(g[3], x1))
        else:
            grouped.append((y0, y1, x0, x1))

    assert grouped, f"No lines found between {start_phrase!r} and {end_phrase!r}"
    out = []
    for i, (y0, y1, x0, x1) in enumerate(grouped):
        lx0 = sr.x0 if i == 0 else x0
        lx1 = er.x1 if i == len(grouped) - 1 else x1
        ly0 = sr.y0 if i == 0 else y0
        ly1 = er.y1 if i == len(grouped) - 1 else y1
        if lx1 > lx0:
            out.append(pymupdf.Rect(lx0, ly0, lx1, ly1))
    return out


def snap_clip_clean(page, cx0, cy0, cx1, cy1, keep_y0=None, keep_y1=None):
    """自动把裁切上下边界对齐到完整文本行之间的纯白间隙，杜绝半截字行。"""
    pr = page.rect
    x0, y0, x1, y1 = pr.width * cx0, pr.height * cy0, pr.width * cx1, pr.height * cy1
    all_lines = []
    for b in page.get_text("dict").get("blocks", []):
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            lx0, ly0, lx1, ly1 = ln["bbox"]
            txt = "".join(s["text"] for s in ln["spans"]).strip()
            if not txt or (ly1 - ly0) < 4.0:
                continue
            # 只要该行横向落入裁切框即纳入检查
            if lx1 > x0 + 2 and lx0 < x1 - 2:
                all_lines.append((ly0, ly1))
    if not all_lines:
        return pymupdf.Rect(x0, y0, x1, y1)

    # 选出完全落在 [y0, y1] 内的完整行（并强制保留被高亮覆盖的纵坐标范围）
    inside = []
    for ly0, ly1 in all_lines:
        cy = (ly0 + ly1) / 2.0
        fully_in = (ly0 >= y0 + 0.5 and ly1 <= y1 - 0.5)
        is_hl = (keep_y0 is not None and keep_y1 is not None and keep_y0 - 0.5 <= cy <= keep_y1 + 0.5)
        if fully_in or is_hl:
            inside.append((ly0, ly1))
    if not inside:
        return pymupdf.Rect(x0, y0, x1, y1)

    top_text = min(ly0 for ly0, _ in inside)
    bot_text = max(ly1 for _, ly1 in inside)

    above = [ly1 for ly0, ly1 in all_lines if ly1 <= top_text + 1.5 and (ly0 + ly1) / 2.0 < top_text]
    below = [ly0 for ly0, ly1 in all_lines if ly0 >= bot_text - 1.5 and (ly0 + ly1) / 2.0 > bot_text]

    new_y0 = max(pr.y0 + 1, top_text - 4.5)
    if above:
        prev_bot = max(above)
        if prev_bot < top_text - 0.8:
            new_y0 = max(new_y0, (prev_bot + top_text) / 2.0)
        else:
            new_y0 = max(pr.y0 + 1, top_text - 1.2)

    new_y1 = min(pr.y1 - 1, bot_text + 4.5)
    if below:
        next_top = min(below)
        if next_top > bot_text + 0.8:
            new_y1 = min(new_y1, (bot_text + next_top) / 2.0)
        else:
            new_y1 = min(pr.y1 - 1, bot_text + 1.2)

    return pymupdf.Rect(x0, new_y0, x1, new_y1)


def merge_same_line_rects(rects, y_tol=3.0):
    if not rects:
        return []
    ordered = sorted(rects, key=lambda r: (round(r.y0 / y_tol), r.x0))
    merged = [pymupdf.Rect(ordered[0])]
    for rc in ordered[1:]:
        last = merged[-1]
        if abs(rc.y0 - last.y0) <= y_tol and abs(rc.y1 - last.y1) <= y_tol + 2 and rc.x0 <= last.x1 + 10:
            merged[-1] = pymupdf.Rect(
                min(last.x0, rc.x0), min(last.y0, rc.y0),
                max(last.x1, rc.x1), max(last.y1, rc.y1),
            )
        else:
            merged.append(pymupdf.Rect(rc))
    return merged


def apply_pil_yellow_highlights(img_rgb, clip_rect, hl_rects, scale, pad_y=0.4, pad_x=2.0):
    base = img_rgb.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for rc in merge_same_line_rects(hl_rects):
        px0 = max(0, int((rc.x0 - clip_rect.x0 - pad_x) * scale))
        py0 = max(0, int((rc.y0 - clip_rect.y0 - pad_y) * scale))
        px1 = min(base.width, int((rc.x1 - clip_rect.x0 + pad_x) * scale))
        py1 = min(base.height, int((rc.y1 - clip_rect.y0 + pad_y) * scale))
        if px1 > px0 and py1 > py0:
            draw.rectangle([px0, py0, px1, py1], fill=(255, 236, 40, 115), outline=(215, 165, 0, 175), width=1)
    return Image.alpha_composite(base, overlay).convert("RGB")


# 全部 24 项证据截图配置
EVIDENCE_SPEC = [
    # [0] 叶玉瑶等 (2020): p.1 完整摘要（止于“合发展。”下方纯白隙，避开右侧二维码）
    (
        "ev_ye2020",
        "core/21_叶玉瑶等_粤港澳大湾区建设国际科技创新中心的战略思考_热带地理_2020.pdf",
        {
            "page": 1,
            "clip": (0.115, 0.318, 0.895, 0.485),
            "spans": [
                ((0.12, 0.335, 0.89, 0.422), "当前粤", "现实挑战。", 0, 0),
            ],
        },
    ),
    # [1a] 李邱荔 (2024): p.1 完整定义“科普资源的共建共享是指……”（左栏底部接右栏顶部）
    (
        "ev_li2024",
        "core/01_李邱荔_粤港澳大湾区科普资源的共建共享实践探索_科技与金融_2024.pdf",
        {
            "page": 1,
            "clip": (0.068, 0.568, 0.920, 0.922),
            "spans": [
                ((0.07, 0.85, 0.42, 0.92), "科", "利", -1, -1),
                ((0.57, 0.56, 0.92, 0.66), "用各种技术", "需求”。", 0, 0),
            ],
        },
    ),
    # [1b] 李邱荔 (2024): p.1 完整摘要（大湾区科普场馆建设发展、协同创新、资源共享）
    (
        "ev_li2024_venue",
        "core/01_李邱荔_粤港澳大湾区科普资源的共建共享实践探索_科技与金融_2024.pdf",
        {
            "page": 1,
            "clip": (0.068, 0.275, 0.922, 0.398),
            "spans": [
                ((0.07, 0.29, 0.92, 0.39), "本文通过对粤港澳大湾区", "取得的社会效益。", 0, 0),
            ],
        },
    ),
    # [2a] 郑念、王唯滢 (2021): p.4 右栏单栏聚焦，完整高亮“二是……数字化科普资源日益丰富。”与“三是数字科普资源日益丰富，促进了优势科普资源共建共享。”
    (
        "ev_zheng2021",
        "core/19_郑念_王唯滢_建设高质量科普体系服务构建新发展格局_科技导报_2021.pdf",
        {
            "page": 4,
            "clip": (0.502, 0.576, 0.878, 0.869),
            "spans": [
                ((0.50, 0.57, 0.88, 0.65), "二是成功打造", "资源日益丰富。", 0, 0),
                ((0.50, 0.82, 0.88, 0.87), "三是数字科普资源日益丰富", "资源共建共享。", 0, 0),
            ],
        },
    ),
    # [2b] 郑念、王唯滢 (2021): p.5 两段续接（左栏底“除此之外，在相关政策” + 右栏顶“鼓励下，更多高等院校、科研机构、企业……科普平台共建、科普资源共享。”）
    (
        "ev_zheng2021_uni",
        "core/19_郑念_王唯滢_建设高质量科普体系服务构建新发展格局_科技导报_2021.pdf",
        {
            "page": 5,
            "vstack": [
                {
                    "clip": (0.125, 0.824, 0.498, 0.896),
                    "spans": [((0.12, 0.86, 0.50, 0.90), "除此之外", "相关政策", 0, 0)],
                },
                {
                    "clip": (0.502, 0.122, 0.878, 0.228),
                    "spans": [((0.50, 0.12, 0.88, 0.20), "鼓励下", "科普资源共享。", 0, 0)],
                },
            ],
        },
    ),
    # [3a] 谢起慧等 (2023): p.1 完整摘要框（首句精确停在“作用。”，后三句从“为探究”或“通过邮件调查”完整覆盖至“等建议。”，底边不切中图分类号）
    (
        "ev_xie2023",
        "core/18_谢起慧等_如何提升高校教师的科普意愿_科普研究_2023.pdf",
        {
            "page": 1,
            "clip": (0.092, 0.396, 0.912, 0.550),
            "spans": [
                ((0.10, 0.39, 0.91, 0.425), "高校教师拥有", "独具优势的作用。", 0, 0),
                ((0.10, 0.45, 0.91, 0.535), "通过邮件调查和偶遇调查", "开发高校科普资源等建议。", 0, 0),
            ],
        },
    ),
    # [3b] 谢起慧等 (2023): p.2 1.1 高校实验室科技资源科普化完整两句（底边整行对齐，不切最后一行）
    (
        "ev_xie2023_lab",
        "core/18_谢起慧等_如何提升高校教师的科普意愿_科普研究_2023.pdf",
        {
            "page": 2,
            "clip": (0.092, 0.238, 0.498, 0.576),
            "spans": [
                ((0.09, 0.28, 0.50, 0.45), "目前研究认为", "研究中的热点。", 0, 0),
            ],
        },
    ),
    # [4] 邱银忠等 (2024): p.1 标题 + 0 引言整段（底边整行对齐，不切右栏）
    (
        "ev_qiu2024",
        "core/02_邱银忠等_政产学研用五位一体科技馆大科普协同创新实践_广东科技_2024.pdf",
        {
            "page": 1,
            "clip": (0.085, 0.148, 0.918, 0.574),
            "spans": [
                ((0.09, 0.15, 0.91, 0.26), "“政产学研用”五位一体", "大科普协同创新实践", 0, 0),
                ((0.09, 0.45, 0.49, 0.575), "这种协同", "协同创新机制进行分析。", 0, 0),
            ],
        },
    ),
    # [5] 张娜等 (2023): p.1 完整摘要与关键词（底边止于关键词下方纯白缝隙，远离下方中图分类号）
    (
        "ev_zhangn2023",
        "core/07_张娜等_大科普生态系统构建模式与机制_科技管理研究_2023.pdf",
        {
            "page": 1,
            "clip": (0.132, 0.332, 0.905, 0.508),
            "spans": [
                ((0.14, 0.33, 0.90, 0.502), "面对新时期构建社会化协同", "异质生成与共生发展。", 0, 0),
            ],
        },
    ),
    # [6a] 卢金贵等 (2022): p.1 摘要框高亮展览研发创新完整句
    (
        "ev_lu2022",
        "core/03_卢金贵等_高质量展览创新助力现代科技馆体系建设_自然科学博物馆研究_2022.pdf",
        {
            "page": 1,
            "clip": (0.100, 0.238, 0.900, 0.372),
            "spans": [
                ((0.11, 0.26, 0.89, 0.34), "以广", "创新发展的新途径", 0, 0),
            ],
        },
    ),
    # [6b] 卢金贵等 (2022): p.1 摘要首句（含开书名号《与结尾句号ꎮ，完整高亮实体科技馆建设句）
    (
        "ev_lu2022_venue",
        "core/03_卢金贵等_高质量展览创新助力现代科技馆体系建设_自然科学博物馆研究_2022.pdf",
        {
            "page": 1,
            "clip": (0.100, 0.238, 0.900, 0.372),
            "spans": [
                ((0.11, 0.24, 0.89, 0.295), "«现代科技馆体系发展", "指导意义和现实作用ꎮ", 0, 0),
            ],
        },
    ),
    # [7] 邓理峰、涂胜彬 (2016): p.1 摘要前四句（精确停在“等方面的知识。”，不越界到“此外，”）
    (
        "ev_deng2016",
        "core/08_邓理峰_涂胜彬_青年学生的核电认知态度及核电科普偏好_科普研究_2016.pdf",
        {
            "page": 1,
            "clip": (0.105, 0.342, 0.925, 0.460),
            "spans": [
                ((0.11, 0.345, 0.92, 0.440), "本文采用了焦点小组讨论", "等方面的知识。", 0, 0),
            ],
        },
    ),
    # [8a] Aka (2025): p.2 左栏聚焦第 2 段（按实测纯白行隙裁切，起于 ANT was developed，止于 reality as a translation.）
    (
        "ev_aka2025",
        "core/10_AKA_Actor_network_theory_sustainability_systematic_review_CPL_2025.pdf",
        {
            "page": 2,
            "exact_clip": True,
            "shrink_top": 2.2,
            "shrink_bot": 0.4,
            "clip": (0.050, 0.2656, 0.502, 0.4368),
            "spans": [
                ((0.05, 0.262, 0.50, 0.438), "ANT was developed", "reality as a translation.", 0, 0),
            ],
        },
    ),
    # [8b] Aka (2025): p.2 左栏转译四环节与表征/关联转换两整句（按实测纯白行隙裁切，含上下完整语境行）
    (
        "ev_aka2025_tr",
        "core/10_AKA_Actor_network_theory_sustainability_systematic_review_CPL_2025.pdf",
        {
            "page": 2,
            "exact_clip": True,
            "shrink_top": 2.2,
            "shrink_bot": 0.4,
            "clip": (0.050, 0.4106, 0.502, 0.5292),
            "spans": [
                ((0.05, 0.415, 0.50, 0.520), "Translation is a four-stage", "2007; Latour, 1987).", 0, 0),
            ],
        },
    ),
    # [9a] Callon (1986): 扫描第 11 页左半页（原书 p.34），LockBits 精确像素标定
    (
        "ev_callon1986_ev",
        "core/14_CALLON_Sociology_of_an_actor_network_electric_vehicle_1986.pdf",
        {
            "scan_page": 11,
            "clip": (0.155, 0.1828, 0.536, 0.629),
            "rows": [
                (0.1810, 0.5240, 0.1850, 0.2015),  # The notion of actor-network is developed in order to handle these
                (0.1650, 0.5240, 0.2055, 0.2220),  # questions. This notion makes it possible to abandon the constricting
                (0.1650, 0.5240, 0.2255, 0.2422),  # framework of sociological analysis with its pre-established social cate-
                (0.1650, 0.5240, 0.2460, 0.2622),  # gories and its rigid social/natural divide. We have shown that by
                (0.1650, 0.5240, 0.2660, 0.2822),  # inserting the entities into a cluster of heterogeneous relationships, an
                (0.1650, 0.3672, 0.2862, 0.3025),  # actor-world places them into a network.
                (0.3562, 0.5240, 0.4065, 0.4242),  # An entity, firm, technical
                (0.1650, 0.5240, 0.4270, 0.4435),  # device, or social group is assigned to a black box and the actor-world
                (0.1650, 0.3845, 0.4470, 0.4630),  # may thus be seen as a bundle of black boxes.
                (0.4335, 0.5240, 0.5278, 0.5442),  # Actor-worlds are
                (0.1650, 0.5240, 0.5478, 0.5655),  # supported by all the elements which have been gathered and simplified
                (0.1650, 0.5240, 0.5675, 0.5840),  # within the translated and enlisted entities. It is by virtue of this fact
                (0.1650, 0.5240, 0.5872, 0.6062),  # that they obtain their force, and if disintegration occurs, they are, accord-
                (0.1650, 0.2680, 0.6085, 0.6220),  # ingly, weakened.
            ],
        },
    ),
    # [9b] Callon (1986): 扫描第 7 页左半页（原书 p.26），LockBits 精确像素标定
    (
        "ev_callon1986_tr",
        "core/14_CALLON_Sociology_of_an_actor_network_electric_vehicle_1986.pdf",
        {
            "scan_page": 7,
            "clip": (0.155, 0.102, 0.536, 0.8905),
            "rows": [
                (0.2005, 0.5240, 0.1285, 0.1465),  # Translation is a definition of roles, a distribution of roles and the
                (0.1650, 0.5155, 0.1485, 0.1665),  # delineation of a scenario. It speaks for others but in its own language.
                (0.2145, 0.5240, 0.5112, 0.5282),  # Successful translation depends upon the capacity of the
                (0.1650, 0.5240, 0.5305, 0.5480),  # actor-world to define and enrol entities which might challenge these
                (0.1650, 0.3450, 0.5498, 0.5665),  # definitions and enrolments.
                (0.2290, 0.5240, 0.7520, 0.7702),  # The VEL thus becomes a passageway through which all the other
                (0.1650, 0.5240, 0.7720, 0.7902),  # entities that make up its world must pass. To translate, then, is to oblige
                (0.1650, 0.3620, 0.7918, 0.8075),  # an entity to consent to detour.
                (0.1760, 0.5240, 0.8120, 0.8295),  # This is done by choosing from a spectrum of methods that ranges
                (0.1650, 0.5240, 0.8318, 0.8505),  # from seduction to pure violence by way of simple bargaining. In the
                (0.1650, 0.5240, 0.8522, 0.8710),  # case of science and technology, one of the most generally used
                (0.1650, 0.3010, 0.8718, 0.8888),  # strategies may be called problematisation.
            ],
        },
    ),
    # [10a] Neal (2022): p.7 二部投影行列度数与偶然共现完整四句（从 First, the 精确起笔，顶底整行对齐）
    (
        "ev_neal2022",
        "core/17_NEAL_backbone_R_package_extract_network_backbones_PLOS_ONE_2022.pdf",
        {
            "page": 7,
            "clip": (0.315, 0.654, 0.952, 0.905),
            "spans": [
                ((0.32, 0.80, 0.95, 0.90), "First, the row sums", "not particularly noteworthy.", 0, 0),
            ],
        },
    ),
    # [10b] Neal (2022): p.6 高网络密度遮蔽结构完整一句（精确停在 structure.，顶底整行对齐）
    (
        "ev_neal2022_density",
        "core/17_NEAL_backbone_R_package_extract_network_backbones_PLOS_ONE_2022.pdf",
        {
            "page": 6,
            "clip": (0.315, 0.340, 0.950, 0.440),
            "spans": [
                ((0.32, 0.34, 0.95, 0.38), "The weighted original network", "particular structure.", 0, 0),
            ],
        },
    ),
    # [10c] Neal (2022): p.11 连通分量与高模块度 Q 完整两句（从 Accordingly 精确起笔，顶底整行对齐）
    (
        "ev_neal2022_comp",
        "core/17_NEAL_backbone_R_package_extract_network_backbones_PLOS_ONE_2022.pdf",
        {
            "page": 11,
            "clip": (0.315, 0.800, 0.950, 0.905),
            "spans": [
                ((0.32, 0.83, 0.95, 0.902), "Accordingly, with", "(Q = 0.47).", 0, 0),
            ],
        },
    ),
    # [10d] Neal (2022): p.19 多重比较校正完整论述
    (
        "ev_neal2022_mtc",
        "core/17_NEAL_backbone_R_package_extract_network_backbones_PLOS_ONE_2022.pdf",
        {
            "page": 19,
            "clip": (0.315, 0.184, 0.948, 0.409),
            "spans": [
                ((0.32, 0.18, 0.95, 0.24), "Correcting p-values", "Correcting p-values", 0, 0),
                ((0.32, 0.32, 0.95, 0.41), "Performing a Multiple Test Correction", "inflation.", 0, 0),
            ],
        },
    ),
    # [11a] Strona et al. (2014): p.1 完整摘要三整句（精确停在 totals.，从 Here we 完整起笔）
    (
        "ev_strona2014",
        "core/16_STRONA_Fast_unbiased_procedure_randomize_binary_matrices_Nature_Communications_2014.pdf",
        {
            "page": 1,
            "clip": (0.058, 0.388, 0.702, 0.580),
            "spans": [
                ((0.06, 0.39, 0.70, 0.435), "A well-known problem", "column totals.", 0, 0),
                ((0.06, 0.46, 0.70, 0.575), "Here we introduce the", "cells.", 0, 0),
            ],
        },
    ),
    # [11b] Strona et al. (2014): p.2 共现/模块度与随机矩阵零模型完整两句（含上标 3. 与 4.）
    (
        "ev_strona2014_mod",
        "core/16_STRONA_Fast_unbiased_procedure_randomize_binary_matrices_Nature_Communications_2014.pdf",
        {
            "page": 2,
            "clip": (0.060, 0.056, 0.504, 0.278),
            "spans": [
                ((0.06, 0.125, 0.50, 0.205), "Species co-occurrence", "studies", 0, 0, 5.2),
                ((0.06, 0.205, 0.50, 0.280), "Thus, comparing the", "alone", 0, 0, 5.2),
            ],
        },
    ),
    # [12] Latour (1990): 扫描第 1 页，LockBits 精确标定从 In this paper 起笔至 durable whole. 句点结束
    (
        "ev_latour1990",
        "core/15_LATOUR_Technology_is_society_made_durable_Sociological_Review_1990.pdf",
        {
            "scan_page": 1,
            "clip": (0.055, 0.478, 0.430, 0.898),
            "rows": [
                (0.2610, 0.4135, 0.5295, 0.5462),  # In this paper I argue that in order to
                (0.0635, 0.4135, 0.5502, 0.5660),  # understand domination we have to turn away from an
                (0.0635, 0.4135, 0.5702, 0.5860),  # exclusive concern with social relations and weave them into a
                (0.0635, 0.4135, 0.5898, 0.6068),  # fabric that includes non-human actants, actants that offer the
                (0.0635, 0.3722, 0.6105, 0.6290),  # possibility of holding society together as a durable whole.
            ],
        },
    ),
    # [13] Law (1992): p.4 第 2 节完整高亮科技社会学起源与科学实践异质工程（精准止于 resistance.）
    (
        "ev_law1992",
        "core/20_LAW_Notes_on_the_theory_of_the_actor_network_Systems_Practice_1992.pdf",
        {
            "page": 4,
            "clip": (0.180, 0.074, 0.790, 0.532),
            "spans": [
                ((0.19, 0.12, 0.78, 0.16), "Actor-network authors started out", "technology.", 0, 0),
                ((0.19, 0.17, 0.78, 0.24), "And, in particular,", "heterogeneous materials.", 0, 0),
                ((0.19, 0.33, 0.78, 0.43), "The actor-network answer", "resistance.", 0, 0),
                ((0.19, 0.44, 0.78, 0.53), "So this is the actor-network", "scientific products.", 0, 0),
            ],
        },
    ),
]


def render_single_panel(page, pspec, zoom=3.2):
    r = page.rect
    cx0, cy0, cx1, cy1 = pspec["clip"]
    hl_rects = []
    if pspec.get("spans"):
        for sp_item in pspec["spans"]:
            col_norm, s_ph, e_ph, s_occ, e_occ = sp_item[:5]
            extra_x1 = sp_item[5] if len(sp_item) > 5 else 0.0
            cr = pymupdf.Rect(r.width * col_norm[0], r.height * col_norm[1], r.width * col_norm[2], r.height * col_norm[3])
            rects = span_to_line_rects(page, cr, s_ph, e_ph, s_occ, e_occ)
            if extra_x1 and rects:
                rects[-1] = pymupdf.Rect(rects[-1].x0, rects[-1].y0, rects[-1].x1 + extra_x1, rects[-1].y1)
            hl_rects.extend(rects)
    if pspec.get("rows"):
        for x0, x1, y0, y1 in pspec["rows"]:
            hl_rects.append(pymupdf.Rect(r.width * x0, r.height * y0, r.width * x1, r.height * y1))
    assert hl_rects, "Empty highlight rects"

    if pspec.get("shrink_top") or pspec.get("shrink_bot"):
        st = float(pspec.get("shrink_top", 0.0))
        sb = float(pspec.get("shrink_bot", 0.0))
        hl_rects = [pymupdf.Rect(rc.x0, rc.y0 + st, rc.x1, rc.y1 - sb) for rc in hl_rects]

    if pspec.get("scan_page") or pspec.get("exact_clip"):
        clip = pymupdf.Rect(r.width * cx0, r.height * cy0, r.width * cx1, r.height * cy1)
    else:
        ky0 = min(rc.y0 for rc in hl_rects)
        ky1 = max(rc.y1 for rc in hl_rects)
        clip = snap_clip_clean(page, cx0, cy0, cx1, cy1, keep_y0=ky0, keep_y1=ky1)

    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip, alpha=False)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    img = apply_pil_yellow_highlights(img, clip, hl_rects, zoom, pad_y=0.35)
    return img


def crop_highlighted(pdf_path, spec, out_png):
    doc = pymupdf.open(pdf_path)
    page_no = spec.get("scan_page") or spec["page"]
    page = doc[page_no - 1]

    if spec.get("vstack"):
        panels = [render_single_panel(page, ps, zoom=3.2) for ps in spec["vstack"]]
        w = max(im.width for im in panels)
        sep_h = 10
        total_h = sum(im.height for im in panels) + sep_h * (len(panels) - 1)
        canvas = Image.new("RGB", (w, total_h), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)
        y = 0
        for idx, im in enumerate(panels):
            canvas.paste(im, (0, y))
            y += im.height
            if idx < len(panels) - 1:
                mid_y = y + sep_h // 2
                draw.line([(8, mid_y), (w - 8, mid_y)], fill=(195, 200, 208), width=1)
                y += sep_h
        img = canvas
    else:
        img = render_single_panel(page, spec, zoom=3.2)

    img = ImageOps.expand(img, border=(4, 4, 4, 6), fill="#FFFFFF")
    img.save(out_png)
    doc.close()
    return page_no


def main():
    for old_png in EVID_OUT.glob("ev_*.png"):
        old_png.unlink()

    evid_manifest = {}
    for key, rel_pdf, spec in EVIDENCE_SPEC:
        pdf_path = REF_DIR / rel_pdf
        assert pdf_path.exists(), f"Missing evidence PDF: {pdf_path}"
        out_png = EVID_OUT / f"{key}.png"
        pg = crop_highlighted(pdf_path, spec, out_png)
        evid_manifest[key] = {"png": f"{key}.png", "page": pg, "pdf": rel_pdf}
        print(f"  [EVID] {key}.png -> p.{pg} ({pdf_path.name})")

    (EVID_OUT / "evidence_manifest.json").write_text(
        json.dumps(evid_manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nDONE: {len(evid_manifest)}/{len(EVIDENCE_SPEC)} glyph-snapped full-sentence evidence crops generated cleanly!")


if __name__ == "__main__":
    main()
