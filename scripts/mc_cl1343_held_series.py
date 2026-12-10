"""R-CL1343-1 step 4 gate: the held-out replication of step 1's correlation comparison.

Pre-registration: research/R-CL1343-held-series.md, "Step 4 — pre-registration of the held-out
replication" (commit 0db3738a). This gate was written after it and is committed alone.

Reads the live `data/cache` read-only through `capital_framework.series_from_path`. Window
[2008-01-22, 2016-12-10): no date step 1 read. Per pair: reference = weekly (ISO-week last close)
correlation of the route ISUS.LSE with the leg; readings = daily correlation of the route and of the
research object SPY.US with the leg. O1 STANDS iff mean |route - ref| <= mean |SPY - ref|.

    py -3.14 -I scripts/mc_cl1343_held_series.py --live <repo root holding data/> [--out PATH]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import statistics
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.governance import prereg_feasibility as PF          # noqa: E402
from adaptive_apex.testing import capital_framework as CF               # noqa: E402

WIN_LO, WIN_HI = "2008-01-22", "2016-12-10"
MIN_RETURNS = CF.MIN_CORR_RETURNS          # 60, the framework's own floor
MIN_PAIRS = 10                             # a priori, the pre-registration's basis
SEEDS = (1343, 20261210)
PLANT_DAYS, PLANT_RHO, PLANT_LAG_SHARE = 1500, 0.5, 0.4
GREEN_BAND, RED_BELOW = 0.05, -0.08

R24 = {
    "red": [f"async world: {PLANT_LAG_SHARE:.0%} of day t's common shock reaches the route on t+1; "
            f"route daily bias vs weekly must be < {RED_BELOW}"],
    "green": [f"synchronous world: route daily bias vs weekly within +/- {GREEN_BAND}"],
    "same_path": "daily_corr / weekly_corr below, the functions the held-out verdict uses",
    "seeds": {"fixed": [SEEDS[0]], "fresh": [SEEDS[1]]},
}


def _corr(a, b):
    ks = sorted(set(a) & set(b))
    if len(ks) < MIN_RETURNS + 1:
        return None, len(ks) - 1
    x = np.array([a[k] for k in ks], float)
    y = np.array([b[k] for k in ks], float)
    return float(np.corrcoef(x[1:] / x[:-1] - 1, y[1:] / y[:-1] - 1)[0, 1]), len(ks) - 1


def weekly(d):
    wk = {}
    for k in sorted(d):
        y, w, _ = dt.date.fromisoformat(k).isocalendar()
        wk[f"{y:04d}-{w:02d}"] = d[k]
    return wk


def daily_corr(a, b):
    return _corr(a, b)


def weekly_corr(a, b):
    return _corr(weekly(a), weekly(b))


def _window(path):
    d = CF.series_from_path(path, WIN_HI)
    return {k: v for k, v in d.items() if WIN_LO <= k < WIN_HI}


def plant(seed, lag_share):
    rng = np.random.default_rng(seed)
    d0 = dt.date(2010, 1, 4)
    days, i = [], 0
    while len(days) < PLANT_DAYS + 1:
        dd = d0 + dt.timedelta(days=i)
        i += 1
        if dd.weekday() < 5:
            days.append(dd.isoformat())
    f = rng.standard_normal(len(days)) * 0.01
    e1 = rng.standard_normal(len(days)) * 0.01
    e2 = rng.standard_normal(len(days)) * 0.01
    s = np.sqrt(PLANT_RHO)
    r_leg = s * f + np.sqrt(1 - PLANT_RHO) * e1
    f_route = (1 - lag_share) * f + lag_share * np.concatenate([[0.0], f[:-1]])
    r_route = s * f_route + np.sqrt(1 - PLANT_RHO) * e2
    p_leg, p_route = np.cumprod(1 + r_leg) * 100, np.cumprod(1 + r_route) * 100
    a = dict(zip(days, p_route))
    b = dict(zip(days, p_leg))
    return daily_corr(a, b)[0] - weekly_corr(a, b)[0]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    live = pathlib.Path(args.live)
    CF.CACHE = live / "data" / "cache"
    from adaptive_apex.testing.asset_access import asset_class_of, legs_of
    reg = [json.loads(l) for l in (live / "data/tester/registry.jsonl").read_text(encoding="utf-8").splitlines()
           if l.strip()]
    legs = sorted({legs_of(r)[0] for r in reg if legs_of(r)})
    legs = [i for i in legs if i != "ISUS" and asset_class_of(i) in ("equity", "etf")]
    route = _window(CF.CACHE / "ISUS_LSE_daily.csv")
    spy = _window(CF.CACHE / "SPY_US_daily.csv")

    # eligibility, counted BEFORE any correlation (o4e)
    series, eligible = {}, []
    for i in legs:
        o = _window(CF.CACHE / f"{i.replace('/', '-').replace('.', '_')}_daily.csv")
        nd = len(set(o) & set(route) & set(spy)) - 1
        nw = len(set(weekly(o)) & set(weekly(route))) - 1
        if nd >= MIN_RETURNS and nw >= MIN_RETURNS:
            series[i] = o
            eligible.append(i)
    rec = {"gate": "mc_cl1343_held_series", "prereg": "0db3738a", "window": [WIN_LO, WIN_HI],
           "R24": R24, "legs_considered": len(legs)}
    try:
        rec["feasibility"] = PF.require_inputs({"heldout_pairs": PF.times_entry(len(eligible), MIN_PAIRS)})
    except PF.Infeasible as exc:
        rec["feasibility"] = exc.args[0] if exc.args else str(exc)
        rec["outcome"] = "INFEASIBLE"
        return _write(rec, args.out)

    plants = {}
    for s in SEEDS:
        g, r = plant(s, 0.0), plant(s, PLANT_LAG_SHARE)
        plants[str(s)] = {"green_bias": round(g, 4), "green_ok": abs(g) <= GREEN_BAND,
                          "red_bias": round(r, 4), "red_ok": r < RED_BELOW}
    rec["plants"] = plants
    plants_ok = all(p["green_ok"] and p["red_ok"] for p in plants.values())

    rows = []
    for i in eligible:
        o = series[i]
        ref = weekly_corr(route, o)[0]
        r1 = daily_corr(route, o)[0]
        r3 = daily_corr(spy, o)[0]
        rows.append({"leg": i, "group": "US" if i.endswith(".US") else "non-US",
                     "ref": round(ref, 4), "route": round(r1, 4), "spy": round(r3, 4)})
    rec["pairs"] = rows

    def summ(rs):
        return {"n": len(rs),
                "route_mae": round(statistics.mean(abs(r["route"] - r["ref"]) for r in rs), 4),
                "spy_mae": round(statistics.mean(abs(r["spy"] - r["ref"]) for r in rs), 4),
                "route_median_bias": round(statistics.median(r["route"] - r["ref"] for r in rs), 4),
                "spy_median_bias": round(statistics.median(r["spy"] - r["ref"] for r in rs), 4)} if rs else {"n": 0}
    rec["summary"] = {g: summ([r for r in rows if g == "all" or r["group"] == g])
                      for g in ("all", "US", "non-US")}
    if not plants_ok:
        rec["outcome"] = "INCONCLUSIVE"
    else:
        a = rec["summary"]["all"]
        rec["outcome"] = "O1 STANDS" if a["route_mae"] <= a["spy_mae"] else "O1 OVERTURNED"
    return _write(rec, args.out)


def _write(rec, out):
    text = json.dumps(rec, indent=1, sort_keys=True)
    if out:
        p = pathlib.Path(out)
        if p.exists():
            raise SystemExit(f"{p} exists: a gate record is written once")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text + "\n", encoding="utf-8")
    print(json.dumps({k: rec.get(k) for k in ("outcome", "feasibility", "plants", "summary")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
