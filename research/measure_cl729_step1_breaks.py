"""F183 / CL-729, step 1 of Hussain's four steps: break-test EACH index option alone, measured on
the store (research/R-CL729-index-terms.md section 13). Read-only; prints JSON.

argv: bg_progress.jsonl, universe snapshot json.

B1  post/fh weight: how far the patch's own passes move its yield (n / (n + N0)), per patch.
B2  double depletion: a pass-RATE yield is a HISTORY average, and the index multiplies it by the
    CURRENT depletion again. Ratio of history-average to the depletion-normalised rate
    v0_hat = passes / sum_i 1/(1+i/S), and the rank change it causes.
B3  zero-pass classes: the class mean a class-shrunk yield shrinks toward, unshrunk across classes,
    against a two-level (class toward the global pool) estimate.
B4  fh's slope: one pooled beta against per-class betas; a patch bootstrap of the pooled beta.
B5  fh's tilt: exp(beta (h_p - h_c)) over the store's patches.
B6  depletion scale per class, and WITHIN a (patch, family): mining, or the order families are run?
"""
import json
import math
import random
import sys
from collections import defaultdict

BG, UNI = sys.argv[1:3]
N0, S = 500.0, 300.0
nodes = json.load(open(UNI, encoding="utf-8"))["nodes"]
r2p = {str((n.get("catalogue") or {}).get("research_symbol") or n["instrument"]):
       f'{n["asset_class"]}/{n["market"]}/{n["segment"]}' for n in nodes}

seq = defaultdict(list)        # patch -> [(hit, passed, family)] in file order
with open(BG, encoding="utf-8", errors="replace") as f:
    for line in f:
        if '"outcome"' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        o, cell = r.get("outcome") or "", r.get("cell") or ""
        parts = cell.split("|")
        p = r2p.get(parts[0])
        if p is None:
            continue
        fam = parts[1] if len(parts) > 1 else "?"
        if o.startswith("screen: absent"):
            seq[p].append((0, 0, fam))
        elif o.startswith("pilot:") or o.startswith("judged:"):
            seq[p].append((1, int(o.startswith("judged: PASSED")), fam))

cls = lambda p: p.split("/")[0]
P = {p: dict(n=len(s), h=sum(a for a, _, _ in s), k=sum(b for _, b, _ in s)) for p, s in seq.items()}
C = defaultdict(lambda: dict(n=0, h=0, k=0))
for p, d in P.items():
    for x in "nhk":
        C[cls(p)][x] += d[x]
G = dict(n=sum(d["n"] for d in C.values()), k=sum(d["k"] for d in C.values()),
         h=sum(d["h"] for d in C.values()))
out = {"patches": len(P), "attempts": G["n"], "passes": G["k"],
       "classes": {c: dict(d, rate=round(d["k"] / d["n"], 5) if d["n"] else None) for c, d in C.items()}}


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


big = sorted(p for p, d in P.items() if d["n"] >= 100)
# B1
w = [P[p]["n"] / (P[p]["n"] + N0) for p in big]
out["B1_own_weight"] = {"patches_ge100": len(big), "weight_below_half": sum(x < .5 for x in w),
                        "median_weight": round(sorted(w)[len(w) // 2], 3),
                        "patches_with_a_pass": sum(P[p]["k"] > 0 for p in big)}
# B2
dep = lambda n: 1 / (1 + n / S)
rows = []
for p in big:
    d = P[p]; n = d["n"]
    norm = sum(dep(i) for i in range(n))
    cm = max(C[cls(p)]["k"] / C[cls(p)]["n"], 1e-4)
    post_hist = (cm * N0 + d["k"]) / (N0 + n)                      # as the sim's `post`
    v0hat = (cm * N0 + d["k"]) / (N0 + norm)                       # same prior, depletion-normalised exposure
    rows.append((p, n, d["k"], post_hist * dep(n), v0hat * dep(n), n / norm))
out["B2_double_depletion"] = {
    "history_over_v0_factor_by_n": {str(n): round(f, 2) for _p, n, _k, _a, _b, f in
                                    sorted(rows, key=lambda r: r[1])[:: max(1, len(rows) // 6)]},
    "spearman_index_post_vs_normalised": spearman([r[3] for r in rows], [r[4] for r in rows]),
    "top8_post": [r[0] for r in sorted(rows, key=lambda r: -r[3])[:8]],
    "top8_normalised": [r[0] for r in sorted(rows, key=lambda r: -r[4])[:8]],
}
# B3: two-level class means, method-of-moments between-class variance of rates
rates = [(d["k"] / d["n"], d["n"]) for d in C.values() if d["n"]]
gm = G["k"] / G["n"]
tau2 = max(0.0, sum(n * (r - gm) ** 2 for r, n in rates) / sum(n for _, n in rates) - gm * (1 - gm) * len(rates) / G["n"])
two = {}
for c, d in C.items():
    vs = gm / d["n"] if d["n"] else 1.0
    b = tau2 / (tau2 + vs) if tau2 + vs > 0 else 0.0
    two[c] = dict(raw=round(d["k"] / d["n"], 5), two_level=round(b * d["k"] / d["n"] + (1 - b) * gm, 5),
                  rule_of_three_upper=round(3 / d["n"], 5) if d["k"] == 0 else None)
out["B3_class_means"] = {"global": round(gm, 5), "tau2": tau2, "by_class": two,
                         "zero_pass_classes": [c for c, d in C.items() if d["k"] == 0 and d["n"]]}


# B4/B5: Poisson profile in beta over patches >= 100 attempts, per class and pooled
def fit(ps):
    def ll(beta):
        tot = 0.0
        for c in {cls(p) for p in ps}:
            qs = [p for p in ps if cls(p) == c]
            hc = sum(P[p]["h"] for p in qs) / sum(P[p]["n"] for p in qs)
            ex = [P[p]["n"] * math.exp(beta * (P[p]["h"] / P[p]["n"] - hc)) for p in qs]
            k = sum(P[p]["k"] for p in qs)
            if k == 0:
                continue
            m = k / sum(ex)
            tot += sum(P[p]["k"] * math.log(m * e) - m * e for p, e in zip(qs, ex) if e > 0)
        return tot
    grid = [b / 4 for b in range(-160, 161)]
    vals = [ll(b) for b in grid]
    i = max(range(len(grid)), key=lambda j: vals[j])
    inside = [g for g, v in zip(grid, vals) if v >= vals[i] - 1.92]
    return grid[i], (min(inside), max(inside)), round(vals[i] - ll(0.0), 2)


out["B4_beta"] = {"pooled": fit(big)}
for c in sorted({cls(p) for p in big}):
    qs = [p for p in big if cls(p) == c]
    if len(qs) >= 3 and sum(P[p]["k"] for p in qs) > 0:
        out["B4_beta"][c] = fit(qs) + (len(qs), sum(P[p]["k"] for p in qs))
rng = random.Random("cl729-step1-boot")
boots = []
byc = defaultdict(list)
for p in big:
    byc[cls(p)].append(p)
for _ in range(300):
    ps = []
    for c, qs in byc.items():
        ps += [qs[rng.randrange(len(qs))] for _ in qs]
    # duplicates kept as distinct copies
    seen = defaultdict(int); dup = []
    for p in ps:
        seen[p] += 1; dup.append(p)
    boots.append(fit(sorted(set(dup)))[0])
boots.sort()
out["B4_beta"]["bootstrap_unique_patches"] = {"reps": len(boots), "p05": boots[15], "p50": boots[150],
                                              "p95": boots[284], "share_le_0": round(sum(b <= 0 for b in boots) / len(boots), 3)}
beta = out["B4_beta"]["pooled"][0]
tilts = []
for p in big:
    qs = byc[cls(p)]
    hc = sum(P[q]["h"] for q in qs) / sum(P[q]["n"] for q in qs)
    tilts.append((round(math.exp(beta * (P[p]["h"] / P[p]["n"] - hc)), 2), p))
tilts.sort()
out["B5_tilt"] = {"beta": beta, "min": tilts[0], "max": tilts[-1], "median": tilts[len(tilts) // 2][0]}


# B6: depletion scale per class, and within (patch, family)
def prof_S(groups, Ss=(24, 50, 100, 300, 1000, 3000, 1e9)):
    res = {}
    for s in Ss:
        tot = 0.0
        for g in groups:
            k = sum(b for b in g);
            if k == 0:
                continue
            d = [1 / (1 + i / s) for i in range(len(g))]
            v = k / sum(d)
            tot += sum(math.log(min(v * x, 1 - 1e-12)) if b else math.log(1 - min(v * x, 1 - 1e-12)) for b, x in zip(g, d))
        res[str(int(s)) if s < 1e8 else "none"] = round(tot, 2)
    return res


out["B6_depletion"] = {"by_class_patch_order": {}, "within_patch_family": None}
for c in sorted(byc):
    out["B6_depletion"]["by_class_patch_order"][c] = prof_S([[b for _, b, _ in seq[p]] for p in byc[c]])
fam_groups = defaultdict(list)
for p, s in seq.items():
    for _h, b, fam in s:
        fam_groups[(p, fam)].append(b)
out["B6_depletion"]["within_patch_family"] = prof_S(list(fam_groups.values()))
out["B6_depletion"]["patch_order_all"] = prof_S([[b for _, b, _ in s] for s in seq.values()])
print(json.dumps(out, indent=1, default=str))
