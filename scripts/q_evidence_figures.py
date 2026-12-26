# -*- coding: utf-8 -*-
"""
V11: 报告全部 16 张文献原文高亮佐证图读图挖空卷（共 16 题）。
将 manuscript_report.pdf 内嵌的全部 16 张本地文献原文高亮裁切图（ev_*.png，含 4 张术语依据高亮图）
逐一直接嵌入题干 stemImages，确保论文与报告中的每一张有效图片（6 表 + 4 图 + 16 证据图 = 26/26）均设置题目。
"""

import hashlib

EVIDENCE_FIGURE_PAPERS = [
    {
        "id": 11,
        "code": "V11",
        "group": "manuscript",
        "track": "文献高亮图挖空",
        "title": "报告全部 24 张文献原文高亮截图读图挖空卷",
        "subtitle": "每题题干直接内嵌报告版全部 24 张核心文献黄色高亮原图，逐一核对正文论断与原典依据",
        "authors": "新版高亮研究报告 35 页 · 14 篇核心文献",
        "venue": "24 张文献高亮原图 · 24 题全覆盖",
        "docCode": "M_REPORT",
        "themeTag": "术语溯源与原图判读",
    }
]

# Each entry: (ev_png, ref_doc_code, ref_page, title, module_tag, difficulty, stem, blank, distractors, explanation, ref_anchors, ref_quote, scan_box)
V11_SPECS = [
    (
        "ev_li2024.png", "R01", 1,
        "读佐证图 ev_li2024：大湾区科普资源共建共享的联盟载体",
        "术语佐证 · R01", "基础",
        "阅读题干所附文献 [1] 原文高亮截图 `ev_li2024.png`，作者探讨粤港澳大湾区科普资源共建共享实践时，以哪一跨区域行业联合组织作为核心合作载体？请填入空缺处：【 ______ 】。",
        "粤港澳大湾区科技馆联盟",
        ["粤港澳大湾区高校联合实验室联盟", "珠三角青少年编程竞赛协会", "广东省自然科学基金评审委员会"],
        "截图黄色高亮清晰标出“粤港澳大湾区科技馆联盟”与“共建共享”，直接支撑引言与第 1.1 节关于大湾区科普资源共建共享的论述。",
        ["粤港澳大湾区科技馆联盟", "共建共享"],
        "依托粤港澳大湾区科技馆联盟推进区域科普资源共建共享。",
        None,
    ),
    (
        "ev_qiu2024.png", "R02", 1,
        "读佐证图 ev_qiu2024：科技馆大科普协同创新的主体架构",
        "术语佐证 · R02", "基础",
        "阅读题干所附文献 [2] 原文高亮截图 `ev_qiu2024.png`，广东科学中心大科普协同创新实践提出的多元主体五位一体协作架构为 【 ______ 】。",
        "政产学研用",
        ["党政军民学", "产学研金服", "校企社媒家"],
        "截图高亮“政产学研用”与“协同创新”，作为正文引言与第 1.1 节多主体协同创新术语的直接原文依据。",
        ["政产学研用", "协同创新"],
        "“政产学研用”五位一体的科技馆大科普协同创新实践。",
        None,
    ),
    (
        "ev_lu2022.png", "R03", 1,
        "读佐证图 ev_lu2022：现代科技馆体系建设的核心路径",
        "术语佐证 · R03", "基础",
        "阅读题干所附文献 [3] 原文高亮截图 `ev_lu2022.png`，现代科技馆体系建设强调通过联合社会力量与推进 【 ______ 】 提升区域科学传播供给质量。",
        "高质量展览创新",
        ["纯线上短视频引流", "商业门票阶梯涨价", "封闭式学术期刊发行"],
        "截图高亮“联合社会力量”与“高质量展览创新”，直接佐证正文关于区域高质量展览研发与社会力量协作的表述。",
        ["高质量展览创新", "联合社会力量"],
        "联合社会力量开展高质量展览创新，助力现代科技馆体系建设。",
        None,
    ),
    (
        "ev_zhangn2023.png", "R04", 1,
        "读佐证图 ev_zhangn2023：大科普生态系统构建与传播方式升级",
        "术语佐证 · R04", "基础",
        "阅读题干所附文献 [4] 原文高亮截图 `ev_zhangn2023.png`，文献围绕广东科学中心创新实践系统探讨了“大科普生态”构建模式，并突出依托 【 ______ 】 拓展传播覆盖范围。",
        "数字化传播",
        ["纸质墙报张贴", "单向广播宣讲", "封闭纸本邮寄"],
        "截图高亮“大科普生态”与“数字化传播”，直接佐证引言与第 1.1 节关于大科普生态系统与数字化传播的术语使用。",
        ["大科普生态", "数字化传播"],
        "构建大科普生态系统并依托数字化传播拓展科学普及覆盖。",
        None,
    ),
    (
        "ev_deng2016.png", "R05", 1,
        "读佐证图 ev_deng2016：广州大学城青年群体科普调查对象",
        "术语佐证 · R05", "基础",
        "阅读题干所附文献 [5] 原文高亮截图 `ev_deng2016.png`，该实证调查围绕广州大学城青年学生的科学认知态度与哪一具体领域的科普偏好展开分析？空缺处为 【 ______ 】。",
        "核电科普",
        ["深海探测科普", "人工智能芯片科普", "基因编辑农业科普"],
        "截图高亮“受访学生”与“核电科普”，对应正文引言与第 1.1 节关于广州大学城青年学生科普认知与偏好的实证文献依据。",
        ["核电科普", "受访学生"],
        "基于广州大学城受访学生调查分析青年群体的核电认知态度与核电科普偏好。",
        None,
    ),
    (
        "ev_aka2025.png", "R06", 2,
        "读佐证图 ev_aka2025：行动者网络理论的异质性与对称性核心原则",
        "术语佐证 · R06", "核心",
        "阅读题干所附文献 [6] Aka (2025) 第 2 页高亮截图 `ev_aka2025.png`，行动者网络理论将人类与非人一并视为行动者，其赖以建立的两项核心分析原则为 【 ______ 】。",
        "异质性与对称性（heterogeneity and symmetry）",
        ["层级性与中心化（hierarchy and centralization）", "同质性与线性因果（homogeneity and linearity）", "市场化与效率优先（marketization and efficiency）"],
        "截图清晰高亮 `How do humans and nonhumans` 与 `heterogeneity and symmetry`，直接作证正文引言与第 1.2 节的异质性、对称性及人类/非人行动者术语。",
        ["How do humans and nonhumans", "heterogeneity and"],
        "ANT is based on the principle of the actants' heterogeneity and symmetry.",
        None,
    ),
    (
        "ev_aka2025_tr.png", "R06", 2,
        "读佐证图 ev_aka2025_tr：转译四阶段及表征转换与联结位移双侧面",
        "术语佐证 · R06", "核心",
        "阅读题干所附文献 [6] Aka (2025) 第 2 页扩展高亮截图 `ev_aka2025_tr.png`，转译被界定为包含问题呈现、利益赋予、成员征召与组织动员四个阶段的动态调适过程，同时表现为行动者的 【 ______ 】 与联结位移（displacement）。",
        "表征转换（transformation of the representations）",
        ["财政预算审批（fiscal budget approval）", "物理尺寸缩放（physical scaling）", "随机抽样重排（random resampling）"],
        "扩展后的 `ev_aka2025_tr.png` 同时高亮转译四阶段以及 `transformation of the representations` 与 `displacement (associations, dissociations)`，成为正文拆分关系转译与知识转译的直接文献依据。",
        ["four-stage adaptation process", "transformation of the"],
        "Translation is a four-stage adaptation process that consists of problematization, interessement, enrollment, and mobilization... transformation of the representations and displacement of actants.",
        None,
    ),
    (
        "ev_callon1986_ev.png", "R07", 2,
        "读佐证图 ev_callon1986_ev：电动车案例中的异质行动者世界",
        "术语佐证 · R07", "基础",
        "阅读题干所附文献 [7] Callon (1986) 第 2 页扫描高亮截图 `ev_callon1986_ev.png`，在法国电力公司电动车案例中，行动者世界不仅包含工程师、企业与政府部委，还将 【 ______ 】 等非人技术组件纳入同一网络。",
        "燃料电池、电极、催化剂与电子元件等非人技术组件",
        ["仅限法国能源部官员与大学教授", "仅限城市道路交通法规条文", "仅限汽车经销商与新闻记者"],
        "截图高亮 Callon 1986 开篇案例段落，证明人类组织与非人技术组件共同构成行动者网络。",
        [],
        "Callon (1986) electric vehicle actor-world integrating human organizations and nonhuman technical components.",
        (0.05, 0.14, 0.95, 0.62, 0.10, 0.27, 0.90, 0.44),
    ),
    (
        "ev_callon1986_tr.png", "R07", 7,
        "读佐证图 ev_callon1986_tr：Callon 原典中转译机制的联结作用",
        "术语佐证 · R07", "核心",
        "阅读题干所附文献 [7] Callon (1986) 第 7 页扫描高亮截图 `ev_callon1986_tr.png`，该页原文核心阐释了在行动者网络中如何经由 【 ______ 】 将原本分散的异质要素征召、简化并并置为协调一致的行动整体。",
        "转译（translation）",
        ["回归估计（regression）", "财政转移支付（fiscal transfer）", "单向扩散（one-way diffusion）"],
        "截图精准高亮第 7 页关于转译将分散行动者征召联结进同一项目的核心句子，直接支撑第 1.2 节与第 3 节导语。",
        [],
        "Callon (1986) p.7 translation mechanism recruiting and aligning heterogeneous actors into a unified project network.",
        (0.155, 0.2665, 0.535, 0.580, 0.1659, 0.5210, 0.5298, 0.5669),
    ),
    (
        "ev_latour1990.png", "R08", 1,
        "读佐证图 ev_latour1990：非人行动者维系社会持久性的首页原话",
        "术语佐证 · R08", "核心",
        "阅读题干所附文献 [10] Latour (1990) 第 1 页高亮截图 `ev_latour1990.png`，文中明确指出不能只停留在纯社会关系之中，必须把社会关系编织进包含 【 ______ 】 的网络织体，才能使社会作为持久整体维系。",
        "非人行动者（non-human actants）",
        ["口头倡议与道德劝说", "单一年度活动报道", "抽象数学概率分布"],
        "高亮行精确对应主论文第 4.2 节引述：“拉图尔提出，非人行动者使社会得以作为持久的整体维系。”",
        [],
        "weave them into a fabric that includes non-human actants, actants that offer the possibility of holding society together as a durable whole.",
        (0.055, 0.47, 0.430, 0.905, 0.0635, 0.5880, 0.4125, 0.6275),
    ),
    (
        "ev_strona2014.png", "R09", 1,
        "读佐证图 ev_strona2014：Curveball 固定行列总数无偏随机化",
        "术语佐证 · R09", "核心",
        "阅读题干所附文献 [9] Strona et al. (2014) 第 1 页高亮截图 `ev_strona2014.png`，作者提出 Curveball 算法用于在不改变 【 ______ 】 的前提下重组二值存在—缺失矩阵，并从全部可行矩阵集合中均匀抽样。",
        "行总和与列总和（row and column totals）",
        ["节点空间坐标与欧氏距离", "连边持续年数与财务金额", "主成分载荷与特征向量"],
        "截图精准高亮 Curveball 算法定义与固定行列总数均匀抽样条件，直接佐证第 3 节导语与第 3.2 节的 1 万次随机矩阵对照。",
        ["how to recombine presence-absence matrices", "Curveball algorithm"],
        "how to recombine presence-absence matrices without altering row and column totals... Here we introduce the Curveball algorithm.",
        None,
    ),
    (
        "ev_strona2014_mod.png", "R09", 2,
        "读佐证图 ev_strona2014_mod：二值矩阵共现、模块度定义与随机零模型",
        "术语佐证 · R09", "核心",
        "阅读题干所附文献 [9] Strona et al. (2014) 第 2 页新增术语高亮截图 `ev_strona2014_mod.png`，原文将“模块度（modularity）”明确界定为密集连接、互不重叠的子集之 【 ______ 】，并指出需将观测矩阵与随机生成的矩阵（零模型）对比以评估偶然概率。",
        "非随机出现（non-random occurrence）",
        ["完全均匀分布（uniform appearance）", "人工主观排序（subjective ordering）", "孤立单点聚合（isolated aggregation）"],
        "新增的 `ev_strona2014_mod.png` 一次性为正文中的“二值矩阵”“共现”“模块度”与“随机矩阵对照”四项术语提供原典定义高亮佐证。",
        ["presence-absence (1-0) matrices", "Species co-occurrence, nestedness and modularity"],
        "Species co-occurrence, nestedness and modularity (that is, the non-random occurrence of densely connected, non-overlapping species subsets)... randomly generated matrices (null models).",
        None,
    ),
    (
        "ev_neal2022.png", "R10", 7,
        "读佐证图 ev_neal2022：二部关系投影为何易将偶然共现误判为强关联",
        "术语佐证 · R10", "核心",
        "阅读题干所附文献 [8] Neal (2022) 第 7 页高亮截图 `ev_neal2022.png`，作者以作者—论文二部网为例说明：若两位作者各自发文很多，或单篇论文包含极多作者，那么观察到二者出现在同一作者名单中很可能只是 【 ______ 】，并不特别值得注意。",
        "纯粹出于偶然（just by chance）",
        ["必然存在跨学科突破（guaranteed breakthrough）", "证明二者存在行政隶属（administrative subordination）", "意味着网络完全无权（unweighted network）"],
        "截图高亮两句核心直觉，直接佐证正文第 3 节导语“载体共现由项目与载体的二部关系投影得到，连边多少受项目与载体出现次数影响”。",
        ["if two authors each wrote many papers", "if a paper has many authors"],
        "if two authors each wrote many papers, it is likely they would have co-authored a few just by chance; if a paper has many authors, then observing that two people are both on the author list is not particularly noteworthy.",
        None,
    ),
    (
        "ev_neal2022_density.png", "R10", 6,
        "读佐证图 ev_neal2022_density：加权原始网络高密度如何遮蔽真实结构",
        "术语佐证 · R10", "核心",
        "阅读题干所附文献 [8] Neal (2022) 第 6 页新增术语高亮截图 `ev_neal2022_density.png`，作者在展示加权原始网络（weighted original network）时明确指出，网络过高的 【 ______ 】 会遮蔽任何特定内部结构。",
        "网络密度（high density）",
        ["节点编号顺序（node indexing）", "绘图分辨率（image resolution）", "字体大小（font size）"],
        "新增的 `ev_neal2022_density.png` 直接高亮 `The weighted original network` 与 `network’s high density obscures any particular structure`，精准佐证正文“加权网络”“网络密度”术语及第 3.2 节“高网络密度容易遮蔽真实结构”的核心判断。",
        ["The weighted original network", "obscures any particular structure"],
        "The weighted original network is shown in the left panel of Fig 3, which highlights that the network's high density obscures any particular structure.",
        None,
    ),
    (
        "ev_neal2022_comp.png", "R10", 11,
        "读佐证图 ev_neal2022_comp：连通分支与模块度 Q 的联合判读依据",
        "术语佐证 · R10", "核心",
        "阅读题干所附文献 [8] Neal (2022) 第 11 页新增术语高亮截图 `ev_neal2022_comp.png`，作者同时采用单个 【 ______ 】（connected component）来刻画整体连通状态，并以较高的模块度 `Q = 0.47` 印证网络内部的阵营分组结构。",
        "连通分支（connected component）",
        ["回归斜率（regression slope）", "样本均值（sample mean）", "时间滞后阶数（lag order）"],
        "新增的 `ev_neal2022_comp.png` 高亮 `connected component` 与 `modularity (Q = 0.47)`，为正文第 1.3、2.2 与 4.1 节同时使用“连通分支 / 最大连通子图”和“模块度 Q”提供直接原典依据。",
        ["all the Senators are connected in a single", "modularity (Q = 0.47)"],
        "all the Senators are connected in a single component. Moreover, this connected component clearly illustrates the known partisan polarization of the US Senate, which is confirmed by the network's high modularity (Q = 0.47).",
        None,
    ),
    (
        "ev_neal2022_mtc.png", "R10", 19,
        "读佐证图 ev_neal2022_mtc：多重比较校正如何控制反复检验的错误膨胀",
        "术语佐证 · R10", "核心",
        "阅读题干所附文献 [8] Neal (2022) 第 19 页新增术语高亮截图 `ev_neal2022_mtc.png`，作者指出在同时检验多条连边或多项条件时，必须对计算得到的 p 值执行 【 ______ 】（MTC），以控制多次统计检验引发的假阳性错误膨胀。",
        "多重比较校正（Multiple Test Correction）",
        ["主成分降维（Principal Component Analysis）", "层次聚类（Hierarchical Clustering）", "缺失值插补（Missing Data Imputation）"],
        "新增的 `ev_neal2022_mtc.png` 清晰高亮 `Correcting p-values` 与 `Performing a Multiple Test Correction (MTC), which involves adjusting the computed p-values, is necessary to control for this error inflation.`，为正文第 4.2 节与图 1 注使用“多重比较校正”和“校正后”提供直接原典依据。",
        ["Performing a Multiple Test Correction", "control for this error inflation"],
        "Performing a Multiple Test Correction (MTC), which involves adjusting the computed p-values, is necessary to control for this error inflation.",
        None,
    ),
    (
        "ev_ye2020.png", "R14", 1,
        "读高亮图 ev_ye2020：粤港澳大湾区创新要素集聚与跨制度协同障碍",
        "文献依据 · R14", "基础",
        "阅读题干所附叶玉瑶等（2020）首页摘要高亮截图 `ev_ye2020.png`，文章指出受粤港澳一体化制度障碍和区域内部差距影响，大湾区创新发展仍面临 【 ______ 】、创新要素流动不畅与体制机制转换对接困难等现实挑战。",
        "创新要素聚而不联",
        ["科研院校数量严重短缺", "制造业基础全面萎缩", "市场对创新需求持续下降"],
        "截图高亮摘要核心两句，直接支撑引言关于粤港澳大湾区高校科研资源密集并面临跨机构、跨区域协同需求的论述。",
        ["创新要素聚而不联", "体制机制转换对接困难"],
        "由于粤港澳一体化的制度障碍以及巨大的区域内部差距，粤港澳大湾区的创新发展还存在创新要素聚而不联、创新要素流动不畅、体制机制转换对接困难等现实挑战。",
        None,
    ),
    (
        "ev_li2024_venue.png", "R01", 1,
        "读高亮图 ev_li2024_venue：粤港澳大湾区科普场馆建设发展分析",
        "文献依据 · R01", "基础",
        "阅读题干所附李邱荔（2024）首页摘要高亮截图 `ev_li2024_venue.png`，作者通过对粤港澳大湾区 【 ______ 】 的梳理分析，结合区域科技馆协同创新实践探讨科普资源共建共享所取得的社会效益。",
        "科普场馆建设发展",
        ["中小学升学考试政策", "高校科研经费审计制度", "商业影院票房分布格局"],
        "截图高亮完整摘要，直接支撑第 1.1 节关于粤港澳大湾区科普场馆建设的文献脉络。",
        ["本文通过对粤港澳大湾区", "科普场馆"],
        "本文通过对粤港澳大湾区科普场馆建设发展及区域科技馆协同创新实践的分析，探讨科普资源共建共享取得的社会效益。",
        None,
    ),
    (
        "ev_zheng2021.png", "R12", 4,
        "读高亮图 ev_zheng2021：数字化科普资源丰富促进优势资源共建共享",
        "文献依据 · R12", "基础",
        "阅读题干所附郑念与王唯滢（2021）第 4 页高亮截图 `ev_zheng2021.png`，原文总结高质量科普体系建设成效时明确指出，【 ______ 】 日益丰富，有效促进了优势科普资源共建共享。",
        "数字科普资源",
        ["纸质传单数量", "封闭学术会议", "单一门票收入"],
        "截图高亮第 4 页右栏两条完整成效句，直接支撑引言与第 1.1 节关于数字化传播与优势科普资源共建共享的论述。",
        ["三是数字科普资源日益丰富", "资源共建共享"],
        "三是数字科普资源日益丰富，促进了优势科普资源共建共享。",
        None,
    ),
    (
        "ev_zheng2021_uni.png", "R12", 5,
        "读高亮图 ev_zheng2021_uni：政策鼓励下高校科研机构与企业推进平台共建",
        "文献依据 · R12", "基础",
        "阅读题干所附郑念与王唯滢（2021）第 5 页双栏续接高亮截图 `ev_zheng2021_uni.png`，原文指出在相关政策鼓励下，更多高等院校、科研机构、企业等主体参与推进 【 ______ 】 与科普资源共享。",
        "科普平台共建",
        ["单一学科封闭研发", "科研人员脱离教学", "场馆门票市场竞价"],
        "截图完整连接第 5 页左栏底与右栏顶的续接句，支撑第 1.1 节关于高校通过多元合作与社会资源联结开展科技传播的论述。",
        ["更多高等院校", "科普资源共享"],
        "在相关政策鼓励下，更多高等院校、科研机构、企业等积极推动科普平台共建、科普资源共享。",
        None,
    ),
    (
        "ev_xie2023.png", "R11", 1,
        "读高亮图 ev_xie2023：提升高校教师科普意愿的多维因素与资源开发建议",
        "文献依据 · R11", "基础",
        "阅读题干所附谢起慧等（2023）首页摘要高亮截图 `ev_xie2023.png`，研究指出高校教师在开展科普方面具有独特优势，并基于邮件调查与偶遇调查提出优化环境与 【 ______ 】 等建议。",
        "开发高校科普资源",
        ["取消高校实验室开放", "禁止教师参与中小学活动", "全面转向商业广告投放"],
        "截图精准高亮首页摘要首句及调查建议句，直接支撑引言关于高校科技资源科普化与教师科普参与的研究脉络。",
        ["高校教师拥有", "开发高校科普资源"],
        "高校教师拥有丰富科研积累并在科普中发挥独具优势的作用，研究提出开发高校科普资源等建议。",
        None,
    ),
    (
        "ev_xie2023_lab.png", "R11", 2,
        "读高亮图 ev_xie2023_lab：高校实验室科技资源科普化成为研究热点",
        "文献依据 · R11", "基础",
        "阅读题干所附谢起慧等（2023）第 2 页高亮截图 `ev_xie2023_lab.png`，原文第 1.1 节梳理文献进展时指出，围绕高校开展社会化科普，推动 【 ______ 】 已成为科普研究中的热点。",
        "高校实验室科技资源科普化",
        ["高校行政办公自动化", "高校招生宣传娱乐化", "高校后勤服务外包化"],
        "截图高亮第 2 页 1.1 节完整两句，直接支撑第 1.1 节关于高校通过实验室开放等形式将专业科研资源向社会呈现的论述。",
        ["目前研究认为", "研究中的热点"],
        "目前研究认为，推动高校实验室科技资源科普化已成为科普研究中的热点。",
        None,
    ),
    (
        "ev_lu2022_venue.png", "R03", 1,
        "读高亮图 ev_lu2022_venue：十四五规划对实体科技馆建设发展的指导意义",
        "文献依据 · R03", "基础",
        "阅读题干所附卢金贵等（2022）首页摘要首句高亮截图 `ev_lu2022_venue.png`，原文开篇强调《现代科技馆体系发展“十四五”规划》对 【 ______ 】 建设发展具有重要的指导意义和现实作用。",
        "实体科技馆",
        ["纯虚拟元宇宙游戏厅", "商业购物中心影院", "封闭科研文献数据库"],
        "截图完整高亮摘要首句，与 `ev_li2024_venue.png` 共同支撑第 1.1 节关于粤港澳大湾区科普场馆建设的论述。",
        ["现代科技馆体系发展", "指导意义和现实作用"],
        "《现代科技馆体系发展“十四五”规划》对实体科技馆的建设发展具有重要的指导意义和现实作用。",
        None,
    ),
    (
        "ev_law1992.png", "R13", 4,
        "读高亮图 ev_law1992：行动者网络理论源于科技社会学与异质工程视角",
        "文献依据 · R13", "核心",
        "阅读题干所附 John Law (1992) 第 4 页高亮截图 `ev_law1992.png`，原文指出行动者网络学者起步于科技社会学，并将知识与科学产物视为由多样化社会与技术材料组装而成的 【 ______ 】（heterogeneous engineering）。",
        "异质工程",
        ["纯语言修辞", "单一行政指令", "线性因果实验"],
        "截图完整高亮 Law (1992) 第 4 页第 2 节四段核心句子，直接支撑第 1.2 节关于拉图尔、卡龙和劳发展行动者网络理论、重视科技实践中人类与非人要素相互关联的论述。",
        ["Actor-network authors started out", "heterogeneous materials"],
        "Actor-network authors started out in the sociology of science and technology... scientific knowledge is a product of heterogeneous engineering combining social and technical materials.",
        None,
    ),
]


def _build_evidence_figure_questions():
    out = []
    keys = ["A", "B", "C", "D"]
    for idx, sp in enumerate(V11_SPECS, start=1):
        (
            ev_png,
            ref_doc,
            ref_page,
            title,
            module_tag,
            difficulty,
            stem_text,
            blank,
            distractors,
            explanation,
            ref_anchors,
            ref_quote,
            scan_box,
        ) = sp
        assert "【 ______ 】" in stem_text, f"[V11-Q{idx:02d}] missing blank"
        assert blank not in distractors and len(distractors) == 3

        h = int(hashlib.md5(f"V11-{idx}-{blank}".encode("utf-8")).hexdigest()[:8], 16)
        pos = h % 4
        ordered = list(distractors)
        ordered.insert(pos, blank)
        options = [{"key": keys[i], "text": ordered[i]} for i in range(4)]
        ans_key = keys[pos]

        ev_entry = {
            "docCode": ref_doc,
            "page": ref_page,
            "section": f"{ref_doc} 第 {ref_page} 页 · {ev_png}",
            "anchors": ref_anchors,
            "quote": ref_quote,
            "whyRelevant": f"定位本地核心文献 {ref_doc} 第 {ref_page} 页原件，核对报告佐证图 `{ev_png}` 的完整上下文。",
        }
        if scan_box is not None:
            ev_entry["scanBox"] = scan_box

        out.append(
            {
                "id": f"V11-Q{idx:02d}",
                "paperId": 11,
                "paperCode": "V11",
                "num": idx,
                "type": "挖空选择题",
                "title": title,
                "moduleTag": module_tag,
                "sectionTag": f"{ev_png.replace('.png', '')} · {ref_doc} p.{ref_page}",
                "difficulty": difficulty,
                "stemMarkdown": stem_text,
                "stemImages": [
                    {
                        "imageUrl": f"./stimuli/{ev_png}",
                        "caption": f"报告文献原文高亮佐证图 {ev_png}（源自本地核心文献 {ref_doc} 第 {ref_page} 页）",
                        "docCode": ref_doc,
                        "page": ref_page,
                    }
                ],
                "options": options,
                "answerKeys": [ans_key],
                "answerMarkdown": (
                    f"**正确答案：{ans_key}**（`{blank}`）\n\n"
                    f"1. **术语原图依据**：{explanation}\n"
                    f"2. **原件位置跳回**：点击「位置跳回」可直接打开本地核心文献 {ref_doc} 第 {ref_page} 页对照完整段落。"
                ),
                "jumpBack": {
                    "kind": "pdf",
                    "docCode": ref_doc,
                    "page": ref_page,
                    "label": f"位置跳回 · {ref_doc} 原件第 {ref_page} 页",
                    "section": f"报告佐证图 {ev_png}",
                },
                "evidence": [ev_entry],
            }
        )
    return out


EVIDENCE_FIGURE_QUESTIONS = _build_evidence_figure_questions()
