# -*- coding: utf-8 -*-
"""
3 篇新增核心参考文献独立挖空题库 R08–R10（共 24 题）：
- R08: Bruno Latour (1990) Technology is society made durable (The Sociological Review) — 8 题（扫描件精确定位 scanBox）
- R09: Giovanni Strona et al. (2014) Curveball algorithm (Nature Communications) — 8 题
- R10: Zachary P. Neal (2022) backbone R package (PLOS ONE) — 8 题
全部为挖空选择题（一空一题），配原文精准定位与位置跳回。
"""

import hashlib

NEW_REFERENCE_PAPERS = [
    {
        "id": 21,
        "code": "R08",
        "refNum": 10,
        "group": "reference",
        "track": "ANT 持久性原典",
        "title": "Technology is society made durable",
        "subtitle": "拉图尔旅馆钥匙配重经典案例、反纲领与转译链、AND/OR 二维图谱及非人维系社会持久性原典",
        "authors": "Bruno Latour (1990)",
        "venue": "The Sociological Review, 1990, 38(S1): 103-131",
        "docCode": "R08",
        "themeTag": "非人持久锚定",
    },
    {
        "id": 22,
        "code": "R09",
        "refNum": 9,
        "group": "reference",
        "track": "矩阵零模型原典",
        "title": "A fast and unbiased procedure to randomize ecological binary matrices with fixed row and column totals",
        "subtitle": "固定行列总数二值矩阵无偏随机化、棒球卡交换直觉、转移矩阵均匀收敛及对换算法速度对比",
        "authors": "Giovanni Strona, Domenico Nappo, et al. (2014)",
        "venue": "Nature Communications, 2014, 5: 4114",
        "docCode": "R09",
        "themeTag": "Curveball 算法",
    },
    {
        "id": 23,
        "code": "R10",
        "refNum": 8,
        "group": "reference",
        "track": "二部骨干网原典",
        "title": "backbone: An R package to extract network backbones",
        "subtitle": "二部投影连边膨胀机制、行列边际度信息缺失、SDSM/FDSM 零模型比较、多重检验校正与符号骨干",
        "authors": "Zachary P. Neal (2022)",
        "venue": "PLOS ONE, 2022, 17(5): e0269137",
        "docCode": "R10",
        "themeTag": "二部投影与骨干提取",
    },
]


def _make_ref_cloze(paper_id, paper_code, doc_code, specs):
    out = []
    keys = ["A", "B", "C", "D"]
    for idx, sp in enumerate(specs, start=1):
        (
            title,
            module_tag,
            difficulty,
            page,
            section,
            stem_intro,
            blank,
            distractors,
            explanation,
            anchors,
            quote,
            why_rel,
            scan_box,
        ) = sp
        assert "【 ______ 】" in stem_intro, f"[{paper_code}-Q{idx:02d}] missing blank token"
        assert blank not in distractors and len(distractors) == 3

        h = int(hashlib.md5(f"{paper_code}-{idx}-{blank}".encode("utf-8")).hexdigest()[:8], 16)
        pos = h % 4
        ordered = list(distractors)
        ordered.insert(pos, blank)
        options = [{"key": keys[i], "text": ordered[i]} for i in range(4)]
        ans_key = keys[pos]

        ev = {
            "docCode": doc_code,
            "page": page,
            "section": section,
            "anchors": anchors,
            "quote": quote,
            "whyRelevant": why_rel,
        }
        if scan_box is not None:
            ev["scanBox"] = scan_box

        out.append(
            {
                "id": f"{paper_code}-Q{idx:02d}",
                "paperId": paper_id,
                "paperCode": paper_code,
                "num": idx,
                "type": "挖空选择题",
                "title": title,
                "moduleTag": module_tag,
                "sectionTag": f"{paper_code} p.{page}",
                "difficulty": difficulty,
                "stemMarkdown": stem_intro,
                "options": options,
                "answerKeys": [ans_key],
                "answerMarkdown": (
                    f"**正确答案：{ans_key}**（`{blank}`）\n\n"
                    f"1. **原典依据**：{explanation}\n"
                    f"2. **原件核对**：对应文献 `{paper_code}` 第 {page} 页（{section}），可通过「位置跳回」按钮直接定位原页阅读完整上下文。"
                ),
                "jumpBack": {
                    "kind": "pdf",
                    "docCode": doc_code,
                    "page": page,
                    "label": f"位置跳回 · {paper_code} 原件第 {page} 页",
                    "section": section,
                },
                "evidence": [ev],
            }
        )
    return out


R08_SPECS = [
    (
        "核心开篇命题：非人行动者如何使社会作为持久整体维系",
        "持久性原典", "基础", 1, "Introduction (p.103)",
        "在 Latour (1990) 第 1 页开篇核心论断中，为理解支配与社会维系，我们必须走出对纯社会关系的单一关注，将社会关系编织进包含 【 ______ 】 的网络织体之中，后者才提供了把社会维系为持久整体的可能。",
        "非人行动者（non-human actants）",
        ["纯符号道德准则（pure moral imperatives）", "正式书面行政法令（written legal decrees）", "去物质化的心理契约（immaterial psychological contracts）"],
        "Latour 明确主张把非人行动者编织进社会关系织体，因为非人行动者提供了把社会维系为持久整体的物质基础；这正是主论文第 4.2 节设施锚定分析的直接理论来源。",
        [],
        "In this paper I argue that in order to understand domination we have to turn away from an exclusive concern with social relations and weave them into a fabric that includes non-human actants, actants that offer the possibility of holding society together as a durable whole.",
        "主论文第 4.2 节直接引用此句论证专用设施等非人行动者维系科普项目跨年持续的理论机理。",
        (0.050, 0.476, 0.426, 0.906, 0.060, 0.527, 0.416, 0.630),
    ),
    (
        "旅馆钥匙配重案例：令住客归还钥匙的结盟链条",
        "转译案例", "基础", 2, "The Hotel Manager's Keys (p.104)",
        "在 Latour 著名的旅馆钥匙案例中，当告示牌、铭文、口头命令与道德义务全都失效后，旅馆经理通过与创新者以及 【 ______ 】 结盟，成功让顾客自觉归还房间钥匙。",
        "各类金属配重块及其制造工艺（metal weights and their manufacturing processes）",
        ["更严厉的罚款条款与法律诉讼程序", "更醒目的多语种大号提醒标语", "前台全天候人工巡逻监督制度"],
        "Latour 在第 2 页指出，口头规训与文字标牌失效后，旅馆经理借助创新者与金属配重块及其制造工艺的物质结盟才真正落实了规训，并且指出这种结盟本身需要付出代价。",
        [],
        "Where the sign, the inscription, the imperative, discipline, or moral obligation all failed, the hotel manager, the innovator, and the metal weight succeeded. And yet, obtaining such discipline has a price: the hotel manager had to ally himself with an innovator, and the innovator had to ally herself with various metal weights and their manufacturing processes.",
        "阐释物质器物如何替代失效的口头呼吁完成规训与延续，呼应主论文专用设施常年运维维系科普的机制。",
        (0.052, 0.130, 0.428, 0.568, 0.062, 0.444, 0.417, 0.568),
    ),
    (
        "纲领与反纲领的动态升级：焊接钥匙环的引入逻辑",
        "纲领与反纲领", "进阶", 2, "Programs and Anti-programs (p.105)",
        "Latour 指出，说话者的行动纲领（programs）会随着回应听者的 【 ______ 】 而不断复杂化：例如若有古怪住客弄断连接轻钥匙与重配重的金属环，创新者便不得不加装焊接环来阻止断裂。",
        "反纲领（anti-programs）",
        ["随机噪声（random noise）", "自然衰退（natural decay）", "结构洞（structural holes）"],
        "纲领与反纲领的博弈推动技术装置与组织链条不断加码，从口头提醒到金属配重再到焊接环，体现异质网络在回应阻力中逐步加固的过程。",
        [],
        "The programs of the speaker get more complicated as they respond to the anti-programs of the listeners. If a weird client could break the ring connecting the light key to the heavy weight, the innovator would then have to add a soldered ring to prevent such breakage.",
        "揭示社会技术装置如何在应对阻力中演化，对应主论文中项目依靠固定名称、经费或设施锚定对抗中断趋势。",
        (0.548, 0.179, 0.920, 0.586, 0.558, 0.342, 0.911, 0.445),
    ),
    (
        "转译与传递的根本区别：被服从的命令发生了什么",
        "转译本质", "核心", 2, "Translated, Not Transmitted (p.105)",
        "旅馆顾客最终交还钥匙并非出于纯粹服从礼貌标语，而是为了卸下沉重的口袋配重。Latour 据此总结：被服从的命令已不再等同于最初的命令，它经历了 【 ______ 】，而非简单传递（transmitted）。",
        "转译（translated）",
        ["衰减（attenuated）", "复制（replicated）", "隐藏（concealed）"],
        "原文名句：\"But the order that is obeyed is no longer the same as the initial order. It has been translated, not transmitted.\" 点明 ANT 中“转译必伴随位移与利益转化”的核心思想。",
        [],
        "But the order that is obeyed is no longer the same as the initial order. It has been translated, not transmitted.",
        "直接界定转译与机械传递的差异，支撑主论文将科普实践视为关系转译与知识转译的双轨转化过程。",
        (0.548, 0.586, 0.920, 0.894, 0.558, 0.587, 0.911, 0.627),
    ),
    (
        "社会技术图谱的两个正交维度：关联（AND）与替代（OR）",
        "二维分析框架", "核心", 3, "Association and Substitution (p.106)",
        "Latour 借用语言学区分定义了描绘社会技术演变的两个维度：如同纬度的“与”维度即 【 ______ 】（association / syntagm），以及如同经度的“或”维度即替代（substitution / paradigm）。",
        "关联（association）",
        ["归因（attribution）", "分层（stratification）", "扩散（diffusion）"],
        "AND 维度记录同一纲领中同时被征召并绑定在一起的行动者链条长度，OR 维度记录为维持同一纲领而被替换进来的新行动者（如用金属配重替代口头标语）。主论文第 4.2 节经费与设施的“或逻辑替代性锚定”正暗合 OR 维度的替代机制。",
        [],
        "We thus define two dimensions: association (akin to the linguist's syntagm) and substitution (or paradigm for the linguists). To simplify even further, we can think of these as the AND dimension, which is like latitude, and the OR dimension, which plays the role of longitude.",
        "为理解主论文中“关联（网络共动员）”与“替代（经费或设施任一锚定）”两类结构提供经典理论坐标。",
        (0.046, 0.654, 0.422, 0.920, 0.056, 0.695, 0.411, 0.799),
    ),
    (
        "行动者与附着度的对称原则",
        "广义对称性", "基础", 4, "Symmetrical Actants (p.109)",
        "Latour 在第 4 页强调，“行动者（actant）”与“附着度（degree of attachment）”两个术语是完全 【 ______ 】 的，即可以无差别地同时适用于人类与非人对象——正如钥匙通过圆环牢固附着于配重块，经理也高度依赖他的钥匙。",
        "对称（symmetrical）",
        ["层级化（hierarchical）", "单向决定（unidirectional）", "纯主观（purely subjective）"],
        "广义对称性原则要求用同一套关系语言度量人与物的绑定强度，这正是主论文把 59 个人类节点与 10 个非人节点置于同一加权协同网络进行统一拓扑测度的学理依据。",
        [],
        "The terms 'actant' and 'degree of attachment' are symmetrical – that is, they apply indifferently to both humans and non-humans. The key is strongly attached to the weight by a ring, just as the manager is very attached to his keys.",
        "支撑主论文将高校、外部伙伴与 10 类非人载体对称纳入同一 69 节点异质加权网络。",
        (0.062, 0.423, 0.438, 0.688, 0.072, 0.445, 0.429, 0.526),
    ),
    (
        "人—物关联链条：纯社会关系与纯技术关系的不可见性",
        "人—物耦合", "核心", 5, "Chains of H and NH (p.110)",
        "Latour 指出，现实中我们面对的从不是孤立的器物或纯社会关系，而是由人类与非人共同构成的 【 ______ 】：离开非人配重的纯社会关系是无力约束住客的旅馆经理，离开人类的纯技术关系则是无人问津的钥匙与铅块。",
        "关联链条（chains which are associations of human and non-humans）",
        ["封闭静态系统（closed static systems）", "线性因果阶梯（linear causal ladders）", "相互平行的独立双轨（independent parallel tracks）"],
        "该论断直接解释了主论文第 4.2 节的核心发现：割裂开只看人类一侧（p=0.636）或只看非人一侧（p=0.077）时，锚定机制会被掩盖；只有整合进人—物关联网络，双重锚定才显现（p=0.032）。",
        [],
        "We are never faced with objects or social relations, we are faced with chains which are associations of human (H) and non-humans (NH). No one has ever seen a social relation by itself – or else it is that of the hotel manager unable to discipline his customers – nor a technical relation – or else it is that of the keys and the weights forgotten by everyone.",
        "从本体论层面解释为何主论文必须把人类组织与非人载体整合分析而不能只做单侧统计。",
        (0.065, 0.422, 0.440, 0.587, 0.075, 0.445, 0.431, 0.586),
    ),
    (
        "终结社会/技术二元论：技术作为社会组装获得稳定性的时刻",
        "总结命题", "进阶", 14, "Conclusion (p.129)",
        "在全文结论部分，Latour 把“技术”定义为社会组装体通过校准行动者与观察者而获得 【 ______ 】 的时刻，并强调社会与技术并非两个本体上分离的实体，而是同一核心行动的不同阶段。",
        "稳定性（stability）",
        ["完全随机性（pure randomness）", "绝对零成本（zero cost）", "单一法域边界（single jurisdictional boundary）"],
        "Latour 将技术重新定义为社会组装体稳固持久化的相态，点题“Technology is society made durable”，与主论文用项目持续年数和锚点刻画科普网络稳定性高度契合。",
        [],
        "It is as if we might call technology the moment when social assemblages gain stability by aligning actors and observers. Society and technology are not two ontologically distinct entities but more like phases of the same essential action.",
        "深化对“技术即持久化的社会”的终极理解，衔接主论文对非人设施锚与人类经费锚协同稳固机制的探讨。",
        (0.531, 0.122, 0.904, 0.519, 0.541, 0.438, 0.895, 0.518),
    ),
]

R09_SPECS = [
    (
        "Curveball 算法解决的核心统计问题与切入点转换",
        "算法动机", "基础", 1, "Abstract",
        "Strona 等人 (2014) 提出 Curveball 算法以解决二值矩阵在保持 【 ______ 】 不变条件下的无偏随机重组问题；与传统方法不同，该算法聚焦于矩阵所承载的信息内容而非矩阵的二维结构。",
        "行总和与列总和（row and column totals）",
        ["对角线元素与特征值总和", "矩阵行列式与最大连通分量数", "行均值方差与主成分解释率"],
        "主论文第 3.2 节检验 46×10 项目—载体二值矩阵时，必须固定每个项目使用的载体数（行和）以及每类载体出现的项目数（列和），以排除频次差异造成的假共现。",
        ["how to recombine presence-absence matrices", "Curveball algorithm"],
        "A well-known problem in numerical ecology is how to recombine presence-absence matrices without altering row and column totals... Here we introduce the 'Curveball algorithm', a new procedure that differs from existing methods in that it focuses rather on matrix information content than on matrix structure.",
        "主论文第 3 节导语直接引用此文作为 1 万次固定行列总数随机矩阵对照的算法原典。",
        None,
    ),
    (
        "为何零模型必须保留行总和与列总和",
        "统计严密性", "核心", 2, "Introduction",
        "Strona 等人指出，保留零矩阵的行列总和不仅具有明确的生态/网络含义（区分广布泛化节点与高资源容量单元），而且在统计上能够最小化 【 ______ 】 的风险。",
        "第二类错误（type II errors）",
        ["样本自选择偏差（self-selection bias）", "多重共线性（multicollinearity）", "异方差性（heteroskedasticity）"],
        "第 2 页明确说明：仅固定矩阵维度与填充度（fill）过于宽松，保留行列总和既反映节点出现频次差异，又能最小化第 II 类错误，特别适用于共现模式检验。",
        ["minimize the risk of type II errors", "preserving row and column totals"],
        "several studies highlight the importance of generating null matrices with the same row and column totals as those of the matrix under study to minimize the risk of type II errors.",
        "解释主论文为何不采用简单等密度随机图，而采用严格固定行列总数的零模型检验载体共现。",
        None,
    ),
    (
        "传统棋盘对换算法（Swap Methods）的两大核心缺陷",
        "传统方法局限", "核心", 2, "Introduction",
        "传统基于 $2\\times 2$ 棋盘单元（checkerboard units）的顺序对换与独立对换方法不仅计算量庞大，而且在统计上往往偏向于生成 【 ______ 】 矩阵，无法保证对所有合法构型均匀抽样。",
        "隔离度偏高的（segregated）",
        ["完全全连通的（fully connected）", "严格对称正定的（symmetric positive definite）", "零填充稀疏的（zero-fill sparse）"],
        "第 2 页指出：swap methods 偏向生成包含更多棋盘单元的隔离矩阵，因此无论增加多少次独立对换都难以保证真正均匀覆盖可行构型空间。",
        ["biased towards the", "segregated matrices"],
        "However, swap methods tend to be biased towards the construction of segregated matrices, that is, matrices with more checkerboard units than expected by chance.",
        "说明主论文第 3.2 节采用 Curveball 替代传统棋盘对换的统计无偏优势。",
        None,
    ),
    (
        "棒球卡交换直觉：两条交易规则如何自然守恒行列总和",
        "算法直觉", "基础", 2, "Results · Intuition",
        "Strona 等人用儿童交换棒球卡说明 Curveball 直觉：第一条公平交易规则“出一换一”保证了每个孩子拥有的卡片总数（行和）不变；第二条 【 ______ 】 规则保证了每种卡片被拥有的人数（列和）同样不变。",
        "每种卡片不重复持有（one-card-per-type / no duplicate cards）",
        ["只允许卡片数最多的两人交换", "每次交换必须销毁一张旧卡片", "所有儿童必须拥有相同数量的卡片"],
        "第 2–3 页指出：一出一进守恒行总和，禁止重复持卡（只能交换双方各自独有而对方没有的元素）守恒列总和且无卡片产生或销毁。",
        ["fair-trade rule", "one-card-per-type rule"],
        "Because of the fair-trade rule, the number of cards owned by each child has not changed. And because of the one-card-per-type rule, the number of children owning a particular card has also not changed.",
        "直观呈现 Curveball 在主论文 R 与 Python 独立复核脚本（06_verify_section34.py）中交换差集 `oa` 与 `ob` 的数学本质。",
        None,
    ),
    (
        "配对抽取步的交易数量设定：在 0 到 n 之间随机取值",
        "算法步骤", "进阶", 3, "Description of the algorithm",
        "在 Curveball 算法的单次配对抽取（pair extraction）中，对比两行列表各自的独有元素集合 $A_{2-3}$ 与 $A_{3-2}$ 后，本次相互交换的元素个数会在 $0$ 到 $n$ 之间随机选取，其中 $n$ 等于 【 ______ 】。",
        "两个独有元素集合中较小者的元素个数",
        ["两个列表交集元素个数", "矩阵总行数与总列数之和", "两个独有元素集合大小的乘积"],
        "第 3 页准确给出：单次交易量从 0 到较小独有集合大小 $n$ 均匀随机取值，从而一步完成多个潜在对换并确保无偏马尔可夫链收敛。",
        ["smaller of the two", "sets of exclusive elements"],
        "The number of trades for each pair of lists will vary randomly from 0 to n, where n is the size of the smaller of the two sets of exclusive elements.",
        "直接对应 `vegan::nullmodel(M, 'curveball')` 与 Python 独立验证脚本中 `pool = oa + ob; rng.shuffle(pool)` 的核心机制。",
        None,
    ),
    (
        "理论无偏性证明：3×3 固定边际矩阵的马尔可夫转移矩阵收敛",
        "均匀抽样验证", "核心", 4, "Uniform distribution of null matrices",
        "作者以行列总和均为 $[1,2,1]$ 的 $3\\times 3$ 矩阵全部 5 种可行构型（A–E）构造转移矩阵，求得特征向量稳态分布恰好均匀为 $0.2000$；更值得注意的是，仅需 【 ______ 】 次配对抽取即可逼近均匀分布。",
        "5 次（as few as five pair extractions）",
        ["50,000 次", "1,000 次", "500 次"],
        "第 4 页表 2 与表 3 展示：25 次配对抽取转移矩阵各项精确到 0.2000，甚至仅 5 次配对抽取就已经极为接近 0.2000 的均匀分布；10,000 次实证卡方检验平均 p=0.73。",
        ["as few as", "pair extractions", "uniform distribution"],
        "Of note, as few as five pair extractions are sufficient to reach the uniform distribution (see Table 3, which reports the 5th power of the transition matrix).",
        "证明为何主论文在 46×10 矩阵上设置 `burnin = 20000, thin = 500` 已远超混合收敛门槛。",
        None,
    ),
    (
        "计算效率对比：100×100 随机矩阵达到最大扰动所需步数与耗时",
        "计算复杂度", "进阶", 5, "Computational demand",
        "在 $100\\times 100$ 的 50% 填充随机矩阵上达到最大扰动平台（约 50% 单元格变化），传统棋盘对换需要约 50,000 次尝试（耗时约 1 秒），而 Curveball 算法只需不到 【 ______ 】 次配对抽取（耗时约 0.05 秒，快约 20 倍）。",
        "200 次（less than 200 iterations）",
        ["20,000 次", "5,000 次", "10,000 次"],
        "第 5–6 页实验表明 Curveball 不到 200 次配对抽取即达最大扰动，耗时快约 20 倍；在 10% 或 90% 极端填充矩阵上更是比对换算法快约 70 倍。",
        ["about 50,000 swap attempts", "less than 200 iterations"],
        "To reach this plateau, about 50,000 swap attempts were necessary... Crucially, the same value was reached by the Curveball algorithm after less than 200 iterations (Fig. 3b).",
        "解释主论文能够快速执行 10,000 次无偏二部矩阵随机抽样且在秒级复现的算力原因。",
        None,
    ),
    (
        "Curveball 与对换方法的本质联系：两步概括",
        "算法本质", "核心", 7, "Discussion",
        "Strona 等人在讨论部分将 Curveball 的本质精炼为两件事：一是在单步内识别一对矩阵行或列之间的所有可能对换（带来高效率），二是以 【 ______ 】 执行其中任意子集对换（带来对不均抽样的统计稳健性）。",
        "随机概率（a random probability）",
        ["贪心最大增量准则", "固定奇偶交替顺序", "最大度节点优先规则"],
        "第 7 页原话精准点明了 Curveball 兼具速度与无偏性的双重机制：一步找全行间全部可能对换 + 随机概率执行。",
        ["identify in a single step all", "with a random probability"],
        "In practice, what the Curveball algorithm does is (1) to identify in a single step all the possible swaps between a pair of matrix rows (or columns) and (2) to perform any of them with a random probability.",
        "帮助读者从算法原理层面透彻理解主论文第 3.2 节随机对照实验的可靠性。",
        None,
    ),
]

R10_SPECS = [
    (
        "网络骨干（Backbone）的基本定义与核心作用",
        "骨干网概念", "基础", 1, "Introduction",
        "在 Neal (2022) 第 1 页定义中，给定一个加权或无权的复杂网络 $N$，其骨干 $N'$ 是一个旨在保留或揭示关键结构特征的 【 ______ 】 子图。",
        "稀疏且无权的（sparse and unweighted）",
        ["稠密且完全连通的（dense and complete）", "有向且带负权的（directed and negatively weighted）", "随机抽样且节点倍增的（randomly upsampled）"],
        "骨干提取旨在从过于稠密或带噪的复杂网络中剥离冗余边，保留最具信息量的稀疏无权子图以揭示社群或枢纽结构。",
        ["sparse and unweighted subgraph", "preserve or reveal important"],
        "Given a complex network N, which may be weighted or unweighted, its backbone N' is a sparse and unweighted subgraph that aims to preserve or reveal important structural features.",
        "主论文第 3 节引用 Neal (2022) 作为二部投影密度膨胀与统计零模型对照的方法论基石。",
        None,
    ),
    (
        "全局阈值法（Global Threshold）在多尺度加权网络中的失效原因",
        "加权骨干局限", "基础", 4, "Backbones of weighted networks",
        "Neal 在第 4 页指出，简单的全局阈值模型在边权服从长尾分布以及不同局部区域具有不同特征权重的 【 ______ 】 网络中会出现严重问题，容易保留高权集群却抹杀低权集群的有效连接。",
        "多尺度（multi-scale）",
        ["规则晶格（regular lattice）", "完全二分（complete bipartite）", "无权树状（unweighted tree）"],
        "全局阈值一刀切地删边，在多尺度网络中会完全抹掉权重整体较低但结构清晰的局部子群，因此需要差异滤波器等局部统计模型。",
        ["long-tailed distribution", "multi-scale networks"],
        "the global threshold model can be problematic when applied to networks in which the edge weights follow a long-tailed distribution... and networks in which different parts of the network have different characteristic edge weights (e.g., multi-scale networks).",
        "理解为何主论文不能仅靠设定简单共现次数阈值来判断非人载体是否兼容。",
        None,
    ),
    (
        "二部投影矩阵 P = BB' 丢弃的两项关键原始信息",
        "二部投影偏差", "核心", 7, "Backbones of bipartite projections",
        "Neal 在第 7 页（也是主论文高亮佐证页）指出，对二部关联矩阵 $B$ 做投影 $P = BB'$ 后若直接应用普通加权骨干模型，会丢失原始二部网中两项关键信息：一是 $B$ 的行总和（行动者度），二是 $B$ 的 【 ______ 】（器物/项目度）。",
        "列总和（column sums / artifact degrees）",
        ["矩阵特征值（eigenvalues）", "对角线迹（matrix trace）", "节点坐标间距（spatial coordinates）"],
        "第 7 页阐明：若两作者各自高产（行和大）或某论文作者极多（列和大），二者偶然合著或共现并不稀奇；因此必须把零模型直接施加于原始二部矩阵 $B$ 而非投影矩阵 $P$。主论文第 3 节正据此引入 Curveball。",
        ["row sums of B record", "column sums of B record"],
        "First, the row sums of B record how many papers the ith author wrote (i.e., the agent degrees)... Second, the column sums of B record how many authors the kth paper has (i.e., the artifact degrees).",
        "主论文第 3 节导语与佐证报告 `ev_neal2022.png` 直接高亮此段，解释为何载体共现必须控制行列总数。",
        None,
    ),
    (
        "二部投影的固有结构陷阱：连边数量膨胀",
        "高密度假象", "核心", 9, "Toy example · Bipartite projection",
        "在 Neal 第 9 页的玩具案例中，即便原始二部网络存在清晰的三社群结构，直接构造二部投影 $P = BB'$ 仍会“引发 【 ______ 】”，导致最小边权也有 3、全网过密而完全遮蔽真实社群。",
        "连边数量的膨胀（an inflation in the number of links）",
        ["孤立节点数激增（an explosion of isolated nodes）", "模块度的人为高估（artificial inflation of modularity）", "节点度数的单调衰减（monotonic decay of node degrees）"],
        "引用 Latapy et al. (2008)，二部投影天然制造连边膨胀，使稠密投影掩盖真实结构——主论文第 3.2 节发现纯非人网络 0.844 的高密度其实处于随机区间下限，正是这一机制的鲜活实证！",
        ["induces an inflation in the number of links", "weighted bipartite projection is so dense"],
        "occurs because the construction of a bipartite projection 'induces an inflation in the number of links' [29]. Indeed, as illustrated in the left panel of Fig 4, the weighted bipartite projection is so dense that no particular structure is visible.",
        "直接支撑主论文第 3.2 节“高密度不能等同于载体兼容”以及第 4.1 节“按类别编码导致表观连通”的方法论辨析。",
        None,
    ),
    (
        "SDSM 与 FDSM 两种二部骨干零模型的约束差异",
        "零模型对比", "进阶", 8, "Backbones of bipartite projections",
        "在 `backbone` 包提供的二部零模型中，随机度序列模型（SDSM）约束随机二部网络的行列总和在 【 ______ 】 上与观测网络一致，从而比严格固定每次行列总和的固定度序列模型（FDSM）计算更快。",
        "平均意义（on average）",
        ["方差上界（upper variance bound）", "中位数分位（median quantile）", "最小取值（minimum value）"],
        "FDSM 要求每个随机矩阵严格保持行列和相等（与主论文采用的 Curveball 固定边际思路一致），因此需蒙特卡洛模拟；SDSM 仅要求期望上一致，从而可用解析法快速求 p 值。",
        ["Stochastic Degree", "match those of the observed bipartite network on average"],
        "the Stochastic Degree Sequence Model (SDSM), which constrains the random bipartite networks to have row sums and column sums that match those of the observed bipartite network on average. The SDSM is faster than the Fixed Degree Sequence Model.",
        "厘清主论文所用严格固定行列总数模型（FDSM/Curveball）与近似度序列模型（SDSM）的精度—速度权衡。",
        None,
    ),
    (
        "FDSM 蒙特卡洛模拟为何在大网络中耗时",
        "统计推断", "进阶", 17, "Exact versus approximate p-values",
        "Neal 在第 17 页指出，`fdsm()` 函数无法解析求解边权 p 值，而必须依靠 【 ______ 】 来估计经验 p 值；若省略 `trials` 参数，在美参议院法案数据上按 $\\alpha=0.05$ 检验需自动运行 80,297 次随机二部网络模拟。",
        "蒙特卡洛模拟（Monte Carlo simulation）",
        ["拉普拉斯特征分解（Laplacian eigendecomposition）", "梯度下降优化（gradient descent optimization）", "贝叶斯变分推断（variational Bayesian inference）"],
        "说明 FDSM 类固定边际检验需足够大的模拟次数以稳定经验 p 值；主论文在 46×10 矩阵上使用高效的 Curveball 抽样执行 10,000 次模拟，兼顾无偏性与稳定精度。",
        ["Monte Carlo simulation", "80,297 random bipartite"],
        "the fixed degree sequence model used for extracting the backbone from bipartite projections and implemented in the fdsm() requires estimating these p-values using Monte Carlo simulation.",
        "呼应主论文 `03_translation_synergy_analysis.R` 中 `NSIM <- 10000` 与 `burnin = 20000` 的模拟设计。",
        None,
    ),
    (
        "多重检验校正（MTC）：边级显著性引发的假阳性膨胀公式",
        "多重检验", "核心", 19, "Correcting p-values",
        "在提取统计骨干时，需要对全部 $m$ 条非零权边逐一检验。若单边第一类错误率为 $\\alpha = 0.05$，则在 $m$ 条边中至少错判一条假阳性的家族错误率会膨胀至 【 ______ 】，因此有必要通过 `mtc` 参数实施 Holm-Bonferroni 等多重检验校正。",
        "$1 - (1 - 0.05)^m$",
        ["$0.05 / m$", "$0.05 \\times (1 - 0.05)^m$", "$1 - 0.05^m$"],
        "第 19 页以美国航线 9,678 条边为例，即使单边 $\\alpha=0.001$，不做校正时至少出现一条假阳性的概率仍高达 99.99%；主论文在 `carrier_pairs.csv` 中亦按此思路计算了 Benjamini-Hochberg 校正 q 值（`p.adjust(pp$p, 'BH')`）。",
        ["Performing a Multiple Test Correction", "inflates the Type-I error rate"],
        "if alpha = 0.05, then the probability of incorrectly deciding a single edge is significant is 0.05. However, the probability of making at least one such incorrect decision across m edges is 1 - (1 - 0.05)^m... Performing a Multiple Test Correction (MTC)... is necessary to control for this error inflation.",
        "直连主论文 `03_translation_synergy_analysis.R` 中对 45 对载体检验执行 BH 多重校正及图 1b 注明未作多重校正的严谨做法。",
        None,
    ),
    (
        "符号骨干（Signed Backbones）：双尾检验同时识别强共现与弱排斥",
        "符号骨干", "核心", 20, "Signed backbones",
        "当在 `backbone` 中设置 `signed = TRUE` 时，统计模型执行双尾检验：上尾 $p < \\alpha/2$ 的边保留为显著正边，而下尾 $p < \\alpha/2$（观测权重显著低于零模型期望）的边保留为 【 ______ 】。",
        "显著负边（negative edges）",
        ["孤立悬边（pendant edges）", "无权中性桥边（neutral bridge edges）", "被直接丢弃的缺失边（missing edges）"],
        "第 20–21 页说明符号骨干能同时揭示合作正边与排斥负边；主论文图 2a 热力图用红蓝色阶双向展示工程套件内部显著正偏离（19 vs 9.4）与跨组显著负偏离（7 vs 21.4），体现的正是双尾检验逻辑。",
        ["signed = TRUE", "retained in the backbone as negative edges"],
        "Specifying signed = TRUE yields a signed backbone in which significantly strong edges are retained in the backbone as positive edges, while significantly weak edges are retained in the backbone as negative edges.",
        "阐释主论文图 2a 双向标准化偏差热力图与双侧置换 p 值检验的统计原理。",
        None,
    ),
]

NEW_REFERENCE_QUESTIONS = (
    _make_ref_cloze(21, "R08", "R08", R08_SPECS)
    + _make_ref_cloze(22, "R09", "R09", R09_SPECS)
    + _make_ref_cloze(23, "R10", "R10", R10_SPECS)
)
