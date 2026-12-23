# -*- coding: utf-8 -*-
# 粤港澳大湾区 11 校 46 项科技传播项目人—物异质加权协同网络 R (igraph) 独立复核脚本
# 独立复核：完整网络 G_full、去非人纯人类网络 G_-N、去人类纯非人网络 G_-H 的节点数、连边数、
# 密度、最大连通子图占比、连通分支数、加权全局效率、平均强度、Louvain 模块度与加权中介中心性
suppressPackageStartupMessages({
  library(igraph)
  library(jsonlite)
})

args <- commandArgs(trailingOnly = FALSE)
script_flag <- grep("^--file=", args, value = TRUE)
script_dir <- if (length(script_flag) > 0) dirname(normalizePath(sub("^--file=", "", script_flag[1]))) else getwd()
base_dir <- normalizePath(file.path(script_dir, "..", ".."))
net_dir  <- file.path(base_dir, "data", "network_analysis")

nodes <- read.csv(file.path(net_dir, "nodes_full.csv"), fileEncoding = "UTF-8-BOM", stringsAsFactors = FALSE)
edges <- read.csv(file.path(net_dir, "edges_full.csv"), fileEncoding = "UTF-8-BOM", stringsAsFactors = FALSE)

g_full <- graph_from_data_frame(d = edges[, c("source", "target", "weight_years", "weight_projects", "edge_layer", "cross_jurisdiction")],
                                vertices = nodes, directed = FALSE)

g_human <- induced_subgraph(g_full, vids = V(g_full)[grepl("^人类", layer)])
g_nonhuman <- induced_subgraph(g_full, vids = V(g_full)[grepl("^非人", layer)])

calc_global_eff <- function(g, weights = NULL) {
  n <- vcount(g)
  if (n <= 1) return(0)
  dmat <- if (is.null(weights)) distances(g, weights = NA) else distances(g, weights = weights)
  diag(dmat) <- Inf
  inv_d <- ifelse(is.finite(dmat) & dmat > 0, 1 / dmat, 0)
  sum(inv_d) / (n * (n - 1))
}

summarize_g <- function(g, label) {
  n <- vcount(g)
  m <- ecount(g)
  comps <- components(g)
  lcc_n <- max(comps$csize)
  lcc_pct <- round(100 * lcc_n / n, 1)
  dens <- round(edge_density(g), 4)
  w_sum <- sum(E(g)$weight_years)
  eff_unw <- round(calc_global_eff(g, NULL), 4)
  eff_w <- round(calc_global_eff(g, 1 / E(g)$weight_years), 4)
  mean_str <- round(mean(strength(g, weights = E(g)$weight_years)), 2)
  set.seed(2026)
  cl <- cluster_louvain(g, weights = E(g)$weight_years)
  mod_q <- round(modularity(g, membership(cl), weights = E(g)$weight_years), 4)
  list(
    network = label,
    nodes_N = n,
    edges_E = m,
    total_weight_years = w_sum,
    density = dens,
    lcc_nodes = lcc_n,
    lcc_pct = lcc_pct,
    components = comps$no,
    mean_strength = mean_str,
    global_eff_unw = eff_unw,
    global_eff_w = eff_w,
    louvain_modularity_Q = mod_q
  )
}

res <- list(
  full = summarize_g(g_full, "完整人—物异质加权网络"),
  human_only = summarize_g(g_human, "去除非人行动者：纯人类网络"),
  nonhuman_only = summarize_g(g_nonhuman, "去除人类行动者：纯非人网络")
)

cat("=== R igraph Independent Verification (N=46 projects, 11 GBA universities) ===\n")
for (nm in names(res)) {
  r <- res[[nm]]
  cat(sprintf("  %-14s | N=%2d E=%3d W=%4d | Dens=%.4f | LCC=%2d (%5.1f%%) | Comp=%d | EffW=%.4f EffU=%.4f | Str=%.2f | Q=%.4f\n",
              nm, r$nodes_N, r$edges_E, r$total_weight_years, r$density, r$lcc_nodes, r$lcc_pct,
              r$components, r$global_eff_w, r$global_eff_unw, r$mean_strength, r$louvain_modularity_Q))
}

# Verify top-5 weighted betweenness in G_human (normalized)
bh <- betweenness(g_human, directed = FALSE, weights = 1 / E(g_human)$weight_years, normalized = TRUE)
bh_top <- sort(bh, decreasing = TRUE)[1:8]
cat("\n=== R igraph Top-8 Weighted Betweenness in Pure Human Network (G_-N) ===\n")
for (k in names(bh_top)) {
  cat(sprintf("  %-18s : %.4f\n", k, bh_top[[k]]))
}

write_json(res, file.path(net_dir, "r_igraph_verification.json"), auto_unbox = TRUE, pretty = TRUE)
cat("\nSaved R verification JSON -> data/network_analysis/r_igraph_verification.json\n")
