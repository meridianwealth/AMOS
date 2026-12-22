"""CL-1549 gate: `split_adjust.misplaced_prints` must not delete REAL bars after a
small-factor application on a tick grid, and must still delete the stale print.

Worlds (`research/cl1549/tick_world.py`'s, carried here): a fat-tailed intraday walk
(t(4), the session's first bar at 3x) ROUNDED to a tick (0.01 at 70, 0.05 at 70,
100 at 160,000 - US cents, a coarse grid, KRX's won), a split of factor f at a
session's first bar, the pre-split bars scaled by f (as `misplaced_prints` receives
them). Twin pairs per world: `none` (nothing stale: every deletion is a real bar
lost) and `stale` (the last pre-split print repeated as the last bar of the split's
session: VWDRY.US 2021-05-07 19:30's shape). A third family, `trip`: after the
split, a two-bar excursion of the split's size and back at no pre-split price
(nothing stale), on the walk's own fat tails.

Invariants (chosen a priori, before the fresh seeds were run; R1):
  C1 real bars, `none`: worlds losing a real bar, pooled over the small factors
     (|log f| < 0.11), are at most 1/4 of what the old identity (any pre-split
     price of two sessions) loses - the coincidence with the ONE last print
     remains possible on a tick grid and is the stated limit.
  C2 stale kept, `stale`: worlds whose stale print is kept, pooled over all
     factors, exceed the old rule's by at most 1% of the stale worlds.
  C3 `trip`: no world loses an excursion bar (the identity's own residual, C1's
     stated limit, is counted under C1 and not here).
Plants (each must read RED):
  any_identity      the identity matches any pre-split price of two sessions  -> C1
  round_trip_after  the closed round trip also looked for after the split     -> C3
  no_identity       no stale-repeat identity at all                            -> C2

    py -3.14 scripts/mc_cl1549_misplaced_identity.py --seed 20270401 [--plant P] [--out DIR]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from adaptive_apex.series import split_adjust as sa  # noqa: E402

R24 = {
    "red": ["any_identity: the old identity (any pre-split price) must read C1 RED",
            "round_trip_after: the closed round trip after the split must read C3 RED",
            "no_identity: no identity at all must read C2 RED"],
    "green": ["none: the shipped misplaced_prints must read C1, C2, C3 GREEN"],
    "same_path": "split_adjust.misplaced_prints as shipped; each plant replaces only its own rule",
    "seeds": {"fixed": [1], "fresh": "pre-registered: 20270401, 20270402"},
}

BPD = 7
FACTORS = (0.9615, 0.9794, 0.95, 0.9, 0.8, 0.5, 0.2)
SMALL = 0.11
TICKS = (0.01, 0.05, 100.0)
LEVELS = {0.01: 70.0, 0.05: 70.0, 100.0: 160000.0}
SIGMAS = (0.002, 0.005, 0.01)
WORLDS = 300
C1_SHARE = 0.25
C2_SLACK = 0.01


def _world(rng, tick, sigma, n=40 * BPD):
    lp, px, dates = math.log(LEVELS[tick]), [], []
    d0 = dt.date(2025, 1, 1)
    for i in range(n):
        day, h = divmod(i, BPD)
        z = rng.gauss(0, 1) / math.sqrt(max(1e-12, sum(rng.gauss(0, 1) ** 2 for _ in range(4)) / 4))
        lp += sigma * (3.0 if h == 0 else 1.0) * z / math.sqrt(2.0)
        px.append(max(tick, round(math.exp(lp) / tick) * tick))
        dates.append(f"{(d0 + dt.timedelta(days=day)).isoformat()} {13 + h:02d}:30")
    return dates, px


def _old_identity(dates, px, bj, e):
    """The rule as it stood before CL-1549, carried for the plants: the identity
    against ANY raw pre-split price of the MISPLACED_SESSIONS sessions before bj,
    the round trip either side."""
    return _rules(dates, px, bj, e, identity="any", trip_after=True)


def _rules(dates, px, bj, e, identity, trip_after):
    if not 0 < bj < len(px) or e == 0:
        return []
    days, hi = [], bj
    for k in range(bj, len(dates)):
        day = dates[k][:10]
        if day not in days:
            if len(days) >= sa.MISPLACED_SESSIONS:
                break
            days.append(day)
        hi = k
    out = []
    pre_days = sorted({d[:10] for d in dates[:bj]})[-sa.MISPLACED_SESSIONS:]
    lo_pre = next((k for k in range(bj) if dates[k][:10] in pre_days), bj)
    raw_pre = [math.log(px[k]) - e for k in range(lo_pre, bj) if px[k] > 0]
    level_pre = statistics.median(raw_pre) if raw_pre else None
    cand = {"any": raw_pre, "last": [math.log(px[bj - 1]) - e] if px[bj - 1] > 0 else [],
            "none": []}[identity]
    kept_post = [math.log(px[bj])] if px[bj] > 0 else []
    for j in range(bj + 1, hi + 1):
        if not px[j] > 0:
            continue
        lj = math.log(px[j])
        if (any(abs(c - lj) <= 1e-9 for c in cand) and kept_post
                and abs(lj - level_pre) < abs(lj - statistics.median(kept_post))):
            out.append(j)
        else:
            kept_post.append(lj)
    tol = sa.MISPLACED_TOL * abs(e)
    gone = set(out)
    j = max(1, bj - sa.MATCH_WIN)
    while j <= (hi if trip_after else bj - 1):
        s = e if j < bj else -e
        if (j == bj or j in gone or not (px[j] > 0 and px[j - 1] > 0)
                or abs(math.log(px[j] / px[j - 1]) - s) > tol):
            j += 1
            continue
        t = j + 1
        while (t <= hi and t < len(px) and t != bj and t not in gone
               and px[t] > 0 and abs(math.log(px[t] / px[j])) <= tol):
            t += 1
        closes = (t < len(px) and t not in gone and px[t] > 0
                  and abs(math.log(px[t] / px[t - 1]) + s) <= tol)
        sig = sa.robust_sigma(px, j, dates=dates)
        if closes and sig and abs(e) >= sa.WITNESS_PLACE_K * sig:
            out.extend(range(j, t))
            j = t
        else:
            j += 1
    return sorted(set(out))


PLANTS = {
    "any_identity": lambda d, p, b, e: _rules(d, p, b, e, identity="any", trip_after=False),
    "round_trip_after": lambda d, p, b, e: _rules(d, p, b, e, identity="last", trip_after=True),
    "no_identity": lambda d, p, b, e: _rules(d, p, b, e, identity="none", trip_after=False),
}


def run(seed, mp):
    rng = random.Random(seed)
    res = {}
    for f in FACTORS:
        e = math.log(f)
        for kind in ("none", "stale", "trip"):
            lost = {"tested": 0, "old": 0}
            kept = {"tested": 0, "old": 0}
            for w in range(WORLDS):
                tick = TICKS[w % len(TICKS)]
                dates, post = _world(rng, tick, SIGMAS[w % len(SIGMAS)])
                bj = 20 * BPD
                raw = [p if i >= bj else max(tick, round(p / f / tick) * tick)
                       for i, p in enumerate(post)]
                stale_at, trip = None, set()
                if kind == "stale":
                    stale_at = bj + BPD - 1
                    raw[stale_at] = raw[bj - 1]
                elif kind == "trip":
                    j = bj + BPD + 2 + rng.randrange(BPD - 3)
                    up = max(tick, round(raw[j - 1] / f / tick) * tick)
                    # at no pre-split price (to the identity's own 1e-9 in log): nothing stale
                    while any(abs(math.log(up / raw[k])) <= 1e-6 for k in range(bj)):
                        up += tick
                    raw[j] = raw[j + 1] = up
                    trip = {j, j + 1}
                adj = [p * f if i < bj else p for i, p in enumerate(raw)]
                for arm, fn in (("tested", mp), ("old", _old_identity)):
                    out = set(fn(dates, adj, bj, e))
                    lost[arm] += bool((out & trip) if kind == "trip" else
                                      out - ({stale_at} if stale_at is not None else set()))
                    kept[arm] += bool(stale_at is not None and stale_at not in out)
            res[f"{f} {kind}"] = {"lost": lost, "stale_kept": kept}
    small = [f for f in FACTORS if abs(math.log(f)) < SMALL]
    c1_t = sum(res[f"{f} none"]["lost"]["tested"] for f in small)
    c1_o = sum(res[f"{f} none"]["lost"]["old"] for f in small)
    c2_t = sum(res[f"{f} stale"]["stale_kept"]["tested"] for f in FACTORS)
    c2_o = sum(res[f"{f} stale"]["stale_kept"]["old"] for f in FACTORS)
    c3 = sum(res[f"{f} trip"]["lost"]["tested"] for f in FACTORS)
    ok = {"C1": c1_o > 0 and c1_t <= C1_SHARE * c1_o,
          "C2": c2_t <= c2_o + C2_SLACK * WORLDS * len(FACTORS),
          "C3": c3 == 0}
    return {"ok": ok, "counts": {"C1_tested": c1_t, "C1_old": c1_o, "C2_tested": c2_t,
                                 "C2_old": c2_o, "C3_lost": c3}, "cells": res}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", default=None, choices=sorted(PLANTS))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    mp = PLANTS[a.plant] if a.plant else sa.misplaced_prints
    res = run(a.seed, mp)
    verdict = "GREEN" if all(res["ok"].values()) else "RED"
    print(f"VERDICT {verdict} (seed {a.seed}; plant {a.plant or 'none'}) {res['ok']} {res['counts']}")
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        tag = f"seed{a.seed}" + (f"_plant_{a.plant}" if a.plant else "")
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"verdict": verdict, **res}, indent=1, sort_keys=True),
                     os.path.join(a.out, f"{tag}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
