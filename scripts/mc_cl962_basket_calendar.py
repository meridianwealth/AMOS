"""F03 / CL-962: on which calendar should an FX basket's members be joined?
K0 (the vendor stamps, intersected), K1 (series_clock relabel, unmeasured
quarters held), K2 (weekend bars dropped) and K3R (the estate's own FX candle),
on planted two-member worlds with a known clock.

    py -3.14 scripts/mc_cl962_basket_calendar.py [--seed N] [--worlds 200]

PRE-REGISTERED in research/R-CL962-basket-calendar.md, "Step 4 -
pre-registration" (c67e71f6), before this file was written. The world, the
policies, criteria C1-C3, the plants and the decision rule are that
section's. One reading the section leaves open is fixed HERE, before any
result: a bar "stamped with the NEXT day's date" takes the next CALENDAR day
(a Friday close stamped Saturday, the vendor's 00:00 UTC labelling), and K1
drops a weekend-stamped bar of a weekday clock, as `series_clock.align`
(kind 'close') does. Pure simulation: reads no store, prints to stdout only,
writes no file.
"""

from __future__ import annotations

import argparse
import datetime as dt
import math
import random

D = 2600
SD = 0.006
WEEKEND_SD = 0.0015
OFFSET_FROM = 0.30
WEEKEND_FROM = 0.85
OWN_FROM, OWN_TO = 0.35, 0.97
QUARTER = 65
MEASURED_P = 0.2
RHOS = (0.3, 0.6)
FIXED_SEEDS = (962, 7311, 20261120)
START = dt.date(2015, 1, 5)          # a Monday
POLICIES = ("K0", "K1", "K2", "K3R")

R24 = {
    "red": ["K0 fails C1 (the offset pairs returns a day apart)",
            "K2 fails C1 (dropping the weekend leaves the offset)"],
    "green": ["no offset and no weekend bars: K0's mean |bias| <= 0.05"],
    "same_path": "simulate()",
    "seeds": {"fixed": [962, 7311, 20261120], "fresh": "--seed"},
}


def weekdays(n):
    out, d = [], START
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


DAYS = weekdays(D)


def _pearson(x, y):
    n = len(x)
    if n < 3:
        return float("nan")
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else float("nan")


def join(files):
    """files: {member: {date: return}}. Common dates, and each member's return
    summed over its own stamps since the previous kept date (log returns)."""
    common = sorted(set.intersection(*(set(f) for f in files.values())))
    out = {m: [] for m in files}
    for m, f in files.items():
        stamps = sorted(f)
        j, prev = 0, None
        for c in common:
            acc = 0.0
            while j < len(stamps) and stamps[j] <= c:
                if prev is None or stamps[j] > prev:
                    acc += f[stamps[j]]
                j += 1
            out[m].append(acc)
            prev = c
    return common, out


def world(rng, rho, *, offset=True, weekend=True):
    """(truth A, truth B, vendor A, vendor B, quarter of each weekday)."""
    a, b = {}, {}
    for d in DAYS:
        z1, z2 = rng.gauss(0, 1), rng.gauss(0, 1)
        a[d] = SD * z1
        b[d] = SD * (rho * z1 + math.sqrt(1 - rho * rho) * z2)
    va, vb = dict(a), {}
    for i, d in enumerate(DAYS):
        stamp = d + dt.timedelta(days=1) if (offset and i >= OFFSET_FROM * D) else d
        vb[stamp] = b[d]
    if weekend:
        d = DAYS[int(WEEKEND_FROM * D)]
        while d <= DAYS[-1]:
            if d.weekday() >= 5:
                va[d] = va.get(d, 0.0) + rng.gauss(0, WEEKEND_SD)
                vb[d] = vb.get(d, 0.0) + rng.gauss(0, WEEKEND_SD)
            d += dt.timedelta(days=1)
    return a, b, va, vb


def policy(name, rng, a, b, va, vb, offset):
    if name == "K0":
        return {"A": va, "B": vb}
    if name == "K2":
        return {m: {d: r for d, r in f.items() if d.weekday() < 5}
                for m, f in (("A", va), ("B", vb))}
    if name == "K3R":
        lo, hi = int(OWN_FROM * D), int(OWN_TO * D)
        keep = set(DAYS[lo:hi])
        return {"A": {d: r for d, r in a.items() if d in keep},
                "B": {d: r for d, r in b.items() if d in keep}}
    # K1: per member, a quarter is measured with probability MEASURED_P; a
    # measured quarter is relabelled to its true days (weekend stamps of the
    # weekday clock dropped), an unmeasured one is HELD
    out = {}
    for m, truth in (("A", a), ("B", b)):
        f = {}
        for q in range(0, D, QUARTER):
            if rng.random() < MEASURED_P:
                for d in DAYS[q:q + QUARTER]:
                    f[d] = truth[d]
        out[m] = f
    return out


def simulate(rho, seed, worlds, *, offset=True, weekend=True):
    rng = random.Random(f"cl962|{seed}|{rho}|{offset}|{weekend}")
    res = {p: {"abs_bias": 0.0, "kept": 0} for p in POLICIES}
    for _ in range(worlds):
        a, b, va, vb = world(rng, rho, offset=offset, weekend=weekend)
        for p in POLICIES:
            common, j = join(policy(p, rng, a, b, va, vb, offset))
            c = _pearson(j["A"], j["B"])
            res[p]["abs_bias"] += abs(c - rho) if c == c else 1.0
            res[p]["kept"] += len(common)
    for p in POLICIES:
        res[p]["abs_bias"] /= worlds
        res[p]["kept"] /= worlds
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=200)
    args = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS)
    if args.seed is not None:
        if args.seed in FIXED_SEEDS:
            ap.error("a fresh seed equal to a fixed seed is no fresh seed")
        seeds.append(args.seed)
    print(f"R-CL962 gate (pre-registration c67e71f6): worlds {args.worlds}, seeds {seeds}")
    c1 = c2 = c3 = True
    red_k0 = red_k2 = True
    fails = []
    for seed in seeds:
        for rho in RHOS:
            r = simulate(rho, seed, args.worlds)
            line = "  ".join(f"{p} |bias| {r[p]['abs_bias']:.4f} kept {r[p]['kept']:.0f}"
                             for p in POLICIES)
            print(f"seed {seed} rho {rho}: {line}")
            k = r["K3R"]
            if k["abs_bias"] > 0.05:
                c1 = False
                fails.append(f"C1 seed {seed} rho {rho}: K3R |bias| {k['abs_bias']:.4f}")
            if k["kept"] < 2 * r["K1"]["kept"]:
                c2 = False
                fails.append(f"C2 seed {seed} rho {rho}: K3R kept {k['kept']:.0f} vs K1 {r['K1']['kept']:.0f}")
            if k["abs_bias"] > r["K0"]["abs_bias"] or k["abs_bias"] > r["K2"]["abs_bias"]:
                c3 = False
                fails.append(f"C3 seed {seed} rho {rho}")
            if r["K0"]["abs_bias"] <= 0.05:
                red_k0 = False
            if r["K2"]["abs_bias"] <= 0.05:
                red_k2 = False
    g = simulate(0.6, FIXED_SEEDS[0], args.worlds, offset=False, weekend=False)
    green = g["K0"]["abs_bias"] <= 0.05
    print(f"GREEN twin (no offset, no weekend): K0 |bias| {g['K0']['abs_bias']:.4f}")
    print("K3R criteria:", {"C1": c1, "C2": c2, "C3": c3})
    for f in fails:
        print("  FAIL", f)
    print("plants:", {"RED K0 fails C1": red_k0, "RED K2 fails C1": red_k2, "GREEN": green})
    print("VERDICT:", "K3R MEETS C1-C3" if (c1 and c2 and c3) else
          "K3R FAILS " + ", ".join(k for k, v in (("C1", c1), ("C2", c2), ("C3", c3)) if not v))
    print("PLANTS:", "OK" if (red_k0 and red_k2 and green) else "A PLANT DID NOT BEHAVE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
