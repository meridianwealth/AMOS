"""F158 / CL-655: the VRP path cache serves a path only for the series and the VIX dict it was computed from.

`run_specifications._vrp_path` was keyed on `(first date, last date, bar count, VIX name)`, so two instruments cut
to one window shared a path (SPUS.US and HLAL.US on their common window: 1,733 bars each, identical dates). The
plants below fail on that key, and the twin passes on it and on the fix. Research:
`research/R-CL655-vrp-path-key.md`; gate: `scripts/mc_cl655_vrp_path_key.py`.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import math
import os
import random
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

import run_specifications as rs  # noqa: E402

PARAMS = {"look": 252, "hold": 63}


def _dates(n):
    out, d = [], dt.date(2018, 1, 1)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _series(seed, dates, vol):
    rng, px, out = random.Random(seed), 100.0, []
    for d in dates:
        px *= math.exp(rng.gauss(0.0002, vol))
        out.append((d, px))
    return out


def _vix(seed, dates):
    rng, v, out = random.Random(seed), 18.0, {}
    for d in dates:
        v = max(9.0, min(60.0, v + 0.15 * (18.0 - v) + rng.gauss(0, 1.6)))
        out[d] = v
    return out


@contextlib.contextmanager
def _store(vix):
    old = (rs._AUX, rs._AUX_STAMP)
    rs._AUX, rs._AUX_STAMP = {"vix": dict(vix)}, ()
    rs._VRP_CACHE.clear()
    try:
        yield
    finally:
        rs._AUX, rs._AUX_STAMP = old
        rs._VRP_CACHE.clear()


def _reference(s):
    """The path's formula with no cache, on the store as it stands."""
    out, acc = [None] * len(s), 0.0
    sq = [0.0] + [(100.0 * math.log(s[j][1] / s[j - 1][1])) ** 2 for j in range(1, len(s))]
    for j in range(len(s)):
        acc += sq[j]
        if j >= 21:
            acc -= sq[j - 21]
        if j < 21:
            continue
        v = rs._aux_before("vix", s[j][0], rs._AUX)
        if v is not None and v > 0:
            out[j] = v * v / 12.0 - acc
    return out


def _walk(s):
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = rs.r_vrp_timing(s, i, PARAMS, pos)
        out.append(1 if pos else 0)
    return out


def test_plant_two_series_of_one_span_each_get_their_own_path():
    """PLANT: two instruments on identical dates (one span) with different prices. The second must be served
    ITS OWN realised variance, and its decisions must equal the no-cache reference."""
    dates = _dates(700)
    a, b = _series(1, dates, 0.012), _series(2, dates, 0.020)
    assert (a[0][0], a[-1][0], len(a)) == (b[0][0], b[-1][0], len(b))
    with _store(_vix(3, dates)):
        rs._vrp_path(a, PARAMS)
        assert rs._vrp_path(b, PARAMS) == _reference(b)
        rs._VRP_CACHE.clear()
        want = _walk(b)
        rs._VRP_CACHE.clear()
        _walk(a)
        assert _walk(b) == want


def test_plant_a_renewed_store_is_a_miss_without_any_clear():
    """PLANT: the store renewed from its files (new dicts, as `load_aux` does on a changed file) with nobody
    clearing the cache. The path must be rebuilt from the VIX the store now holds."""
    dates = _dates(700)
    a = _series(4, dates, 0.015)
    with _store(_vix(5, dates)):
        rs._vrp_path(a, PARAMS)
        rs._AUX = {"vix": _vix(6, dates)}
        assert rs._vrp_path(a, PARAMS) == _reference(a)


def test_plant_the_cache_is_bounded():
    """PLANT: a standing loop sees many series; the cache keeps at most VRP_CACHE_SERIES of them."""
    dates = _dates(120)
    held = []
    with _store(_vix(7, dates)):
        bound = getattr(rs, "VRP_CACHE_SERIES", 32)     # HEAD had no bound: the plant fails on the count
        for k in range(bound + 20):
            s = _series(100 + k, dates[:60 + k], 0.01)  # one span each, or HEAD's key collapses them to one
            held.append(s)
            rs._vrp_path(s, PARAMS)
        assert len(rs._VRP_CACHE) <= bound


def test_twin_the_same_object_and_vix_are_served_from_the_cache():
    """TWIN: the same series object under the same VIX is a hit, the very path built for it, and equals the
    reference. This holds before and after the fix."""
    dates = _dates(700)
    a = _series(8, dates, 0.012)
    with _store(_vix(9, dates)):
        first = rs._vrp_path(a, PARAMS)
        assert rs._vrp_path(a, PARAMS) is first
        assert first == _reference(a)


def test_register_aux_still_clears_and_a_new_list_recomputes():
    """`register_aux` still clears the cache (the forward relies on it, addendum 1146), and an append to the same
    list or a fresh equal list is never served a stale path."""
    dates = _dates(700)
    a = _series(10, dates, 0.012)
    with _store(_vix(11, dates)):
        rs._vrp_path(a, PARAMS)
        rs.register_aux("vix", _vix(12, dates))
        assert len(rs._VRP_CACHE) == 0
        c = list(a[:-40])
        rs._vrp_path(c, PARAMS)
        c.extend(a[-40:])
        assert rs._vrp_path(c, PARAMS) == _reference(c)
        assert rs._vrp_path(list(a), PARAMS) == _reference(a)


def test_ema_shares_the_series_slot_rule():
    """`_ema` reads the same `_series_slot`: its cache entry is the slot's tuple, holding its series."""
    s = [(str(k), float(k + 1)) for k in range(100)]
    cache = rs._ema.__defaults__[0]
    cache.clear()
    rs._ema(s, 60, 9)
    ent = cache[id(s)]
    assert ent[0] is s and 9 in ent[4]
    cache.clear()


@pytest.mark.parametrize("plant,bad", [("healthy", None), ("span_key", "I1"), ("no_vix_identity", "I1"),
                                       ("unbounded", "I4")])
def test_gate_plants_red_and_twin_green(plant, bad):
    """The gate on a few worlds: the twin GREEN, each plant RED on its own invariant. I3 (a wall-clock ratio) is
    the gate's to read on a quiet machine and is not asserted here, where a loaded machine flaked it once."""
    import mc_cl655_vrp_path_key as gate
    body = gate.run(plant, 655, worlds=3)
    failed = {k for k, v in body["verdict"].items() if not v and k != "I3"}
    assert failed == (set() if bad is None else {bad}), body["verdict"]
    # CL-859: the decision is a wall-clock reading, the gate's to read like I3; asserted here are the deterministic
    # facts it rests on (both designs exact; D2 exact on S8 too), and `decide` itself below on fixed samples.
    assert body["exact_designs"] == ["D1_shipped", "D2"]
    assert body["designs_wrong_total_compared_worlds"]["D2"]["S8"][0] == 0
    assert body["decision"] in ("D1_shipped", "D2")


def test_cl859_decision_and_interval_are_outside_the_digest():
    """CL-859 PLANT: the decision and I3 rest on wall-clock ratios and sat inside the digest, so I6 ("two runs,
    one digest") read RED whenever load flipped either. Two runs whose timing reads differ must still hash alike."""
    import mc_cl655_vrp_path_key as gate
    old = gate.__dict__.get("decide"), gate._walk_cost
    slow = {None: 2.0}                                           # the shipped walk read 2x D0's: I3 False
    try:
        gate.decide = lambda *a: "D2"                            # a timing read that picks D2
        gate._walk_cost = lambda make, seed, repeats=15: slow.get(make, 1.0)
        first = gate.run("healthy", 655, worlds=2)
        gate.decide = lambda *a: "D1_shipped"                    # one that keeps D1
        gate._walk_cost = lambda make, seed, repeats=15: 1.0     # and I3 True
        second = gate.run("healthy", 655, worlds=2)
    finally:
        if old[0] is None:
            del gate.decide
        else:
            gate.decide = old[0]
        gate._walk_cost = old[1]
    assert (first["decision"], second["decision"]) == ("D2", "D1_shipped")
    assert (first["verdict"]["I3"], second["verdict"]["I3"]) == (False, True)
    assert first["digest"] == second["digest"]


def test_cl859_decide_reads_the_upper_end():
    """CL-859: D2 only when the upper end of what it is handed sits under CL-655's pre-registered 0.10 (`run` hands
    the point ratio as (p, p) until the interval rule is ruled, research section 11). TWIN: under the line picks
    D2. PLANT: an interval that straddles the line keeps D1."""
    import mc_cl655_vrp_path_key as gate
    exact = ["D1_shipped", "D2"]
    assert gate.decide(exact, 0, (-0.04, 0.06)) == "D2"
    assert gate.decide(exact, 0, (0.05, 0.12)) == "D1_shipped"
    assert gate.decide(exact, 0, (0.25, 0.40)) == "D1_shipped"
    assert gate.decide(exact, 1, (-0.04, 0.06)) == "D1_shipped"          # D2 wrong on S8
    assert gate.decide(["D1_shipped"], 0, (-0.04, 0.06)) == "D1_shipped"
    assert gate.decide([], 0, (-0.04, 0.06)) == "none exact: drop"


def test_cl859_median_interval_order_statistics():
    """n = 15: the 4th and 12th of the sorted sample (coverage 0.9648, research section 10.1); unsorted input is
    sorted; n = 30: the 10th and 21st (P(B <= 9) = 0.0214, P(B <= 10) = 0.0494)."""
    import mc_cl655_vrp_path_key as gate
    xs = list(range(15))
    assert gate.median_interval(list(reversed(xs))) == (3, 11)
    assert gate.median_interval(list(range(30))) == (9, 20)
