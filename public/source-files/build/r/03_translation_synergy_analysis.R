suppressPackageStartupMessages({
  library(igraph)
  library(jsonlite)
  library(vegan)
})

args <- commandArgs(trailingOnly = FALSE)
script_flag <- grep("^--file=", args, value = TRUE)
script_dir <- if (length(script_flag) > 0) dirname(normalizePath(gsub("~+~", " ", sub("^--file=", "", script_flag[1]), fixed = TRUE))) else getwd()
base_dir <- normalizePath(file.path(script_dir, "..", ".."))
out_dir <- file.path(base_dir, "data", "network_analysis", "section34")
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)

rd <- function(...) read.csv(file.path(base_dir, "data", ...), fileEncoding = "UTF-8-BOM",
                             stringsAsFactors = FALSE, check.names = FALSE)
wr <- function(d, f) {
  con <- file(file.path(out_dir, f), open = "wb")
  writeBin(charToRaw("\xef\xbb\xbf"), con)
  tc <- textConnection("txt", open = "w", local = TRUE, encoding = "UTF-8")
  write.csv(d, tc, row.names = FALSE); close(tc)
  writeBin(charToRaw(paste0(paste(enc2utf8(txt), collapse = "\n"), "\n")), con); close(con)
}
SEED <- 20261223
R <- list()

P <- rd("coded_dataset", "01_gba_46_projects_coding.csv")
H <- rd("coded_dataset", "02_human_external_actors.csv")
FU <- rd("coded_dataset", "05_followup_2026.csv")
E0 <- rd("network_analysis", "edges_full.csv")
stopifnot(nrow(P) == 46, all(H$id %in% P$id), all(FU$id == P$id))

P$utype <- ifelse(grepl("理工", P$uni_type), "理工", "综合")
P$w <- as.integer(P$duration_years)
P$multi <- as.integer(P$w >= 2)
P$stratum <- paste(P$region, P$utype)
codes <- sprintf("N%02d", 1:10)
M <- t(sapply(strsplit(P$nonhuman_codes, ";"), function(x) as.integer(codes %in% x)))
dimnames(M) <- list(P$id, codes)

KIT <- c("N01", "N03", "N04")
SITE <- c("N05", "N06", "N07", "N09")
GEN <- c("N02", "N08", "N10")
FUND_RULE <- "经费|资助|资金|基金"
fund_ids <- unique(H$id[grepl(FUND_RULE, H$resource_type)])
P$fund <- as.integer(P$id %in% fund_ids)
P$site <- as.integer(rowSums(M[, SITE]) > 0)
P$kit <- as.integer(rowSums(M[, KIT]) > 0)
P$anchor <- as.integer(P$fund + P$site > 0)

unis <- unique(P$university)
upairs <- t(combn(unis, 2))
npair <- nrow(upairs)
UNI_CAT <- "样本高校"
ext_cat <- setdiff(unique(H$actor_category), UNI_CAT)
ext <- unique(H$actor[H$actor_category != UNI_CAT])
humans <- c(unis, ext)
stopifnot(length(unis) == 11, length(ext) == 48)

A_h <- matrix(0L, 46, length(humans), dimnames = list(P$id, humans))
for (i in 1:46) A_h[i, unique(c(P$university[i], H$actor[H$id == P$id[i]]))] <- 1L
A_full <- cbind(A_h, M)

wmat <- function(A, w) { W <- t(A) %*% (A * w); diag(W) <- 0; W }
gmat <- function(W) graph_from_adjacency_matrix(W, mode = "undirected", weighted = TRUE, diag = FALSE)
effg <- function(g, w = NULL) {
  n <- vcount(g); if (n <= 1) return(0)
  d <- if (is.null(w)) distances(g, weights = NA) else distances(g, weights = 1 / w)
  diag(d) <- Inf; sum(ifelse(is.finite(d) & d > 0, 1 / d, 0)) / (n * (n - 1))
}
louvain_best <- function(g) {
  if (ecount(g) == 0) return(list(Q = 0, memb = setNames(seq_len(vcount(g)), V(g)$name), k = vcount(g)))
  set.seed(SEED)
  best_q <- -Inf; best_m <- NULL
  for (i in 1:200) {
    mb <- membership(cluster_louvain(g, weights = E(g)$weight))
    qv <- modularity(g, mb, weights = E(g)$weight)
    if (qv > best_q) { best_q <- qv; best_m <- mb }
  }
  list(Q = best_q, memb = best_m, k = length(unique(best_m)))
}
qmax <- function(g) louvain_best(g)$Q
met <- function(g, q = TRUE) {
  cp <- components(g)
  list(n = vcount(g), m = ecount(g), W = sum(E(g)$weight), dens = edge_density(g),
       mean_str = mean(strength(g, weights = E(g)$weight)), lcc = max(cp$csize),
       lcc_pct = 100 * max(cp$csize) / vcount(g), comp = cp$no, effw = effg(g, E(g)$weight), effu = effg(g),
       Q = if (q) qmax(g) else NA_real_)
}

strat_exact <- function(x, y, g, tab = FALSE) {
  pr <- 1; for (k in unique(g)) {
    i <- g == k; N <- sum(i); K <- sum(y[i]); m <- sum(x[i])
    d <- dhyper(0:m, K, N - K, m); pr <- convolve(pr, rev(d), type = "open")
  }
  s <- 0:(length(pr) - 1); pr <- pmax(pr, 0) / sum(pmax(pr, 0)); e <- sum(s * pr); t0 <- sum(x * y)
  if (tab) return(sapply(s, function(v) sum(pr[abs(s - e) >= abs(v - e) - 1e-9])))
  sum(pr[abs(s - e) >= abs(t0 - e) - 1e-9])
}
wilson <- function(k, n, z = qnorm(.975)) {
  p <- k / n; c0 <- (p + z^2 / (2 * n)) / (1 + z^2 / n); h <- z * sqrt(p * (1 - p) / n + z^2 / (4 * n^2)) / (1 + z^2 / n)
  c(c0 - h, c0 + h)
}
cmp <- function(x, y = P$multi, g = P$stratum) {
  a <- sum(y[x == 1]); b <- sum(x == 1); c0 <- sum(y[x == 0]); d <- sum(x == 0)
  list(k1 = a, n1 = b, p1 = a / b, k0 = c0, n0 = d, p0 = c0 / d, diff = a / b - c0 / d,
       fisher = fisher.test(matrix(c(a, b - a, c0, d - c0), 2))$p.value, strat = strat_exact(x, y, g))
}

g_full <- gmat(wmat(A_full, P$w)); g_h <- gmat(wmat(A_h, P$w)); g_n <- gmat(wmat(M, P$w))
R$full <- met(g_full); R$human <- met(g_h); R$nonhuman <- met(g_n)
stopifnot(R$full$n == 69, R$full$m == 365, R$full$W == 1332, R$human$m == 116, R$human$W == 312, R$nonhuman$m == 38, R$nonhuman$W == 324)
R$eff_drop <- 1 - R$human$effw / R$full$effw

Hx <- H[H$actor_category != UNI_CAT, ]
act_uni <- lapply(split(Hx$university, Hx$actor), unique)
act_prj <- sapply(split(Hx$id, Hx$actor), function(z) length(unique(z)))
R$partner_n <- length(act_uni)
R$partner_one_uni <- sum(lengths(act_uni) == 1)
R$partner_one_prj <- sum(act_prj == 1)
reg_of <- setNames(P$region[match(unis, P$university)], unis)
shared <- act_uni[lengths(act_uni) > 1]
R$shared_partners <- lapply(shared, as.vector)
R$partner_two_jur <- sum(sapply(act_uni, function(u) length(unique(reg_of[u])) > 1))
R$partner_rep <- c(sum(act_prj > 1), sum(act_prj > 1 & lengths(act_uni)[names(act_prj)] == 1))
key <- function(a, b) paste(pmin(match(a, unis), match(b, unis)), pmax(match(a, unis), match(b, unis)))
pair_of_sets <- function(s) unique(unlist(lapply(s, function(u) if (length(u) > 1) { cb <- t(combn(u, 2)); key(cb[, 1], cb[, 2]) })))
Hu <- H[H$actor_category == UNI_CAT, ]
cohost_sets <- lapply(unique(Hu$id), function(i) unique(c(Hu$university[Hu$id == i], Hu$actor[Hu$id == i])))
p_shared <- pair_of_sets(shared); p_cohost <- pair_of_sets(cohost_sets)
crossp <- function(k) sapply(strsplit(k, " "), function(z) reg_of[as.integer(z[1])] != reg_of[as.integer(z[2])])
R$uni_pairs <- npair
R$pairs_human <- length(union(p_shared, p_cohost)); R$pairs_shared <- length(p_shared); R$pairs_cohost <- length(p_cohost)
R$pairs_cohost_cross <- sum(crossp(p_cohost)); R$pairs_shared_cross <- sum(crossp(p_shared))
R$cohost_projects <- unique(Hu$id)
coh <- split(Hu$actor, Hu$id)
act_all <- lapply(split(Hx, Hx$actor), function(d) unique(c(d$university, unlist(coh[unique(d$id)]))))
extra <- names(act_all)[lengths(act_all) > 1 & lengths(act_uni)[names(act_all)] == 1]
R$cohost_contact <- list(n = length(extra), two_region = sum(sapply(act_all[extra], function(u) length(unique(reg_of[u])) > 1)),
                         projects = sort(unique(Hx$id[Hx$actor %in% extra & Hx$id %in% names(coh)])))
R$cohost_cross_projects <- sort(names(coh)[sapply(names(coh), function(i) length(unique(reg_of[c(Hu$university[Hu$id == i], coh[[i]])])) > 1)])
R$cohost_cross_multi <- P$id[P$id %in% R$cohost_cross_projects & P$multi == 1]

role_lab <- c("经费资助关系" = "FUND", setNames(ext_cat, ext_cat), "样本高校共办" = UNI_CAT)
roles <- do.call(rbind, lapply(names(role_lab), function(nm) {
  ids <- if (role_lab[nm] == "FUND") fund_ids else unique(H$id[H$actor_category == role_lab[nm]])
  z <- cmp(as.integer(P$id %in% ids))
  data.frame(role = nm, k1 = z$k1, n1 = z$n1, p1 = z$p1, k0 = z$k0, n0 = z$n0, p0 = z$p0, diff = z$diff, fisher = z$fisher, strat = z$strat)
}))
anyp <- as.integer(P$id %in% H$id); z <- cmp(anyp); R$any_partner <- z
roles <- rbind(roles, data.frame(role = "任一校外伙伴", k1 = z$k1, n1 = z$n1, p1 = z$p1, k0 = z$k0, n0 = z$n0, p0 = z$p0, diff = z$diff, fisher = z$fisher, strat = z$strat))
wr(roles, "role_continuity.csv")
R$fund <- cmp(P$fund)
Hf <- H[grepl(FUND_RULE, H$resource_type), ]; fu_uni <- lapply(split(Hf$university, Hf$actor), unique)
R$funders <- list(n = length(fu_uni), two_uni = names(fu_uni)[lengths(fu_uni) > 1], by_region = lapply(split(Hf$actor, Hf$region), unique))
np <- sapply(P$id, function(i) length(unique(H$actor[H$id == i])))
ct <- suppressWarnings(cor.test(np[np > 0], P$w[np > 0], method = "spearman"))
R$npartner_rho <- unname(ct$estimate); R$npartner_p <- ct$p.value; R$npartner_n <- sum(np > 0)
R$fund_region <- lapply(split(P$fund, P$region), function(v) c(sum(v), length(v)))
R$site_region <- lapply(split(P$site, P$region), function(v) c(sum(v), length(v)))
hk <- P$region == "香港"; R$fund_hk <- c(sum(P$multi[hk & P$fund == 1]), sum(hk & P$fund == 1), sum(P$multi[hk & P$fund == 0]), sum(hk & P$fund == 0))

loo <- do.call(rbind, lapply(1:46, function(i) {
  g <- gmat(wmat(A_h[-i, , drop = FALSE], P$w[-i])); cp <- components(g)
  data.frame(id = P$id[i], title = P$title[i], university = P$university[i], lcc = max(cp$csize), lcc_pct = 100 * max(cp$csize) / 59,
             comp = cp$no, effw = effg(g, E(g)$weight))
}))
loo$drop <- R$human$lcc_pct - loo$lcc_pct
loo <- loo[order(-loo$drop, loo$effw), ]; wr(loo, "project_keystone.csv")
R$loo <- lapply(split(loo, loo$id), function(d) as.list(d[1, c("lcc", "lcc_pct", "comp", "effw", "drop")]))
R$loo_zero <- sum(loo$drop < 1e-9)
ap <- names(articulation_points(g_h)); R$articulation_n <- length(ap); R$articulation_uni <- sum(ap %in% unis); R$articulation_ext <- setdiff(ap, unis)
A2 <- A_h; A2["P23", "香港科技大学"] <- 0L
g2 <- gmat(wmat(A2, P$w)); R$p23_one_year <- list(lcc_pct = 100 * max(components(g2)$csize) / 59, comp = components(g2)$no, effw = effg(g2, E(g2)$weight))
edge_prj <- sapply(1:46, function(i) sum(wmat(A_h[i, , drop = FALSE], 1) > 0) / 2)
R$edge_top6 <- list(ids = P$id[order(-edge_prj)][1:6], edges = sum(wmat(A_h[order(-edge_prj)[1:6], ], 1)[upper.tri(diag(59))] > 0))
bo <- c("中国银行香港", "中国银行澳门分行"); R$boc_projects <- sort(unique(H$id[H$actor %in% bo])); R$boc_multi <- sum(P$multi[P$id %in% R$boc_projects])
R$triple_projects <- P$id[P$fund == 1 & P$site == 1 & P$X == 1]
R$double_projects <- P$id[P$fund == 1 & P$site == 1]
hu_id <- unique(Hu$id); cross_all <- p_cohost[crossp(p_cohost)]
p23_cross <- intersect(pair_of_sets(cohost_sets[hu_id == "P23"]), cross_all); p23_rest <- setdiff(cross_all, p23_cross)
rest_ids <- hu_id[sapply(cohost_sets, function(s) any(pair_of_sets(list(s)) %in% p23_rest))]
R$p23 <- list(years = P$w[P$id == "P23"], cross_pairs = length(p23_cross), rest = length(p23_rest), rest_multi = sum(P$multi[P$id %in% rest_ids]))

co <- function(m) { z <- t(m) %*% m; diag(z) <- 0; z }
NSIM <- 10000
set.seed(SEED)
sim <- simulate(nullmodel(M, "curveball"), nsim = NSIM, burnin = 20000, thin = 500)
obs <- co(M); ut <- upper.tri(obs)
simco <- apply(sim, 3, function(m) co(m))
mu <- matrix(rowMeans(simco), 10); sdv <- matrix(apply(simco, 1, sd), 10); dimnames(mu) <- dimnames(sdv) <- dimnames(obs)
Zs <- (obs - mu) / sdv; diag(Zs) <- NA
pl <- matrix(rowMeans(simco <= as.vector(obs)), 10); ph <- matrix(rowMeans(simco >= as.vector(obs)), 10)
idx <- which(ut, arr.ind = TRUE)
pp <- data.frame(a = codes[idx[, 1]], b = codes[idx[, 2]], obs = obs[ut], exp = mu[ut], z = Zs[ut],
                 p = pmin(1, 2 * pmin(pl[ut], ph[ut])))
pp$q <- p.adjust(pp$p, "BH"); wr(pp[order(pp$p), ], "carrier_pairs.csv")
R$pair_min_q <- min(pp$q)
qf <- function(v, o) list(obs = o, mean = mean(v), lo = unname(quantile(v, .025)), hi = unname(quantile(v, .975)),
                          p = min(1, 2 * (min(sum(v <= o), sum(v >= o)) + 1) / (length(v) + 1)))
linked <- colSums(simco[as.vector(ut), ] > 0); R$linked_pairs <- qf(linked, sum(obs[ut] > 0))
blk <- function(A, B) { q <- matrix(FALSE, 10, 10, dimnames = dimnames(obs)); q[A, B] <- TRUE; q[B, A] <- TRUE; as.vector(q & ut) }
R$cross <- qf(colSums(simco[blk(KIT, SITE), ]), sum(obs[blk(KIT, SITE)]))
R$within_kit <- qf(colSums(simco[blk(KIT, KIT), ]), sum(obs[blk(KIT, KIT)]))
fam <- function(m) { k <- rowSums(m[, KIT]) > 0; s <- rowSums(m[, SITE]) > 0; c(sum(k & !s), sum(!k & s), sum(k & s), sum(!k & !s)) }
fo <- fam(M); fs <- apply(sim, 3, fam); fam_lab <- c("仅器材类", "仅设施类", "两类同时使用", "两类皆无")
ft <- do.call(rbind, lapply(1:4, function(i) { z <- qf(fs[i, ], fo[i]); data.frame(group = fam_lab[i], obs = z$obs, mean = z$mean, lo = z$lo, hi = z$hi, p = z$p) }))
wr(ft, "family_counts.csv"); R$family <- setNames(lapply(1:4, function(i) as.list(ft[i, -1])), c("kit", "site", "both", "none"))
wr(data.frame(both = fs[3, ], cross = colSums(simco[blk(KIT, SITE), ])), "null_family_draws.csv")

bits <- sapply(0:9, function(b) bitwAnd(bitwShiftR(0:1023, b), 1L)); sz <- rowSums(bits)
users <- function(m) colSums((m %*% t(bits)) > 0)
Us <- t(apply(sim, 3, users)); Uo <- users(M); sid <- function(cs) sum(2^(match(cs, codes) - 1)) + 1
pr2 <- which(outer(0:1023, 0:1023, function(a, b) bitwAnd(a, b) == 0 & a < b) & outer(sz >= 2, sz >= 2), arr.ind = TRUE)
zmin <- rep(Inf, NSIM); zo <- rep(NA_real_, nrow(pr2))
for (i in seq_len(nrow(pr2))) { a <- pr2[i, 1]; b <- pr2[i, 2]; ab <- bitwOr(a - 1L, b - 1L) + 1L
  v <- Us[, a] + Us[, b] - Us[, ab]; mv <- mean(v); sv <- sd(v); if (sv < 1e-6) next
  zo[i] <- (Uo[a] + Uo[b] - Uo[ab] - mv) / sv; zmin <- pmin(zmin, (v - mv) / sv) }
me <- which(pr2[, 1] == min(sid(KIT), sid(SITE)) & pr2[, 2] == max(sid(KIT), sid(SITE)))
R$blind <- list(n = sum(!is.na(zo)), z = zo[me], rank = sum(zo < zo[me] - 1e-9, na.rm = TRUE) + 1, p = (sum(zmin <= zo[me] + 1e-9) + 1) / (NSIM + 1),
                best = lapply(pr2[which.min(zo), ], function(k) codes[bits[k, ] == 1]))
both_in <- function(s) { m <- M[s, ]; m <- m[, colSums(m) > 0]; sm <- simulate(nullmodel(m, "curveball"), nsim = NSIM, burnin = 20000, thin = 200)
  apply(sm, 3, function(x) sum(rowSums(x[, colnames(m) %in% KIT, drop = FALSE]) > 0 & rowSums(x[, colnames(m) %in% SITE, drop = FALSE]) > 0)) }
set.seed(SEED); R$both_same_type <- qf(both_in(P$utype == "理工") + both_in(P$utype == "综合"), fo[3])
R$both_ids <- P$id[P$kit == 1 & P$site == 1]; R$none_ids <- P$id[P$kit == 0 & P$site == 0]
tot <- function(s) c(sum(P$multi[s]), sum(s))
R$kit_unf <- tot(P$kit == 1 & P$site == 0 & P$fund == 0); R$kit_fund <- tot(P$kit == 1 & P$site == 0 & P$fund == 1)
R$site_unf <- tot(P$site == 1 & P$kit == 0 & P$fund == 0); uf <- P$fund == 0 & P$kit + P$site == 1; R$unf_strat <- strat_exact(P$site[uf], P$multi[uf], P$stratum[uf]); R$site_fund <- tot(P$site == 1 & P$kit == 0 & P$fund == 1)
cv <- data.frame(code = codes, name = NA, n = colSums(M), li = colSums(M[P$utype == "理工", ]), zh = colSums(M[P$utype == "综合", ]))
nm_map <- rd("tables", "Table_nonhuman_carriers.csv"); cv$name <- nm_map$name[match(cv$code, nm_map$code)]
cv$fisher <- sapply(codes, function(cc) fisher.test(table(M[, cc], P$utype))$p.value)
cv$multi_pct <- sapply(codes, function(cc) 100 * mean(P$multi[M[, cc] == 1])); wr(cv, "carrier_profile.csv")
R$carriers_per_project <- mean(rowSums(M)); R$kit_types <- c(sum(P$kit[P$utype == "理工"]), sum(P$utype == "理工"), sum(P$kit[P$utype == "综合"]), sum(P$utype == "综合"))
R$site_types <- c(sum(P$site[P$utype == "理工"]), sum(P$utype == "理工"), sum(P$site[P$utype == "综合"]), sum(P$utype == "综合"))

NPERM <- 2000; set.seed(SEED)
nullfull <- t(replicate(NPERM, { g <- gmat(wmat(cbind(A_h, M[sample(46), ]), P$w)); c(max(components(g)$csize) / 69, effg(g, E(g)$weight)) }))
R$rewire <- list(n = NPERM, all_connected = sum(nullfull[, 1] == 1), eff = qf(nullfull[, 2], R$full$effw))
R$rewire$gain <- R$full$effw / R$rewire$eff$mean - 1
rejoin <- sapply(codes, function(cc) components(gmat(wmat(cbind(A_h, M[, cc, drop = FALSE]), P$w)))$no)
R$rejoin_one <- codes[rejoin == 1]
own <- do.call(cbind, lapply(codes, function(cc) { z <- sapply(unis, function(u) as.integer(M[, cc] == 1 & P$university == u)); colnames(z) <- paste(cc, unis); z }))
own <- own[, colSums(own) > 0]
R$own <- c(met(gmat(wmat(cbind(A_h, own), P$w))), list(carrier_nodes = ncol(own)))
cp_rows <- function(nm, side, x) { z <- cmp(x); nu <- length(unique(P$university[x == 1])); data.frame(actor = nm, side = side, n = sum(x), unis = nu, unis_pct = 100 * nu / length(unis),
  p1 = z$p1, p0 = z$p0, diff = 100 * z$diff, strat = z$strat) }
has <- function(k) as.integer(P$id %in% H$id[H$actor_category == k])
EXTC <- c("政府与公共部门", "行业与教育社团", "科研院所与协同平台", "科普场馆与公共文化机构", "科技与行业企业")
cps <- do.call(rbind, c(
  lapply(codes, function(cc) cp_rows(paste0(cc, " ", cv$name[cv$code == cc]), ifelse(cc %in% KIT, "器材类", ifelse(cc %in% SITE, "设施类", "通用类")), M[, cc])),
  lapply(EXTC, function(k) cp_rows(k, "校外机构", has(k))),
  list(cp_rows("经费资助关系", "经费资助", P$fund), cp_rows("设施类合计", "设施类合计", P$site), cp_rows("经费或设施", "经费或设施", P$anchor), cp_rows("样本高校共办", "高校", has(UNI_CAT)))))
wr(cps, "connect_persist.csv")
gx <- function(a) as.list(cps[cps$actor == a, ])
R$cp <- list(fund = gx("经费资助关系"), site = gx("设施类合计"), cohost = gx("样本高校共办"), any = gx("经费或设施"))
R$cp_generic <- cps[grepl("^N(02|04|08|10)", cps$actor), c("actor", "unis", "unis_pct", "diff", "strat")]

grp <- ifelse(P$fund == 0 & P$site == 0, "两者皆无", ifelse(P$fund == 1 & P$site == 0, "仅经费", ifelse(P$fund == 0, "仅设施", "两者兼有")))
ag <- do.call(rbind, lapply(c("两者皆无", "仅经费", "仅设施", "两者兼有"), function(k) { s <- grp == k; ci <- wilson(sum(P$multi[s]), sum(s))
  data.frame(group = k, multi = sum(P$multi[s]), n = sum(s), pct = 100 * mean(P$multi[s]), lo = 100 * ci[1], hi = 100 * ci[2], mean_years = mean(P$w[s])) }))
wr(ag, "anchor_groups.csv"); R$ag <- setNames(lapply(1:4, function(i) as.list(ag[i, -1])), c("none", "fund", "site", "both"))
R$anchor <- cmp(P$anchor); R$anchor_type <- cmp(P$anchor, g = P$utype)
R$anchor_uni <- strat_exact(P$anchor, P$multi, P$university)
cur <- unis; lo <- sapply(cur, function(u) { s <- P$university != u; c(mean(P$multi[s & P$anchor == 1]), mean(P$multi[s & P$anchor == 0]), strat_exact(P$anchor[s], P$multi[s], P$stratum[s])) })
R$anchor_loo <- list(a = range(lo[1, ]), n = range(lo[2, ]), p = range(lo[3, ]), over = sum(lo[3, ] > .05), all_pos = all(lo[1, ] > lo[2, ]))
defs <- list("N05、N06、N07、N09" = SITE, "N05、N06" = c("N05", "N06"), "N05、N06、N07" = c("N05", "N06", "N07"), "N05、N06、N07、N09与N08" = c(SITE, "N08"))
ds <- do.call(rbind, lapply(names(defs), function(k) { z <- cmp(as.integer(P$fund == 1 | rowSums(M[, defs[[k]], drop = FALSE]) > 0)); data.frame(check = paste("设施范围", k), k1 = z$k1, n1 = z$n1, k0 = z$k0, n0 = z$n0, fisher = z$fisher, strat = z$strat) }))
side <- function(k, x) { z <- cmp(x); data.frame(check = k, k1 = z$k1, n1 = z$n1, k0 = z$k0, n0 = z$n0, fisher = z$fisher, strat = z$strat) }
sd1 <- rbind(side("仅看经费资助", P$fund), side("仅看专用设施", P$site))
mb <- FU$multi_before; stopifnot(length(mb) == 46, all(FU$multi_after == P$multi), all(FU$duration_after == P$w))
z <- cmp(P$anchor, y = mb); rs <- data.frame(check = "校正前编码", k1 = z$k1, n1 = z$n1, k0 = z$k0, n0 = z$n0, fisher = z$fisher, strat = z$strat)
sens <- rbind(sd1, ds, rs); wr(sens, "anchor_sensitivity.csv")
R$sens_strat <- setNames(as.list(ds$strat), c("base", "n0506", "n0507", "plus08")); R$before <- cmp(P$anchor, y = mb); R$recode_ids <- P$id[mb != P$multi]; R$recode_n <- length(R$recode_ids)

cond <- cbind(P$fund, sapply(c(EXTC, UNI_CAT), has), P$kit, P$site, as.integer(rowSums(M[, GEN]) > 0)); stopifnot(ncol(cond) == 10)
Xall <- cbind(cond, apply(combn(10, 2), 2, function(j) as.integer(rowSums(cond[, j]) > 0))); X3 <- cbind(P$fund, P$site, P$anchor)
set.seed(SEED); Yp <- replicate(20000, { y <- P$multi; for (k in unique(P$stratum)) { i <- which(P$stratum == k); y[i] <- y[i][sample.int(length(i))] }; y })
minp <- function(X) { S <- t(X) %*% Yp; do.call(pmin, lapply(seq_len(ncol(X)), function(j) strat_exact(X[, j], P$multi, P$stratum, tab = TRUE)[S[j, ] + 1])) }
pall <- apply(Xall, 2, strat_exact, y = P$multi, g = P$stratum); stopifnot(abs(min(pall) - R$anchor$strat) < 1e-9)
R$adj <- list(n3 = ncol(X3), p3 = mean(minp(X3) <= R$anchor$strat + 1e-9), n_all = ncol(Xall), p_all = mean(minp(Xall) <= R$anchor$strat + 1e-9))
R$recode_up <- c(sum(mb == 0 & P$multi == 1 & P$anchor == 0), sum(mb == 0 & P$multi == 1))
one <- P$anchor == 1 & P$fund + P$site == 1; R$one_both <- c(tot(one), tot(P$fund + P$site == 2))
ar <- do.call(rbind, lapply(c("广东", "香港", "澳门"), function(k) do.call(rbind, lapply(1:0, function(a) { s <- P$region == k & P$anchor == a
  data.frame(region = k, anchor = a, n = sum(s), multi = sum(P$multi[s]), n_region = sum(P$region == k)) })))); wr(ar, "anchor_region.csv")
R$ar <- setNames(lapply(1:nrow(ar), function(i) as.list(ar[i, 3:5])), paste0(rep(c("gd", "hk", "mo"), each = 2), c("_a", "_n")))
kit_dec <- function(a, b, y = P$multi) { r <- function(k, z) mean(y[P$region == k & P$anchor == z]); sa <- mean(P$anchor[P$region == a]); sb <- mean(P$anchor[P$region == b])
  tot <- mean(y[P$region == b]) - mean(y[P$region == a]); cmpn <- (sb - sa) * ((r(a, 1) + r(b, 1)) / 2 - (r(a, 0) + r(b, 0)) / 2); list(gap = tot, comp = cmpn, share = cmpn / tot, sa = sa, sb = sb) }
R$kitagawa <- kit_dec("广东", "香港")
R$type_noanchor <- tot(P$utype == "理工" & P$anchor == 0)
found <- FU$status_2026 == "found"; chk <- FU$status_2026 != "not_accessible"
R$fu <- list(found = sum(found), checked = sum(chk), a = c(sum(found & P$anchor == 1), sum(chk & P$anchor == 1)), n = c(sum(found & P$anchor == 0), sum(chk & P$anchor == 0)))
R$fu$fisher <- fisher.test(matrix(c(R$fu$a[1], R$fu$a[2] - R$fu$a[1], R$fu$n[1], R$fu$n[2] - R$fu$n[1]), 2))$p.value

prof <- sapply(codes, function(cc) tapply(M[, cc], factor(P$university, unis), sum)); cosm <- { u <- prof / sqrt(rowSums(prof^2)); u %*% t(u) }
jac <- outer(1:11, 1:11, Vectorize(function(i, j) sum(prof[i, ] > 0 & prof[j, ] > 0) / sum(prof[i, ] > 0 | prof[j, ] > 0))); dimnames(jac) <- dimnames(cosm)
tie <- matrix(0, 11, 11, dimnames = list(unis, unis)); for (k in union(p_shared, p_cohost)) { z <- as.integer(strsplit(k, " ")[[1]]); tie[z[1], z[2]] <- tie[z[2], z[1]] <- 1 }
u11 <- upper.tri(tie); r0 <- cor(cosm[u11], tie[u11]); set.seed(SEED)
rq <- replicate(10000, { s <- sample(11); cor(cosm[s, s][u11], tie[u11]) }); R$qap <- list(r = r0, p = (sum(abs(rq) >= abs(r0)) + 1) / 10001)
ix <- which(u11, arr.ind = TRUE)
sp <- data.frame(a = unis[ix[, 1]], b = unis[ix[, 2]], cosine = cosm[u11], jaccard = jac[u11], tie = tie[u11], cross = reg_of[ix[, 1]] != reg_of[ix[, 2]])
sp <- sp[order(-sp$cosine), ]; wr(sp, "similarity_pairs.csv")
nq <- ceiling(nrow(sp) / 4); tp <- sp[1:nq, ]; un <- tp[tp$tie == 0, ]; ucount <- sort(table(c(un$a, un$b)), decreasing = TRUE)
R$sim_top <- list(n = nq, tied = sum(tp$tie), cut = sp$cosine[nq], untied = nrow(un), untied_cross = sum(un$cross), lead_uni = names(ucount)[1], lead_n = as.integer(ucount[1]), second_n = as.integer(ucount[2]))
gp <- function(a, b) as.list(sp[(sp$a == a & sp$b == b) | (sp$a == b & sp$b == a), c("cosine", "jaccard", "tie")])
R$sim_gdut_scut <- gp("广东工业大学", "华南理工大学"); R$sim_cuhk_um <- gp("香港中文大学", "澳门大学"); R$sim_hkust_sysu <- gp("香港科技大学", "中山大学")

sub_h <- function(s) { B <- A_h[s, , drop = FALSE]; gmat(wmat(B[, colSums(B) > 0, drop = FALSE], P$w[s])) }
fin <- unique(H$actor[H$actor_category == "金融与公益资助机构"]); ven <- unique(H$actor[H$actor_category %in% c("科普场馆与公共文化机构", "行业与教育社团")])
W_cut <- wmat(A_h, P$w); W_cut[unis, unis] <- 0
sc <- list("完整协同网络" = g_full, "去除非人行动者" = g_h, "去除人类行动者" = g_n,
           "完整网络移除N10、N08、N02" = gmat(wmat(A_full[, !colnames(A_full) %in% c("N10", "N08", "N02")], P$w)),
           "人网移除6家金融与公益机构" = gmat(wmat(A_h[, !humans %in% fin], P$w)),
           "人网移除19家场馆与社团" = gmat(wmat(A_h[, !humans %in% ven], P$w)),
           "人网切断高校间直接共办" = gmat(W_cut),
           "人网移除P23一个项目" = gmat(wmat(A_h[P$id != "P23", ], P$w[P$id != "P23"])),
           "单年项目人网" = sub_h(P$multi == 0), "多年项目人网" = sub_h(P$multi == 1))
stopifnot(length(fin) == 6, length(ven) == 19)
sct <- do.call(rbind, lapply(names(sc), function(k) { z <- met(sc[[k]]); data.frame(scenario = k, n = z$n, m = z$m, W = z$W, dens = z$dens, mean_str = z$mean_str, lcc = z$lcc, lcc_pct = z$lcc_pct, comp = z$comp, effw = z$effw, Q = z$Q) }))
wr(sct, "network_scenarios.csv")
set.seed(SEED); lccp <- function(s) { g <- sub_h(s); 100 * max(components(g)$csize) / vcount(g) }
d0 <- lccp(P$multi == 1) - lccp(P$multi == 0); dr <- replicate(5000, { s <- rep(FALSE, 46); s[sample(46, sum(P$multi == 0))] <- TRUE; lccp(!s) - lccp(s) })
R$split <- list(single = lccp(P$multi == 0), multi = lccp(P$multi == 1), diff = d0, lo = unname(quantile(dr, .025)), hi = unname(quantile(dr, .975)), p = (sum(abs(dr - mean(dr)) >= abs(d0 - mean(dr))) + 1) / 5001)
Eh <- E0[E0$source %in% humans & E0$target %in% humans, ]; stopifnot(nrow(Eh) == 116)
Xm <- matrix(0, 59, 59, dimnames = list(humans, humans)); Xm[cbind(Eh$source, Eh$target)] <- as.integer(Eh$cross_jurisdiction); Xm <- pmax(Xm, t(Xm)); uh <- upper.tri(Xm)
shr <- function(w) { W <- wmat(A_h, w); 100 * sum(W[uh] * Xm[uh]) / sum(W[uh]) }
set.seed(SEED); s0 <- shr(P$w); sr <- replicate(5000, shr(sample(P$w)))
R$crossw <- list(edges = sum(Xm[uh]), pct_edges = 100 * sum(Xm[uh]) / 116, pct_weight = s0, p = (sum(abs(sr - mean(sr)) >= abs(s0 - mean(sr))) + 1) / 5001)
sf <- strength(g_full, weights = E(g_full)$weight); sh <- strength(g_h, weights = E(g_h)$weight); sn_v <- strength(g_n, weights = E(g_n)$weight)
R$str_full <- as.list(round(sort(sf, decreasing = TRUE)[1:8], 2))
R$str_human <- as.list(round(sort(sh, decreasing = TRUE)[1:8], 2))
R$str_nonhuman <- as.list(round(sort(sn_v, decreasing = TRUE), 2))
bf <- betweenness(g_full, weights = 1 / E(g_full)$weight, normalized = TRUE); bh <- betweenness(g_h, weights = 1 / E(g_h)$weight, normalized = TRUE)
R$btw_full <- as.list(round(sort(bf, decreasing = TRUE)[1:6], 4)); R$btw_human <- as.list(round(sort(bh, decreasing = TRUE)[1:6], 4))
cn <- constraint(g_full); R$constraint_low <- as.list(round(sort(cn)[1:4], 4))
comm_summary <- function(g, focus_nodes) {
  lb <- louvain_best(g)
  grps <- split(names(lb$memb), lb$memb)
  grps <- grps[order(-lengths(grps))]
  list(Q = round(lb$Q, 4), n_comm = lb$k,
       sizes = unname(lengths(grps)),
       focus_groups = lapply(unname(grps), function(v) intersect(v, focus_nodes)))
}
R$comm_full <- comm_summary(g_full, c(unis, codes))
R$comm_human <- comm_summary(g_h, unis)
R$comm_nonhuman <- comm_summary(g_n, codes)

net_out <- file.path(base_dir, "data", "network_analysis")
V(g_full)$layer <- ifelse(V(g_full)$name %in% unis, "SampleUniversity", ifelse(V(g_full)$name %in% ext, "ExternalOrg", "NonhumanCarrier"))
V(g_h)$layer <- ifelse(V(g_h)$name %in% unis, "SampleUniversity", "ExternalOrg")
write_graph(g_full, file.path(net_out, "network_full.graphml"), format = "graphml")
write_graph(g_h, file.path(net_out, "network_human.graphml"), format = "graphml")
wr_mat <- function(mat, path) {
  d <- cbind(node = rownames(mat), as.data.frame(mat, check.names = FALSE))
  con <- file(path, open = "wb")
  writeBin(charToRaw("\xef\xbb\xbf"), con)
  tc <- textConnection("txt", open = "w", local = TRUE, encoding = "UTF-8")
  write.csv(d, tc, row.names = FALSE); close(tc)
  writeBin(charToRaw(paste0(paste(enc2utf8(txt), collapse = "\n"), "\n")), con); close(con)
}
wr_mat(wmat(A_full, P$w), file.path(net_out, "adj_full_weighted.csv"))
wr_mat(wmat(A_h, P$w), file.path(net_out, "adj_human_weighted.csv"))

R$n_multi <- sum(P$multi); R$n_single <- sum(P$multi == 0); R$n_anchor <- sum(P$anchor); R$region_multi <- lapply(split(P$multi, P$region), function(v) c(sum(v), length(v)))
R$session <- list(R = R.version.string, igraph = as.character(packageVersion("igraph")), vegan = as.character(packageVersion("vegan")), seed = SEED, nsim = NSIM)
write_json(R, file.path(out_dir, "results_section34.json"), auto_unbox = TRUE, pretty = TRUE, digits = 8)
cat("saved", out_dir, "\n")
