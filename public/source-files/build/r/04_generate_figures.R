# -*- coding: utf-8 -*-
# 图1至图4的唯一绘制脚本（纯黑白灰度期刊印刷优化版，全部使用高校正式全称）。
# 全部数据读自 data/，图内不含标题，标题与说明写入期刊图题与图注
# 运行顺序：Rscript 03_translation_synergy_analysis.R，再 Rscript 04_generate_figures.R
suppressPackageStartupMessages({
  library(igraph); library(ggplot2); library(ggraph); library(ggrepel); library(patchwork); library(jsonlite); library(ragg); library(scales)
})
args <- commandArgs(trailingOnly = FALSE)
script_flag <- grep("^--file=", args, value = TRUE)
script_dir <- if (length(script_flag) > 0) dirname(normalizePath(gsub("~+~", " ", sub("^--file=", "", script_flag[1]), fixed = TRUE))) else getwd()
base_dir <- normalizePath(file.path(script_dir, "..", ".."))
res_dir <- file.path(base_dir, "data", "network_analysis", "section34")
out_dirs <- file.path(base_dir, c("build/latex/journal/figures", "build/latex/report/figures", "data/network_analysis/figures"))
for (d in out_dirs) dir.create(d, showWarnings = FALSE, recursive = TRUE)
rd <- function(f) read.csv(f, fileEncoding = "UTF-8-BOM", stringsAsFactors = FALSE, check.names = FALSE)
rs <- function(f) rd(file.path(res_dir, f))
RES <- fromJSON(file.path(res_dir, "results_section34.json"))
P <- rd(file.path(base_dir, "data/coded_dataset/01_gba_46_projects_coding.csv"))
H <- rd(file.path(base_dir, "data/coded_dataset/02_human_external_actors.csv"))
P$w <- as.integer(P$duration_years); P$multi <- as.integer(P$w >= 2)

# ------------------------------------------------------------------ 纯黑白灰度期刊样式
FAM <- "Microsoft YaHei"
W_MM <- 175
ACC <- "#000000"; INK <- "#1A1A1A"; DARK <- "#4D4D4D"; MID <- "#7A7A7A"; PALE <- "#CCCCCC"
# 三地区按高对比度三档灰度编码（黑 / 中灰 / 纯白黑框），黑白印刷完全可辨
REG <- c("广东" = "#1A1A1A", "香港" = "#9E9E9E", "澳门" = "#FFFFFF")
PT <- function(x) x / .pt
th <- theme_minimal(base_family = FAM, base_size = 7.5) +
  theme(text = element_text(colour = INK), axis.text = element_text(size = 7, colour = INK), axis.title = element_text(size = 7.5),
        panel.grid.minor = element_blank(), panel.grid.major = element_line(linewidth = .25, colour = "#E5E5E5"),
        legend.text = element_text(size = 7), legend.title = element_text(size = 7), legend.key.size = unit(3.2, "mm"),
        legend.margin = margin(0, 0, 0, 0), legend.box.spacing = unit(1, "mm"),
        plot.tag = element_text(size = 9.5, face = "bold"), plot.margin = margin(1, 2, 1, 1, "mm"))
tv <- theme_void(base_family = FAM, base_size = 7.5) +
  theme(legend.text = element_text(size = 7, colour = INK), legend.title = element_text(size = 7, colour = INK), legend.key.size = unit(3.2, "mm"),
        legend.margin = margin(0, 0, 0, 0), legend.box.spacing = unit(1, "mm"), plot.tag = element_text(size = 9.5, face = "bold"), plot.margin = margin(1, 1, 1, 1, "mm"))
save_fig <- function(p, f, h) {
  agg_png(file.path(out_dirs[1], f), width = W_MM, height = h, units = "mm", res = 600, background = "white"); print(p); dev.off()
  invisible(file.copy(file.path(out_dirs[1], f), file.path(out_dirs[-1], f), overwrite = TRUE))
}
pf <- function(p) ifelse(p < .001, "p<0.001", sprintf("p=%.3f", p))

# ------------------------------------------------------------------ 网络数据
codes <- sprintf("N%02d", 1:10)
KIT <- c("N01", "N03", "N04"); SITE <- c("N05", "N06", "N07", "N09"); GEN <- c("N02", "N08", "N10")
FAMN <- c(setNames(rep("器材类", 3), KIT), setNames(rep("设施类", 4), SITE), setNames(rep("通用类", 3), GEN))
unis <- unique(P$university); ext <- unique(H$actor[H$actor_category != "样本高校"])
M <- t(sapply(strsplit(P$nonhuman_codes, ";"), function(x) as.integer(codes %in% x))); dimnames(M) <- list(P$id, codes)
A <- matrix(0L, 46, 59, dimnames = list(P$id, c(unis, ext)))
for (i in 1:46) A[i, unique(c(P$university[i], H$actor[H$id == P$id[i]]))] <- 1L
wm <- function(B, w) { Z <- t(B) %*% (B * w); diag(Z) <- 0; Z }
reg_u <- setNames(P$region[match(unis, P$university)], unis)
reg_e <- setNames(H$region[match(ext, H$actor)], ext)
shared <- names(RES$shared_partners)
fund_act <- unique(H$actor[grepl("经费|资助|资金|基金", H$resource_type)])

# 确定性标签定位：在24个方向、三档距离中选择与节点、连线及已放置标签重叠最少的位置（适配高校正式全称）
place_labels <- function(d, seg, W, H, gap = 2.6, ch = 2.25, h = 2.6) {
  mx <- function(v) .07 * W + (v - min(d$x)) / diff(range(d$x)) * .86 * W; my <- function(v) .06 * H + (v - min(d$y)) / diff(range(d$y)) * .88 * H
  bx <- function(v) (v - .07 * W) / (.86 * W) * diff(range(d$x)) + min(d$x); by <- function(v) (v - .06 * H) / (.88 * H) * diff(range(d$y)) + min(d$y)
  X <- mx(d$x); Y <- my(d$y); tt <- seq(0, 1, length.out = 40)
  sx <- as.vector(outer(tt, seq_len(nrow(seg)), function(t, i) mx(seg$x[i]) * (1 - t) + mx(seg$xend[i]) * t)); sy <- as.vector(outer(tt, seq_len(nrow(seg)), function(t, i) my(seg$y[i]) * (1 - t) + my(seg$yend[i]) * t))
  id <- which(d$lab != ""); id <- id[order(-d$prio[id], -nchar(d$lab[id]))]; out <- data.frame(); box <- matrix(0, 0, 4)
  for (i in id) {
    w <- nchar(d$lab[i], "width") / 2 * ch; best <- NULL
    nb <- c(seg$xend[seg$x == d$x[i] & seg$y == d$y[i]], seg$x[seg$xend == d$x[i] & seg$yend == d$y[i]]); nv <- c(seg$yend[seg$x == d$x[i] & seg$y == d$y[i]], seg$y[seg$xend == d$x[i] & seg$yend == d$y[i]])
    vv <- if (length(nb)) c(mean(mx(nb)) - X[i], mean(my(nv)) - Y[i]) else c(0, 0); vv <- vv / max(sqrt(sum(vv^2)), 1e-9)
    for (xg in c(0, 1.8, 3.6)) for (a in seq(0, 345, 15) * pi / 180) {
      g <- gap + d$rad[i] + xg; cxm <- X[i] + (g + w / 2 - .5) * cos(a); cym <- Y[i] + (g + h / 2 - .5) * sin(a); b <- c(cxm - w / 2, cxm + w / 2, cym - h / 2, cym + h / 2)
      nd <- sum(X > b[1] - 1.3 & X < b[2] + 1.3 & Y > b[3] - 1.3 & Y < b[4] + 1.3); lb <- if (nrow(box)) sum(box[, 1] < b[2] + .6 & box[, 2] > b[1] - .6 & box[, 3] < b[4] + .4 & box[, 4] > b[3] - .4) else 0
      ed <- sum(sx > b[1] & sx < b[2] & sy > b[3] & sy < b[4]); of <- (b[1] < 0) + (b[2] > W) + (b[3] < 0) + (b[4] > H)
      sc <- 80 * lb + 28 * nd + ed + 50 * of + 3 * (cos(a) * vv[1] + sin(a) * vv[2]) + 2.5 * xg
      if (is.null(best) || sc < best$sc) best <- list(sc = sc, x = cxm, y = cym, b = b)
    }
    box <- rbind(box, best$b); out <- rbind(out, data.frame(name = d$name[i], lab = d$lab[i], lx = bx(best$x), ly = by(best$y), prio = d$prio[i]))
  }
  out
}

# ------------------------------------------------------------------ 图1 关系转译（纯黑白灰度 + 正式校名全称）
Wh <- wm(A, P$w); gh <- graph_from_adjacency_matrix(Wh, "undirected", weighted = TRUE)
W23 <- wm(A["P23", , drop = FALSE], 1); el <- as_edgelist(gh)
E(gh)$p23 <- W23[el] > 0
V(gh)$region <- c(reg_u, reg_e)[V(gh)$name]
V(gh)$kind <- ifelse(V(gh)$name %in% unis, "样本高校", ifelse(V(gh)$name %in% shared, "参加两校牵头项目", "其他校外机构"))
set.seed(11); lay <- create_layout(gh, layout = "stress", bbox = 14)
# 微调澳门两家共享机构菱形坐标，消除两点重叠
m_edu <- which(lay$name == "澳门中华教育会"); m_cat <- which(lay$name == "澳门天主教学校联会")
if (length(m_edu) == 1 && length(m_cat) == 1) {
  lay$x[m_edu] <- lay$x[m_edu] + 0.35; lay$y[m_edu] <- lay$y[m_edu] - 0.18
  lay$x[m_cat] <- lay$x[m_cat] - 0.35; lay$y[m_cat] <- lay$y[m_cat] + 0.18
}
lay$lab <- ifelse(lay$name %in% unis, lay$name, ifelse(lay$name %in% shared, lay$name, ""))
lay$is_uni <- lay$name %in% unis
# 15 个标注节点的确定性外围定位表（零碰撞、不压任意节点、引线不交叉）
f1_pos <- data.frame(
  name = c("香港理工大学", "中国银行香港", "香港科技大学", "广东工业大学", "澳门大学",
           "澳门天主教学校联会", "澳门科技大学", "华南理工大学", "深圳大学", "深圳市科学技术协会",
           "南方科技大学", "澳门中华教育会", "中山大学", "香港大学", "香港中文大学"),
  lx = c(2.75, 3.20, 3.40, -0.40, -0.40, -0.40, -0.40, -0.40, 2.70, 5.05, 6.55, 5.05, 5.95, 7.85, 7.85),
  ly = c(10.35, 9.45, 8.55, 6.95, 5.45, 4.05, 2.75, 0.45, -0.75, -0.75, 1.65, 2.85, 3.85, 5.75, 7.15),
  hj = c(0, 0, 0, 1, 1, 1, 1, 1, 0.5, 0, 0, 0, 0, 0, 0),
  stringsAsFactors = FALSE
)
f1_lbl <- merge(subset(lay, lab != ""), f1_pos, by = "name")
stopifnot(nrow(f1_lbl) == 15)
xr <- range(lay$x); yr <- range(lay$y)
fig1a <- ggraph(lay) +
  geom_edge_link(aes(filter = !p23, edge_width = weight), colour = "#C8C8C8", alpha = .85) +
  geom_edge_link(aes(filter = p23, edge_width = weight), colour = ACC, alpha = .95) +
  scale_edge_width(range = c(.25, 1.35), guide = "none") +
  geom_segment(data = f1_lbl, aes(x = x, y = y, xend = lx, yend = ly), colour = "#666666", linewidth = .28) +
  geom_node_point(aes(fill = region, shape = kind, size = kind), colour = INK, stroke = .55) +
  geom_node_point(aes(filter = kind == "参加两校牵头项目", shape = kind, size = kind, fill = region), colour = ACC, stroke = .95, show.legend = FALSE) +
  scale_shape_manual(values = c("样本高校" = 21, "参加两校牵头项目" = 23, "其他校外机构" = 21), breaks = c("样本高校", "参加两校牵头项目", "其他校外机构"), name = NULL) +
  scale_size_manual(values = c("样本高校" = 4.4, "参加两校牵头项目" = 2.9, "其他校外机构" = 1.7), breaks = c("样本高校", "参加两校牵头项目", "其他校外机构"), name = NULL) +
  scale_fill_manual(values = REG, breaks = names(REG), name = NULL) +
  geom_label(data = f1_lbl,
             aes(x = lx, y = ly, label = lab, hjust = hj, fontface = ifelse(is_uni, "bold", "plain"), colour = is_uni),
             family = FAM, size = PT(6.0), fill = "white", linewidth = 0, label.padding = unit(0.6, "pt")) +
  scale_colour_manual(values = c("TRUE" = ACC, "FALSE" = "#3D3D3D"), guide = "none") +
  coord_cartesian(xlim = c(-4.2, 10.8), ylim = c(-1.25, 10.95), clip = "off") +
  guides(fill = guide_legend(order = 1, override.aes = list(shape = 21, size = 3.1, colour = INK, stroke = .65)),
         shape = guide_legend(order = 2, override.aes = list(fill = "#9E9E9E", colour = c(INK, ACC, INK), stroke = c(.55, .95, .5), size = c(3.5, 2.7, 1.9))), size = "none") +
  tv + theme(legend.position = "bottom", legend.box = "vertical", legend.spacing.y = unit(.6, "mm"))

ro <- rs("role_continuity.csv")
ro <- ro[!ro$role %in% c("合作高校", "金融与公益资助机构", "任一校外伙伴"), ]
ro$role <- sub("经费资助关系", "经费资助", ro$role); ro <- ro[order(ro$diff), ]; ro$role <- factor(ro$role, ro$role); ro$hit <- ro$strat < .05
rl <- rbind(data.frame(role = ro$role, x = 100 * ro$p1, g = "有该类合作方", hit = ro$hit), data.frame(role = ro$role, x = 100 * ro$p0, g = "无该类合作方", hit = ro$hit))
fig1b <- ggplot(ro, aes(y = role)) +
  geom_segment(aes(x = 100 * p0, xend = 100 * p1, yend = role, colour = hit), linewidth = .7) +
  geom_point(data = rl, aes(x = x, shape = g, colour = hit), size = 1.9, fill = "white", stroke = .7) +
  geom_text(aes(x = 104, label = sprintf("%d项  %s", n1, pf(strat)), colour = hit), hjust = 0, size = PT(6.8), family = FAM) +
  scale_colour_manual(values = c("TRUE" = ACC, "FALSE" = "#4D4D4D"), guide = "none") +
  scale_shape_manual(values = c("有该类合作方" = 19, "无该类合作方" = 21), breaks = c("有该类合作方", "无该类合作方"), name = NULL) +
  guides(shape = guide_legend(override.aes = list(colour = "#4D4D4D", fill = "white"))) +
  scale_x_continuous(limits = c(35, 138), breaks = c(40, 60, 80, 100), expand = c(0, 0)) + labs(x = "跨年开展的项目占比/%", y = NULL) + th +
  theme(legend.position = "top", legend.justification = "left", panel.grid.major.y = element_blank())

ks <- rs("project_keystone.csv")[1:8, ]
sh <- c(P23 = "科考船港澳研学", P35 = "大湾区行星科学外展", P36 = "全港校际地质探索赛", P42 = "澳门科技实践基地", P05 = "水下清淤机器人科普", P13 = "机器人探索杯", P15 = "机械花STEAM项目", P39 = "赛马会“智”为未来计划", P18 = "澳门科普卫星")
stopifnot(all(ks$id %in% names(sh)))
ks$lab <- factor(paste(ks$id, sh[ks$id]), rev(paste(ks$id, sh[ks$id]))); ks$hit <- ks$id == "P23"; base <- RES$human$lcc_pct
fig1c <- ggplot(ks, aes(y = lab)) + geom_vline(xintercept = base, linetype = "22", linewidth = .35, colour = MID) +
  geom_segment(aes(x = base, xend = lcc_pct, yend = lab, colour = hit, linewidth = hit)) +
  geom_point(aes(x = lcc_pct, colour = hit, shape = hit), size = 2.0, fill = "white", stroke = .75) +
  geom_text(aes(x = lcc_pct - 2.2, label = sprintf("%.1f", lcc_pct), colour = hit, fontface = ifelse(hit, "bold", "plain")), hjust = 1, size = PT(6.8), family = FAM) +
  annotate("text", x = base + 1.5, y = 8, label = sprintf("全部项目\n%.1f", base), hjust = 0, vjust = .6, size = PT(6.8), lineheight = .95, family = FAM, colour = MID) +
  scale_colour_manual(values = c("TRUE" = ACC, "FALSE" = "#737373"), guide = "none") +
  scale_linewidth_manual(values = c("TRUE" = 1.05, "FALSE" = .55), guide = "none") +
  scale_shape_manual(values = c("TRUE" = 19, "FALSE" = 21), guide = "none") +
  scale_x_continuous(limits = c(20, 100), breaks = seq(20, 80, 20), expand = c(0, 0)) + labs(x = "移除该项目后的最大连通子图占比/%", y = NULL) + th + theme(panel.grid.major.y = element_blank())
fig1 <- fig1a + (fig1b / fig1c + plot_layout(heights = c(1, 1.05))) + plot_layout(widths = c(1.52, 1)) + plot_annotation(tag_levels = "a")
save_fig(fig1, "fig1_relational_translation.png", 114)

# ------------------------------------------------------------------ 图2 知识转译（单调纯黑白灰度热力图 + 黑白柱图 + 黑白区间图）
cp <- rs("carrier_pairs.csv"); cf <- rs("carrier_profile.csv"); ord <- c(KIT, SITE, GEN)
cp$i <- match(cp$a, ord); cp$j <- match(cp$b, ord); cp$r <- ord[pmax(cp$i, cp$j)]; cp$c <- ord[pmin(cp$i, cp$j)]
fl <- c("器材类", "设施类", "通用类")
cp$fr <- factor(FAMN[cp$r], fl); cp$fc <- factor(FAMN[cp$c], fl); cp$r <- factor(cp$r, rev(ord)); cp$c <- factor(cp$c, ord)
full_lab <- setNames(paste(cf$code, cf$name), cf$code)
# 单调灰度映射：-4（纯白，显著低于随机期望）至 0（浅中灰）至 +4（深炭黑，显著高于随机期望），黑白印刷无正负混淆
fig2a <- ggplot(cp, aes(c, r)) + geom_tile(aes(fill = z), colour = "#8C8C8C", linewidth = .35) +
  geom_text(aes(label = obs, colour = z > 1.3, fontface = ifelse(abs(z) >= 2, "bold", "plain")), size = PT(7), family = FAM) +
  scale_colour_manual(values = c("TRUE" = "white", "FALSE" = INK), guide = "none") +
  scale_fill_gradientn(colours = c("#FFFFFF", "#EDEDED", "#C8C8C8", "#6B6B6B", "#1A1A1A"),
                       values = rescale(c(-4, -1.5, 0, 2, 4)), limits = c(-4, 4), breaks = c(-4, -2, 0, 2, 4),
                       name = "与随机均值相差的标准差个数") +
  scale_x_discrete(position = "bottom", drop = TRUE) + scale_y_discrete(labels = full_lab, drop = TRUE) +
  facet_grid(fr ~ fc, scales = "free", space = "free") + labs(x = NULL, y = NULL) + th +
  theme(panel.grid.major = element_blank(), panel.spacing = unit(1.1, "mm"), strip.text.x = element_text(size = 7, margin = margin(b = 1)), strip.text.y = element_blank(),
        legend.position = "bottom", legend.key.width = unit(9, "mm"), legend.key.height = unit(2, "mm"), legend.title.position = "top", legend.title = element_text(size = 6.8, hjust = .5))
cb <- rbind(data.frame(code = cf$code, t = "理工科特色高校", n = cf$li), data.frame(code = cf$code, t = "综合性高校", n = cf$zh))
cb$f <- factor(FAMN[cb$code], fl); cb$code <- factor(cb$code, rev(ord)); cb$t <- factor(cb$t, c("综合性高校", "理工科特色高校"))
fig2b <- ggplot(cb, aes(n, code, fill = t)) + geom_col(width = .68, colour = INK, linewidth = .25) +
  geom_text(data = subset(cb, n >= 2), aes(label = n, colour = t), position = position_stack(vjust = .5), size = PT(7), family = FAM, show.legend = FALSE) +
  scale_colour_manual(values = c("理工科特色高校" = "white", "综合性高校" = INK)) +
  scale_fill_manual(values = c("理工科特色高校" = "#333333", "综合性高校" = "#DCDCDC"), breaks = c("理工科特色高校", "综合性高校"), name = NULL) +
  facet_grid(f ~ ., scales = "free_y", space = "free_y") + scale_x_continuous(expand = expansion(c(0, .04)), breaks = c(0, 10, 20)) + labs(x = "项目数", y = NULL) + th +
  theme(panel.grid.major.y = element_blank(), panel.spacing = unit(1.1, "mm"), strip.text.y = element_blank(), legend.position = "bottom", legend.direction = "vertical", legend.spacing.y = unit(0, "mm"), legend.key.spacing.y = unit(.3, "mm"))
fm <- rs("family_counts.csv"); fm$group <- factor(fm$group, rev(fm$group)); fm$hit <- fm$group == "两类兼用"
fig2c <- ggplot(fm, aes(y = group)) + geom_linerange(aes(xmin = lo, xmax = hi), linewidth = 2.6, colour = "#D6D6D6") +
  geom_point(aes(x = mean, shape = "随机期望与95%区间"), size = 2.0, colour = DARK, fill = "white", stroke = .65) +
  geom_point(aes(x = obs, fill = hit, shape = "实际项目数"), colour = ACC, size = 2.5, stroke = .7) +
  geom_text(aes(x = obs, label = obs, fontface = ifelse(hit, "bold", "plain")), colour = ACC, vjust = -1.05, size = PT(7.2), family = FAM) +
  scale_fill_manual(values = c("TRUE" = ACC, "FALSE" = "#9E9E9E"), guide = "none") +
  scale_shape_manual(values = c("实际项目数" = 23, "随机期望与95%区间" = 21), name = NULL) +
  scale_x_continuous(limits = c(0, 24), breaks = seq(0, 20, 5), expand = c(0, 0)) + scale_y_discrete(expand = expansion(add = c(.5, .75))) + labs(x = "项目数", y = NULL) + th +
  theme(panel.grid.major.y = element_blank(), legend.position = "bottom", legend.direction = "vertical", legend.spacing.y = unit(0, "mm"), legend.key.spacing.y = unit(.3, "mm")) +
  guides(shape = guide_legend(override.aes = list(size = c(2.4, 2.0), colour = c(ACC, DARK), fill = c(ACC, "white"))))
fig2 <- fig2a + fig2b + fig2c + plot_layout(widths = c(2.35, .62, 1.05)) + plot_annotation(tag_levels = "a")
save_fig(fig2, "fig2_knowledge_translation.png", 78)

# ------------------------------------------------------------------ 图3 协同网络与各类行动者的使用范围（纯黑白灰度 + 正式校名全称）
B <- cbind(A, M); Wf <- wm(B, P$w); nm <- colnames(B)
CARC <- c("器材类" = "#2B2B2B", "设施类" = "#9E9E9E", "通用类" = "#FFFFFF")
CAR_LTY <- c("器材类" = "dashed", "设施类" = "solid", "通用类" = "dotted")
CAR_ECOL <- c("器材类" = "#444444", "设施类" = "#666666", "通用类" = "#B0B0B0")
uo <- c("华南理工大学", "南方科技大学", "深圳大学", "广东工业大学", "中山大学", "香港科技大学", "香港理工大学", "香港大学", "香港中文大学", "澳门大学", "澳门科技大学")
stopifnot(setequal(uo, unis))
eu <- lapply(split(H$university[H$actor_category != "样本高校"], H$actor[H$actor_category != "样本高校"]), unique)
slot <- data.frame(); pos <- 0
for (k in seq_along(uo)) {
  u <- uo[k]; own_e <- names(eu)[sapply(eu, function(z) length(z) == 1 && z == u)]
  own_e <- own_e[order(own_e %in% fund_act, own_e)]; m <- max(length(own_e), 1)
  slot <- rbind(slot, data.frame(name = if (length(own_e)) own_e else NA, uni = u, p = pos + seq_len(m))); pos <- pos + m
  nx <- uo[k %% length(uo) + 1]; sh_e <- names(eu)[sapply(eu, function(z) setequal(z, c(u, nx)))]
  if (length(sh_e)) { slot <- rbind(slot, data.frame(name = sh_e, uni = NA, p = pos + seq_along(sh_e))); pos <- pos + length(sh_e) }
  pos <- pos + ifelse(reg_u[u] == reg_u[nx], .7, 2)
}
ang <- function(p) pi / 2 + .35 - 2 * pi * p / pos
xy <- rbind(data.frame(name = slot$name[!is.na(slot$name)], t = ang(slot$p[!is.na(slot$name)]), r = 3.92),
            data.frame(name = uo, t = ang(tapply(slot$p, factor(slot$uni, uo), mean)), r = 2.38),
            data.frame(name = c(KIT, "N02", SITE, "N08", "N10"), t = pi / 2 + .5 - 2 * pi * (0:9) / 10, r = 1.22))
xy$x <- xy$r * cos(xy$t); xy$y <- xy$r * sin(xy$t); stopifnot(nrow(xy) == 69, setequal(xy$name, nm))
xy$kind <- ifelse(xy$name %in% unis, paste0(reg_u[xy$name], "高校"), ifelse(xy$name %in% codes, paste0(FAMN[xy$name], "载体"), ifelse(xy$name %in% fund_act, "资助机构", "其他校外机构")))
eg <- which(Wf > 0 & upper.tri(Wf), arr.ind = TRUE); eg <- data.frame(a = nm[eg[, 1]], b = nm[eg[, 2]], w = Wf[eg]); stopifnot(nrow(eg) == 365)
ia <- match(eg$a, xy$name); ib <- match(eg$b, xy$name); eg <- cbind(eg, x = xy$x[ia], y = xy$y[ia], xe = xy$x[ib], ye = xy$y[ib])
ty <- function(n) ifelse(n %in% unis, "u", ifelse(n %in% codes, "c", "e")); eg$t <- paste0(ty(eg$a), ty(eg$b)); eg$fam <- FAMN[eg$b]
fs <- c("教育部港澳台事务办公室" = "教育部港澳台办", "澳门科学技术发展基金" = "澳门科技基金", "中国银行澳门分行" = "中国银行澳门分行", "香港上海汇丰银行基金" = "汇丰银行基金", "埃克森美孚香港有限公司" = "埃克森美孚香港", "中国银行香港" = "中国银行香港",
        "香港创新科技署" = "香港创新科技署", "太古集团慈善信托基金" = "太古慈善基金", "香港赛马会慈善信托基金" = "香港赛马会基金", "环境及自然保育基金" = "环境保育基金", "TUYF慈善信托基金" = "TUYF慈善基金")
stopifnot(setequal(names(fs), fund_act))
fx <- xy[xy$name %in% fund_act, ]; fx$lab <- fs[fx$name]; ux <- xy[xy$name %in% unis, ]; cx <- xy[xy$name %in% codes, ]
cx$dark_bg <- FAMN[cx$name] == "器材类"
KL <- c("广东高校", "香港高校", "澳门高校", "资助机构", "器材类载体", "设施类载体", "通用类载体", "其他校外机构")
KF <- setNames(c(REG, ACC, CARC, "#D4D4D4"), KL); KS <- setNames(c(21, 21, 21, 23, 22, 22, 22, 21), KL); KZ <- setNames(c(4.1, 4.1, 4.1, 2.7, 5.7, 5.7, 5.7, 1.6), KL)
xy$kind <- factor(xy$kind, KL); stopifnot(!anyNA(xy$kind))
xy$ulab <- ifelse(xy$name %in% unis, xy$name, "")
xy$unx <- ifelse(xy$name %in% unis, .46 * cos(xy$t), 0)
xy$uny <- ifelse(xy$name %in% unis, .46 * sin(xy$t), 0)
# 精确微调 5 所边界与顶部高校的标签偏移，确保与自身圆框、外圈节点及相邻校名均留出充裕白隙
xy$unx[xy$name == "澳门科技大学"] <-  0.32; xy$uny[xy$name == "澳门科技大学"] <-  0.68
xy$unx[xy$name == "华南理工大学"] <- -0.36; xy$uny[xy$name == "华南理工大学"] <-  0.42
xy$unx[xy$name == "南方科技大学"] <-  0.40; xy$uny[xy$name == "南方科技大学"] <-  0.76
xy$unx[xy$name == "中山大学"]     <-  0.72; xy$uny[xy$name == "中山大学"]     <- -0.18
xy$unx[xy$name == "广东工业大学"] <-  0.15; xy$uny[xy$name == "广东工业大学"] <-  0.58
fx_l <- subset(fx, cos(t) < 0); fx_r <- subset(fx, cos(t) >= 0)
fig3a <- ggplot() + coord_equal(xlim = c(-7.2, 7.2), ylim = c(-4.75, 4.75), clip = "off") +
  geom_segment(data = eg[eg$t == "ec", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#EEEEEE", linewidth = .18) +
  geom_segment(data = eg[eg$t == "cc", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#E2E2E2", linewidth = .25) +
  geom_segment(data = eg[eg$t == "ee", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#D4D4D4", linewidth = .22) +
  geom_segment(data = eg[eg$t == "uc", ], aes(x = x, y = y, xend = xe, yend = ye, linewidth = w, colour = fam, linetype = fam), alpha = .65) +
  geom_segment(data = eg[eg$t == "ue", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#9A9A9A", linewidth = .32) +
  geom_segment(data = eg[eg$t == "uu", ], aes(x = x, y = y, xend = xe, yend = ye), colour = ACC, linewidth = .95) +
  scale_linewidth(range = c(.25, 1.35), guide = "none") +
  scale_colour_manual(values = CAR_ECOL, guide = "none") +
  scale_linetype_manual(values = CAR_LTY, guide = "none") +
  geom_point(data = xy, aes(x, y, fill = kind, shape = kind, size = kind), colour = INK, stroke = .55) +
  scale_fill_manual(values = KF, breaks = KL, name = NULL) + scale_shape_manual(values = KS, breaks = KL, name = NULL) + scale_size_manual(values = KZ, breaks = KL, name = NULL) +
  geom_text(data = cx, aes(x, y, label = name), colour = ifelse(cx$dark_bg, "white", INK), family = FAM, size = PT(6.3), fontface = "bold") +
  geom_text_repel(data = xy, aes(x = x, y = y, label = ulab),
                  nudge_x = xy$unx, nudge_y = xy$uny,
                  family = FAM, size = PT(6.5), fontface = "bold", colour = ACC, bg.color = "white", bg.r = .16,
                  force = 14, force_pull = .28, box.padding = .48, point.padding = .68,
                  segment.colour = "#555555", segment.size = .25, min.segment.length = .12,
                  max.iter = 40000, seed = 19, max.overlaps = Inf) +
  geom_text_repel(data = fx_l, aes(x = x, y = y, label = lab),
                  nudge_x = -0.65, direction = "y", hjust = 1,
                  family = FAM, size = PT(6.8), fontface = "bold", colour = INK, bg.color = "white", bg.r = .12,
                  force = 3.5, box.padding = .26, point.padding = .25,
                  segment.colour = "#555555", segment.size = .25, min.segment.length = 0,
                  xlim = c(-7.15, -4.15), seed = 21, max.overlaps = Inf) +
  geom_text_repel(data = fx_r, aes(x = x, y = y, label = lab),
                  nudge_x = 0.65, direction = "y", hjust = 0,
                  family = FAM, size = PT(6.8), fontface = "bold", colour = INK, bg.color = "white", bg.r = .12,
                  force = 3.5, box.padding = .26, point.padding = .25,
                  segment.colour = "#555555", segment.size = .25, min.segment.length = 0,
                  xlim = c(4.15, 7.15), seed = 23, max.overlaps = Inf) +
  guides(fill = guide_legend(nrow = 2, byrow = TRUE, override.aes = list(size = c(3.2, 3.2, 3.2, 2.7, 3.2, 3.2, 3.2, 2.0), colour = INK, stroke = .55))) + tv + theme(legend.position = "bottom", legend.box.spacing = unit(1.8, "mm"))

cc <- rs("connect_persist.csv")
cc$cls <- ifelse(cc$side %in% c("经费资助", "设施类合计", "经费或设施"), "经费与专用设施", ifelse(cc$side %in% fl, paste0(cc$side, "载体"), "其他合作方"))
cc$key <- ifelse(grepl("^N\\d\\d ", cc$actor), substr(cc$actor, 1, 3), cc$actor)
CF <- c("经费与专用设施" = ACC, "器材类载体" = "#4A4A4A", "设施类载体" = "#B0B0B0", "通用类载体" = "#FFFFFF", "其他合作方" = "#D8D8D8")
CS <- c("经费与专用设施" = 23, "器材类载体" = 22, "设施类载体" = 22, "通用类载体" = 22, "其他合作方" = 21); stopifnot(all(cc$cls %in% names(CF)))
lp <- data.frame(
  key = c("N01", "N02", "N03", "N04", "N05", "N06", "N07", "N08", "N09", "N10", "政府与公共部门", "行业与教育社团", "科研院所与协同平台", "科普场馆与公共文化机构", "科技与行业企业", "经费资助关系", "设施类合计", "经费或设施", "样本高校共办"),
  txt = c("N01", "N02", "N03", "N04", "N05", "N06", "N07", "N08", "N09", "N10", "政府", "社团", "科研院所", "场馆", "企业", "经费资助", "设施类合计", "经费或设施", "样本高校共办"),
  ox = c(0, -.16, 0, .16, 0, 0, .18, .16, 0, -.16, 0, 0, 0, 0, 0, -.18, 0, 0, 0),
  dx = c(-.20, 0, .20, .20, -.22, .20, .20, .20, .20, -.20, .20, -.20, -.20, .20, .20, -.25, .25, -.25, .65),
  dy = c(0, -6.2, 0, 4.5, 4.6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -8.5),
  hj = c(1, .5, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 1, 0, 0, 1, 0, 1, .5), stringsAsFactors = FALSE)
stopifnot(setequal(lp$key, cc$key)); cc <- merge(cc, lp, by = "key"); cc$px <- cc$unis + cc$ox; cc$top <- cc$cls == "经费与专用设施"
fig3b <- ggplot(cc, aes(px, diff)) + annotate("segment", x = 2.2, xend = 11, y = 0, yend = 0, linewidth = .4, colour = MID) +
  geom_point(aes(fill = cls, shape = cls, size = top), colour = INK, stroke = .55) +
  geom_text(aes(x = px + dx, y = diff + dy, label = txt, fontface = ifelse(top, "bold", "plain"), hjust = hj), colour = INK, size = PT(7.2), family = FAM) +
  scale_size_manual(values = c("TRUE" = 3.8, "FALSE" = 2.7), guide = "none") +
  scale_fill_manual(values = CF, breaks = names(CF), name = NULL) + scale_shape_manual(values = CS, breaks = names(CS), name = NULL) +
  scale_x_continuous(limits = c(2.2, 11), breaks = seq(3, 11, 1), expand = c(.01, 0)) + scale_y_continuous(limits = c(-28, 60), breaks = seq(-20, 60, 20)) +
  labs(x = "涉及该类行动者的样本高校数/所", y = "跨年开展比例之差/个百分点") +
  guides(fill = guide_legend(nrow = 1, byrow = TRUE, override.aes = list(size = 2.8, colour = INK, stroke = .55))) + th + theme(legend.position = "bottom")
fig3 <- fig3a / fig3b + plot_layout(heights = c(1.9, 1)) + plot_annotation(tag_levels = "a")
save_fig(fig3, "fig3_synergy_network.png", 168)

# ------------------------------------------------------------------ 图4 经费资助、专用设施与项目跨年开展（纯黑白灰度）
ag <- rs("anchor_groups.csv"); lbl <- c("两者皆无" = "经费与设施皆无", "仅经费" = "仅有经费资助", "仅设施" = "仅有专用设施", "两者兼有" = "经费与设施兼有")
ag$lab <- factor(lbl[ag$group], rev(lbl[ag$group])); ag$hit <- ag$group != "两者皆无"
fig4a <- ggplot(ag, aes(y = lab, colour = hit)) +
  geom_linerange(aes(xmin = lo, xmax = hi, linewidth = hit)) +
  geom_point(aes(x = pct, shape = hit), size = 2.2, fill = "white", stroke = .75) +
  geom_text(aes(x = 109, label = sprintf("%d/%d", multi, n), fontface = ifelse(hit, "bold", "plain")), hjust = 0, size = PT(7), family = FAM) +
  scale_colour_manual(values = c("TRUE" = ACC, "FALSE" = "#666666"), guide = "none") +
  scale_linewidth_manual(values = c("TRUE" = .85, "FALSE" = .55), guide = "none") +
  scale_shape_manual(values = c("TRUE" = 19, "FALSE" = 21), guide = "none") +
  scale_x_continuous(limits = c(0, 140), breaks = seq(0, 100, 25), expand = c(.01, 0)) + labs(x = "跨年开展的项目占比/%", y = NULL) + th + theme(panel.grid.major.y = element_blank())
ar <- rs("anchor_region.csv")
al <- rbind(data.frame(region = ar$region, k = ifelse(ar$anchor == 1, "有依托跨年", "无依托跨年"), n = ar$multi), data.frame(region = ar$region, k = ifelse(ar$anchor == 1, "有依托单年", "无依托单年"), n = ar$n - ar$multi))
lv <- c("有依托跨年", "有依托单年", "无依托跨年", "无依托单年"); al$k <- factor(al$k, rev(lv)); al$region <- factor(al$region, c("澳门", "香港", "广东"))
fig4b <- ggplot(subset(al, n > 0), aes(n, region, fill = k)) + geom_col(width = .62, colour = INK, linewidth = .3) +
  geom_text(aes(label = n, colour = k), position = position_stack(vjust = .5), size = PT(7), family = FAM, show.legend = FALSE) +
  scale_fill_manual(values = c("有依托跨年" = "#1A1A1A", "有依托单年" = "#7A7A7A", "无依托跨年" = "#C8C8C8", "无依托单年" = "#F7F7F7"), breaks = lv, name = NULL) +
  scale_colour_manual(values = c("有依托跨年" = "white", "有依托单年" = "white", "无依托跨年" = INK, "无依托单年" = INK)) +
  scale_x_continuous(expand = expansion(c(0, .03)), breaks = seq(0, 20, 5)) + labs(x = "项目数", y = NULL) + th + theme(panel.grid.major.y = element_blank(), legend.position = "top", legend.justification = "left", legend.key.spacing.x = unit(.6, "mm"), legend.key.size = unit(2.8, "mm")) + guides(fill = guide_legend(nrow = 2, byrow = TRUE))
se <- rs("anchor_sensitivity.csv"); stopifnot(nrow(se) == 7)
se$lab <- c("仅看经费资助", "仅看专用设施", "经费或设施", "设施仅取N05、N06", "设施仅取N05至N07", "设施另计N08", "校正前编码"); se$lab <- factor(se$lab, rev(se$lab)); se$grp <- c(1, 1, 2, 3, 3, 3, 3)
sl <- rbind(data.frame(lab = se$lab, x = 100 * se$k1 / se$n1, g = "有依托", grp = se$grp), data.frame(lab = se$lab, x = 100 * se$k0 / se$n0, g = "无依托", grp = se$grp))
fig4c <- ggplot(se, aes(y = lab)) +
  geom_segment(aes(x = 100 * k0 / n0, xend = 100 * k1 / n1, yend = lab, linewidth = grp == 2, colour = grp == 2)) +
  geom_point(data = sl, aes(x = x, colour = g, shape = g), size = 2.0, fill = "white", stroke = .75) +
  geom_text(aes(x = 94, label = pf(strat), fontface = ifelse(grp == 2, "bold", "plain")), colour = INK, hjust = 0, size = PT(6.8), family = FAM) +
  facet_grid(grp ~ ., scales = "free_y", space = "free_y") +
  scale_linewidth_manual(values = c("TRUE" = .85, "FALSE" = .5), guide = "none") +
  scale_colour_manual(values = c("TRUE" = ACC, "FALSE" = "#9E9E9E", "有依托" = ACC, "无依托" = "#666666"), breaks = c("有依托", "无依托"), name = NULL) +
  scale_shape_manual(values = c("有依托" = 19, "无依托" = 21), breaks = c("有依托", "无依托"), name = NULL) +
  scale_x_continuous(limits = c(-4, 142), breaks = seq(0, 75, 25), expand = c(0, 0)) + labs(x = "跨年开展的项目占比/%", y = NULL) + th + theme(panel.grid.major.y = element_blank(), legend.position = "top", legend.justification = "left", strip.text.y = element_blank(), panel.spacing = unit(1.4, "mm"))
fig4 <- fig4a + fig4b + fig4c + plot_layout(widths = c(1, .82, 1)) + plot_annotation(tag_levels = "a")
save_fig(fig4, "fig4_double_anchor.png", 58)
cat("B&W full-name figures saved\n")
