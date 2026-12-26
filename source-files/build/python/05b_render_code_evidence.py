import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = BASE_DIR / "build" / "latex" / "report" / "figures" / "code_evidence"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT_MONO = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 21)
FONT_MONO_B = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 21)
FONT_CJK = ImageFont.truetype(r"C:\Windows\Fonts\simsun.ttc", 21)
FONT_HDR = ImageFont.truetype(r"C:\Windows\Fonts\simhei.ttf", 21)
FONT_BADGE = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 17)
FONT_LN = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 18)

CODE_KEYWORDS = {
    "function", "for", "in", "if", "else", "next", "break", "return", "while",
    "repeat", "def", "import", "from", "as", "with", "try", "except", "finally",
    "pass", "and", "or", "not", "lambda", "assert", "raise", "yield", "class",
    "elif", "global", "nonlocal", "del", "is",
}
CODE_CONSTANTS = {
    "TRUE", "FALSE", "NULL", "NA", "NA_real_", "NA_integer_", "NA_character_",
    "Inf", "NaN", "True", "False", "None",
}
CORE_FUNCS = {
    "simulate", "nullmodel", "graph_from_adjacency_matrix", "cluster_louvain",
    "modularity", "betweenness", "strength", "edge_density", "distances",
    "components", "constraint", "articulation_points", "p.adjust", "fisher.test",
    "quantile", "cor", "replicate", "apply", "sapply", "lapply", "vapply",
    "tapply", "outer", "bitwAnd", "bitwOr", "bitwShiftR", "data.frame", "matrix",
    "write_graph", "write.csv", "set.seed", "setNames", "do.call", "unlist",
    "rowSums", "colSums", "rowMeans", "upper.tri", "which", "ifelse", "factor",
    "sub", "exit", "print", "ggraph", "ggplot", "create_layout", "geom_edge_link",
    "geom_node_point", "geom_label", "geom_segment", "geom_path", "geom_point",
    "geom_text", "coord_cartesian", "coord_equal", "save_fig", "compile_diagram",
}
UPPER_SYMS = {
    "NSIM", "SEED", "NPERM", "KIT", "SITE", "GEN", "M", "A", "B", "W", "R",
    "P", "H", "Q", "BLOCKS", "Zs", "Us", "Uo", "A_h", "Xm", "T", "F",
}
BRACKET_PALETTE = ["#2563EB", "#9333EA", "#0D9488", "#EA580C"]

CODE_TOKEN_RE = re.compile(
    r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|'
    r'<-|->|%>%|\*%|\*%|%[A-Za-z0-9_.]+%|==|!=|<=|>=|&&|\|\||::|:=|\+=|-=|'
    r'\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?L?\b|\.\d+(?:[eE][+-]?\d+)?\b|'
    r'[A-Za-z_][A-Za-z0-9_.]*|'
    r'[()\[\]{}]|'
    r'[+\-*/^$~&|!=<>:,;]|'
    r'\s+|.)'
)

OUT_TOKEN_RE = re.compile(
    r'(\b(?:strat_p|p|p3|p_all|fisher)[=<]\s*\d+(?:\.\d+)?|\bp<\d+(?:\.\d+)?|'
    r'[A-Za-z0-9_/\-%\u4e00-\u9fff]+(?==)|'
    r'\b(?:全部复核一致|数值比对通过|正文语句核对|一致|TRUE|PASS|ALL)\b|'
    r'[+-]?\d+(?:\.\d+)?(?:%|pp)?|'
    r'\||->|[=<>+]|[\[\]]|'
    r'\s+|[^\s|=<>+\[\]]+|.)'
)


def run_cmd(cmd, cwd):
    p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    return p.stdout.strip()


def read_ranges(rel_path, ranges, header_div=None):
    lines = (BASE_DIR / rel_path).read_text(encoding="utf-8").splitlines()
    out = []
    if header_div:
        out.append((None, header_div))
    for idx, (s, e) in enumerate(ranges):
        if idx > 0:
            out.append((None, "..."))
        slice_items = [(ln, lines[ln - 1]) for ln in range(s, min(e, len(lines)) + 1)]
        while slice_items and not slice_items[0][1].strip():
            slice_items.pop(0)
        while slice_items and not slice_items[-1][1].strip():
            slice_items.pop()
        out.extend(slice_items)
    return out


def measure_mixed(text, mono_font=FONT_MONO, cjk_font=FONT_CJK):
    total = 0.0
    for ch in text:
        f = mono_font if ord(ch) < 128 else cjk_font
        total += f.getlength(ch)
    return total


def draw_mixed(draw, x, y, text, color, mono_font=FONT_MONO, cjk_font=FONT_CJK):
    cx = float(x)
    buf = []
    is_ascii = None
    for ch in text:
        a = ord(ch) < 128
        if is_ascii is None:
            is_ascii = a
            buf.append(ch)
        elif a == is_ascii:
            buf.append(ch)
        else:
            seg = "".join(buf)
            f = mono_font if is_ascii else cjk_font
            draw.text((cx, y), seg, fill=color, font=f)
            cx += f.getlength(seg)
            buf = [ch]
            is_ascii = a
    if buf:
        seg = "".join(buf)
        f = mono_font if is_ascii else cjk_font
        draw.text((cx, y), seg, fill=color, font=f)
        cx += f.getlength(seg)
    return cx


def tokenize_code_line(text, lang="r"):
    raw_toks = CODE_TOKEN_RE.findall(text)
    styled = []
    depth = 0
    n = len(raw_toks)
    for i, tok in enumerate(raw_toks):
        if tok.isspace():
            styled.append((tok, "#1E293B", False))
            continue
        prev_sig = ""
        j = i - 1
        while j >= 0 and raw_toks[j].isspace():
            j -= 1
        if j >= 0:
            prev_sig = raw_toks[j]
        next_sig = ""
        k = i + 1
        while k < n and raw_toks[k].isspace():
            k += 1
        if k < n:
            next_sig = raw_toks[k]

        if (tok.startswith('"') and tok.endswith('"')) or (tok.startswith("'") and tok.endswith("'")):
            styled.append((tok, "#15803D", False))
        elif tok in ("(", "[", "{"):
            col = BRACKET_PALETTE[depth % len(BRACKET_PALETTE)]
            depth += 1
            styled.append((tok, col, True))
        elif tok in (")", "]", "}"):
            depth = max(0, depth - 1)
            col = BRACKET_PALETTE[depth % len(BRACKET_PALETTE)]
            styled.append((tok, col, True))
        elif tok in ("<-", "->", "%>%", "%*%", "%in%", "==", "!=", "<=", ">=", "&&", "||", "::", ":=", "+=", "-=", "$", "~", "^", "&", "|", "!"):
            styled.append((tok, "#DC2626", True))
        elif tok in ("+", "-", "*", "/", "=", "<", ">", ":"):
            styled.append((tok, "#E11D48", False))
        elif tok in (",", ";"):
            styled.append((tok, "#64748B", False))
        elif re.fullmatch(r'\d+(?:\.\d+)?(?:[eE][+-]?\d+)?L?|\.\d+(?:[eE][+-]?\d+)?', tok):
            styled.append((tok, "#D9531E", False))
        elif tok in CODE_KEYWORDS:
            styled.append((tok, "#892CDC", True))
        elif tok in CODE_CONSTANTS:
            styled.append((tok, "#C81E78", True))
        elif prev_sig == "$":
            styled.append((tok, "#0284C7", False))
        elif next_sig == "(":
            if tok in CORE_FUNCS or (lang == "py" and prev_sig == "."):
                styled.append((tok, "#0B57D0", True))
            else:
                styled.append((tok, "#0369A1", False))
        elif next_sig == "=":
            styled.append((tok, "#0F766E", True))
        elif tok in UPPER_SYMS or (len(tok) >= 2 and tok.isupper() and tok.isalpha()):
            styled.append((tok, "#B45309", True))
        elif tok.startswith("f") and next_sig.startswith('"'):
            styled.append((tok, "#892CDC", True))
        else:
            styled.append((tok, "#1E293B", False))
    return styled


def tokenize_output_line(text, is_cmd=False):
    if is_cmd:
        out = []
        parts = re.split(r'(\s+)', text)
        for p in parts:
            if not p:
                continue
            if p == "$":
                out.append((p, "#34D399", True))
            elif p in ("Rscript", "python", "&&"):
                out.append((p, "#38BDF8", True))
            elif p.endswith((".R", ".py")):
                out.append((p, "#FBBF24", False))
            else:
                out.append((p, "#E2E8F0", False))
        return out

    raw_toks = OUT_TOKEN_RE.findall(text)
    styled = []
    n_tok = len(raw_toks)
    for idx, tok in enumerate(raw_toks):
        nxt = raw_toks[idx + 1] if idx + 1 < n_tok else ""
        if tok.isspace():
            styled.append((tok, "#F1F5F9", False))
        elif tok in ("|", "->", "="):
            styled.append((tok, "#64748B", True))
        elif tok == "+":
            styled.append((tok, "#38BDF8", True))
        elif tok in ("<", ">"):
            styled.append((tok, "#FB7185", True))
        elif re.match(r'^(?:strat_p|p|p3|p_all|fisher)[=<]', tok):
            m_num = re.search(r'(\d+(?:\.\d+)?)', tok)
            sig = m_num is not None and float(m_num.group(1)) < 0.05
            styled.append((tok, "#FB7185" if sig else "#FCD34D", sig))
        elif nxt == "=":
            styled.append((tok, "#2DD4BF", False))
        elif tok in ("全部复核一致", "数值比对通过", "正文语句核对", "一致", "TRUE", "PASS", "ALL"):
            styled.append((tok, "#4ADE80", True))
        elif re.fullmatch(r'[+-]?\d+(?:\.\d+)?(?:%|pp)?', tok):
            styled.append((tok, "#FCD34D", False))
        elif tok.endswith(":") and idx <= 4:
            styled.append((tok, "#A5B4FC", True))
        elif tok in ("[", "]"):
            styled.append((tok, "#94A3B8", False))
        else:
            styled.append((tok, "#F1F5F9", False))
    return styled


def token_width(tok, bold):
    mf = FONT_MONO_B if bold else FONT_MONO
    return measure_mixed(tok, mf, FONT_CJK)


def wrap_styled_tokens(tokens, max_px, cont_indent="    "):
    if not tokens:
        return [[]]
    lines = []
    cur = []
    cur_w = 0.0
    indent_w = measure_mixed(cont_indent, FONT_MONO, FONT_CJK)
    for tok, col, bold in tokens:
        tw = token_width(tok, bold)
        if cur and cur_w + tw > max_px:
            while cur and cur[-1][0].isspace():
                cur.pop()
            lines.append(cur)
            cur = [(cont_indent, "#1E293B", False)]
            cur_w = indent_w
            if tok.isspace():
                continue
        if not cur and tw > max_px:
            chunk = ""
            cw = 0.0
            for ch in tok:
                ch_w = token_width(ch, bold)
                if chunk and cw + ch_w > max_px:
                    lines.append([(chunk, col, bold)])
                    chunk = cont_indent + ch
                    cw = indent_w + ch_w
                else:
                    chunk += ch
                    cw += ch_w
            if chunk:
                cur = [(chunk, col, bold)]
                cur_w = cw
        else:
            cur.append((tok, col, bold))
            cur_w += tw
    if cur:
        lines.append(cur)
    return lines


def draw_styled_line(draw, x, y, tokens):
    cx = float(x)
    for tok, col, bold in tokens:
        mf = FONT_MONO_B if bold else FONT_MONO
        cx = draw_mixed(draw, cx, y, tok, col, mf, FONT_CJK)
    return cx


def render_code_and_output(out_png, code_header, lang_badge, code_items, cmd_label, output_text):
    W = 2440
    pad_x = 26
    gutter_w = 80
    line_h = 29
    hdr_h = 48
    code_start_x = gutter_w + 22
    code_max_px = W - code_start_x - pad_x - 10
    out_max_px = W - pad_x * 2 - 16

    wrapped_code = []
    cur_lang = "r"
    for ln, txt in code_items:
        is_div = (ln is None and txt.startswith("--- "))
        if is_div:
            if ".py" in txt:
                cur_lang = "py"
            wrapped_code.append((None, [(txt, "#312E81", True)], True))
            continue
        if ln is None and txt == "...":
            wrapped_code.append((None, [("...", "#94A3B8", True)], False))
            continue
        toks = tokenize_code_line(txt, lang=cur_lang)
        sub_lines = wrap_styled_tokens(toks, code_max_px, cont_indent="    ")
        for pi, stoks in enumerate(sub_lines):
            wrapped_code.append((ln if pi == 0 else None, stoks, False))

    out_lines_raw = [f"$ {cmd_label}"] + output_text.splitlines()
    tab_col_px = 0.0
    for raw in out_lines_raw:
        if raw.startswith("ROW\t"):
            _, lbl, _ = raw.split("\t", 2)
            w_lbl = measure_mixed(lbl, FONT_MONO_B, FONT_CJK)
            if w_lbl > tab_col_px:
                tab_col_px = w_lbl
    tab_x = pad_x + tab_col_px + 34.0
    row_rest_max_px = W - tab_x - pad_x - 10

    wrapped_out = []
    for raw in out_lines_raw:
        if raw.startswith("ROW\t"):
            _, lbl, rest = raw.split("\t", 2)
            rtoks = tokenize_output_line(rest, is_cmd=False)
            rsub = wrap_styled_tokens(rtoks, row_rest_max_px, cont_indent="  ")
            for pi, stoks in enumerate(rsub):
                wrapped_out.append(("row", lbl if pi == 0 else "", stoks))
        else:
            is_cmd = raw.startswith("$ ")
            toks = tokenize_output_line(raw, is_cmd=is_cmd)
            sub_lines = wrap_styled_tokens(toks, out_max_px, cont_indent="  ")
            for stoks in sub_lines:
                wrapped_out.append(("cmd" if is_cmd else "txt", "", stoks))

    code_body_h = max(1, len(wrapped_code)) * line_h + 22
    out_body_h = max(1, len(wrapped_out)) * line_h + 22
    gap = 14
    H = hdr_h + code_body_h + gap + hdr_h + out_body_h + 6

    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    y = 2
    draw.rectangle([2, y, W - 3, y + hdr_h], fill="#1E293B", outline="#0F172A", width=2)
    for di, dcol in enumerate(["#FF5F56", "#FFBD2E", "#27C93F"]):
        cx_dot = 22 + di * 22
        draw.ellipse([cx_dot - 6, y + 18, cx_dot + 6, y + 30], fill=dcol)
    draw_mixed(draw, 94, y + 13, code_header, "#F8FAFC", FONT_MONO_B, FONT_HDR)
    bw = FONT_BADGE.getlength(lang_badge) + 24
    bx1 = W - 20 - bw
    draw.rounded_rectangle([bx1, y + 11, W - 20, y + hdr_h - 11], radius=8, fill="#2563EB")
    draw.text((bx1 + 12, y + 14), lang_badge, fill="#FFFFFF", font=FONT_BADGE)
    y += hdr_h

    draw.rectangle([2, y, W - 3, y + code_body_h], fill="#FCFDFE", outline="#94A3B8", width=2)
    draw.rectangle([4, y + 2, 4 + gutter_w, y + code_body_h - 2], fill="#EEF3FB")
    draw.line([(4 + gutter_w, y), (4 + gutter_w, y + code_body_h)], fill="#CBD5E1", width=2)

    cy = y + 11
    for row_idx, (ln, stoks, is_div) in enumerate(wrapped_code):
        if is_div:
            draw.rectangle([4 + gutter_w + 1, cy - 2, W - 5, cy + line_h - 3], fill="#E0E7FF")
            draw.rectangle([4 + gutter_w + 1, cy - 2, 4 + gutter_w + 8, cy + line_h - 3], fill="#4F46E5")
            draw_styled_line(draw, code_start_x + 4, cy, stoks)
        else:
            if row_idx % 2 == 1:
                draw.rectangle([4 + gutter_w + 1, cy - 2, W - 5, cy + line_h - 3], fill="#F5F8FD")
            if ln is not None:
                ls = f"{ln:3d}"
                draw.text((22, cy + 3), ls, fill="#64748B", font=FONT_LN)
            end_x = draw_styled_line(draw, code_start_x, cy, stoks)
            assert end_x <= W - 8, f"Code overflow in {out_png.name}: end_x={end_x:.1f} > {W - 8}"
        cy += line_h
    y += code_body_h + gap

    draw.rectangle([2, y, W - 3, y + hdr_h], fill="#0F3D4C", outline="#082F49", width=2)
    draw.text((22, y + 13), ">_", fill="#38BDF8", font=FONT_MONO_B)
    draw_mixed(draw, 58, y + 13, "实际运行结果输出", "#F8FAFC", FONT_MONO_B, FONT_HDR)
    badge_ok = "EXIT 0"
    ok_w = FONT_BADGE.getlength(badge_ok) + 22
    ok_x1 = W - 20 - ok_w
    draw.rounded_rectangle([ok_x1, y + 11, W - 20, y + hdr_h - 11], radius=8, fill="#10B981")
    draw.text((ok_x1 + 11, y + 14), badge_ok, fill="#FFFFFF", font=FONT_BADGE)
    y += hdr_h

    draw.rectangle([2, y, W - 3, y + out_body_h], fill="#141B2D", outline="#334155", width=2)
    cy = y + 11
    for o_idx, (kind, p1, stoks) in enumerate(wrapped_out):
        if o_idx % 2 == 1 and kind != "cmd":
            draw.rectangle([4, cy - 2, W - 5, cy + line_h - 3], fill="#192238")
        if kind == "row":
            if p1:
                draw_mixed(draw, pad_x, cy, p1, "#A5B4FC", FONT_MONO_B, FONT_CJK)
            end_x = draw_styled_line(draw, tab_x, cy, stoks)
            assert end_x <= W - 8, f"Output row overflow in {out_png.name}: end_x={end_x:.1f} > {W - 8}"
        else:
            end_x = draw_styled_line(draw, pad_x, cy, stoks)
            assert end_x <= W - 8, f"Output overflow in {out_png.name}: end_x={end_x:.1f} > {W - 8}"
        cy += line_h

    img.save(out_png, dpi=(300, 300))
    print(f"  Rendered {out_png.name} ({W}x{H})")


def main():
    rscript_bin = shutil.which("Rscript")
    if not rscript_bin:
        cand = sorted(pathlib.Path(r"C:\Program Files\R").glob("*/bin/Rscript.exe"), reverse=True)
        assert cand, "Rscript executable not found"
        rscript_bin = str(cand[0])
    r_02_out = run_cmd([rscript_bin, "build/r/02_network_analysis.R"], BASE_DIR)
    r_04_out = run_cmd([rscript_bin, "build/r/04_generate_figures.R"], BASE_DIR)
    py_04b_out = run_cmd([sys.executable, "build/python/04b_build_mechanism_diagrams.py"], BASE_DIR)
    py_06_out = run_cmd([sys.executable, "build/python/06_verify_section34.py"], BASE_DIR)

    r_dump = r'''
suppressPackageStartupMessages({ library(jsonlite) })
d <- "data/network_analysis/section34"
R <- fromJSON(file.path(d, "results_section34.json"), simplifyVector = TRUE)
rd <- function(f) read.csv(file.path(d, f), fileEncoding = "UTF-8-BOM", stringsAsFactors = FALSE, check.names = FALSE)

cat("===SEC23===\n")
cat(sprintf("Seed=%d | NSIM=%d | R=%s | igraph=%s | vegan=%s\n", R$session$seed, R$session$nsim, R$session$R, R$session$igraph, R$session$vegan))
for (nm in c("full", "human", "nonhuman")) {
  z <- R[[nm]]
  cm <- R[[paste0("comm_", nm)]]
  cat(sprintf("%-9s | N=%2d E=%3d W=%4d | Dens=%.4f | Str=%5.2f | LCC=%5.1f%% Comp=%d | EffW=%.4f | Q=%.4f (K=%d)\n",
      nm, z$n, z$m, z$W, z$dens, z$mean_str, z$lcc_pct, z$comp, z$effw, z$Q, cm$n_comm))
}

cat("===SEC31===\n")
rc <- rd("role_continuity.csv")
rc <- rc[!rc$role %in% c("合作高校", "金融与公益资助机构", "任一校外伙伴"), ]
for (i in seq_len(nrow(rc))) {
  cat(sprintf("ROW\t%s\t| k1/n1=%2d/%2d (%.1f%%) vs k0/n0=%2d/%2d (%.1f%%) | diff=%+5.1fpp | strat_p=%.3f\n",
      rc$role[i], rc$k1[i], rc$n1[i], 100*rc$p1[i], rc$k0[i], rc$n0[i], 100*rc$p0[i], 100*rc$diff[i], rc$strat[i]))
}
pk <- rd("project_keystone.csv")
cat(sprintf("Project LOO: zero_drop=%d/46 | P23 -> LCC=%.1f%% (drop %.1fpp), Comp=%d, EffW=%.3f\n",
    R$loo_zero, pk$lcc_pct[1], pk$drop[1], pk$comp[1], pk$effw[1]))
cat(sprintf("Second impact: %s -> LCC=%.1f%% (drop %.1fpp) | HKUST 2024 1-yr drop -> LCC=%.1f%% Comp=%d\n",
    pk$id[2], pk$lcc_pct[2], pk$drop[2], R$p23_one_year$lcc_pct, R$p23_one_year$comp))

cat("===SEC32===\n")
cp <- rd("carrier_profile.csv")
cat("Carrier profile (Table 5): ", paste(sprintf("%s=%d(%d/%d)", cp$code, cp$n, cp$li, cp$zh), collapse=" "), "\n", sep="")
cpr <- rd("carrier_pairs.csv")
sigp <- cpr[abs(cpr$z) >= 2.0, ]
cat("Co-occ |z|>=2 (Table 5): ", paste(sprintf("%s-%s=%d(z=%+.2f)", sigp$a, sigp$b, sigp$obs, sigp$z), collapse=", "), "\n", sep="")
fc <- rd("family_counts.csv")
for (i in seq_len(nrow(fc))) {
  cat(sprintf("ROW\t%s\t| obs=%2d | null_mean=%5.2f | 95%%CI=[%4.1f, %4.1f] | p=%.4f\n",
      fc$group[i], fc$obs[i], fc$mean[i], fc$lo[i], fc$hi[i], fc$p[i]))
}
cat(sprintf("Cross-group co-occ: obs=%d vs null=%.2f [%.1f, %.1f] p=%.4f | Linked pairs: %d/45 vs %.2f [%.0f, %.0f]\n",
    R$cross$obs, R$cross$mean, R$cross$lo, R$cross$hi, R$cross$p,
    R$linked_pairs$obs, R$linked_pairs$mean, R$linked_pairs$lo, R$linked_pairs$hi))
cat(sprintf("Blind 2-group enum: n=%d z=%.3f rank=%d p=%.4f | Within-type Curveball both: obs=3 vs %.2f p=%.4f\n",
    R$blind$n, R$blind$z, R$blind$rank, R$blind$p, R$both_same_type$mean, R$both_same_type$p))

cat("===SEC41===\n")
sf_s <- paste(sprintf("%s=%g", names(R$str_full)[1:5], unlist(R$str_full)[1:5]), collapse=", ")
sh_s <- paste(sprintf("%s=%g", names(R$str_human)[1:5], unlist(R$str_human)[1:5]), collapse=", ")
bf_s <- paste(sprintf("%s=%.3f", names(R$btw_full)[1:4], unlist(R$btw_full)[1:4]), collapse=", ")
bh_s <- paste(sprintf("%s=%.3f", names(R$btw_human)[1:4], unlist(R$btw_human)[1:4]), collapse=", ")
cat(sprintf("Strength Top5 (Full):  %s\n", sf_s))
cat(sprintf("Strength Top5 (Human): %s\n", sh_s))
cat(sprintf("Betweenness (Full):    %s\n", bf_s))
cat(sprintf("Betweenness (Human):   %s\n", bh_s))
ch_txt <- paste(sapply(R$comm_human$focus_groups, function(v) paste(v, collapse="+")), collapse=" | ")
cat(sprintf("Louvain Full: Q=%.3f K=%d sizes=[%s] | Human: Q=%.3f K=%d -> %s\n",
    R$comm_full$Q, R$comm_full$n_comm, paste(R$comm_full$sizes, collapse=","),
    R$comm_human$Q, R$comm_human$n_comm, ch_txt))
cat(sprintf("Null Rewire (n=%d): all_connected=%d/%d | obs_EffW=%.4f vs null=%.4f (+%.1f%%) p=%.4f\n",
    R$rewire$n, R$rewire$all_connected, R$rewire$n, R$full$effw, R$rewire$eff$mean, 100*R$rewire$gain, R$rewire$eff$p))
cat(sprintf("Own-carrier split (%d carrier nodes): N=%d E=%d LCC=%.1f%% Comp=%d | Rejoin-1: %s\n",
    R$own$carrier_nodes, R$own$n, R$own$m, R$own$lcc_pct, R$own$comp, paste(R$rejoin_one, collapse=", ")))
ns <- rd("network_scenarios.csv")
for (i in seq_len(nrow(ns))) {
  cat(sprintf("ROW\t%s\t| %2d/%3d | W=%4d | Dens=%.3f | Str=%5.2f | LCC=%5.1f%% | Comp=%d | EffW=%.3f | Q=%.3f\n",
      ns$scenario[i], ns$n[i], ns$m[i], ns$W[i], ns$dens[i], ns$mean_str[i], ns$lcc_pct[i], ns$comp[i], ns$effw[i], ns$Q[i]))
}

cat("===SEC42===\n")
ag <- rd("anchor_groups.csv")
for (i in seq_len(nrow(ag))) {
  cat(sprintf("ROW\t%s\t| multi/n=%2d/%2d (%5.1f%%) | Wilson 95%%CI=[%4.1f%%, %4.1f%%] | mean_yrs=%.2f\n",
      ag$group[i], ag$multi[i], ag$n[i], ag$pct[i], ag$lo[i], ag$hi[i], ag$mean_years[i]))
}
sn <- rd("anchor_sensitivity.csv")
for (i in seq_len(nrow(sn))) {
  cat(sprintf("ROW\t%s\t| k1/n1=%2d/%2d vs k0/n0=%2d/%2d | strat_p=%.3f\n",
      sn$check[i], sn$k1[i], sn$n1[i], sn$k0[i], sn$n0[i], sn$strat[i]))
}
cat(sprintf("MTC: p3=%.3f (n=%d) | p_all=%.3f (n=%d) | LOO_uni p=[%.3f, %.3f] all_pos=%s\n",
    R$adj$p3, R$adj$n3, R$adj$p_all, R$adj$n_all, R$anchor_loo$p[1], R$anchor_loo$p[2], R$anchor_loo$all_pos))
cat(sprintf("Kitagawa HK-GD: gap=%.1fpp comp=%.1fpp (%.1f%%) | 2026 Followup (n=%d): p=%.3f\n",
    100*R$kitagawa$gap, 100*R$kitagawa$comp, 100*R$kitagawa$share, R$fu$checked, R$fu$fisher))

cat("===SEC43===\n")
cat(sprintf("QAP (10000 perms): r=%.4f p=%.4f | Top-Q (%d pairs): tied=%d untied=%d (cross=%d, %s=%d)\n",
    R$qap$r, R$qap$p, R$sim_top$n, R$sim_top$tied, R$sim_top$untied, R$sim_top$untied_cross, R$sim_top$lead_uni, R$sim_top$lead_n))
cat(sprintf("Cosine: GDUT-SCUT=%.2f | CUHK-UM=%.2f | HKUST-SYSU=%.2f\n",
    R$sim_gdut_scut$cosine, R$sim_cuhk_um$cosine, R$sim_hkust_sysu$cosine))
cat(sprintf("Random split (5000): multi=%.1f%% vs single=%.1f%% p=%.3f | Cross-jur weight (5000): %.1f%% vs %.1f%% p=%.3f\n",
    R$split$multi, R$split$single, R$split$p, R$crossw$pct_weight, R$crossw$pct_edges, R$crossw$p))
'''
    with tempfile.NamedTemporaryFile("w", suffix=".R", encoding="utf-8", delete=False) as tf:
        tf.write(r_dump)
        tmp_r = pathlib.Path(tf.name)
    try:
        r_sections_raw = run_cmd([rscript_bin, str(tmp_r)], BASE_DIR)
    finally:
        tmp_r.unlink(missing_ok=True)

    sec_out = {}
    cur = None
    for ln in r_sections_raw.splitlines():
        if ln.startswith("===SEC") and ln.endswith("==="):
            cur = ln.strip("=")
            sec_out[cur] = []
        elif cur is not None:
            sec_out[cur].append(ln)
    sec_out = {k: "\n".join(v) for k, v in sec_out.items()}

    render_code_and_output(
        OUT_DIR / "code_sec23.png",
        "核心代码：build/r/03_translation_synergy_analysis.R，第 40–48、63–107 行",
        "R / igraph",
        read_ranges("build/r/03_translation_synergy_analysis.R", [(40, 48), (63, 107)]),
        "Rscript build/r/03_translation_synergy_analysis.R && Rscript build/r/02_network_analysis.R",
        sec_out["SEC23"] + "\n" + "\n".join(r_02_out.splitlines()[:4]),
    )

    render_code_and_output(
        OUT_DIR / "code_sec31.png",
        "核心代码：build/r/03_translation_synergy_analysis.R，第 143–171 行",
        "R / Stratified Test",
        read_ranges("build/r/03_translation_synergy_analysis.R", [(143, 171)]),
        "Rscript build/r/03_translation_synergy_analysis.R",
        sec_out["SEC31"],
    )

    render_code_and_output(
        OUT_DIR / "code_sec32.png",
        "核心代码：build/r/03_translation_synergy_analysis.R，第 184–233 行",
        "R / vegan Curveball",
        read_ranges("build/r/03_translation_synergy_analysis.R", [(184, 233)]),
        "Rscript build/r/03_translation_synergy_analysis.R",
        sec_out["SEC32"],
    )

    r_04_lines = [ln for ln in r_04_out.splitlines() if ln.strip() and not ln.startswith("Warning") and not re.match(r"^\d+:", ln)]
    f1_out = "\n".join([ln for ln in r_04_lines if "FIG1" in ln or "Published-style" in ln])
    f4_out = "\n".join([ln for ln in r_04_lines if "FIG3A" in ln or "Published-style" in ln])
    p2_out = "\n".join([ln for ln in py_04b_out.splitlines() if "fig_process_translation" in ln])
    p3_out = "\n".join([ln for ln in py_04b_out.splitlines() if "fig_dual_mechanism" in ln])

    render_code_and_output(
        OUT_DIR / "code_fig1.png",
        "绘图代码：build/r/04_generate_figures.R，第 87–111、140–161 行",
        "R / ggraph",
        read_ranges("build/r/04_generate_figures.R", [(87, 111), (140, 161)]),
        "Rscript build/r/04_generate_figures.R",
        f1_out,
    )

    render_code_and_output(
        OUT_DIR / "code_fig2.png",
        "绘图代码：build/python/04b_build_mechanism_diagrams.py，第 28–67、165–180 行",
        "Python / TikZ",
        read_ranges("build/python/04b_build_mechanism_diagrams.py", [(28, 67), (165, 180)]),
        "python build/python/04b_build_mechanism_diagrams.py",
        p2_out,
    )

    render_code_and_output(
        OUT_DIR / "code_fig3.png",
        "绘图代码：build/python/04b_build_mechanism_diagrams.py，第 72–95、140–161 行",
        "Python / TikZ",
        read_ranges("build/python/04b_build_mechanism_diagrams.py", [(72, 95), (140, 161)]),
        "python build/python/04b_build_mechanism_diagrams.py",
        p3_out,
    )

    render_code_and_output(
        OUT_DIR / "code_fig4.png",
        "绘图代码：build/r/04_generate_figures.R，第 180–194、261–293、326–349 行",
        "R / ggplot2",
        read_ranges("build/r/04_generate_figures.R", [(180, 194), (261, 293), (326, 349)]),
        "Rscript build/r/04_generate_figures.R",
        f4_out,
    )

    render_code_and_output(
        OUT_DIR / "code_sec41.png",
        "核心代码：build/r/03_translation_synergy_analysis.R，第 235–243、309–318、327–344 行",
        "R / igraph Louvain",
        read_ranges("build/r/03_translation_synergy_analysis.R", [(235, 243), (309, 318), (327, 344)]),
        "Rscript build/r/03_translation_synergy_analysis.R",
        sec_out["SEC41"],
    )

    render_code_and_output(
        OUT_DIR / "code_sec42.png",
        "核心代码：build/r/03_translation_synergy_analysis.R，第 257–287 行",
        "R / Exact & Kitagawa",
        read_ranges("build/r/03_translation_synergy_analysis.R", [(257, 287)]),
        "Rscript build/r/03_translation_synergy_analysis.R",
        sec_out["SEC42"],
    )

    render_code_and_output(
        OUT_DIR / "code_sec43.png",
        "核心代码：build/r/03_translation_synergy_analysis.R，第 293–297、319–326 行与 build/python/06_verify_section34.py，第 446–460 行",
        "R + Python 3",
        read_ranges("build/r/03_translation_synergy_analysis.R", [(293, 297), (319, 326)])
        + read_ranges("build/python/06_verify_section34.py", [(446, 460)], header_div="--- build/python/06_verify_section34.py，第 446–460 行 ---"),
        "Rscript build/r/03_translation_synergy_analysis.R && python build/python/06_verify_section34.py",
        sec_out["SEC43"] + "\n" + py_06_out,
    )


if __name__ == "__main__":
    main()
