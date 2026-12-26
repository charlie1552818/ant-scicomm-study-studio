import argparse
import csv
import json
import math
import pathlib
import random
import re
import sys

import docx
from docx.shared import Cm, Pt
from docx.oxml.ns import qn

BASE_DIR = pathlib.Path(__file__).resolve().parents[2]
CD_DIR = BASE_DIR / "data" / "coded_dataset"
RAW_DIR = BASE_DIR / "data" / "raw_projects"
FU_DIR = BASE_DIR / "data" / "raw_followup_2026"
ICR_DIR = BASE_DIR / "data" / "intercoder_reliability"

BINARY_VARS = ["T", "H", "C", "X", "R", "V", "fund"]
CARRIER_CODES = [f"N{i:02d}" for i in range(1, 11)]
FUND_PAT = re.compile("经费|资助|资金|基金")
SEED = 20261223

CODING_RULES = [
    ("T", "技术中介", "0 / 1", "官方资料明确披露具体仪器、工程装置、科研设施、标本馆或标准课程规程记 1", "仅提及一般科普讲座且无具名技术载体记 0"),
    ("H", "互动体验", "0 / 1", "明确记录动手实操、实验演示、作品制作、竞赛或现场问答互动记 1", "纯单向宣讲且无互动体验记录记 0"),
    ("C", "合作/支持", "0 / 1", "披露具名校外机构参与联合主办、协办、课程执行、技术支持或资金资助记 1", "仅高校校内院系自主开展且无具名校外机构记 0"),
    ("X", "跨法域正式共办", "0 / 1", "广东、香港、澳门不同法域至少两家机构正式共同主办或协办记 1", "仅接待跨境受众来访但无机构共办关系记 0"),
    ("R", "项目跨年实施", "0 / 1", "同一具名项目至少在两个不同年份或学年具有公开实施记录记 1", "仅查得单一年份或单轮次实施记录记 0"),
    ("V", "跨境受众来访", "0 / 1", "官方资料明确记录来自其他法域的师生或公众参与现场活动记 1", "仅面向本地受众或未披露受众来源地记 0"),
    ("duration_years", "连边权重 w（持续实施年数）", "1 至 5", "按公开档案与 2026 年 12 月回查确认的实际举办年数赋整数 1 至 5", "筹备签约年份不计入实际实施年数"),
    ("fund", "F 经费资助关系", "0 / 1", "校外合作机构提供资源记录含“经费”“资助”“资金”或“基金”记 1", "仅提供场地、组织联络或荣誉支持记 0"),
    ("nonhuman_codes", "标准化非人载体 N01—N10", "多选分号分隔", "按载体功能映射至器材类 N01/N03/N04、设施类 N05/N06/N07/N09 与通用类 N02/N08/N10", "未在官方资料中具名提及的载体不予推断赋值"),
]

CARRIER_DESC = [
    ("N01", "器材类", "机器人与无人机系统", "机器狗、水下机器人、自主无人机、无人艇套件等"),
    ("N02", "通用类", "精密分析与工程实验设备", "化学与材料实验仪器、工程实训设备、精密测量装置等"),
    ("N03", "器材类", "数字制造与创客装备", "3D 打印、激光切割加工、开源硬件、电子机电拼装装置等"),
    ("N04", "器材类", "人工智能与数字交互媒介", "人工智能平台、虚拟现实 VR、交互软件与数字展演终端等"),
    ("N05", "设施类", "航天卫星与空间探测设施", "科普卫星、卫星地面测控站、空间探测与行星观测装置等"),
    ("N06", "设施类", "海洋科考与海岸生态设施", "大型科考船、海岸生态观测站、海洋生物与地质科考设施等"),
    ("N07", "设施类", "生命医学与模式生物载体", "实验动物中心、斑马鱼模式生物平台、生命医学实验设施等"),
    ("N08", "通用类", "自然标本馆与专题科普展厅", "地质博物馆、植物标本馆、气候变化博物馆与专题展厅等"),
    ("N09", "设施类", "流动科普载具与野外考场", "流动科普推广车、移动气候博物馆、海岸与野外地质考场等"),
    ("N10", "通用类", "标准化 STEAM 课程与赛事规程", "成体系的 STEAM 课程大纲、研学手册、青少年科创赛事规程等"),
]


def load_coder1():
    p_rows = list(csv.DictReader(open(CD_DIR / "01_gba_46_projects_coding.csv", encoding="utf-8-sig")))
    h_rows = list(csv.DictReader(open(CD_DIR / "02_human_external_actors.csv", encoding="utf-8-sig")))
    fund_ids = {r["id"] for r in h_rows if FUND_PAT.search(r["resource_type"])}
    out = {}
    for r in p_rows:
        item = dict(r)
        item["fund"] = 1 if r["id"] in fund_ids else 0
        for v in ["T", "H", "C", "X", "R", "V", "duration_years"]:
            item[v] = int(r[v])
        item["codes_set"] = {c.strip() for c in r["nonhuman_codes"].split(";") if c.strip()}
        out[r["id"]] = item
    return p_rows, out


def find_raw_text(pid):
    matches = sorted(RAW_DIR.glob(f"{pid}_*.txt"))
    parts = []
    fnames = []
    for mp in matches:
        fnames.append(mp.name)
        parts.append(mp.read_text(encoding="utf-8", errors="replace").strip())
    fu_matches = sorted(FU_DIR.glob(f"{pid}_*.txt"))
    for fp in fu_matches:
        fnames.append(f"raw_followup_2026/{fp.name}")
        parts.append(f"[2026回查记录 {fp.name}] " + fp.read_text(encoding="utf-8", errors="replace").strip())
    joined = "\n".join(parts)
    joined_clean = re.sub(r"\s+", " ", joined).strip()
    return "; ".join(fnames), joined_clean[:1200]


def stratified_sample_ids(p_rows, target_n=15):
    rng = random.Random(SEED)
    by_stratum = {}
    for r in p_rows:
        ut = "理工" if "理工" in r["uni_type"] else "综合"
        st = f"{r['region']}，{ut}"
        by_stratum.setdefault(st, []).append(r["id"])
    quotas = {}
    remainders = []
    used = 0
    for st, ids in sorted(by_stratum.items()):
        exact = target_n * len(ids) / len(p_rows)
        q = max(1, int(math.floor(exact)))
        quotas[st] = min(q, len(ids))
        used += quotas[st]
        remainders.append((exact - math.floor(exact), st))
    remainders.sort(reverse=True)
    idx = 0
    while used < target_n and idx < len(remainders):
        st = remainders[idx][1]
        if quotas[st] < len(by_stratum[st]):
            quotas[st] += 1
            used += 1
        idx += 1
    while used > target_n:
        st_max = max(quotas, key=lambda k: quotas[k])
        quotas[st_max] -= 1
        used -= 1
    picked = []
    for st, ids in sorted(by_stratum.items()):
        pool = list(ids)
        rng.shuffle(pool)
        picked.extend(pool[:quotas[st]])
    picked.sort(key=lambda x: int(x[1:]))
    return picked, quotas


def write_blind_csv(out_path, p_rows, selected_ids):
    fields = [
        "id", "region", "uni_type", "university", "title", "years", "official_url",
        "raw_text_files", "raw_text_excerpt",
        "T", "H", "C", "X", "R", "V", "duration_years", "fund", "nonhuman_codes", "coder2_notes",
    ]
    sel = set(selected_ids)
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in p_rows:
            if r["id"] not in sel:
                continue
            fnames, excerpt = find_raw_text(r["id"])
            w.writerow({
                "id": r["id"],
                "region": r["region"],
                "uni_type": r["uni_type"],
                "university": r["university"],
                "title": r["title"],
                "years": r["years"],
                "official_url": r["official_url"],
                "raw_text_files": fnames,
                "raw_text_excerpt": excerpt,
                "T": "", "H": "", "C": "", "X": "", "R": "", "V": "",
                "duration_years": "", "fund": "", "nonhuman_codes": "", "coder2_notes": "",
            })


def write_coding_manual(sample_ids, quotas):
    md_lines = [
        "# 粤港澳大湾区高校科技传播项目双人独立编码规则手册",
        "",
        "## 一、盲评工作说明",
        "",
        f"1. 抽样方式：按“地区 × 高校学科类型”共 6 层等比例分层随机抽取 {len(sample_ids)} 项，固定随机种子 `{SEED}`，占全样本 46 项的 {100 * len(sample_ids) / 46:.1f}%。",
        "2. 抽样编号：" + "、".join(sample_ids) + "。",
        "3. 各层抽取数量：" + "，".join(f"{k} {v} 项" for k, v in sorted(quotas.items())) + "。",
        "4. 独立操作要求：第二位编码员仅依据 `02_blind_sample_15_for_coder2.csv`（或全样本 `03_blind_full_46_for_coder2.csv`）中的原始官网文本与对应 `data/raw_projects/` 全文独立填报，全程不查阅主编码表 `01_gba_46_projects_coding.csv`。",
        "5. 填报完成后，运行 `python build/python/07_intercoder_reliability.py --evaluate data/intercoder_reliability/02_blind_sample_15_for_coder2.csv` 自动计算各项指标并生成分歧裁定清单。",
        "",
        "## 二、核心变量编码规则表",
        "",
        "| 变量代码 | 指标名称 | 取值规则 | 正向判定标准 | 排除与边界说明 |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for row in CODING_RULES:
        md_lines.append(f"| `{row[0]}` | {row[1]} | {row[2]} | {row[3]} | {row[4]} |")
    md_lines.extend([
        "",
        "## 三、10 类标准化非人载体归类表",
        "",
        "| 编号 | 载体分组 | 载体类别名称 | 典型具体载体示例 |",
        "| :--- | :--- | :--- | :--- |",
    ])
    for row in CARRIER_DESC:
        md_lines.append(f"| `{row[0]}` | {row[1]} | {row[2]} | {row[3]} |")
    (ICR_DIR / "01_coding_manual.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    doc = docx.Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2.54)
        sec.bottom_margin = Cm(2.54)
        sec.left_margin = Cm(3.17)
        sec.right_margin = Cm(3.17)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(11)

    p_title = doc.add_paragraph()
    r_t = p_title.add_run("粤港澳大湾区高校科技传播项目双人独立编码规则手册")
    r_t.bold = True
    r_t.font.size = Pt(15)
    r_t.font.name = "黑体"
    r_t._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")

    doc.add_paragraph(
        f"分层抽样共 {len(sample_ids)} 项（占全样本 {100 * len(sample_ids) / 46:.1f}%，种子 {SEED}）："
        + "、".join(sample_ids)
        + "。请第二位编码员仅依据盲评 CSV 与 data/raw_projects/ 原始文本独立完成填报。"
    )

    t1 = doc.add_table(rows=1 + len(CODING_RULES), cols=5)
    t1.style = "Table Grid"
    for ci, h in enumerate(["变量", "指标名称", "取值", "正向判定标准", "排除说明"]):
        t1.rows[0].cells[ci].text = h
    for ri, row in enumerate(CODING_RULES, start=1):
        for ci, val in enumerate(row):
            t1.rows[ri].cells[ci].text = val

    doc.add_paragraph("")
    t2 = doc.add_table(rows=1 + len(CARRIER_DESC), cols=4)
    t2.style = "Table Grid"
    for ci, h in enumerate(["编号", "分组", "载体类别名称", "典型具体载体示例"]):
        t2.rows[0].cells[ci].text = h
    for ri, row in enumerate(CARRIER_DESC, start=1):
        for ci, val in enumerate(row):
            t2.rows[ri].cells[ci].text = val

    doc.save(str(ICR_DIR / "01_coding_manual.docx"))


def binary_metrics(y1, y2):
    n = len(y1)
    agree = sum(1 for a, b in zip(y1, y2) if a == b)
    po = agree / n
    p1_1 = sum(y1) / n
    p2_1 = sum(y2) / n
    pe_kappa = p1_1 * p2_1 + (1.0 - p1_1) * (1.0 - p2_1)
    kappa = None if abs(1.0 - pe_kappa) < 1e-12 else (po - pe_kappa) / (1.0 - pe_kappa)
    pi1 = (p1_1 + p2_1) / 2.0
    pe_gwet = 2.0 * pi1 * (1.0 - pi1)
    ac1 = 1.0 if abs(1.0 - pe_gwet) < 1e-12 else (po - pe_gwet) / (1.0 - pe_gwet)
    total_vals = 2 * n
    n1 = sum(y1) + sum(y2)
    n0 = total_vals - n1
    do = (n - agree) / n
    de = (2.0 * n1 * n0) / (total_vals * (total_vals - 1)) if total_vals > 1 else 0.0
    alpha = None if de < 1e-12 else 1.0 - do / de
    return {
        "n": n,
        "agree": agree,
        "po": round(po, 4),
        "cohen_kappa": None if kappa is None else round(kappa, 4),
        "gwet_ac1": round(ac1, 4),
        "krippendorff_alpha": None if alpha is None else round(alpha, 4),
    }


def interval_alpha(y1, y2):
    n = len(y1)
    agree = sum(1 for a, b in zip(y1, y2) if a == b)
    po = agree / n
    do = sum((a - b) ** 2 for a, b in zip(y1, y2)) / n
    vals = list(y1) + list(y2)
    m = len(vals)
    sum_sq = 0.0
    for i in range(m):
        for j in range(i + 1, m):
            sum_sq += (vals[i] - vals[j]) ** 2
    de = (2.0 * sum_sq) / (m * (m - 1)) if m > 1 else 0.0
    alpha = None if de < 1e-12 else 1.0 - do / de
    return {
        "n": n,
        "exact_agree": agree,
        "po": round(po, 4),
        "krippendorff_alpha_interval": None if alpha is None else round(alpha, 4),
    }


def generate_blind_package():
    ICR_DIR.mkdir(parents=True, exist_ok=True)
    p_rows, _ = load_coder1()
    sample_ids, quotas = stratified_sample_ids(p_rows, target_n=15)
    write_blind_csv(ICR_DIR / "02_blind_sample_15_for_coder2.csv", p_rows, sample_ids)
    write_blind_csv(ICR_DIR / "03_blind_full_46_for_coder2.csv", p_rows, [r["id"] for r in p_rows])
    write_coding_manual(sample_ids, quotas)
    meta = {
        "seed": SEED,
        "sample_n": len(sample_ids),
        "total_n": len(p_rows),
        "sample_pct": round(100.0 * len(sample_ids) / len(p_rows), 1),
        "sample_ids": sample_ids,
        "strata_quotas": quotas,
    }
    (ICR_DIR / "sample_manifest.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated blind coding package in {ICR_DIR}: n={len(sample_ids)}/{len(p_rows)} ({meta['sample_pct']}%)")
    print("Sample IDs:", ", ".join(sample_ids))


def evaluate_coder2(coder2_csv):
    _, c1 = load_coder1()
    rows2 = list(csv.DictReader(open(coder2_csv, encoding="utf-8-sig")))
    completed = [r for r in rows2 if r["T"].strip() != ""]
    if not completed:
        print("No completed rows found in", coder2_csv)
        sys.exit(2)

    results = {"evaluated_file": str(coder2_csv), "n_projects": len(completed), "binary_vars": {}, "carriers": {}}
    disagreements = []

    for v in BINARY_VARS:
        y1 = [int(c1[r["id"]][v]) for r in completed]
        y2 = [int(r[v].strip()) for r in completed]
        results["binary_vars"][v] = binary_metrics(y1, y2)
        for r, a, b in zip(completed, y1, y2):
            if a != b:
                disagreements.append({
                    "id": r["id"], "university": r["university"], "variable": v,
                    "coder1": a, "coder2": b, "coder2_notes": r.get("coder2_notes", ""),
                    "adjudicated_final": "", "adjudication_reason": "",
                })

    w1 = [int(c1[r["id"]]["duration_years"]) for r in completed]
    w2 = [int(r["duration_years"].strip()) for r in completed]
    results["duration_years"] = interval_alpha(w1, w2)
    for r, a, b in zip(completed, w1, w2):
        if a != b:
            disagreements.append({
                "id": r["id"], "university": r["university"], "variable": "duration_years",
                "coder1": a, "coder2": b, "coder2_notes": r.get("coder2_notes", ""),
                "adjudicated_final": "", "adjudication_reason": "",
            })

    micro_y1, micro_y2 = [], []
    jaccards = []
    for r in completed:
        s1 = c1[r["id"]]["codes_set"]
        s2 = {c.strip().upper() for c in re.split(r"[;,、\s]+", r["nonhuman_codes"]) if c.strip()}
        inter = len(s1 & s2)
        union = len(s1 | s2)
        jaccards.append(1.0 if union == 0 else inter / union)
        if s1 != s2:
            disagreements.append({
                "id": r["id"], "university": r["university"], "variable": "nonhuman_codes",
                "coder1": ";".join(sorted(s1)), "coder2": ";".join(sorted(s2)),
                "coder2_notes": r.get("coder2_notes", ""),
                "adjudicated_final": "", "adjudication_reason": "",
            })
    for cc in CARRIER_CODES:
        cy1 = [1 if cc in c1[r["id"]]["codes_set"] else 0 for r in completed]
        cy2 = [1 if cc in {c.strip().upper() for c in re.split(r"[;,、\s]+", r["nonhuman_codes"]) if c.strip()} else 0 for r in completed]
        results["carriers"][cc] = binary_metrics(cy1, cy2)
        micro_y1.extend(cy1)
        micro_y2.extend(cy2)

    results["carriers_micro"] = binary_metrics(micro_y1, micro_y2)
    results["carriers_mean_jaccard"] = round(sum(jaccards) / len(jaccards), 4)
    results["total_disagreements"] = len(disagreements)

    (ICR_DIR / "icr_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with open(ICR_DIR / "disagreement_adjudication_log.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "university", "variable", "coder1", "coder2", "coder2_notes", "adjudicated_final", "adjudication_reason"])
        w.writeheader()
        for d in disagreements:
            w.writerow(d)

    print(f"=== Inter-Coder Reliability Summary (n={len(completed)} projects) ===")
    for v, m in results["binary_vars"].items():
        print(f"  {v:14s} | Po={m['po']:.4f} | Kappa={m['cohen_kappa']} | AC1={m['gwet_ac1']:.4f} | Alpha={m['krippendorff_alpha']}")
    dm = results["duration_years"]
    print(f"  {'duration_years':14s} | Po={dm['po']:.4f} | Interval Alpha={dm['krippendorff_alpha_interval']}")
    cm = results["carriers_micro"]
    print(f"  {'N01-N10 micro':14s} | Po={cm['po']:.4f} | Kappa={cm['cohen_kappa']} | AC1={cm['gwet_ac1']:.4f} | Alpha={cm['krippendorff_alpha']} | Jaccard={results['carriers_mean_jaccard']:.4f}")
    print(f"Total disagreements logged: {len(disagreements)} -> data/intercoder_reliability/disagreement_adjudication_log.csv")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate-blind", action="store_true")
    parser.add_argument("--evaluate", type=str, default="")
    args = parser.parse_args()
    if args.generate_blind:
        generate_blind_package()
    elif args.evaluate:
        evaluate_coder2(pathlib.Path(args.evaluate))
    else:
        generate_blind_package()


if __name__ == "__main__":
    main()
