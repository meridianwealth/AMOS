"""F208 / CL-729 fresh four steps, step 1: each index option broken on the store, with the one test
the first note could not run, a FORWARD one (research/R-CL729-fresh-four-steps.md section 1).

Read-only; prints JSON. argv: bg_progress.jsonl (a copy), universe snapshot json, cut timestamp.

The cut is chosen a priori: the moment the first note's step-1 store copy was taken (2026-11-17
about 11:25Z, research/R-CL729-index-terms.md section 13.1). Every attempt in file order before the
first row stamped at or after the cut is the FIT side; every attempt after it is the FORWARD side.
Rows written before stamps existed carry no "t" and sit wholly on the fit side by file order.

F1  the forward side's size: attempts, hits, judged passes, per class.
F2  calibration: each option's expected forward passes (Poisson sum of its predicted per-attempt
    rate), and P(observed | option). Options: no depletion, D = 24, D = 300, each as a per-patch
    v0 profiled on the fit side (Appendix A's model), and the class-mean and fh rates.
F3  the forward ranking test: the Spearman of each option's fit-side patch score with the forward
    side's hit yield, and with the forward pass count where any exist.
F4  the judged pass rate on each side of the SAME a-priori cut, family-adjusted: the passes the
    forward side's judged rows would show at the fit side's per-family pass rates. (The last
    recorded pass's line is printed too, descriptively; a cut chosen there would be hindsight.)
"""
import json
import math
import sys
from collections import defaultdict

BG, UNI, CUT = sys.argv[1:4]
N0 = 500.0
nodes = json.load(open(UNI, encoding="utf-8"))["nodes"]
r2p = {str((n.get("catalogue") or {}).get("research_symbol") or n["instrument"]):
       f'{n["asset_class"]}/{n["market"]}/{n["segment"]}' for n in nodes}

fit = defaultdict(list)      # patch -> [(hit, pass)] in file order, before the cut
fwd = defaultdict(list)      # after the cut
judged_fam_pre = defaultdict(lambda: [0, 0])
judged_fam_post = defaultdict(int)
after = False
last_pass_line = 0
rows = []
with open(BG, encoding="utf-8", errors="replace") as f:
    for i, line in enumerate(f, 1):
        if '"outcome"' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        o = r.get("outcome") or ""
        t = r.get("t")
        if t and str(t) >= CUT:
            after = True
        if o.startswith("judged:"):
            rows.append((after, r.get("family"), o.startswith("judged: PASSED")))
            if o.startswith("judged: PASSED"):
                last_pass_line = i
        p = r2p.get((r.get("cell") or "").split("|")[0])
        if p is None:
            continue
        if o.startswith("screen: absent"):
            rec = (0, 0)
        elif o.startswith("pilot:") or o.startswith("judged:"):
            rec = (1, int(o.startswith("judged: PASSED")))
        else:
            continue
        (fwd if after else fit)[p].append(rec)

cls = lambda p: p.split("/")[0]
out = {"cut": CUT}

# F1
C = defaultdict(lambda: dict(n=0, h=0, k=0))
for p, s in fwd.items():
    C[cls(p)]["n"] += len(s); C[cls(p)]["h"] += sum(a for a, _ in s); C[cls(p)]["k"] += sum(b for _, b in s)
out["F1_forward"] = {"patches": len(fwd), "attempts": sum(d["n"] for d in C.values()),
                     "passes": sum(d["k"] for d in C.values()), "by_class": dict(C),
                     "fit_attempts": sum(len(s) for s in fit.values()),
                     "fit_passes": sum(b for s in fit.values() for _, b in s)}


# F2: per-patch v0 profiled on the fit side, predicted forward
def dep(n, S):
    return 1.0 if S is None else 1.0 / (1.0 + n / S)


def expected_forward(S):
    e = 0.0
    for p, s in fwd.items():
        h = fit.get(p, [])
        k = sum(b for _, b in h)
        expo = sum(dep(i, S) for i in range(len(h)))
        v0 = k / expo if expo else 0.0
        e += sum(v0 * dep(len(h) + j, S) for j in range(len(s)))
    return e


k_obs = out["F1_forward"]["passes"]


def pois(k, lam):
    return math.exp(-lam) * lam ** k / math.factorial(k) if lam > 0 else float(k == 0)


cal = {}
for name, S in (("none", None), ("D24", 24.0), ("D300", 300.0), ("D100", 100.0), ("D50", 50.0)):
    lam = expected_forward(S)
    cal[name] = {"expected": round(lam, 2), "p_observed": pois(k_obs, lam)}
# the class-mean rate (post's prior) with no depletion: what a history average predicts
CF = defaultdict(lambda: [0, 0])
for p, s in fit.items():
    CF[cls(p)][0] += len(s); CF[cls(p)][1] += sum(b for _, b in s)
lam = sum(len(s) * (CF[cls(p)][1] / CF[cls(p)][0] if CF[cls(p)][0] else 0) for p, s in fwd.items())
cal["class_mean_no_depletion"] = {"expected": round(lam, 2), "p_observed": pois(k_obs, lam)}
out["F2_calibration"] = {"observed": k_obs, "options": cal}


# F3: does a fit-side score rank the forward hit yield (the only forward signal with N)?
def rank(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i]); r = [0.0] * len(xs); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and xs[o[j + 1]] == xs[o[i]]:
            j += 1
        for q in range(i, j + 1):
            r[o[q]] = (i + j) / 2
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = rank(x), rank(y); mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = sum((a - mx) ** 2 for a in rx) ** .5; sy = sum((b - my) ** 2 for b in ry) ** .5
    return round(sxy / (sx * sy), 3) if sx and sy else None


both = sorted(p for p in fwd if len(fwd[p]) >= 30 and len(fit.get(p, [])) >= 30)
fit_hit = [sum(a for a, _ in fit[p]) / len(fit[p]) for p in both]
fwd_hit = [sum(a for a, _ in fwd[p]) / len(fwd[p]) for p in both]
out["F3_forward_rank"] = {"patches_ge30_both_sides": len(both),
                          "spearman_fit_hit_vs_forward_hit": spearman(fit_hit, fwd_hit) if len(both) > 2 else None,
                          "rows": {p: [len(fit[p]), round(a, 3), len(fwd[p]), round(b, 3)]
                                   for p, a, b in zip(both, fit_hit, fwd_hit)}}

# F4: the judged pass rate before and after the last recorded pass, family-adjusted
pre = defaultdict(lambda: [0, 0]); post = defaultdict(int)
for aft, fam, ok in rows:
    if not aft:
        pre[fam][0] += 1; pre[fam][1] += int(ok)
    else:
        post[fam] += 1
exp_post = sum(n * pre[f][1] / pre[f][0] for f, n in post.items() if pre[f][0])
out["F4_judged_break"] = {
    "last_pass_line": last_pass_line,
    "cut": "the a-priori cut above", "judged_before": sum(v[0] for v in pre.values()), "passes_before": sum(v[1] for v in pre.values()),
    "judged_after": sum(post.values()),
    "judged_after_in_families_new_since": sum(n for f, n in post.items() if not pre[f][0]),
    "passes_expected_after_at_family_rates": round(exp_post, 2),
    "p_zero_after": round(math.exp(-exp_post), 5),
}


# F5 (appended before the first commit): the tilt break on the WHOLE store (fit + forward). The
# pooled within-class beta by Poisson profile (the first note's B4 fit), each patch >= 100 attempts'
# synthetic rate, its fh yield at N0 = 500, and the prior-predictive P(own count or fewer) under a
# Poisson at the synthetic rate. A patch is listed as a CONFLICT where that probability < 0.05 and
# the synthetic rate exceeds its class mean (the first note's L7 report, sections 14 (iv)).
ALL = defaultdict(list)
for src in (fit, fwd):
    for p, s in src.items():
        ALL[p].extend(s)
Pn = {p: dict(n=len(s), h=sum(a for a, _ in s), k=sum(b for _, b in s)) for p, s in ALL.items()}
big = sorted(p for p, d in Pn.items() if d["n"] >= 100)


def ll_beta(beta):
    tot = 0.0
    for c in {cls(p) for p in big}:
        qs = [p for p in big if cls(p) == c]
        hc = sum(Pn[p]["h"] for p in qs) / sum(Pn[p]["n"] for p in qs)
        ex = [Pn[p]["n"] * math.exp(beta * (Pn[p]["h"] / Pn[p]["n"] - hc)) for p in qs]
        k = sum(Pn[p]["k"] for p in qs)
        if k == 0:
            continue
        m = k / sum(ex)
        tot += sum(Pn[p]["k"] * math.log(m * e) - m * e for p, e in zip(qs, ex) if e > 0)
    return tot


grid = [b / 4 for b in range(-160, 161)]
vals = [ll_beta(b) for b in grid]
bi = max(range(len(grid)), key=lambda j: vals[j])
beta = grid[bi]
CC = defaultdict(lambda: dict(n=0, h=0, k=0))
for p in big:
    for x in "nhk":
        CC[cls(p)][x] += Pn[p][x]
rowsF5 = {}
for p in big:
    c = CC[cls(p)]; d = Pn[p]
    mc = c["k"] / c["n"]; hc = c["h"] / c["n"]
    syn = mc * math.exp(beta * (d["h"] / d["n"] - hc))
    fh = (syn * N0 + d["k"]) / (N0 + d["n"])
    lam = syn * d["n"]
    cdf = sum(math.exp(-lam) * lam ** j / math.factorial(j) for j in range(d["k"] + 1))
    rowsF5[p] = dict(n=d["n"], hit=round(d["h"] / d["n"], 3), passes=d["k"], synthetic=round(syn, 5),
                     fh=round(fh, 5), class_mean=round(mc, 5), expected=round(lam, 2),
                     p_le_own=round(cdf, 4))
order = sorted(rowsF5, key=lambda p: -rowsF5[p]["fh"])
out["F5_tilt"] = {"beta": beta, "beta_interval_1_92": [min(g for g, v in zip(grid, vals) if v >= vals[bi] - 1.92),
                                                      max(g for g, v in zip(grid, vals) if v >= vals[bi] - 1.92)],
                  "fh_top8": [(p, rowsF5[p]["fh"], rowsF5[p]["passes"], rowsF5[p]["n"]) for p in order[:8]],
                  "conflicts": {p: r for p, r in rowsF5.items()
                                if r["p_le_own"] < 0.05 and r["synthetic"] > r["class_mean"]},
                  "rows": rowsF5}
print(json.dumps(out, indent=1))
