"""CL-655 gate: the VRP path cache serves a path only for the series and the VIX it was computed from (F158).

Pre-registered in `research/R-CL655-vrp-path-key.md` section 7 (commit 3b5ca4bc, before this gate first ran).

  I1  EXACT: under the shipped `_vrp_path`, every `r_vrp_timing` position on S1..S7 equals the no-cache reference.
  I2  PLANT CAN FIRE: the HEAD span-key replica (D0) is wrong on S1 and on S4 in >= 95% of worlds.
  I3  COST: the shipped walk is no slower than 1.10x D0's on S7's shape; D2's overhead is reported.
  I4  BOUND: the cache never holds more than `VRP_CACHE_SERIES` series.
  I5  EMA: `_ema` under the shared helper equals its reference on CL-297's id-reuse shape; a same-object call hits.
  I6  DETERMINISM: two runs, one digest.

The D2-or-D1 decision (CL-859, `research/R-CL859-timing-verdict.md`) is a wall-clock reading, so it sits outside
the digest, beside the cost figures: inside it, a load-flipped decision turned I6 and the suite red with no code
change. It is still the point ratio of two sequential best-of-15 blocks. A paired, alternating-order 96.5% median
interval is computed and reported beside it; as the decision rule it failed its pre-registered J3 (section 11),
so it is not adopted, and which rule decides is with amos-assistant.

Scenarios: S1 two instruments of one span; S2 id reuse; S3 the VIX re-registered; S4 the store renewed without
`register_aux`; S5 a growing prefix; S6 an append to the same list; S7 an equal-content fresh list; S8 an interior
bar rewritten in place (the stated limit, reported and never an invariant).

Plants (each through the one `_vrp_path` that `r_vrp_timing` calls): --plant span_key (D0 restored: I1 RED);
--plant no_vix_identity (the series held, the VIX not checked: I1 RED on S4); --plant unbounded (no bound: I4 RED).
Twin: --plant healthy, the shipped code, GREEN.
"""
from __future__ import annotations

import argparse
import contextlib
import gc
import hashlib
import json
import math
import os
import random
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import run_specifications as rs  # noqa: E402

R24 = {
    "red": ["span_key: the HEAD key (first date, last date, bar count, VIX name) restored; I1 must read RED",
            "no_vix_identity: the series is held but the VIX dict is not checked; I1 must read RED on S4",
            "unbounded: VRP_CACHE_SERIES lifted; I4 must read RED"],
    "green": ["healthy: the shipped _vrp_path and _ema, GREEN on I1-I6"],
    "same_path": "every plant and the twin walk `run_specifications.r_vrp_timing`, which calls the module's "
                 "`_vrp_path`, on the same seeded worlds; a plant replaces only that one function or constant",
    "seeds": {"fixed": [20261111, 655], "fresh": "the run day, as --seed"},
}
WORLDS = 30
BARS = 700
PARAMS = {"look": 252, "hold": 63}
PLANTS = ("healthy", "span_key", "no_vix_identity", "unbounded")
OUT = os.path.join(REPO, "artifacts", "mc_cl655_vrp_path_key")
SHIPPED_PATH = rs._vrp_path


# ------------------------------------------------------------------ the designs compared
def d0_span_key(cache):
    """HEAD's `_vrp_path` as at 3b5ca4bc: its key verbatim, its cache the module's, so `register_aux` clears it."""
    def path(s, p):
        key = (s[0][0], s[-1][0], len(s), p.get("vix", "vix"))
        hit = cache.get(key)
        if hit is not None:
            return hit
        out = _compute(s, p, rs.load_aux())
        cache[key] = out
        return out
    return path


def d1_no_vix_identity(cache):
    """The series held (the shipped `_series_slot`), the VIX not checked: the no_vix_identity plant."""
    def path(s, p):
        name = p.get("vix", "vix")
        slot = rs._series_slot(cache, s, rs.VRP_CACHE_SERIES)
        hit = slot.get(name)
        if hit is not None:
            return hit[1]
        aux = rs.load_aux()
        out = _compute(s, p, aux)
        slot[name] = (aux.get(name), out)
        return out
    return path


def d2_content(cache):
    """D2: a content key rebuilt on every call, `tuple(s)`, plus the VIX dict's identity."""
    def path(s, p):
        name = p.get("vix", "vix")
        key = (tuple(s), name)
        hit = cache.get(key)
        if hit is not None and hit[0] is rs._AUX.get(name):
            return hit[1]
        aux = rs.load_aux()
        out = _compute(s, p, aux)
        cache[key] = (aux.get(name), out)
        return out
    return path


def _compute(s, p, aux):
    """The path's formula, computed with no cache (the reference, and the replicas' miss)."""
    name = p.get("vix", "vix")
    out = [None] * len(s)
    acc, sq = 0.0, [0.0] + [(100.0 * math.log(s[j][1] / s[j - 1][1])) ** 2 for j in range(1, len(s))]
    for j in range(len(s)):
        acc += sq[j]
        if j >= 21:
            acc -= sq[j - 21]
        if j < 21:
            continue
        v = rs._aux_before(name, s[j][0], aux)
        if v is not None and v > 0:
            out[j] = v * v / 12.0 - acc
    return out


# ------------------------------------------------------------------ worlds
def _dates(n, start=730120):
    out, d = [], start
    import datetime as _dt
    while len(out) < n:
        day = _dt.date.fromordinal(d)
        if day.weekday() < 5:
            out.append(day.isoformat())
        d += 1
    return out


def _series(rng, dates, vol):
    px, out = 100.0, []
    for d in dates:
        px *= math.exp(rng.gauss(0.0002, vol))
        out.append((d, px))
    return out


def _vix(rng, dates):
    # a persistent VIX so the premium crosses its median both ways
    v, out = 18.0, {}
    for d in dates:
        v = max(9.0, min(60.0, v + 0.15 * (18.0 - v) + rng.gauss(0, 1.6)))
        out[d] = v
    return out


@contextlib.contextmanager
def _store(vix):
    """Hand the rules a store holding only `vix`, as a fixture does: `_AUX_STAMP` empty means load_aux returns it."""
    old = (rs._AUX, rs._AUX_STAMP)
    rs._AUX, rs._AUX_STAMP = {"vix": dict(vix)}, ()
    rs._VRP_CACHE.clear()
    try:
        yield
    finally:
        rs._AUX, rs._AUX_STAMP = old
        rs._VRP_CACHE.clear()


@contextlib.contextmanager
def _patched(path_fn=None, bound=None):
    old_fn, old_bound = rs._vrp_path, rs.VRP_CACHE_SERIES
    if path_fn is not None:
        rs._vrp_path = path_fn
    if bound is not None:
        rs.VRP_CACHE_SERIES = bound
    try:
        yield
    finally:
        rs._vrp_path, rs.VRP_CACHE_SERIES = old_fn, old_bound


def walk(s):
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = rs.r_vrp_timing(s, i, PARAMS, pos)
        out.append(1 if pos else 0)
    return out


def ref_walk(s):
    """The no-cache reference: the formula on the store as it stands, computed once for this walk."""
    fixed = _compute(s, PARAMS, rs._AUX)
    with _patched(lambda s_, p_: fixed):
        return walk(s)


def scenarios(rng):
    """One world. Returns {scenario: (wrong positions, positions compared)} under whatever `_vrp_path` is live."""
    dates = _dates(BARS)
    vix = _vix(rng, dates)
    res = {}

    def cmp(name, s):
        got, want = walk(s), ref_walk(s)
        w, n = res.get(name, (0, 0))
        res[name] = (w + sum(x != y for x, y in zip(got, want)), n + len(want))

    with _store(vix):
        a, b = _series(rng, dates, 0.012), _series(rng, dates, 0.020)
        cmp("S1", a)
        cmp("S1", b)
        for _ in range(4):                      # S2: free a list and allocate one of the same length in turn
            x = _series(rng, dates, rng.choice((0.008, 0.015, 0.025)))
            cmp("S2", x)
            del x
            gc.collect()
        cmp("S3", a)                            # warm a's entry, then re-register a different VIX
        rs.register_aux("vix", _vix(rng, dates))
        cmp("S3", a)
        renewed = {"vix": _vix(rng, dates)}     # S4: the store renewed (new dicts), nobody clears the cache
        rs._AUX = renewed
        cmp("S4", a)
        for k in (500, 600, BARS):              # S5: the forward's growing prefix
            cmp("S5", a[:k])
        c = list(a[:-60])                       # S6: an append to the same list object
        cmp("S6", c)
        for row in a[-60:]:
            c.append(row)
        cmp("S6", c)
        cmp("S7", list(a))                      # S7: equal content, a fresh list
        d = list(a)                             # S8: an interior bar rewritten in place (the stated limit)
        cmp("S8", d)
        d[300] = (d[300][0], d[300][1] * 1.6)
        cmp("S8", d)
    return res


def run_design(make, seed, worlds):
    rng = random.Random(seed)
    per = {}
    with _patched(make(rs._VRP_CACHE) if make else None):
        for _ in range(worlds):
            got = scenarios(rng)
            for k, (w, n) in got.items():
                per.setdefault(k, []).append((w, n))
    return per


def _hit_cost(make, seed, calls=20000):
    """Seconds per cache-HIT call of `_vrp_path` (the cost every flat bar pays), best of five."""
    rng = random.Random(seed)
    dates = _dates(1733)
    vix = _vix(rng, dates)
    s = _series(rng, dates, 0.012)
    best = None
    with _store(vix), _patched(make(rs._VRP_CACHE) if make else None):
        fn = rs._vrp_path
        fn(s, PARAMS)
        for _ in range(5):
            t = time.perf_counter()
            for _ in range(calls):
                fn(s, PARAMS)
            dt = (time.perf_counter() - t) / calls
            best = dt if best is None else min(best, dt)
    return best


def _walk_cost(make, seed, repeats=15):
    rng = random.Random(seed)
    dates = _dates(1733)
    vix = _vix(rng, dates)
    s = _series(rng, dates, 0.012)
    best = None
    with _store(vix), _patched(make(rs._VRP_CACHE) if make else None):
        walk(s)                                    # warm
        for _ in range(repeats):
            t = time.perf_counter()
            walk(s)
            dt = time.perf_counter() - t
            best = dt if best is None else min(best, dt)
    return best


def _paired_overhead(seed, repeats=15, other=d2_content):
    """CL-859: the per-pair overhead of `other` over the shipped walk, SORTED. Each repeat times one shipped walk
    and one `other` walk back to back, the shipped first on even repeats and second on odd ones, so load that
    drifts between pairs moves both legs of a pair alike (Laaber et al. 2019: same instance, randomized order).
    `other=None` times the shipped walk against itself (the cheap design). Pre-registered in
    `research/R-CL859-timing-verdict.md` section 10.1."""
    rng = random.Random(seed)
    dates = _dates(1733)
    vix = _vix(rng, dates)
    s = _series(rng, dates, 0.012)
    with _store(vix):
        fns = {"shipped": SHIPPED_PATH, "other": other({}) if other else SHIPPED_PATH}   # its own cache
        for fn in fns.values():                    # warm both
            with _patched(fn):
                walk(s)
        ratios = []
        for k in range(repeats):
            t = {}
            for name in (("shipped", "other") if k % 2 == 0 else ("other", "shipped")):
                with _patched(fns[name]):
                    t0 = time.perf_counter()
                    walk(s)
                    t[name] = time.perf_counter() - t0
            ratios.append((t["other"] - t["shipped"]) / t["shipped"])
    return sorted(ratios)


def median_interval(ratios):
    """A distribution-free interval for the median of `ratios` (Thompson 1936): order statistics k and n+1-k,
    k the largest with P(B < k) <= 0.025, B ~ Binomial(n, 0.5). For n = 15 that is the 4th and the 12th
    (1-indexed), covering the median with probability 1 - 2 x 576/32768 = 0.9648. Chosen a priori,
    `research/R-CL859-timing-verdict.md` section 10.1."""
    xs = sorted(ratios)
    n = len(xs)
    cdf, k = 0.0, 0
    while k < n // 2:
        cdf += math.comb(n, k) / 2 ** n             # P(B <= k)
        if cdf > 0.025:
            break
        k += 1
    k = max(k, 1)                                   # the k-th smallest, 1-indexed: P(B < k) <= 0.025
    return (xs[k - 1], xs[n - k])


def decide(exact_designs, d2_s8_wrong, interval):
    """The CL-655 rule fixed before its first run (`research/R-CL655-vrp-path-key.md` section 7): D2 only if it is
    exact on S1-S7 and on S8, AND the upper end of `interval` is under 0.10 (the pre-registered line, unchanged).
    `run` passes the point ratio as `(p, p)`; the paired interval was pre-registered as the reading (CL-859,
    research section 10) and failed J3, so it is not passed until amos-assistant rules (section 11)."""
    if "D2" in exact_designs and d2_s8_wrong == 0 and interval[1] < 0.10:
        return "D2"
    return "D1_shipped" if "D1_shipped" in exact_designs else "none exact: drop"


def _bound_check(bound=None):
    rng = random.Random(1)
    dates = _dates(300)
    held, peak = [], 0
    with _store(_vix(rng, dates)), _patched(bound=bound):
        for _ in range(100):
            s = _series(rng, dates, 0.01)
            held.append(s)
            rs._vrp_path(s, PARAMS)
            peak = max(peak, len(rs._VRP_CACHE))
    return peak


def _ema_check(seed):
    rng = random.Random(seed)
    cache = rs._ema.__defaults__[0]
    cache.clear()
    wrong = reused = 0
    seen = set()
    for _ in range(200):
        s = [(str(k), 100 * math.exp(rng.gauss(0, 0.3))) for k in range(700)]
        got = rs._ema(s, 650, 26)
        vals, sma = None, sum(v for _, v in s[:26]) / 26
        vals, a = sma, 2.0 / 27.0
        for j in range(26, 651):
            vals = a * s[j][1] + (1 - a) * vals
        wrong += not math.isclose(got, vals, rel_tol=1e-12)
        reused += id(s) in seen
        seen.add(id(s))
        del s
    t = [(str(k), float(k + 1)) for k in range(100)]
    rs._ema(t, 60, 9)
    before = cache[id(t)][4].get(9)
    hit = rs._ema(t, 61, 9) is not None and cache[id(t)][4].get(9) is before
    cache.clear()
    return {"wrong": wrong, "of": 200, "ids_reused": reused, "same_object_hit": bool(hit)}


def run(plant, seed, worlds=WORLDS):
    make = {"healthy": None, "span_key": d0_span_key, "no_vix_identity": d1_no_vix_identity,
            "unbounded": None}[plant]
    bound = 10 ** 9 if plant == "unbounded" else None
    with _patched(bound=bound):
        live = run_design(make, seed, worlds)
    d0 = run_design(d0_span_key, seed, worlds)
    d2 = run_design(d2_content, seed, worlds)
    shipped = run_design(None, seed, worlds)

    def wrong_worlds(per, sc):
        return sum(1 for w, _ in per.get(sc, []) if w)

    exact = ("S1", "S2", "S3", "S4", "S5", "S6", "S7")
    i1 = {sc: sum(w for w, _ in live[sc]) for sc in exact}
    peak = _bound_check(bound)
    cost = {"shipped": _walk_cost(None, seed), "D0": _walk_cost(d0_span_key, seed),
            "D2": _walk_cost(d2_content, seed)}
    ema = _ema_check(seed)
    designs = {name: {sc: [sum(w for w, _ in per[sc]), sum(n for _, n in per[sc]), wrong_worlds(per, sc)]
                      for sc in sorted(per)} for name, per in (("D0", d0), ("D1_shipped", shipped), ("D2", d2))}
    verdict = {
        "I1": all(v == 0 for v in i1.values()),
        "I2": wrong_worlds(d0, "S1") >= 0.95 * worlds and wrong_worlds(d0, "S4") >= 0.95 * worlds,
        "I3": cost["shipped"] <= 1.10 * cost["D0"],
        "I4": peak <= rs.VRP_CACHE_SERIES,
        "I5": ema["wrong"] == 0 and ema["same_object_hit"],
    }
    exact_designs = [n for n in ("D1_shipped", "D2") if all(designs[n][sc][0] == 0 for sc in exact)]
    d2_overhead = (cost["D2"] - cost["shipped"]) / cost["shipped"]
    # CL-859: the decision rests on a wall-clock reading, so it is kept OUT of the digest (I6 is about the
    # deterministic facts); the facts it rests on, `exact_designs` and D2's S8 count, stay in. It is still read on
    # the POINT ratio: the paired-interval rule failed its pre-registered J3 (research section 11) and is reported
    # beside it, not adopted; which rule decides is with amos-assistant.
    interval = median_interval(_paired_overhead(seed))
    decision = decide(exact_designs, designs["D2"]["S8"][0], (d2_overhead, d2_overhead))
    body = {"plant": plant, "seed": seed, "worlds": worlds, "bars": BARS, "I1_wrong_by_scenario": i1,
            "designs_wrong_total_compared_worlds": designs, "cache_peak": peak, "bound": rs.VRP_CACHE_SERIES,
            "ema": ema, "verdict": {k: v for k, v in verdict.items() if k != "I3"},
            "exact_designs": exact_designs}
    # CL-859: I3 is a wall-clock ratio too; inside the digest it made I6 read RED under load (research section 11).
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    body["verdict"]["I3"] = verdict["I3"]
    body["decision"] = decision
    body["d2_paired_overhead_median_interval"] = [round(x, 3) for x in interval]
    body["cost_seconds_per_walk_1733"] = {k: round(v, 5) for k, v in cost.items()}
    body["d2_overhead_vs_shipped"] = round(d2_overhead, 3)
    body["hit_cost_us_per_call"] = {k: round(1e6 * _hit_cost(m, seed), 2) for k, m in
                                    (("shipped", None), ("D0", d0_span_key), ("D2", d2_content))}
    body["digest"] = digest
    return body


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", choices=PLANTS, default="healthy")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--out", action="store_true", help="write the record under artifacts")
    a = ap.parse_args(argv)
    first = run(a.plant, a.seed, a.worlds)
    second = run(a.plant, a.seed, a.worlds)
    first["verdict"]["I6"] = first["digest"] == second["digest"]
    green = all(first["verdict"].values())
    first["gate"] = "GREEN" if green else "RED"
    print(json.dumps(first, indent=1, sort_keys=True))
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(first, indent=1, sort_keys=True),
                                 os.path.join(OUT, f"gate_{a.plant}_seed{a.seed}.json"))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
