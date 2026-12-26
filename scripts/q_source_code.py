# -*- coding: utf-8 -*-
"""
全部 10 份本地活跃源码逐段挖空选择题 C01–C03（共 68 题）：
- C01 (id=11): R 统计与网络核心脚本（02_network_analysis.R + 03_translation_synergy_analysis.R，26 题）
- C02 (id=12): R 绘图与 Python 独立复核脚本（04_generate_figures.R + 06_verify_section34.py，20 题）
- C03 (id=13): Python 数据构建、统一信源与三稿生成脚本（01、manuscript_content、manuscript_refs_and_tables、04、05、05a，22 题）
每题均直接读取 public/source-files/ 下真实源码，断言挖空代码片段逐字存在，并生成精确行号「位置跳回」打开 CodeReaderDrawer。
"""

import hashlib
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SF_DIR = ROOT / "public" / "source-files"

FILE_META = {
    "build/r/02_network_analysis.R": ("02_network_analysis.R", "r", "R (igraph) 基础网络独立复核脚本"),
    "build/r/03_translation_synergy_analysis.R": ("03_translation_synergy_analysis.R", "r", "第 3–4 节统计与随机置换唯一计算脚本"),
    "build/r/04_generate_figures.R": ("04_generate_figures.R", "r", "图 1 至图 4 高清 600 DPI 绘图脚本"),
    "build/python/06_verify_section34.py": ("06_verify_section34.py", "python", "第 3–4 节零图库 Python 独立复核脚本"),
    "build/python/01_build_and_analyze_ant_data.py": ("01_build_and_analyze_ant_data.py", "python", "46 项编码、文本分析与主网络构建脚本"),
    "build/python/manuscript_content.py": ("manuscript_content.py", "python", "三稿同源正文信源与断言校验模块"),
    "build/python/manuscript_refs_and_tables.py": ("manuscript_refs_and_tables.py", "python", "10 篇文献注册表与全部三线表动态生成模块"),
    "build/python/04_build_latex_and_word.py": ("04_build_latex_and_word.py", "python", "期刊 LaTeX 与 Word 双稿同源构建脚本"),
    "build/python/05_build_highlighted_report.py": ("05_build_highlighted_report.py", "python", "高亮佐证研究报告自动拼装脚本"),
    "build/python/05a_crop_evidence_and_terms.py": ("05a_crop_evidence_and_terms.py", "python", "本地文献原文黄色高亮裁切引擎"),
}

CODE_PAPERS = [
    {
        "id": 11,
        "code": "C01",
        "group": "code",
        "track": "R 统计与网络源码",
        "title": "R 统计检验、Curveball 零模型与协同网络核心源码挖空卷",
        "subtitle": "覆盖 02_network_analysis.R 与 03_translation_synergy_analysis.R 全部核心函数与置换参数，每题精准跳回行号",
        "authors": "build/r/02 & 03",
        "venue": "2 份 R 计算脚本 · 433 行源码 · 26 题",
        "docCode": "M_LATEX",
        "themeTag": "R 统计与零模型源码",
    },
    {
        "id": 12,
        "code": "C02",
        "group": "code",
        "track": "R 绘图与 Python 复核源码",
        "title": "R 600-DPI 绘图引擎与 Python 零图库独立复核源码挖空卷",
        "subtitle": "覆盖 04_generate_figures.R 全部 4 图绘制逻辑与 06_verify_section34.py 手写图算法独立核验源码",
        "authors": "build/r/04 & build/python/06",
        "venue": "2 份绘图/复核脚本 · 759 行源码 · 20 题",
        "docCode": "M_LATEX",
        "themeTag": "绘图与双平台复核源码",
    },
    {
        "id": 13,
        "code": "C03",
        "group": "code",
        "track": "Python 数据与三稿管线源码",
        "title": "Python 编码建网、统一信源、三稿排版与高亮裁切源码挖空卷",
        "subtitle": "覆盖 01、manuscript_content、manuscript_refs_and_tables、04、05、05a 全部 6 份 Python 工程脚本",
        "authors": "build/python/01–05a & 信源模块",
        "venue": "6 份 Python 工程脚本 · 3,316 行源码 · 22 题",
        "docCode": "M_LATEX",
        "themeTag": "数据与出版管线源码",
    },
]

_LINE_CACHE = {}


def _get_lines(rel_path):
    if rel_path not in _LINE_CACHE:
        p = SF_DIR / rel_path
        assert p.exists(), f"Missing source file: {p}"
        _LINE_CACHE[rel_path] = p.read_text(encoding="utf-8").splitlines()
    return _LINE_CACHE[rel_path]


def _build_code_questions(paper_id, paper_code, specs):
    out = []
    keys = ["A", "B", "C", "D"]
    for idx, sp in enumerate(specs, start=1):
        (
            rel_path,
            start_line,
            end_line,
            hl_lines,
            title,
            module_tag,
            difficulty,
            prompt_text,
            blank_code,
            distractors,
            explanation,
        ) = sp
        lines = _get_lines(rel_path)
        assert 1 <= start_line <= end_line <= len(lines), f"[{paper_code}-Q{idx:02d}] bad line range {start_line}-{end_line} for {rel_path}"
        snippet_lines = lines[start_line - 1 : end_line]
        snippet_raw = "\n".join(snippet_lines)
        assert blank_code in snippet_raw, (
            f"[{paper_code}-Q{idx:02d}] blank {blank_code!r} not in {rel_path}:{start_line}-{end_line}\n{snippet_raw}"
        )
        assert len(distractors) == 3 and blank_code not in distractors

        cloze_snippet = snippet_raw.replace(blank_code, "【 ______ 】", 1)
        fname, lang, fdesc = FILE_META[rel_path]

        h = int(hashlib.md5(f"{paper_code}-{idx}-{blank_code}".encode("utf-8")).hexdigest()[:8], 16)
        pos = h % 4
        ordered = list(distractors)
        ordered.insert(pos, blank_code)
        options = [{"key": keys[i], "text": f"`{ordered[i]}`"} for i in range(4)]
        ans_key = keys[pos]

        line_range_txt = f"L{start_line}" if start_line == end_line else f"L{start_line}–L{end_line}"
        stem = (
            f"{prompt_text}\n\n"
            f"源码定位：`{rel_path}` 第 {line_range_txt} 行\n\n"
            f"```{lang}\n{cloze_snippet}\n```"
        )
        ans_md = (
            f"**正确答案：{ans_key}**（`{blank_code}`）\n\n"
            f"1. **源码解析**：{explanation}\n"
            f"2. **源码位置跳回**：点击「位置跳回」打开 `{fname}`，自动滚动并高亮第 {line_range_txt} 行查看完整上下文。"
        )
        out.append(
            {
                "id": f"{paper_code}-Q{idx:02d}",
                "paperId": paper_id,
                "paperCode": paper_code,
                "num": idx,
                "type": "挖空选择题",
                "title": title,
                "moduleTag": module_tag,
                "sectionTag": f"{fname} · {line_range_txt}",
                "difficulty": difficulty,
                "stemMarkdown": stem,
                "options": options,
                "answerKeys": [ans_key],
                "answerMarkdown": ans_md,
                "jumpBack": {
                    "kind": "code",
                    "filePath": rel_path,
                    "fileTitle": f"{fname} · {fdesc}",
                    "language": lang,
                    "startLine": start_line,
                    "endLine": end_line,
                    "highlightLines": hl_lines,
                    "label": f"位置跳回 · {fname} {line_range_txt}",
                },
                "codeJump": {
                    "filePath": rel_path,
                    "fileTitle": f"{fname} · {fdesc}",
                    "language": lang,
                    "startLine": start_line,
                    "endLine": end_line,
                    "highlightLines": hl_lines,
                    "whyRelevant": explanation,
                },
                "evidence": [],
            }
        )
    return out


# ==================== C01: 02_network_analysis.R + 03_translation_synergy_analysis.R (24 Qs) ====================
C01_SPECS = [
    # --- 02_network_analysis.R (4 Qs) ---
    (
        "build/r/02_network_analysis.R", 19, 23, [22, 23],
        "igraph 双向消融：提取纯人类与纯非人诱导子图", "R 网络消融", "基础",
        "在 `02_network_analysis.R` 中，脚本从完整无向加权图 `g_full` 中按节点 `layer` 属性剥离生成纯人类网络 `g_human` 与纯非人网络 `g_nonhuman`，空缺处调用的 igraph 子图函数为：",
        "induced_subgraph",
        ["subgraph.edges", "delete_edges", "decompose"],
        "`induced_subgraph(g_full, vids = ...)` 仅保留目标节点集合及其内部的全部连边，精确实现去非人与去人类双向消融。",
    ),
    (
        "build/r/02_network_analysis.R", 25, 32, [29, 30, 31],
        "全局效率函数：屏蔽对角线自距并按有序节点对归一化", "R 全局效率", "核心",
        "在 `02_network_analysis.R` 的 `calc_global_eff()` 中，求得最短路径距离矩阵 `dmat` 后需将对角线置为 `Inf` 并汇总倒数距离，空缺处的正确归一化分母为：",
        "n * (n - 1)",
        ["n * (n - 1) / 2", "n * n", "ecount(g) * 2"],
        "`distances()` 返回对称的 $n\\times n$ 矩阵，上三角与下三角均计入求和，因此分母为 $n(n-1)$ 恰好对应 Latora & Marchiori (2001) 的全局效率定义。",
    ),
    (
        "build/r/02_network_analysis.R", 42, 47, [43, 45, 46],
        "加权全局效率与 Louvain 社区模块度的边权倒数区分", "R 边权换算", "核心",
        "在 `summarize_g()` 中，计算加权全局效率 `eff_w` 时必须把持续年数边权 `E(g)$weight_years` 转换为有效路径距离，空缺处传入 `calc_global_eff` 的权重参数应为：",
        "1 / E(g)$weight_years",
        ["E(g)$weight_years", "sqrt(E(g)$weight_years)", "log(1 + E(g)$weight_years)"],
        "距离越短代表协同越紧密，故最短路径类指标（全局效率、中介中心性）传入 `1 / weight_years`，而模块度与强度仍直接使用 `weight_years`。",
    ),
    (
        "build/r/02_network_analysis.R", 78, 82, [79],
        "纯人类网络加权中介中心性的 R 复核调用参数", "R 中介中心性", "基础",
        "脚本末尾核验纯人类网络 `g_human` 排名前列的高中介中心性节点，空缺处的 `betweenness()` 权重参数确保跨年合作越久路径越短：",
        "weights = 1 / E(g_human)$weight_years",
        ["weights = E(g_human)$weight_years", "weights = NA", "weights = 1 / E(g_human)$weight_projects"],
        "igraph 的 `betweenness()` 将 `weights` 解释为边长（距离），因此必须传入持续年数边权的倒数，并设置 `normalized = TRUE`。",
    ),
    # --- 03_translation_synergy_analysis.R (20 Qs) ---
    (
        "build/r/03_translation_synergy_analysis.R", 28, 30, [29],
        "全脚本随机置换与模拟的统一固定随机种子", "可重复性", "基础",
        "`03_translation_synergy_analysis.R` 为全部 Louvain、Curveball、随机重连与 QAP 置换设置统一随机种子 `SEED`，空缺处确切值为：",
        "20261223",
        ["2026", "42", "12345"],
        "固定 `SEED <- 20261223` 并写入 `results_section34.json` 的 `session` 元数据，保证跨机器重复运行结果完全一致。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 46, 56, [46, 47, 48, 55],
        "10 类非人载体三分组与双重锚点合并规则", "锚点编码", "核心",
        "在读入编码后，脚本定义 `KIT`、`SITE`、`GEN` 三组载体，并把经费资助 `P$fund` 与设施场景 `P$site` 合并为统一锚点变量 `P$anchor`，空缺处的逻辑条件为：",
        "P$fund + P$site > 0",
        ["P$fund + P$site == 2", "P$fund == 1 & P$kit == 1", "P$site == 1 & P$fund == 0"],
        "`P$fund + P$site > 0` 对应逻辑“或”（OR）：只要具备经费资助与专用设施场景二者之一即判定为有锚项目（29 项）。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 70, 72, [71],
        "二部关联矩阵到持续年数加权投影矩阵的矩阵乘法公式", "二部投影", "核心",
        "通用函数 `wmat(A, w)` 将 46 行项目—行动者二部关联矩阵 `A` 投影为按项目持续年数向量 `w` 加权的对称邻接矩阵，空缺处的矩阵乘法表达式为：",
        "t(A) %*% (A * w)",
        ["A %*% t(A) * w", "t(A) %*% A + w", "t(A * w) %*% (A * w)"],
        "R 按列广播使 `A * w` 等价于 $\\operatorname{diag}(w) A$，左乘 `t(A)` 即精确得到 $W = A^\\top \\operatorname{diag}(w) A$，再以 `diag(W) <- 0` 清除自环。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 78, 81, [80],
        "消除 Louvain 节点顺序依赖：多轮运行取最大模块度", "社区模块度", "核心",
        "由于 Louvain 算法对节点遍历顺序敏感，`qmax(g)` 固定种子并多次运行 `cluster_louvain()` 取模块度最大值，空缺处的重复运行次数为：",
        "200",
        ["10", "50", "1000"],
        "设置 `replicate(200, ...)` 取最大模块度 Q，并在表 4 注释中如实说明“模块度取 200 次 Louvain 运行的最大值”。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 88, 96, [92],
        "分层精确置换检验：层内超几何分布的卷积合成", "分层精确检验", "进阶",
        "函数 `strat_exact(x, y, g)` 控制地区×高校类型分层 `g`，在每层固定暴露数与跨年数后利用超几何分布密度 `dhyper()` 逐层累加得到精确零分布，空缺处用于合成各层和分布的 R 函数为：",
        "convolve(pr, rev(d), type = \"open\")",
        ["outer(pr, d, \"*\")", "crossprod(pr, d)", "fft(pr + d, inverse = TRUE)"],
        "独立离散随机变量之和的概率分布等于各自概率质量函数的离散卷积；在 R 中 `convolve(a, rev(b), type = \"open\")` 计算标准线性卷积，实现零抽样误差的精确 p 值。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 97, 100, [98],
        "图 4a 跨年占比 95% 置信区间的 Wilson 评分法实现", "区间估计", "进阶",
        "面对每组仅 6–17 个项目的小样本比例，脚本不采用易越界的正态近似，而是实现 `wilson()` 计算 95% 置信区间，空缺处中心偏移项 `c0` 的公式为：",
        "(p + z^2 / (2 * n)) / (1 + z^2 / n)",
        ["p - z * sqrt(p * (1 - p) / n)", "(p + z / n) / (1 + 2 / n)", "p / (1 + z^2 / n)"],
        "Wilson 区间即使在极端比例（如 100% 或小样本 6/7）下也严格落在 $[0,1]$ 内且覆盖概率稳定，对应图 4a 横向误差棒。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 107, 111, [110],
        "三大基本网络核心规模的硬断言守卫", "数据防错", "基础",
        "在进入第 3、4 节计算前，脚本通过 `stopifnot(...)` 锁死完整网络、纯人类网络与纯非人网络的节点数、连边数与总边权，空缺处纯非人网络的连边数与总边权断言为：",
        "R$nonhuman$m == 38, R$nonhuman$W == 324",
        ["R$nonhuman$m == 45, R$nonhuman$W == 365", "R$nonhuman$m == 38, R$nonhuman$W == 312", "R$nonhuman$m == 10, R$nonhuman$W == 1332"],
        "完整网 69/365/1332、纯人网 59/116/312、纯非人网 10/38/324 全部在代码顶部用 `stopifnot` 锁死，任何上游编码错改都会立刻中止。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 156, 160, [157],
        "外部伙伴数量与项目持续年数的位次相关性检验", "关系转译统计", "基础",
        "第 3.1 节按数值位次比较 31 项合作项目的伙伴数量 `np` 与持续年数 `P$w` 是否相关，由于持续年数为小整数偏态变量，空缺处选用的相关检验方法为：",
        "method = \"spearman\"",
        ["method = \"pearson\"", "method = \"kendall\"", "method = \"polychoric\""],
        "使用按位次比较的 Spearman 相关检验得到 $\\rho = 0.20, p = 0.288$，证实仅堆砌伙伴数量与持续年数之间未见显著关联。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 163, 168, [164],
        "46 个项目逐一移除网络脆弱性循环", "逐一移除检验", "基础",
        "脚本循环剔除第 `i` 个项目重算纯人类网络的最大连通子图与加权效率，空缺处剔除单行后的加权投影调用为：",
        "wmat(A_h[-i, , drop = FALSE], P$w[-i])",
        ["wmat(A_h[i, , drop = FALSE], P$w[i])", "wmat(A_h[, -i, drop = FALSE], P$w)", "wmat(A_full[-i, , drop = FALSE], P$w[-i])"],
        "负下标 `-i` 同时去掉关联矩阵第 `i` 行项目及权重向量第 `i` 项，同时保留全部 59 个人类节点列，测出移除 P23 时 LCC 从 81.4% 跌至 35.6%。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 172, 176, [173],
        "单年度连边敏感性检验：剔除港科大 2024 年参与 P23", "脆弱性检验", "核心",
        "为检验单年度跨地区联系对全网连通的敏感度，脚本复制 `A_h` 并定向抹除香港科技大学在 P23 中的参与记录，空缺处的赋值语句为：",
        "A2[\"P23\", \"香港科技大学\"] <- 0L",
        ["A2[\"P23\", \"中山大学\"] <- 0L", "A2[\"P35\", \"香港大学\"] <- 0L", "A2[\"P23\", ] <- 0L"],
        "仅将矩阵单元格 `A2['P23', '香港科技大学']` 置零，纯人类网络 LCC 就从 81.4% 降至 55.9%，直观证实单年度脆弱性。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 186, 191, [189],
        "调用 vegan 包 Curveball 零模型生成 1 万个随机二值矩阵", "Curveball 源码", "核心",
        "第 3.2 节依托 `vegan` 包对 46×10 项目—载体矩阵 `M` 执行固定行列总数随机模拟，空缺处指定算法名与预热/抽稀参数的语句为：",
        "simulate(nullmodel(M, \"curveball\"), nsim = NSIM, burnin = 20000, thin = 500)",
        ["simulate(nullmodel(M, \"r00\"), nsim = 1000, burnin = 100, thin = 10)", "simulate(nullmodel(M, \"swap\"), nsim = NSIM, burnin = 500, thin = 1)", "sample_degseq(rowSums(M), colSums(M), method = \"simple\")"],
        "指定 `\"curveball\"` 并设置高预热 `burnin = 20000` 与大抽稀步长 `thin = 500`，确保 10,000 个随机矩阵充分混合、无自相关。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 195, 200, [198],
        "45 对载体成对共现 p 值的 Benjamini-Hochberg 多重检验校正", "多重校正", "基础",
        "面对 10 类载体构成的 45 对成对共现双侧 p 值，脚本控制错误发现率（FDR）生成 `pp$q`，空缺处的校正调用为：",
        "p.adjust(pp$p, \"BH\")",
        ["p.adjust(pp$p, \"none\")", "p.adjust(pp$p, \"bonferroni\")", "p.adjust(pp$p, \"holm\")"],
        "使用 Benjamini-Hochberg 法计算 q 值并导出 `carrier_pairs.csv`，将最小 q 值记入 `R$pair_min_q`。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 205, 209, [206],
        "四类载体组合（仅器材类/仅设施类/两类兼用/两类皆无）的向量化统计函数", "载体组合", "核心",
        "函数 `fam(m)` 同时用于观测矩阵 `M` 与 10,000 个 Curveball 随机矩阵，依次统计仅器材类、仅设施类、两类兼用与两类皆无的项目数，空缺处返回四元向量的表达式为：",
        "c(sum(k & !s), sum(!k & s), sum(k & s), sum(!k & !s))",
        ["c(sum(k), sum(s), sum(k | s), sum(!k))", "c(sum(k & s), sum(k | s), sum(!k), sum(!s))", "c(mean(k & !s), mean(!k & s), mean(k & s), mean(!k & !s))"],
        "该互斥完备四分法总和恒等于 46，直接产出 `family_counts.csv` 与图 2c 观测菱形及 95% 灰带。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 238, 241, [239],
        "第 4.1 节载体组合随机重分配（2,000 次）检验非随机搭配", "随机重分配", "核心",
        "为辨析整合网络连通究竟源于类别编码还是团队—载体匹配，脚本固定人类关联矩阵 `A_h` 并把 46 个项目的载体行随机打乱 2,000 次，空缺处的行置换表达式为：",
        "M[sample(46), ]",
        ["M[, sample(10)]", "t(M)[sample(10), ]", "M[sample(46, replace = TRUE), ]"],
        "仅置换 `M` 的行序保持每个项目的完整载体包不变，结果 2,000 次全部连通，但实际加权效率比随机均值高 6.8%（p=0.002）。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 243, 247, [244],
        "按牵头高校拆分自有载体节点检验设施是否真正跨校共用", "高校拆分检验", "核心",
        "脚本构造按高校拆分的载体矩阵 `own`，将“同一类载体在不同高校使用”拆分为各自独立的高校自有节点，空缺处的指示条件为：",
        "M[, cc] == 1 & P$university == u",
        ["M[, cc] == 1 | P$university == u", "M[, cc] == 1 & P$region == u", "M[, cc] == 0 & P$university == u"],
        "拆分后 10 个类别节点展开为各校自有节点，剔除全零列后重算网络，立刻退回 3 个分支、LCC 77.6%，说明跨校连通源于类别编码。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 270, 276, [273],
        "设施范围敏感性检验与 2026 回查前后主编码一致性断言", "敏感性检验", "基础",
        "第 4.2 节逐一改变设施范围包含的载体集合（从默认 `SITE` 缩至仅 N05/N06 或扩展纳入 N08），并校验 2026 回查文件 `FU` 与主编码表 `P` 严格一致，空缺处的硬一致性断言为：",
        "all(FU$multi_after == P$multi), all(FU$duration_after == P$w)",
        ["any(FU$multi_after == P$multi), any(FU$duration_after == P$w)", "all(FU$multi_before == P$multi)", "nrow(FU) == 41"],
        "`stopifnot(length(mb) == 46, all(FU$multi_after == P$multi), all(FU$duration_after == P$w))` 确保回查后主编码与回查档案完全一致。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 289, 292, [290],
        "Kitagawa 分解函数：拆分港粤跨年差距中的依托占比差异效应", "地区差距拆解", "进阶",
        "函数 `kit_dec(a, b)` 将地区 `b` 与地区 `a` 的跨年占比总差拆分为有依托占比差异 `cmpn` 与同组内比例差异，空缺处依托占比差异公式为：",
        "(sb - sa) * ((r(a, 1) + r(b, 1)) / 2 - (r(a, 0) + r(b, 0)) / 2)",
        ["(sb - sa) * (r(b, 1) - r(a, 1))", "(sb + sa) / 2 * (r(b, 1) - r(a, 0))", "(r(b, 1) - r(a, 1)) - (r(b, 0) - r(a, 0))"],
        "对称分解用两地区平均组内率之差乘以依托占比之差 `(sb - sa)`，得出港粤 34.7 个百分点差距中有 23.9 个百分点对应有依托项目占比差异。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 298, 304, [302],
        "11×11 载体相近度矩阵与高校合作矩阵的行列同步随机重排检验", "矩阵重排检验", "核心",
        "第 4.3 节对 11 所高校的频次向量夹角相近度矩阵 `cosm` 与合作二元矩阵 `tie` 执行 10,000 次行列同步随机重排检验，空缺处保持行列同步置换的索引写法为：",
        "cosm[s, s][u11]",
        ["cosm[s, ][u11]", "sample(cosm[u11])", "cosm[u11][s]"],
        "矩阵行列同步重排以同一排列 `s <- sample(11)` 重排矩阵的行和列（`cosm[s, s]`），完整保留节点关联结构后再与 `tie[u11]` 求相关。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 312, 319, [313],
        "定向移除情景：切断高校直连边与移除单个 P23 项目的代码实现", "情景消融", "核心",
        "脚本一次性构建表 4 全部 10 种情景，其中 `人网切断高校间直接共办` 仅将 11 所高校子块置零而不删高校与外部伙伴连边，空缺处的赋值语句为：",
        "W_cut[unis, unis] <- 0",
        ["W_cut[unis, ] <- 0", "W_cut[, ext] <- 0", "W_cut[ext, ext] <- 0"],
        "只清零 `W_cut[unis, unis]` 精准切断高校间的直接共办边，保留全部 48 家外部机构作为间接通道，与移除 P23 形成鲜明对照。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 325, 333, [330],
        "5,000 次随机置换检验跨地区连边权重占比是否处于随机波动范围", "置换检验", "核心",
        "脚本末尾通过 5,000 次随机重排持续年数权重向量 `P$w` 检验跨地区连边权重占比是否低于随机波动范围，空缺处重算随机权重占比的调用为：",
        "shr(sample(P$w))",
        ["shr(rep(1, 46))", "shr(sort(P$w))", "shr(P$w * P$multi)"],
        "固定项目参与结构 `A_h` 而随机打乱持续年数 `sample(P$w)` 5,000 次，得到 p=0.638，说明跨地区连边权重占比差异处于随机波动范围。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 213, 223, [215, 221],
        "23436 种载体两两不交分组枚举检验事后挑选偏差", "事后分组校正", "进阶",
        "为检验“器材类 vs 设施类”这一事后分组是否带有挑选成分，脚本枚举从 10 类载体中任取两组（每组至少两类、互不相交）的全部 23,436 种方案并在 1 万个随机矩阵中寻找最强分组。空缺处用按位与确保两子集互不相交且避免重复计数的条件为：",
        "bitwAnd(a, b) == 0 & a < b",
        ["bitwOr(a, b) == 0 & a < b", "bitwAnd(a, b) > 0 & a != b", "a + b == 1023"],
        "10 位二进制整数 `0:1023` 一一对应 10 类载体的全部子集，`bitwAnd(a, b) == 0 & a < b` 恰好枚举出全部互不相交且无序的子集对，测得该分组兼用偏少居前两位、校正后 p=0.014。",
    ),
    (
        "build/r/03_translation_synergy_analysis.R", 277, 283, [278, 282],
        "3 次主检验与 55 种组合多重比较校正的 20,000 次层内置换", "多重比较校正", "进阶",
        "为评估合并“经费或设施”在多次检验下的稳健性，脚本在 `Xall` 中构造 7 类合作方与 3 组载体的 10 个单项及其全部 45 个两两“或”组合（共 55 种），并执行 20,000 次层内重排计算最小 p 值分布。空缺处生成全部 45 种两两组合矩阵的表达式为：",
        "apply(combn(10, 2), 2, function(j) as.integer(rowSums(cond[, j]) > 0))",
        ["apply(combn(10, 2), 2, function(j) as.integer(rowSums(cond[, j]) == 2))", "t(cond) %*% cond", "combn(10, 3)"],
        "`combn(10, 2)` 列出全部 45 对条件索引，`rowSums(cond[, j]) > 0` 表示至少具备二者之一，加上 10 个单项共 55 种条件，据此算得 3 次检验校正后 p=0.041、55 种全部计入校正后 p=0.325。",
    ),
]

# ==================== C02: 04_generate_figures.R (10 Qs) + 06_verify_section34.py (10 Qs) ====================
C02_SPECS = [
    # --- 04_generate_figures.R (10 Qs) ---
    (
        "build/r/04_generate_figures.R", 24, 30, [28],
        "ggplot2 文本字号 pt 与 mm 的精确换算辅助函数", "R 绘图规范", "基础",
        "在 `04_generate_figures.R` 中，`geom_text()` 的 `size` 默认以毫米而非磅为单位。为确保图内标注严格等于期刊要求的 7pt/7.2pt 字号，空缺处的换算函数 `PT` 定义为：",
        "PT <- function(x) x / .pt",
        ["PT <- function(x) x * .pt", "PT <- function(x) x / 25.4", "PT <- function(x) x * 72"],
        "ggplot2 内置常量 `.pt = 72.27 / 25.4 ≈ 2.845`，将目标磅值除以 `.pt` 即可精确匹配 `theme()` 中以 pt 定义的坐标轴文字大小。",
    ),
    (
        "build/r/04_generate_figures.R", 64, 69, [66],
        "三目录同步输出 600 DPI 期刊印刷级 PNG 图片", "图片导出", "基础",
        "函数 `save_fig()` 使用 `ragg::agg_png()` 将每张通栏 175 mm 宽的组合图保存为高清白底 PNG 并同步复制到期刊、报告与数据三个目录，空缺处分辨率参数为：",
        "res = 600",
        ["res = 72", "res = 150", "res = 300"],
        "使用 `ragg` 抗锯齿光栅后端按 600 DPI 输出，确保宋体与方正小标宋中文标签及细连线在单栏黑白印刷与放大查阅中均清晰锐利。",
    ),
    (
        "build/r/04_generate_figures.R", 71, 77, [74],
        "点到线段最短距离函数 `pt_seg_dist()`：检验引线不压节点", "几何避障", "进阶",
        "函数 `pt_seg_dist(px, py, x1, y1, x2, y2)` 计算任意节点到标注引线段的最短欧氏距离，用于校验图 1 全部 15 条引线不穿过其他节点。空缺处将投影参数 `t` 钳制在 `[0, 1]` 线段范围内的表达式为：",
        "t <- pmax(0, pmin(1, ((px - x1) * dx + (py - y1) * dy) / len2))",
        ["t <- ((px - x1) * dx + (py - y1) * dy) / len2", "t <- abs(px - x1) / len2", "t <- pmin(0, pmax(1, (px - x1) * dx))"],
        "通过 `pmax(0, pmin(1, ...))` 将垂足参数截断在线段端点之间，精确求得节点到有限长度引线的最短距离。",
    ),
    (
        "build/r/04_generate_figures.R", 94, 106, [100],
        "图 1 人类行动者协同网络布局算法与科考船项目 P23 粗黑线高亮", "图 1 源码", "基础",
        "绘制图 1 人类行动者协同网络时，脚本固定随机种子并以 `create_layout()` 计算节点坐标，再将 `E(gh)$p23` 对应的连边以纯黑 `ACC` 粗线突出显示，空缺处选用的图布局算法为：",
        "layout = \"stress\"",
        ["layout = \"circle\"", "layout = \"tree\"", "layout = \"grid\""],
        "`stress`（应力最小化布局）兼顾全局拓扑距离与局部放射状星团可读性，清晰呈现以各高校为中心的放射状结构与黑色 P23 跨法域干线。",
    ),
    (
        "build/r/04_generate_figures.R", 22, 29, [24],
        "中文学术期刊黑白字体配置：避免 Windows 宋体加粗回退至无衬线体", "R 绘图规范", "基础",
        "在 Windows 下 `SimSun` 缺乏原生粗体字重，直接对宋体指定 `fontface='bold'` 会自动回退为无衬线黑体。脚本单独定义粗体宋体变量 `FAM_B` 用于重点高校与摘要标注，空缺处选用的粗体宋体字体为：",
        "FAM_B <- \"FZXiaoBiaoSong-B05S\"",
        ["FAM_B <- \"Microsoft YaHei\"", "FAM_B <- \"SimHei\"", "FAM_B <- \"Arial\""],
        "配合常规 `SimSun` 与粗体宋体 `FZXiaoBiaoSong-B05S`（方正小标宋），保证图 1 与图 4 中所有中文标签保持统一的正式中文期刊衬线宋体风格。",
    ),
    (
        "build/r/04_generate_figures.R", 31, 41, [38],
        "正式中文期刊黑白象限图主题：封闭黑框与内向刻度线", "图 4 源码", "基础",
        "在 `th_pub` 主题中，脚本移除背景网格线，采用四边封闭黑框并设置经典学术期刊风格的内向坐标刻度线，空缺处控制刻度线向内延伸 1.5 mm 的语句为：",
        "axis.ticks.length = unit(-1.5, \"mm\"),",
        ["axis.ticks.length = unit(5.0, \"mm\"),", "axis.ticks = element_blank(),", "panel.grid.major = element_line(colour = \"grey\"),"],
        "将 `axis.ticks.length` 设为负值 `-1.5 mm` 即可生成经典中文学术期刊样式的内向刻度线，同时搭配外侧文字留白与零网格线。",
    ),
    (
        "build/r/04_generate_figures.R", 218, 242, [241],
        "图 4a 全部 22 个标签框的严格零碰撞断言", "图 4 源码", "核心",
        "脚本对图 4a 中 11 所样本高校与 11 家外环资助机构的全部 22 个文字框执行两两重叠检测与节点压盖检测，并累计碰撞次数 `n_coll`，空缺处确保零碰撞才允许输出图片的硬断言语句为：",
        "stopifnot(n_coll == 0L)",
        ["stopifnot(n_coll <= 5L)", "warning(n_coll)", "n_coll <- 0L"],
        "通过 `stopifnot(n_coll == 0L)` 在绘图阶段直接拦截任何标签重叠或压盖节点，保证放大后的同心圆网络中所有 22 个标签清晰分离。",
    ),
    (
        "build/r/04_generate_figures.R", 164, 172, [166],
        "图 4a 三层同心圆协同网络半径规划：放大外环容纳内侧资助机构标签", "图 4 源码", "核心",
        "图 4a 将 69 个行动者排布在三个同心圆上，为把最外环 11 家资助机构标签全部排布于最外圈内侧同时显著放大网络直径，脚本设置三环半径 `R_OUT`、`R_MID`、`R_IN`，空缺处的三环半径定义为：",
        "R_OUT <- 5.15; R_MID <- 2.25; R_IN <- 1.12",
        ["R_OUT <- 3.00; R_MID <- 2.00; R_IN <- 1.00", "R_OUT <- 2.25; R_MID <- 5.15; R_IN <- 1.12", "R_OUT <- 10.0; R_MID <- 8.0; R_IN <- 6.0"],
        "将最外环放大至 5.15、中环设为 2.25、内环设为 1.12，在最外圈与高校中环之间留出宽达 2.90 单位的环形走廊，使 11 家资助机构文字完全收于最外圈内侧。",
    ),
    (
        "build/r/04_generate_figures.R", 272, 290, [281, 285],
        "图 4b 涉及高校数—持续散点图：同高校数重叠标记的左右错开配置表", "图 4 源码", "核心",
        "在图 4b 中，N02、N04、N08、N10 等涉及高校数相同的行动者坐标重叠，代码通过数据框 `lp` 显式配置标记左右错开量 `ox` 及文字偏移，并由 `cc$px <- cc$unis + cc$ox` 计算横坐标。空缺处为 19 个点设置水平错开向量 `ox` 的代码为：",
        "ox = c(0, -.16, 0, .16, 0, 0, .18, .16, 0, -.16, 0, 0, 0, 0, 0, -.18, 0, 0, 0)",
        ["ox = rnorm(19, 0, 0.5)", "ox = rep(0, 19)", "ox = seq(-1, 1, length.out = 19)"],
        "精准微调 N02/N10（`-0.16`）、N04/N08（`+0.16`）、N07（`+0.18`）与经费资助（`-0.18`）的水平错开量，同时将 N07 标签移至正上方避开 x=6.5 垂直点线。",
    ),
    (
        "build/r/04_generate_figures.R", 293, 305, [296],
        "图 4b 黑白学术象限参考线：水平零线与垂直分界点线", "图 4 源码", "基础",
        "图 4b 在封闭黑框内叠加两条参考线划分象限：水平虚线标示跨年开展比例之差为 0，垂直点线将涉及 6 所及以下高校与 7 所以上高校的行动者清晰区分，空缺处绘制垂直参考点线的语句为：",
        "geom_vline(xintercept = 6.5, linetype = \"dotted\", linewidth = 0.40, colour = \"#888888\") +",
        ["geom_vline(xintercept = 3.0, linetype = \"solid\", linewidth = 1.0, colour = \"red\") +", "geom_abline(slope = 1, intercept = 0) +", "geom_hline(yintercept = 50, linetype = \"dotted\") +"],
        "以 `xintercept = 6.5` 垂直点线配合 `yintercept = 0` 水平虚线形成清晰象限结构，直观区分“高频通用载体”与“高持续依托条件”。",
    ),
    # --- 06_verify_section34.py (10 Qs) ---
    (
        "build/python/06_verify_section34.py", 37, 49, [37, 39],
        "跨平台复核容差设计：确定性指标 1e-6 精度核对", "Python 独立复核", "基础",
        "`06_verify_section34.py` 不调用 `igraph` 或 `networkx`，纯用 `numpy`/`scipy` 重算第 3、4 节全部指标并与 R 结果比对。函数 `check()` 对确定性指标设定的默认数值容差为：",
        "tol=1e-6",
        ["tol=1e-2", "tol=0.05", "tol=1e-12"],
        "所有确定性图论指标（效率、LCC、中介中心性、精确置换 p 值）均要求 Python 与 R 一致到 $10^{-6}$，随机模拟类指标另行指定合理的抽样容差。",
    ),
    (
        "build/python/06_verify_section34.py", 78, 82, [79],
        "纯 NumPy 实现持续年数加权二部投影矩阵", "Python 矩阵运算", "基础",
        "函数 `proj(B, d)` 用纯 NumPy 将二部关联矩阵 `B` 按持续年数向量 `d` 投影为加权邻接矩阵 `W`，空缺处的矩阵表达式为：",
        "W = (B.T * d) @ B",
        ["W = B @ (B.T * d)", "W = (B.T @ B) * d.mean()", "W = np.outer(d, d) @ B"],
        "`B.T` 形状为 $(V, 46)$，逐列乘以长度 46 的向量 `d` 再右乘 $(46, V)$ 矩阵 `B`，等价于 $W = B^\\top \\operatorname{diag}(d) B$，再清零对角线。",
    ),
    (
        "build/python/06_verify_section34.py", 84, 97, [89, 91],
        "不依赖图库的手写栈遍历（DFS）求最大连通子图与分支数", "图遍历算法", "基础",
        "函数 `comps(W)` 用迭代栈遍历无向邻接矩阵 `W` 识别全部连通分量，空缺处查找当前弹出节点全部相邻节点的 NumPy 语句为：",
        "np.nonzero(W[stack.pop()])[0]",
        ["np.argsort(W[stack.pop()])", "np.argmax(W[stack.pop()])", "np.unique(W[stack.pop()])"],
        "`np.nonzero(W[u])[0]` 直接返回邻接矩阵第 `u` 行所有非零边权对应的邻居下标，时间简洁且不依赖任何外部图论库。",
    ),
    (
        "build/python/06_verify_section34.py", 100, 106, [102, 105],
        "手写向量化 Floyd-Warshall 全源最短路径算法", "最短路径算法", "核心",
        "函数 `dist(W)` 先以边权倒数 `1.0 / W` 初始化距离矩阵 `D`（无边处为 `np.inf`），再通过三重逻辑的矩阵广播完成 Floyd-Warshall 动态规划松弛，空缺处的松弛更新语句为：",
        "D = np.minimum(D, D[:, [k]] + D[[k], :])",
        ["D = np.maximum(D, D[:, [k]] + D[[k], :])", "D = D @ D", "D = np.minimum(D, D[:, k] * D[k, :])"],
        "利用 NumPy 二维广播 `D[:, [k]] + D[[k], :]` 一步计算经由中转点 `k` 的全部 $(i, j)$ 路径和，仅需 69 次迭代即得精确全源最短距矩阵。",
    ),
    (
        "build/python/06_verify_section34.py", 109, 112, [111],
        "基于全源最短距矩阵一行求加权全局效率", "全局效率公式", "基础",
        "在获得全源最短距矩阵 `D` 后，`eff(W)` 将对角线设为 `np.inf` 使自身倒数为 0，空缺处返回加权全局效率的单行表达式为：",
        "float((1 / D).sum() / (len(W) * (len(W) - 1)))",
        ["float(D.sum() / (len(W) * (len(W) - 1)))", "float((1 / D).mean())", "float(1 / D.mean())"],
        "`1 / np.inf == 0.0` 自动处理非连通节点对与自身对角项，使孤立或断裂网络中不可达对贡献 0，与 Latora & Marchiori (2001) 完全等价。",
    ),
    (
        "build/python/06_verify_section34.py", 115, 130, [122, 126],
        "手写加权 Brandes 最短路径中介中心性算法", "中介中心性源码", "进阶",
        "函数 `betweenness(W)` 按距离升序统计经过节点的最短路径条数 `sigma`，再逆序回传依赖值 `delta`。判定邻居 `u` 是否为 `s` 到 `v` 最短路径直接前驱的条件为：",
        "abs(D[s, u] + 1.0 / W[u, v] - D[s, v]) < 1e-10",
        ["D[s, u] + W[u, v] == D[s, v]", "D[s, u] < D[s, v]", "W[u, v] > W[s, v]"],
        "浮点加权最短路径必须用容差 `1e-10` 判定松弛紧边 `D[s, u] + 1/W[u, v] == D[s, v]`，才能准确枚举所有等长最短路径并与 igraph 核对一致。",
    ),
    (
        "build/python/06_verify_section34.py", 132, 134, [133, 134],
        "Burt 结构洞限制度（Constraint）的矩阵幂两行实现", "结构洞公式", "核心",
        "函数 `constraint(W)` 先对邻接矩阵按行归一化得到直接投入比例矩阵 `p = W / W.sum(1, keepdims=True)`，再计算含直接与二跳间接投入的 Burt 限制度，空缺处表达式为：",
        "((p[i] + p[i] @ p)[W[i] > 0] ** 2).sum()",
        ["((p[i])[W[i] > 0] ** 2).sum()", "((p[i] @ p)[W[i] > 0]).sum()", "(1 - (p[i] ** 2).sum())"],
        "严格实现 Burt (1992) 公式 $C_i = \\sum_{j \\in N(i)} (p_{ij} + \\sum_q p_{iq} p_{qj})^2$，矩阵乘法 `p[i] @ p` 一步求得全部二跳间接路径投入和。",
    ),
    (
        "build/python/06_verify_section34.py", 137, 145, [142],
        "纯 Python 组合数 `math.comb` 重现分层精确超几何卷积检验", "分层精确检验", "进阶",
        "`strat_p(x, y, g)` 不依赖 R 的 `dhyper`，直接用 `math.comb` 计算每层超几何分布概率质量并通过 `np.convolve` 卷积合成，空缺处的单层超几何概率公式为：",
        "math.comb(K, t) * math.comb(N - K, m - t) / math.comb(N, m)",
        ["math.comb(N, t) / math.comb(K, m)", "math.comb(K, m) * math.comb(N, t) / (N * K)", "(K / N) ** t * (1 - K / N) ** (m - t)"],
        "精确超几何分布与 R 端 `strat_exact()` 数值一致到 $10^{-6}$ 以上，彻底排除了统计包实现差异导致的结论偏差。",
    ),
    (
        "build/python/06_verify_section34.py", 242, 255, [250],
        "不调用 vegan 包的纯 Python Curveball 随机化实现", "Curveball 复核", "核心",
        "为独立复核 R 的 `vegan::permatswap(..., 'curveball')`，脚本手写 Curveball 循环：每次随机抽两行 `a, b`，取出各自独有载体 `oa, ob`，空缺处将两者合并打乱并按原各自长度切回实现固定行列总和交换的代码为：",
        "rows[a], rows[b] = common | set(pool[:len(oa)]), common | set(pool[len(oa):])",
        ["rows[a], rows[b] = set(pool[:len(ob)]), set(pool[len(ob):])", "rows[a], rows[b] = common | set(oa), common | set(ob)", "rows[a], rows[b] = rows[b], rows[a]"],
        "保留交集 `common`，把并集差集 `pool = oa + ob` 随机打乱后按原长度 `len(oa)` 与 `len(ob)` 切分，天然保证两行度不变且每列总数不变。",
    ),
    (
        "build/python/06_verify_section34.py", 482, 494, [494],
        "端到端防漂移：用重算数字拼句逐条核对 manuscript_content.py 正文", "正文防漂移", "基础",
        "`06_verify_section34.py` 不仅比对 94 项数值，还将 Python 独立重算出的每个数字拼装为 53 条中文句子列表 `claims`，逐句检查是否存在于 `manuscript_content.py` 渲染的第 3–4 节正文中，若出现任意遗漏或误差则以何种状态退出：",
        "sys.exit(1 if fails or missing else 0)",
        ["sys.exit(0)", "raise Warning(\"mismatch\")", "print(\"skip\")"],
        "只要有任意一项数值不符或正文句未匹配，进程即返回非零退出码 `1`，从工程上保证正文数字与独立复核结果 100% 一致。",
    ),
]

# ==================== C03: 6 Python Data & Publishing Pipeline Scripts (22 Qs) ====================
C03_SPECS = [
    # --- 01_build_and_analyze_ant_data.py (6 Qs) ---
    (
        "build/python/01_build_and_analyze_ant_data.py", 778, 801, [784, 796],
        "46 份官方原文的自动化五维词典文本分析函数", "文本分析源码", "基础",
        "在 `01_build_and_analyze_ant_data.py` 的 `run_textual_analysis()` 中，脚本逐一读取 46 份原始网页文本，区分中英文主导语言，并按 5 类词典累计命中频次，空缺处的命中统计语句为：",
        "hits = sum(low.count(kw.lower()) for kw in kws)",
        ["hits = len(set(low.split()) & set(kws))", "hits = int(any(kw in low for kw in kws))", "hits = len(re.findall(r\"[0-9]+\", low))"],
        "对 5 类维度（人类组织、非人技术、互动体验、跨法域、跨年延续）的中英文词表统一小写后累计频次，导出 `04_textual_analysis_keywords.csv`。",
    ),
    (
        "build/python/01_build_and_analyze_ant_data.py", 812, 818, [814, 815, 816],
        "ordered_subgraph() 固定子图节点插入顺序的工程目的", "可重复性设计", "基础",
        "构建去非人纯人类网络与去人类纯非人网络时，脚本没有直接调用无序集合切片，而是编写了 `ordered_subgraph(G, keep)`，空缺处代码按原图次序复制节点与连边，以防止哪一算法因节点遍历次序波动而改变结果：",
        "H.add_nodes_from((n, d) for n, d in G.nodes(data=True) if n in keep)",
        ["H.add_nodes_from(sorted(keep, reverse=True))", "H.add_nodes_from(list(set(keep)))", "H = G.copy()"],
        "注释明确写出“按原图次序复制子图，使 Louvain 结果不随运行变化”，体现严谨的确定性复现设计。",
    ),
    (
        "build/python/01_build_and_analyze_ant_data.py", 895, 921, [908, 909, 910],
        "跨法域人—人连边的三法域归并判定规则", "跨法域编码", "核心",
        "在 `build_networks()` 生成每条连边的 `cross_jurisdiction` 字段时，脚本仅对“人—人”连边判断两端行动者是否属于不同法域，并将“广东”与“内地/国家”归入同一法域，空缺处的归并函数为：",
        "return \"内地\" if r in (\"广东\", \"内地/国家\") else r",
        ["return \"香港\" if r == \"澳门\" else r", "return \"大湾区\" if r in (\"广东\", \"香港\", \"澳门\") else r", "return r.split(\"/\")[0]"],
        "将广东省与国家级内地机构统一映射为“内地”，从而避免把“广东高校—教育部”误计为粤港澳跨法域连边。",
    ),
    (
        "build/python/01_build_and_analyze_ant_data.py", 929, 942, [936, 938],
        "NetworkX 加权全局效率中的 Dijkstra 单源最短路调用", "图指标实现", "基础",
        "`weighted_global_efficiency()` 支持无权与持续年数加权两种模式，当传入 `dist_attr='dist_years'` 时调用 NetworkX 的哪一最短路函数计算加权距离：",
        "nx.single_source_dijkstra_path_length(G, s, weight=dist_attr)",
        ["nx.single_source_shortest_path_length(G, s)", "nx.bellman_ford_path_length(G, s)", "nx.all_simple_paths(G, s, t)"],
        "因为边长 `dist_years = 1.0 / wy` 恒为正实数，调用 Dijkstra 单源最短路即可高效精确求得加权最短距离。",
    ),
    (
        "build/python/01_build_and_analyze_ant_data.py", 973, 982, [975, 976],
        "NetworkX 端 Louvain 社区划分与加权模块度计算", "社区检测源码", "基础",
        "在 `compute_graph_metrics()` 中，脚本在边数 `m > 0` 时调用 NetworkX 内置社区发现函数并以 `seed=2026` 固定随机性，空缺处的调用为：",
        "comms = nx.community.louvain_communities(G, weight=w_attr, seed=2026)",
        ["comms = nx.community.girvan_newman(G)", "comms = nx.community.greedy_modularity_communities(G)", "comms = nx.community.k_clique_communities(G, 3)"],
        "与 R 端 `02_network_analysis.R` 同样以 `seed=2026` 与持续年数权重运行 Louvain 模块度检验，便于双平台互相核对。",
    ),
    (
        "build/python/01_build_and_analyze_ant_data.py", 1019, 1024, [1023],
        "香农多样性指数（Shannon Diversity）在载体谱系分析中的实现", "信息熵实现", "基础",
        "函数 `shannon_diversity(counts)` 用自然对数计算不同高校或群组在非人载体分布上的多样性，空缺处的香农熵公式为：",
        "-sum((c / tot) * math.log(c / tot) for c in counts.values() if c > 0)",
        ["sum((c / tot) ** 2 for c in counts.values())", "max(counts.values()) / tot", "math.log(len(counts))"],
        "严格遵循香农信息熵定义 $H = -\\sum p_i \\ln p_i$，仅对频次大于 0 的类别求和避免 `log(0)` 异常。",
    ),
    # --- manuscript_content.py (4 Qs) ---
    (
        "build/python/manuscript_content.py", 15, 22, [17, 18, 19],
        "三稿零手工录入架构：正文模块直接读取 R 计算输出 JSON 与 CSV", "数据驱动写作", "基础",
        "`manuscript_content.py` 头部声明第 3、4 节与图表中的全部数值均由 `03_translation_synergy_analysis.R` 产出，不在正文中手敲数字。空缺处加载统计主文件的代码为：",
        "R = json.loads((_S34 / \"results_section34.json\").read_text(encoding=\"utf-8\"))",
        ["R = json.loads((_S34 / \"manual_numbers.json\").read_text(encoding=\"utf-8\"))", "R = {}", "R = pd.read_excel(\"results.xlsx\")"],
        "正文全部 f-string 直接插值 `R[...]` 与 `SC[...]`，从根源上杜绝“正文数字与表格/图表数字打架”的常见稿件缺陷。",
    ),
    (
        "build/python/manuscript_content.py", 48, 60, [57, 58],
        "正文加载前内置断言：自动验证单项目 P23 与通用载体移除的效率跌幅", "断言防错", "核心",
        "`manuscript_content.py` 在导入阶段就执行多项统计断言（`assert`），并实时计算移除三类通用载体（`DROP_GEN`）与移除 P23（`DROP_P23`）的加权效率降幅，空缺处 `DROP_P23` 的基准分母情景名是：",
        "SC[\"去除非人行动者\"][\"effw\"]",
        ["SC[\"完整人—物网络\"][\"effw\"]", "SC[\"去除人类行动者\"][\"effw\"]", "SC[\"多年项目人网\"][\"effw\"]"],
        "移除 P23 是在纯人类网络（去除非人行动者）中进行的，因此相对 `SC['去除非人行动者']['effw']`（0.611）计算效率跌幅 49.1%。",
    ),
    (
        "build/python/manuscript_content.py", 455, 468, [459],
        "结构化图块中的 `word_move` 排版位移指令", "双稿协同排版", "基础",
        "在 LaTeX 中图表通过浮动体自动定位，而 Word 稿需避免图表跨页截断段落。`manuscript_content.py` 在图 4（`fig3_synergy_network.png`）块上配置了哪一控制键，指示 Word 构建器微调块顺序：",
        "\"word_move\": 3,",
        ["\"latex_skip\": True,", "\"page_break\": True,", "\"hide_in_word\": True,"],
        "通过 `word_move: 3` 让 `04_build_latex_and_word.py` 的 `word_order()` 在单栏 Word 中将图与对应解读段落紧邻排布，而不影响 LaTeX 浮动流。",
    ),
    (
        "build/python/manuscript_content.py", 525, 535, [529],
        "第 5 章优化路径沿用原稿正文并用黄色高亮标记改动处", "章节架构", "基础",
        "依据沿用原稿第 5 章框架并对需适配 11 校 46 项之处加黄色高亮的要求，`manuscript_content.py` 第 529 行注册的一级标题块为：",
        "{\"type\": \"section\", \"num\": \"5\", \"title\": \"科技传播行动者网络的优化路径\"}",
        ["{\"type\": \"subsection\", \"num\": \"5.1\", \"title\": \"政策建议\"}", "{\"type\": \"para\", \"text\": \"待补充\"}", "{\"type\": \"appendix_heading\", \"title\": \"第5章\"}"],
        "第 5 章沿用原稿制度协同、主体协同、资源与评价协同三小节结构，改动句段以 `[[HL:...]]` 标记在 LaTeX、报告和 Word 中统一渲染黄色高亮。",
    ),
    # --- manuscript_refs_and_tables.py (3 Qs) ---
    (
        "build/python/manuscript_refs_and_tables.py", 22, 84, [64, 69, 74],
        "14 篇核心文献注册表 `REF_DB` 的方法论与理论文献键名", "文献信源", "基础",
        "`manuscript_refs_and_tables.py` 中的 `REF_DB` 严格 1 对 1 映射 `reference/core/` 中的浏览器归档 PDF，新版引入的二部投影与多重比较校正方法文献键为：",
        "\"neal2022\"",
        ["\"newman2004\"", "\"blondel2008\"", "\"uzzi2013\""],
        "`REF_DB` 注册全部 14 篇核心文献，包含 `neal2022`（二部投影与多重比较校正）、`strona2014`（Curveball 零模型）与 `latour1990`（技术即持久社会），每篇均配有归档 PDF 与高亮图键 `ev_*`。",
    ),
    (
        "build/python/manuscript_refs_and_tables.py", 306, 320, [312],
        "表 9 情景指标动态读取 `network_scenarios.csv` 的数值格式化规则", "动态制表", "基础",
        "`build_all_tables()` 读取 R 脚本生成的 `network_scenarios.csv` 组装表 9，其中节点数与连边数合并为一列，平均通达水平与模块度 Q 均保留几位小数：",
        "f\"{float(r['effw']):.3f}\", f\"{float(r['Q']):.3f}\"",
        ["f\"{float(r['effw']):.1f}\", f\"{float(r['Q']):.1f}\"", "f\"{float(r['effw']):.4f}\", f\"{float(r['Q']):.4f}\"", "str(int(r['effw'])), str(int(r['Q']))"],
        "表 9 统一将最大连通子图占比保留 1 位小数（`%.1f`）、平均通达水平与模块度 Q 保留 3 位小数（`%.3f`），与第 4 节正文完全一致。",
    ),
    (
        "build/python/manuscript_refs_and_tables.py", 378, 392, [382],
        "表 8 典型项目双重转译过程四案例对比表的动态配置", "动态制表", "基础",
        "`build_all_tables()` 融合原稿典型案例对比框架并补充 P23 跨地区科考船研学项目，组装 `tables[\"T_CASE\"]`（表 8），其正式表题为：",
        "典型高校科技传播项目的双重转译过程",
        ["粤港澳大湾区高校科技传播政策文本清单", "46项科技传播项目经费金额排序表", "11所高校非人载体单年频次分布表"],
        "`tables[\"T_CASE\"]` 将澳门科普卫星 P18、粤港科创工作坊 P03、机械花 STEAM P15 与科考船研学 P23 四类典型项目的关系转译与知识转译并列呈现。",
    ),
    # --- 04_build_latex_and_word.py (4 Qs) ---
    (
        "build/python/04_build_latex_and_word.py", 61, 73, [69],
        "Word 上标引文连续序号折叠算法 `format_num_ranges()`", "引文排版", "基础",
        "为符合中文期刊连续引用自动合并为 `[1-3]`、相邻两篇保持 `[1,2]` 的规范，`format_num_ranges()` 在连续区间结束时判断起止跨度，空缺处的条件表达式为：",
        "f\"{start}-{prev}\" if prev - start >= 2 else (f\"{start},{prev}\" if prev == start + 1 else f\"{start}\")",
        ["f\"{start}-{prev}\" if prev > start else f\"{start}\"", "f\"{start},{prev}\" if prev - start >= 2 else f\"{start}\"", "f\"{start}..{prev}\""],
        "当连续编号跨度达到 3 篇及以上（`prev - start >= 2`）时合并为连字符区间，相邻 2 篇用逗号分隔，单篇输出单个数字。",
    ),
    (
        "build/python/04_build_latex_and_word.py", 96, 110, [98],
        "三稿发布前的自动写作规范守门器 `run_quality_audits()`", "质量守门源码", "核心",
        "脚本在生成 LaTeX 与 Word 前扫描全部标题、摘要、正文与图表注，利用两条正则表达式自动排查禁止标点与禁用表述（含不规范的“人—物”连字符写法），空缺处的正则 `defensive_re` 为：",
        "re.compile(r\"而非|不是[^。；，]{0,20}而是|并非|并不是|基线|擅长|人[—\\-–]物\")",
        ["re.compile(r\"但是|然而|因此|所以\")", "re.compile(r\"[A-Za-z]+\")", "re.compile(r\"[0-9]+\\.[0-9]+\")"],
        "`strict=True` 时若命中任何违规括号、禁用词、未引用文献或缺失 PDF 均立即中止构建，保障成稿用语严谨统一。",
    ),
    (
        "build/python/04_build_latex_and_word.py", 155, 165, [160],
        "LaTeX 转义与统计量斜体 p 自动排版规则", "LaTeX 排版", "基础",
        "`tex_escape()` 在转义特殊字符与数学符号后，使用预编译正则 `P_RE` 将正文中的统计量 `p` 自动转换为规范斜体，空缺处的替换语句为：",
        "P_RE.sub(r\"\\\\textit{p}\", s)",
        ["s.replace(\"p\", r\"\\textit{p}\")", "P_RE.sub(r\"\\\\textbf{p}\", s)", "P_RE.sub(r\"$P$\", s)"],
        "使用前瞻后顾正则 `(?<![A-Za-z\\\\])p(?=[=<值])` 只匹配独立统计量 p，不会误伤英文单词或 LaTeX 命令中的字母 p。",
    ),
    (
        "build/python/04_build_latex_and_word.py", 256, 269, [263],
        "单栏原稿版式中附表 A1 跨页 longtable 的防溢出列宽预算", "附表排版", "基础",
        "在沿用原稿 A4 单栏 3.17 cm 左右页边距的排版下，可用版心宽度为 14.66 cm，扣除 7 列间隔后 `make_tex_appendix_longtable()` 按比例分配列宽，空缺处的纯列宽预算表达式为：",
        "widths_cm = [round(13.55 * w, 2) for w in tbl[\"widths\"]]",
        ["widths_cm = [round(18.0 * w, 2) for w in tbl[\"widths\"]]", "widths_cm = [2.5 for _ in tbl[\"widths\"]]", "widths_cm = [round(10.0 * w, 2) for w in tbl[\"widths\"]]"],
        "将纯列宽总预算精确控制在 13.55 cm 并配合 2.2 pt 列内边距，确保 46 行跨页长表完整对齐左右页边距且没有任何行溢出。",
    ),
    # --- 05_build_highlighted_report.py (2 Qs) ---
    (
        "build/python/05_build_highlighted_report.py", 42, 55, [43, 47],
        "报告文献图注自动截取精确引用子句的函数", "报告构建源码", "基础",
        "为让研究报告中每张文献高亮截图下方准确显示对应正文原句，`extract_body_quote_for_key()` 按中文句号与分号拆分段落，再搜索精确引文键，空缺处的子句切分正则为：",
        "re.split(r\"(?<=[。；])\", raw_para_text)",
        ["re.split(r\"[，、]\", raw_para_text)", "raw_para_text.split(\" \")", "re.findall(r\"\\[@[^\\]]+\\]\", raw_para_text)"],
        "使用正后行断言 `(?<=[。；])` 保留句末标点并定位包含 `@key` 的完整子句，再清除 `[@...]` 标记形成干净引文图注。",
    ),
    (
        "build/python/05_build_highlighted_report.py", 200, 222, [211],
        "同一文献按术语与语境精确匹配不同高亮截图的解析函数", "分节映射", "核心",
        "同一篇原典在引言、方法与第 3–4 节支撑不同术语与论点（如 `neal2022` 同时支撑二部投影、高网络密度、连通分支与多重比较校正）。`05_build_highlighted_report.py` 定义了 `resolve_evid_key()` 按段落语境自动分流对应的高亮截图，空缺处当段落出现“高网络密度”或“高密度”时返回哪张截图键：",
        "return \"ev_neal2022_density\"",
        ["return \"ev_neal2022\"", "return \"ev_neal2022_comp\"", "return \"ev_neal2022_mtc\""],
        "`resolve_evid_key()` 确保 14 篇核心文献的全部 24 张高亮截图精准一一嵌入报告对应段落，且脚本末尾断言无一遗漏。",
    ),
    # --- 05a_crop_evidence_and_terms.py (3 Qs) ---
    (
        "build/python/05a_crop_evidence_and_terms.py", 477, 492, [480],
        "多模式高亮裁切规范 `EVIDENCE_SPEC` 对文字层与纯扫描 PDF 的统一支持", "高亮裁切源码", "核心",
        "`05a_crop_evidence_and_terms.py` 的 `EVIDENCE_SPEC` 对数字文字层 PDF 采用起止短语精确匹配，对无文字层扫描件按页面比例指定 `scan_page + rows`。空缺处采用 `scan_page + rows` 的经典文献截图键为：",
        "\"ev_latour1990\"",
        ["\"ev_strona2014\"", "\"ev_neal2022_mtc\"", "\"ev_aka2025_tr\""],
        "`ev_callon1986_ev`、`ev_callon1986_tr` 与 `ev_latour1990` 均为扫描件，通过逐行像素标定精确绘出多行黄色高亮带。",
    ),
    (
        "build/python/05a_crop_evidence_and_terms.py", 155, 168, [166],
        "半透明黄色高亮叠加而不遮挡原文黑色文字的合成方式", "图像合成", "基础",
        "`apply_pil_yellow_highlights()` 在独立透明 `RGBA` 图层上为合并后的同行矩形填充半透明黄色 `(255, 236, 40, 115)`，空缺处将该高亮层与原稿页面图像安全合成的 PIL 函数为：",
        "Image.alpha_composite(base, overlay).convert(\"RGB\")",
        ["Image.blend(base, overlay, 0.5)", "base.paste(overlay)", "ImageChops.difference(base, overlay)"],
        "`Image.alpha_composite` 按 alpha 通道正确混合半透明荧光笔效果，既清晰标出引句又保持原文黑色字迹 100% 锐利可读。",
    ),
    (
        "build/python/05a_crop_evidence_and_terms.py", 118, 136, [123],
        "防止裁切边缘出现“半行断字”的文本行边界对齐算法", "防断字算法", "进阶",
        "`snap_clip_clean()` 通过 `page.get_text('dict')` 提取页面全部文本行纵坐标，并将上裁切边界 `new_y0` 自动对齐到上一行底边 `prev_bot` 与保留首行顶边 `top_text` 之间的纯白行隙中点，空缺处更新 `new_y0` 的语句为：",
        "new_y0 = max(new_y0, (prev_bot + top_text) / 2.0)",
        ["new_y0 = min(prev_bot, top_text)", "new_y0 = top_text + 10.0", "new_y0 = prev_bot - 20.0"],
        "将上下切线精准置于前一行底边与后一行顶边的几何中点，确保所有数字版文献截图上下边缘均不切字。",
    ),
]

CODE_QUESTIONS = (
    _build_code_questions(11, "C01", C01_SPECS)
    + _build_code_questions(12, "C02", C02_SPECS)
    + _build_code_questions(13, "C03", C03_SPECS)
)
