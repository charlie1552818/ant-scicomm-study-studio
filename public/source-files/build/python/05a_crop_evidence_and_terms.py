import json
import pathlib
import pymupdf
from PIL import Image, ImageDraw, ImageOps

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent.parent
REF_DIR = BASE_DIR / "reference"
EVID_OUT = BASE_DIR / "build" / "latex" / "report" / "figures" / "evidence"
EVID_OUT.mkdir(parents=True, exist_ok=True)

def get_lines_in_rect(page, col_rect):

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

    s_hits = page.search_for(start_phrase, clip=col_rect)
    assert s_hits, f"Start phrase not found: {start_phrase!r} in {col_rect}"
    e_hits = page.search_for(end_phrase, clip=col_rect)
    assert e_hits, f"End phrase not found: {end_phrase!r} in {col_rect}"

    sr = s_hits[start_occ]

    valid_e = [er for er in e_hits if er.y1 >= sr.y0 - 2 and (er.y0 > sr.y0 + 3 or er.x1 >= sr.x0)]
    assert valid_e, f"End phrase {end_phrase!r} not after start {start_phrase!r}"
    er = valid_e[end_occ]

    if abs(sr.y0 - er.y0) <= 5.0 and abs(sr.y1 - er.y1) <= 6.0:
        return [pymupdf.Rect(sr.x0, min(sr.y0, er.y0), er.x1, max(sr.y1, er.y1))]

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

            if lx1 > x0 + 2 and lx0 < x1 - 2:
                all_lines.append((ly0, ly1))
    if not all_lines:
        return pymupdf.Rect(x0, y0, x1, y1)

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

EVIDENCE_SPEC = [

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

    (
        "ev_callon1986_ev",
        "core/14_CALLON_Sociology_of_an_actor_network_electric_vehicle_1986.pdf",
        {
            "scan_page": 11,
            "clip": (0.155, 0.1828, 0.536, 0.629),
            "rows": [
                (0.1810, 0.5240, 0.1850, 0.2015),
                (0.1650, 0.5240, 0.2055, 0.2220),
                (0.1650, 0.5240, 0.2255, 0.2422),
                (0.1650, 0.5240, 0.2460, 0.2622),
                (0.1650, 0.5240, 0.2660, 0.2822),
                (0.1650, 0.3672, 0.2862, 0.3025),
                (0.3562, 0.5240, 0.4065, 0.4242),
                (0.1650, 0.5240, 0.4270, 0.4435),
                (0.1650, 0.3845, 0.4470, 0.4630),
                (0.4335, 0.5240, 0.5278, 0.5442),
                (0.1650, 0.5240, 0.5478, 0.5655),
                (0.1650, 0.5240, 0.5675, 0.5840),
                (0.1650, 0.5240, 0.5872, 0.6062),
                (0.1650, 0.2680, 0.6085, 0.6220),
            ],
        },
    ),

    (
        "ev_callon1986_tr",
        "core/14_CALLON_Sociology_of_an_actor_network_electric_vehicle_1986.pdf",
        {
            "scan_page": 7,
            "clip": (0.155, 0.102, 0.536, 0.8905),
            "rows": [
                (0.2005, 0.5240, 0.1285, 0.1465),
                (0.1650, 0.5155, 0.1485, 0.1665),
                (0.2145, 0.5240, 0.5112, 0.5282),
                (0.1650, 0.5240, 0.5305, 0.5480),
                (0.1650, 0.3450, 0.5498, 0.5665),
                (0.2290, 0.5240, 0.7520, 0.7702),
                (0.1650, 0.5240, 0.7720, 0.7902),
                (0.1650, 0.3620, 0.7918, 0.8075),
                (0.1760, 0.5240, 0.8120, 0.8295),
                (0.1650, 0.5240, 0.8318, 0.8505),
                (0.1650, 0.5240, 0.8522, 0.8710),
                (0.1650, 0.3010, 0.8718, 0.8888),
            ],
        },
    ),

    (
        "ev_jiang2025",
        "core/22_江一帆等_行动者网络视角下乡村片区化发展及其空间生产机制_热带地理_2025.pdf",
        {
            "page": 2,
            "hstack": [
                {
                    "page": 2,
                    "clip": (0.506, 0.462, 0.908, 0.854),
                    "spans": [
                        ((0.505, 0.480, 0.905, 0.560), "尝试借助行动者网络", "隐喻权力。", 0, 0),
                        ((0.505, 0.720, 0.908, 0.836), "该理论包含行动者", "构建完整的网络", 0, 0),
                    ],
                },
                {
                    "page": 11,
                    "clip": (0.098, 0.720, 0.496, 0.870),
                    "rows": [
                        (0.159, 0.484, 0.834, 0.848),
                        (0.107, 0.460, 0.852, 0.866),
                    ],
                },
            ],
        },
    ),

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

    (
        "ev_latour1990",
        "core/15_LATOUR_Technology_is_society_made_durable_Sociological_Review_1990.pdf",
        {
            "scan_page": 1,
            "clip": (0.055, 0.478, 0.430, 0.898),
            "rows": [
                (0.2610, 0.4135, 0.5295, 0.5462),
                (0.0635, 0.4135, 0.5502, 0.5660),
                (0.0635, 0.4135, 0.5702, 0.5860),
                (0.0635, 0.4135, 0.5898, 0.6068),
                (0.0635, 0.3722, 0.6105, 0.6290),
            ],
        },
    ),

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

    (
        "ev_newman2003",
        "core/23_NEWMAN_Structure_and_function_of_complex_networks_SIAM_Review_2003.pdf",
        {
            "page": 19,
            "vstack": [
                {
                    "page": 5,
                    "exact_clip": True,
                    "clip": (0.212, 0.3200, 0.784, 0.3780),
                    "spans": [
                        ((0.212, 0.3200, 0.784, 0.3780), "Component:", "edges of the graph.", 0, 0),
                    ],
                },
                {
                    "page": 19,
                    "exact_clip": True,
                    "clip": (0.508, 0.6981, 0.924, 0.8573),
                    "spans": [
                        ((0.508, 0.6981, 0.924, 0.8573), "In some networks", "limit of large graph size.", 0, 0),
                    ],
                },
            ],
        },
    ),

    (
        "ev_barrat2004",
        "core/24_BARRAT_Architecture_of_complex_weighted_networks_PNAS_2004.pdf",
        {
            "page": 2,
            "vstack": [
                {
                    "page": 2,
                    "exact_clip": True,
                    "clip": (0.510, 0.8202, 0.926, 0.9220),
                    "rows": [
                        (0.588, 0.920, 0.8208, 0.8350),
                        (0.517, 0.920, 0.8350, 0.8490),
                        (0.517, 0.829, 0.8490, 0.8640),
                        (0.660, 0.920, 0.8750, 0.9180),
                    ],
                },
                {
                    "page": 3,
                    "exact_clip": True,
                    "clip": (0.082, 0.0640, 0.496, 0.1837),
                    "spans": [
                        ((0.082, 0.0640, 0.496, 0.1050), "This quantity measures", "of their connections.", 0, 0),
                        ((0.082, 0.1500, 0.496, 0.1837), "This quantity is a natural", "in the network.", 0, 0),
                    ],
                },
            ],
        },
    ),

    (
        "ev_latora2001",
        "core/25_LATORA_Efficient_behavior_of_small_world_networks_PRL_2001.pdf",
        {
            "page": 2,
            "vstack": [
                {
                    "page": 2,
                    "exact_clip": True,
                    "clip": (0.082, 0.5960, 0.496, 0.7400),
                    "rows": [
                        (0.1380, 0.490, 0.5968, 0.6115),
                        (0.0870, 0.490, 0.6120, 0.6260),
                        (0.0870, 0.490, 0.6270, 0.6420),
                        (0.0870, 0.490, 0.6420, 0.6570),
                        (0.0870, 0.490, 0.6570, 0.6720),
                        (0.0870, 0.188, 0.6720, 0.6860),
                        (0.1220, 0.490, 0.6860, 0.7360),
                    ],
                },
                {
                    "page": 2,
                    "exact_clip": True,
                    "clip": (0.510, 0.1129, 0.926, 0.1582),
                    "rows": [
                        (0.6585, 0.9200, 0.1138, 0.1275),
                        (0.5170, 0.8565, 0.1290, 0.1430),
                    ],
                },
                {
                    "page": 2,
                    "exact_clip": True,
                    "clip": (0.510, 0.3398, 0.926, 0.3847),
                    "rows": [
                        (0.5730, 0.9200, 0.3404, 0.3535),
                        (0.5170, 0.9200, 0.3550, 0.3690),
                        (0.5170, 0.7080, 0.3700, 0.3840),
                    ],
                },
            ],
        },
    ),

    (
        "ev_blondel2008",
        "core/26_BLONDEL_Fast_unfolding_of_communities_in_large_networks_JSTAT_2008.pdf",
        {
            "page": 2,
            "vstack": [
                {
                    "page": 2,
                    "exact_clip": True,
                    "clip": (0.108, 0.6102, 0.855, 0.8238),
                    "rows": [
                        (0.272, 0.846, 0.6120, 0.6280),
                        (0.117, 0.846, 0.6320, 0.6480),
                        (0.117, 0.846, 0.6520, 0.6680),
                        (0.117, 0.846, 0.6720, 0.6890),
                        (0.117, 0.456, 0.6920, 0.7090),
                        (0.232, 0.846, 0.7150, 0.7640),
                        (0.117, 0.846, 0.7640, 0.7820),
                        (0.117, 0.846, 0.7840, 0.8020),
                        (0.117, 0.786, 0.8030, 0.8228),
                    ],
                },
                {
                    "page": 4,
                    "exact_clip": True,
                    "clip": (0.108, 0.2883, 0.855, 0.5298),
                    "rows": [
                        (0.155, 0.846, 0.2905, 0.3060),
                        (0.117, 0.498, 0.3105, 0.3260),
                        (0.466, 0.846, 0.4915, 0.5075),
                        (0.117, 0.846, 0.5118, 0.5278),
                    ],
                },
            ],
        },
    ),

    (
        "ev_latora2001_formula",
        "core/25_LATORA_Efficient_behavior_of_small_world_networks_PRL_2001.pdf",
        {
            "page": 2,
            "exact_clip": True,
            "clip": (0.082, 0.5962, 0.496, 0.7400),
            "rows": [
                (0.1380, 0.490, 0.5968, 0.6115),
                (0.0870, 0.490, 0.6120, 0.6260),
                (0.0870, 0.490, 0.6270, 0.6420),
                (0.0870, 0.490, 0.6420, 0.6570),
                (0.0870, 0.490, 0.6570, 0.6720),
                (0.0870, 0.188, 0.6720, 0.6860),
                (0.1220, 0.490, 0.6860, 0.7360),
            ],
        },
    ),

    (
        "ev_blondel2008_order",
        "core/26_BLONDEL_Fast_unfolding_of_communities_in_large_networks_JSTAT_2008.pdf",
        {
            "page": 4,
            "exact_clip": True,
            "clip": (0.108, 0.4870, 0.855, 0.6530),
            "rows": [
                (0.4660, 0.8460, 0.4912, 0.5075),
                (0.1160, 0.8460, 0.5115, 0.5280),
                (0.1160, 0.8460, 0.5318, 0.5482),
                (0.1160, 0.3280, 0.5518, 0.5682),
            ],
        },
    ),

    (
        "ev_lancichinetti2012",
        "core/27_LANCICHINETTI_Consensus_clustering_in_complex_networks_SciRep_2012.pdf",
        {
            "page": 5,
            "exact_clip": True,
            "clip": (0.080, 0.1405, 0.496, 0.2278),
            "rows": [
                (0.1025, 0.4910, 0.1418, 0.1542),
                (0.0860, 0.4910, 0.1563, 0.1688),
                (0.0860, 0.4910, 0.1708, 0.1832),
                (0.0860, 0.2585, 0.1852, 0.1978),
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

    if spec.get("hstack"):
        panels = [
            render_single_panel(doc[ps["page"] - 1] if ps.get("page") else page, ps, zoom=3.2)
            for ps in spec["hstack"]
        ]
        h = max(im.height for im in panels)
        sep_w = 14
        total_w = sum(im.width for im in panels) + sep_w * (len(panels) - 1)
        canvas = Image.new("RGB", (total_w, h), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)
        x = 0
        for idx, im in enumerate(panels):
            y_off = (h - im.height) // 2
            canvas.paste(im, (x, y_off))
            x += im.width
            if idx < len(panels) - 1:
                mid_x = x + sep_w // 2
                draw.line([(mid_x, 8), (mid_x, h - 8)], fill=(180, 185, 195), width=2)
                x += sep_w
        img = canvas
    elif spec.get("vstack"):
        panels = [
            render_single_panel(doc[ps["page"] - 1] if ps.get("page") else page, ps, zoom=3.2)
            for ps in spec["vstack"]
        ]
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
