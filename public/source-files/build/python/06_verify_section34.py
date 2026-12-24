# -*- coding: utf-8 -*-
"""
第3、4节数字的独立复核：
1. 只读取 data/coded_dataset/ 的原始编码表，用 numpy 与 scipy 重新计算，不调用 R 的任何中间结果；
2. 与 build/r/03_translation_synergy_analysis.R 输出的 results_section34.json、network_scenarios.csv 逐项比对；
3. 用重新算出的数值拼出正文语句，逐句核对 manuscript_content.py 实际写入三稿的文字。
确定性指标要求一致到 1e-6，随机模拟指标允许列明的抽样误差；任何一项不符即以非零状态退出。
运行：python build/python/06_verify_section34.py
"""
import csv
import itertools
import json
import math
import pathlib
import re
import sys

import numpy as np
from scipy import stats

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0, str(HERE))
from manuscript_content import BLOCKS  # noqa: E402
from manuscript_refs_and_tables import build_all_tables  # noqa: E402

CD, S34 = BASE / "data" / "coded_dataset", BASE / "data" / "network_analysis" / "section34"
load = lambda p: list(csv.DictReader(open(p, encoding="utf-8-sig")))
R = json.loads((S34 / "results_section34.json").read_text(encoding="utf-8"))
SCEN = {r["scenario"]: r for r in load(S34 / "network_scenarios.csv")}
P, H, FU = load(CD / "01_gba_46_projects_coding.csv"), load(CD / "02_human_external_actors.csv"), load(CD / "05_followup_2026.csv")
rng = np.random.default_rng(7)
n_ok, fails = 0, []


def check(name, py, r, tol=1e-6):
    global n_ok
    if abs(float(py) - float(r)) <= tol:
        n_ok += 1
    else:
        fails.append(f"{name}：Python={float(py):.6g}，R={float(r):.6g}")


def same(name, py, r):
    global n_ok
    if py == r:
        n_ok += 1
    else:
        fails.append(f"{name}：Python={py}，R={r}")


# ------------------------------------------------------------------ 数据与通用函数
ids = [p["id"] for p in P]
w = np.array([int(p["duration_years"]) for p in P])
multi = (w >= 2).astype(int)
region = np.array([p["region"] for p in P])
utype = np.array(["理工" if "理工" in p["uni_type"] else "综合" for p in P])
strata = np.char.add(region, utype)
unis = list(dict.fromkeys(p["university"] for p in P))
ureg = {p["university"]: p["region"] for p in P}
ext = sorted({h["actor"] for h in H if h["actor_category"] != "样本高校"})
humans = unis + ext
codes = [f"N{i:02d}" for i in range(1, 11)]
KIT, SITE, GEN = ["N01", "N03", "N04"], ["N05", "N06", "N07", "N09"], ["N02", "N08", "N10"]
M = np.array([[int(c in p["nonhuman_codes"].split(";")) for c in codes] for p in P])
A = np.zeros((46, len(humans)), int)
for i, p in enumerate(P):
    for a in {p["university"]} | {h["actor"] for h in H if h["id"] == p["id"]}:
        A[i, humans.index(a)] = 1
is_fund = lambda h: any(k in h["resource_type"] for k in ("经费", "资助", "资金", "基金"))
fund = np.array([int(any(h["id"] == i and is_fund(h) for h in H)) for i in ids])
use = lambda cs: (M[:, [codes.index(c) for c in cs]].sum(1) > 0).astype(int)
kit, site = use(KIT), use(SITE)
anchor = ((fund + site) > 0).astype(int)


def proj(B, d):
    W = (B.T * d) @ B
    np.fill_diagonal(W, 0)
    return W


def comps(W):
    seen, sizes = set(), []
    for s in range(len(W)):
        if s in seen:
            continue
        stack, comp = [s], {s}
        while stack:
            for v in np.nonzero(W[stack.pop()])[0]:
                if v not in comp:
                    comp.add(v)
                    stack.append(v)
        seen |= comp
        sizes.append(len(comp))
    return max(sizes), len(sizes)


def dist(W):
    with np.errstate(divide="ignore"):
        D = np.where(W > 0, 1.0 / W, np.inf)
    np.fill_diagonal(D, 0)
    for k in range(len(W)):
        D = np.minimum(D, D[:, [k]] + D[[k], :])
    return D


def eff(W):
    D = dist(W)
    np.fill_diagonal(D, np.inf)
    return float((1 / D).sum() / (len(W) * (len(W) - 1)))


def betweenness(W):
    D, n = dist(W), len(W)
    b = np.zeros(n)
    for s in range(n):
        order = [v for v in np.argsort(D[s]) if np.isfinite(D[s, v])]
        sigma, delta, pred = np.zeros(n), np.zeros(n), {}
        sigma[s] = 1
        for v in order[1:]:
            pred[v] = [u for u in np.nonzero(W[v])[0] if abs(D[s, u] + 1.0 / W[u, v] - D[s, v]) < 1e-10]
            sigma[v] = sum(sigma[u] for u in pred[v])
        for v in reversed(order[1:]):
            for u in pred[v]:
                delta[u] += sigma[u] / sigma[v] * (1 + delta[v])
            b[v] += delta[v]
    return b


def constraint(W):
    p = W / W.sum(1, keepdims=True)
    return np.array([((p[i] + p[i] @ p)[W[i] > 0] ** 2).sum() for i in range(len(W))])


def strat_p(x, y, g):
    null = [1.0]
    for s in sorted(set(g)):
        i = g == s
        N, K, m = int(i.sum()), int(y[i].sum()), int(x[i].sum())
        null = np.convolve(null, [math.comb(K, t) * math.comb(N - K, m - t) / math.comb(N, m) if t <= K and m - t <= N - K else 0.0 for t in range(m + 1)])
    s = np.arange(len(null))
    e, t0 = float((s * null).sum()), float((x * y).sum())
    return float(null[np.abs(s - e) >= abs(t0 - e) - 1e-9].sum())


pc = lambda x: f"{100 * x:.1f}%"
pv = lambda p: "p<0.001" if p < 0.001 else f"p={p:.3f}"
S = lambda y, *m: int((y * np.prod(m, axis=0)).sum()) if m else int(y.sum())
claims = []

# ------------------------------------------------------------------ 三个基本网络
F = np.hstack([A, M])
Wf, Wh, Wn = proj(F, w), proj(A, w), proj(M, w)
net = {}
for nm, W in (("full", Wf), ("human", Wh), ("nonhuman", Wn)):
    lcc, nc = comps(W)
    net[nm] = dict(n=len(W), m=int((W > 0).sum() / 2), lcc=100 * lcc / len(W), comp=nc, effw=eff(W))
    for a, b in (("n", "n"), ("m", "m"), ("lcc", "lcc_pct"), ("comp", "comp"), ("effw", "effw")):
        check(f"{nm} {b}", net[nm][a], R[nm][b])

# ------------------------------------------------------------------ 3.1 关系转译
au = {a: {h["university"] for h in H if h["actor"] == a} for a in ext}
one_uni = sum(len(v) == 1 for v in au.values())
one_prj = sum(len({h["id"] for h in H if h["actor"] == a}) == 1 for a in ext)
shared = {a: v for a, v in au.items() if len(v) > 1}
same("共享机构", set(shared), set(R["shared_partners"]))
same("共享机构跨法域", sum(len({ureg[u] for u in v}) > 1 for v in shared.values()), R["partner_two_jur"])
pairs = lambda sets: {q for s in sets for q in itertools.combinations(sorted(s), 2)}
cohost = [{p["university"]} | {h["actor"] for h in H if h["id"] == p["id"] and h["actor_category"] == "样本高校"} for p in P]
ps, pch = pairs(shared.values()), pairs(cohost)
cross = lambda q: ureg[q[0]] != ureg[q[1]]
has_partner = np.array([int(any(h["id"] == i for h in H)) for i in ids])
nprj = {a: len({h["id"] for h in H if h["actor"] == a}) for a in ext}
again = [a for a in ext if nprj[a] > 1]
met_all = {a: au[a].union(*[cohost[ids.index(i)] for i in {h["id"] for h in H if h["actor"] == a}]) for a in ext}
via = [a for a in ext if len(au[a]) == 1 and len(met_all[a]) > 1]
via_prj = sorted({h["id"] for h in H if h["actor"] in via and len(cohost[ids.index(h["id"])]) > 1})
via_cross = sum(len({ureg[u] for u in met_all[a]}) > 1 for a in via)
claims += [f"{has_partner.sum()}项有校外伙伴的项目共涉及{len(ext)}家机构，其中{one_prj}家只出现在一个项目中",
           f"参加过两个及以上项目的{len(again)}家中，{sum(len(au[a]) == 1 for a in again)}家的项目始终由同一所高校牵头，另外{len(shared)}家参加了两所高校牵头的项目",
           f"{len(unis)}所高校可构成{math.comb(len(unis), 2)}个校际配对，通过这{len(shared)}家机构相连的有{len(ps)}对；经由项目共办相连的有{len(pch)}对，其中{sum(map(cross, pch))}对跨越粤港澳地区",
           f"另有{len(via)}家机构参加了高校共办的{'、'.join(via_prj[:-1])}与{via_prj[-1]}，与不止一所样本高校同处一个项目，其中{via_cross}家涉及不同地区的高校"]
same("共享机构配对均在同一地区，跨地区配对全部来自共办", (sum(map(cross, ps)), sum(map(cross, ps | pch)) - sum(map(cross, pch))), (0, 0))
same("样本外合作高校仅涉及1项", len({h["id"] for h in H if h["actor_category"] == "合作高校"}), 1)
f1, f0 = S(multi, fund) / fund.sum(), S(multi, 1 - fund) / (46 - fund.sum())
pf = strat_p(fund, multi, strata)
roles = ["政府与公共部门", "行业与教育社团", "科研院所与协同平台", "科普场馆与公共文化机构", "科技与行业企业", "样本高校"]
rp = {k: strat_p(np.array([int(any(h["id"] == i and h["actor_category"] == k for h in H)) for i in ids]), multi, strata) for k in roles}
same("7类角色均不显著", all(p > 0.05 for p in [pf, *rp.values()]), True)
hasr = lambda k: np.array([int(any(h["id"] == i and h["actor_category"] == k for h in H)) for i in ids])
same("其余6类的差距均小于经费资助", all(abs(multi[hasr(k) == 1].mean() - multi[hasr(k) == 0].mean()) < f1 - f0 for k in roles), True)
np_ = np.array([len({h["actor"] for h in H if h["id"] == i}) for i in ids])
rho = stats.spearmanr(np_[np_ > 0], w[np_ > 0])
fr = {k: (int(fund[region == k].sum()), int((region == k).sum())) for k in ("广东", "香港", "澳门")}
same("广东唯一受资助项目", [i for i, r, f in zip(ids, region, fund) if r == "广东" and f], ["P23"])
boc = sorted({h["id"] for h in H if h["actor"] in ("中国银行香港", "中国银行澳门分行")})
hkf = (region == "香港") & (fund == 1)
hku = (region == "香港") & (fund == 0)
claims += [f"合作方按机构性质分为政府、科研院所、社团、场馆、企业与样本高校{len(roles)}类，提供资金者另计为经费资助方", f"获得经费资助的{fund.sum()}项中有{S(multi, fund)}项跨年开展，占{pc(f1)}，其余{46 - fund.sum()}项为{pc(f0)}；分组检验显示，这一差距未达到显著水平，{pv(pf)}",
           f"受资助项目有{hkf.sum()}项集中在香港，当地未获资助的项目同样有{pc(multi[hku].mean())}跨年开展",
           f"按数值位次比较，{(np_ > 0).sum()}项合作项目的伙伴数量与持续年数之间未见显著关联，{pv(rho[1])}",
           f"香港{fr['香港'][1]}项中有{fr['香港'][0]}项、澳门{fr['澳门'][1]}项中有{fr['澳门'][0]}项获得资助", f"广东{fr['广东'][1]}项中仅有", f"共资助{len(boc)}个青少年科创项目"]
loo = {}
for i in range(46):
    k = np.arange(46) != i
    W = proj(A[k], w[k])
    lcc, nc = comps(W)
    loo[ids[i]] = (100 * lcc / 59, nc, eff(W) if ids[i] == "P23" else None)
zero = sum(abs(v[0] - net["human"]["lcc"]) < 1e-9 for v in loo.values())
X = np.array([int(p["X"]) for p in P])
same("同时具备经费、设施与跨法域共办的项目", [i for i, a, b, c in zip(ids, fund, site, X) if a and b and c], ["P23"])
bh = betweenness(Wh)
same("人类网络中介中心性前三", {humans[i] for i in np.argsort(-bh)[:3]}, {"中山大学", "香港科技大学", "香港大学"})
A2 = A.copy()
A2[ids.index("P23"), humans.index("香港科技大学")] = 0
one_year = 100 * comps(proj(A2, w))[0] / 59
claims += [f"由{net['human']['n']}个人类行动者构成的人类网络中，最大连通子图，即彼此可达的最大一组行动者，占{net['human']['lcc']:.1f}%。逐一移除46个项目后可见，{zero}个项目的退出对该比例没有影响，P23退出则使其降至{loo['P23'][0]:.1f}%，分支由{net['human']['comp']}个增至{loo['P23'][1]}个",
           f"若不计这一年度联系，最大连通子图占比即降至{one_year:.1f}%"]

p23 = pairs([cohost[ids.index("P23")]])
rest = {q for q in pch if cross(q)} - p23
same("P23以外的跨法域高校合作均出自单年项目", all(multi[i] == 0 for i in range(46) if pairs([cohost[i]]) & rest), True)
cx = [i for i, s in zip(ids, cohost) if len({ureg[u] for u in s}) > 1]
same("样本高校之间的跨地区共办项目中仅P23跨年", [i for i in cx if multi[ids.index(i)]], ["P23"])
claims += [f"样本高校之间的跨地区共办只有{'、'.join(cx[:-1])}与{cx[-1]}三项",
           f"已持续{w[ids.index('P23')]}年，跨地区的{sum(map(cross, pch))}对高校合作中有{sum(map(cross, p23))}对由其形成，其余{len(rest)}对均出自单年项目",
           f"经由共办相连的高校却只有{len(pch)}对"]

# ------------------------------------------------------------------ 3.2 知识转译：独立实现的固定行列总数随机化
ki, si, ut = [codes.index(c) for c in KIT], [codes.index(c) for c in SITE], np.triu_indices(10, 1)


def carrier_stats(m):
    c = m.T @ m
    k, s = m[:, ki].sum(1) > 0, m[:, si].sum(1) > 0
    return c[np.ix_(ki, si)].sum(), sum(c[a, b] for a, b in itertools.combinations(ki, 2)), (k & s).sum(), (c[ut] > 0).sum()


obs = carrier_stats(M)
rows, draws, mats = [set(np.nonzero(r)[0]) for r in M], [], []
for t in range(5000 + 4000 * 150):
    a, b = rng.integers(46, size=2)
    oa, ob = list(rows[a] - rows[b]), list(rows[b] - rows[a])
    if a != b and oa and ob:
        pool = oa + ob
        rng.shuffle(pool)
        common = rows[a] & rows[b]
        rows[a], rows[b] = common | set(pool[:len(oa)]), common | set(pool[len(oa):])
    if t >= 5000 and (t - 5000) % 150 == 0:
        m = np.zeros_like(M)
        for i, r in enumerate(rows):
            m[i, list(r)] = 1
        draws.append(carrier_stats(m))
        mats.append(m)
draws = np.array(draws)
for j, (nm, key) in enumerate((("跨组共现", R["cross"]), ("套件内部共现", R["within_kit"]), ("两组兼用", R["family"]["both"]), ("非人连边", R["linked_pairs"]))):
    check(nm + "实际", obs[j], key["obs"])
    check(nm + "随机期望", draws[:, j].mean(), key["mean"], 0.5)
check("非人连边区间下限", np.quantile(draws[:, 3], .025), R["linked_pairs"]["lo"], 1)
check("非人连边区间上限", np.quantile(draws[:, 3], .975), R["linked_pairs"]["hi"], 1)
same("跨组与套件内部偏离均达到p<0.001", (draws[:, 0] <= obs[0]).mean() < .0005 and (draws[:, 1] >= obs[1]).mean() < .0005, True)
only_k, only_s = kit * (1 - site), site * (1 - kit)
same("两组兼用项目", [i for i, a, b in zip(ids, kit, site) if a and b], ["P32", "P43", "P45"])
# 分组检验：枚举任取两组的全部方案，比较“两组兼用项目数”的标准化偏差，并以随机矩阵中的最强分组为参照
bits = (np.arange(1024)[:, None] >> np.arange(10)) & 1
users = lambda m: ((m @ bits.T) > 0).sum(0)
U, Uo = np.array([users(m) for m in mats]), users(M)
a_, b_ = np.triu_indices(1024, 1)
ok = ((a_ & b_) == 0) & (bits.sum(1)[a_] >= 2) & (bits.sum(1)[b_] >= 2)
a_, b_ = a_[ok], b_[ok]
zo, zmin = np.empty(len(a_)), np.full(len(U), np.inf)
for k_, (a, b) in enumerate(zip(a_, b_)):
    v = U[:, a] + U[:, b] - U[:, a | b]
    m1, s1 = v.mean(), v.std(ddof=1)
    zo[k_] = (Uo[a] + Uo[b] - Uo[a | b] - m1) / s1
    np.minimum(zmin, (v - m1) / s1, out=zmin)
sid = lambda cs: sum(1 << codes.index(c) for c in cs)
mine = zo[(a_ == min(sid(KIT), sid(SITE))) & (b_ == max(sid(KIT), sid(SITE)))][0]
check("任取两组的方案数", len(a_), R["blind"]["n"])
same("分组偏离程度居前两位", bool((zo < mine - 1e-9).sum() <= 1 and R["blind"]["rank"] <= 2), True)
check("分组检验p值", (zmin <= mine + 1e-9).mean(), R["blind"]["p"], .01)


def both_within(block, n=4000, thin=80):                      # 只在同类高校内部随机重排
    rr, out = [set(np.nonzero(r)[0]) for r in M[block]], []
    for t in range(4000 + n * thin):
        a, b = rng.integers(len(rr), size=2)
        oa, ob = list(rr[a] - rr[b]), list(rr[b] - rr[a])
        if a != b and oa and ob:
            pool = oa + ob
            rng.shuffle(pool)
            cm = rr[a] & rr[b]
            rr[a], rr[b] = cm | set(pool[:len(oa)]), cm | set(pool[len(oa):])
        if t >= 4000 and (t - 4000) % thin == 0:
            out.append(sum(bool(r & set(ki)) and bool(r & set(si)) for r in rr))
    return np.array(out)


bw = both_within(utype == "理工") + both_within(utype == "综合")
check("同类高校内部随机的兼用期望", bw.mean(), R["both_same_type"]["mean"], .3)
same("同类高校内部随机仍达到p<0.001", bool((bw <= obs[2]).mean() < .002 and R["both_same_type"]["p"] < .001), True)
claims += [f"不计通用类，{only_k.sum()}项只用器材类，{only_s.sum()}项只用设施类，两类兼用的仅{obs[2]}项，随机期望为{R['family']['both']['mean']:.1f}项",
           f"两类载体在同一项目中共现{obs[0]}次，随机期望为{R['cross']['mean']:.1f}次",
           f"任取两组、每组至少两类的全部{len(a_)}种方案，该分组兼用偏少的程度居前两位；在随机矩阵中重复这一挑选，有{100 * R['blind']['p']:.1f}%能找到同等强度的分组，即{pv(R['blind']['p'])}",
           f"理工科特色高校{(utype == '理工').sum()}项中有{kit[utype == '理工'].sum()}项使用器材类，综合性高校{(utype == '综合').sum()}项中有{site[utype == '综合'].sum()}项使用设施类；只在同类高校内部随机重排时，兼用项目的期望仍有{R['both_same_type']['mean']:.1f}项，{pv(R['both_same_type']['p'])}",
           f"密度为{net['nonhuman']['m'] / 45:.3f}，即45对载体中有{obs[3]}对曾出现在同一项目中", f"约{R['linked_pairs']['mean']:.0f}对共现，95%区间为{R['linked_pairs']['lo']:.0f}至{R['linked_pairs']['hi']:.0f}对，实际的{obs[3]}对",
           f"兼用两类载体的项目只有{obs[2]}项",
           f"未获资助的项目中，只用设施类的{S(only_s, 1 - fund)}项有{S(multi, only_s, 1 - fund)}项跨年开展，只用器材类的{S(only_k, 1 - fund)}项有{S(multi, only_k, 1 - fund)}项",
           f"只用器材类而获得资助的{S(only_k, fund)}项有{S(multi, only_k, fund)}项跨年开展"]
n5, n6 = use(["N05"]), use(["N06"])
same("N06项目全部跨年、N05项目占比与其他项目相当", bool(multi[n6 == 1].all() and abs(multi[n5 == 1].mean() - multi[n5 == 0].mean()) < .01), True)
claims += [f"海洋设施N06的{n6.sum()}项全部跨年，航天设施N05的{n5.sum()}项有{S(multi, n5)}项，占比与其他项目相当"]
uf = (fund == 0) & (kit + site == 1)
claims += [f"分组检验未达到显著水平，{pv(strat_p(site[uf], multi[uf], strata[uf]))}"]

# ------------------------------------------------------------------ 4.1 网络连通的来源与项目持续
null = np.array([eff(proj(np.hstack([A, M[rng.permutation(46)]]), w)) for _ in range(2000)])
gain = net["full"]["effw"] / R["rewire"]["eff"]["mean"] - 1
check("随机搭配效率均值", null.mean(), R["rewire"]["eff"]["mean"], .005)
check("随机搭配p值", 2 * ((null >= net["full"]["effw"]).sum() + 1) / 2001, R["rewire"]["eff"]["p"], .004)
rejoin = [c for j, c in enumerate(codes) if comps(proj(np.hstack([A, M[:, [j]]]), w))[1] == 1]
own = np.array([[M[i, j] * (P[i]["university"] == u) for j in range(10) for u in unis] for i in range(46)])
Wo = proj(np.hstack([A, own[:, own.sum(0) > 0]]), w)
lo, co_ = comps(Wo)
nuni = lambda x: len({P[i]["university"] for i in range(46) if x[i]})          # 使用范围：牵头项目中使用过该类行动者的高校数
diff = lambda x: 100 * (multi[x == 1].mean() - multi[x == 0].mean())
g4 = ["N02", "N04", "N08", "N10"]
same("四类载体使用高校数相同", {nuni(use([c])) for c in g4}, {int(g["unis"]) for g in R["cp_generic"]})
same("四类载体与持续无显著关系且差异在10个百分点以内", all(strat_p(use([c]), multi, strata) > .05 and abs(diff(use([c]))) < 10 for c in g4), True)
names = humans + codes
bf, cn = betweenness(Wf), constraint(Wf.astype(float))
same("完整网络中介中心性前三", {names[i] for i in np.argsort(-bf)[:3]}, set(GEN))
same("完整网络限制度最低三个", {names[i] for i in np.argsort(cn)[:3]}, set(GEN))
psite = strat_p(site, multi, strata)
claims += [f"得到由{net['full']['n']}个节点、{net['full']['m']}条连边组成的人—物协同网络，简称完整网络",
           f"去除非人行动者后最大连通子图占比降至{net['human']['lcc']:.1f}%，平均通达水平由{net['full']['effw']:.3f}降至{net['human']['effw']:.3f}",
           f"单独加入{'、'.join(rejoin)}中的任意一类", f"网络重新回到{co_}个分支，最大连通子图占{100 * lo / len(Wo):.1f}%",
           f"实际平均通达水平比随机均值{R['rewire']['eff']['mean']:.3f}高{100 * gain:.1f}%，{pv(R['rewire']['eff']['p'])}",
           f"N02、N04、N08、N10四类载体各有{nuni(use(['N10']))}所高校使用",
           f"经费资助涉及{nuni(fund)}所高校，跨年占比高出{diff(fund):.1f}个百分点；设施类载体涉及{nuni(site)}所，高出{diff(site):.1f}个百分点；有经费或专用设施的项目涉及{nuni(anchor)}所，比两者皆无的项目高出{diff(anchor):.1f}个百分点，{pv(strat_p(anchor, multi, strata))}"]

# ------------------------------------------------------------------ 4.2 经费资助、专用设施与项目持续
G = {"无": (1 - fund) * (1 - site), "经费": fund * (1 - site), "设施": site * (1 - fund), "双": fund * site}
pa = strat_p(anchor, multi, strata)
one = (anchor == 1) & (fund + site == 1)
two = fund + site == 2
same("两者兼有与只具备一类条件的跨年占比相差不足1个百分点", bool(abs(multi[two].mean() - multi[one].mean()) < .01), True)
uni = np.array([p["university"] for p in P])
loo_p = [strat_p(anchor[uni != u], multi[uni != u], strata[uni != u]) for u in unis]
same("逐一剔除高校后方向不变", all(multi[(uni != u) & (anchor == 1)].mean() > multi[(uni != u) & (anchor == 0)].mean() for u in unis), True)
sens = {r["check"]: float(r["strat"]) for r in load(S34 / "anchor_sensitivity.csv")}
defs = []
for nm, cs in (("N05、N06", ["N05", "N06"]), ("N05、N06、N07", ["N05", "N06", "N07"]), ("N05、N06、N07、N09与N08", SITE + ["N08"])):
    defs.append(strat_p(((fund + use(cs)) > 0).astype(int), multi, strata))
    check("改变设施界定 " + nm, defs[-1], sens["设施范围 " + nm])
before = np.array([int(f["multi_before"]) for f in FU])
check("校正前编码", strat_p(anchor, before, strata), sens["校正前编码"])
check("仅看经费资助", pf, sens["仅看经费资助"])
check("仅看专用设施", psite, sens["仅看专用设施"])
# 多重比较：层内随机重排跨年标记，比较最小p值


def p_table(x):
    null = [1.0]
    for s in sorted(set(strata)):
        i = strata == s
        N, K, m = int(i.sum()), int(multi[i].sum()), int(x[i].sum())
        null = np.convolve(null, [math.comb(K, t) * math.comb(N - K, m - t) / math.comb(N, m) if t <= K and m - t <= N - K else 0.0 for t in range(m + 1)])
    s = np.arange(len(null))
    e = float((s * null).sum())
    return np.array([null[np.abs(s - e) >= abs(v - e) - 1e-9].sum() for v in s])


ten = [fund, *[hasr(k) for k in roles], kit, site, use(["N02", "N08", "N10"])]
everyx = np.array(ten + [((a + b) > 0).astype(int) for a, b in itertools.combinations(ten, 2)])
perm = np.empty((46, 20000), int)
for s in set(strata):
    i = np.nonzero(strata == s)[0]
    perm[i] = multi[i][np.argsort(rng.random((len(i), 20000)), axis=0)]
adjp = lambda Xs: float((np.min([p_table(x)[x @ perm] for x in Xs], axis=0) <= pa + 1e-9).mean())
same("全部单项与两两组合中经费或设施的p值最小", bool(min(p_table(x)[int(x @ multi)] for x in everyx) >= pa - 1e-9), True)
check("单项与两两组合数", len(everyx), R["adj"]["n_all"])
check("三次检验校正后的p值", adjp([fund, site, anchor]), R["adj"]["p3"], .008)
check("全部组合校正后的p值", adjp(everyx), R["adj"]["p_all"], .02)
same("后续核查表与编码表一致", [int(f["duration_after"]) for f in FU] == list(w) and [f["years_after"] for f in FU] == [p["years"] for p in P], True)
claims += [f"两者皆无的{G['无'].sum()}项仅有{S(multi, G['无'])}项跨年开展，占{pc(S(multi, G['无']) / G['无'].sum())}；仅有经费资助的{G['经费'].sum()}项有{S(multi, G['经费'])}项，仅有专用设施的{G['设施'].sum()}项有{S(multi, G['设施'])}项，两者兼有的{G['双'].sum()}项有{S(multi, G['双'])}项",
           f"两者兼有的仅{G['双'].sum()}项，跨年占比与只具备一类条件的项目接近",
           f"p值为{pf:.3f}与{psite:.3f}；合并考察后，两类条件至少具备其一的{anchor.sum()}项，以下称有依托项目，有{S(multi, anchor)}项跨年开展，占{pc(S(multi, anchor) / anchor.sum())}，分组检验{pv(pa)}",
           f"按上述三次检验作多重比较校正后{pv(R['adj']['p3'])}，若把{len(roles) + 1}类合作方与3组载体的单项及两两组合共{len(everyx)}种都计入，校正后{pv(R['adj']['p_all'])}",
           f"逐一剔除单所高校后方向不变，p值在{min(loo_p):.3f}至{max(loo_p):.3f}之间；改变设施范围定义后，p值在{min(defs):.3f}至{max(defs):.3f}之间"]
rate = lambda g, a: multi[(region == g) & (anchor == a)].mean()
cov = {g: anchor[region == g].mean() for g in ("广东", "香港")}
gap = multi[region == "香港"].mean() - multi[region == "广东"].mean()
comp = (cov["香港"] - cov["广东"]) * ((rate("广东", 1) + rate("香港", 1)) / 2 - (rate("广东", 0) + rate("香港", 0)) / 2)
cnt = lambda g, a: int(((region == g) & (anchor == a)).sum())
gdn = int(multi[(region == "广东") & (anchor == 0)].sum())
same("广东有锚项目全部跨年", rate("广东", 1), 1.0)
up = (before == 0) & (multi == 1)
fd, na = np.array([f["status_2026"] == "found" for f in FU]), np.array([f["status_2026"] != "not_accessible" for f in FU])
fa, fn = (int((fd & (anchor == 1)).sum()), int((na & (anchor == 1)).sum())), (int((fd & (anchor == 0)).sum()), int((na & (anchor == 0)).sum()))
pfu = stats.fisher_exact([[fa[0], fa[1] - fa[0]], [fn[0], fn[1] - fn[0]]])[1]
same("回查时无法访问的项目即中山大学全部项目", [i for i, a in zip(ids, na) if not a], [p["id"] for p in P if p["university"] == "中山大学"])
claims += [f"香港项目的跨年占比较广东高{100 * gap:.1f}个百分点，将这一差距拆分为有依托项目占比差异与同组内跨年比例差异两部分后，前者对应{100 * comp:.1f}个百分点：香港{(region == '香港').sum()}项中有{cnt('香港', 1)}项有依托，广东{(region == '广东').sum()}项中仅有{cnt('广东', 1)}项",
           f"广东有依托的{cnt('广东', 1)}项全部跨年开展，无依托的{cnt('广东', 0)}项仅{gdn}项",
           f"据此校正了{(before != multi).sum()}个项目的年份编码",
           f"由单年改为跨年的{up.sum()}个项目中有{(up & (anchor == 0)).sum()}个属于无依托项目，无依托项目的跨年占比由{pc(before[anchor == 0].mean())}升至{pc(multi[anchor == 0].mean())}，有依托项目保持{pc(multi[anchor == 1].mean())}，检验的p值由{strat_p(anchor, before, strata):.3f}升至{pa:.3f}",
           f"中山大学网站回查时无法访问，其余{na.sum()}项中，有依托项目{fa[1]}项有{fa[0]}项查到2026年续办记录，无依托项目{fn[1]}项有{fn[0]}项，方向一致但未达到显著水平，{pv(pfu)}"]

# ------------------------------------------------------------------ 4.3 合作错配与脆弱环节
prof = np.array([M[uni == u].sum(0) for u in unis], float)
nz = prof / np.linalg.norm(prof, axis=1, keepdims=True)
cs, iu = nz @ nz.T, np.triu_indices(11, 1)
linked = {tuple(sorted(q)) for q in ps | pch}
tie = np.array([[int(tuple(sorted((a, b))) in linked) for b in unis] for a in unis])
r0 = np.corrcoef(cs[iu], tie[iu])[0, 1]
qap = []
for _ in range(10000):
    s = rng.permutation(11)
    qap.append(np.corrcoef(cs[np.ix_(s, s)][iu], tie[iu])[0, 1])
check("相似度与合作相关", r0, R["qap"]["r"])
check("QAP p值", (np.abs(qap) >= abs(r0)).mean(), R["qap"]["p"], .015)
top = np.argsort(-cs[iu], kind="stable")[:math.ceil(55 / 4)]
un = [(unis[iu[0][k]], unis[iu[1][k]]) for k in top if not tie[iu][k]]
c2 = lambda a, b: cs[unis.index(a), unis.index(b)]
um = sum("澳门大学" in q for q in un)
same("澳门大学相关配对均跨法域", all(cross(q) for q in un if "澳门大学" in q), True)
g = lambda u: set(np.nonzero(prof[unis.index(u)])[0])
same("广工与华工载体类别一致且无合作", (g("广东工业大学") == g("华南理工大学"), tie[unis.index("广东工业大学"), unis.index("华南理工大学")]), (True, 0))
same("港中大与澳大无直接联系", tie[unis.index("香港中文大学"), unis.index("澳门大学")], 0)
claims += [f"把共办项目或共有校外机构都计为合作，共{len(linked)}对", f"居前四分之一的{len(top)}个配对中只有{len(top) - len(un)}对存在合作，相近程度与合作关系的相关系数为{r0:.2f}，对校际矩阵作1万次行列同步随机重排检验结果为{pv(R['qap']['p'])}",
           f"香港中文大学与澳门大学的相近程度达{c2('香港中文大学', '澳门大学'):.2f}", f"香港科技大学与中山大学的相近程度仅为{c2('香港科技大学', '中山大学'):.2f}",
           f"在载体最相近而尚无合作的{len(un)}个配对中，{sum(map(cross, un))}对跨越粤港澳地区，其中{um}对涉及澳门大学"]
cat = {h["actor"]: h["actor_category"] for h in H}
fin = [a for a in ext if cat[a] == "金融与公益资助机构"]
ven = [a for a in ext if cat[a] in ("科普场馆与公共文化机构", "行业与教育社团")]
keep = lambda drop: [i for i, a in enumerate(humans) if a not in drop]
sub = lambda s: proj(A[s][:, A[s].sum(0) > 0], w[s])
Wc = Wh.copy()
Wc[:11, :11] = 0
k23 = np.array([i != "P23" for i in ids])
scen = {"完整人—物网络": Wf, "去除非人行动者": Wh, "去除人类行动者": Wn,
        "完整网络移除N10、N08、N02": proj(np.hstack([A, M[:, [j for j, c in enumerate(codes) if c not in GEN]]]), w),
        "人网移除6家金融与公益机构": proj(A[:, keep(fin)], w), "人网移除19家场馆与社团": proj(A[:, keep(ven)], w), "人网切断高校间直接共办": Wc,
        "人网移除P23一个项目": proj(A[k23], w[k23]), "单年项目人网": sub(multi == 0), "多年项目人网": sub(multi == 1)}
same("金融与公益机构数、场馆与社团数", (len(fin), len(ven)), (6, 19))
same("金融与公益机构均为银行或基金", all("银行" in a or "基金" in a for a in fin), True)
row = {}
for k, W in scen.items():
    lcc, nc = comps(W)
    row[k] = [f"{len(W)} / {int((W > 0).sum() / 2)}", f"{int(W.sum() / 2)}", f"{100 * lcc / len(W):.1f}", f"{nc}", f"{eff(W):.3f}"]
    check("情景效率 " + k, eff(W), SCEN[k]["effw"])
T4 = build_all_tables()["T4"]["rows"]
for k, r in zip(scen, T4):
    same("表4 " + r[0], [re.sub(r"\s*/\s*", " / ", c) for c in r[1:6]], row[k])
e_ = lambda k: eff(scen[k])
split = lambda s: 100 * comps(sub(s))[0] / (A[s].sum(0) > 0).sum()
sm, ss = split(multi == 1), split(multi == 0)
dr = []
for _ in range(6000):
    s = np.zeros(46, bool)
    s[rng.choice(46, int((multi == 0).sum()), replace=False)] = True
    dr.append(split(~s) - split(s))
dr = np.array(dr)
check("单年与多年子网差距p值", (np.abs(dr - dr.mean()) >= abs(sm - ss - dr.mean())).mean(), R["split"]["p"], .035)
# 跨法域连边的定义沿用原始边表 edges_full.csv
idx = {a: i for i, a in enumerate(humans)}
Xm = np.zeros((59, 59))
for e in load(BASE / "data" / "network_analysis" / "edges_full.csv"):
    if e["source"] in idx and e["target"] in idx:
        Xm[idx[e["source"]], idx[e["target"]]] = Xm[idx[e["target"]], idx[e["source"]]] = int(e["cross_jurisdiction"])
share = lambda v: 100 * (proj(A, v) * Xm).sum() / proj(A, v).sum()
ce, cw = 100 * Xm.sum() / (Wh > 0).sum(), share(w)
sr = np.array([share(rng.permutation(w)) for _ in range(5000)])
check("跨法域权重占比p值", (np.abs(sr - sr.mean()) >= abs(cw - sr.mean())).mean(), R["crossw"]["p"], .03)
claims += [f"移除通用类载体后，完整网络的平均通达水平下降{100 * (1 - e_('完整网络移除N10、N08、N02') / e_('完整人—物网络')):.1f}%，仍保持连通；移除银行与慈善基金等{len(fin)}家金融与公益机构后，人类网络的分支由{row['去除非人行动者'][3]}个增至{row['人网移除6家金融与公益机构'][3]}个",
           f"移除P23后增至{row['人网移除P23一个项目'][3]}个，平均通达水平下降{100 * (1 - e_('人网移除P23一个项目') / e_('去除非人行动者')):.1f}%",
           f"前者的最大连通子图占比为{sm:.1f}%，高于单年项目的{ss:.1f}%，但随机拆分样本时也常出现同等差距，{pv(R['split']['p'])}",
           f"跨地区连边占条数的{ce:.1f}%、占持续边权的{cw:.1f}%，差异处于随机波动范围，{pv(R['crossw']['p'])}"]

# ------------------------------------------------------------------ 正文逐句核对
sec, text = None, ""
for b in BLOCKS:
    if b["type"] == "section":
        sec = b["num"]
    if sec in ("3", "4") and b["type"] == "para":
        text += b["text"]
text = re.sub(r"\[@[^\]]+\]", "", text)
missing = [c for c in claims if c not in text]
print(f"数值比对通过 {n_ok} 项，正文语句核对 {len(claims) - len(missing)}/{len(claims)} 句一致")
for f in fails:
    print("数值不符：", f)
for c in missing:
    print("正文未找到：", c)
print("全部复核一致" if not (fails or missing) else "存在不一致，请检查")
sys.exit(1 if fails or missing else 0)
