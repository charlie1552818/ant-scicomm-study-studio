# -*- coding: utf-8 -*-
"""
Build public/mock-exams.json and cropped amber-highlighted original PDF excerpts
for ant-scicomm-study-studio (Revised Full-Coverage Edition).

Covers:
  - 2 updated main manuscripts (manuscript_latex.pdf 10p, manuscript_report.pdf 24p)
  - 10 local core references (R01-R07 + NEW R08 Latour 1990, R09 Strona 2014, R10 Neal 2022)
  - 7 legal open-access textbook chapters & method papers (L01-L07)
  - 11 openable local source files (all 10 Python/R scripts + manuscript_journal.tex)
  - 26 visual stimulus images (all 6 cropped tables + all 4 revised 600-DPI figures + all 16 evidence crops)
  - 100% sentence-by-sentence cloze MCQ coverage (140/140 sentences in manuscript_content.py)
"""

import hashlib
import json
import pathlib
import re
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB_DIR = ROOT / "public"
DOCS_DIR = PUB_DIR / "docs"
EXCERPTS_DIR = PUB_DIR / "excerpts"
STIMULI_DIR = PUB_DIR / "stimuli"
SOURCE_DIR = PUB_DIR / "source-files"
EXCERPTS_DIR.mkdir(parents=True, exist_ok=True)

DOC_REGISTRY = [
    {
        "docCode": "M_ORIG",
        "group": "original",
        "title": "行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径（原稿 _original.docx 导出 PDF）",
        "authors": "基准原稿（6 校 20 项）",
        "venue": "A4 单栏原稿，17 页 · 含表 1–7、附表 A1、图 1–2",
        "relPath": "docs/main/manuscript_original.pdf",
        "sourceNote": "原稿考题主入口唯一基准原件：涵盖 6 所理工科特色高校 20 项公开项目、全部 156 句正文、8 张表格与 2 幅机制框图。",
    },
    {
        "docCode": "M_LATEX",
        "group": "manuscript",
        "title": "行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径（新版单栏 LaTeX 稿）",
        "authors": "匿名改写稿（11 校 46 项）",
        "venue": "沿用原稿 A4 单栏黑体加宋体版式，24 页",
        "relPath": "docs/main/manuscript_latex.pdf",
        "sourceNote": "新版 11 校 46 项定稿：采用与原稿一致的 A4 单栏黑体加宋体版式，融入加权网络结构特征重构双重转译机制，含 4 幅黑白期刊图（扁外椭圆加立内椭圆眼状协同网络图 4a 与原稿风格两幅机理框图）、11 张三线表、附表 A1 与 20 篇核心文献。",
    },
    {
        "docCode": "M_REPORT",
        "group": "manuscript",
        "title": "行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径（新版单栏高亮研究报告）",
        "authors": "匿名研究报告（11 校 46 项）",
        "venue": "沿用原稿单栏版式带 20 篇原件 31 张高亮图、8 张白底多彩代码结果卡与 43 张高校官网截图，47 页",
        "relPath": "docs/main/manuscript_report.pdf",
        "sourceNote": "新版同源研究报告，采用原稿 A4 单栏黑体加宋体版式，嵌入全部 20 篇核心文献的 31 张原文黄色高亮截图、8 张白底多彩代码与运行结果卡（含核心统计检验与图 1、图 4 绘图代码卡）、4 幅黑白图、11 张三线表及附录 A 全部 46 项高校官网核对卡。",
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
        "sourceNote": "本地核心参考文献 [6]，综述 ANT 异质性与对称性原则、转译定义、社会技术图谱法及 197 篇文献科学计量格局。",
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
        "docCode": "R08",
        "group": "reference",
        "title": "Technology is society made durable",
        "authors": "Bruno Latour",
        "venue": "The Sociological Review, 1990, 38(S1): 103-131",
        "relPath": "docs/refs/R08_latour_1990_technology_society_durable.pdf",
        "sourceNote": "新版新增核心参考文献 [10]，通过旅馆钥匙配重案例阐释非人行动者如何维系社会持久性及 AND/OR 关联与替代维度。",
    },
    {
        "docCode": "R09",
        "group": "reference",
        "title": "A fast and unbiased procedure to randomize ecological binary matrices with fixed row and column totals",
        "authors": "Giovanni Strona, Domenico Nappo, Francesco Boccacci, et al.",
        "venue": "Nature Communications, 2014, 5: 4114",
        "relPath": "docs/refs/R09_strona_2014_curveball_binary_matrices.pdf",
        "sourceNote": "新版新增核心参考文献 [9]，提出固定行列总数的无偏 Curveball 随机矩阵算法，支撑主稿第 3.2 节 1 万次零模型检验。",
    },
    {
        "docCode": "R10",
        "group": "reference",
        "title": "backbone: An R package to extract network backbones",
        "authors": "Zachary P. Neal",
        "venue": "PLOS ONE, 2022, 17(5): e0269137",
        "relPath": "docs/refs/R10_neal_2022_backbone_r_package.pdf",
        "sourceNote": "新版新增核心参考文献，揭示二部投影连边膨胀机制、高密度遮蔽效应与多重比较校正。",
    },
    {
        "docCode": "R11",
        "group": "reference",
        "title": "如何提升高校教师的科普意愿：环境、资源、成本与满足感",
        "authors": "谢起慧, 李苏蕊, 韩宇珊, 等",
        "venue": "科普研究, 2023, 18(01): 60-69",
        "relPath": "docs/refs/R11_xie_2023_university_teachers_scipop.pdf",
        "sourceNote": "新版核心参考文献，考察高校教师科普意愿、高校科普资源开发与高校实验室科技资源科普化。",
    },
    {
        "docCode": "R12",
        "group": "reference",
        "title": "建设高质量科普体系服务构建新发展格局——中国科协九大以来我国科普事业发展成就巡礼",
        "authors": "郑念, 王唯滢",
        "venue": "科技导报, 2021, 39(10): 25-33",
        "relPath": "docs/refs/R12_zheng_2021_high_quality_scipop.pdf",
        "sourceNote": "新版核心参考文献，总结数字化科普资源共建共享及高等院校、科研机构与企业协同推进科普平台共建。",
    },
    {
        "docCode": "R13",
        "group": "reference",
        "title": "Notes on the theory of the actor-network: ordering, strategy, and heterogeneity",
        "authors": "John Law",
        "venue": "Systems Practice, 1992, 5(4): 379-393",
        "relPath": "docs/refs/R13_law_1992_notes_on_ant.pdf",
        "sourceNote": "新版核心参考文献，阐释行动者网络理论源于科技社会学并将科学实践视为异质工程的经典论述。",
    },
    {
        "docCode": "R14",
        "group": "reference",
        "title": "粤港澳大湾区建设国际科技创新中心的战略思考",
        "authors": "叶玉瑶, 王景诗, 吴康敏, 等",
        "venue": "热带地理, 2020, 40(01): 27-39",
        "relPath": "docs/refs/R14_ye_2020_gba_innovation_center.pdf",
        "sourceNote": "原稿参考文献 [16]（新版 [1]），剖析粤港澳大湾区创新要素集聚及跨法域制度障碍与协同需求。",
    },
    {
        "docCode": "R15",
        "group": "reference",
        "title": "行动者网络视角下乡村片区化发展及其空间生产机制——以杭州市小古城村为例",
        "authors": "江一帆, 武前波, 黄琴诗",
        "venue": "热带地理, 2025, 45(09): 1591-1604",
        "relPath": "docs/refs/R15_jiang_2025_ant_rural_cluster.pdf",
        "sourceNote": "新版核心参考文献 [11]，从行动者网络视域分析具体实践中的多主体转译过程与协作网络形成机制。",
    },
    {
        "docCode": "R16",
        "group": "reference",
        "title": "The Structure and Function of Complex Networks",
        "authors": "M. E. J. Newman",
        "venue": "SIAM Review, 2003, 45(2): 167-256",
        "relPath": "docs/refs/R16_newman_2003_complex_networks.pdf",
        "sourceNote": "新版核心参考文献 [16]，系统定义连通分支（component）与最大连通子图占比（largest connected component share）。",
    },
    {
        "docCode": "R17",
        "group": "reference",
        "title": "The architecture of complex weighted networks",
        "authors": "A. Barrat, M. Barthélemy, R. Pastor-Satorras, A. Vespignani",
        "venue": "PNAS, 2004, 101(11): 3747-3752",
        "relPath": "docs/refs/R17_barrat_2004_weighted_networks.pdf",
        "sourceNote": "新版核心参考文献 [17]，定义加权网络节点强度（node strength）$s_i = \\sum_j a_{ij} w_{ij}$。",
    },
    {
        "docCode": "R18",
        "group": "reference",
        "title": "Efficient Behavior of Small-World Networks",
        "authors": "Vito Latora, Massimo Marchiori",
        "venue": "Physical Review Letters, 2001, 87(19): 198701",
        "relPath": "docs/refs/R18_latora_2001_global_efficiency.pdf",
        "sourceNote": "新版核心参考文献 [18]，提出适用于加权与非连通网络的全局效率（weighted global efficiency）$E(G)$。",
    },
    {
        "docCode": "R19",
        "group": "reference",
        "title": "Fast unfolding of communities in large networks",
        "authors": "Vincent D. Blondel, Jean-Loup Guillaume, Renaud Lambiotte, Etienne Lefebvre",
        "venue": "Journal of Statistical Mechanics, 2008(10): P10008",
        "relPath": "docs/refs/R19_blondel_2008_louvain_communities.pdf",
        "sourceNote": "新版核心参考文献 [19]，提出 Louvain 社群划分算法、加权模块度 $Q$ 及节点遍历顺序依赖特性。",
    },
    {
        "docCode": "R20",
        "group": "reference",
        "title": "Consensus clustering in complex networks",
        "authors": "Andrea Lancichinetti, Santo Fortunato",
        "venue": "Scientific Reports, 2012, 2: 336",
        "relPath": "docs/refs/R20_lancichinetti_2012_consensus_clustering.pdf",
        "sourceNote": "新版核心参考文献 [20]，论证随机性社群发现算法在多次运行中以最大模块度划分作为最优解的常规准则，直接支撑 200 次 Louvain 迭代取最大模块度 $Q$。",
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

SOURCE_FILES_META = [
    ("build/r/02_network_analysis.R", "r", "R (igraph) 基础网络独立复核脚本", [20]),
    ("build/r/03_translation_synergy_analysis.R", "r", "第 3–4 节统计检验、Curveball 零模型与协同网络唯一计算脚本", [20]),
    ("build/r/04_generate_figures.R", "r", "图 1 至图 4 高清 600-DPI 绘图脚本", [21]),
    ("build/python/06_verify_section34.py", "python", "独立纯 NumPy/SciPy 跨平台复核脚本", [21]),
    ("build/python/01_build_and_analyze_ant_data.py", "python", "46 项编码主表、五维文本分析与主网络构建脚本", [22]),
    ("build/python/manuscript_content.py", "python", "三稿同源正文信源与启动断言模块", [22]),
    ("build/python/manuscript_refs_and_tables.py", "python", "19 篇核心文献注册表与全部三线表动态生成模块", [22]),
    ("build/python/04_build_latex_and_word.py", "python", "原稿单栏版式 LaTeX 与 Word 同源排版及规范检查脚本", [22]),
    ("build/python/04b_build_mechanism_diagrams.py", "python", "纯黑白灰度矢量转译过程与双重转译机制框图生成脚本", [22]),
    ("build/python/05_build_highlighted_report.py", "python", "原稿单栏版式高亮研究报告与 46 项官网截图自动拼装脚本", [22]),
    ("build/python/05a_crop_evidence_and_terms.py", "python", "本地文献 PDF 原文黄色高亮防断字裁切引擎", [22]),
    ("build/python/05b_render_code_evidence.py", "python", "核心分析代码彩色语法高亮与运行结果卡片渲染脚本", [22]),
    ("build/python/05c_build_word_reports_and_bundle.py", "python", "全套 w_ 前缀 Word 文档、共享压缩包与双目录镜像脚本", [22]),
    ("build/python/07_intercoder_reliability.py", "python", "双人独立盲评编码手册与一致率/Kappa/AC1/Alpha 核算脚本", [22]),
    ("build/latex/journal/manuscript_journal.tex", "latex", "新版单栏 XeLaTeX 完整源文件", [9, 10, 11, 12, 13, 14, 15]),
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
        "checkedAt": "2026-12-23",
        "loginEntryUrl": "https://library.gdut.edu.cn/",
        "loginNote": "正在同步广东工业大学图书馆馆藏目录与电子书登录入口信息。",
        "books": [],
    }


def remap_paper_ids(papers, questions, id_offset):
    remapped_papers = []
    for p in papers:
        p2 = dict(p)
        p2["id"] = p["id"] + id_offset
        remapped_papers.append(p2)
    remapped_qs = []
    for q in questions:
        q2 = dict(q)
        q2["paperId"] = q["paperId"] + id_offset
        remapped_qs.append(q2)
    return remapped_papers, remapped_qs


def main():
    from q_original_part1 import ORIGINAL_PAPERS_PART1, ORIGINAL_QUESTIONS_PART1, ORIG_SENT_BY_ID
    from q_original_part2 import ORIGINAL_PAPERS_PART2, ORIGINAL_QUESTIONS_PART2
    from q_original_visuals import ORIGINAL_VISUAL_PAPERS, ORIGINAL_VISUAL_QUESTIONS
    from q_revised_part1 import REVISED_PAPERS_PART1, REVISED_QUESTIONS_PART1, SENT_BY_ID
    from q_revised_part2 import REVISED_PAPERS_PART2, REVISED_QUESTIONS_PART2
    from q_tables_figures import TABLE_FIGURE_PAPERS, TABLE_FIGURE_QUESTIONS, REVISED_PROOF_CHAINS
    from q_evidence_figures import EVIDENCE_FIGURE_PAPERS, EVIDENCE_FIGURE_QUESTIONS
    from q_source_code import CODE_PAPERS, CODE_QUESTIONS
    from q_references import REFERENCE_PAPERS, REFERENCE_QUESTIONS
    from q_new_references import NEW_REFERENCE_PAPERS, NEW_REFERENCE_QUESTIONS
    from q_lectures import LECTURE_PAPERS, LECTURE_QUESTIONS

    # Original papers occupy IDs 1..8 (O01-O08)
    orig_papers = ORIGINAL_PAPERS_PART1 + ORIGINAL_PAPERS_PART2 + ORIGINAL_VISUAL_PAPERS
    orig_qs = ORIGINAL_QUESTIONS_PART1 + ORIGINAL_QUESTIONS_PART2 + ORIGINAL_VISUAL_QUESTIONS

    # Extended papers occupy IDs 9..35:
    # V01-V11 (1..11 -> 9..19), C01-C03 (11..13 -> 20..22), R01-R07 (8..14 -> 23..29), R08-R10 (21..23 -> 30..32), L01-L03 (15..17 -> 33..35)
    v1_papers, v1_qs = remap_paper_ids(REVISED_PAPERS_PART1, REVISED_QUESTIONS_PART1, +8)
    v2_papers, v2_qs = remap_paper_ids(REVISED_PAPERS_PART2, REVISED_QUESTIONS_PART2, +8)
    tf_papers, tf_qs = remap_paper_ids(TABLE_FIGURE_PAPERS, TABLE_FIGURE_QUESTIONS, +8)
    ef_papers, ef_qs = remap_paper_ids(EVIDENCE_FIGURE_PAPERS, EVIDENCE_FIGURE_QUESTIONS, +8)
    code_papers, code_qs = remap_paper_ids(CODE_PAPERS, CODE_QUESTIONS, +9)
    ref_old_papers, ref_old_qs = remap_paper_ids(REFERENCE_PAPERS, REFERENCE_QUESTIONS, +15)
    ref_new_papers, ref_new_qs = remap_paper_ids(NEW_REFERENCE_PAPERS, NEW_REFERENCE_QUESTIONS, +9)
    lec_papers, lec_qs = remap_paper_ids(LECTURE_PAPERS, LECTURE_QUESTIONS, +18)

    all_papers_spec = (
        orig_papers
        + v1_papers
        + v2_papers
        + tf_papers
        + ef_papers
        + code_papers
        + ref_old_papers
        + ref_new_papers
        + lec_papers
    )
    all_questions_spec = (
        orig_qs
        + v1_qs
        + v2_qs
        + tf_qs
        + ef_qs
        + code_qs
        + ref_old_qs
        + ref_new_qs
        + lec_qs
    )

    # Assert contiguous unique paper IDs 1..35
    pids = [p["id"] for p in all_papers_spec]
    assert pids == list(range(1, len(all_papers_spec) + 1)), f"Non-contiguous paper IDs: {pids}"

    # Assert 100% original sentence coverage (156/156) AND 100% revised sentence coverage (153/153)
    covered_orig_sids = {q["sentenceId"] for q in orig_qs if q.get("sentenceId")}
    assert covered_orig_sids == set(ORIG_SENT_BY_ID.keys()), (
        f"Original sentence coverage gap! {len(covered_orig_sids)}/{len(ORIG_SENT_BY_ID)}; missing={sorted(set(ORIG_SENT_BY_ID) - covered_orig_sids)}"
    )
    covered_sids = {q["sentenceId"] for q in (v1_qs + v2_qs) if q.get("sentenceId")}
    assert covered_sids == set(SENT_BY_ID.keys()), (
        f"Revised sentence coverage gap! {len(covered_sids)}/{len(SENT_BY_ID)}; missing={sorted(set(SENT_BY_ID) - covered_sids)}"
    )

    # Cache-aware crop generation: reuse existing content-addressed crops & clean stale ones at end
    existing_pngs = {f.name for f in EXCERPTS_DIR.glob("*.png")}
    used_pngs = set()

    cache = PdfCache()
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

    # Register openable source files
    source_files = []
    for rel_path, lang, desc, sf_pids in SOURCE_FILES_META:
        fp = SOURCE_DIR / rel_path
        assert fp.exists(), f"Missing staged source file: {fp}"
        text = fp.read_text(encoding="utf-8", errors="replace")
        source_files.append(
            {
                "filePath": rel_path,
                "fileName": fp.name,
                "title": desc,
                "language": lang,
                "lineCount": len(text.splitlines()),
                "sizeKb": max(1, fp.stat().st_size // 1024),
                "url": f"./source-files/{rel_path}",
                "paperIds": sf_pids,
            }
        )

    doc_pages_map = {d["docCode"]: d["totalPages"] for d in documents}
    doc_url_map = {d["docCode"]: d["pdfUrl"] for d in documents}
    doc_title_map = {d["docCode"]: d["title"] for d in documents}
    doc_group_map = {d["docCode"]: d["group"] for d in documents}

    # Build questions & crop highlighted excerpts (content-addressed cache for fast rebuilds)
    built_questions = []
    status_counts = {"exact": 0, "normalized": 0, "scan": 0, "fallback": 0}
    fallback_items = []
    crop_cache = {}
    unique_crops = 0
    cited_docs = set()

    for q in all_questions_spec:
        ev_items = []
        for idx, ev in enumerate(q.get("evidence", [])):
            dc = ev["docCode"]
            cited_docs.add(dc)
            dedup_key = (
                dc,
                ev.get("page", 1),
                tuple(ev.get("anchors", [])),
                tuple(ev["scanBox"]) if ev.get("scanBox") else None,
            )
            if dedup_key in crop_cache:
                img_name, pg, tot, w, h, st = crop_cache[dedup_key]
            else:
                h_hex = hashlib.md5(repr(dedup_key).encode("utf-8")).hexdigest()[:10]
                img_name = f"{q['id']}_ev{idx + 1}_{h_hex}.png"
                out_png = EXCERPTS_DIR / img_name
                if out_png.exists() and out_png.stat().st_size > 1000:
                    doc_obj = cache.get(dc)
                    tot = len(doc_obj)
                    ph = max(1, min(tot, ev.get("page", 1)))
                    reused = False
                    if ev.get("scanBox"):
                        with Image.open(out_png) as im:
                            w, h = im.size
                        pg, st, reused = ph, "scan", True
                    else:
                        for anc in ev.get("anchors", []):
                            if anc and doc_obj[ph - 1].search_for(anc):
                                with Image.open(out_png) as im:
                                    w, h = im.size
                                pg, st, reused = ph, "exact", True
                                break
                    if not reused:
                        pg, tot, w, h, st = crop_evidence(
                            cache, dc, ev.get("page", 1), ev.get("anchors", []), out_png, scan_box=ev.get("scanBox")
                        )
                else:
                    pg, tot, w, h, st = crop_evidence(
                        cache,
                        dc,
                        ev.get("page", 1),
                        ev.get("anchors", []),
                        out_png,
                        scan_box=ev.get("scanBox"),
                    )
                crop_cache[dedup_key] = (img_name, pg, tot, w, h, st)
                unique_crops += 1
            used_pngs.add(img_name)
            status_counts[st] = status_counts.get(st, 0) + 1
            if st == "fallback":
                fallback_items.append((q["id"], dc, ev.get("page"), ev.get("anchors")))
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

        # Populate stemImages dimensions
        stem_images = []
        for simg in q.get("stemImages", []):
            rel = simg["imageUrl"].lstrip("./")
            sp = PUB_DIR / rel
            assert sp.exists(), f"Missing stem stimulus image: {sp}"
            with Image.open(sp) as im:
                sw, sh = im.size
            stem_images.append(
                {
                    "imageUrl": simg["imageUrl"],
                    "caption": simg["caption"],
                    "docCode": simg.get("docCode", "M_LATEX"),
                    "page": simg.get("page", 1),
                    "width": sw,
                    "height": sh,
                }
            )

        # Ensure every question has explicit jumpBack
        jb = q.get("jumpBack")
        if jb is None and ev_items:
            first_ev = ev_items[0]
            jb = {
                "kind": "pdf",
                "docCode": first_ev["docCode"],
                "page": first_ev["page"],
                "label": f"位置跳回 · {first_ev['docCode']} 第 {first_ev['page']} 页",
                "section": first_ev["section"],
            }
        elif jb and jb.get("kind") == "pdf" and ev_items:
            # Sync page with matched evidence page if same docCode
            if ev_items[0]["docCode"] == jb["docCode"]:
                jb = dict(jb)
                jb["page"] = ev_items[0]["page"]

        q_obj = {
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
        if q.get("sentenceId"):
            q_obj["sentenceId"] = q["sentenceId"]
        if stem_images:
            q_obj["stemImages"] = stem_images
        if jb:
            q_obj["jumpBack"] = jb
        if q.get("codeJump"):
            cj = dict(q["codeJump"])
            assert (SOURCE_DIR / cj["filePath"]).exists(), f"Missing codeJump file: {cj['filePath']}"
            q_obj["codeJump"] = cj

        built_questions.append(q_obj)

    cache.close_all()

    for stale in existing_pngs - used_pngs:
        sp = EXCERPTS_DIR / stale
        if sp.exists():
            sp.unlink()

    if fallback_items:
        print("FALLBACK CROPS FOUND:", fallback_items)
        raise RuntimeError(f"Found {len(fallback_items)} fallback PDF crops!")

    # Verify proof chain questionIds all exist
    all_qids = {q["id"] for q in built_questions}
    for ch in REVISED_PROOF_CHAINS:
        for node in ch["nodes"]:
            for qid in node["questionIds"]:
                assert qid in all_qids, f"Proof chain {ch['id']} references missing question {qid}"

    built_papers = []
    for p in all_papers_spec:
        pqs = [q for q in built_questions if q["paperId"] == p["id"]]
        mcq_n = sum(1 for q in pqs if len(q["options"]) > 0 and len(q["answerKeys"]) > 0)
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

    stim_files = list(STIMULI_DIR.glob("*.png"))
    used_stim_names = {
        pathlib.Path(simg["imageUrl"]).name
        for q in built_questions
        for simg in q.get("stemImages", [])
    }
    missing_from_questions = sorted({f.name for f in stim_files} - used_stim_names)
    assert not missing_from_questions, f"Stimulus PNGs not assigned to any question: {missing_from_questions}"

    orig_stim_names = {
        pathlib.Path(simg["imageUrl"]).name
        for q in orig_qs
        for simg in q.get("stemImages", [])
    }

    dataset = {
        "summary": {
            "sourceTitle": "行动者网络视域下粤港澳大湾区高校科技传播的转译机制、协同特征与优化路径",
            "totalPapers": len(built_papers),
            "originalPaperCount": sum(1 for p in built_papers if p["group"] == "original"),
            "originalQuestionCount": len(orig_qs),
            "originalSentenceCoverage": len(covered_orig_sids),
            "originalStimulusCount": len(orig_stim_names),
            "manuscriptPaperCount": sum(1 for p in built_papers if p["group"] == "manuscript"),
            "codePaperCount": sum(1 for p in built_papers if p["group"] == "code"),
            "referencePaperCount": sum(1 for p in built_papers if p["group"] == "reference"),
            "lecturePaperCount": sum(1 for p in built_papers if p["group"] == "lecture"),
            "totalQuestions": len(built_questions),
            "typeCounts": type_counts,
            "totalEvidenceImages": unique_crops,
            "totalStimulusImages": len(stim_files),
            "totalSourceFiles": len(source_files),
            "revisedSentenceCoverage": len(covered_sids),
            "uniqueDocsCited": len(cited_docs),
        },
        "documents": documents,
        "sourceFiles": source_files,
        "gdutLibraryCatalog": load_gdut_catalog(),
        "papers": built_papers,
        "proofChains": REVISED_PROOF_CHAINS,
        "questions": built_questions,
    }

    out_json = PUB_DIR / "mock-exams.json"
    out_json.write_text(json.dumps(dataset, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"BUILT mock-exams.json: {len(built_papers)} papers ({len(orig_papers)} orig + {len(built_papers)-len(orig_papers)} ext), "
        f"{len(built_questions)} questions ({len(covered_orig_sids)}/{len(ORIG_SENT_BY_ID)} orig sents, "
        f"{len(covered_sids)}/{len(SENT_BY_ID)} revised sents), {len(documents)} PDFs, {len(source_files)} source files, "
        f"{len(stim_files)} stimuli, {unique_crops} unique amber crops. Match stats: {status_counts}"
    )


if __name__ == "__main__":
    main()
