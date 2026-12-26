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
    "ye2020": {
        "bib": "叶玉瑶,王景诗,吴康敏,等.粤港澳大湾区建设国际科技创新中心的战略思考[J].热带地理,2020,40(01):27-39.",
        "pdf": "core/21_叶玉瑶等_粤港澳大湾区建设国际科技创新中心的战略思考_热带地理_2020.pdf",
        "evid_key": "ev_ye2020",
    },
    "li2024": {
        "bib": "李邱荔.粤港澳大湾区科普资源的共建共享实践探索[J].科技与金融,2024,(11):97-100+105.",
        "pdf": "core/01_李邱荔_粤港澳大湾区科普资源的共建共享实践探索_科技与金融_2024.pdf",
        "evid_key": "ev_li2024",
    },
    "zheng2021": {
        "bib": "郑念,王唯滢.建设高质量科普体系服务构建新发展格局——中国科协九大以来我国科普事业发展成就巡礼[J].科技导报,2021,39(10):25-33.",
        "pdf": "core/19_郑念_王唯滢_建设高质量科普体系服务构建新发展格局_科技导报_2021.pdf",
        "evid_key": "ev_zheng2021",
    },
    "xie2023": {
        "bib": "谢起慧,李苏蕊,韩宇珊,等.如何提升高校教师的科普意愿：环境、资源、成本与满足感[J].科普研究,2023,18(01):60-69.",
        "pdf": "core/18_谢起慧等_如何提升高校教师的科普意愿_科普研究_2023.pdf",
        "evid_key": "ev_xie2023",
    },
    "qiu2024": {
        "bib": "邱银忠,张娜,卢昱,等.“政产学研用”五位一体的科技馆大科普协同创新实践[J].广东科技,2024,33(04):90-93.",
        "pdf": "core/02_邱银忠等_政产学研用五位一体科技馆大科普协同创新实践_广东科技_2024.pdf",
        "evid_key": "ev_qiu2024",
    },
    "lu2022": {
        "bib": "卢金贵,邱银忠,胡华,等.高质量展览创新助力现代科技馆体系建设——以广东科学中心展览研发创新实践为例[J].自然科学博物馆研究,2022,7(01):39-43+111.",
        "pdf": "core/03_卢金贵等_高质量展览创新助力现代科技馆体系建设_自然科学博物馆研究_2022.pdf",
        "evid_key": "ev_lu2022",
    },
    "zhangn2023": {
        "bib": "张娜,邱银忠,宋晓阳,等.大科普生态系统构建模式与机制：广东科学中心创新实践视角[J].科技管理研究,2023,43(14):234-240.",
        "pdf": "core/07_张娜等_大科普生态系统构建模式与机制_科技管理研究_2023.pdf",
        "evid_key": "ev_zhangn2023",
    },
    "deng2016": {
        "bib": "邓理峰,涂胜彬.青年学生的核电认知、态度及核电科普偏好——基于广州大学城的调查[J].科普研究,2016,11(01):69-74+81+99-100.",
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
    "law1992": {
        "bib": "LAW J. Notes on the theory of the actor-network: ordering, strategy, and heterogeneity[J]. Systems Practice, 1992, 5(4): 379-393.",
        "pdf": "core/20_LAW_Notes_on_the_theory_of_the_actor_network_Systems_Practice_1992.pdf",
        "evid_key": "ev_law1992",
    },
}


def load_csv(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def build_all_tables():
    proj_raw = load_csv(CODED_DIR / "01_gba_46_projects_coding.csv")
    uni_raw = load_csv(TAB_DIR / "Table_university_sample.csv")

    tables = {}

    # 表 1：沿用原稿表 1 双重转译框架（仅保留关系转译与知识转译五项转译环节，网络测度指标归入表 3）
    tables["T1"] = {
        "id": "表 1",
        "title": "行动者网络转译环节与经验指标的对应关系",
        "headers": ["分析维度", "分析环节", "项目观察内容"],
        "widths": [0.18, 0.24, 0.58],
        "aligns": ["c", "c", "l"],
        "rows": [
            ["关系转译", "问题呈现", "项目目标、合作倡议、前期接洽"],
            ["关系转译", "利益赋予", "资源支持、利益联结与角色安排"],
            ["关系转译", "成员征召与动员", "主办、协办、跨地区共办与跨年度延续"],
            ["知识转译", "技术中介", "科研设施、工程设备、标本馆与课程载体"],
            ["知识转译", "情境呈现与组合", "设备演示、实践操作、互动体验与载体共现"],
        ],
        "note": "",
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
        "合计", "", "",
        str(len(proj_raw)),
        str(sum(int(r["H"]) for r in proj_raw)),
        str(sum(int(r["C"]) for r in proj_raw)),
        str(sum(int(r["X"]) for r in proj_raw)),
        str(sum(int(r["R"]) for r in proj_raw)),
        str(sum(int(r["duration_years"]) for r in proj_raw)),
        "48", "10",
    ])
    tables["T2"] = {
        "id": "表 2",
        "title": "粤港澳大湾区11所样本高校科技传播项目分布与基础编码概况",
        "headers": ["地区", "类型", "高校名称", "项目", "互动H", "合作C", "共办X", "跨年R", "各校项目持续实施年数之和", "外部伙伴", "载体类"],
        "widths": [0.06, 0.07, 0.17, 0.06, 0.07, 0.07, 0.07, 0.07, 0.18, 0.10, 0.08],
        "aligns": ["c", "c", "l", "c", "c", "c", "c", "c", "c", "c", "c"],
        "rows": t2_rows,
        "note": "",
    }

    # 表 3：沿用原件编码变量名称与操作性定义，衔接网络测度指标
    tables["T3"] = {
        "id": "表 3",
        "title": "高校科技传播项目编码与网络测度指标",
        "headers": ["指标类别", "指标名称", "操作性定义与计算方法"],
        "widths": [0.14, 0.32, 0.54],
        "aligns": ["c", "l", "l"],
        "rows": [
            ["项目编码", "T 技术中介与 H 互动体验", "T 为官方资料明示工程产品、科研设施、实验平台或技术展品；H 为存在动手操作、实践体验或现场问答"],
            ["项目编码", "C 合作/支持与 X 跨地区共办", "C 为校外正式组织、执行、技术支持或具名资助；X 为粤港澳不同地区组织共同主办或协办"],
            ["项目编码", "R 项目跨年实施与 V 跨境来访", "R 为同一具名项目至少两个年份或学年有实施报道；V 为官方资料明确记录不同地区受众来访情况"],
            ["边权赋值", "项目持续年数权重 w", "单年度项目赋权 1，跨 2 至 5 年持续实施项目按实际观测年数依次赋权 2 至 5，同设未加权对照"],
            ["移除对比", "最大连通子图占比与分支数", "分别测算完整网络、去除非人纯人类网络与去除人类纯非人网络的最大连通节点占比与连通分支数"],
            ["网络结构", "平均通达水平与模块度 Q", "以边权倒数为路径距离计算任意两节点间最短距离倒数的均值；通过多次迭代最大化模块度划分分组"],
            ["节点位置", "最短路径经过次数与联系分散度", "基于边权倒数统计全网最短路径经过各节点的频次，并比较节点对外联系的集中约束程度以识别关键联结节点"],
        ],
        "note": "",
    }

    # 表 4：各类合作方参与情况与项目跨年开展检验（由原图 1b 转为三线表）
    role_rows_raw = [
        r for r in load_csv(S34_DIR / "role_continuity.csv")
        if r["role"] not in ("合作高校", "金融与公益资助机构", "任一校外伙伴")
    ]
    role_rows_raw.sort(key=lambda r: float(r["diff"]), reverse=True)
    t_role_rows = []
    for r in role_rows_raw:
        nm = "经费资助" if r["role"] == "经费资助关系" else r["role"]
        diff_pp = 100.0 * float(r["diff"])
        sign = "+" if diff_pp > 0 else ""
        p_val = float(r["strat"])
        p_str = "<0.001" if p_val < 0.001 else f"{p_val:.3f}"
        t_role_rows.append([
            nm, r["n1"], f"{100.0 * float(r['p1']):.1f}", f"{100.0 * float(r['p0']):.1f}",
            f"{sign}{diff_pp:.1f}", p_str,
        ])
    tables["T_ROLE"] = {
        "id": "表 4",
        "title": "各类合作方参与情况与项目跨年开展检验",
        "headers": ["合作方类别", "项目数/项", "有该类跨年/%", "无该类跨年/%", "占比差/百分点", "分组检验p值"],
        "widths": [0.255, 0.115, 0.165, 0.165, 0.165, 0.135],
        "aligns": ["l", "c", "c", "c", "c", "c"],
        "rows": t_role_rows,
        "note": "注：同一项目可计入多类合作方，仅涉及1项的样本外合作高校未列入；占比差为有该类与无该类合作方项目跨年开展占比之差，p值来自同地区同高校类型精确分组检验，未作多重比较校正。",
    }

    # 表 5：单一项目移除对人类行动者网络连通的影响（由原图 1c 转为三线表）
    res_s34 = json.loads((S34_DIR / "results_section34.json").read_text(encoding="utf-8"))
    ks_raw = load_csv(S34_DIR / "project_keystone.csv")
    ks_short = {
        "P23": "科考船港澳研学",
        "P35": "大湾区行星科学外展",
        "P36": "全港校际地质探索赛",
        "P42": "澳门科技实践基地",
        "P05": "水下清淤机器人科普",
        "P13": "机器人探索杯",
        "P15": "机械花STEAM项目",
        "P39": "赛马会“智”为未来计划",
    }
    t_ks_rows = [[
        "全部项目保留", "全部11校",
        f"{float(res_s34['human']['lcc_pct']):.1f}", "0.0",
        str(res_s34["human"]["comp"]), f"{float(res_s34['human']['effw']):.3f}",
    ]]
    for r in ks_raw[:8]:
        pid = r["id"]
        t_ks_rows.append([
            f"移除{pid} {ks_short.get(pid, r['title'])}", r["university"],
            f"{float(r['lcc_pct']):.1f}", f"{float(r['drop']):.1f}",
            str(r["comp"]), f"{float(r['effw']):.3f}",
        ])
    rest_min = min(float(r["lcc_pct"]) for r in ks_raw[8:])
    rest_max = max(float(r["lcc_pct"]) for r in ks_raw[8:])
    tables["T_KEYSTONE"] = {
        "id": "表 5",
        "title": "单一项目移除对人类行动者网络连通的影响",
        "headers": ["情景与移除项目", "牵头高校", "最大连通子图/%", "占比降幅/百分点", "分支数", "平均通达水平"],
        "widths": [0.312, 0.136, 0.168, 0.164, 0.085, 0.135],
        "aligns": ["l", "l", "c", "c", "c", "c"],
        "rows": t_ks_rows,
        "midrules_after": [0],
        "bold_rows": [0, 1],
        "note": f"注：基于59个人类行动者加权网络逐一移除单个项目测算，表内列出最大连通子图占比降幅最大的8项，其余38项移除后最大连通子图占比在{rest_min:.1f}%至{rest_max:.1f}%之间，其中{res_s34['loo_zero']}项退出不改变连通占比。",
    }

    # 表 6：非人载体的高校分布与两两同项共现矩阵（由原图 2a 与图 2b 合并转为三线表）
    cf_map = {r["code"]: r for r in load_csv(S34_DIR / "carrier_profile.csv")}
    cp_map = {}
    for r in load_csv(S34_DIR / "carrier_pairs.csv"):
        cp_map[(r["a"], r["b"])] = (int(r["obs"]), float(r["z"]))
        cp_map[(r["b"], r["a"])] = (int(r["obs"]), float(r["z"]))
    ord_codes = ["N01", "N03", "N04", "N05", "N06", "N07", "N09", "N02", "N08", "N10"]
    col_codes = ord_codes[:-1]
    t_cmat_rows = []
    for ri, rc in enumerate(ord_codes):
        info = cf_map[rc]
        row = [f"{rc} {info['name']}", str(info["n"]), f"{info['li']}/{info['zh']}"]
        for ci, cc in enumerate(col_codes):
            if ci == ri:
                row.append("—")
            elif ci < ri:
                obs_v, z_v = cp_map[(rc, cc)]
                if z_v >= 2.0:
                    row.append(f"{obs_v}*")
                elif z_v <= -2.0:
                    row.append(f"{obs_v}†")
                else:
                    row.append(str(obs_v))
            else:
                row.append("")
        t_cmat_rows.append(row)
    tables["T_CARRIER_MAT"] = {
        "id": "表 6",
        "title": "非人载体的高校分布与两两同项共现矩阵",
        "headers": ["载体编号与名称", "合计", "理/综"] + col_codes,
        "widths": [0.365, 0.055, 0.075] + [0.056] * 9,
        "aligns": ["l", "c", "c"] + ["c"] * 9,
        "rows": t_cmat_rows,
        "midrules_after": [2, 6],
        "note": "注：前3行N01、N03、N04为器材类，中4行N05、N06、N07、N09为设施类，末3行N02、N08、N10为通用类；合计为使用该载体的项目数，理/综依次为理工科特色高校与综合性高校项目数；下三角数字为两类载体在同一项目中的共现次数，*表示高于1万个固定行列总数随机矩阵均值超过2个标准差，†表示低于随机均值超过2个标准差。",
    }

    # 表 7：器材类与设施类载体组合的实际分布与随机矩阵对照（由原图 2c 转为三线表）
    t_cfam_rows = []
    for r in load_csv(S34_DIR / "family_counts.csv"):
        p_val = float(r["p"])
        p_str = "<0.001" if p_val < 0.001 else f"{p_val:.3f}"
        t_cfam_rows.append([
            r["group"], str(r["obs"]), f"{float(r['mean']):.1f}",
            f"{r['lo']}—{r['hi']}", p_str,
        ])
    tables["T_CARRIER_FAM"] = {
        "id": "表 7",
        "title": "器材类与设施类载体组合的实际分布与随机矩阵对照",
        "headers": ["载体组合类别", "实际项目数/项", "随机期望/项", "随机95%区间/项", "双侧检验p值"],
        "widths": [0.24, 0.19, 0.19, 0.21, 0.17],
        "aligns": ["l", "c", "c", "c", "c"],
        "rows": t_cfam_rows,
        "bold_rows": [2],
        "note": "注：不计通用类载体N02、N08、N10；随机期望与95%区间由固定行列总数的Curveball算法生成1万个随机矩阵计算得到。",
    }

    # 表 9：整合网络、剥离消融、定向移除与子网对比（数值由 build/r/03_translation_synergy_analysis.R 计算）
    n_single = sum(int(r["duration_years"]) == 1 for r in proj_raw)
    lab = {
        "完整人—物网络": "完整协同网络",
        "去除非人行动者": "去除非人行动者",
        "去除人类行动者": "去除人类行动者",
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
            lab.get(r["scenario"], r["scenario"]), f"{r['n']}/{r['m']}", r["W"], f"{float(r['lcc_pct']):.1f}", r["comp"],
            f"{float(r['effw']):.3f}", f"{float(r['Q']):.3f}",
        ])
    tables["T4"] = {
        "id": "表 9",
        "title": "高校科技传播协同网络在不同情景下的结构指标",
        "headers": ["网络情景", "节点/连边", "总边权", "最大连通子图/%", "分支数", "平均通达水平", "模块度Q"],
        "widths": [0.335, 0.110, 0.080, 0.165, 0.075, 0.140, 0.095],
        "aligns": ["l", "c", "c", "c", "c", "c", "c"],
        "rows": t4_rows,
        "note": "注：边权为共同参与项目的持续年数之和，平均通达水平为以边权倒数为距离计算的节点间最短距离倒数均值，模块度取200次迭代划分的最大值；人类网络移除P23时保留全部59个节点。",
    }

    # 表 10：经费资助、专用设施与项目跨年开展的分层及稳健性检验（由原图 4a、4b、4c 合并转为三线表）
    ag_raw = {r["group"]: r for r in load_csv(S34_DIR / "anchor_groups.csv")}
    ar_raw = load_csv(S34_DIR / "anchor_region.csv")
    se_raw = load_csv(S34_DIR / "anchor_sensitivity.csv")
    t_anc_rows = [
        ["经费与设施皆无", "—", "—", f"{ag_raw['两者皆无']['multi']}/{ag_raw['两者皆无']['n']}",
         f"{float(ag_raw['两者皆无']['pct']):.1f}", f"{float(ag_raw['两者皆无']['lo']):.1f}%—{float(ag_raw['两者皆无']['hi']):.1f}%"],
        ["仅有经费资助", f"{ag_raw['仅经费']['multi']}/{ag_raw['仅经费']['n']}",
         f"{float(ag_raw['仅经费']['pct']):.1f}", "—", "—",
         f"{float(ag_raw['仅经费']['lo']):.1f}%—{float(ag_raw['仅经费']['hi']):.1f}%"],
        ["仅有专用设施", f"{ag_raw['仅设施']['multi']}/{ag_raw['仅设施']['n']}",
         f"{float(ag_raw['仅设施']['pct']):.1f}", "—", "—",
         f"{float(ag_raw['仅设施']['lo']):.1f}%—{float(ag_raw['仅设施']['hi']):.1f}%"],
        ["经费与设施兼有", f"{ag_raw['两者兼有']['multi']}/{ag_raw['两者兼有']['n']}",
         f"{float(ag_raw['两者兼有']['pct']):.1f}", "—", "—",
         f"{float(ag_raw['两者兼有']['lo']):.1f}%—{float(ag_raw['两者兼有']['hi']):.1f}%"],
    ]
    for reg in ("广东", "香港", "澳门"):
        r1 = next(r for r in ar_raw if r["region"] == reg and int(r["anchor"]) == 1)
        r0 = next(r for r in ar_raw if r["region"] == reg and int(r["anchor"]) == 0)
        n1, m1, n0, m0, nr = int(r1["n"]), int(r1["multi"]), int(r0["n"]), int(r0["multi"]), int(r1["n_region"])
        p1_s = f"{100.0 * m1 / n1:.1f}" if n1 > 0 else "—"
        p0_s = f"{100.0 * m0 / n0:.1f}" if n0 > 0 else "—"
        t_anc_rows.append([
            f"{reg}样本，共{nr}项", f"{m1}/{n1}", p1_s, f"{m0}/{n0}", p0_s, f"有依托占{100.0 * n1 / nr:.1f}%",
        ])
    se_labels = {
        "仅看经费资助": "仅看经费资助",
        "仅看专用设施": "仅看专用设施",
        "设施范围 N05、N06、N07、N09": "经费或设施合并",
        "设施范围 N05、N06": "设施仅取N05、N06",
        "设施范围 N05、N06、N07": "设施仅取N05至N07",
        "设施范围 N05、N06、N07、N09与N08": "设施另计N08",
        "校正前编码": "年份校正前编码",
    }
    for r in se_raw:
        k1, n1, k0, n0 = int(r["k1"]), int(r["n1"]), int(r["k0"]), int(r["n0"])
        pv_s = "p<0.001" if float(r["strat"]) < 0.001 else f"p={float(r['strat']):.3f}"
        t_anc_rows.append([
            se_labels.get(r["check"], r["check"]),
            f"{k1}/{n1}", f"{100.0 * k1 / n1:.1f}",
            f"{k0}/{n0}", f"{100.0 * k0 / n0:.1f}", pv_s,
        ])
    tables["T_ANCHOR"] = {
        "id": "表 10",
        "title": "经费资助、专用设施与项目跨年开展的分层及稳健性检验",
        "headers": ["分组或检验条件", "有依托跨年/总数", "有依托占比/%", "对照组跨年/总数", "对照组占比/%", "区间或分组p值"],
        "widths": [0.195, 0.168, 0.150, 0.168, 0.150, 0.169],
        "aligns": ["l", "c", "c", "c", "c", "c"],
        "rows": t_anc_rows,
        "midrules_after": [3, 6],
        "bold_rows": [9],
        "note": "注：有依托指具备经费资助或专用设施任一条件；前4行为四类条件组合及比例95%置信区间，中3行为粤港澳各地区构成，末7行为单项、合并及更换设施界定或校正前编码的同地区同高校类型精确分组检验结果。",
    }

    # 表 8：沿用原稿表 7 典型高校科技传播项目的双重转译过程（新增 P23 跨地区共办案例）
    tables["T_CASE"] = {
        "id": "表 8",
        "title": "典型高校科技传播项目的双重转译过程",
        "headers": ["分析维度", "澳门科普卫星 P18", "粤港科创工作坊 P03", "机械花STEAM P15", "科考船研学 P23"],
        "widths": [0.132, 0.217, 0.217, 0.217, 0.217],
        "aligns": ["c", "l", "l", "l", "l"],
        "rows": [
            ["共同传播任务", "航天科学教育", "工程技术与创新教育", "机械设计与STEAM教育", "海洋科考与港澳交流"],
            ["人类行动者", "高校、教育组织、航天技术企业", "高校、香港中学、技术企业", "高校、教育组织、资助机构", "三地高校、教育部部门、实验室"],
            ["非人行动者", "科普卫星、卫星地面站、监测台", "无人机、VR设备、激光加工设备", "3D打印部件、机电装置、机械花", "科考船、海洋观测设备、展厅"],
            ["关系转译", "合作协议签订、组织联结与技术参与", "前期接洽、教育需求对接与技术参与", "课程供给、教育组织参与与资金资助", "跨地区共办、专项资助与多校协同"],
            ["知识转译", "航天知识讲解、设备组装与科学实践", "技术讲解、设备体验与操作实践", "机械结构组装、编程与创意设计", "科考现场演示、实验操作与专题讲解"],
            ["组织动员形式", "概念竞赛、航天科普活动", "工程技术与科创工作坊", "STEAM课程与作品展示", "跨地区师生科考研学营"],
            ["组织联结路径", "合作协议驱动", "教育需求对接", "外部资源支持", "跨地区多校共办与资助驱动"],
        ],
        "note": "",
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
        "title": "46项科技传播项目编码索引",
        "headers": ["编号", "高校", "地区与类型", "观测年份与权", "科普项目名称", "可确认特征", "非人载体"],
        "widths": [0.06, 0.13, 0.11, 0.13, 0.25, 0.18, 0.14],
        "aligns": ["c", "l", "c", "c", "l", "l", "c"],
        "rows": a1_rows,
        "note": "",
    }

    return tables
