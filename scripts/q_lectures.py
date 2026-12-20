# -*- coding: utf-8 -*-
"""
公开课程讲义与方法原典专题卷 L01-L03（共 15 题）：
- L01: John Law (1992) Lancaster University 行动者网络导论讲义（L07）
- L02: Easley & Kleinberg (Cornell University) Networks, Crowds, and Markets Ch.2 & Ch.3（L01, L02）
- L03: 加权网络、全局效率与 Louvain 模块度方法原典（L03 Latora 2001, L04 Newman 2004, L05 Blondel 2008, L06 Newman 2006）
"""

LECTURE_PAPERS = [
    {
        "id": 15,
        "code": "L01",
        "group": "lecture",
        "track": "ANT 理论讲义",
        "title": "行动者网络理论导论：异质工程、点化与转译策略",
        "subtitle": "定位兰卡斯特大学 John Law (1992) 公开讲义，直连主稿非人缝合、持久材料与移动载体机制",
        "authors": "John Law (Lancaster Univ.)",
        "venue": "Centre for Science Studies 公开讲义",
        "docCode": "L07",
        "themeTag": "异质网络与点化",
    },
    {
        "id": 16,
        "code": "L02",
        "group": "lecture",
        "track": "社会网络教材",
        "title": "连通分量、巨分量、局部桥与 Burt 结构洞",
        "subtitle": "定位康奈尔大学 Easley & Kleinberg 公开教材第 2 至第 3 章，夯实主稿 LCC 与结构洞理论基础",
        "authors": "Easley & Kleinberg (Cornell)",
        "venue": "Networks, Crowds, and Markets Ch.2–3",
        "docCode": "L02",
        "themeTag": "连通性与结构洞",
    },
    {
        "id": 17,
        "code": "L03",
        "group": "lecture",
        "track": "网络测度原典",
        "title": "加权网络、全局效率、模块度与 Louvain 算法原典",
        "subtitle": "定位 Latora (2001)、Newman (2004/2006) 与 Blondel (2008) 公开预印本，拆解主稿全部量化公式来源",
        "authors": "Latora / Newman / Blondel",
        "venue": "arXiv 开放方法原典 4 篇",
        "docCode": "L05",
        "themeTag": "加权效率与模块度",
    },
]

LECTURE_QUESTIONS = [
    # --- L01: John Law (1992) Lancaster ANT Notes ---
    {
        "id": "L01-Q01",
        "paperId": 15,
        "paperCode": "L01",
        "num": 1,
        "type": "单选题",
        "title": "异质工程（Heterogeneous Engineering）的准确含义",
        "moduleTag": "ANT 理论基石",
        "sectionTag": "L07 p.2",
        "difficulty": "基础",
        "stemMarkdown": (
            "在兰卡斯特大学 John Law 1992 年行动者网络讲义中，科学知识与组织秩序被诊断为“异质工程”的产物。"
            "下列哪一项最准确地概括了“异质工程”的核心主张？"
        ),
        "options": [
            {"key": "A", "text": "科学知识由纯逻辑方法独立产出，不受实验设备、论文文本与组织协调影响"},
            {"key": "B", "text": "将社会、技术、概念与文本等异质要素拼装排序并克服其阻力，进而转译为稳定的科学产品与组织效应"},
            {"key": "C", "text": "人类社会关系在最终意义上单向决定机器设计，物质器物只起被动背景作用"},
            {"key": "D", "text": "工程技术装置在最终意义上单向决定社会制度变迁，人类组织只需被动适应"},
        ],
        "answerKeys": ["B"],
        "answerMarkdown": (
            "**正确答案：B**\n\n"
            "1. **讲义依据**：John Law 在第 2 页指出，科学知识总是采取论文、仪器、技能等物质形态，来自“异质工程”，即把社会、技术、概念与文本片段拼装成模式化网络并克服各自阻力，从而转译为同样异质的科学产品。\n"
            "2. **排除项核对**：A 否认知识生产的物质与社会条件；C 与 D 分别对应第 3 页明确批判的社会还原论与技术还原论，两者都将人与技术割裂并假定单向决定。"
        ),
        "evidence": [
            {
                "docCode": "L07",
                "page": 2,
                "section": "Society as Heterogeneous Network",
                "anchors": ["heterogeneous engineering", "fitted together, and so converted"],
                "quote": "So this is the actor-network diagnosis of science: that it is a process of \"heterogeneous engineering\" in which bits and pieces from the social, the technical, the conceptual and the textual are fitted together, and so converted (or \"translated\") into a set of equally heterogeneous scientific products.",
                "whyRelevant": "直接给出异质工程定义，为论文把高校、资助机构与科考船、标本馆、课程规程共同建模提供学理依据。",
            }
        ],
    },
    {
        "id": "L01-Q02",
        "paperId": 15,
        "paperCode": "L01",
        "num": 2,
        "type": "单选题",
        "title": "为何剥离非人材料会导致所谓社会秩序解体",
        "moduleTag": "反事实消融学理",
        "sectionTag": "L07 p.3",
        "difficulty": "基础",
        "stemMarkdown": (
            "主论文第 4.1 节开展“去非人消融”实验后，纯人类网络最大连通子图占比由 $100.0\\%$ 跌至 $81.4\\%$ 并分裂为 3 个孤立分支。"
            "John Law 1992 年讲义第 3 页的哪一论断直接预言并解释了这一现象？"
        ),
        "options": [
            {"key": "A", "text": "人类交往天然排斥物质中介，因此移除技术器物后社会网络会更紧密"},
            {"key": "B", "text": "人类之所以形成社会网络，是因为他们同时与人类及无数非人材料互动；若这些非人材料消失，所谓社会秩序也会随之解体"},
            {"key": "C", "text": "非人材料只在工业生产中起作用，在教育与演讲等传播场景中不塑造师生关系"},
            {"key": "D", "text": "只有大型基础设施才具备中介作用，文本、讲桌与投影仪属于中性背景"},
        ],
        "answerKeys": ["B"],
        "answerMarkdown": (
            "**正确答案：B**\n\n"
            "1. **讲义定位**：John Law 在第 3 页以作者与读者通过电脑和印刷品交流、教师借助投影仪和教室布局与学生互动为例，论证人类形成社会网络离不开与无数非人材料的持续互动，并明确写出“若这些材料消失，所谓社会秩序也会随之消失”。\n"
            "2. **与主论文呼应**：主论文把 10 类非人行动者从完整网络中抽离后，广工—华工—深大—南科大之间的共享技术桥梁消失，网络即刻碎片化，构成了该论断的定量实证印证。"
        ),
        "evidence": [
            {
                "docCode": "L07",
                "page": 3,
                "section": "Society as Heterogeneous Network",
                "anchors": ["if these materials were to", "disappear then so too would"],
                "quote": "Machines, architectures, clothes, texts -- all contribute to the patterning of the social. And -- this is my point -- if these materials were to disappear then so too would what we sometimes call the social order.",
                "whyRelevant": "直接回应主论文第 4.1 节去除非人行动者消融实验的理论动机与结果阐释。",
            }
        ],
    },
    {
        "id": "L01-Q03",
        "paperId": 15,
        "paperCode": "L01",
        "num": 3,
        "type": "单选题",
        "title": "行动者网络理论中“分析对称性”与“伦理立场”的界分",
        "moduleTag": "广义对称性辨析",
        "sectionTag": "L07 p.4",
        "difficulty": "进阶",
        "stemMarkdown": (
            "在论文答辩中，评委常质疑“将高校教师与机器人、科考船同等视为行动者，是否意味着把人贬低为机器”。"
            "依据 John Law 1992 年讲义第 4 页的澄清，应当如何准确回应？"
        ),
        "options": [
            {"key": "A", "text": "行动者网络理论主张在伦理和法律上彻底取消人与器物的权利义务差别"},
            {"key": "B", "text": "认为人与物在网络分析中没有先验本质差别是一种分析立场，不等于伦理立场，并不否认人类应有的权利、义务与责任"},
            {"key": "C", "text": "仅在研究纯自然生态时采用对称性，研究高校和组织时必须完全放弃非人节点"},
            {"key": "D", "text": "因为人类拥有语言和身体，所以行动者主体性完全封闭在人体边界内部"},
        ],
        "answerKeys": ["B"],
        "answerMarkdown": (
            "**正确答案：B**\n\n"
            "1. **分析与伦理区分**：John Law 在第 4 页专门区分伦理学与社会学，强调“人与物之间没有先验根本差异”是一项**分析立场**，不会要求我们在现实生活中把人当作机器对待，也不剥夺人类的权利、义务与责任。\n"
            "2. **网络化的行动者**：同页进一步说明，一个人之所以成为撰文授课的社会学者，离不开电脑、书籍、同事与办公室构成的异质网络，因此“一个行动者同时永远是一个网络”。"
        ),
        "evidence": [
            {
                "docCode": "L07",
                "page": 4,
                "section": "Agency as Network",
                "anchors": ["analytical stance, not an", "ethical position"],
                "quote": "To say that there is no fundamental difference between people and objects is an analytical stance, not an ethical position. And to say this does not mean that we have to treat the people in our lives as machines.",
                "whyRelevant": "回应针对广义对称性原则最常见的方法论误解，厘清分析对称与价值伦理的区别。",
            }
        ],
    },
    {
        "id": "L01-Q04",
        "paperId": 15,
        "paperCode": "L01",
        "num": 4,
        "type": "文献分析题",
        "title": "阐释“点化（Punctualisation）”及其脆弱性，并说明其在 69 节点网络抽象中的作用",
        "moduleTag": "点化与节点抽象",
        "sectionTag": "L07 p.4–5",
        "difficulty": "进阶",
        "stemMarkdown": (
            "阅读 John Law 1992 年讲义第 4 至第 5 页关于“点化（Punctualisation）”的论述：\n"
            "1. 解释为什么正常运行中的电视机、银行或高校项目对外呈现为单一节点，而在故障或危机时又会暴露为复杂网络。\n"
            "2. 结合主论文第 2.2 节，说明将“中山大学号科考船”或“N10 标准化 STEAM 课程与赛事规程”编码为单个网络节点的理论依据与潜在脆弱性。"
        ),
        "options": [],
        "answerKeys": [],
        "answerMarkdown": (
            "**解答要点：**\n\n"
            "1. **点化的形成机制与脆弱性**：\n"
            "   - John Law 指出，当一个异质网络作为整体稳定协同运作时，其内部繁杂的元件与人工维护流程会被简化并隐匿，对外呈现为单一、连贯的行动者或资源模块，这一脆弱的简化效应称为**点化**。\n"
            "   - 一旦发生电视机故障、银行舞弊调查或身体患病，原有的统一表象即刻崩塌，背后由电子元件、维修人员、交易链条与医疗干预构成的庞大网络重新显现，说明点化始终面临阻力且随时可能退化为失效网络。\n"
            "2. **在主论文建模中的映射**：\n"
            "   - 主论文将“澳门中小学生科技实践基地”或“N10 标准化课程规程”抽象为网络节点，本质上利用了这些运行成熟项目的点化状态，使跨校、跨年度网络比较成为可能。\n"
            "   - 脆弱性警示：一旦某项核心资助中断或设备停航，原本表现为单一稳定节点的科普品牌会立刻裂解为资金短缺、场地违约与人力流失等微观阻力，这也解释了第 4.2 节定向移除前 3 非人枢纽或 6 家资助机构后网络效率骤降的深层原因。"
        ),
        "evidence": [
            {
                "docCode": "L07",
                "page": 5,
                "section": "Punctualisation and Resourcing",
                "anchors": ["precarious simplificatory effects as", "punctualisations"],
                "quote": "if a network acts as a single block, then it disappears, to be replaced by the action itself and the seemingly simple author of that action... Actor network theorists sometimes talk of such precarious simplificatory effects as punctualisations",
                "whyRelevant": "为论文将复杂科研设施与机构抽象为网络单节点提供严格 ANT 理论定义，并揭示定向移除脆弱性的学理根源。",
            }
        ],
    },
    {
        "id": "L01-Q05",
        "paperId": 15,
        "paperCode": "L01",
        "num": 5,
        "type": "文献分析题",
        "title": "用“时间持久性（Durability）”与“空间流动性（Immutable Mobiles）”解释主论文非人载体持续权重差异",
        "moduleTag": "转译策略四律",
        "sectionTag": "L07 p.6",
        "difficulty": "困难",
        "stemMarkdown": (
            "主论文表 5 发现：高壁垒大科学设施、自然标本馆与标准化课程规程的平均持续实施年数达 $2.36$ 至 $2.88$ 年，高于机器人与数字制造类载体的 $1.50$ 至 $1.62$ 年；同时，香港中文大学流动气候博物馆 P38 与澳门大学流动科普车 P43 展现出跨社区传播能力。\n"
            "请结合 John Law 1992 年讲义第 6 页关于**持久性**与**不可变移动物**的论述，给出完整理论解释。"
        ),
        "options": [],
        "answerKeys": [],
        "answerMarkdown": (
            "**解答要点：**\n\n"
            "1. **时间维度的持久性策略（Durability）**：\n"
            "   - John Law 指出，思想与口头演讲极易消散，将网络关系具身化于建筑、文本与实体设备等更持久的材料中，可显著延长关系模式的存续时间。\n"
            "   - 对应主论文发现：N08 实体标本馆与展厅、N06 科考船与海岸保育站、N10 固化为教材和竞赛章程的课程规程，均将高校与合作方的协作固化于高持久度物质与文本载体中，因此平均持续年数达 $2.36$ 至 $2.88$ 年。\n"
            "   - 同时须注意持久性本身仍是关系效应，离开看守与维护经费的展馆依然可能闲置，这对应主论文去人类网络虽高密度却缺乏制度锚定的结论。\n"
            "2. **空间维度的流动性策略（Mobility / Immutable Mobiles）**：\n"
            "   - 流动性解决远距离行动问题，依托布鲁诺·拉图尔提出的“不可变移动物”（在空间移动过程中保持结构与信息形态稳定的标准化文本、展教套件与流动装置）建立转译中心与外围校园的连接。\n"
            "   - 对应主论文案例：澳门大学 P43 流动科普推广车、港中文 P38 流动气候博物馆及可复制发放的 N10 课程套件，正是把实验室知识打包为可在校际和社区稳定流转的不可变移动物，从而扩展传播覆盖半径。"
        ),
        "evidence": [
            {
                "docCode": "L07",
                "page": 6,
                "section": "The Strategies of Translation",
                "anchors": ["some materials are more durable", "immutable mobiles"],
                "quote": "a good ordering strategy is to embody a set of relations in durable materials... If durability is about ordering through time, then mobility is about ordering through space... transmitting of what Bruno Latour calls immutable mobiles",
                "whyRelevant": "直接解释主论文第 3.2 节中场馆/大科学设施高持续权重与流动科普载具跨空间传播的理论机制。",
            }
        ],
    },

    # --- L02: Easley & Kleinberg Ch.2 & Ch.3 ---
    {
        "id": "L02-Q01",
        "paperId": 16,
        "paperCode": "L02",
        "num": 1,
        "type": "单选题",
        "title": "连通分量（Connected Component）的两条严格数学条件",
        "moduleTag": "图连通性基础",
        "sectionTag": "L01 p.7–8",
        "difficulty": "基础",
        "stemMarkdown": (
            "依据 Easley 与 Kleinberg 康奈尔大学教材第 2 章第 7 至第 8 页，图 $G=(V,E)$ 的一个节点子集 $S \\subseteq V$ 构成连通分量，必须同时满足哪两条条件？"
        ),
        "options": [
            {"key": "A", "text": "子集内部任意两节点均有直接连边，且子集节点数不少于 3"},
            {"key": "B", "text": "子集内部任意两节点之间均存在路径相连，且该子集不被包含在任何更大的内部两两可达节点集合中（极大性）"},
            {"key": "C", "text": "子集节点数超过全图节点总数的 $50\\%$，且内部不存在环路"},
            {"key": "D", "text": "子集内部平均度高于全图平均度，且与其他节点之间仅有一条连边"},
        ],
        "answerKeys": ["B"],
        "answerMarkdown": (
            "**正确答案：B**\n\n"
            "1. **教材定义**：Easley 与 Kleinberg 在第 2 章第 7 至第 8 页严格指出，连通分量需满足：（i）内部任意两节点之间存在路径；（ii）极大性，即不属于任何更大的同样满足两两可达的节点集合。\n"
            "2. **反例检验**：教材指出图 2.5 中子集 $\\{F,G,H,J\\}$ 虽然内部两两可达，但因为被包含在更大的可达集合 $F\\text{--}M$ 内，违反条件（ii），不能称为连通分量。\n"
            "3. **主论文对应**：去非人后的纯人类网络 $G_{-N}$ 恰好分解为 3 个互不相交且各自极大的连通分量，规模分别为 $48$、$8$、$3$。"
        ),
        "evidence": [
            {
                "docCode": "L01",
                "page": 7,
                "section": "2.2 Paths and Connectivity",
                "anchors": ["connected component of a graph", "every node in the subset has a path"],
                "quote": "we say that a connected component of a graph (often shortened just to the term \"component\") is a subset of the nodes such that: (i) every node in the subset has a path to every other; and (ii) the subset is not part of some larger set with the property that every node can reach every other.",
                "whyRelevant": "为主论文计算连通分支数（1 裂变为 3）与最大连通子图占比 LCC 提供严格图论定义。",
            }
        ],
    },
    {
        "id": "L02-Q02",
        "paperId": 16,
        "paperCode": "L02",
        "num": 2,
        "type": "单选题",
        "title": "为何大型复杂网络中通常至多存在一个巨分量（Giant Component）",
        "moduleTag": "巨分量与缝合机理",
        "sectionTag": "L01 p.9",
        "difficulty": "基础",
        "stemMarkdown": (
            "Easley 与 Kleinberg 在第 2 章第 9 页分析“巨分量”性质时指出，真实复杂网络极少同时存在两个规模相当的巨分量。其核心图论理由是什么？"
        ),
        "options": [
            {"key": "A", "text": "图论定理禁止任何无向图拥有两个规模相等的连通分量"},
            {"key": "B", "text": "只要两个巨分量之间出现哪怕一条跨分量连边，二者便会立刻合并为单一巨分量"},
            {"key": "C", "text": "巨分量内部所有节点的度数必须严格相等"},
            {"key": "D", "text": "广度优先搜索算法只能识别出最大的一个分量"},
        ],
        "answerKeys": ["B"],
        "answerMarkdown": (
            "**正确答案：B**\n\n"
            "1. **教材推理**：第 2 章第 9 页指出，若存在两个各自包含大量节点的巨分量，只需其中任意一个节点与另一分量中任意一个节点之间形成**仅仅一条边**，两个分量就会瞬间合二为一。\n"
            "2. **主论文启示**：在纯人类网络 $G_{-N}$ 中，深圳子网（8 节点）与华工子网（3 节点）目前游离于 48 节点粤港澳主网之外；依据巨分量合并机制，只需在深大/南科大或华工与主网 8 校/共享社团之间建立一条正式跨校共办或共享资助连边，即可把孤立子网彻底并入区域主连通分量。"
        ),
        "evidence": [
            {
                "docCode": "L01",
                "page": 9,
                "section": "Giant Components",
                "anchors": ["giant component", "single edge from someone in the first"],
                "quote": "All it would take is a single edge from someone in the first of these components to someone in the second, and the two giant components would merge into a single component.",
                "whyRelevant": "揭示单条跨群桥接边对消除孤立子网的决定性杠杆效应，直接支撑主论文分析与第 5 节优化构想。",
            }
        ],
    },
    {
        "id": "L02-Q03",
        "paperId": 16,
        "paperCode": "L02",
        "num": 3,
        "type": "单选题",
        "title": "边的嵌入度（Embeddedness）与局部桥（Local Bridge）的精确关系",
        "moduleTag": "嵌入度与桥接边",
        "sectionTag": "L02 p.19–20",
        "difficulty": "进阶",
        "stemMarkdown": (
            "在 Easley 与 Kleinberg 教材第 3 章第 19 至第 20 页中，一条边的“嵌入度”定义为其两个端点的共同邻居数。"
            "据此，局部桥与嵌入度之间满足哪一精确等价关系？"
        ),
        "options": [
            {"key": "A", "text": "局部桥恰好是嵌入度严格等于 $0$ 的边，其两端点没有共同邻居"},
            {"key": "B", "text": "局部桥是嵌入度达到全网最大值的边，被最多三角形包围"},
            {"key": "C", "text": "局部桥的两端点度数必然都等于 $1$"},
            {"key": "D", "text": "嵌入度为 $0$ 的边一定能提供比高嵌入度边更强的声誉约束和信任保障"},
        ],
        "answerKeys": ["A"],
        "answerMarkdown": (
            "**正确答案：A**\n\n"
            "1. **等价定义**：第 3 章第 20 页明确给出结论——局部桥正是嵌入度为 $0$ 的边，因为其两端点不存在共同邻居（删除该边后两端点间最短距离至少增至 3 或断连）。\n"
            "2. **信任与风险权衡**：高嵌入度边由于存在共同熟人监督，更容易产生信任与声誉约束；而零嵌入度的局部桥虽然缺乏共同熟人保障、协调风险更高，却是跨群获取异质信息与资源的唯一通道。"
        ),
        "evidence": [
            {
                "docCode": "L02",
                "page": 20,
                "section": "3.5 Closure, Structural Holes, and Social Capital",
                "anchors": ["local bridges are precisely the edges that have an embeddedness of zero"],
                "quote": "we observe that local bridges are precisely the edges that have an embeddedness of zero -- since they were deﬁned as those edges whose endpoints have no neighbors in common.",
                "whyRelevant": "精确定义局部桥与嵌入度，帮助理解主论文中跨法域合作边脆弱但桥接价值高的结构特性。",
            }
        ],
    },
    {
        "id": "L02-Q04",
        "paperId": 16,
        "paperCode": "L02",
        "num": 4,
        "type": "推导与计算题",
        "title": "结合图 3.11 推导 Burt 结构洞的三大桥接优势，并对比 Coleman 闭合社会资本",
        "moduleTag": "结构洞与社会资本",
        "sectionTag": "L02 p.20–22",
        "difficulty": "进阶",
        "stemMarkdown": (
            "参照 Easley 与 Kleinberg 教材第 3 章第 19 至第 22 页中节点 A（位于高聚类单一密集群体中心）与节点 B（跨越多个局部桥、占据结构洞）的对照：\n"
            "1. 列出 Burt 理论中节点 B 跨越结构洞所获得的三类结构优势。\n"
            "2. 说明 Coleman 的闭合资本（closure / bonding）与 Burt 的桥接资本（brokerage / bridging）分别对应主论文中的哪两类区域协同形态。"
        ),
        "options": [],
        "answerKeys": [],
        "answerMarkdown": (
            "**解答过程：**\n\n"
            "1. **Burt 结构洞赋予节点 B 的三类优势（教材第 21 页）**：\n"
            "   - **信息先机优势**：在有限精力约束下，连接多个互不直接往来的子群，从而比高冗余节点更早获得非重复异质信息。\n"
            "   - **创新综合放大优势**：创新常源于把不同专业群体中各自已知但此前未结合的想法进行跨界整合，节点 B 居于多群交汇口，具备组合创新条件。\n"
            "   - **守门与调度优势**：节点 B 调节外部群体 C、D 与自身群体之间的信息通道，具备中介协调与资源调度权。\n"
            "2. **与主论文区域形态对应**：\n"
            "   - **Coleman 闭合型资本（高嵌入式闭合）**：对应**澳门子网**，澳门大学、澳科大与特区科技基金、澳门科学馆、两大教育社团形成高重叠闭合连结，人网连通率达 $100.0\\%$，信任与制度履约极稳定。\n"
            "   - **Burt 桥接型资本（低限制度、高有效规模）**：对应全网中的 **N10 课程赛事规程**（限制度 $0.1171$、有效规模 $47.17$）以及纯人类网中的**中山大学、香港科技大学、香港大学与中国银行香港**，跨越粤港澳三法域与不同高校群体发挥跨界桥接作用。"
        ),
        "evidence": [
            {
                "docCode": "L02",
                "page": 21,
                "section": "3.5 Structural Holes",
                "anchors": ["spans a structural hole", "early access to information", "ampliﬁer for creativity"],
                "quote": "node B, with her multiple local bridges, spans a structural hole in the organization -- the \"empty space\" in the network between two sets of nodes that do not otherwise interact closely.",
                "whyRelevant": "为主论文表 7 的 Burt 限制度与有效规模测度以及澳/港/粤区域结构差异提供直接教材理论支撑。",
            }
        ],
    },
    {
        "id": "L02-Q05",
        "paperId": 16,
        "paperCode": "L02",
        "num": 5,
        "type": "推导与计算题",
        "title": "对比图划分中的分裂法（Girvan–Newman）与凝聚法，说明为何仅删局部桥不足以切分社区",
        "moduleTag": "社区划分方法论",
        "sectionTag": "L02 p.26–27",
        "difficulty": "进阶",
        "stemMarkdown": (
            "依据 Easley 与 Kleinberg 教材第 3 章第 26 至第 27 页：\n"
            "1. 区分**分裂法（Divisive）**与**凝聚法（Agglomerative）**在社区识别方向上的差异。\n"
            "2. 给出教材列出的两条理由，证明“仅仅删除图中的桥与局部桥”不足以完成一般复杂网络的社区划分，并说明由此引出的**介数（Betweenness）**概念。"
        ),
        "options": [],
        "answerKeys": [],
        "answerMarkdown": (
            "**解答过程：**\n\n"
            "1. **两类方法方向对比（教材第 26 页）**：\n"
            "   - **分裂法（自顶向下）**：识别并逐步移除连接稠密区域之间的跨群连边，使完整网络逐层裂解为嵌套社区。\n"
            "   - **凝聚法（自底向上）**：从最紧密相连的节点对或小团簇出发，逐轮合并高相似度子群（主论文采用的 Louvain 算法即属于基于模块度优化的自底向上多层级凝聚启发式算法）。\n"
            "2. **仅删局部桥失效的两条原因（教材第 27 页）**：\n"
            "   - **排序缺失**：当图中存在多条桥时，局部桥定义无法判断哪一条桥处于更核心的跨群瓶颈位置、应优先删除。\n"
            "   - **无桥可删**：在许多具有清晰社区结构的真实网络中，每一条边都可能至少属于一个三角形，因而整张图不存在任何嵌入度为 $0$ 的局部桥，局部桥策略直接失效。\n"
            "3. **引出介数概念**：因此 Girvan–Newman 改用**经过每条边或节点的最短路径流量（介数）**度量其跨群瓶颈强度，该概念亦与主论文表 7 采用加权节点中介中心性识别跨校、跨载体核心枢纽一脉相承。"
        ),
        "evidence": [
            {
                "docCode": "L02",
                "page": 27,
                "section": "3.6 The Notion of Betweenness",
                "anchors": ["not strong enough, for two reasons", "First, when there are several bridges"],
                "quote": "the problem is simply that it's not strong enough, for two reasons. First, when there are several bridges, it doesn't tell us which to remove ﬁrst... Second, there can be graphs where no edge is even a local bridge, because every edge belongs to a triangle",
                "whyRelevant": "解释为何社区结构识别与瓶颈节点测度必须超越简单局部桥，上升到最短路径介数与模块度框架。",
            }
        ],
    },

    # --- L03: Latora 2001 + Newman 2004/2006 + Blondel 2008 ---
    {
        "id": "L03-Q01",
        "paperId": 17,
        "paperCode": "L03",
        "num": 1,
        "type": "推导与计算题",
        "title": "从并行通信假设推导 Latora–Marchiori 全局效率公式，并证明其克服断网发散缺陷",
        "moduleTag": "全局效率推导",
        "sectionTag": "L03 p.2",
        "difficulty": "进阶",
        "stemMarkdown": (
            "依据 Latora 与 Marchiori 2001 年论文第 2 页：\n"
            "1. 写出节点对 $(i,j)$ 通信效率 $\\epsilon_{ij}$ 与全网平均全局效率 $E_{\\mathrm{glob}}(G)$ 的定义式。\n"
            "2. 设网络中仅有一个孤立节点与其余 $N-1$ 个节点断开，分别计算传统特征路径长度倒数 $1/L$ 与全局效率 $E_{\\mathrm{glob}}(G)$ 的表现，说明为何主论文第 4.1 节必须采用 $E_{\\mathrm{glob}}$ 评估去非人断网后的纯人类网络。"
        ),
        "options": [],
        "answerKeys": [],
        "answerMarkdown": (
            "**解答过程：**\n\n"
            "1. **公式定义（Latora & Marchiori 2001, Eq. 1）**：\n"
            "   - 假设所有节点并行交换信息，节点 $i$ 与 $j$ 之间的通信效率定义为最短路径距离的倒数：$\\epsilon_{ij} = 1 / d_{ij}$；若 $i$ 与 $j$ 之间不存在路径，则 $d_{ij} = +\\infty$，自然约定 $\\epsilon_{ij} = 0$。\n"
            "   - 对全部 $N(N-1)$ 个有序不同节点对取平均，得到全局效率：\n"
            "$$E_{\\mathrm{glob}}(G) = \\frac{1}{N(N-1)} \\sum_{i \\neq j \\in G} \\frac{1}{d_{ij}}$$\n"
            "2. **断网情形对比**：\n"
            "   - 特征路径长度 $L = \\frac{1}{N(N-1)}\\sum_{i\\neq j} d_{ij}$ 对距离直接求算术平均。只要图中存在任意一对不连通节点使 $d_{ij}=+\\infty$，立即导致 $L=+\\infty$，从而 $1/L = 0$，彻底丧失区分“轻度断裂”与“重度碎裂”的能力。\n"
            "   - 在 $E_{\\mathrm{glob}}(G)$ 中，断开节点对仅贡献 $1/+\\infty = 0$，其余仍连通的分量内部路径继续贡献正值 $1/d_{ij}$，因此即使在主论文纯人类网络裂变为 3 个分支或单年网络裂变为 8 个分支时，仍可给出精确可比的加权效率数值（$0.6129$ 对 $0.1200$）。"
        ),
        "evidence": [
            {
                "docCode": "L03",
                "page": 2,
                "section": "Eq. (1) Global Efficiency",
                "anchors": ["When there is no path in the graph", "average eﬃciency of G"],
                "quote": "When there is no path in the graph between i and j, dij = +∞ and consistently εij = 0. The average efficiency of G can be defined as: E(G) = 1/[N(N-1)] Σ_{i≠j} 1/dij.",
                "whyRelevant": "直接对应主论文表 3、表 6、表 8 及 `01_build_and_analyze_ant_data.py` 第 919–932 行加权全局效率计算函数。",
            }
        ],
    },
    {
        "id": "L03-Q02",
        "paperId": 17,
        "paperCode": "L03",
        "num": 2,
        "type": "推导与计算题",
        "title": "利用 Newman (2004) 多重图映射推导加权节点强度与随机游走转移概率",
        "moduleTag": "加权网络映射",
        "sectionTag": "L04 p.2",
        "difficulty": "基础",
        "stemMarkdown": (
            "在 M. E. J. Newman 2004 年论文《Analysis of weighted networks》第 2 页中，作者提出将非负整数权重的加权网络映射为无权多重图（把权重为 $w$ 的边替换为 $w$ 条平行单位边）。\n"
            "请依据该映射推导：\n"
            "1. 加权网络中节点 $i$ 的广义度（即主论文中的节点强度 $s_i$）公式。\n"
            "2. 节点 $i$ 处随机游走跳向邻居 $j$ 的一步转移概率 $P_{ij}$。"
        ),
        "options": [],
        "answerKeys": [],
        "answerMarkdown": (
            "**解答过程：**\n\n"
            "1. **加权节点强度推导（Eq. 5）**：\n"
            "   - 将每条权重为 $A_{ij} \\in \\mathbb{Z}_{\\ge 0}$ 的边拆分为 $A_{ij}$ 条平行单位边后，节点 $i$ 在多重图上关联的总边数为所有平行边之和：\n"
            "$$s_i = k_i = \\sum_{j} A_{ij}$$\n"
            "   - 在主论文中，当 $A_{ij}$ 取两行动者共同参与项目的持续年数累计权时，$s_i$ 即为表 7 报告的节点加权强度（例如 N10 的节点强度 $256$）。\n"
            "2. **随机游走转移概率推导（Eq. 7）**：\n"
            "   - 在多重图上按等概率随机选择节点 $i$ 的一条关联平行边，选中通往邻居 $j$ 的 $A_{ij}$ 条平行边之一的概率为：\n"
            "$$P_{ij} = \\frac{A_{ij}}{\\sum_{l} A_{il}} = \\frac{A_{ij}}{k_i}$$\n"
            "   - 这一比例权重 $p_{ij}=A_{ij}/s_i$ 同样构成了主论文计算 Burt 结构洞限制度时的投入占比矩阵。"
        ),
        "evidence": [
            {
                "docCode": "L04",
                "page": 2,
                "section": "II.A Some simple examples",
                "anchors": ["every edge of weight n", "sum of the weights of the edges attached"],
                "quote": "every edge of weight n is replaced with n parallel edges of weight 1 each, connecting the same vertices... the degree ki of a vertex i in a weighted network is the sum of the weights of the edges attached to it: ki = Σ_j Aij.",
                "whyRelevant": "提供主论文节点加权强度、平均节点强度与 Burt 相对边权占比的数学原典推导。",
            }
        ],
    },
    {
        "id": "L03-Q03",
        "paperId": 17,
        "paperCode": "L03",
        "num": 3,
        "type": "单选题",
        "title": "Newman (2004) 关于“分裂式社区发现中为何不可直接用 d = 1/w 删边”的方法警示",
        "moduleTag": "逆权距离适用辨析",
        "sectionTag": "L04 p.5",
        "difficulty": "困难",
        "stemMarkdown": (
            "主论文在计算**加权最短路径效率与节点中介中心性**时采用 $d_{ij}=1/w_{ij}$，而在识别**社区划分**时采用加权 Louvain 模块度，未采用“基于 $d=1/w$ 的 Girvan–Newman 分裂删边”。"
            "依据 Newman 2004 年论文第 5 页的论证，若在分裂式删边社区算法中直接取 $d=1/w$ 并迭代删除最高边介数边，会出现何种反直觉错误？"
        ),
        "options": [
            {"key": "A", "text": "Dijkstra 算法无法在正实数权重 $1/w$ 上收敛"},
            {"key": "B", "text": "强连接边因距离 $1/w$ 极短而吸引大量最短路径经过，获得极高边介数，导致分裂算法反而优先切断社区内部最紧密的强连接"},
            {"key": "C", "text": "所有边的介数会恒等于 $0$，算法无法执行第一步"},
            {"key": "D", "text": "该做法会把所有节点归入同一个社区而不做任何切分"},
        ],
        "answerKeys": ["B"],
        "answerMarkdown": (
            "**正确答案：B**\n\n"
            "1. **Newman 第 5 页论证**：取边长与边权成反比 $d_{ij}=1/w_{ij}$ 时，合作最紧密、权重最大的节点对之间有效距离极短，因此全网测地路径会优先流经这些强连接边，赋予它们很高的介数；如果据此执行“删除最高介数边”的社区分裂算法，就会把本应留在同一社区内部的强关系对强行拆散。\n"
            "2. **对主论文方法选择的正面辩护**：\n"
            "   - 度量**高效传输与核心枢纽**（加权全局效率、节点加权中介中心性）时，强连接吸引最短路径恰恰反映骨干通道的高效率与枢纽掌控力，因此 $d=1/w$ 合理；\n"
            "   - 进行**社区发现**时，主论文没有用逆权分裂删边，而是采用直接以边权 $A_{ij}$ 衡量社区内凝聚强度的加权 Louvain 模块度优化，恰恰规避了 Newman 指出的这一陷阱。"
        ),
        "evidence": [
            {
                "docCode": "L04",
                "page": 5,
                "section": "II.C Community structure in weighted networks",
                "anchors": ["vary inversely with its weight", "deliberately separates such pairs"],
                "quote": "closely connected pairs will tend to attract a lot of paths and acquire high betweenness. This means that, as a general rule, we are more likely to remove edges between well connected pairs than we are between poorly connected pairs... deliberately separates such pairs",
                "whyRelevant": "深刻阐明为何主论文在路径效率/中介中心性上使用 d=1/w，而在社区划分上采用加权模块度优化。",
            }
        ],
    },
    {
        "id": "L03-Q04",
        "paperId": 17,
        "paperCode": "L03",
        "num": 4,
        "type": "推导与计算题",
        "title": "拆解 Blondel et al. (2008) Louvain 算法的两阶段流程与加权模块度增益公式",
        "moduleTag": "Louvain 算法推导",
        "sectionTag": "L05 p.2–4",
        "difficulty": "困难",
        "stemMarkdown": (
            "依据 Blondel 等人 2008 年 Louvain 算法原典第 2 至第 4 页：\n"
            "1. 写出加权网络模块度 $Q$ 的精确定义式，并解释其中 $A_{ij}$、$k_i$、$m$ 与 $\\delta(c_i,c_j)$ 的含义。\n"
            "2. 概括 Louvain 单轮迭代（Pass）包含的两个阶段，以及第二阶段聚合社区时社区内部连边如何转化为新网络的边权。"
        ),
        "options": [],
        "answerKeys": [],
        "answerMarkdown": (
            "**解答过程：**\n\n"
            "1. **加权模块度公式（Blondel et al. 2008, Eq. 1）**：\n"
            "$$Q = \\frac{1}{2m} \\sum_{i,j} \\left[ A_{ij} - \\frac{k_i k_j}{2m} \\right] \\delta(c_i, c_j)$$\n"
            "   - 其中 $A_{ij}$ 为节点 $i$ 与 $j$ 之间的边权（主论文中为共同项目持续年数和），$k_i = \\sum_j A_{ij}$ 为节点 $i$ 关联边权总和，$m = \\frac{1}{2}\\sum_{i,j} A_{ij}$ 为全网总边权，$\\delta(c_i,c_j)$ 在 $i,j$ 属同一社区时取 $1$，否则取 $0$。\n"
            "2. **两阶段迭代流程（第 4 至第 5 页）**：\n"
            "   - **第一阶段（局部模块度优化）**：初始时每个节点自成社区；依次考察节点 $i$ 移入各邻居社区 $C$ 的模块度增量 $\\Delta Q$：\n"
            "$$\\Delta Q = \\left[\\frac{\\Sigma_{\\mathrm{in}} + k_{i,\\mathrm{in}}}{2m} - \\left(\\frac{\\Sigma_{\\mathrm{tot}} + k_i}{2m}\\right)^2\\right] - \\left[\\frac{\\Sigma_{\\mathrm{in}}}{2m} - \\left(\\frac{\\Sigma_{\\mathrm{tot}}}{2m}\\right)^2 - \\left(\\frac{k_i}{2m}\\right)^2\\right]$$\n"
            "     将 $i$ 移入使 $\\Delta Q > 0$ 且最大的社区，循环遍历直至达到局部极大值。\n"
            "   - **第二阶段（社区网络聚合）**：把第一阶段得到的每个社区缩并为新网络的一个超节点；两社区之间所有跨界边的权重之和成为新超节点间的边权，而**同一社区内部所有连边的权重之和转化为该超节点的自环（self-loop）权重**，随后返回第一阶段迭代直至 $Q$ 不再增加。"
        ),
        "evidence": [
            {
                "docCode": "L05",
                "page": 2,
                "section": "1. Introduction (Eq. 1)",
                "anchors": ["In the case of weighted networks", "density of links inside communities"],
                "quote": "The modularity of a partition is a scalar value between -1 and 1 that measures the density of links inside communities as compared to links between communities... Q = 1/(2m) Σ_{i,j} [Aij - ki kj/(2m)] δ(ci, cj).",
                "whyRelevant": "主论文 Python NetworkX 与 R igraph 复核 Louvain 模块度（0.2843 对 0.6450）的直接数学与算法依据。",
            },
            {
                "docCode": "L05",
                "page": 4,
                "section": "2. Method (Eq. 2)",
                "anchors": ["Our algorithm is divided in two phases", "gain in modularity"],
                "quote": "Our algorithm is divided in two phases that are repeated iteratively... Part of the algorithm efficiency results from the fact that the gain in modularity ΔQ obtained by moving an isolated node i into a community C can easily be computed",
                "whyRelevant": "阐明为何 Louvain 结果会受节点遍历次序轻微影响，从而解释主论文为何固定随机种子 seed=2026 确保复现。",
            },
        ],
    },
    {
        "id": "L03-Q05",
        "paperId": 17,
        "paperCode": "L03",
        "num": 5,
        "type": "单选题",
        "title": "Newman (2006) 模块度中的零模型项 kᵢkⱼ/(2m) 的概率含义",
        "moduleTag": "模块度零模型",
        "sectionTag": "L06 p.2–3",
        "difficulty": "进阶",
        "stemMarkdown": (
            "在 Newman 2006 年 PNAS 预印本关于模块度矩阵 $B_{ij} = A_{ij} - P_{ij}$ 的推导中，随机零模型期望边数（或期望边权）取为 $P_{ij} = k_i k_j / (2m)$。"
            "该表达式背后保持不变的网络约束是什么？"
        ),
        "options": [
            {"key": "A", "text": "假设任意两个节点无论度大小，相连概率完全相同且等于固定常数"},
            {"key": "B", "text": "在保持每个节点原有度数（或加权强度）$k_i$ 不变的前提下随机重连边端（配置模型），使社团判定超越单纯度分布差异"},
            {"key": "C", "text": "假设网络中不能存在任何跨社区连边"},
            {"key": "D", "text": "要求所有社区包含完全相同数量的节点"},
        ],
        "answerKeys": ["B"],
        "answerMarkdown": (
            "**正确答案：B**\n\n"
            "1. **零模型原理**：若仅要求社区内部边数多于外部，则会把高连接枢纽之间的必然连边误判为社区；模块度将观测边权 $A_{ij}$ 与**保持各节点度/强度序列不变的配置模型随机期望 $k_i k_j / (2m)$** 做差，只有显著超出随机重连预期的内部凝聚才会贡献正模块度。\n"
            "2. **解释纯非人网 $Q=0.0786$**：在主论文纯非人网络中，10 类载体几乎两两全连（密度 $0.8444$），实际共现与配置模型期望非常接近，因此模块度趋近于 $0$，说明非人载体之间不存在割裂的孤岛社区。"
        ),
        "evidence": [
            {
                "docCode": "L06",
                "page": 2,
                "section": "Modularity Definition",
                "anchors": ["expected number of edges", "if edges are placed at random"],
                "quote": "The modularity is, up to a multiplicative constant, the number of edges falling within groups minus the expected number in an equivalent network with edges placed at random.",
                "whyRelevant": "解释主论文纯非人网络密度高达 0.8444 但模块度仅 0.0786、而纯人类网络模块度飙升至 0.6450 的统计含义。",
            }
        ],
    },
]
