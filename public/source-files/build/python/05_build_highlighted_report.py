import importlib.util
import json
import pathlib
import re
import sys

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from manuscript_refs_and_tables import BASE_DIR, REF_DB, build_all_tables
from manuscript_content import BLOCKS, METADATA

spec = importlib.util.spec_from_file_location("b04", SCRIPT_DIR / "04_build_latex_and_word.py")
b04 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b04)

CITE_RE = b04.CITE_RE
extract_citation_order = b04.extract_citation_order
tex_escape = b04.tex_escape
render_para_tex = b04.render_para_tex

REPORT_DIR = BASE_DIR / "build" / "latex" / "report"
SEC_DIR = REPORT_DIR / "sections"
EVID_DIR = REPORT_DIR / "figures" / "evidence"
SEC_DIR.mkdir(parents=True, exist_ok=True)

def extract_body_quote_for_key(raw_para_text, key):
    raw_para_text = b04.HL_RE.sub(r"\1", raw_para_text)
    clauses = [c.strip() for c in re.split(r"(?<=[。；])", raw_para_text) if c.strip()]
    target_clause = None
    key_pat = re.compile(rf"@{re.escape(key)}\b")
    for cl in clauses:
        if key_pat.search(cl):
            target_clause = cl
            break
    if not target_clause:
        target_clause = raw_para_text

    cites = list(CITE_RE.finditer(target_clause))
    if len(cites) >= 2:

        hit_idx = None
        for idx, cm in enumerate(cites):
            if key_pat.search(cm.group(0)):
                hit_idx = idx
                break
        if hit_idx is not None:
            cm = cites[hit_idx]
            prev_end = cites[hit_idx - 1].end() if hit_idx > 0 else 0
            seg = target_clause[prev_end:cm.start()].strip()

            seg_clean = re.sub(r"^[、，,和及与]+", "", seg).strip()

            prefix = ""
            if hit_idx == 0:
                prefix = seg_clean
            else:
                first_head = CITE_RE.sub("", target_clause[:cites[0].start()])
                m_lead = re.search(r"^(.*?已讨论|.*?围绕|.*?包括)", first_head)
                if m_lead:
                    prefix = m_lead.group(1) + "……" + seg_clean
                else:
                    prefix = "……" + seg_clean

            tail_raw = CITE_RE.sub("", target_clause[cites[-1].end():]).strip()
            m_tail = re.match(r"^([^，。；]{1,12})", tail_raw)
            tail = m_tail.group(1) if m_tail else ""
            if hit_idx < len(cites) - 1:
                quote = f"{prefix}……{tail}" if tail else f"{prefix}……"
            else:
                quote = f"{prefix}{tail}" if tail else prefix
            quote = quote.rstrip("；，、")
            if not quote.endswith(("。", "……")):
                quote += "。"
            return quote

    if len(CITE_RE.sub("", target_clause)) > 65:
        sub_parts = [p.strip() for p in re.split(r"(?<=，)", target_clause) if p.strip()]
        hit_subs = [i for i, p in enumerate(sub_parts) if key_pat.search(p)]
        if hit_subs:
            hi = hit_subs[0]
            kept = CITE_RE.sub("", sub_parts[hi]).strip().rstrip("，；、")
            start_i = hi
            if len(kept) < 14 and hi > 0:
                start_i = hi - 1
                kept = CITE_RE.sub("", "".join(sub_parts[start_i:hi + 1])).strip().rstrip("，；、")
            pre = "……" if start_i > 0 else ""
            suf = "……" if hi < len(sub_parts) - 1 else ""
            quote = f"{pre}{kept}{suf}"
            if not quote.endswith(("。", "……")):
                quote += "。"
            return quote

    quote = CITE_RE.sub("", target_clause).strip().rstrip("；，、")
    if not quote.endswith("。"):
        quote += "。"
    return quote

def make_report_table(tbl, label_key, inline_code=None):
    ncols = len(tbl["headers"])
    col_specs = []
    for w, al in zip(tbl["widths"], tbl["aligns"]):
        hsize_val = round(w * ncols, 3)
        align_cmd = r"\centering\arraybackslash" if al == "c" else r"\raggedright\arraybackslash"
        col_specs.append(f">{{\\hsize={hsize_val}\\hsize {align_cmd}}}X")
    spec_str = "@{}" + "".join(col_specs) + "@{}"

    tbl_num = tbl["id"].replace("表", "").replace("附", "").strip()
    if label_key == "T_CARRIER_MAT":
        fsize, tsep = r"\fontsize{7.8pt}{9.8pt}\selectfont", "1.8pt"
    elif label_key == "T_CASE":
        fsize, tsep = r"\fontsize{7.4pt}{9.5pt}\selectfont", "2.5pt"
    elif label_key in ("T_KEYSTONE", "T_ANCHOR"):
        fsize, tsep = r"\fontsize{8.2pt}{10.4pt}\selectfont", "2.0pt"
    elif label_key == "T2":
        fsize, tsep = r"\fontsize{7.4pt}{9.4pt}\selectfont", "1.7pt"
    elif ncols >= 9:
        fsize, tsep = r"\fontsize{8.0pt}{10.0pt}\selectfont", "2.6pt"
    elif label_key == "T4":
        fsize, tsep = r"\fontsize{8.0pt}{10.2pt}\selectfont", "1.8pt"
    elif label_key == "T_ROLE":
        fsize, tsep = r"\fontsize{8.5pt}{10.8pt}\selectfont", "2.2pt"
    else:
        fsize, tsep = r"\fontsize{9.0pt}{11.5pt}\selectfont", "3.0pt"
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        f"\\renewcommand{{\\thetable}}{{{tbl_num}}}",
        f"\\caption{{{tex_escape(tbl['title'])}}}\\label{{tab:{label_key}}}",
        fsize,
        f"\\setlength{{\\tabcolsep}}{{{tsep}}}",
        r"\renewcommand{\arraystretch}{1.12}",
        f"\\begin{{tabularx}}{{\\linewidth}}{{{spec_str}}}",
        r"\toprule",
        " & ".join(tbl["tex_headers"] if tbl.get("tex_headers") else [f"\\textbf{{{tex_escape(h)}}}" for h in tbl["headers"]]) + r" \\",
        r"\midrule",
    ]
    midrules_after = set(tbl.get("midrules_after", []))
    bold_rows = set(tbl.get("bold_rows", []))
    for ri, row in enumerate(tbl["rows"]):
        is_total = (label_key == "T2" and ri == len(tbl["rows"]) - 1)
        if is_total:
            lines.append(r"\midrule")
            lines.append(" & ".join(f"\\textbf{{{render_para_tex(str(c), sup_cite=True)}}}" for c in row) + r" \\")
        elif ri in bold_rows:
            lines.append(" & ".join(f"\\textbf{{{render_para_tex(str(c), sup_cite=True)}}}" for c in row) + r" \\")
        else:
            lines.append(" & ".join(render_para_tex(str(c), sup_cite=True) for c in row) + r" \\")
        if ri in midrules_after:
            lines.append(r"\midrule")
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabularx}")
    if tbl.get("note"):
        note_str = tbl["note"]
        if note_str.startswith("注："):
            lines.append(f"\\tabnote{{\\textbf{{注：}}{tex_escape(note_str[2:])}}}")
        else:
            lines.append(f"\\tabnote{{{tex_escape(note_str)}}}")
    if inline_code is not None:
        lines.append(r"\par\vspace{5pt}")
        lines.append(f"\\codecardbox{{{tex_escape(inline_code[0])}}}{{{inline_code[1]}}}")
    lines.append(r"\end{table}")
    return "\n".join(lines)

def num_to_cn(n):
    digits = "零一二三四五六七八九"
    if n <= 10:
        return "十" if n == 10 else digits[n]
    if n < 20:
        return "十" + digits[n - 10]
    tens, ones = divmod(n, 10)
    return digits[tens] + "十" + ("" if ones == 0 else digits[ones])

def resolve_evid_key(sec_label, raw_para_text, key):
    if key == "li2024":
        if "科普场馆建设" in raw_para_text:
            return "ev_li2024_venue"
        return "ev_li2024"
    if key == "lu2022":
        if "科普场馆建设" in raw_para_text:
            return "ev_lu2022_venue"
        return "ev_lu2022"
    if key == "zheng2021":
        if "实验室开放" in raw_para_text:
            return "ev_zheng2021_uni"
        return "ev_zheng2021"
    if key == "xie2023":
        if "实验室开放" in raw_para_text:
            return "ev_xie2023_lab"
        return "ev_xie2023"
    if key == "aka2025":
        if any(w in raw_para_text for w in ("问题呈现", "表征", "四个阶段", "利益赋予", "四个经典环节")):
            return "ev_aka2025_tr"
        return "ev_aka2025"
    if key == "callon1986":
        if any(w in raw_para_text for w in ("界定与分配行动者角色", "把分散的行动者征召", "将分散行动者征召")):
            return "ev_callon1986_tr"
        return "ev_callon1986_ev"
    if key == "neal2022":
        if "高网络密度" in raw_para_text or "高密度" in raw_para_text or "网络密度（network density）" in raw_para_text:
            return "ev_neal2022_density"
        if "最大连通子图" in raw_para_text or "连通分支" in raw_para_text:
            return "ev_neal2022_comp"
        if "多重比较" in raw_para_text or "校正后" in raw_para_text:
            return "ev_neal2022_mtc"
        return "ev_neal2022_density"
    if key == "strona2014":
        if "Curveball" in raw_para_text:
            return "ev_strona2014"
        return "ev_strona2014_mod"
    if key == "latora2001":
        if "最短路径距离倒数的均值" in raw_para_text:
            return "ev_latora2001_formula"
        return "ev_latora2001"
    if key == "blondel2008":
        if "200次Louvain迭代" in raw_para_text:
            return "ev_blondel2008_order"
        return "ev_blondel2008"
    return REF_DB[key].get("evid_key")

def make_evidence_block(raw_para_text, cite_keys, cite_map, evid_manifest, fig_title_cn, evid_label, sec_label="", used_evids=None):
    present = []
    for k in cite_keys:
        ek = resolve_evid_key(sec_label, raw_para_text, k)
        assert ek and ek in evid_manifest, f"Missing evidence crop for: {k} -> {ek}"
        if used_evids is not None:
            used_evids.add(ek)
        quote = extract_body_quote_for_key(raw_para_text, k)
        ref_tag = f"[{cite_map[k]}]"
        present.append((k, ref_tag, evid_manifest[ek], quote))

    out = []
    letters = "abcdefghijklmnopqrstuvwxyz"
    n = len(present)

    i = 0
    while i < n:
        rem = n - i
        if rem == 1:
            k, rtag, info, qt = present[i]
            sub = tex_escape(qt)
            w_single = "0.94" if info["png"] == "ev_jiang2025.png" else ("0.72" if info["png"] == "ev_blondel2008.png" else ("0.54" if info["png"] == "ev_lancichinetti2012.png" else "0.66"))
            out.append(f"\\evidsinglecap{{{w_single}}}{{{letters[i]}}}{{{rtag}}}{{{info['png']}}}{{{sub}}}{{{fig_title_cn}}}{{{evid_label}}}")
            i += 1
        elif rem == 2:
            (k1, r1, i1, q1), (k2, r2, i2, q2) = present[i], present[i + 1]
            s1 = tex_escape(q1)
            s2 = tex_escape(q2)
            out.append(f"\\evidpaircap{{{letters[i]}}}{{{r1}}}{{{i1['png']}}}{{{s1}}}{{{letters[i+1]}}}{{{r2}}}{{{i2['png']}}}{{{s2}}}{{{fig_title_cn}}}{{{evid_label}}}")
            i += 2
        else:
            (k1, r1, i1, q1), (k2, r2, i2, q2) = present[i], present[i + 1]
            s1 = tex_escape(q1)
            s2 = tex_escape(q2)
            out.append(f"\\evidpair{{{letters[i]}}}{{{r1}}}{{{i1['png']}}}{{{s1}}}{{{letters[i+1]}}}{{{r2}}}{{{i2['png']}}}{{{s2}}}")
            i += 2
    return "\n".join(out)

def write_section(fname, content):
    p = SEC_DIR / fname
    p.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"  Wrote sections/{fname}")

def main():

    for stale in ("04_empirical_results.tex", "05_mechanism_and_paths.tex", "06_conclusion.tex"):
        sp = SEC_DIR / stale
        if sp.exists():
            sp.unlink()

    cite_order, cite_map = extract_citation_order(BLOCKS)
    tables = build_all_tables()
    evid_manifest = json.loads((EVID_DIR / "evidence_manifest.json").read_text(encoding="utf-8"))

    sec00 = f"""\\textbf{{摘要：}}{tex_escape(METADATA['abstract_cn'])}

\\textbf{{关键词：}}{tex_escape(METADATA['keywords_cn'])}

\\vspace{{6pt}}
\\begin{{center}}
{{\\fontsize{{11.5pt}}{{14pt}}\\selectfont\\bfseries {tex_escape(METADATA['title_en'])}}}
\\end{{center}}
\\vspace{{2pt}}
\\noindent{{\\fontsize{{10.5pt}}{{13pt}}\\selectfont\\textbf{{Abstract:}} {tex_escape(METADATA['abstract_en'])}}}

\\vspace{{3pt}}
\\noindent{{\\fontsize{{10.5pt}}{{13pt}}\\selectfont\\textbf{{Key words:}} {tex_escape(METADATA['keywords_en'])}}}
\\vspace{{8pt}}"""
    write_section("00_abstract.tex", sec00)

    sec_buckets = {"0": [], "1": [], "2": [], "3": [], "4": [], "5": [], "6": []}
    cur_bucket = "0"
    for blk in BLOCKS:
        tp = blk["type"]
        if tp == "appendix_heading":
            break
        if tp == "section":
            cur_bucket = blk["num"]
        sec_buckets[cur_bucket].append(blk)

    evid_seq = 0
    fig_seq = 0
    shown_evid_keys = set()
    used_evid_crops = set()

    CODE_EVID_MAP = {
        "2.3": ("对应第 2.3 节与表 4：加权网络构建、强度、中心性、密度与 Louvain 划分代码及结果", "code_sec23.png"),
        "3.2": ("对应第 3.2 节与表 7、表 8：7 类合作方分组检验、46 项逐一移除与港科大单年联系检验代码及运行结果", "code_sec31.png"),
        "4.1": ("对应表 10：节点强度、中心性、密度、Louvain 划分、零模型与情景指标代码及结果", "code_sec41.png"),
        "4.2": ("对应第 4.2 节与独立复核：QAP 矩阵重排、子网随机拆分及 Python 96 项交叉复核代码及运行结果", "code_sec43.png"),
        "4.4": ("对应第 4.4 节与表 11：经费或专用设施依托检验、55 组合多重比较校正与港粤差距拆解代码及运行结果", "code_sec42.png"),
    }
    TABLE_CODE_MAP = {
        "T_CARRIER_FAM": ("对应表 5 与表 6：非人载体分布、同项搭配矩阵、Curveball 万次零模型、23436 方案枚举与同类高校内重排代码及运行结果", "code_sec32.png"),
    }
    TABLE_INLINE_CODE_MAP = {}
    FIG_CODE_MAP = {
        "fig1_relational_translation.png": ("对应图 1：人类行动者协同网络布局、标签防碰撞校验与黑白出图代码及运行结果", "code_fig1.png"),
        "fig3_synergy_network.png": ("对应图 4：完整协同网络三环布局、曲弧共办连线与散点绘图代码及运行结果", "code_fig4.png"),
    }
    code_evid_dir = REPORT_DIR / "figures" / "code_evidence"
    proj_csv = BASE_DIR / "data" / "coded_dataset" / "01_gba_46_projects_coding.csv"
    proj_dir = REPORT_DIR / "figures" / "projects"
    import csv as _csv
    import urllib.parse as _up
    with open(proj_csv, encoding="utf-8-sig") as _pf:
        proj_rows = list(_csv.DictReader(_pf))
    proj_by_id = {r["id"]: r for r in proj_rows}

    SEC21_WINDOW_CARDS = [
        ("P18", "P18_prep2020.png", "澳门科技大学，就澳门科普卫星相关活动签署关于澳门科普卫星创意、设计、研究的谅解备忘录，2020年11月筹备记录", "https://www.must.edu.mo/id-13630/article/view/id-20091.html?locale=zh_CN"),
        ("P10", "P10_2021.png", "南方科技大学，理学院党委“两颗种子”计划第一课开讲，2021年3月启动记录", "https://newshub.sustech.edu.cn/html/202012/39828.html"),
        ("P03", "P03_2026.png", "广东工业大学，2026年穗港中学生科技创新工作坊，香港林大辉中学参与，2026年续办记录", "https://cxcy.gdut.edu.cn/info/1080/3770.htm"),
        ("P28", "P28.png", "深圳大学，实验动物科普教育基地连续两年亮相西丽湖论坛Open Day校园开放日，2025至2026年续办记录", "https://med.szu.edu.cn/xwzx/xbxw/content_12437"),
        ("P46", "P46_2026.png", "澳门大学，中华医药研究院2026年开放日活动，2026年1月续办记录", "https://sklmqcm.um.edu.mo/20260116n/?lang=zh-hant"),
    ]
    SEC21_CROSS_CARDS = [
        (pid, f"{pid}.png", f"{proj_by_id[pid]['university']}，{re.sub(r'（([^）]+)）', r' \1', proj_by_id[pid]['title'])}，{proj_by_id[pid]['years']}", proj_by_id[pid]["official_url"].strip())
        for pid in ("P05", "P06", "P23", "P35", "P41")
    ]

    def emit_inline_proj_cards(lines, specs):
        card_strs = []
        for pid, fn_p, hdr_raw, url_raw in specs:
            if not (proj_dir / fn_p).exists():
                continue
            hdr = tex_escape(hdr_raw)
            url_disp = _up.unquote(url_raw)
            url_safe = re.sub(r"([/\-?&=]|\\_|\\%)", r"\1\\allowbreak{}", tex_escape(url_disp))
            card_strs.append(f"\\projshot{{{pid}}}{{{fn_p}}}{{{hdr}}}{{{url_safe}}}")
        for idx in range(0, len(card_strs), 2):
            if idx + 1 < len(card_strs):
                lines.append(f"\\inlineprojpair{{{card_strs[idx]}}}{{{card_strs[idx + 1]}}}")
            else:
                lines.append(f"\\inlineprojsingle{{{card_strs[idx]}}}")
        lines.append("")

    def emit_code_card(lines, sub_num):
        if sub_num in CODE_EVID_MAP:
            title_c, fn_c = CODE_EVID_MAP[sub_num]
            if (code_evid_dir / fn_c).exists():
                opt_h = r"[0.45\textheight]" if fn_c == "code_sec23.png" else (r"[0.41\textheight]" if fn_c == "code_sec41.png" else "")
                lines.append(f"\\codecard{opt_h}{{{tex_escape(title_c)}}}{{{fn_c}}}")
                lines.append("")

    def render_bucket(blks, sec_label_cn, is_intro=False):
        nonlocal evid_seq, fig_seq
        lines = []
        para_idx = 0
        cur_sub = None
        for blk in blks:
            tp = blk["type"]
            if tp == "section":
                if cur_sub is not None:
                    emit_code_card(lines, cur_sub)
                    cur_sub = None
                if blk["num"] in ("3", "4", "5"):
                    lines.append(r"\FloatBarrier")
                if blk["num"] == "5":
                    lines.append(r"\par\vspace{2pt}")
                else:
                    lines.append(r"\sectionsep")
                lines.append(f"\\section{{{tex_escape(blk['title'])}}}")
                lines.append("")
            elif tp == "subsection":
                if cur_sub is not None:
                    emit_code_card(lines, cur_sub)
                if blk["num"] in ("2.2", "2.3", "3.1", "3.3", "4.1", "4.2", "4.3"):
                    lines.append(r"\FloatBarrier")
                cur_sub = blk["num"]
                lines.append(f"\\subsection{{{tex_escape(blk['title'])}}}")
                lines.append("")
            elif tp == "para":
                para_idx += 1
                lines.append(render_para_tex(blk["text"], sup_cite=True))
                lines.append("")
                p_keys = []
                for m in CITE_RE.finditer(blk["text"]):
                    for k in [x.strip().lstrip("@") for x in m.group(1).split(";")]:
                        if k not in p_keys:
                            p_keys.append(k)

                if p_keys:
                    evid_seq += 1
                    for k in p_keys:
                        shown_evid_keys.add(k)
                    fig_title_cn = f"图{num_to_cn(evid_seq)}"
                    lines.append(make_evidence_block(
                        blk["text"], p_keys, cite_map, evid_manifest,
                        fig_title_cn, f"evid:grp{evid_seq}", sec_label_cn, used_evids=used_evid_crops
                    ))
                    if "高网络密度" in blk["text"]:
                        lines.append(r"\FloatBarrier")
                    lines.append("")
                if "澳门科普卫星项目在2020至2021年的筹备记录" in blk["text"]:
                    emit_inline_proj_cards(lines, SEC21_WINDOW_CARDS)
                if "P05、P06、P23、P35和P41为粤港澳跨地区联合组织的科技传播项目" in blk["text"]:
                    emit_inline_proj_cards(lines, SEC21_CROSS_CARDS)
            elif tp == "table":
                tbl_obj = tables[blk["key"]]
                t_cite_rows = []
                t_keys = []
                for row in tbl_obj.get("rows", []):
                    for cell in row:
                        cs = str(cell)
                        if CITE_RE.search(cs):
                            t_cite_rows.append(cs if cs.endswith("。") else cs + "。")
                            for m in CITE_RE.finditer(cs):
                                for k in [x.strip().lstrip("@") for x in m.group(1).split(";")]:
                                    if k not in t_keys:
                                        t_keys.append(k)
                if t_keys:
                    lines.append(r"\FloatBarrier")
                ic = TABLE_INLINE_CODE_MAP.get(blk["key"])
                if ic is not None and not (code_evid_dir / ic[1]).exists():
                    ic = None
                lines.append(make_report_table(tbl_obj, blk["key"], inline_code=ic))
                if ic is not None or t_keys:
                    lines.append(r"\FloatBarrier")
                lines.append("")
                if t_keys:
                    evid_seq += 1
                    for k in t_keys:
                        shown_evid_keys.add(k)
                    fig_title_cn = f"图{num_to_cn(evid_seq)}"
                    raw_tbl_txt = "".join(t_cite_rows)
                    lines.append(make_evidence_block(
                        raw_tbl_txt, t_keys, cite_map, evid_manifest,
                        fig_title_cn, f"evid:grp{evid_seq}", sec_label_cn, used_evids=used_evid_crops
                    ))
                    lines.append("")
                if blk["key"] in TABLE_CODE_MAP:
                    title_tc, fn_tc = TABLE_CODE_MAP[blk["key"]]
                    if (code_evid_dir / fn_tc).exists():
                        lines.append(f"\\codecard{{{tex_escape(title_tc)}}}{{{fn_tc}}}")
                        lines.append("")
            elif tp == "figure":
                fig_seq += 1
                wtex = blk.get("width_tex", r"0.98\linewidth").replace(r"\textwidth", r"\linewidth")
                pair_inline = blk["file"] == "fig1_relational_translation.png"
                lines.append(r"\begin{figure}[htbp]")
                lines.append(r"\centering")
                lines.append(f"\\includegraphics[width={wtex}]{{figures/{blk['file']}}}")
                lines.append(f"\\caption{{{tex_escape(blk['caption'])}}}\\label{{fig:fig{fig_seq}}}")
                if blk.get("note"):
                    note_str = blk["note"]
                    if note_str.startswith("注："):
                        lines.append(f"\\tabnote{{\\textbf{{注：}}{tex_escape(note_str[2:])}}}")
                    else:
                        lines.append(f"\\tabnote{{{tex_escape(note_str)}}}")
                if pair_inline and blk["file"] in FIG_CODE_MAP:
                    title_fc, fn_fc = FIG_CODE_MAP[blk["file"]]
                    if (code_evid_dir / fn_fc).exists():
                        lines.append(r"\par\vspace{5pt}")
                        lines.append(f"\\codecardbox{{{tex_escape(title_fc)}}}{{{fn_fc}}}")
                lines.append(r"\end{figure}")
                lines.append("")
                if not pair_inline and blk["file"] in FIG_CODE_MAP:
                    title_fc, fn_fc = FIG_CODE_MAP[blk["file"]]
                    if (code_evid_dir / fn_fc).exists():
                        opt_fc = r"[0.44\textheight]" if fn_fc == "code_fig4.png" else ""
                        lines.append(r"\FloatBarrier")
                        lines.append(f"\\codecard{opt_fc}{{{tex_escape(title_fc)}}}{{{fn_fc}}}")
                        lines.append("")
        if cur_sub is not None:
            emit_code_card(lines, cur_sub)
        return "\n".join(lines)

    write_section("01_introduction.tex", render_bucket(sec_buckets["0"], "引言", is_intro=True))
    write_section("02_literature_theory.tex", render_bucket(sec_buckets["1"], "文献与理论部分"))
    write_section("03_methodology.tex", render_bucket(sec_buckets["2"], "研究设计与方法部分"))
    write_section("04_translation_mechanism.tex", render_bucket(sec_buckets["3"], "转译机制部分"))
    write_section("05_collaborative_features.tex", render_bucket(sec_buckets["4"], "协同特征部分"))
    write_section("06_optimization_and_conclusion.tex", render_bucket(sec_buckets["5"] + sec_buckets["6"], "优化路径与结语部分"))

    missing_evid = [k for k in cite_order if k not in shown_evid_keys]
    assert not missing_evid, f"Cited refs without body evidence figure: {missing_evid}"
    unused_crops = sorted(set(evid_manifest.keys()) - used_evid_crops)
    assert not unused_crops, f"Evidence crops not embedded in report: {unused_crops}"

    ref_lines = [r"\sectionsep", r"\begin{thebibliography}{" + str(len(cite_order)) + "}"]
    for k in cite_order:
        ref_lines.append(f"\\bibitem{{{k}}} {tex_escape(REF_DB[k]['bib'])}")
    ref_lines.append(r"\end{thebibliography}")
    write_section("07_references.tex", "\n".join(ref_lines))

    a1 = tables["A1"]
    ncols_a1 = len(a1["headers"])
    widths_cm = [round(13.55 * w, 2) for w in a1["widths"]]
    col_specs = []
    for wcm, al in zip(widths_cm, a1["aligns"]):
        align_cmd = r"\centering\arraybackslash" if al == "c" else r"\raggedright\arraybackslash"
        col_specs.append(f">{{\\arraybackslash{align_cmd}}}p{{{wcm:.2f}cm}}")
    spec_a1 = "@{}" + "".join(col_specs) + "@{}"
    hdr_a1 = " & ".join(f"\\textbf{{{tex_escape(h)}}}" for h in a1["headers"]) + r" \\"
    app_lines = [
        r"\clearpage",
        r"\section*{附录 A\quad 项目编码索引}",
        r"\addcontentsline{toc}{section}{附录 A：项目编码索引}",
        "",
        r"{\fontsize{8.0pt}{10.5pt}\selectfont\songti",
        r"\setlength{\tabcolsep}{2.2pt}",
        r"\renewcommand{\arraystretch}{1.08}\setlength{\LTpre}{4pt}\setlength{\LTpost}{4pt}",
        f"\\begin{{longtable}}{{{spec_a1}}}",
        f"\\caption*{{\\fontsize{{10.5pt}}{{13.1pt}}\\selectfont\\songti\\bfseries 附表\\,A1\\quad {tex_escape(a1['title'])}}}\\\\",
        r"\toprule",
        hdr_a1,
        r"\midrule",
        r"\endfirsthead",
        f"\\multicolumn{{{ncols_a1}}}{{@{{}}l}}{{\\fontsize{{9.5pt}}{{12pt}}\\selectfont\\songti\\bfseries 续附表\\,A1}}\\\\",
        r"\toprule",
        hdr_a1,
        r"\midrule",
        r"\endhead",
        r"\bottomrule",
        r"\endfoot",
    ]
    for r in a1["rows"]:
        app_lines.append(" & ".join(tex_escape(c) for c in r) + r" \\")
    note_str = a1.get("note", "")
    app_lines.append(r"\end{longtable}}")
    if note_str:
        note_tex = f"\\textbf{{注：}}{tex_escape(note_str[2:])}" if note_str.startswith("注：") else tex_escape(note_str)
        app_lines.append(f"\\tabnote{{{note_tex}}}")

    raw_dir = BASE_DIR / "data" / "raw_projects"
    CLEAN_FALLBACK_EXCERPTS = {
        "P32": (
            "香港大学理学院官网在自动访问时触发人机验证，以下为已归档官方新闻原文摘录："
            "The Junior Science Institute (JSI), a flagship programme of the HKU Faculty of Science, "
            "engages secondary school students through hands-on workshops, laboratory visits, coral and "
            "geological field trips, superconducting experiments, and interactive science lectures across semesters."
        ),
        "P33": (
            "香港大学理学院官网在自动访问时触发人机验证，以下为已归档官方新闻原文摘录："
            "The Swire Coastal Outreach Hub (SCOH) is an initiative by the Swire Institute of Marine Science (SWIMS), "
            "The University of Hong Kong, supported by The Swire Group Charitable Trust within Cape d'Aguilar Marine Reserve, "
            "providing free interactive marine biodiversity exhibitions and scientist-led coastal conservation tours."
        ),
        "P43": (
            "澳门特区政府新闻页当前返回 HTTP 405 暂不可访问，以下为已归档官方新闻原文摘录："
            "由澳门大学澳门中小学生科技实践基地和校友及发展办公室主办、中国银行澳门分行赞助的“科普外展计划”"
            "于2022年9月至2023年6月开展，通过流动式科普推广车配备演示器材走访劳校中学、培正中学、镜平学校及教业中学，"
            "吸引超过500名师生参与光学、无人机及机器人科普实验演示。"
        ),
    }
    if proj_dir.exists() and any(proj_dir.glob("P*.png")):
        app_lines.append("")
        app_lines.append(r"\vspace{8pt}")
        app_lines.append(r"\subsection*{附\quad 46项科技传播项目高校官网 P01—P46}")
        app_lines.append("")
        cards = []
        n_shot = 0
        for pr in proj_rows:
            pid = pr["id"]
            uni = pr["university"]
            title = re.sub(r"（([^）]+)）", r" \1", pr["title"])
            yrs = pr["years"]
            url = pr["official_url"].strip()
            url_disp = _up.unquote(url)
            hdr = tex_escape(f"{uni}，{title}，{yrs}")

            url_safe = re.sub(r"([/\-?&=]|\\_|\\%)", r"\1\\allowbreak{}", tex_escape(url_disp))
            shot_file = proj_dir / f"{pid}.png"
            if shot_file.exists() and shot_file.stat().st_size > 2000:
                n_shot += 1
                cards.append(f"\\projshot{{{pid}}}{{{pid}.png}}{{{hdr}}}{{{url_safe}}}")
            else:
                if pid in CLEAN_FALLBACK_EXCERPTS:
                    fb = tex_escape(CLEAN_FALLBACK_EXCERPTS[pid])
                else:
                    fb = tex_escape(f"官网页面暂不可访问，公开编码记录涉及载体：{pr.get('named_tech', '')}。")
                cards.append(f"\\projfallback{{{pid}}}{{{hdr}}}{{{fb}}}{{{url_safe}}}")
        for idx in range(0, len(cards), 2):
            if idx + 1 < len(cards):
                app_lines.append(f"\\projpair{{{cards[idx]}}}{{{cards[idx + 1]}}}")
            else:
                app_lines.append(f"\\projsingle{{{cards[idx]}}}")
        print(f"  Embedded {n_shot}/{len(proj_rows)} project official webpage screenshots in Appendix A.")

    write_section("08_appendix.tex", "\n".join(app_lines))
    print(f"Report sections generated cleanly: {evid_seq} citation-paragraph evidence groups covering {len(shown_evid_keys)}/{len(REF_DB)} local PDFs, zero green text, zero Appendix B.")

if __name__ == "__main__":
    main()
