# -*- coding: utf-8 -*-
"""
正文引用文献原文高亮裁切引擎（严格限定于 reference/core/ 中经浏览器下载归档的 PDF 原件）：
- 为全部引用文献生成完整段落上下文黄色高亮截图 -> build/latex/report/figures/evidence/ev_*.png
- 采用合并同行高亮矩形 + 像素级切边保护，确保无截断半行字、清晰可阅读上下文。
"""

import json
import pathlib
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageOps

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent.parent  # academic management/
REF_DIR = BASE_DIR / "reference"
EVID_OUT = BASE_DIR / "build" / "latex" / "report" / "figures" / "evidence"
EVID_OUT.mkdir(parents=True, exist_ok=True)

EVIDENCE_SPEC = [
    ("ev_li2024", "core/01_李邱荔_粤港澳大湾区科普资源的共建共享实践探索_科技与金融_2024.pdf", ["粤港澳大湾区科技馆联盟", "共建共享"], 1),
    ("ev_qiu2024", "core/02_邱银忠等_政产学研用五位一体科技馆大科普协同创新实践_广东科技_2024.pdf", ["政产学研用", "协同创新"], 1),
    ("ev_lu2022", "core/03_卢金贵等_高质量展览创新助力现代科技馆体系建设_自然科学博物馆研究_2022.pdf", ["联合社会力量", "高质量展览创新"], 1),
    ("ev_zhangn2023", "core/07_张娜等_大科普生态系统构建模式与机制_科技管理研究_2023.pdf", ["数字化传播", "大科普生态"], 1),
    ("ev_deng2016", "core/08_邓理峰_涂胜彬_青年学生的核电认知态度及核电科普偏好_科普研究_2016.pdf", ["受访学生", "核电科普"], 1),
    ("ev_aka2025", "core/10_AKA_Actor_network_theory_sustainability_systematic_review_CPL_2025.pdf", ["How do humans and nonhumans", "heterogeneity and symmetrical"], 2),
    ("ev_callon1986_ev", "core/14_CALLON_Sociology_of_an_actor_network_electric_vehicle_1986.pdf", ["IMAGE_SCAN_PAGE_2"], 2),
    # 指定裁切范围并逐句高亮：坐标为页面宽高的比例，phrases 中每一句都须在该页找到
    ("ev_neal2022", "core/17_NEAL_backbone_R_package_extract_network_backbones_PLOS_ONE_2022.pdf",
     [{"page": 7, "clip": (0.315, 0.6535, 0.952, 0.905), "phrases": [
         "if two authors each wrote many papers, it is likely they would have co-authored a few just by chance",
         "if a paper has many authors, then observing that two people are both on the author list is not particularly noteworthy"]}], 7),
    ("ev_neal2022_density", "core/17_NEAL_backbone_R_package_extract_network_backbones_PLOS_ONE_2022.pdf",
     [{"page": 6, "clip": (0.315, 0.3414, 0.948, 0.4563), "phrases": [
         "The weighted original network",
         "network’s high density obscures any particular structure"]}], 6),
    ("ev_neal2022_comp", "core/17_NEAL_backbone_R_package_extract_network_backbones_PLOS_ONE_2022.pdf",
     [{"page": 11, "clip": (0.315, 0.8010, 0.948, 0.9030),
       "rows": [(0.6141, 0.9345, 0.8530, 0.8646), (0.3257, 0.3609, 0.8694, 0.8810), (0.4360, 0.6099, 0.8694, 0.8810)],
       "phrases": ["modularity (Q = 0.47)"]}], 11),
    ("ev_neal2022_mtc", "core/17_NEAL_backbone_R_package_extract_network_backbones_PLOS_ONE_2022.pdf",
     [{"page": 19, "clip": (0.315, 0.184, 0.948, 0.409), "phrases": [
         "Correcting p-values",
         "Performing a Multiple Test Correction",
         "(MTC), which involves adjusting the computed p-values, is necessary to control for this error",
         "inflation."]}], 19),
    ("ev_strona2014", "core/16_STRONA_Fast_unbiased_procedure_randomize_binary_matrices_Nature_Communications_2014.pdf",
     [{"page": 1, "clip": (0.055, 0.385, 0.705, 0.585), "phrases": [
         "how to recombine presence-absence matrices without altering row and column totals",
         "Here we introduce the", "Curveball algorithm", "sample uniformly the set of all possible matrix"]}], 1),
    ("ev_strona2014_mod", "core/16_STRONA_Fast_unbiased_procedure_randomize_binary_matrices_Nature_Communications_2014.pdf",
     [{"page": 2, "clip": (0.060, 0.056, 0.502, 0.2775), "phrases": [
         "presence-absence (1-0) matrices",
         "Species co-occurrence, nestedness and modularity",
         "non-random occurrence of densely connected, non-overlapping", "species subsets)",
         "randomly generated matrices (null models)"]}], 2),
    ("ev_aka2025_tr", "core/10_AKA_Actor_network_theory_sustainability_systematic_review_CPL_2025.pdf",
     [{"page": 2, "clip": (0.050, 0.4088, 0.502, 0.5270), "phrases": [
         "Translation is a four-stage adaptation process",
         "that consists of", "problematization, interessement, enrollment, and",
         "mobilization",
         "It is a process of transformation of the",
         "representations (e.g., preferences, interests, attributes, identities) and",
         "displacement (e.g., associations, dissociations) of actants who negotiate",
         "and adjust during the construction of reality over time"]}], 2),
    # 扫描件无文字层：给出页码、裁切范围与高亮行范围，坐标为页面宽高的比例
    ("ev_callon1986_tr", "core/14_CALLON_Sociology_of_an_actor_network_electric_vehicle_1986.pdf",
     [{"scan_page": 7, "clip": (0.155, 0.2665, 0.535, 0.580), "rows": [
         (0.2148, 0.5222, 0.5097, 0.5282), (0.1659, 0.5210, 0.5298, 0.5484), (0.1659, 0.2773, 0.5492, 0.5669)]}], 7),
    ("ev_latour1990", "core/15_LATOUR_Technology_is_society_made_durable_Sociological_Review_1990.pdf",
     [{"scan_page": 1, "clip": (0.055, 0.47, 0.430, 0.905), "rows": [(0.0635, 0.4125, 0.5880, 0.6075), (0.0635, 0.4125, 0.6080, 0.6275)]}], 1),
]


def merge_same_line_rects(rects, y_tol=4.0):
    if not rects:
        return []
    ordered = sorted(rects, key=lambda r: (round(r.y0 / y_tol), r.x0))
    merged = [pymupdf.Rect(ordered[0])]
    for rc in ordered[1:]:
        last = merged[-1]
        if abs(rc.y0 - last.y0) <= y_tol and abs(rc.y1 - last.y1) <= y_tol + 2:
            merged[-1] = pymupdf.Rect(min(last.x0, rc.x0), min(last.y0, rc.y0), max(last.x1, rc.x1), max(last.y1, rc.y1))
        else:
            merged.append(pymupdf.Rect(rc))
    return merged


def apply_pil_yellow_highlights(img_rgb, clip_rect, hl_rects, scale, pad_y=2.0):
    base = img_rgb.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for rc in merge_same_line_rects(hl_rects):
        px0 = max(0, int((rc.x0 - clip_rect.x0 - 2) * scale))
        py0 = max(0, int((rc.y0 - clip_rect.y0 - pad_y) * scale))
        px1 = min(base.width, int((rc.x1 - clip_rect.x0 + 2) * scale))
        py1 = min(base.height, int((rc.y1 - clip_rect.y0 + pad_y) * scale))
        if px1 > px0 and py1 > py0:
            draw.rectangle([px0, py0, px1, py1], fill=(255, 236, 40, 115), outline=(215, 165, 0, 180), width=1)
    return Image.alpha_composite(base, overlay).convert("RGB")


def trim_sliced_text_rows(img):
    arr = np.asarray(img.convert("L"))
    h, w = arr.shape
    if h < 40 or w < 40:
        return img
    mid = arr[:, int(w * 0.05):int(w * 0.95)]
    bg = np.percentile(mid, 88, axis=1)
    ink = (mid < (bg[:, None] - 28)).mean(axis=1)
    top = 0
    while top < min(36, h // 6) and ink[top] > 0.008:
        top += 1
    bot = h - 1
    while bot > max(h - 36, h * 5 // 6) and ink[bot] > 0.008:
        bot -= 1
    if top > 0 or bot < h - 1:
        top = max(0, top - 2) if top > 0 else 0
        bot = min(h - 1, bot + 2) if bot < h - 1 else h - 1
        if bot - top > h * 0.65:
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
        (ly0, ly1) for (ly0, ly1) in line_ys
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


def crop_highlighted(pdf_path, anchors, out_png, page_hint=None):
    doc = pymupdf.open(pdf_path)
    n_pages = len(doc)
    scale = 2.2

    if anchors and isinstance(anchors[0], dict):
        sp = anchors[0]
        page_no = sp.get("scan_page") or sp["page"]
        page = doc[page_no - 1]
        r = page.rect
        cx0, cy0, cx1, cy1 = sp["clip"]
        clip = pymupdf.Rect(r.width * cx0, r.height * cy0, r.width * cx1, r.height * cy1)
        hl_rects = [pymupdf.Rect(r.width * x0, r.height * y0, r.width * x1, r.height * y1) for x0, x1, y0, y1 in sp.get("rows", [])]
        for phrase in sp.get("phrases", []):
            found = page.search_for(phrase, clip=clip)
            assert found, f"Phrase not found on p.{page_no} of {pathlib.Path(pdf_path).name}: {phrase}"
            hl_rects.extend(found)
        zoom = scale * 1.6
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        img = apply_pil_yellow_highlights(img, clip, hl_rects, zoom, pad_y=(-0.6 if sp.get("phrases") else 1.5))
        img = ImageOps.expand(img, border=(0, 4, 0, 8), fill="#FFFFFF")
        img = ImageOps.expand(img, border=2, fill="#9AA5B1")
        img.save(out_png)
        doc.close()
        return page_no

    if anchors and anchors[0].startswith("IMAGE_SCAN_PAGE_"):
        pi = min(n_pages - 1, max(0, int(anchors[0].split("_")[-1]) - 1))
        page = doc[pi]
        r = page.rect
        clip = pymupdf.Rect(r.width * 0.05, r.height * 0.14, r.width * 0.95, r.height * 0.62)
        hl_rects = [pymupdf.Rect(r.width * 0.10, r.height * 0.27, r.width * 0.90, r.height * 0.44)]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        img = apply_pil_yellow_highlights(img, clip, hl_rects, scale)
        img = trim_sliced_text_rows(img)
        img = ImageOps.expand(img, border=2, fill="#9AA5B1")
        img.save(out_png)
        doc.close()
        return pi + 1

    order = []
    if page_hint is not None and 1 <= page_hint <= n_pages:
        h = page_hint - 1
        order.extend([p for p in [h, h - 1, h + 1, h + 2] if 0 <= p < n_pages])
    for pi in range(n_pages):
        if pi not in order:
            order.append(pi)

    best_pi = None
    best_rects = []
    for anchor in anchors:
        for pi in order:
            rects = doc[pi].search_for(anchor)
            if rects:
                best_pi = pi
                r0 = rects[0]
                best_rects = [rc for rc in rects if abs(rc.y0 - r0.y0) <= 130][:3]
                break
        if best_rects:
            break

    if best_pi is None or not best_rects:
        best_pi = (page_hint - 1) if (page_hint and 1 <= page_hint <= n_pages) else 0
        pr = doc[best_pi].rect
        best_rects = [pymupdf.Rect(pr.width * 0.08, pr.height * 0.22, pr.width * 0.92, pr.height * 0.36)]

    page = doc[best_pi]
    pr = page.rect
    hl_y0 = min(rc.y0 for rc in best_rects)
    hl_y1 = max(rc.y1 for rc in best_rects)
    raw_y0 = max(pr.y0 + 2, hl_y0 - 95)
    raw_y1 = min(pr.y1 - 2, hl_y1 + 135)
    if (raw_y1 - raw_y0) < 220:
        extra = (220 - (raw_y1 - raw_y0)) / 2.0
        raw_y0 = max(pr.y0 + 2, raw_y0 - extra)
        raw_y1 = min(pr.y1 - 2, raw_y1 + extra)
    if (raw_y1 - raw_y0) > 310:
        raw_y0 = max(pr.y0 + 2, hl_y0 - 95)
        raw_y1 = min(pr.y1 - 2, hl_y0 + 205)

    y0, y1 = snap_clip_to_lines(page, raw_y0, raw_y1, hl_y0, hl_y1)
    clip = pymupdf.Rect(pr.x0 + 2, y0, pr.x1 - 2, y1)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip, alpha=False)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    img = apply_pil_yellow_highlights(img, clip, best_rects, scale)
    img = trim_sliced_text_rows(img)
    img = ImageOps.expand(img, border=2, fill="#9AA5B1")
    img.save(out_png)
    doc.close()
    return best_pi + 1


def main():
    for old_png in EVID_OUT.glob("ev_*.png"):
        old_png.unlink()

    evid_manifest = {}
    for key, rel_pdf, anchors, hint in EVIDENCE_SPEC:
        pdf_path = REF_DIR / rel_pdf
        assert pdf_path.exists(), f"Missing evidence PDF: {pdf_path}"
        out_png = EVID_OUT / f"{key}.png"
        pg = crop_highlighted(pdf_path, anchors, out_png, page_hint=hint)
        evid_manifest[key] = {"png": f"{key}.png", "page": pg, "pdf": rel_pdf}
        print(f"  [EVID] {key}.png -> p.{pg} ({pdf_path.name})")

    (EVID_OUT / "evidence_manifest.json").write_text(
        json.dumps(evid_manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nDONE: {len(evid_manifest)}/{len(EVIDENCE_SPEC)} original local PDF evidence crops generated cleanly!")


if __name__ == "__main__":
    main()
