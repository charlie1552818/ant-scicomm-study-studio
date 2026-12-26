suppressPackageStartupMessages({
  library(igraph); library(ggplot2); library(ggraph); library(patchwork); library(jsonlite); library(ragg); library(scales)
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

FAM <- "SimSun"
FAM_B <- "FZXiaoBiaoSong-B05S"
W_MM <- 175
ACC <- "#000000"; INK <- "#111111"; DARK <- "#444444"; MID <- "#777777"; PALE <- "#CCCCCC"
REG <- c("广东" = "#1A1A1A", "香港" = "#9E9E9E", "澳门" = "#FFFFFF")
PT <- function(x) x / .pt

th_pub <- theme_bw(base_family = FAM, base_size = 8.5) +
  theme(
    text = element_text(colour = INK, family = FAM),
    panel.border = element_rect(colour = ACC, fill = NA, linewidth = 0.65),
    panel.background = element_rect(fill = "white", colour = NA),
    panel.grid.major = element_blank(),
    panel.grid.minor = element_blank(),
    axis.ticks = element_line(colour = ACC, linewidth = 0.45),
    axis.ticks.length = unit(-1.5, "mm"),
    axis.text.x = element_text(size = 8.0, colour = INK, margin = margin(t = 4.5)),
    axis.text.y = element_text(size = 8.0, colour = INK, margin = margin(r = 4.5)),
    axis.title.x = element_text(size = 8.5, colour = INK, margin = margin(t = 5)),
    axis.title.y = element_text(size = 8.5, colour = INK, margin = margin(r = 5)),
    legend.text = element_text(size = 7.8, colour = INK),
    legend.title = element_blank(),
    legend.key = element_rect(fill = "white", colour = NA),
    legend.key.size = unit(3.8, "mm"),
    legend.background = element_rect(fill = "white", colour = NA),
    legend.margin = margin(2, 4, 2, 4),
    legend.box.spacing = unit(2, "mm"),
    plot.tag = element_text(size = 10, face = "bold", family = "Times New Roman"),
    plot.margin = margin(2, 3, 2, 2, "mm")
  )

tv <- theme_void(base_family = FAM, base_size = 8.0) +
  theme(
    legend.text = element_text(size = 7.8, colour = INK),
    legend.title = element_blank(),
    legend.key.size = unit(3.6, "mm"),
    legend.margin = margin(1, 2, 1, 2),
    legend.box.spacing = unit(1.5, "mm"),
    plot.tag = element_text(size = 10, face = "bold", family = "Times New Roman"),
    plot.margin = margin(1, 1, 1, 1, "mm")
  )

save_fig <- function(p, f, h) {
  agg_png(file.path(out_dirs[1], f), width = W_MM, height = h, units = "mm", res = 600, background = "white")
  print(p); dev.off()
  invisible(file.copy(file.path(out_dirs[1], f), file.path(out_dirs[-1], f), overwrite = TRUE))
}

pt_seg_dist <- function(px, py, x1, y1, x2, y2) {
  dx <- x2 - x1; dy <- y2 - y1; len2 <- dx * dx + dy * dy
  if (len2 < 1e-12) return(sqrt((px - x1)^2 + (py - y1)^2))
  t <- pmax(0, pmin(1, ((px - x1) * dx + (py - y1) * dy) / len2))
  sqrt((px - (x1 + t * dx))^2 + (py - (y1 + t * dy))^2)
}

codes <- sprintf("N%02d", 1:10)
KIT <- c("N01", "N03", "N04"); SITE <- c("N05", "N06", "N07", "N09"); GEN <- c("N02", "N08", "N10")
fl <- c("器材类", "设施类", "通用类")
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

Wh <- wm(A, P$w); gh <- graph_from_adjacency_matrix(Wh, "undirected", weighted = TRUE)
W23 <- wm(A["P23", , drop = FALSE], 1); el <- as_edgelist(gh)
E(gh)$p23 <- W23[el] > 0
V(gh)$region <- c(reg_u, reg_e)[V(gh)$name]
V(gh)$kind <- ifelse(V(gh)$name %in% unis, "样本高校", ifelse(V(gh)$name %in% shared, "参加两校牵头项目", "其他校外机构"))
set.seed(11); lay <- create_layout(gh, layout = "stress", bbox = 14)
m_edu <- which(lay$name == "澳门中华教育会"); m_cat <- which(lay$name == "澳门天主教学校联会")
if (length(m_edu) == 1 && length(m_cat) == 1) {
  lay$x[m_edu] <- lay$x[m_edu] + 0.35; lay$y[m_edu] <- lay$y[m_edu] - 0.18
  lay$x[m_cat] <- lay$x[m_cat] - 0.35; lay$y[m_cat] <- lay$y[m_cat] + 0.18
}
lay$lab <- ifelse(lay$name %in% unis, lay$name, ifelse(lay$name %in% shared, lay$name, ""))
lay$is_uni <- lay$name %in% unis

f1_pos <- data.frame(
  name = c("香港理工大学", "中国银行香港", "香港科技大学", "广东工业大学", "澳门大学",
           "澳门天主教学校联会", "澳门科技大学", "华南理工大学", "深圳大学", "深圳市科学技术协会",
           "南方科技大学", "澳门中华教育会", "中山大学", "香港大学", "香港中文大学"),
  lx = c(2.45, 3.05, 3.82, 0.35, 1.08, 1.38, 1.15, 0.88, 2.85, 3.72, 5.55, 3.62, 3.82, 5.12, 5.45),
  ly = c(9.42, 8.52, 7.58, 7.62, 5.42, 3.92, 2.70, 1.52, -0.25, 2.12, 2.02, 2.82, 3.68, 4.18, 8.68),
  hj = c(0.0,  0.0,  0.0,  0.5,  1.0,  1.0,  1.0,  0.5,  0.5,  0.5,  0.0,  0.0,  0.5,  0.0,  0.5),
  stringsAsFactors = FALSE
)
f1_lbl <- merge(subset(lay, lab != ""), f1_pos, by = "name")
stopifnot(nrow(f1_lbl) == 15)
f1_lbl$cw <- ifelse(f1_lbl$is_uni, 0.24, 0.22)
f1_lbl$ch <- 0.34
f1_lbl$w <- nchar(f1_lbl$lab, "width") / 2 * f1_lbl$cw
f1_lbl$x1 <- f1_lbl$lx - f1_lbl$hj * f1_lbl$w
f1_lbl$x2 <- f1_lbl$lx + (1 - f1_lbl$hj) * f1_lbl$w
f1_lbl$y1 <- f1_lbl$ly - f1_lbl$ch / 2
f1_lbl$y2 <- f1_lbl$ly + f1_lbl$ch / 2
f1_coll <- 0L
for (i in seq_len(nrow(f1_lbl) - 1)) for (j in (i + 1):nrow(f1_lbl)) {
  if (f1_lbl$x1[i] < f1_lbl$x2[j] + 0.08 && f1_lbl$x2[i] + 0.08 > f1_lbl$x1[j] &&
      f1_lbl$y1[i] < f1_lbl$y2[j] + 0.06 && f1_lbl$y2[i] + 0.06 > f1_lbl$y1[j]) {
    cat(sprintf("FIG1 TEXT OVERLAP: %s vs %s\n", f1_lbl$lab[i], f1_lbl$lab[j]))
    f1_coll <- f1_coll + 1L
  }
}
for (k in seq_len(nrow(f1_lbl))) {
  others <- lay[lay$name != f1_lbl$name[k], ]
  hit <- others$x > f1_lbl$x1[k] - 0.16 & others$x < f1_lbl$x2[k] + 0.16 &
         others$y > f1_lbl$y1[k] - 0.16 & others$y < f1_lbl$y2[k] + 0.16
  if (any(hit)) {
    cat(sprintf("FIG1 NODE HIT: %s hits %s\n", f1_lbl$lab[k], paste(others$name[hit], collapse = ", ")))
    f1_coll <- f1_coll + 1L
  }
  dd <- pt_seg_dist(others$x, others$y, f1_lbl$x[k], f1_lbl$y[k], f1_lbl$lx[k], f1_lbl$ly[k])
  if (min(dd) < 0.18) {
    cat(sprintf("FIG1 LEADER NEAR: %s near %s (d=%.3f)\n", f1_lbl$name[k], others$name[which.min(dd)], min(dd)))
  }
}
cat(sprintf("FIG1 collision check done: %d collisions | x=[%.2f, %.2f] y=[%.2f, %.2f]\n",
            f1_coll, min(c(lay$x, f1_lbl$x1)), max(c(lay$x, f1_lbl$x2)),
            min(c(lay$y, f1_lbl$y1)), max(c(lay$y, f1_lbl$y2))))
stopifnot(f1_coll == 0L)
fig1 <- ggraph(lay) +
  geom_edge_link(aes(filter = !p23, edge_width = weight), colour = "#C8C8C8", alpha = .85) +
  geom_edge_link(aes(filter = p23, edge_width = weight), colour = ACC, alpha = .95) +
  scale_edge_width(range = c(.32, 1.65), guide = "none") +
  geom_segment(data = f1_lbl, aes(x = x, y = y, xend = lx, yend = ly), colour = "#555555", linewidth = .30) +
  geom_node_point(aes(fill = region, shape = kind, size = kind), colour = INK, stroke = .65) +
  geom_node_point(aes(filter = kind == "参加两校牵头项目", shape = kind, size = kind, fill = region), colour = ACC, stroke = 1.05, show.legend = FALSE) +
  scale_shape_manual(values = c("样本高校" = 21, "参加两校牵头项目" = 23, "其他校外机构" = 21), breaks = c("样本高校", "参加两校牵头项目", "其他校外机构"), name = NULL) +
  scale_size_manual(values = c("样本高校" = 5.6, "参加两校牵头项目" = 3.7, "其他校外机构" = 2.3), breaks = c("样本高校", "参加两校牵头项目", "其他校外机构"), name = NULL) +
  scale_fill_manual(values = REG, breaks = names(REG), name = NULL) +
  geom_label(data = subset(f1_lbl, is_uni), aes(x = lx, y = ly, label = lab, hjust = hj),
             family = FAM_B, size = PT(7.8), colour = ACC, fill = "white", linewidth = 0, label.padding = unit(0.6, "pt")) +
  geom_label(data = subset(f1_lbl, !is_uni), aes(x = lx, y = ly, label = lab, hjust = hj),
             family = FAM, size = PT(7.2), colour = "#333333", fill = "white", linewidth = 0, label.padding = unit(0.6, "pt")) +
  coord_cartesian(xlim = c(-0.92, 7.68), ylim = c(-0.28, 10.05), clip = "off") +
  guides(fill = guide_legend(order = 1, override.aes = list(shape = 21, size = 3.4, colour = INK, stroke = .65)),
         shape = guide_legend(order = 2, override.aes = list(fill = "#9E9E9E", colour = c(INK, ACC, INK), stroke = c(.6, 1.0, .5), size = c(3.8, 3.0, 2.1))), size = "none") +
  tv + theme(legend.position = "bottom", legend.box = "horizontal", legend.spacing.x = unit(4, "mm"))
save_fig(fig1, "fig1_relational_translation.png", 118)

B <- cbind(A, M); Wf <- wm(B, P$w); nm <- colnames(B)
CARC <- c("器材类" = "#262626", "设施类" = "#A6A6A6", "通用类" = "#FFFFFF")
CAR_LTY <- c("器材类" = "dashed", "设施类" = "solid", "通用类" = "dotted")
CAR_ECOL <- c("器材类" = "#444444", "设施类" = "#666666", "通用类" = "#B5B5B5")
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
p_u_mean <- tapply(slot$p, factor(slot$uni, uo), mean)
ang0 <- function(p) pi / 2 + .35 - 2 * pi * p / pos
a_um <- ang0(p_u_mean["澳门大学"]) %% (2 * pi)
a_sysu <- ang0(p_u_mean["中山大学"]) %% (2 * pi)
rot_eye <- pi / 2 - ((a_um + (a_sysu + pi)) / 2)
ang <- function(p) ((ang0(p) + rot_eye + pi) %% (2 * pi)) - pi

RX_OUT <- 7.25; RY_OUT <- 4.45
RX_MID <- 2.25; RY_MID <- 3.05
RX_IN <- 1.04; RY_IN <- 1.42
xy <- rbind(
  data.frame(name = slot$name[!is.na(slot$name)], t = ang(slot$p[!is.na(slot$name)]), rx = RX_OUT, ry = RY_OUT),
  data.frame(name = uo, t = ang(p_u_mean), rx = RX_MID, ry = RY_MID),
  data.frame(name = c(KIT, "N02", SITE, "N08", "N10"), t = pi / 2 + .5 - 2 * pi * (0:9) / 10, rx = RX_IN, ry = RY_IN)
)
xy$x <- xy$rx * cos(xy$t); xy$y <- xy$ry * sin(xy$t); stopifnot(nrow(xy) == 69, setequal(xy$name, nm))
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
KF <- setNames(c(REG, ACC, CARC, "#D4D4D4"), KL); KS <- setNames(c(21, 21, 21, 23, 22, 22, 22, 21), KL); KZ <- setNames(c(4.8, 4.8, 4.8, 3.2, 5.7, 5.7, 5.7, 1.9), KL)
xy$kind <- factor(xy$kind, KL); stopifnot(!anyNA(xy$kind))

u_pos <- data.frame(
  name = c("华南理工大学", "南方科技大学", "深圳大学", "广东工业大学", "中山大学",
           "香港科技大学", "香港理工大学", "香港大学", "香港中文大学", "澳门大学", "澳门科技大学"),
  lx = c(-2.90, -3.05, -2.90, -2.55, -1.15,  1.48,  2.30,  2.95,  2.02, -0.27, -2.55),
  ly = c(-1.35, -0.11,  1.42,  2.55,  3.52,  2.48,  1.84,  0.08, -1.80, -3.65, -2.35),
  hj = c( 1.0,   1.0,   1.0,   1.0,   1.0,   0.0,   0.0,   0.0,   0.0,   0.5,   1.0),
  stringsAsFactors = FALSE
)
u_lbl <- merge(ux, u_pos, by = "name"); u_lbl$lab <- u_lbl$name
stopifnot(nrow(u_lbl) == 11)

f_pos <- data.frame(
  name = c("教育部港澳台事务办公室", "埃克森美孚香港有限公司", "香港上海汇丰银行基金", "中国银行香港",
           "香港创新科技署", "太古集团慈善信托基金", "TUYF慈善信托基金", "环境及自然保育基金",
           "香港赛马会慈善信托基金", "中国银行澳门分行", "澳门科学技术发展基金"),
  lx = c( 0.42,  3.10,  3.82,  5.48,  6.38,  6.40,  4.85,  3.82,  3.10, -1.65, -2.22),
  ly = c( 3.88,  3.42,  2.90,  2.36,  1.25, -0.95, -2.36, -2.92, -3.45, -2.86, -3.38),
  hj = c( 0.0,   1.0,   1.0,   1.0,   1.0,   1.0,   1.0,   1.0,   1.0,   1.0,   1.0),
  stringsAsFactors = FALSE
)
f_lbl <- merge(fx, f_pos, by = "name")
stopifnot(nrow(f_lbl) == 11)

all_lbl <- rbind(
  data.frame(name = u_lbl$name, lab = u_lbl$lab, lx = u_lbl$lx, ly = u_lbl$ly, hj = u_lbl$hj, cw = 0.33, ch = 0.36, stringsAsFactors = FALSE),
  data.frame(name = f_lbl$name, lab = f_lbl$lab, lx = f_lbl$lx, ly = f_lbl$ly, hj = f_lbl$hj, cw = 0.31, ch = 0.33, stringsAsFactors = FALSE)
)
all_lbl$w <- nchar(all_lbl$lab, "width") / 2 * all_lbl$cw
all_lbl$x1 <- all_lbl$lx - all_lbl$hj * all_lbl$w
all_lbl$x2 <- all_lbl$lx + (1 - all_lbl$hj) * all_lbl$w
all_lbl$y1 <- all_lbl$ly - all_lbl$ch / 2
all_lbl$y2 <- all_lbl$ly + all_lbl$ch / 2
n_coll <- 0L
for (i in seq_len(nrow(all_lbl) - 1)) for (j in (i + 1):nrow(all_lbl)) {
  if (all_lbl$x1[i] < all_lbl$x2[j] + 0.08 && all_lbl$x2[i] + 0.08 > all_lbl$x1[j] &&
      all_lbl$y1[i] < all_lbl$y2[j] + 0.06 && all_lbl$y2[i] + 0.06 > all_lbl$y1[j]) {
    cat(sprintf("FIG3A TEXT OVERLAP: %s vs %s\n", all_lbl$lab[i], all_lbl$lab[j]))
    n_coll <- n_coll + 1L
  }
}
for (i in seq_len(nrow(all_lbl))) {
  ecorn <- sqrt((c(all_lbl$x1[i], all_lbl$x2[i], all_lbl$x1[i], all_lbl$x2[i]) / RX_OUT)^2 +
                (c(all_lbl$y1[i], all_lbl$y1[i], all_lbl$y2[i], all_lbl$y2[i]) / RY_OUT)^2)
  if (max(ecorn) > 0.985) {
    cat(sprintf("FIG3A NEAR/OUTSIDE ELLIPSE: %s max_e=%.3f\n", all_lbl$lab[i], max(ecorn)))
  }
  pts <- xy[xy$name != all_lbl$name[i], ]
  hit <- pts$x > all_lbl$x1[i] - 0.18 & pts$x < all_lbl$x2[i] + 0.18 & pts$y > all_lbl$y1[i] - 0.18 & pts$y < all_lbl$y2[i] + 0.18
  if (any(hit)) {
    cat(sprintf("FIG3A NODE HIT: %s hits %s\n", all_lbl$lab[i], paste(pts$name[hit], collapse = ", ")))
    n_coll <- n_coll + 1L
  }
}
cat(sprintf("FIG3A collision check done: %d collisions\n", n_coll))
stopifnot(n_coll == 0L)

uu_df <- eg[eg$t == "uu", ]
uu_arc <- do.call(rbind, lapply(seq_len(nrow(uu_df)), function(k) {
  t1 <- xy$t[match(uu_df$a[k], xy$name)]
  t2 <- xy$t[match(uu_df$b[k], xy$name)]
  dt <- ((t2 - t1 + pi) %% (2 * pi)) - pi
  s <- seq(0, 1, length.out = 56)
  th <- t1 + dt * s
  bow <- min(0.14, 0.05 * abs(dt))
  sc <- 1 - bow * sin(pi * s)
  data.frame(eid = k, x = sc * RX_MID * cos(th), y = sc * RY_MID * sin(th))
}))
uu_cx_min <- min(sapply(seq_len(nrow(cx)), function(k) min(sqrt((uu_arc$x - cx$x[k])^2 + (uu_arc$y - cx$y[k])^2))))
cat(sprintf("FIG3A uu_arc min distance to N01-N10 squares: %.3f\n", uu_cx_min))
stopifnot(uu_cx_min >= 0.45)

fig3a <- ggplot() + coord_equal(xlim = c(-7.50, 7.50), ylim = c(-4.72, 4.72), clip = "off") +
  geom_segment(data = eg[eg$t == "ec", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#EFEFEF", linewidth = .18) +
  geom_segment(data = eg[eg$t == "cc", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#E5E5E5", linewidth = .25) +
  geom_segment(data = eg[eg$t == "ee", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#D8D8D8", linewidth = .22) +
  geom_segment(data = eg[eg$t == "uc", ], aes(x = x, y = y, xend = xe, yend = ye, linewidth = w, colour = fam, linetype = fam), alpha = .65) +
  geom_segment(data = eg[eg$t == "ue", ], aes(x = x, y = y, xend = xe, yend = ye), colour = "#A8A8A8", linewidth = .30) +
  geom_path(data = uu_arc, aes(x = x, y = y, group = eid), colour = ACC, linewidth = 1.05, lineend = "round") +
  scale_linewidth(range = c(.28, 1.40), guide = "none") +
  scale_colour_manual(values = CAR_ECOL, guide = "none") +
  scale_linetype_manual(values = CAR_LTY, guide = "none") +
  geom_segment(data = u_lbl, aes(x = x, y = y, xend = lx, yend = ly), colour = "#555555", linewidth = .25) +
  geom_segment(data = f_lbl, aes(x = x, y = y, xend = lx, yend = ly), colour = "#333333", linewidth = .32) +
  geom_point(data = xy, aes(x, y, fill = kind, shape = kind, size = kind), colour = INK, stroke = .58) +
  scale_fill_manual(values = KF, breaks = KL, name = NULL) +
  scale_shape_manual(values = KS, breaks = KL, name = NULL) +
  scale_size_manual(values = KZ, breaks = KL, name = NULL) +
  geom_text(data = cx, aes(x, y, label = name), colour = ifelse(cx$dark_bg, "white", INK), family = "Times New Roman", size = PT(6.8), fontface = "bold") +
  geom_label(data = u_lbl, aes(x = lx, y = ly, label = name, hjust = hj),
             family = FAM_B, size = PT(6.9), colour = ACC,
             fill = "white", linewidth = 0, label.padding = unit(0.5, "pt")) +
  geom_label(data = f_lbl, aes(x = lx, y = ly, label = lab, hjust = hj),
             family = FAM, size = PT(6.5), colour = "#1F1F1F",
             fill = "white", linewidth = 0, label.padding = unit(0.5, "pt")) +
  guides(fill = guide_legend(nrow = 2, byrow = TRUE, override.aes = list(size = c(3.4, 3.4, 3.4, 2.9, 3.4, 3.4, 3.4, 2.1), colour = INK, stroke = .55))) +
  tv + theme(legend.position = "bottom", legend.box.spacing = unit(1.5, "mm"))

cc <- rs("connect_persist.csv")
cc$cls <- ifelse(cc$side %in% c("经费资助", "设施类合计", "经费或设施"), "经费与专用设施", ifelse(cc$side %in% fl, paste0(cc$side, "载体"), "其他合作方"))
cc$key <- ifelse(grepl("^N\\d\\d ", cc$actor), substr(cc$actor, 1, 3), cc$actor)
CLS_ORD <- c("经费与专用设施", "器材类载体", "设施类载体", "通用类载体", "其他合作方")
CF <- c("经费与专用设施" = "#000000", "器材类载体" = "#262626", "设施类载体" = "#B5B5B5", "通用类载体" = "#FFFFFF", "其他合作方" = "#FFFFFF")
CS <- c("经费与专用设施" = 23, "器材类载体" = 24, "设施类载体" = 22, "通用类载体" = 22, "其他合作方" = 21)
stopifnot(all(cc$cls %in% CLS_ORD))
cc$cls <- factor(cc$cls, CLS_ORD)
lp <- data.frame(
  key = c("N01", "N02", "N03", "N04", "N05", "N06", "N07", "N08", "N09", "N10",
          "政府与公共部门", "行业与教育社团", "科研院所与协同平台", "科普场馆与公共文化机构", "科技与行业企业",
          "经费资助关系", "设施类合计", "经费或设施", "样本高校共办"),
  txt = c("N01", "N02", "N03", "N04", "N05", "N06", "N07", "N08", "N09", "N10",
          "政府", "社团", "科研院所", "场馆", "企业",
          "经费资助", "设施类合计", "经费或设施", "样本高校共办"),
  ox = c(0, -.16, 0, .16, 0, 0, .18, .16, 0, -.16, 0, 0, 0, 0, 0, -.18, 0, 0, 0),
  dx = c(-.22,  0.00,  .22,  .22, -.24,  .22,  0.00,  .24,  .22, -.24,  .22, -.22, -.22,  .22,  .22, -.26,  .28, -.28,  .22),
  dy = c( 0.0, -6.5,   0.0,  5.0,  5.2,  0.0,  5.8,   0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0, -5.2),
  hj = c( 1.0,  0.5,   0.0,  0.0,  1.0,  0.0,  0.5,   0.0,  0.0,  1.0,  0.0,  1.0,  1.0,  0.0,  0.0,  1.0,  0.0,  1.0,  0.0),
  stringsAsFactors = FALSE
)
stopifnot(setequal(lp$key, cc$key)); cc <- merge(cc, lp, by = "key"); cc$px <- cc$unis + cc$ox; cc$top <- cc$cls == "经费与专用设施"
cc$need_seg <- cc$key %in% c("N05", "N04", "样本高校共办")

fig3b <- ggplot(cc, aes(px, diff)) +
  geom_hline(yintercept = 0, linetype = "dashed", linewidth = 0.45, colour = "#333333") +
  geom_vline(xintercept = 6.5, linetype = "dotted", linewidth = 0.40, colour = "#888888") +
  geom_segment(data = subset(cc, need_seg), aes(x = px, y = diff, xend = px + dx * 0.72, yend = diff + dy * 0.72),
               colour = "#666666", linewidth = 0.30) +
  geom_point(aes(fill = cls, shape = cls, size = top), colour = ACC, stroke = 0.65) +
  geom_text(data = subset(cc, top), aes(x = px + dx, y = diff + dy, label = txt, hjust = hj),
            colour = ACC, size = PT(7.8), family = FAM_B) +
  geom_text(data = subset(cc, !top), aes(x = px + dx, y = diff + dy, label = txt, hjust = hj),
            colour = ACC, size = PT(7.5), family = FAM) +
  scale_size_manual(values = c("TRUE" = 3.8, "FALSE" = 2.7), guide = "none") +
  scale_fill_manual(values = CF, breaks = CLS_ORD, name = NULL) +
  scale_shape_manual(values = CS, breaks = CLS_ORD, name = NULL) +
  scale_x_continuous(limits = c(2.4, 10.6), breaks = seq(3, 10, 1), expand = c(0.02, 0)) +
  scale_y_continuous(limits = c(-26, 62), breaks = seq(-20, 60, 20), expand = c(0.02, 0)) +
  labs(x = "涉及该类行动者的样本高校数 / 所", y = "跨年开展比例之差 / 个百分点") +
  guides(fill = guide_legend(nrow = 1, byrow = TRUE, override.aes = list(size = 2.9, colour = ACC, stroke = 0.65))) +
  th_pub + theme(legend.position = "bottom")

fig3 <- fig3a / fig3b + plot_layout(heights = c(1.78, 1.0)) + plot_annotation(tag_levels = "a")
save_fig(fig3, "fig3_synergy_network.png", 178)
cat("Published-style B&W Songti figures (fig1 & fig3) saved\n")
