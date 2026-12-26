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
from manuscript_content import BLOCKS
from manuscript_refs_and_tables import build_all_tables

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
table_claims = []
prose_claims = []

F = np.hstack([A, M])
Wf, Wh, Wn = proj(F, w), proj(A, w), proj(M, w)
net = {}
for nm, W in (("full", Wf), ("human", Wh), ("nonhuman", Wn)):
    lcc, nc = comps(W)
    net[nm] = dict(n=len(W), m=int((W > 0).sum() / 2), lcc=100 * lcc / len(W), comp=nc, effw=eff(W))
    for a, b in (("n", "n"), ("m", "m"), ("lcc", "lcc_pct"), ("comp", "comp"), ("effw", "effw")):
        check(f"{nm} {b}", net[nm][a], R[nm][b])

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
table_claims += [
    f"{len(ext)}家校外机构",
    f"其中{one_prj}家仅涉1项、{len(again)}家重复参与、{len(shared)}家服务同地区两所高校",
]
prose_claims += [
    "中国银行香港、深圳市科学技术协会、澳门中华教育会和澳门天主教学校联会",
    "样本高校之间的跨地区直接联结全部依托少数跨法域共办项目建立",
]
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
table_claims += [
    f"{(np_ > 0).sum()}项合作项目的外部伙伴数与持续年数Spearman相关系数{rho[0]:.2f}，{pv(rho[1])}",
    f"香港{fr['香港'][0]}/{fr['香港'][1]}、澳门{fr['澳门'][0]}/{fr['澳门'][1]}、广东{fr['广东'][0]}/{fr['广东'][1]}",
]
prose_claims += [
    "单一合作方类别均难以独立解释项目为何能够跨年开展",
    "但经地区与高校类型分层控制后该差距在统计上不显著，合作项目的外部伙伴数量与持续实施年数之间同样表现为统计上不显著",
    "广东高校的公开项目中仅有“中山大学”号科考船研学P23获得教育部交流计划专项资助",
]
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
table_claims += [
    f"{net['human']['lcc']:.1f}",
    f"{loo['P23'][0]:.1f}",
    f"{one_year:.1f}",
    f"其中{zero}项退出不改变连通占比",
]
prose_claims += [
    "唯独移除“中山大学”号科考船研学P23后，人类行动者网络的最大连通范围大幅收缩，连通分支成倍增加，加权全局效率同步锐减",
    "即便仅去掉香港科技大学在2024年参加P23的一次单年度联系，人类行动者网络的整体连通范围就会明显回落",
]

p23 = pairs([cohost[ids.index("P23")]])
rest = {q for q in pch if cross(q)} - p23
same("P23以外的跨法域高校合作均出自单年项目", all(multi[i] == 0 for i in range(46) if pairs([cohost[i]]) & rest), True)
cx = [i for i, s in zip(ids, cohost) if len({ureg[u] for u in s}) > 1]
same("样本高校之间的跨地区共办项目中仅P23跨年", [i for i in cx if multi[ids.index(i)]], ["P23"])
prose_claims += [
    f"全部集中在{'、'.join(cx[:-1])}与{cx[-1]}三个项目之中",
    "唯独P23同时具备专项经费资助、专用科研设施与跨地区多校共办三项条件并实现多年续办",
]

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
for j, (nm, key) in enumerate((("跨组同时出现", R["cross"]), ("套件内部同时出现", R["within_kit"]), ("两组同时使用", R["family"]["both"]), ("非人连边", R["linked_pairs"]))):
    check(nm + "实际", obs[j], key["obs"])
    check(nm + "零模型期望", draws[:, j].mean(), key["mean"], 0.5)
check("非人连边区间下限", np.quantile(draws[:, 3], .025), R["linked_pairs"]["lo"], 1)
check("非人连边区间上限", np.quantile(draws[:, 3], .975), R["linked_pairs"]["hi"], 1)
same("跨组与套件内部偏离均达到p<0.001", (draws[:, 0] <= obs[0]).mean() < .0005 and (draws[:, 1] >= obs[1]).mean() < .0005, True)
only_k, only_s = kit * (1 - site), site * (1 - kit)
same("两组同时使用项目", [i for i, a, b in zip(ids, kit, site) if a and b], ["P32", "P43", "P45"])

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

def both_within(block, n=4000, thin=80):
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
check("同类高校内部随机的同时使用期望", bw.mean(), R["both_same_type"]["mean"], .3)
same("同类高校内部随机仍达到p<0.001", bool((bw <= obs[2]).mean() < .002 and R["both_same_type"]["p"] < .001), True)
n5, n6 = use(["N05"]), use(["N06"])
same("N06项目全部跨年、N05项目占比与其他项目相当", bool(multi[n6 == 1].all() and abs(multi[n5 == 1].mean() - multi[n5 == 0].mean()) < .01), True)
uf = (fund == 0) & (kit + site == 1)
table_claims += [
    f"网络密度{net['nonhuman']['m'] / 45:.3f}，45对中{obs[3]}对曾同项出现",
    f"零模型期望{R['linked_pairs']['mean']:.1f}对、95%区间{int(R['linked_pairs']['lo'])}至{int(R['linked_pairs']['hi'])}对",
    f"器材类与设施类跨组同时出现仅{obs[0]}次、零模型期望{R['cross']['mean']:.1f}次",
    f"器材类内部同时出现{obs[1]}次、零模型期望{R['within_kit']['mean']:.1f}次",
    f"全部{len(a_)}种方案中，器材类与设施类的分离偏离居第{R['blind']['rank']}位，z={R['blind']['z']:.2f}，多重校正后{pv(R['blind']['p'])}",
    f"理工科特色高校{(utype == '理工').sum()}项中{kit[utype == '理工'].sum()}项用器材类，综合性高校{(utype == '综合').sum()}项中{site[utype == '综合'].sum()}项用设施类",
    f"未获资助项目中仅用设施类{S(only_s, 1 - fund)}项有{S(multi, only_s, 1 - fund)}项跨年、仅用器材类{S(only_k, 1 - fund)}项有{S(multi, only_k, 1 - fund)}项跨年，分组检验{pv(strat_p(site[uf], multi[uf], strata[uf]))}",
    f"获资助且仅用器材类{S(only_k, fund)}项有{S(multi, only_k, fund)}项跨年，设施类内部N06共{n6.sum()}项全部跨年、N05共{n5.sum()}项有{S(multi, n5)}项跨年",
]
prose_claims += [
    "同时使用两类的仅有香港大学P32以及澳门大学P43、P45三个项目",
    "即便在同类型高校内部随机重排载体配置，同时使用两类的实际项目数仍然显著低于随机期望",
    "实际存在联系的载体对数低于随机期望均值，恰处在随机波动区间的下限",
    "同地区同高校类型的精确分组检验显示这一差距在统计上不显著",
]

null = np.array([eff(proj(np.hstack([A, M[rng.permutation(46)]]), w)) for _ in range(2000)])
gain = net["full"]["effw"] / R["rewire"]["eff"]["mean"] - 1
check("随机搭配效率均值", null.mean(), R["rewire"]["eff"]["mean"], .005)
check("随机搭配p值", 2 * ((null >= net["full"]["effw"]).sum() + 1) / 2001, R["rewire"]["eff"]["p"], .004)
rejoin = [c for j, c in enumerate(codes) if comps(proj(np.hstack([A, M[:, [j]]]), w))[1] == 1]
own = np.array([[M[i, j] * (P[i]["university"] == u) for j in range(10) for u in unis] for i in range(46)])
Wo = proj(np.hstack([A, own[:, own.sum(0) > 0]]), w)
lo, co_ = comps(Wo)
nuni = lambda x: len({P[i]["university"] for i in range(46) if x[i]})
diff = lambda x: 100 * (multi[x == 1].mean() - multi[x == 0].mean())
g4 = ["N02", "N04", "N08", "N10"]
same("四类载体使用高校数相同", {nuni(use([c])) for c in g4}, {int(g["unis"]) for g in R["cp_generic"]})
same("四类载体与持续无显著关系且差异在10个百分点以内", all(strat_p(use([c]), multi, strata) > .05 and abs(diff(use([c]))) < 10 for c in g4), True)
names = humans + codes
bf, cn = betweenness(Wf), constraint(Wf.astype(float))
same("完整网络中介中心性前三", {names[i] for i in np.argsort(-bf)[:3]}, set(GEN))
same("完整网络限制度最低三个", {names[i] for i in np.argsort(cn)[:3]}, set(GEN))
psite = strat_p(site, multi, strata)
table_claims += [
    f"完整网络平均节点强度{Wf.sum(1).mean():.2f}",
    f"去非人后平均节点强度{Wh.sum(1).mean():.2f}",
    f"{100 * lo / len(Wo):.1f}",
    f"实际加权全局效率高于零模型均值{100 * gain:.1f}%，{pv(R['rewire']['eff']['p'])}",
    f"有依托与无依托项目跨年占比差为{diff(anchor):.1f}个百分点",
]
prose_claims += [
    f"单独引入{'、'.join(rejoin)}中的任意一类即可将全部分支连接在一起",
    "完整网络的实际加权全局效率显著高于随机重分配载体的零模型均值",
    "N02、N04、N08、N10四类载体在高校中普及范围最广",
    "有依托项目的跨年开展比例显著高于无依托项目",
]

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
table_claims += [
    f"{S(multi, anchor)}/{anchor.sum()}",
    f"{100 * S(multi, anchor) / anchor.sum():.1f}",
    f"{S(multi, G['无'])}/{G['无'].sum()}",
    f"{100 * S(multi, G['无']) / G['无'].sum():.1f}",
    f"p={pa:.3f}",
    f"p={pf:.3f}",
    f"p={psite:.3f}",
    f"3次主检验多重比较校正后{pv(R['adj']['p3'])}，全部{len(everyx)}种单项与两两组合校正后{pv(R['adj']['p_all'])}",
    f"p值区间为{min(loo_p):.3f}至{max(loo_p):.3f}",
]
prose_claims += [
    "两者在同地区同高校类型精确分组检验中达到统计显著水平",
    "单独检验经费资助或单独检验专用设施均未达到统计显著水平",
    "围绕三项核心假设进行多重比较校正后结果仍保持统计显著",
]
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
table_claims += [
    f"香港跨年占比较广东高{100 * gap:.1f}个百分点，其中{100 * comp:.1f}个百分点对应有依托项目占比差异",
    f"2026年12月回查官网校正{(before != multi).sum()}项年份编码",
    f"p={strat_p(anchor, before, strata):.3f}",
    f"可访问官网的{na.sum()}项中有依托与无依托查到2026年续办记录的比例为{fa[0]}/{fa[1]}与{fn[0]}/{fn[1]}，精确检验{pv(pfu)}",
]
prose_claims += [
    "香港与广东在项目跨年持续比例上的明显差距，绝大部分对应两地有依托项目占比的悬殊差异",
    "广东具备依托条件的项目均实现了跨年度持续开展",
    "组间显著性虽较校正前有所减弱，但仍保持统计显著",
]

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
table_claims += [
    f"高校载体相近度居前四分之一的{len(top)}对中仅{len(top) - len(un)}对合作，1万次QAP矩阵重排相关系数{r0:.2f}，{pv(R['qap']['p'])}",
    f"其中港中大与澳大相近度{c2('香港中文大学', '澳门大学'):.2f}、港科大与中大{c2('香港科技大学', '中山大学'):.2f}",
    f"{len(un)}对相近未合作配对中{sum(map(cross, un))}对跨区、{um}对涉澳门大学",
]
prose_claims += [
    "按载体配置向量计算的高校相近度与实际合作关系在矩阵行列同步重排检验中表现为统计上不显著",
    "香港中文大学与澳门大学的载体配置高度相近",
    "香港科技大学与中山大学的载体配置差异悬殊",
]
cat = {h["actor"]: h["actor_category"] for h in H}
fin = [a for a in ext if cat[a] == "金融与公益资助机构"]
ven = [a for a in ext if cat[a] in ("科普场馆与公共文化机构", "行业与教育社团")]
keep = lambda drop: [i for i, a in enumerate(humans) if a not in drop]
sub = lambda s: proj(A[s][:, A[s].sum(0) > 0], w[s])
Wc = Wh.copy()
Wc[:11, :11] = 0
k23 = np.array([i != "P23" for i in ids])
scen = {"完整协同网络": Wf, "去除非人行动者": Wh, "去除人类行动者": Wn,
        "完整网络移除N10、N08、N02": proj(np.hstack([A, M[:, [j for j, c in enumerate(codes) if c not in GEN]]]), w),
        "人网移除6家金融与公益机构": proj(A[:, keep(fin)], w), "人网移除19家场馆与社团": proj(A[:, keep(ven)], w), "人网切断高校间直接共办": Wc,
        "人网移除P23一个项目": proj(A[k23], w[k23]), "单年项目人网": sub(multi == 0), "多年项目人网": sub(multi == 1),
        "按使用高校拆分自有载体节点": Wo}
same("金融与公益机构数、场馆与社团数", (len(fin), len(ven)), (6, 19))
same("金融与公益机构均为银行或基金", all("银行" in a or "基金" in a for a in fin), True)
row = {}
for k, W in scen.items():
    lcc, nc = comps(W)
    dens_k = (W > 0).sum() / (len(W) * (len(W) - 1))
    row[k] = [f"{len(W)} / {int((W > 0).sum() / 2)}", f"{int(W.sum() / 2)}", f"{dens_k:.3f}", f"{100 * lcc / len(W):.1f}", f"{nc}", f"{eff(W):.3f}"]
    if k in SCEN:
        check("情景效率 " + k, eff(W), SCEN[k]["effw"])
    else:
        check("情景效率 " + k, eff(W), R["own"]["effw"])
ALL_TABLES = build_all_tables()
T4 = ALL_TABLES["T4"]["rows"]
for k, r in zip(scen, T4):
    same("表10 " + r[0], [re.sub(r"\s*/\s*", " / ", c) for c in r[1:7]], row[k])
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

idx = {a: i for i, a in enumerate(humans)}
Xm = np.zeros((59, 59))
for e in load(BASE / "data" / "network_analysis" / "edges_full.csv"):
    if e["source"] in idx and e["target"] in idx:
        Xm[idx[e["source"]], idx[e["target"]]] = Xm[idx[e["target"]], idx[e["source"]]] = int(e["cross_jurisdiction"])
share = lambda v: 100 * (proj(A, v) * Xm).sum() / proj(A, v).sum()
ce, cw = 100 * Xm.sum() / (Wh > 0).sum(), share(w)
sr = np.array([share(rng.permutation(w)) for _ in range(5000)])
check("跨法域权重占比p值", (np.abs(sr - sr.mean()) >= abs(cw - sr.mean())).mean(), R["crossw"]["p"], .03)
table_claims += [
    f"移除通用类载体后全局效率降{100 * (1 - e_('完整网络移除N10、N08、N02') / e_('完整协同网络')):.1f}%，人网移除P23后降{100 * (1 - e_('人网移除P23一个项目') / e_('去除非人行动者')):.1f}%",
    f"跨年与单年子网最大连通差随机拆分{pv(R['split']['p'])}，跨地区联系权重占比{cw:.1f}%对条数占比{ce:.1f}%重排{pv(R['crossw']['p'])}",
]
prose_claims += [
    "仅移除P23一个项目就导致人类行动者网络连通分支成倍增加、加权全局效率损失近半",
    "这两项表层差异在随机拆分与权重重排检验中均表现为统计上不显著",
]

sec, text = None, ""
for b in BLOCKS:
    if b["type"] == "section":
        sec = b["num"]
    if sec in ("3", "4") and b["type"] == "para":
        text += b["text"]
text = re.sub(r"\[@[^\]]+\]", "", text)
table_blob = "\n".join(
    " ".join(str(c) for r in ALL_TABLES[k]["rows"] for c in r) + " " + str(ALL_TABLES[k].get("note", ""))
    for k in ("T_CARRIER_MAT", "T_CARRIER_FAM", "T_ROLE", "T_KEYSTONE", "T4", "T_ANCHOR")
)
missing_t = [c for c in table_claims if c not in table_blob]
missing_p = [c for c in prose_claims if c not in text]
leaks = re.findall(r"\d+\.\d+|\d+\s*[%％]|百分点|(?<![A-Za-z])p\s*[=<]|(?<![A-Za-z])p值", text)
print(
    f"数值比对通过 {n_ok} 项，表格数值核对 {len(table_claims) - len(missing_t)}/{len(table_claims)} 项一致，"
    f"正文判断核对 {len(prose_claims) - len(missing_p)}/{len(prose_claims)} 句一致，正文数值泄露 {len(leaks)} 处"
)
for f in fails:
    print("数值不符：", f)
for c in missing_t:
    print("表格未找到：", c)
for c in missing_p:
    print("正文未找到：", c)
for lk in leaks:
    print("正文泄露数值：", lk)
print("全部复核一致" if not (fails or missing_t or missing_p or leaks) else "存在不一致，请检查")
sys.exit(1 if (fails or missing_t or missing_p or leaks) else 0)
