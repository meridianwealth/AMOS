"""Pre-registered statistics over raw.json (preregistration.md). Writes summary.json."""
import json, math, os, random
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
raw = [r for r in json.load(open(os.path.join(HERE, "raw.json"))) if "skip" not in r]
skips = [r for r in json.load(open(os.path.join(HERE, "raw.json"))) if "skip" in r]


def sr(x):
    n = len(x)
    if n < 2:
        return 0.0
    m = sum(x) / n
    v = sum((a - m) ** 2 for a in x) / (n - 1)
    return (m / math.sqrt(v) * math.sqrt(252)) if v > 0 else 0.0


def tstat(x):
    return sr(x) / math.sqrt(252) * math.sqrt(len(x))


def portfolio(cells, arm, kind):
    acc = defaultdict(list)
    for dates, c in cells:
        for d, r in zip(dates, c[arm][kind]):
            acc[d].append(r)
    ds = sorted(acc)
    return ds, [sum(acc[d]) / len(acc[d]) for d in ds]


def boot(w, c, seed, B=2000, block=21):
    rng = random.Random(seed)
    n = len(w)
    nb = math.ceil(n / block)
    ds = []
    for _ in range(B):
        iw, ic = [], []
        for _ in range(nb):
            s0 = rng.randrange(0, n - block + 1)
            iw.extend(w[s0:s0 + block]); ic.extend(c[s0:s0 + block])
        ds.append(sr(iw[:n]) - sr(ic[:n]))
    ds.sort()
    return ds[int(0.025 * B)], ds[int(0.975 * B) - 1], (sum((x - sum(ds) / B) ** 2 for x in ds) / (B - 1)) ** 0.5


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


out = {"instruments_kept": len(raw), "skipped": len(skips),
       "wilder_maxdiff": max(r["wilder_maxdiff"] for r in raw), "families": {}}
for fam in ("rsi_reversion", "rsi2_trend"):
    allcells = [(r["dates"], c, r["sym"]) for r in raw for c in r["cells"] if c["family"] == fam]
    cfgs = []
    for _, c, _ in allcells:
        if c["params"] not in cfgs:
            cfgs.append(c["params"])
    F = {"cells": len(allcells), "instruments": len({s for _, _, s in allcells}), "configs": []}
    for kind in ("net", "gross"):
        ds, w = portfolio([(d, c) for d, c, _ in allcells], "W", kind)
        _, cc = portfolio([(d, c) for d, c, _ in allcells], "C", kind)
        res = {"SR_W": sr(w), "SR_C": sr(cc), "D": sr(w) - sr(cc)}
        for seed in (20261102, 41):
            lo, hi, se = boot(w, cc, seed)
            res[f"ci_{seed}"] = [lo, hi]; res[f"se_{seed}"] = se
        F[f"family_{kind}"] = res
    for p in cfgs:
        cs = [(d, c, s) for d, c, s in allcells if c["params"] == p]
        row = {"params": p}
        for kind in ("net", "gross"):
            _, w = portfolio([(d, c) for d, c, _ in cs], "W", kind)
            _, cc = portfolio([(d, c) for d, c, _ in cs], "C", kind)
            lo, hi, se = boot(w, cc, 20261102, B=1000)
            row[kind] = {"SR_W": sr(w), "SR_C": sr(cc), "D": sr(w) - sr(cc), "ci": [lo, hi], "se": se}
        pw = [tstat(c["W"]["net"]) >= 1.96 and c["W"]["trades"] >= 30 for _, c, _ in cs]
        pc = [tstat(c["C"]["net"]) >= 1.96 and c["C"]["trades"] >= 30 for _, c, _ in cs]
        b = sum(1 for a, z in zip(pw, pc) if a and not z); c2 = sum(1 for a, z in zip(pw, pc) if z and not a)
        row["pass_W"], row["pass_C"], row["mcnemar_p"] = sum(pw), sum(pc), mcnemar(b, c2)
        row["trades_W"] = sum(c["W"]["trades"] for _, c, _ in cs) / len(cs)
        row["trades_C"] = sum(c["C"]["trades"] for _, c, _ in cs) / len(cs)
        row["hold_W"] = sum(c["W"]["held"] for _, c, _ in cs) / max(1, sum(c["W"]["trades"] for _, c, _ in cs))
        row["hold_C"] = sum(c["C"]["held"] for _, c, _ in cs) / max(1, sum(c["C"]["trades"] for _, c, _ in cs))
        row["disagree"] = sum(c["disagree"] for _, c, _ in cs) / len(cs)
        row["per_inst_W_better_net"] = sum(1 for _, c, _ in cs if sr(c["W"]["net"]) > sr(c["C"]["net"]))
        row["n"] = len(cs)
        F["configs"].append(row)
    pw = sum(r["pass_W"] for r in F["configs"]); pc = sum(r["pass_C"] for r in F["configs"])
    F["pass_W"], F["pass_C"] = pw, pc
    fn = F["family_net"]
    signs = [math.copysign(1, r["net"]["D"]) for r in F["configs"]]
    same = max(signs.count(1), signs.count(-1)) / len(signs)
    excl = all((fn[f"ci_{s}"][0] > 0 or fn[f"ci_{s}"][1] < 0) for s in (20261102, 41))
    agree = (signs.count(1) >= signs.count(-1)) == (fn["D"] > 0)
    F["rule"] = {"ci_excludes_0_both_seeds": excl, "abs_D_ge_0.10": abs(fn["D"]) >= 0.10,
                 "configs_same_sign_share": same, "two_thirds_and_agrees": same >= 2 / 3 and agree}
    F["verdict"] = (("WILDER BETTER" if fn["D"] > 0 else "CUTLER BETTER")
                    if excl and abs(fn["D"]) >= 0.10 and same >= 2 / 3 and agree else "NEITHER DOMINATES")
    out["families"][fam] = F
# the live pass's cell, reported alone
for r in raw:
    if r["sym"] == "CHRW.US":
        for c in r["cells"]:
            if c["family"] == "rsi_reversion" and c["params"] == {"n": 14, "lower": 30, "upper": 70}:
                out["CHRW_14_30_70"] = {a: {"SR_net": sr(c[a]["net"]), "t": tstat(c[a]["net"]), "trades": c[a]["trades"]} for a in ("C", "W")}
                out["CHRW_14_30_70"]["disagree"] = c["disagree"]
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
print(json.dumps(out, indent=1)[:6000])
