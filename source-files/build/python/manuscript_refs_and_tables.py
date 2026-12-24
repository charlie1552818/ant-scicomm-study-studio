# -*- coding: utf-8 -*-
"""
统一信源模块（Part 1：46 项扩展项目制表 + 本地 PDF 文献注册表）：
- 严格遵循 AGENTS.md 与本地浏览器引文规范：仅注册 reference/core/ 中已归档的原始 PDF；
- 彻底清除全部绿色增补文献与扩展表；
- 动态读取 data/coded_dataset/、data/network_analysis/ 与 data/tables/ 生成全部论文三线表与附表 A1。
"""

import csv
import json
import pathlib

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent.parent  # academic management/
DATA_DIR = BASE_DIR / "data"
CODED_DIR = DATA_DIR / "coded_dataset"
NET_DIR = DATA_DIR / "network_analysis"
S34_DIR = NET_DIR / "section34"
TAB_DIR = DATA_DIR / "tables"
REF_DIR = BASE_DIR / "reference"

REF_DB = {
    "li2024": {
        "bib": "李邱荔. 粤港澳大湾区科普资源的共建共享实践探索[J]. 科技与金融, 2024(11): 97-100, 105.",
        "pdf": "core/01_李邱荔_粤港澳大湾区科普资源的共建共享实践探索_科技与金融_2024.pdf",
        "evid_key": "ev_li2024",
    },
    "qiu2024": {
        "bib": "邱银忠, 张娜, 卢昱, 等. “政产学研用”五位一体的科技馆大科普协同创新实践[J]. 广东科技, 2024, 33(4): 90-93.",
        "pdf": "core/02_邱银忠等_政产学研用五位一体科技馆大科普协同创新实践_广东科技_2024.pdf",
        "evid_key": "ev_qiu2024",
    },
    "lu2022": {
        "bib": "卢金贵, 邱银忠, 胡华, 等. 高质量展览创新助力现代科技馆体系建设——以广东科学中心展览研发创新实践为例[J]. 自然科学博物馆研究, 2022(1): 39-43.",
        "pdf": "core/03_卢金贵等_高质量展览创新助力现代科技馆体系建设_自然科学博物馆研究_2022.pdf",
        "evid_key": "ev_lu2022",
    },
    "zhangn2023": {
        "bib": "张娜, 邱银忠, 宋晓阳, 等. 大科普生态系统构建模式与机制：广东科学中心创新实践视角[J]. 科技管理研究, 2023, 43(14): 234-240.",
        "pdf": "core/07_张娜等_大科普生态系统构建模式与机制_科技管理研究_2023.pdf",
        "evid_key": "ev_zhangn2023",
    },
    "deng2016": {
        "bib": "邓理峰, 涂胜彬. 青年学生的核电认知、态度及核电科普偏好——基于广州大学城的调查[J]. 科普研究, 2016, 11(1): 69-74, 81, 99-100.",
        "pdf": "core/08_邓理峰_涂胜彬_青年学生的核电认知态度及核电科普偏好_科普研究_2016.pdf",
        "evid_key": "ev_deng2016",
    },
    "aka2025": {
        "bib": "AKA K G. Actor-network theory-based applications in sustainability: a systematic literature review[J]. Cleaner Production Letters, 2025, 8: 100084.",
        "pdf": "core/10_AKA_Actor_network_theory_sustainability_systematic_review_CPL_2025.pdf",
        "evid_key": "ev_aka2025",
    },
    "callon1986": {
        "bib": "CALLON M. The sociology of an actor-network: the case of the electric vehicle[M]//CALLON M, LAW J, RIP A. Mapping the Dynamics of Science and Technology. London: Macmillan Press, 1986: 19-34.",
        "pdf": "core/14_CALLON_Sociology_of_an_actor_network_electric_vehicle_1986.pdf",
        "evid_key": "ev_callon1986_ev",
    },
    "neal2022": {
        "bib": "NEAL Z P. backbone: an R package to extract network backbones[J]. PLOS ONE, 2022, 17(5): e0269137.",
        "pdf": "core/17_NEAL_backbone_R_package_extract_network_backbones_PLOS_ONE_2022.pdf",
        "evid_key": "ev_neal2022",
    },
    "strona2014": {
        "bib": "STRONA G, NAPPO D, BOCCACCI F, et al. A fast and unbiased procedure to randomize ecological binary matrices with fixed row and column totals[J]. Nature Communications, 2014, 5: 4114.",
        "pdf": "core/16_STRONA_Fast_unbiased_procedure_randomize_binary_matrices_Nature_Communications_2014.pdf",
        "evid_key": "ev_strona2014",
    },
    "latour1990": {
        "bib": "LATOUR B. Technology is society made durable[J]. The Sociological Review, 1990, 38(S1): 103-131.",
        "pdf": "core/15_LATOUR_Technology_is_society_made_durable_Sociological_Review_1990.pdf",
        "evid_key": "ev_latour1990",
    },
}


def load_csv(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def build_all_tables():
    proj_raw = load_csv(CODED_DIR / "01_gba_46_projects_coding.csv")
    uni_raw = load_csv(TAB_DIR / "Table_university_sample.csv")

    tables = {}

    # 表 1：两类转译环节与协同特征观测维度的对应关系
    tables["T1"] = {
        "id": "表 1",
        "title": "行动者网络两类转译环节与协同网络观测维度的对应关系",
        "headers": ["分析维度", "核心行动者侧", "关键环节与机制", "项目及网络观测内容"],
        "widths": [0.16, 0.16, 0.22, 0.46],
        "aligns": ["c", "c", "l", "l"],
        "rows": [
            ["关系转译", "人类行动者", "问题呈现与协议对接", "传播目标提出、共建备忘录与前期接洽记录"],
            ["关系转译", "人类行动者", "利益赋予与资源配置", "基金资助、场馆开放、企业支持与差异化分工"],
            ["关系转译", "人类行动者", "成员征召与伙伴延续", "联合主办、协办、跨地区共办及跨年度重复参与"],
            ["知识转译", "非人行动者", "技术设施与载体中介", "科考船、大科学装置、标本馆、机器人与实验设备"],
            ["知识转译", "非人行动者", "情境呈现与规程固化", "操作体验、野外考察、数字交互及标准化课程赛事"],
            ["协同特征", "人类与非人整合", "异质加权网络与移除对比", "最大连通子图、持续年数边权、平均通达水平与模块度"],
        ],
        "note": "注：关系转译与知识转译分别从人类行动者与非人行动者两条路径展开独立分析，协同特征则将两类行动者整合为同一加权异质网络进行结构与移除对比测度。",
    }

    # 表 2：11 所粤港澳高校样本构成（区分理工科特色与综合性高校）
    t2_rows = []
    for r in uni_raw:
        t2_rows.append([
            r["region"], r["uni_type"].replace("高校", ""), r["university"],
            r["n_projects"], r["H_n"], r["C_n"], r["X_n"], r["R_n"],
            r["total_duration_weight"], r["n_ext_partners"], r["n_nh_types"],
        ])
    t2_rows.append([
        "合计", "6理工+5综合", "11所粤港澳高校",
        str(len(proj_raw)),
        str(sum(int(r["H"]) for r in proj_raw)),
        str(sum(int(r["C"]) for r in proj_raw)),
        str(sum(int(r["X"]) for r in proj_raw)),
        str(sum(int(r["R"]) for r in proj_raw)),
        str(sum(int(r["duration_years"]) for r in proj_raw)),
        "48去重", "10全类",
    ])
    tables["T2"] = {
        "id": "表 2",
        "title": "粤港澳大湾区11所样本高校科技传播项目分布与基础编码概况",
        "headers": ["地区", "类型", "高校名称", "项目", "互动H", "合作C", "共办X", "跨年R", "年数权", "外部伙伴", "载体类"],
        "widths": [0.07, 0.11, 0.17, 0.06, 0.07, 0.07, 0.07, 0.07, 0.08, 0.12, 0.11],
        "aligns": ["c", "c", "l", "c", "c", "c", "c", "c", "c", "c", "c"],
        "rows": t2_rows,
        "note": "注：样本涵盖6所理工科特色高校22项与5所综合性高校24项，共46项项目；年数权为该校所有项目持续实施年数之和；外部伙伴列合计为全样本去重后独立外部机构节点数。",
    }

    # 表 3：编码变量与人—物异质加权网络测度指标
    tables["T3"] = {
        "id": "表 3",
        "title": "项目属性编码变量与人—物异质加权协同网络测度指标说明",
        "headers": ["指标类别", "指标名称", "操作性定义与计算方法"],
        "widths": [0.18, 0.24, 0.58],
        "aligns": ["c", "l", "l"],
        "rows": [
            ["项目编码", "T 技术载体与 H 互动体验", "T 为官方资料明示具名技术设施或展教载体；H 为存在实操、体验、考察或现场问答"],
            ["项目编码", "C 校外合作与 X 跨地区共办", "C 为校外正式主办、协办、资助或技术支持；X 为粤港澳不同地区机构正式共同组织"],
            ["项目编码", "R 跨年延续与 V 跨境来访", "R 为同一具名项目至少两个年度或学年实施；V 为明确记录粤港澳跨地区受众来访参与"],
            ["边权赋值", "项目持续年数权重 w", "单年度项目赋权 1，跨 2 至 5 年持续实施项目按实际观测年数依次赋权 2 至 5，同设未加权对照"],
            ["移除对比", "最大连通子图占比与分支数", "分别测算完整网络、去除非人纯人类网络与去除人类纯非人网络的最大连通节点占比与连通分支数"],
            ["网络结构", "平均通达水平与模块度 Q", "以边权倒数为路径距离计算任意两节点间最短距离倒数的均值；通过多次迭代最大化模块度划分分组"],
            ["节点位置", "最短路径经过次数与联系分散度", "基于边权倒数统计全网最短路径经过各节点的频次，并比较节点对外联系的集中约束程度以识别关键联结节点"],
        ],
        "note": "注：每项项目原始网页文本与结构化编码表、非人载体映射表均同步留存至配套数据目录，并经 Python 与 R 双平台独立复核一致。",
    }

    # 表 4：整合网络、剥离消融、定向移除与子网对比（数值由 build/r/03_translation_synergy_analysis.R 计算）
    n_single = sum(int(r["duration_years"]) == 1 for r in proj_raw)
    lab = {
        "去除非人行动者": "去除非人行动者，即人类网络",
        "去除人类行动者": "去除人类行动者，即非人网络",
        "完整网络移除N10、N08、N02": "完整网络移除N02、N08、N10",
        "人网移除6家金融与公益机构": "人类网络移除6家金融与公益机构",
        "人网移除19家场馆与社团": "人类网络移除19家场馆与社团",
        "人网切断高校间直接共办": "人类网络切断高校间共办联系",
        "人网移除P23一个项目": "人类网络移除P23一个项目",
        "单年项目人网": f"仅含{n_single}个单年项目的人类网络",
        "多年项目人网": f"仅含{len(proj_raw) - n_single}个跨年项目的人类网络",
    }
    t4_rows = []
    for r in load_csv(S34_DIR / "network_scenarios.csv"):
        t4_rows.append([
            lab.get(r["scenario"], r["scenario"]), f"{r['n']} / {r['m']}", r["W"], f"{float(r['lcc_pct']):.1f}", r["comp"],
            f"{float(r['effw']):.3f}", f"{float(r['Q']):.3f}",
        ])
    tables["T4"] = {
        "id": "表 4",
        "title": "人—物协同网络在移除与子样本情景下的结构指标",
        "headers": ["网络情景", "节点/连边", "总边权", "最大连通子图/%", "分支数", "平均通达水平", "模块度Q"],
        "widths": [0.32, 0.13, 0.10, 0.14, 0.08, 0.13, 0.10],
        "aligns": ["l", "c", "c", "c", "c", "c", "c"],
        "rows": t4_rows,
        "note": "注：边权为共同参与项目的持续年数之和，平均通达水平为以边权倒数为距离计算的节点间最短距离倒数均值，模块度取200次迭代划分的最大值；人类网络移除P23时保留全部59个节点。",
    }

    # 附表 A1：46 项公开科技传播项目编码与资料索引（P01–P46）
    a1_rows = []
    for r in proj_raw:
        ut_short = "理工" if "理工" in r["uni_type"] else "综合"
        a1_rows.append([
            r["id"],
            r["university"],
            f"{r['region']}·{ut_short}",
            f"{r['years']}，权{r['duration_years']}",
            r["title"],
            r["confirmed_tags"],
            r["nonhuman_codes"].replace(";", "、"),
        ])
    tables["A1"] = {
        "id": "附表 A1",
        "title": "粤港澳大湾区11所高校46项公开科技传播项目编码信息索引",
        "headers": ["编号", "高校", "地区与类型", "观测年份与权", "科普项目名称", "可确认特征", "非人载体"],
        "widths": [0.06, 0.13, 0.11, 0.13, 0.25, 0.18, 0.14],
        "aligns": ["c", "l", "c", "c", "l", "l", "c"],
        "rows": a1_rows,
        "note": "注：P01至P20延续原始底稿6所理工科特色高校编号，P21至P22为南方科技大学补强项目，P23至P46为新增中山大学、深圳大学、香港大学、香港中文大学与澳门大学5所综合性高校项目；P01、P03、P14、P43与P46的年份按2026年12月官网回查结果校正；全部46份官网原文文本档案、链接与文本分析明细均归档于项目配套数据目录。",
    }

    return tables
