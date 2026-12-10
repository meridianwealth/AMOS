"""CL-1346 measurement leg: summarise rebuilt.json, calib_counts.json and
resampling_p.json into the report's tables. SEED 13465 for the cell-bootstrap
CI (numpy default_rng(13465)); everything else is arithmetic on the stored
counts. Clopper-Pearson 95% CI on pooled rates (MC error only); the cell
bootstrap (2,000 resamples of cells) CI carries cell heterogeneity.
"""
import json
import math
import pathlib
import sys

import numpy as np
from scipy.stats import beta

HERE = pathlib.Path(__file__).resolve().parent
rng = np.random.default_rng(13465)


def cp(k, n):
    lo = beta.ppf(0.025, k, n - k + 1) if k > 0 else 0.0
    hi = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return lo, hi


reb = json.loads((HERE / "rebuilt.json").read_text(encoding="utf-8"))
ok = [r for r in reb if r.get("ok")]
print("== FIDELITY")
print("rows", len(reb), "rebuilt ok", len(ok))
for r in reb:
    if not r.get("ok"):
        print("  FAILED:", r["instrument"], r["interval"], r["family"], r.get("error"))
for g in ("daily", "intraday"):
    s = [r for r in ok if (r["interval"] == "1d") == (g == "daily")]
    print(f"-- {g}: ok {len(s)}; digest match {sum(r['digest_match'] for r in s)}; "
          f"dev_n match {sum(r['dev_n_match'] for r in s)}; n match {sum(r['n_match'] for r in s)}")
    for lab, sub in (("all", s),
                     ("digest-match & n-match", [r for r in s if r["digest_match"] and r["n_match"]])):
        pr = [(math.log(max(r["door_p"], 1e-300)), math.log(max(r["door_p_rebuilt"], 1e-300)))
              for r in sub if r.get("door_p_rebuilt") is not None and 0 < r["door_p"] < 1
              and r["door_p"] != 0.5]
        if len(pr) > 2:
            a = np.array(pr)
            c = np.corrcoef(a[:, 0], a[:, 1])[0, 1]
            ad = np.abs(a[:, 0] - a[:, 1])
            print(f"   [{lab}] rows {len(pr)}: corr(log door_p stored, rebuilt) {c:.4f}; "
                  f"|dlog| median {np.median(ad):.3f}, q90 {np.quantile(ad, .9):.3f}, max {ad.max():.3f}; "
                  f"within factor 1.1: {int(np.sum(ad < math.log(1.1)))}")
        sr = [(r["sharpe_per_bar"], r["sr_rebuilt"], r["n_rebuilt"]) for r in sub
              if r.get("sharpe_per_bar") is not None]
        if sr:
            z = [abs(a - b) * math.sqrt(n) for a, b, n in sr]
            print(f"   [{lab}] door SR |stored - rebuilt| x sqrt(n): median {np.median(z):.3f}, q90 {np.quantile(z, .9):.3f}, >0.5: {sum(1 for v in z if v > 0.5)}")
    hk = [(r["holdout_sr_stored_next_close"], r["holdout_sr_rebuilt"]) for r in s
          if r.get("holdout_sr_stored_next_close") is not None and r.get("holdout_sr_rebuilt") is not None]
    if len(hk) > 2:
        a = np.array(hk)
        print(f"   holdout SR rebuilt (next close) vs stored next_close reading: corr {np.corrcoef(a[:,0],a[:,1])[0,1]:.4f}, "
              f"max |d| {np.max(np.abs(a[:,0]-a[:,1])):.4g}, rows {len(hk)}")
    ku = [r["kurt_rebuilt"] for r in s]
    print(f"   rebuilt door-series raw kurtosis: median {np.median(ku):.1f}, q90 {np.quantile(ku,.9):.1f}, max {max(ku):.1f}; "
          f">10/20/50/100: {[sum(1 for k in ku if k > K) for K in (10, 20, 50, 100)]}")
    big = [r for r in s if r["max_abs_bar"] > 0.5]
    print(f"   rows with a single |log bar| > 0.5: {len(big)}: " + "; ".join(
        f"{r['instrument']} {r['interval']} {r['family']} max {r['max_abs_bar']:.2f} kurt {r['kurt_rebuilt']:.0f}" for r in big))

cc = json.loads((HERE / "calib_counts.json").read_text(encoding="utf-8"))
meta, res = cc["meta"], cc["res"]
print(f"\n== NULL REJECTION (seed {cc['seed']}, R_null {cc['R_null']} per cell per scheme, CBB L={cc['L']})")
print("cells", len(meta), "artefact", sum(m["artefact"] for m in meta.values()))
STATS = ["door_p", "C_K10", "C_K20", "C_K50", "C_K100", "D_k8", "D_k16"]
ALPHAS = [1e-2, 1e-3, 1e-4, 2e-5]


def table(group, subset, scheme):
    ids = [k for k, m in meta.items() if m["group"] == group
           and (subset == "all" or not m["artefact"])]
    R = cc["R_null"]
    print(f"-- {group} / {subset} cells {len(ids)} / {scheme} (draws {R * len(ids)})")
    for st in STATS:
        cells = []
        for j, a in enumerate(ALPHAS):
            ks = np.array([res[k][scheme]["counts"][st][j] for k in ids])
            K, N = int(ks.sum()), R * len(ids)
            lo, hi = cp(K, N)
            bs = [ks[rng.integers(0, len(ks), len(ks))].sum() / N / a for _ in range(2000)]
            cells.append(f"{a:g}: {K / N / a:5.2f} [{lo / a:.2f},{hi / a:.2f}] cb[{np.quantile(bs,.025):.2f},{np.quantile(bs,.975):.2f}] ({K})")
        print(f"   {st:7s} " + " | ".join(cells))
    nn = sum(res[k][scheme]["door_p_none"] for k in ids)
    print(f"   door_p None (PSR variance <= 0) draws: {nn}")


for g in ("daily", "intraday"):
    for sub in ("all", "clean"):
        for sch in ("null_cbb20", "null_iid"):
            table(g, sub, sch)

print("\n== PER-CELL SPREAD, door_p, null_cbb20")
for g in ("daily", "intraday"):
    ids = [k for k, m in meta.items() if m["group"] == g]
    R = cc["R_null"]
    for j, a in ((1, 1e-3), (2, 1e-4), (3, 2e-5)):
        rates = np.array([res[k]["null_cbb20"]["counts"]["door_p"][j] / R for k in ids])
        tot = rates.sum()
        order = np.argsort(-rates)
        top10 = rates[order[:10]].sum() / tot if tot else float("nan")
        print(f"-- {g} alpha {a:g}: per-cell rate median {np.median(rates):.2g}, q75 {np.quantile(rates,.75):.2g}, "
              f"q90 {np.quantile(rates,.9):.2g}, max {rates.max():.2g}; cells > 5x nominal {int(np.sum(rates > 5*a))} of {len(ids)}; "
              f"share of pooled rejections from top 10 cells {top10:.2f}")
        if j == 1:
            for o in order[:10]:
                m = meta[ids[o]]
                print(f"     {m['instrument']:>10s} {m['interval']:>3s} {m['family']:<22s} n {m['n']:6d} kurt {m['kurt']:8.1f} skew {m['skew']:6.2f} "
                      f"artefact {m['artefact']} rate@1e-3 {rates[o]:.4f} @1e-4 {res[ids[o]]['null_cbb20']['counts']['door_p'][2]/R:.4f}")
    # rate vs kurtosis bands
    for lo_, hi_ in ((0, 10), (10, 20), (20, 50), (50, 100), (100, 1e9)):
        sel = [k for k in ids if lo_ < meta[k]["kurt"] <= hi_]
        if sel:
            c = [sum(res[k]["null_cbb20"]["counts"]["door_p"][j] for k in sel) / (R * len(sel)) for j in range(4)]
            print(f"   kurt ({lo_:g},{hi_:g}] cells {len(sel)}: ratio " + ", ".join(f"{a:g}:{v/a:.2f}" for a, v in zip(ALPHAS, c)))

print(f"\n== POWER (R_pow {cc['R_pow']} per cell, CBB L=20 draws)")
for g in ("daily", "intraday"):
    ids = [k for k, m in meta.items() if m["group"] == g]
    for sch in ("pow_asis_cbb20", "pow_drift_cbb20"):
        R = cc["R_pow"]
        line = []
        for st in STATS:
            k1 = sum(res[k][sch]["counts"][st][0] for k in ids) / (R * len(ids))
            k2 = sum(res[k][sch]["counts"][st][1] for k in ids) / (R * len(ids))
            line.append(f"{st} {k1:.4f}/{k2:.5f}")
        print(f"-- {g} {sch} (p<=1e-3 / p<=2e-5): " + " | ".join(line))

print("\n== C: real rows set to p = 1 by K (door-series kurtosis: rebuilt where rebuilt ok, stored holdout kurtosis otherwise)")
for g in ("daily", "intraday", "all"):
    s = [r for r in reb if g == "all" or (r["interval"] == "1d") == (g == "daily")]
    for K in (10, 20, 50, 100):
        ex = []
        for r in s:
            ku = r.get("kurt_rebuilt") if r.get("ok") else r.get("stored_holdout_kurt")
            if ku is not None and ku > K:
                ex.append(r)
        hk = sum(1 for r in s if r.get("stored_holdout_kurt") is not None and r["stored_holdout_kurt"] > K)
        print(f"-- {g} K={K}: door-series kurt > K: {len(ex)} of {len(s)}; of door_p<=0.05 rows: "
              f"{sum(1 for r in ex if r['door_p'] <= 0.05)} of {sum(1 for r in s if r['door_p'] <= 0.05)}; "
              f"of door_p<=0.01: {sum(1 for r in ex if r['door_p'] <= 0.01)} of {sum(1 for r in s if r['door_p'] <= 0.01)}; "
              f"(stored HOLDOUT kurt > K: {hk})")

rp = HERE / "resampling_p.json"
if rp.exists():
    rs = json.loads(rp.read_text(encoding="utf-8"))
    print(f"\n== B: studentized CBB p (seed {rs['seed']}, outer null {rs['OUTER_N']}/cell at B={rs['B_N']}, "
          f"power outer {rs['OUTER_P']}/cell at B={rs['B_N']}, hi outer {rs['OUTER_Q']}/cell at B={rs['B_HIGH']})")
    R2 = rs["res"]
    for g in ("daily", "intraday"):
        for sub in ("all", "clean"):
            ids = [k for k, m in meta.items() if m["group"] == g and k in R2
                   and (sub == "all" or not m["artefact"])]
            ps = np.array([p for k in ids for p in R2[k]["null"]])
            out = []
            for a in (1e-2, 1e-3):
                K = int(np.sum(ps <= a + 1e-12)); N = len(ps)
                lo, hi = cp(K, N)
                out.append(f"{a:g}: {K/N/a:.2f} [{lo/a:.2f},{hi/a:.2f}] ({K}/{N})")
            print(f"-- {g}/{sub} null size: " + " | ".join(out))
        ids = [k for k, m in meta.items() if m["group"] == g and k in R2]
        for key in ("pow_asis", "pow_drift"):
            ps = np.array([p for k in ids for p in R2[k][key]])
            print(f"-- {g} power {key}: p<=1e-3 {np.mean(ps <= 1e-3 + 1e-12):.4f} (N {len(ps)})")
        ps = np.array([p for k in ids for p in R2[k]["pow_drift_hi"]])
        if len(ps):
            print(f"-- {g} power pow_drift at B=49,999: p<=1e-3 {np.mean(ps <= 1e-3):.4f}, p<=2e-5 {np.mean(ps <= 2e-5 + 1e-12):.4f} (N {len(ps)})")
