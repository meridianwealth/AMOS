"""CL-1086 step 1: what condition (d)'s sample is made of on OUR stores, read-only.

    py -3.14 research/measure_cl1086_shortfall_shape.py [LIVE_TREE]

M1  paper per-fill shortfalls the T2 runner feeds (d): data/tester/telemetry.jsonl,
    trade rows with fills, explicit + implicit (scripts/t2_live_run._paper_fills_bps's
    own sum): distinct values, spread, fill dates, fills per day.
M2  live per-fill shortfalls: data/tester/live_orders.jsonl (rows the T2 runner books).
M3  the per-fill spread component, from the two stores quote_coverage reads
    (data/health/venue_fee_measurements.jsonl, data/health/ibkr_quote_spreads.jsonl):
    half-spread per counted sample, its sd, skewness and excess kurtosis.
M4  the (d) limit per strategy: 0.25 x dial_bps from data/tester/t2_status.json.
M5  the stop n each width would need on M3's dispersion against M4's limits:
    fixed 1.96 (the reported width) and the anytime-valid width (the shipped stop).
Pure reads; no clock is read (S8); no randomness.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else
            "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.testing.containment import uniform_half_width  # noqa: E402


def _rows(p: Path):
    if not p.exists():
        return None
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip().strip("\x00")
        if line:
            out.append(json.loads(line))
    return out


def _moments(xs):
    n = len(xs)
    if n < 3:
        return {"n": n}
    m = sum(xs) / n
    sd = statistics.stdev(xs)
    if sd == 0:
        return {"n": n, "mean": round(m, 4), "sd": 0.0, "skew": None, "exkurt": None}
    m2 = sum((x - m) ** 2 for x in xs) / n
    m3 = sum((x - m) ** 3 for x in xs) / n
    m4 = sum((x - m) ** 4 for x in xs) / n
    return {"n": n, "mean": round(m, 4), "sd": round(sd, 4),
            "skew": round(m3 / m2 ** 1.5, 3), "exkurt": round(m4 / m2 ** 2 - 3, 3)}


def m1_paper():
    by = defaultdict(list)
    for r in _rows(ROOT / "data/tester/telemetry.jsonl") or []:
        if r.get("shape") != "trade" or not r.get("fills"):
            continue
        sf = r.get("shortfall") or {}
        v = sum(float(sf[k]) for k in ("explicit", "implicit")
                if isinstance(sf.get(k), (int, float)))
        by[r["strategy_id"]].append((str(r.get("decided_on"))[:10], v))
    per = {}
    for sid, xs in by.items():
        vals = [v for _, v in xs]
        d0, d1 = min(d for d, _ in xs), max(d for d, _ in xs)
        per[sid] = {"fills": len(xs), "distinct": sorted(set(round(v, 3) for v in vals)),
                    "sd": round(statistics.stdev(vals), 4) if len(vals) > 1 else None,
                    "first": d0, "last": d1}
    top = sorted(per.items(), key=lambda kv: -kv[1]["fills"])
    total = sum(v["fills"] for v in per.values())
    zero_sd = sum(1 for v in per.values() if len(v["distinct"]) == 1)
    return {"strategies_with_fills": len(per), "fills": total,
            "strategies_one_distinct_value": zero_sd,
            "top5": top[:5]}


def m2_live():
    rows = _rows(ROOT / "data/tester/live_orders.jsonl")
    return {"live_orders_store_exists": rows is not None,
            "rows": 0 if rows is None else len(rows)}


def m3_spreads():
    out = {}
    for name in ("venue_fee_measurements.jsonl", "ibkr_quote_spreads.jsonl"):
        acc = defaultdict(list)
        for r in _rows(ROOT / "data/health" / name) or []:
            inst = r.get("instrument") or r.get("symbol") or "?"
            for s in r.get("series") or []:
                if not s.get("two_sided"):
                    continue
                if "counted" in s and not s.get("counted"):
                    continue
                v = s.get("spread_bps")
                if isinstance(v, (int, float)):
                    acc[inst].append(v / 2.0)
        for inst, hs in acc.items():
            out[f"{name}:{inst}"] = _moments(hs)
    return out


def m4_limits():
    d = json.loads((ROOT / "data/tester/t2_status.json").read_text(encoding="utf-8"))
    lim = []
    for sid, r in d["status"].items():
        dial = ((r.get("cost") or {}).get("dial") or {}).get("dial_bps")
        if isinstance(dial, (int, float)) and dial > 0:
            lim.append((round(0.25 * dial, 3), sid, r.get("n_fills")))
    lim.sort()
    q = [x[0] for x in lim]
    pick = lambda p: q[min(len(q) - 1, int(round(p * (len(q) - 1))))] if q else None
    return {"as_of": d.get("as_of"), "strategies_with_dial": len(lim),
            "limit_bps_min": pick(0.0), "limit_bps_p25": pick(0.25),
            "limit_bps_median": pick(0.5), "limit_bps_max": pick(1.0),
            "tightest3": lim[:3]}


def _stop_n(sd, limit, width):
    for n in range(30, 200001):
        if width(sd * sd, n) <= limit:
            return n
    return None


def m5_stop_n(spreads, limits):
    fixed = lambda var, n: 1.959963984540054 * math.sqrt(var / n)
    out = {}
    sds = sorted({v["sd"] for v in spreads.values() if v.get("sd")})
    for lim_name in ("limit_bps_min", "limit_bps_median"):
        lim = limits[lim_name]
        for sd in (sds[0], sds[-1]) if sds else ():
            out[f"sd={sd} {lim_name}={lim}"] = {
                "fixed_stop_n": _stop_n(sd, lim, fixed),
                "uniform_stop_n": _stop_n(sd, lim, uniform_half_width)}
    # the sd at which the floor stops binding for the anytime-valid stop, per limit
    for lim_name in ("limit_bps_min", "limit_bps_median"):
        lim = limits[lim_name]
        sd_bind = lim / math.sqrt(uniform_half_width(1.0, 30) ** 2)
        out[f"sd above which the 30 floor no longer decides (uniform), {lim_name}={lim}"] = round(sd_bind, 3)
    return out


def _half_spread_samples():
    acc = defaultdict(list)
    for name in ("venue_fee_measurements.jsonl", "ibkr_quote_spreads.jsonl"):
        for r in _rows(ROOT / "data/health" / name) or []:
            inst = r.get("instrument") or r.get("symbol") or "?"
            for s in r.get("series") or []:
                if not s.get("two_sided") or ("counted" in s and not s.get("counted")):
                    continue
                if isinstance(s.get("spread_bps"), (int, float)):
                    acc[f"{name}:{inst}"].append(s["spread_bps"] / 2.0)
    return acc


def m6_floor_coverage(draws=20000, n=30, seed=20261205):
    """Where the floor decides, (d) is a FIXED-n reading at n = 30. Resample
    30 per-fill half-spreads (iid, from our own store) and ask how often the
    reported 1.96 interval, and the anytime-valid interval, contain the
    store's own mean. A fee is a constant and moves neither. Seeded."""
    import random
    rng = random.Random(seed)
    out = {}
    for key, xs in sorted(_half_spread_samples().items()):
        if len(xs) < 100:
            continue
        mu = sum(xs) / len(xs)
        cf = cu = 0
        for _ in range(draws):
            s = [xs[rng.randrange(len(xs))] for _ in range(n)]
            m = sum(s) / n
            var = sum((x - m) ** 2 for x in s) / (n - 1)
            cf += abs(m - mu) <= 1.959963984540054 * math.sqrt(var / n)
            cu += abs(m - mu) <= uniform_half_width(var, n)
        out[key] = {"samples": len(xs), "n": n, "draws": draws, "seed": seed,
                    "fixed_1.96_coverage": round(cf / draws, 4),
                    "uniform_coverage": round(cu / draws, 4)}
    return out


def m7_options(draws=20000, seed=20261205):
    """Step 1's break of each option ALONE on our two resampled shapes, at the
    floor (the regime M5 places every measured instrument in). Per option:
    coverage of the store's mean by the interval the option REPORTS, and the
    worst miss (bps) among the misses, to set beside the instrument's limit.
      K0 shipped: stop on the anytime-valid width, report 1.96 at n = 30
      K1 report the anytime-valid interval itself at n = 30
      K2 a raised floor, n = 60, 1.96 reported (60 = 2x the floor, a priori)
      K3 Johnson (1978) first-order skew correction of the 1.96 interval's centre
      K5 Stein two-stage at n0 = 30: identical to K0 wherever the floor decides
    Seeded; iid resampling (fills are days apart; the quote samples are not)."""
    import random
    out = {}
    for key, xs in sorted(_half_spread_samples().items()):
        if len(xs) < 100:
            continue
        rng = random.Random(seed)
        mu = sum(xs) / len(xs)
        res = {}
        for opt, n in (("K0", 30), ("K1", 30), ("K2", 60), ("K3", 30)):
            cov, worst = 0, 0.0
            for _ in range(draws):
                s = [xs[rng.randrange(len(xs))] for _ in range(n)]
                m = sum(s) / n
                var = sum((x - m) ** 2 for x in s) / (n - 1)
                if opt == "K1":
                    hw, c = uniform_half_width(var, n), m
                else:
                    hw, c = 1.959963984540054 * math.sqrt(var / n), m
                if opt == "K3" and var > 0:
                    m3 = sum((x - m) ** 3 for x in s) / n
                    c = m + m3 / (6.0 * var * n)
                if abs(c - mu) <= hw:
                    cov += 1
                else:
                    worst = max(worst, abs(c - mu) - hw)
            res[opt] = {"n": n, "coverage": round(cov / draws, 4),
                        "worst_miss_beyond_interval_bps": round(worst, 4)}
        out[key] = {"store_mean_bps": round(mu, 4), "seed": seed, "draws": draws, **res}
    return out


if __name__ == "__main__":
    res = {"root": str(ROOT), "m1_paper": m1_paper(), "m2_live": m2_live(),
           "m3_half_spread_bps": m3_spreads(), "m4_limits": m4_limits()}
    res["m5_stop_n"] = m5_stop_n(res["m3_half_spread_bps"], res["m4_limits"])
    res["m6_floor_coverage"] = m6_floor_coverage()
    res["m7_options_at_floor"] = m7_options()
    print(json.dumps(res, indent=1, default=str))
