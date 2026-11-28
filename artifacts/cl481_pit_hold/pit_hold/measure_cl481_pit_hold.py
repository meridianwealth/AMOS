"""CL-481 measurement: the hold route on a point-in-time S&P 500 roster vs today's roster.

Pre-registered in prereg_cl481_pit_hold.md (same folder). Read-only over the estate:
reads artifacts/breadth_pit_cache, writes only to --out.
"""
import argparse
import json
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import hold_route as hr  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated  # noqa: E402
import rebuild_breadth_pit as rb  # noqa: E402

T0 = "2011-01-03"
COST = 0.002
SEED = 20261102
BOOT = 2000


def load():
    prices = rb.load_prices()
    m = rb.membership()
    return prices, m


def series_from(prices, sym, start):
    p = prices.get(sym)
    if not p:
        return None
    rows = sorted((d, float(v)) for d, v in p.items() if d >= start and v and float(v) > 0)
    return rows if len(rows) >= 62 else None


def run_arm(name, syms, prices):
    out = []
    screened = []
    for s in sorted(syms):
        ser = series_from(prices, s, T0)
        if ser is None:
            out.append({"sym": s, "status": "no_series"})
            continue
        dated = hr.hold_returns(ser, round_trip_cost=COST)
        if len(dated) < 60:
            out.append({"sym": s, "status": "short"})
            continue
        n = boundary_for_dated(dated).index
        dev = [r for _, r in dated[:n]]
        held = [r for _, r in dated[n:]]
        ok, psr, basis = hr.nominate_hold(dev)
        d = np.asarray(dev)
        sd = d.std(ddof=1)
        rec = {"sym": s, "status": "screened", "nominate": bool(ok), "psr": psr,
               "dev_sr": float(d.mean() / sd) if sd > 0 else 0.0,
               "first": ser[0][0], "last": ser[-1][0],
               "ann_logret": float(np.mean([r for _, r in dated]) * 252),
               "held_n": len(held), "dev": dev, "held": held}
        screened.append(rec)
        out.append(rec)
    n_scr = len(screened)
    var = float(np.var([r["dev_sr"] for r in screened], ddof=1)) if n_scr > 1 else 0.0
    for rec in screened:
        rec["pass"] = False
        if rec["nominate"] and len(rec["dev"]) >= 30 and len(rec["held"]) >= 30:
            j = hr.judge_hold(rec["dev"], rec["held"], effective_trials=max(n_scr, 2),
                              trial_sr_variance=var, seed=SEED, round_trip_cost=COST)
            rec["pass"] = bool(j["final_pass"])
            rec["judgement"] = j["judgement"]
            rec["failed_doors"] = [k for k, v in j["g1_doors"].items() if v != "PASSED"]
            h = np.asarray(rec["held"])
            rec["held_sr_ann"] = float(h.mean() / h.std(ddof=1) * np.sqrt(252)) if h.std() > 0 else 0.0
    for rec in screened:
        rec.pop("dev"), rec.pop("held")
    return out


def rate(rows, key):
    s = [r for r in rows if r.get("status") == "screened"]
    return (sum(1 for r in s if r.get(key)) / len(s)) if s else float("nan"), len(s)


def boot_diff(a_rows, b_rows, key, rng):
    a = np.array([1.0 if r.get(key) else 0.0 for r in a_rows if r.get("status") == "screened"])
    b = np.array([1.0 if r.get(key) else 0.0 for r in b_rows if r.get("status") == "screened"])
    ds = []
    for _ in range(BOOT):
        ds.append(rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean())
    return float(np.percentile(ds, 2.5)), float(np.percentile(ds, 97.5))


def summary(rows):
    s = [r for r in rows if r.get("status") == "screened"]
    p = [r for r in s if r.get("pass")]
    return {"screened": len(s), "no_series": sum(1 for r in rows if r.get("status") == "no_series"),
            "nominate_rate": rate(rows, "nominate")[0], "pass_rate": rate(rows, "pass")[0],
            "passes": len(p),
            "mean_ann_logret": float(np.mean([r["ann_logret"] for r in s])) if s else None,
            "median_ann_logret": float(np.median([r["ann_logret"] for r in s])) if s else None,
            "share_neg_ann_logret": float(np.mean([r["ann_logret"] < 0 for r in s])) if s else None,
            "mean_held_sr_of_passes": float(np.mean([r["held_sr_ann"] for r in p])) if p else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    prices, m = load()
    pit = set(m.members_on(T0))
    now = set(m._current)
    surv = pit & now
    arms = {"PIT": run_arm("PIT", pit, prices), "SURV": run_arm("SURV", surv, prices),
            "NOW": run_arm("NOW", now, prices)}
    rng = np.random.default_rng(SEED)
    res = {"t0": T0, "cost": COST, "seed": SEED, "horizon": m.horizon,
           "roster_sizes": {"PIT": len(pit), "SURV": len(surv), "NOW": len(now),
                            "PIT_departed": len(pit - now)},
           "summary": {k: summary(v) for k, v in arms.items()}}
    for (x, y) in (("NOW", "PIT"), ("SURV", "PIT"), ("NOW", "SURV")):
        for key in ("pass", "nominate"):
            lo, hi = boot_diff(arms[x], arms[y], key, rng)
            d = rate(arms[x], key)[0] - rate(arms[y], key)[0]
            res[f"D_{key}_{x}-{y}"] = {"d": d, "ci95": [lo, hi]}
    dp = res["D_pass_NOW-PIT"]
    res["decision"] = ("MATERIAL" if dp["ci95"][0] > 0 and dp["d"] >= 0.05 else "NOT MATERIAL")
    res["rows"] = arms
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1, default=str))


if __name__ == "__main__":
    main()
