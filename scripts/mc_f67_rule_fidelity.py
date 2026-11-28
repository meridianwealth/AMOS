"""The break-test gate for F67-LIBRARY-RULE-FIDELITY (CL-297, CL-206).

Research: `research/R-F67-library-rule-fidelity.md`; its §0 fixed these
invariants before they were run.

  I1  an EMA entry left under a RECYCLED id is never served: series A's entry
      is planted under series B's id (the exact state CPython's id reuse
      produces) and `_ema(B)` must equal the cache-free reference
  I2  the plant can fire: an `(id, n)`-keyed replica of the pre-F67 cache,
      run through the same plants, MUST go RED on every seed
  I3  natural reuse: lists of one length are allocated and freed until an id
      repeats; with the fix no cached entry is ever served to a list it was
      not computed from (the replica is measured beside it and recorded)
  I4  nothing moved: every EMA-reading config of macd and ma_crossover gives
      the cache-free reference's positions on every seeded series
  I5  no family in `GRIDS` crosses a parameter its rule never reads: with the
      other keys at the candidate, every grid value and the extremes x0.1 and
      x10 of a crossed key give one non-constant path only if it is UNREAD
      (a pair of configs coinciding is recorded, not gated: a rare joint
      condition coincides on a finite sample)
  I6  the detector can fire: the pre-F67 martingale grid MUST be named with
      exactly `step`

    py -3.14 scripts/mc_f67_rule_fidelity.py [--seeds 20]

Writes `artifacts/mc_f67_rule_fidelity.json`. Exit 0 GREEN, 1 RED.
DETERMINISM: seeded `random.Random`; no clock.
"""

from __future__ import annotations

import argparse
import datetime
import itertools
import json
import math
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs  # noqa: E402

R24 = {"seeds": {"first": 20261019, "count": 20},
       "ema_periods": (5, 9, 12, 26, 35, 50, 200),
       "bars": 900, "grid_series": 6,
       "basis": "chosen a priori: the periods every EMA reader in GRIDS uses "
                "plus 200 (a long seed tail); six 900-bar series per family "
                "because three produced one coincidental bollinger pair "
                "(measured while writing the test)"}

OLD_MARTINGALE_GRID = [{"step": st, "take": tk, "look": 63}
                       for st in (0.05, 0.10) for tk in (0.05, 0.10)]


def series(seed, n, start=100.0):
    rnd = random.Random(seed)
    vol = 0.01 + 0.01 * (seed % 3)
    px, out = start, []
    day = datetime.date(2015, 1, 5)
    for k in range(n):
        px *= math.exp(rnd.gauss(0.0002, vol))
        out.append((day.isoformat(), px))
        day += datetime.timedelta(days=3 if day.weekday() == 4 else 1)
    return out


def ema_ref(s, i, n):
    if len(s) < n or i < n - 1:
        return None
    v = sum(x for _, x in s[:n]) / n
    a = 2.0 / (n + 1.0)
    for j in range(n, i + 1):
        v = a * s[j][1] + (1 - a) * v
    return v


def replica_id_keyed(s, i, n, cache):
    """The pre-F67 `_ema`, verbatim in logic: keyed on `(id(s), n)`."""
    key = (id(s), n)
    got = cache.get(key)
    if got is None or len(got) <= i:
        vals = [None] * len(s)
        if len(s) >= n:
            vals[n - 1] = sum(v for _, v in s[:n]) / n
            a = 2.0 / (n + 1.0)
            for j in range(n, len(s)):
                vals[j] = a * s[j][1] + (1 - a) * vals[j - 1]
        cache[key] = vals
        got = vals
    return got[i] if i < len(got) else None


def plant(cache, old, new):
    for k in list(cache):
        if k == id(old):
            cache[id(new)] = cache.pop(k)
        elif isinstance(k, tuple) and k and k[0] == id(old):
            cache[(id(new),) + k[1:]] = cache.pop(k)


def i1_i2(seed):
    rnd = random.Random(seed)
    n = rnd.choice(R24["ema_periods"])
    a = series(seed * 2, R24["bars"])
    b = series(seed * 2 + 1, R24["bars"], start=rnd.uniform(5, 500))
    i = rnd.randrange(n, R24["bars"])
    truth = ema_ref(b, i, n)
    live = rs._ema.__defaults__[0]
    live.clear()
    rs._ema(a, i, n)
    plant(live, a, b)
    fixed = rs._ema(b, i, n)
    rep = {}
    replica_id_keyed(a, i, n, rep)
    plant(rep, a, b)
    old = replica_id_keyed(b, i, n, rep)
    return {"n": n, "i": i,
            "fixed_ok": math.isclose(fixed, truth, rel_tol=1e-12),
            "replica_red": not math.isclose(old, truth, rel_tol=1e-12)}


def i3(seed, tries=3000):
    """Allocate one-length lists in turn, freeing each, and serve every one
    through both caches; count id repeats and wrong serves."""
    live = rs._ema.__defaults__[0]
    live.clear()
    rep, seen = {}, set()
    repeats = fixed_wrong = replica_wrong = 0
    for k in range(tries):
        s = series(seed * 1000 + k, 120)
        if id(s) in seen:
            repeats += 1
        seen.add(id(s))
        truth = ema_ref(s, 100, 12)
        if not math.isclose(rs._ema(s, 100, 12), truth, rel_tol=1e-12):
            fixed_wrong += 1
        if not math.isclose(replica_id_keyed(s, 100, 12, rep), truth,
                            rel_tol=1e-12):
            replica_wrong += 1
        del s
    return {"id_repeats": repeats, "fixed_wrong": fixed_wrong,
            "replica_wrong": replica_wrong}


def positions(fam, p, s):
    cache = (rs._ema.__defaults__ or (None,))[0]
    if isinstance(cache, dict):
        cache.clear()
    pos, seq = 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = rs.SINGLE[fam](s, i, p, pos)
        seq.append(int(bool(pos)))
    return tuple(seq)


def i4(seed):
    """EMA-reading rules against the reference: the rule run with `_ema`
    swapped for the cache-free convention."""
    s = series(seed + 7, R24["bars"])
    bad = []
    real = rs._ema
    for fam, reads in (("macd", lambda p: True),
                       ("ma_crossover", lambda p: p.get("mode") == "ema")):
        for p in rs.GRIDS[fam][0]:
            if not reads(p):
                continue
            got = positions(fam, p, s)
            rs._ema = lambda ss, i, n, cache=None: ema_ref(ss, i, n)
            try:
                ref = positions(fam, p, s)
            finally:
                rs._ema = real
            if got != ref:
                bad.append((fam, p))
    return bad


def unread_crossed_keys(fam, grid, cand, sers):
    """The keys the grid CROSSES that the rule never reads.

    Identical paths across two grid values are not enough: a rare joint
    condition makes two configs coincide on a finite sample (bollinger N=50
    k=2.5 at pct 0.10 and 0.20 did, on synthetic series, while differing on
    SPY, AMD and XOM). So a crossed key is UNREAD only if, other keys at the
    candidate, every grid value AND the extremes x0.1 and x10 give the same
    non-constant path; a value the rule refuses (raises) counts as read."""
    crossed = sorted(k for k in cand
                     if len({json.dumps(g.get(k), sort_keys=True) for g in grid}) > 1)
    out = []
    base = tuple(positions(fam, cand, s) for s in sers)
    if all(len(set(x)) <= 1 for x in base):
        return None                     # never trades on a price series
    for k in crossed:
        vals = {json.dumps(g[k], sort_keys=True): g[k] for g in grid if k in g}
        if isinstance(cand[k], (int, float)) and not isinstance(cand[k], bool):
            for m in (0.1, 10.0):
                v = cand[k] * m
                vals[repr(v)] = int(v) if isinstance(cand[k], int) and int(v) > 0 else v
        same = True
        for v in vals.values():
            try:
                pth = tuple(positions(fam, dict(cand, **{k: v}), s) for s in sers)
            except Exception:                           # noqa: BLE001
                same = False
                break
            if pth != base:
                same = False
                break
        if same:
            out.append(k)
    return out


def duplicate_pairs(fam, grid, sers):
    """RECORDED only: config pairs sharing a non-constant path (a coincidence
    on a finite sample is possible, which is why I5 gates on unread keys)."""
    paths = [tuple(positions(fam, p, s) for s in sers) for p in grid]
    live = [k for k, pth in enumerate(paths) if any(len(set(x)) > 1 for x in pth)]
    return [(grid[a], grid[b]) for a, b in itertools.combinations(live, 2)
            if paths[a] == paths[b]]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=R24["seeds"]["count"])
    ap.add_argument("--grid-seeds", type=int, default=2,
                    help="seeds for the whole-library grid scan (it is slow)")
    ap.add_argument("--out", default=str(REPO / "artifacts" / "mc_f67_rule_fidelity.json"))
    args = ap.parse_args(argv)
    seeds = [R24["seeds"]["first"] + k for k in range(args.seeds)]

    r12 = {s: i1_i2(s) for s in seeds}
    i1_fail = [s for s, r in r12.items() if not r["fixed_ok"]]
    i2_fail = [s for s, r in r12.items() if not r["replica_red"]]
    r3 = {s: i3(s) for s in seeds[:3]}
    i3_fail = [s for s, r in r3.items() if r["fixed_wrong"]]
    r4 = {s: i4(s) for s in seeds[:5]}
    i4_fail = {s: b for s, b in r4.items() if b}
    i5, i6, dups, skipped = {}, {}, {}, set()
    for s in seeds[:args.grid_seeds]:
        sers = [series(s + 100 + k, R24["bars"]) for k in range(R24["grid_series"])]
        for fam in sorted(rs.GRIDS):
            grid, cand = rs.GRIDS[fam]
            if fam in rs.SINGLE and isinstance(grid, list) and len(grid) > 1:
                u = unread_crossed_keys(fam, grid, cand, sers)
                if u is None:
                    skipped.add(fam)
                elif u:
                    i5.setdefault(str(s), {})[fam] = u
                d = duplicate_pairs(fam, grid, sers)
                if d:
                    dups.setdefault(str(s), {})[fam] = d
        old_cand = rs.GRIDS["martingale_dca"][1]
        i6[str(s)] = unread_crossed_keys("martingale_dca", OLD_MARTINGALE_GRID,
                                         old_cand, sers)
    i6_fail = [s for s, k in i6.items() if k != ["step"]]

    green = not (i1_fail or i2_fail or i3_fail or i4_fail or i5 or i6_fail)
    out = {"gate": "mc_f67_rule_fidelity", "verdict": "GREEN" if green else "RED",
           "R24": R24, "seeds": seeds,
           "I1_recycled_entry_served_on_seeds": i1_fail,
           "I2_replica_not_red_on_seeds": i2_fail,
           "I3_natural_reuse": r3, "I3_fixed_wrong_on_seeds": i3_fail,
           "I4_positions_moved": i4_fail,
           "I5_duplicate_configs": i5,
           "I6_old_martingale_unread_by_seed": i6, "I6_fail": i6_fail,
           "recorded_duplicate_pairs": dups,
           "not_evaluable_on_a_price_series": sorted(skipped)}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True, default=str), args.out)
    print(f"{out['verdict']}: I1 {len(i1_fail)} I2 {len(i2_fail)} I3 {len(i3_fail)} "
          f"I4 {len(i4_fail)} I5 {len(i5)} I6 {len(i6_fail)}; natural reuse {r3}")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
