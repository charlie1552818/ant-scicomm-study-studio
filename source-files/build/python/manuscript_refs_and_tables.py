import csv
import json
import pathlib

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent.parent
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
    "jiang2025": {
        "bib": "江一帆,武前波,黄琴诗.行动者网络视角下乡村片区化发展及其空间生产机制——以杭州市小古城村为例[J].热带地理,2025,45(09):1591-1604.",
        "pdf": "core/22_江一帆等_行动者网络视角下乡村片区化发展及其空间生产机制_热带地理_2025.pdf",
        "evid_key": "ev_jiang2025",
    },
    "neal2022": {
        "bib": "NEAL Z P. backbone: an R package to extract network backbones[J]. PLOS ONE, 2022, 17(5): e0269137.",
        "pdf": "core/17_NEAL_backbone_R_package_extract_network_backbones_PLOS_ONE_2022.pdf",
        "evid_key": "ev_neal2022_density",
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
    "newman2003": {
        "bib": "NEWMAN M E J. The structure and function of complex networks[J]. SIAM Review, 2003, 45(2): 167-256.",
        "pdf": "core/23_NEWMAN_Structure_and_function_of_complex_networks_SIAM_Review_2003.pdf",
        "evid_key": "ev_newman2003",
    },
    "barrat2004": {
        "bib": "BARRAT A, BARTHÉLEMY M, PASTOR-SATORRAS R, et al. The architecture of complex weighted networks[J]. Proceedings of the National Academy of Sciences, 2004, 101(11): 3747-3752.",
        "pdf": "core/24_BARRAT_Architecture_of_complex_weighted_networks_PNAS_2004.pdf",
        "evid_key": "ev_barrat2004",
    },
    "latora2001": {
        "bib": "LATORA V, MARCHIORI M. Efficient behavior of small-world networks[J]. Physical Review Letters, 2001, 87(19): 198701.",
        "pdf": "core/25_LATORA_Efficient_behavior_of_small_world_networks_PRL_2001.pdf",
        "evid_key": "ev_latora2001",
    },
    "blondel2008": {
        "bib": "BLONDEL V D, GUILLAUME J L, LAMBIOTTE R, et al. Fast unfolding of communities in large networks[J]. Journal of Statistical Mechanics: Theory and Experiment, 2008, 2008(10): P10008.",
        "pdf": "core/26_BLONDEL_Fast_unfolding_of_communities_in_large_networks_JSTAT_2008.pdf",
        "evid_key": "ev_blondel2008",
    },
    "lancichinetti2012": {
        "bib": "LANCICHINETTI A, FORTUNATO S. Consensus clustering in complex networks[J]. Scientific Reports, 2012, 2: 336.",
        "pdf": "core/27_LANCICHINETTI_Consensus_clustering_in_complex_networks_SciRep_2012.pdf",
        "evid_key": "ev_lancichinetti2012",
    },
}

def load_csv(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def build_all_tables():
    proj_raw = load_csv(CODED_DIR / "01_gba_46_projects_coding.csv")
    uni_raw = load_csv(TAB_DIR / "Table_university_sample.csv")

    tables = {}

    tables["T1"] = {
        "id": "表 1",
        "title": "行动者网络转译环节、观察内容与网络测度对应关系",
        "headers": ["分析维度", "分析环节", "项目观察内容", "网络测度与统计检验"],
        "widths": [0.13, 0.21, 0.32, 0.34],
        "aligns": ["c", "c", "l", "l"],
        "rows": [
            ["关系转译", "问题呈现与利益赋予", "项目目标、合作倡议、资金与技术支持、角色安排", "6类校外角色分工、外部节点度与精确分组检验"],
            ["关系转译", "成员征召与跨区联结", "联合主办、协办、跨地区共办与伙伴共享", "人类行动者网络连通分支、节点强度、加权中介中心性与逐项移除"],
            ["知识转译", "技术中介与情境呈现", "科研设施、工程设备、展厅课程与实操互动", "10类非人节点分布、网络密度与高校载体相近度矩阵重排"],
            ["知识转译", "载体组合与跨校连通", "器材类、设施类与通用类载体的同项搭配", "两两同项搭配矩阵、Curveball万次零模型与高校拆分连通检验"],
            ["网络维系", "持续动员与稳定依托", "跨年度项目实施、伙伴重复参与与依托条件", "持续年数加权全局效率、Louvain模块度Q与经费设施分层检验"],
        ],
        "note": "",
    }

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
        "title": "粤港澳大湾区11所高校科技传播项目",
        "headers": ["地区", "类型", "高校名称", "项目总数", "含互动项目数H", "校外合作项目数C", "跨法域共办项目数X", "跨年实施项目数R", "各校项目持续实施年数之和", "外部机构数", "技术中介种数"],
        "tex_headers": [
            r"\textbf{地区}", r"\textbf{类型}", r"\textbf{高校名称}",
            r"\makecell{\textbf{项目}\\\textbf{总数}}",
            r"\makecell{\textbf{含互动}\\\textbf{项目数H}}",
            r"\makecell{\textbf{校外合作}\\\textbf{项目数C}}",
            r"\makecell{\textbf{跨法域共办}\\\textbf{项目数X}}",
            r"\makecell{\textbf{跨年实施}\\\textbf{项目数R}}",
            r"\makecell{\textbf{各校项目持续}\\\textbf{实施年数之和}}",
            r"\makecell{\textbf{外部}\\\textbf{机构数}}",
            r"\makecell{\textbf{技术中介}\\\textbf{种数}}",
        ],
        "widths": [0.048, 0.112, 0.130, 0.056, 0.084, 0.088, 0.104, 0.088, 0.134, 0.072, 0.084],
        "aligns": ["c", "c", "l", "c", "c", "c", "c", "c", "c", "c", "c"],
        "rows": t2_rows,
        "note": "注：H、C、X、R列均统计该高校牵头项目中具备对应特征的项目数，外部机构数为该高校去重后的校外合作机构家数，技术中介种数为该高校涉及的N01至N10中介类别数。",
    }

    tables["T3"] = {
        "id": "表 3",
        "title": "高校科技传播项目的核心编码指标",
        "headers": ["核心编码指标", "操作性定义", "指标解释"],
        "widths": [0.220, 0.440, 0.340],
        "aligns": ["l", "l", "l"],
        "rows": [
            ["T 技术中介", "官方资料明示工程产品、科研设施、实验平台或技术展品记1，无具名载体记0", "具名技术物在传播活动中的出现"],
            ["H 互动体验", "资料明示动手操作、实践体验、互动演示或现场问答记1，单向宣讲记0", "存在互动传播形式"],
            ["C 合作/支持", "资料明示校外正式组织、执行、技术支持或具名资助记1，并归入6类校外机构", "外部组织关系或资源支持存在"],
            ["X 跨法域正式共办", "资料明确列出粤、港、澳不同法域组织共同主办或协办记1，仅接待跨境受众记0", "正式跨法域组织联结存在"],
            ["R 项目跨年实施", "同一具名项目至少两个年份或学年有公开实施记录记1，筹备年不计入", "项目层面的组织延续"],
            ["V 跨境受众来访", "官方资料明确记录不同法域受众来访情况记1，未披露记0", "跨境受众触达"],
            ["F 经费资助关系", "合作方提供资源记录含“经费”“资助”“资金”或“基金”记1，其余支持记0", "项目获得外部资金依托"],
            ["N01—N10 非人载体", "按具名技术与科研设施映射至器材类、设施类与通用类十项代码，可多选", "非人行动者在项目中的具体配置"],
        ],
        "note": "",
    }

    tables["T_NET"] = {
        "id": "表 4",
        "title": "加权行动者网络测度指标与计算规则",
        "headers": ["网络测度指标", "操作性定义", "指标解释"],
        "widths": [0.245, 0.435, 0.320],
        "aligns": ["l", "l", "l"],
        "rows": [
            ["联系权重w", "以项目观测到的持续实施年数作为联系权重，单年记1，跨2至5年依次记2至5，并设未加权对照", "刻画行动者跨年持续协同强度"],
            ["最大连通子图与分支数", "测算完整网络、人类行动者网络与非人行动者网络的最大连通节点占比与连通分支数", "反映网络整体连通与断裂程度"],
            ["网络密度与加权全局效率", "计算实际联系数占全部可能联系数之比，并以权重倒数为边长求任意两节点之间最短路径距离倒数的均值[@latora2001]", "测度网络致密程度与全局传输效率"],
            ["社群划分与模块度Q", "采用200次Louvain迭代最大化社群内联系密集度并取最大模块度Q[@blondel2008;@lancichinetti2012]", "识别网络内部聚群分化结构"],
            ["节点强度与中介中心性", "计算与该节点相连的全部联系权重之和得节点强度，按权重倒数算归一化加权中介中心性与联系约束", "识别关键节点"],
        ],
        "note": "",
    }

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
    res_s34 = json.loads((S34_DIR / "results_section34.json").read_text(encoding="utf-8"))
    sc_map = {r["scenario"]: r for r in load_csv(S34_DIR / "network_scenarios.csv")}
    n6_p = [r for r in proj_raw if "N06" in r["nonhuman_codes"].split(";")]
    n5_p = [r for r in proj_raw if "N05" in r["nonhuman_codes"].split(";")]
    n5_multi = sum(int(r["duration_years"]) >= 2 for r in n5_p)

    tables["T_ROLE"] = {
        "id": "表 7",
        "title": "各类合作方参与情况与项目跨年开展检验",
        "headers": ["合作方类别", "项目数/项", "有该类跨年/%", "无该类跨年/%", "占比差/百分点", "分组检验p值"],
        "widths": [0.255, 0.115, 0.165, 0.165, 0.165, 0.135],
        "aligns": ["l", "c", "c", "c", "c", "c"],
        "rows": t_role_rows,
        "note": (
            "注：同一项目可计入多类合作方，仅涉及1项的样本外合作高校未列入，占比差为有该类与无该类合作方项目跨年开展占比之差，"
            "p值来自同地区同高校类型精确分组检验，未作多重比较校正。"
            "全部46项中31项含正式校外合作或资助占67.4%、5项为跨法域正式共办占10.9%，"
            "48家校外机构含社团13家、政府部门10家、科研院所8家、科普场馆6家、金融与公益6家、科技企业4家及样本外高校1所，"
            f"其中{res_s34['partner_one_prj']}家仅涉1项、{res_s34['partner_rep'][0]}家重复参与、{len(res_s34['shared_partners'])}家服务同地区两所高校。"
            f"{res_s34['npartner_n']}项合作项目的外部伙伴数与持续年数Spearman相关系数{float(res_s34['npartner_rho']):.2f}，p={float(res_s34['npartner_p']):.3f}。"
            f"经费资助项目地区分布为香港{res_s34['fund_region']['香港'][0]}/{res_s34['fund_region']['香港'][1]}、"
            f"澳门{res_s34['fund_region']['澳门'][0]}/{res_s34['fund_region']['澳门'][1]}、"
            f"广东{res_s34['fund_region']['广东'][0]}/{res_s34['fund_region']['广东'][1]}。"
        ),
    }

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
    t_ks_rows.append([
        "仅去港科大2024年P23联系", "中山大学",
        f"{float(res_s34['p23_one_year']['lcc_pct']):.1f}",
        f"{float(res_s34['human']['lcc_pct']) - float(res_s34['p23_one_year']['lcc_pct']):.1f}",
        str(res_s34["p23_one_year"]["comp"]),
        f"{float(res_s34['p23_one_year']['effw']):.3f}",
    ])
    rest_min = min(float(r["lcc_pct"]) for r in ks_raw[8:])
    rest_max = max(float(r["lcc_pct"]) for r in ks_raw[8:])
    tables["T_KEYSTONE"] = {
        "id": "表 8",
        "title": "单一项目移除对人类行动者网络连通的影响",
        "headers": ["情景与移除项目", "牵头高校", "最大连通子图/%", "占比降幅/百分点", "分支数", "加权全局效率"],
        "widths": [0.312, 0.136, 0.168, 0.164, 0.085, 0.135],
        "aligns": ["l", "l", "c", "c", "c", "c"],
        "rows": t_ks_rows,
        "midrules_after": [0, 8],
        "bold_rows": [0, 1],
        "note": (
            f"注：基于59个人类行动者加权网络逐一移除单个项目测算，表内列出最大连通子图占比降幅最大的8项及仅去掉香港科技大学2024年参加P23单年联系的情景，"
            f"其余38项移除后最大连通子图占比在{rest_min:.1f}%至{rest_max:.1f}%之间，其中{res_s34['loo_zero']}项退出不改变连通占比。"
            f"人类行动者网络加权中介中心性前三位为中山大学{float(res_s34['btw_human']['中山大学']):.3f}、"
            f"香港科技大学{float(res_s34['btw_human']['香港科技大学']):.3f}、香港大学{float(res_s34['btw_human']['香港大学']):.3f}，"
            f"节点强度前两位为澳门大学{res_s34['str_human']['澳门大学']}、香港中文大学{res_s34['str_human']['香港中文大学']}。"
        ),
    }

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
        "id": "表 5",
        "title": "非人载体的高校分布与两两同项搭配矩阵",
        "headers": ["载体编号与名称", "合计", "理/综"] + col_codes,
        "widths": [0.365, 0.055, 0.075] + [0.056] * 9,
        "aligns": ["l", "c", "c"] + ["c"] * 9,
        "rows": t_cmat_rows,
        "midrules_after": [2, 6],
        "note": (
            "注：前3行N01、N03、N04为器材类，中4行N05、N06、N07、N09为设施类，末3行N02、N08、N10为通用类，合计为使用该载体的项目数，理/综依次为理工科特色高校与综合性高校项目数。"
            "下三角数字为两类载体在同一项目中的同时出现次数，*表示高于1万次固定行列总数零模型均值超过2个标准差，†表示低于零模型均值超过2个标准差。"
            f"10类载体构成的非人行动者网络密度{float(res_s34['nonhuman']['dens']):.3f}，45对中{res_s34['linked_pairs']['obs']}对曾同项出现，"
            f"零模型期望{float(res_s34['linked_pairs']['mean']):.1f}对、95%区间{int(res_s34['linked_pairs']['lo'])}至{int(res_s34['linked_pairs']['hi'])}对、p={float(res_s34['linked_pairs']['p']):.3f}。"
            f"器材类与设施类跨组同时出现仅{res_s34['cross']['obs']}次、零模型期望{float(res_s34['cross']['mean']):.1f}次，"
            f"器材类内部同时出现{res_s34['within_kit']['obs']}次、零模型期望{float(res_s34['within_kit']['mean']):.1f}次，两项偏离均满足p<0.001。"
        ),
    }

    t_cfam_rows = []
    for r in load_csv(S34_DIR / "family_counts.csv"):
        p_val = float(r["p"])
        p_str = "<0.001" if p_val < 0.001 else f"{p_val:.3f}"
        grp_lbl = r["group"] if r["group"] in ("仅器材类", "仅设施类", "两类皆无") else "两类同时使用"
        t_cfam_rows.append([
            grp_lbl, str(r["obs"]), f"{float(r['mean']):.1f}",
            f"{r['lo']}—{r['hi']}", p_str,
        ])
    bst_p = float(res_s34["both_same_type"]["p"])
    t_cfam_rows.append([
        "同类型高校内重排同时使用",
        str(res_s34["both_same_type"]["obs"]),
        f"{float(res_s34['both_same_type']['mean']):.1f}",
        f"{res_s34['both_same_type']['lo']}—{res_s34['both_same_type']['hi']}",
        "<0.001" if bst_p < 0.001 else f"{bst_p:.3f}",
    ])
    tables["T_CARRIER_FAM"] = {
        "id": "表 6",
        "title": "器材类与设施类载体组合的实际分布与零模型检验",
        "headers": ["载体组合类别", "实际项目数/项", "零模型期望/项", "零模型95%区间/项", "双侧检验p值"],
        "widths": [0.33, 0.16, 0.16, 0.19, 0.16],
        "aligns": ["l", "c", "c", "c", "c"],
        "rows": t_cfam_rows,
        "midrules_after": [3],
        "bold_rows": [2, 4],
        "note": (
            "注：该表聚焦器材类与设施类两类专用载体的组合分离检验，跨学科普遍配置的通用类载体N02、N08、N10另在表5与表10中专门检验其表层连通与中心性作用，零模型期望与95%区间由固定行列总数的Curveball算法模拟1万次计算得到。"
            f"在将10类载体任意拆分为两组的全部{res_s34['blind']['n']}种方案中，器材类与设施类的分离偏离居第{res_s34['blind']['rank']}位，z={float(res_s34['blind']['z']):.2f}，多重校正后p={float(res_s34['blind']['p']):.3f}。"
            f"理工科特色高校{res_s34['kit_types'][1]}项中{res_s34['kit_types'][0]}项用器材类，综合性高校{res_s34['site_types'][3]}项中{res_s34['site_types'][2]}项用设施类。"
            f"未获资助项目中仅用设施类{res_s34['site_unf'][1]}项有{res_s34['site_unf'][0]}项跨年、仅用器材类{res_s34['kit_unf'][1]}项有{res_s34['kit_unf'][0]}项跨年，分组检验p={float(res_s34['unf_strat']):.3f}。"
            f"获资助且仅用器材类{res_s34['kit_fund'][1]}项有{res_s34['kit_fund'][0]}项跨年，设施类内部N06共{len(n6_p)}项全部跨年、N05共{len(n5_p)}项有{n5_multi}项跨年。"
        ),
    }

    n_single = sum(int(r["duration_years"]) == 1 for r in proj_raw)
    lab = {
        "完整协同网络": "完整协同网络",
        "去除非人行动者": "去除非人行动者",
        "去除人类行动者": "去除人类行动者",
        "完整网络移除N10、N08、N02": "完整网络移除N02、N08、N10",
        "人网移除6家金融与公益机构": "人类行动者网络移除6家金融与公益机构",
        "人网移除19家场馆与社团": "人类行动者网络移除19家场馆与社团",
        "人网切断高校间直接共办": "人类行动者网络切断高校间共办联系",
        "人网移除P23一个项目": "人类行动者网络移除P23一个项目",
        "单年项目人网": f"仅含{n_single}个单年项目的人类行动者网络",
        "多年项目人网": f"仅含{len(proj_raw) - n_single}个跨年项目的人类行动者网络",
    }
    t4_rows = []
    for r in load_csv(S34_DIR / "network_scenarios.csv"):
        t4_rows.append([
            lab.get(r["scenario"], r["scenario"]), f"{r['n']}/{r['m']}", r["W"], f"{float(r['dens']):.3f}",
            f"{float(r['lcc_pct']):.1f}", r["comp"], f"{float(r['effw']):.3f}", f"{float(r['Q']):.3f}",
        ])
    own_d = res_s34["own"]
    t4_rows.append([
        "按使用高校拆分自有载体节点", f"{own_d['n']}/{own_d['m']}", str(own_d["W"]),
        f"{float(own_d['dens']):.3f}", f"{float(own_d['lcc_pct']):.1f}", str(own_d["comp"]),
        f"{float(own_d['effw']):.3f}", f"{float(own_d['Q']):.3f}",
    ])
    drop_gen_pct = 100.0 * (1.0 - float(sc_map["完整网络移除N10、N08、N02"]["effw"]) / float(res_s34["full"]["effw"]))
    drop_p23_pct = 100.0 * (1.0 - float(sc_map["人网移除P23一个项目"]["effw"]) / float(res_s34["human"]["effw"]))
    tables["T4"] = {
        "id": "表 10",
        "title": "高校科技传播协同网络在不同情景下的结构指标",
        "headers": ["网络情景", "节点/联系", "总权重", "网络密度", "最大连通/%", "分支数", "全局效率", "模块度Q"],
        "widths": [0.390, 0.092, 0.068, 0.084, 0.106, 0.066, 0.106, 0.088],
        "aligns": ["l", "c", "c", "c", "c", "c", "c", "c"],
        "rows": t4_rows,
        "midrules_after": [9],
        "note": (
            "注：权重为共同参与项目的持续年数之和，网络密度为实际联系数占全部可能联系数之比，加权全局效率以权重倒数为边长计算任意两节点之间最短路径距离倒数的均值，模块度Q取200次Louvain社群划分的最大值，移除P23时保留全部59个节点。"
            f"完整网络平均节点强度{float(res_s34['full']['mean_str']):.2f}、分{res_s34['comm_full']['n_comm']}个社群，去非人后平均节点强度{float(res_s34['human']['mean_str']):.2f}、分{res_s34['comm_human']['n_comm']}个社群。"
            f"{res_s34['rewire']['n']}次随机重分配载体后网络仍全部连通，实际加权全局效率高于零模型均值{100 * float(res_s34['rewire']['gain']):.1f}%，p={float(res_s34['rewire']['eff']['p']):.3f}。"
            f"移除通用类载体后全局效率降{drop_gen_pct:.1f}%，人网移除P23后降{drop_p23_pct:.1f}%。"
            f"跨年与单年子网最大连通差随机拆分p={float(res_s34['split']['p']):.3f}，跨地区联系权重占比{float(res_s34['crossw']['pct_weight']):.1f}%对条数占比{float(res_s34['crossw']['pct_edges']):.1f}%重排p={float(res_s34['crossw']['p']):.3f}。"
            f"高校载体相近度居前四分之一的{res_s34['sim_top']['n']}对中仅{res_s34['sim_top']['tied']}对合作，1万次QAP矩阵重排相关系数{float(res_s34['qap']['r']):.2f}，p={float(res_s34['qap']['p']):.3f}，"
            f"其中港中大与澳大相近度{float(res_s34['sim_cuhk_um']['cosine']):.2f}、港科大与中大{float(res_s34['sim_hkust_sysu']['cosine']):.2f}，"
            f"{res_s34['sim_top']['untied']}对相近未合作配对中{res_s34['sim_top']['untied_cross']}对跨区、{res_s34['sim_top']['lead_n']}对涉{res_s34['sim_top']['lead_uni']}。"
            f"完整网络节点强度与中介中心性前三均为N10的{res_s34['str_full']['N10']}与{float(res_s34['btw_full']['N10']):.3f}、"
            f"N08的{res_s34['str_full']['N08']}与{float(res_s34['btw_full']['N08']):.3f}、N02的{res_s34['str_full']['N02']}与{float(res_s34['btw_full']['N02']):.3f}，"
            "N02、N04、N08、N10跨年占比差均在10个百分点内且分组检验p均大于0.46。"
        ),
    }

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
        "id": "表 11",
        "title": "经费资助、专用设施与项目跨年开展的分层及稳健性检验",
        "headers": ["分组或检验条件", "有依托跨年/总数", "有依托占比/%", "对照组跨年/总数", "对照组占比/%", "区间或分组p值"],
        "widths": [0.195, 0.168, 0.150, 0.168, 0.150, 0.169],
        "aligns": ["l", "c", "c", "c", "c", "c"],
        "rows": t_anc_rows,
        "midrules_after": [3, 6],
        "bold_rows": [9],
        "note": (
            "注：有依托指具备经费资助或专用设施任一条件，前4行为四类条件组合及比例95%置信区间，中3行为粤港澳各地区构成，末7行为单项、合并及调整设施范围或校正前编码的同地区同高校类型精确分组检验结果。"
            f"有依托与无依托项目跨年占比差为{float(res_s34['cp']['any']['diff']):.1f}个百分点，"
            f"{res_s34['adj']['n3']}次主检验多重比较校正后p={float(res_s34['adj']['p3']):.3f}，"
            f"全部{res_s34['adj']['n_all']}种单项与两两组合校正后p={float(res_s34['adj']['p_all']):.3f}，"
            f"逐校剔除后方向一致、p值区间为{float(res_s34['anchor_loo']['p'][0]):.3f}至{float(res_s34['anchor_loo']['p'][1]):.3f}。"
            f"香港跨年占比较广东高{100 * float(res_s34['kitagawa']['gap']):.1f}个百分点，其中{100 * float(res_s34['kitagawa']['comp']):.1f}个百分点对应有依托项目占比差异。"
            f"2026年12月回查官网校正{res_s34['recode_n']}项年份编码，可访问官网的{res_s34['fu']['checked']}项中有依托与无依托查到2026年续办记录的比例为"
            f"{res_s34['fu']['a'][0]}/{res_s34['fu']['a'][1]}与{res_s34['fu']['n'][0]}/{res_s34['fu']['n'][1]}，精确检验p={float(res_s34['fu']['fisher']):.3f}。"
        ),
    }

    tables["T_CASE"] = {
        "id": "表 9",
        "title": "典型高校科技传播项目的双重转译过程",
        "headers": ["分析维度", "澳门科普卫星 P18", "粤港科创工作坊 P03", "机械花STEAM P15", "科考船研学 P23"],
        "widths": [0.120, 0.215, 0.215, 0.215, 0.235],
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

    a1_rows = []
    for r in proj_raw:
        ut_short = "理工" if "理工" in r["uni_type"] else "综合"
        a1_rows.append([
            r["id"],
            r["university"],
            f"{r['region']}，{ut_short}",
            f"{r['years']}，{r['duration_years']}年",
            r["title"].replace("（", " ").replace("）", ""),
            r["confirmed_tags"],
            r["nonhuman_codes"].replace(";", "、"),
        ])
    tables["A1"] = {
        "id": "附表 A1",
        "title": "46项科技传播项目编码索引",
        "headers": ["编号", "高校", "地区与类型", "观测年份与持续年数", "科普项目名称", "可确认特征", "非人载体"],
        "widths": [0.06, 0.13, 0.11, 0.13, 0.25, 0.18, 0.14],
        "aligns": ["c", "l", "c", "c", "l", "l", "c"],
        "rows": a1_rows,
        "note": "",
    }

    return tables
