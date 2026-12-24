# -*- coding: utf-8 -*-
# 图1至图4的唯一绘制脚本。全部数据读自 data/，图内不含标题，标题与说明写入期刊图题与图注
# 运行顺序：Rscript 03_translation_synergy_analysis.R，再 Rscript 04_generate_figures.R
suppressPackageStartupMessages({
  library(igraph); library(ggplot2); library(ggraph); library(ggrepel); library(patchwork); library(jsonlite); library(ragg)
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

# ------------------------------------------------------------------ 样式
FAM <- "Microsoft YaHei"
W_MM <- 175
ACC <- "#B5382E"; INK <- "#222222"; MID <- "#6B6B6B"; PALE <- "#C9C9C9"
REG <- c("广东" = "#2F6DB3", "香港" = "#D98220", "澳门" = "#2E9C8C")
PT <- function(x) x / .pt
th <- theme_minimal(base_family = FAM, base_size = 7.5) +
  theme(text = element_text(colour = INK), axis.text = element_text(size = 7, colour = INK), axis.title = element_text(size = 7.5),
        panel.grid.minor = element_blank(), panel.grid.major = element_line(linewidth = .25, colour = "#E4E4E4"),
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
FAMN <- c(setNames(rep("工程套件", 3), KIT), setNames(rep("设施场景", 4), SITE), setNames(rep("通用载体", 3), GEN))
unis <- unique(P$university); ext <- unique(H$actor[H$actor_category != "样本高校"])
M <- t(sapply(strsplit(P$nonhuman_codes, ";"), function(x) as.integer(codes %in% x))); dimnames(M) <- list(P$id, codes)
A <- matrix(0L, 46, 59, dimnames = list(P$id, c(unis, ext)))
for (i in 1:46) A[i, unique(c(P$university[i], H$actor[H$id == P$id[i]]))] <- 1L
wm <- function(B, w) { Z <- t(B) %*% (B * w); diag(Z) <- 0; Z }
reg_u <- setNames(P$region[match(unis, P$university)], unis)
reg_e <- setNames(H$region[match(ext, H$actor)], ext)
shared <- names(RES$shared_partners)
fund_act <- unique(H$actor[grepl("经费|资助|资金|基金", H$resource_type)])
US <- c("广东工业大学" = "广工大", "华南理工大学" = "华工", "南方科技大学" = "南科大", "中山大学" = "中山大学", "深圳大学" = "深大", "香港科技大学" = "港科大",
        "香港理工大学" = "港理工", "香港大学" = "港大", "香港中文大学" = "港中文", "澳门科技大学" = "澳科大", "澳门大学" = "澳大")
stopifnot(setequal(names(US), unis))
# 标签定位：在24个方向、两档距离中选择与节点、连线及已放置标签重叠最少的位置，结果确定可重复
place_labels <- function(d, seg, W, H, gap = 2.7, ch = 2.5, h = 2.8) {
  mx <- function(v) .05 * W + (v - min(d$x)) / diff(range(d$x)) * .9 * W; my <- function(v) .05 * H + (v - min(d$y)) / diff(range(d$y)) * .9 * H
  bx <- function(v) (v - .05 * W) / (.9 * W) * diff(range(d$x)) + min(d$x); by <- function(v) (v - .05 * H) / (.9 * H) * diff(range(d$y)) + min(d$y)
  X <- mx(d$x); Y <- my(d$y); tt <- seq(0, 1, length.out = 40)
  sx <- as.vector(outer(tt, seq_len(nrow(seg)), function(t, i) mx(seg$x[i]) * (1 - t) + mx(seg$xend[i]) * t)); sy <- as.vector(outer(tt, seq_len(nrow(seg)), function(t, i) my(seg$y[i]) * (1 - t) + my(seg$yend[i]) * t))
  id <- which(d$lab != ""); id <- id[order(-d$prio[id])]; out <- data.frame(); box <- matrix(0, 0, 4)
  for (i in id) {
    w <- nchar(d$lab[i], "width") / 2 * ch; best <- NULL
    nb <- c(seg$xend[seg$x == d$x[i] & seg$y == d$y[i]], seg$x[seg$xend == d$x[i] & seg$yend == d$y[i]]); nv <- c(seg$yend[seg$x == d$x[i] & seg$y == d$y[i]], seg$y[seg$xend == d$x[i] & seg$yend == d$y[i]])
    vv <- if (length(nb)) c(mean(mx(nb)) - X[i], mean(my(nv)) - Y[i]) else c(0, 0); vv <- vv / max(sqrt(sum(vv^2)), 1e-9)   # 邻居方向，标签优先朝外
    for (xg in c(0, 1.6)) for (a in seq(0, 345, 15) * pi / 180) {
      g <- gap + d$rad[i] + xg; cxm <- X[i] + (g + w / 2 - .6) * cos(a); cym <- Y[i] + (g + h / 2 - .6) * sin(a); b <- c(cxm - w / 2, cxm + w / 2, cym - h / 2, cym + h / 2)
      nd <- sum(X > b[1] - 1.3 & X < b[2] + 1.3 & Y > b[3] - 1.3 & Y < b[4] + 1.3); lb <- if (nrow(box)) sum(box[, 1] < b[2] + .5 & box[, 2] > b[1] - .5 & box[, 3] < b[4] + .3 & box[, 4] > b[3] - .3) else 0
      ed <- sum(sx > b[1] & sx < b[2] & sy > b[3] & sy < b[4]); of <- (b[1] < 0) + (b[2] > W) + (b[3] < 0) + (b[4] > H); sc <- 60 * lb + 25 * nd + ed + 40 * of + 3 * (cos(a) * vv[1] + sin(a) * vv[2]) + 3 * (xg > 0)
      if (is.null(best) || sc < best$sc) best <- list(sc = sc, x = cxm, y = cym, b = b)
    }
    box <- rbind(box, best$b); out <- rbind(out, data.frame(name = d$name[i], lab = d$lab[i], lx = bx(best$x), ly = by(best$y), prio = d$prio[i]))
  }
  out
}

# ------------------------------------------------------------------ 图1 关系转译
Wh <- wm(A, P$w); gh <- graph_from_adjacency_matrix(Wh, "undirected", weighted = TRUE)
W23 <- wm(A["P23", , drop = FALSE], 1); el <- as_edgelist(gh)
E(gh)$p23 <- W23[el] > 0
V(gh)$region <- c(reg_u, reg_e)[V(gh)$name]
V(gh)$kind <- ifelse(V(gh)$name %in% unis, "样本高校", ifelse(V(gh)$name %in% shared, "两校共享机构", "单校专属机构"))
set.seed(11); lay <- create_layout(gh, layout = "stress", bbox = 14)
ld <- data.frame(name = lay$name, x = lay$x, y = lay$y, prio = 1 + (lay$name %in% unis), rad = ifelse(lay$name %in% unis, .35, 0))
ld$lab <- ifelse(ld$name %in% unis, US[ld$name], ifelse(ld$name %in% shared, ld$name, "")); SH <- c("深圳市科学技术协会" = "深圳市科协", "中国银行香港" = "中银香港", "澳门中华教育会" = "中华教育会", "澳门天主教学校联会" = "天主教学校联会"); stopifnot(setequal(names(SH), shared))
ld$lab <- ifelse(ld$name %in% shared, SH[ld$name], ld$lab)
sg <- data.frame(x = ld$x[match(el[, 1], ld$name)], y = ld$y[match(el[, 1], ld$name)], xend = ld$x[match(el[, 2], ld$name)], yend = ld$y[match(el[, 2], ld$name)])
ld$rad[ld$name %in% shared] <- .25
lb <- place_labels(ld, sg, 74, 68)
fig1a <- ggraph(lay) +
  geom_edge_link(aes(filter = !p23, edge_width = weight), colour = "#BDBDBD", alpha = .75) +
  geom_edge_link(aes(filter = p23, edge_width = weight), colour = ACC, alpha = .9) +
  scale_edge_width(range = c(.25, 1.15), guide = "none") +
  geom_node_point(aes(fill = region, shape = kind, size = kind), colour = "white", stroke = .35) +
  geom_node_point(aes(filter = kind == "两校共享机构", shape = kind, size = kind, fill = region), colour = INK, stroke = .7, show.legend = FALSE) +
  scale_shape_manual(values = c("样本高校" = 21, "两校共享机构" = 23, "单校专属机构" = 21), breaks = c("样本高校", "两校共享机构", "单校专属机构"), name = NULL) +
  scale_size_manual(values = c("样本高校" = 5.2, "两校共享机构" = 3, "单校专属机构" = 2), breaks = c("样本高校", "两校共享机构", "单校专属机构"), name = NULL) +
  scale_fill_manual(values = REG, breaks = names(REG), name = NULL) +
  geom_text_repel(data = lb, aes(x = lx, y = ly, label = lab, fontface = ifelse(prio == 2, "bold", "plain"), colour = prio == 2), family = FAM, size = PT(7.2), bg.color = "white", bg.r = .13, force = 0, box.padding = 0, point.size = NA, seed = 1, max.overlaps = Inf) +
  scale_colour_manual(values = c("TRUE" = INK, "FALSE" = "#5A5A5A"), guide = "none") +
  guides(fill = guide_legend(order = 1, override.aes = list(shape = 21, size = 3, colour = "white")),
         shape = guide_legend(order = 2, override.aes = list(fill = "#8C8C8C", colour = c("white", INK, "white"), size = c(3.6, 2.6, 1.9))), size = "none") +
  tv + theme(legend.position = "bottom", legend.box = "vertical", legend.spacing.y = unit(.6, "mm"))

ro <- rs("role_continuity.csv")
ro <- ro[!ro$role %in% c("合作高校", "金融与公益资助机构", "任一校外伙伴"), ]
ro$role <- sub("经费资助关系", "经费资助", ro$role); ro <- ro[order(ro$diff), ]; ro$role <- factor(ro$role, ro$role); ro$hit <- ro$strat < .05
rl <- rbind(data.frame(role = ro$role, x = 100 * ro$p1, g = "有该角色", hit = ro$hit), data.frame(role = ro$role, x = 100 * ro$p0, g = "无该角色", hit = ro$hit))
fig1b <- ggplot(ro, aes(y = role)) +
  geom_segment(aes(x = 100 * p0, xend = 100 * p1, yend = role, colour = hit), linewidth = .7) +
  geom_point(data = rl, aes(x = x, shape = g, colour = hit), size = 1.9, fill = "white", stroke = .7) +
  geom_text(aes(x = 104, label = sprintf("%d项  %s", n1, pf(strat)), colour = hit), hjust = 0, size = PT(7), family = FAM) +
  scale_colour_manual(values = c("TRUE" = ACC, "FALSE" = "#5C5C5C"), guide = "none") +
  scale_shape_manual(values = c("有该角色" = 19, "无该角色" = 21), breaks = c("有该角色", "无该角色"), name = NULL) +
  scale_x_continuous(limits = c(35, 138), breaks = c(40, 60, 80, 100), expand = c(0, 0)) + labs(x = "跨年开展的项目占比/%", y = NULL) + th +
  theme(legend.position = "top", legend.justification = "left", panel.grid.major.y = element_blank())

ks <- rs("project_keystone.csv")[1:8, ]
sh <- c(P23 = "科考船港澳研学", P35 = "大湾区行星科学外展", P36 = "全港校际地质探索赛", P42 = "澳门科技实践基地", P05 = "水下清淤机器人科普", P13 = "机器人探索杯", P15 = "机械花STEAM项目", P39 = "赛马会“智”为未来计划", P18 = "澳门科普卫星")
stopifnot(all(ks$id %in% names(sh)))
ks$lab <- factor(paste(ks$id, sh[ks$id]), rev(paste(ks$id, sh[ks$id]))); ks$hit <- ks$id == "P23"; base <- RES$human$lcc_pct
fig1c <- ggplot(ks, aes(y = lab)) + geom_vline(xintercept = base, linetype = "22", linewidth = .35, colour = MID) +
  geom_segment(aes(x = base, xend = lcc_pct, yend = lab, colour = hit), linewidth = .7) + geom_point(aes(x = lcc_pct, colour = hit), size = 1.9) +
  geom_text(aes(x = lcc_pct - 2, label = sprintf("%.1f", lcc_pct), colour = hit), hjust = 1, size = PT(7), family = FAM) +
  annotate("text", x = base + 1.5, y = 8, label = sprintf("全部项目\n%.1f", base), hjust = 0, vjust = .6, size = PT(7), lineheight = .95, family = FAM, colour = MID) +
  scale_colour_manual(values = c("TRUE" = ACC, "FALSE" = "#5C5C5C"), guide = "none") +
  scale_x_continuous(limits = c(20, 100), breaks = seq(20, 80, 20), expand = c(0, 0)) + labs(x = "移除该项目后的最大连通子图占比/%", y = NULL) + th + theme(panel.grid.major.y = element_blank())
fig1 <- fig1a + (fig1b / fig1c + plot_layout(heights = c(1, 1.05))) + plot_layout(widths = c(1.34, 1)) + plot_annotation(tag_levels = "a")
save_fig(fig1, "fig1_relational_translation.png", 96)

# ------------------------------------------------------------------ 图2 知识转译
cp <- rs("carrier_pairs.csv"); cf <- rs("carrier_profile.csv"); ord <- c(KIT, SITE, GEN)
cp$i <- match(cp$a, ord); cp$j <- match(cp$b, ord); cp$r <- ord[pmax(cp$i, cp$j)]; cp$c <- ord[pmin(cp$i, cp$j)]
fl <- c("工程套件", "设施场景", "通用载体")
cp$fr <- factor(FAMN[cp$r], fl); cp$fc <- factor(FAMN[cp$c], fl); cp$r <- factor(cp$r, rev(ord)); cp$c <- factor(cp$c, ord)
full_lab <- setNames(paste(cf$code, cf$name), cf$code)
fig2a <- ggplot(cp, aes(c, r)) + geom_tile(aes(fill = z), colour = "white", linewidth = .5) +
  geom_text(aes(label = obs, colour = abs(z) > 2.6), size = PT(7), family = FAM) +
  scale_colour_manual(values = c("TRUE" = "white", "FALSE" = INK), guide = "none") +
  scale_fill_gradient2(low = "#2F6DB3", mid = "#F7F7F7", high = "#C2502C", midpoint = 0, limits = c(-4, 4), breaks = c(-4, -2, 0, 2, 4), name = "相对随机期望的偏离倍数") +
  scale_x_discrete(position = "bottom", drop = TRUE) + scale_y_discrete(labels = full_lab, drop = TRUE) +
  facet_grid(fr ~ fc, scales = "free", space = "free") + labs(x = NULL, y = NULL) + th +
  theme(panel.grid.major = element_blank(), panel.spacing = unit(1.1, "mm"), strip.text.x = element_text(size = 7, margin = margin(b = 1)), strip.text.y = element_blank(),
        legend.position = "bottom", legend.key.width = unit(8.5, "mm"), legend.key.height = unit(2, "mm"), legend.title.position = "top", legend.title = element_text(size = 7, hjust = .5))
cb <- rbind(data.frame(code = cf$code, t = "理工科特色高校", n = cf$li), data.frame(code = cf$code, t = "综合性高校", n = cf$zh))
cb$f <- factor(FAMN[cb$code], fl); cb$code <- factor(cb$code, rev(ord)); cb$t <- factor(cb$t, c("综合性高校", "理工科特色高校"))
fig2b <- ggplot(cb, aes(n, code, fill = t)) + geom_col(width = .68, colour = "white", linewidth = .25) +
  geom_text(data = subset(cb, n >= 2), aes(label = n, colour = t), position = position_stack(vjust = .5), size = PT(7), family = FAM, show.legend = FALSE) +
  scale_colour_manual(values = c("理工科特色高校" = "white", "综合性高校" = INK)) +
  scale_fill_manual(values = c("理工科特色高校" = "#4A4A4A", "综合性高校" = "#BFBFBF"), breaks = c("理工科特色高校", "综合性高校"), name = NULL) +
  facet_grid(f ~ ., scales = "free_y", space = "free_y") + scale_x_continuous(expand = expansion(c(0, .04)), breaks = c(0, 10, 20)) + labs(x = "项目数", y = NULL) + th +
  theme(panel.grid.major.y = element_blank(), panel.spacing = unit(1.1, "mm"), strip.text.y = element_blank(), legend.position = "bottom", legend.direction = "vertical", legend.spacing.y = unit(0, "mm"), legend.key.spacing.y = unit(.3, "mm"))
fm <- rs("family_counts.csv"); fm$group <- factor(fm$group, rev(fm$group)); fm$hit <- fm$group == "两组兼用"
fig2c <- ggplot(fm, aes(y = group)) + geom_linerange(aes(xmin = lo, xmax = hi), linewidth = 2.6, colour = "#D9D9D9") +
  geom_point(aes(x = mean, shape = "随机期望与95%区间"), size = 2, colour = MID, fill = "white", stroke = .6) +
  geom_point(aes(x = obs, colour = hit, shape = "实际项目数"), size = 2.4) +
  geom_text(aes(x = obs, label = obs, colour = hit), vjust = -1, size = PT(7.2), family = FAM, fontface = "bold") +
  scale_colour_manual(values = c("TRUE" = ACC, "FALSE" = INK), guide = "none") +
  scale_shape_manual(values = c("实际项目数" = 18, "随机期望与95%区间" = 21), name = NULL) +
  scale_x_continuous(limits = c(0, 24), breaks = seq(0, 20, 5), expand = c(0, 0)) + scale_y_discrete(expand = expansion(add = c(.5, .75))) + labs(x = "项目数", y = NULL) + th +
  theme(panel.grid.major.y = element_blank(), legend.position = "bottom", legend.direction = "vertical", legend.spacing.y = unit(0, "mm"), legend.key.spacing.y = unit(.3, "mm")) +
  guides(shape = guide_legend(override.aes = list(size = c(2.4, 2), colour = c(INK, MID), fill = c(NA, "white"))))
fig2 <- fig2a + fig2b + fig2c + plot_layout(widths = c(2.35, .62, 1.05)) + plot_annotation(tag_levels = "a")
save_fig(fig2, "fig2_knowledge_translation.png", 78)

# ------------------------------------------------------------------ 图3 人—物协同网络与连通、持续的分工
B <- cbind(A, M); Wf <- wm(B, P$w); nm <- colnames(B)
CARC <- c("工程套件" = "#8E7CC3", "设施场景" = "#E08B7F", "通用载体" = "#5E6B73")
uo <- c("华南理工大学", "南方科技大学", "深圳大学", "广东工业大学", "中山大学", "香港科技大学", "香港理工大学", "香港大学", "香港中文大学", "澳门大学", "澳门科技大学")
stopifnot(setequal(uo, unis))
eu <- lapply(split(H$university[H$actor_category != "样本高校"], H$actor[H$actor_category != "样本高校"]), unique)
slot <- data.frame(); pos <- 0                              # 外环：各校专属机构居于该校方位，共享机构居于两校之间
for (k in seq_along(uo)) {
  u <- uo[k]; own_e <- names(eu)[sapply(eu, function(z) length(z) == 1 && z == u)]
  own_e <- own_e[order(own_e %in% fund_act, own_e)]; m <- max(length(own_e), 1)
  slot <- rbind(slot, data.frame(name = if (length(own_e)) own_e else NA, uni = u, p = pos + seq_len(m))); pos <- pos + m
  nx <- uo[k %% length(uo) + 1]; sh_e <- names(eu)[sapply(eu, function(z) setequal(z, c(u, nx)))]
  if (length(sh_e)) { slot <- rbind(slot, data.frame(name = sh_e, uni = NA, p = pos + seq_along(sh_e))); pos <- pos + length(sh_e) }
  pos <- pos + ifelse(reg_u[u] == reg_u[nx], .7, 2)
}
ang <- function(p) pi / 2 + .35 - 2 * pi * p / pos
xy <- rbind(data.frame(name = slot$name[!is.na(slot$name)], t = ang(slot$p[!is.na(slot$name)]), r = 3.1),
            data.frame(name = uo, t = ang(tapply(slot$p, factor(slot$uni, uo), mean)), r = 2.12),
            data.frame(name = c(KIT, "N02", SITE, "N08", "N10"), t = pi / 2 + .5 - 2 * pi * (0:9) / 10, r = 1.02))
xy$x <- xy$r * cos(xy$t); xy$y <- xy$r * sin(xy$t); stopifnot(nrow(xy) == 69, setequal(xy$name, nm))
xy$kind <- ifelse(xy$name %in% unis, paste0(reg_u[xy$name], "高校"), ifelse(xy$name %in% codes, FAMN[xy$name], ifelse(xy$name %in% fund_act, "资助机构", "其他校外机构")))
eg <- which(Wf > 0 & upper.tri(Wf), arr.ind = TRUE); eg <- data.frame(a = nm[eg[, 1]], b = nm[eg[, 2]], w = Wf[eg]); stopifnot(nrow(eg) == 365)
ia <- match(eg$a, xy$name); ib <- match(eg$b, xy$name); eg <- cbind(eg, x = xy$x[ia], y = xy$y[ia], xe = xy$x[ib], ye = xy$y[ib])
ty <- function(n) ifelse(n %in% unis, "u", ifelse(n %in% codes, "c", "e")); eg$t <- paste0(ty(eg$a), ty(eg$b)); eg$fam <- FAMN[eg$b]
fs <- c("教育部港澳台事务办公室" = "教育部", "澳门科学技术发展基金" = "澳门科技基金", "中国银行澳门分行" = "中银澳门", "香港上海汇丰银行基金" = "汇丰基金", "埃克森美孚香港有限公司" = "埃克森美孚", "中国银行香港" = "中银香港",
        "香港创新科技署" = "创新科技署", "太古集团慈善信托基金" = "太古基金", "香港赛马会慈善信托基金" = "赛马会基金", "环境及自然保育基金" = "环保基金", "TUYF慈善信托基金" = "TUYF基金")
stopifnot(setequal(names(fs), fund_act))
fx <- xy[xy$name %in% fund_act, ]; fx$lab <- fs[fx$name]; ux <- xy[xy$name %in% unis, ]; cx <- xy[xy$name %in% codes, ]
KL <- c("广东高校", "香港高校", "澳门高校", "资助机构", "工程套件", "设施场景", "通用载体", "其他校外机构")
KF <- setNames(c(REG, ACC, CARC, "#BDBDBD"), KL); KS <- setNames(c(21, 21, 21, 23, 22, 22, 22, 21), KL); KZ <- setNames(c(4.2, 4.2, 4.2, 2.6, 7.6, 7.6, 7.6, 1.7), KL)
xy$kind <- factor(xy$kind, KL); stopifnot(!anyNA(xy$kind))
fig3a <- ggplot() + coord_equal(xlim = c(-4.45, 4.45), ylim = c(-3.42, 3.42), clip = "off") +
  geom_segment(data = eg[eg$t == "ec", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#ECECEC", linewidth = .2) +
  geom_segment(data = eg[eg$t == "cc", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#E0E0E0", linewidth = .3) +
  geom_segment(data = eg[eg$t == "ee", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#CFCFCF", linewidth = .25) +
  geom_segment(data = eg[eg$t == "uc", ], aes(x = x, y = y, xend = xe, yend = ye, linewidth = w, colour = fam), alpha = .55) +
  geom_segment(data = eg[eg$t == "ue", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#8C8C8C", linewidth = .35) +
  geom_segment(data = eg[eg$t == "uu", ], aes(x = x, y = y, xend = xe, yend = ye), colour = INK, linewidth = .65) +
  scale_linewidth(range = c(.25, 1.5), guide = "none") + scale_colour_manual(values = CARC, guide = "none") +
  geom_point(data = xy, aes(x, y, fill = kind, shape = kind, size = kind), colour = "white", stroke = .35) +
  scale_fill_manual(values = KF, breaks = KL, name = NULL) + scale_shape_manual(values = KS, breaks = KL, name = NULL) + scale_size_manual(values = KZ, breaks = KL, name = NULL) +
  geom_text(data = cx, aes(x, y, label = name), colour = "white", family = FAM, size = PT(7), fontface = "bold") +
  geom_text_repel(data = ux, aes(x = ifelse(abs(cos(t)) > .85, 2.12, 2.58) * cos(t), y = ifelse(abs(cos(t)) > .85, 2.12 * sin(t) + .34, 2.55 * sin(t)), label = US[name]), family = FAM, size = PT(7.2), fontface = "bold", colour = INK, bg.color = "white", bg.r = .16, force = 0, box.padding = 0, point.size = NA, seed = 1, max.overlaps = Inf) +
  geom_text(data = fx, aes(x = 3.3 * cos(t), y = 3.3 * sin(t), label = lab, hjust = ifelse(cos(t) > .25, 0, ifelse(cos(t) < -.25, 1, .5)), vjust = ifelse(abs(cos(t)) <= .25, ifelse(sin(t) > 0, 0, 1), .5)), family = FAM, size = PT(7), colour = ACC) +
  guides(fill = guide_legend(nrow = 2, byrow = TRUE, override.aes = list(size = c(3, 3, 3, 2.6, 3, 3, 3, 2)))) + tv + theme(legend.position = "bottom", legend.box.spacing = unit(2.2, "mm"))
cc <- rs("connect_persist.csv")
cc$cls <- ifelse(cc$side %in% c("经费锚", "设施锚", "任一锚"), "经费与设施", ifelse(cc$actor == "N04 人工智能与数字交互媒介" | cc$side == "工程套件", "工程套件", ifelse(cc$side == "设施场景", "单类设施场景", ifelse(cc$side == "通用载体", "通用载体", "人类行动者"))))
cc$txt <- sub("^(N\\d\\d) .*", "\\1", cc$actor); cc$txt <- sub("经费资助关系", "经费资助", cc$txt); cc$txt <- sub("与公共部门|与教育社团|与协同平台|与公共文化机构|与行业企业", "", cc$txt)
cc$txt[cc$actor == "行业与教育社团"] <- "行业社团"; cc$txt[cc$actor == "科技与行业企业"] <- "企业"
CF <- c("经费与设施" = ACC, "单类设施场景" = "#E08B7F", "通用载体" = "#5E6B73", "工程套件" = "#8E7CC3", "人类行动者" = "#B0B0B0")
CS <- c("经费与设施" = 23, "单类设施场景" = 22, "通用载体" = 22, "工程套件" = 22, "人类行动者" = 21)
dx <- c(N02 = -2.7, N04 = 2.7, N08 = 2.7, N10 = -2.7)[sub(" .*", "", cc$actor)]; cc$px <- cc$pairs_pct + ifelse(is.na(dx), 0, dx)      # 四类载体横坐标相同，左右错开以便辨认
hc <- cc[cc$side == "校外机构", ]; hc <- hc[order(-hc$diff), ]; hc$ly <- hc$diff          # 校外机构标签排在左侧，以引线对应
for (k in 2:nrow(hc)) hc$ly[k] <- min(hc$ly[k], hc$ly[k - 1] - 6); hc$ly <- hc$ly + mean(hc$diff - hc$ly)
co <- cc[cc$side != "校外机构", ]
lc <- place_labels(data.frame(name = co$actor, x = co$px, y = co$diff, lab = co$txt, prio = 1 + (co$cls == "经费与设施"), rad = ifelse(co$cls == "经费与设施", .8, .35)),
                   data.frame(x = 0, y = 0, xend = 70, yend = 0), 41, 57.8, gap = 2.2)
lc[lc$name == "样本高校共办", c("lx", "ly")] <- c(5, -19.4); n10 <- grepl("^N10", co$actor); stopifnot(sum(n10) == 1)
lc[grepl("^N10", lc$name), c("lx", "ly")] <- c(co$px[n10] - 7, co$diff[n10])
fig3b <- ggplot(cc, aes(px, diff)) + annotate("segment", x = -4, xend = 74, y = 0, yend = 0, linewidth = .4, colour = MID) +
  geom_point(aes(fill = cls, shape = cls, size = cls == "经费与设施"), colour = "white", stroke = .3) +
  geom_segment(data = hc, aes(x = -4.6, xend = pairs_pct - .6, y = ly, yend = diff), linewidth = .25, colour = "#9A9A9A") +
  geom_text(data = hc, aes(x = -5.4, y = ly, label = txt), hjust = 1, size = PT(7), family = FAM, colour = INK) +
  geom_text(data = lc, aes(x = lx, y = ly, label = lab, colour = prio == 2, fontface = ifelse(prio == 2, "bold", "plain")), size = PT(7), family = FAM) +
  scale_size_manual(values = c("TRUE" = 3.6, "FALSE" = 2.6), guide = "none") + scale_colour_manual(values = c("TRUE" = ACC, "FALSE" = INK), guide = "none") +
  scale_fill_manual(values = CF, breaks = names(CF), name = NULL) + scale_shape_manual(values = CS, breaks = names(CS), name = NULL) +
  scale_x_continuous(limits = c(-26, 74), breaks = seq(0, 60, 20), expand = c(.01, 0)) + scale_y_continuous(limits = c(-30, 62), breaks = seq(-20, 60, 20)) +
  labs(x = "所联结的校际配对占55对的比例/%", y = "跨年开展比例之差/个百分点") + guides(fill = guide_legend(nrow = 2, byrow = TRUE, override.aes = list(size = 2.6))) + th + theme(legend.position = "bottom")
fig3 <- fig3a + fig3b + plot_layout(widths = c(1.62, 1)) + plot_annotation(tag_levels = "a")
save_fig(fig3, "fig3_synergy_network.png", 95)

# ------------------------------------------------------------------ 图4 经费资助与专用设施的相互替代作用
ag <- rs("anchor_groups.csv"); lbl <- c("无锚" = "经费与设施皆无", "仅经费" = "仅有经费资助", "仅设施" = "仅有设施场景", "双锚" = "经费与设施兼有")
ag$lab <- factor(lbl[ag$group], rev(lbl[ag$group])); ag$hit <- ag$group != "无锚"
fig4a <- ggplot(ag, aes(y = lab, colour = hit)) + geom_linerange(aes(xmin = lo, xmax = hi), linewidth = .7) + geom_point(aes(x = pct), size = 2.2) +
  geom_text(aes(x = 109, label = sprintf("%d/%d", multi, n)), hjust = 0, size = PT(7), family = FAM) + scale_colour_manual(values = c("TRUE" = ACC, "FALSE" = "#5C5C5C"), guide = "none") +
  scale_x_continuous(limits = c(0, 140), breaks = seq(0, 100, 25), expand = c(.01, 0)) + labs(x = "跨年开展的项目占比/%", y = NULL) + th + theme(panel.grid.major.y = element_blank())
ar <- rs("anchor_region.csv")
al <- rbind(data.frame(region = ar$region, k = ifelse(ar$anchor == 1, "有依托跨年", "无依托跨年"), n = ar$multi), data.frame(region = ar$region, k = ifelse(ar$anchor == 1, "有依托单年", "无依托单年"), n = ar$n - ar$multi))
lv <- c("有依托跨年", "有依托单年", "无依托跨年", "无依托单年"); al$k <- factor(al$k, rev(lv)); al$region <- factor(al$region, c("澳门", "香港", "广东"))
fig4b <- ggplot(subset(al, n > 0), aes(n, region, fill = k)) + geom_col(width = .62, colour = "white", linewidth = .3) +
  geom_text(aes(label = n, colour = k), position = position_stack(vjust = .5), size = PT(7), family = FAM, show.legend = FALSE) +
  scale_fill_manual(values = c("有依托跨年" = ACC, "有依托单年" = "#EBB5AE", "无依托跨年" = "#5C5C5C", "无依托单年" = "#D5D5D5"), breaks = lv, name = NULL) +
  scale_colour_manual(values = c("有依托跨年" = "white", "有依托单年" = INK, "无依托跨年" = "white", "无依托单年" = INK)) +
  scale_x_continuous(expand = expansion(c(0, .03)), breaks = seq(0, 20, 5)) + labs(x = "项目数", y = NULL) + th + theme(panel.grid.major.y = element_blank(), legend.position = "top", legend.justification = "left") + guides(fill = guide_legend(nrow = 2, byrow = TRUE))
se <- rs("anchor_sensitivity.csv"); stopifnot(nrow(se) == 7)
se$lab <- c("仅看经费资助", "仅看设施场景", "经费或设施", "设施仅取N05、N06", "设施仅取N05至N07", "设施另计N08", "校正前编码"); se$lab <- factor(se$lab, rev(se$lab)); se$grp <- c(1, 1, 2, 3, 3, 3, 3)
sl <- rbind(data.frame(lab = se$lab, x = 100 * se$k1 / se$n1, g = "有依托", grp = se$grp), data.frame(lab = se$lab, x = 100 * se$k0 / se$n0, g = "无依托", grp = se$grp))
fig4c <- ggplot(se, aes(y = lab)) + geom_segment(aes(x = 100 * k0 / n0, xend = 100 * k1 / n1, yend = lab), linewidth = .5, colour = PALE) +
  geom_point(data = sl, aes(x = x, colour = g, shape = g), size = 2, fill = "white", stroke = .7) + geom_text(aes(x = 94, label = pf(strat), fontface = ifelse(grp == 2, "bold", "plain")), hjust = 0, size = PT(7), family = FAM) +
  facet_grid(grp ~ ., scales = "free_y", space = "free_y") +
  scale_colour_manual(values = c("有依托" = ACC, "无依托" = "#5C5C5C"), breaks = c("有依托", "无依托"), name = NULL) + scale_shape_manual(values = c("有依托" = 19, "无依托" = 21), breaks = c("有依托", "无依托"), name = NULL) +
  scale_x_continuous(limits = c(-4, 142), breaks = seq(0, 75, 25), expand = c(0, 0)) + labs(x = "跨年开展的项目占比/%", y = NULL) + th + theme(panel.grid.major.y = element_blank(), legend.position = "top", legend.justification = "left", strip.text.y = element_blank(), panel.spacing = unit(1.4, "mm"))
fig4 <- fig4a + fig4b + fig4c + plot_layout(widths = c(1, .82, 1)) + plot_annotation(tag_levels = "a")
save_fig(fig4, "fig4_double_anchor.png", 58)
cat("figures saved\n")
