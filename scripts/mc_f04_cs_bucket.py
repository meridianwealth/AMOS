"""F04 / CL-1176, CL-1178 — the unbalanced-panel bucket sort, simulated on the shipped path.

Pre-registered in research/R-F04-cross-sectional-and-scoped-families.md section 4 (commit e43fcac4),
committed alone after it. Synthetic worlds only: no store is read, no KC4 trial is registered, and no
held-out window of ours is touched.

    py -3.14 scripts/mc_f04_cs_bucket.py                      # fixed seeds, then exit 0 iff GREEN
    py -3.14 scripts/mc_f04_cs_bucket.py --seed 777           # a fresh seed
    py -3.14 scripts/mc_f04_cs_bucket.py --plant-intersect    # I1 RED
    py -3.14 scripts/mc_f04_cs_bucket.py --plant-lookahead    # I2 RED
    py -3.14 scripts/mc_f04_cs_bucket.py --plant-shuffle      # I3 RED

Every leg calls `adaptive_apex.research.cs_momentum.unbalanced_streams` with the shipped CONVENTIONS;
a plant changes one thing about what that path is handed, or (shuffle) the signal it ranks by.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import numpy as np  # noqa: E402

from adaptive_apex.research import cs_momentum as csm  # noqa: E402
from adaptive_apex.research.sharpe_difference import ledoit_wolf_test  # noqa: E402

R24 = {
    "red": [
        "--plant-intersect: the streams are built on the members' INTERSECTED dates (what v1's "
        "_aligned_closes does). I1 RED - the build's ranked rebalances fall short of the independent "
        "count, which proves the history kept comes from the unbalanced sort.",
        "--plant-lookahead: every member's price at a date is replaced by its next date's price, so "
        "a formation ends one bar late. I2 RED - weights set at or before bar t move when prices after "
        "t move, which proves I2 can see a leak.",
        "--plant-shuffle: the ranking signal is a random draw. I3 RED - the planted premium is no "
        "longer found, which proves I3's GREEN comes from the ranking and not from the world.",
    ],
    "green": [
        "60 members on a 9,000-bar calendar, half listing after bar 4,000; null and planted worlds; "
        "five invariants on low_vol_bucket/v1 (I1-I4) and cs_momentum/v2 (I5).",
    ],
    "same_path": ("Every leg and every plant calls cs_momentum.unbalanced_streams with the shipped "
                  "CONVENTIONS on the same pre-drawn world; a plant changes one input."),
    "seeds": {
        "fixed": [20261222, 20261223],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

N_MEMBERS, T_BARS, LATE_FROM, HELD_OUT = 60, 9000, 4000, 252
REPS, RESAMPLES, ALPHA = 30, 200, 0.05
PREMIUM_ANNUAL = 0.06


def _dates(n):
    return [f"D{i:05d}" for i in range(n)]


def world(rng, *, premium: float):
    """Members with drawn listing bars (half after LATE_FROM), static idiosyncratic vol, beta 1 on a
    zero-drift market; the bottom-vol quintile earns `premium` a year (0 = the null world)."""
    dates = _dates(T_BARS)
    mkt = rng.normal(0.0, 0.01, T_BARS)
    vols = np.exp(rng.normal(math.log(0.015), 0.5, N_MEMBERS))
    low = set(np.argsort(vols)[: N_MEMBERS // 5])
    starts = np.concatenate([rng.integers(0, LATE_FROM, N_MEMBERS // 2),
                             rng.integers(LATE_FROM, T_BARS - HELD_OUT - 600, N_MEMBERS - N_MEMBERS // 2)])
    prices = {}
    for j in range(N_MEMBERS):
        mu = premium / 252.0 if j in low else 0.0
        r = mu + mkt + rng.normal(0.0, vols[j], T_BARS)
        p = 100.0 * np.exp(np.cumsum(r))
        prices[f"M{j:02d}"] = [(dates[t], float(p[t])) for t in range(int(starts[j]), T_BARS)]
    return prices


def intersect(prices):
    common = None
    for s in prices.values():
        d = {x for x, _ in s}
        common = d if common is None else common & d
    return {m: [(d, v) for d, v in s if d in common] for m, s in prices.items()}


def shift_ahead(prices):
    return {m: [(s[i][0], s[i + 1][1]) for i in range(len(s) - 1)] for m, s in prices.items()}


def build(prices, conv, plant):
    if plant == "intersect":
        prices = intersect(prices)
    if plant == "lookahead":
        prices = shift_ahead(prices)
    costs = {m: 5.51e-4 for m in prices}
    return csm.unbalanced_streams(prices, convention=csm.CONVENTIONS[conv], side_cost_by_member=costs)


def oracle_ranked(prices, conv):
    """Independent count: union-calendar index i (i >= 1, i % rebalance == 0) is a ranked rebalance
    when >= MIN_PEERS members hold a price at i and at least need+1 prices up to and including i."""
    c = csm.CONVENTIONS[conv]
    need = c.formation + c.skip + 1
    cal = sorted({d for s in prices.values() for d, _ in s})
    pos = {m: {d: k for k, (d, _) in enumerate(s)} for m, s in prices.items()}
    n = 0
    for i in range(1, len(cal)):
        if i % c.rebalance:
            continue
        alive = sum(1 for m in prices if cal[i] in pos[m] and pos[m][cal[i]] + 1 >= need)
        n += alive >= csm.MIN_PEERS
    return n


def i2_causal(rng, plant):
    """Perturb every price dated AFTER a rebalance bar t; every weight set at a rebalance <= t must
    be unchanged (t is the last rebalance at or before mid-calendar)."""
    prices = world(rng, premium=0.0)
    base = build(prices, "low_vol_bucket/v1", plant)
    cal = base["calendar"]
    t = max(i for i, _ in base["weights"] if i <= len(cal) // 2)
    cut = cal[t]
    pert = {m: [(d, v * math.exp(0.2 * rng.standard_normal()) if d > cut else v) for d, v in s]
            for m, s in prices.items()}
    moved = build(pert, "low_vol_bucket/v1", plant)
    a = {i: w for i, w in base["weights"] if i <= t}
    b = {i: w for i, w in moved["weights"] if i <= t}
    return a == b, len(a)


def sharpe(x):
    x = np.asarray(x, dtype=float)
    s = x.std()
    return float(x.mean() / s) if s > 0 else 0.0


def held_out_stats(rng, premium, plant, seed):
    diffs, rejects = [], 0
    for k in range(REPS):
        s = build(world(rng, premium=premium), "low_vol_bucket/v1", plant)
        ho = slice(len(s["M"]) - HELD_OUT, len(s["M"]))
        m = np.asarray(s["M"])[ho]
        bh = np.mean(np.vstack([np.asarray(v)[ho] for v in s["bh_legs"].values()]), axis=0)
        diffs.append(sharpe(m) - sharpe(bh))
        rejects += bool(ledoit_wolf_test(m, bh, alpha=ALPHA, n_resamples=RESAMPLES,
                                         seed=seed + k).better)
    return float(np.mean(diffs)), rejects / REPS


def i5_convention():
    dates = _dates(320)
    rng = np.random.default_rng(5)
    prices = {f"H{j}": [(dates[t], float(100 * math.exp(0.001 * (j - 1) * t + 0.01 * rng.standard_normal())))
                        for t in range(320)] for j in range(3)}
    s = csm.unbalanced_streams(prices, convention=csm.CONVENTIONS["cs_momentum/v2"],
                               side_cost_by_member={m: 0.0 for m in prices}, min_peers=3)
    ok, checked = True, 0
    for i, w in s["weights"]:
        if not w:
            continue
        sig = {m: math.log(prices[m][i - 21][1] / prices[m][i - 273][1]) for m in prices}
        top = max(sig, key=sig.get)
        ok = ok and set(k for k, v in w.items() if v > 0) == {top}
        checked += 1
    return ok and checked > 0, checked


def run(seed, plant):
    rng = np.random.default_rng(seed)
    if plant == "shuffle":
        orig = csm._signal
        srng = np.random.default_rng(seed + 99)
        csm._signal = lambda conv, own: float(srng.standard_normal())
    try:
        w = world(rng, premium=0.0)
        built = build(w, "low_vol_bucket/v1", plant)
        want = oracle_ranked(w, "low_vol_bucket/v1")
        inter_bars = len(intersect(w)[next(iter(w))])
        i1 = built["ranked_rebalances"] == want and inter_bars < 0.5 * len(built["calendar"])
        i2, n2 = i2_causal(rng, plant)
        null_diff, null_rej = held_out_stats(rng, 0.0, plant, seed)
        plant_diff, plant_rej = held_out_stats(rng, PREMIUM_ANNUAL, plant, seed + 1000)
        i3 = plant_diff > 0 and plant_diff > null_diff
        se = math.sqrt(ALPHA * (1 - ALPHA) / REPS)
        i4 = null_rej <= ALPHA + 2 * se
        i5, n5 = i5_convention()
    finally:
        if plant == "shuffle":
            csm._signal = orig
    return {"seed": seed, "plant": plant,
            "I1": {"ok": bool(i1), "build_ranked": built["ranked_rebalances"], "oracle_ranked": want,
                   "union_bars": len(built["calendar"]), "intersect_bars": inter_bars},
            "I2": {"ok": bool(i2), "rebalances_compared": n2},
            "I3": {"ok": bool(i3), "null_mean_sr_diff": null_diff, "planted_mean_sr_diff": plant_diff},
            "I4": {"ok": bool(i4), "null_reject_rate": null_rej, "bound": ALPHA + 2 * se},
            "I5": {"ok": bool(i5), "rebalances_checked": n5},
            "power_reported": {"planted_reject_rate": plant_rej, "held_out_bars": HELD_OUT, "reps": REPS}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    g = ap.add_mutually_exclusive_group()
    for p in ("intersect", "lookahead", "shuffle"):
        g.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    plant = next((p for p in ("intersect", "lookahead", "shuffle") if getattr(a, f"plant_{p}")), None)
    seeds = a.seed or R24["seeds"]["fixed"]
    out = [run(s, plant) for s in seeds]
    green = all(r[k]["ok"] for r in out for k in ("I1", "I2", "I3", "I4", "I5"))
    print(json.dumps({"verdict": "GREEN" if green else "RED", "runs": out}, indent=1))
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
