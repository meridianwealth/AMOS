"""F67-LIBRARY-RULE-FIDELITY (CL-297, CL-206; ledger addendum of 2026-10-19).

CL-297: `run_specifications._ema` cached each series' EMA under the list's
`id()`, so a freed list whose id was recycled was served ANOTHER series' EMA.
The cache now holds the series it computed from and serves an entry only to
that same object, unchanged in length and endpoints.

CL-206 (its trial-count half): a grid may not cross a parameter its rule never
reads. The check runs over EVERY family in `GRIDS`, not only martingale_dca: two
configs whose positions coincide on every seeded series are one trial counted
twice. A path that never enters on a price-only series is not evidence of
duplication (the auxiliary-feed families need data a price series lacks), and
is named rather than counted.
"""
import datetime
import math
import random

import scripts.run_specifications as rs


def _series(seed, n=900, start=100.0):
    rnd = random.Random(seed)
    px, out = start, []
    day = datetime.date(2015, 1, 5)
    for k in range(n):
        px *= math.exp(rnd.gauss(0.0002, 0.02))
        out.append((day.isoformat(), px))
        day += datetime.timedelta(days=3 if day.weekday() == 4 else 1)
    return out


def _ema_ref(s, i, n):
    """The convention `_ema` states, computed with no cache at all."""
    if len(s) < n or i < n - 1:
        return None
    v = sum(x for _, x in s[:n]) / n
    a = 2.0 / (n + 1.0)
    for j in range(n, i + 1):
        v = a * s[j][1] + (1 - a) * v
    return v


def _plant_recycled_id(old, new):
    """Move every cache entry computed from `old` to the key `new` would have
    if CPython had handed `new` the freed `old`'s id — whatever the key's
    shape (the defect's `(id, n)` tuple or an id alone)."""
    cache = rs._ema.__defaults__[0]
    for k in list(cache):
        if k == id(old):
            cache[id(new)] = cache.pop(k)
        elif isinstance(k, tuple) and k and k[0] == id(old):
            cache[(id(new),) + k[1:]] = cache.pop(k)


def test_plant_an_entry_under_a_recycled_id_is_never_served():
    """RED on the defect: the planted entry is A's EMA under B's id."""
    rs._ema.__defaults__[0].clear()
    a, b = _series(1), _series(2, start=40.0)
    assert rs._ema(a, 600, 26) is not None
    _plant_recycled_id(a, b)
    got = rs._ema(b, 600, 26)
    assert math.isclose(got, _ema_ref(b, 600, 26), rel_tol=1e-12), (
        got, _ema_ref(b, 600, 26), _ema_ref(a, 600, 26))


def test_twin_the_same_object_is_served_from_the_cache():
    """GREEN twin: the same path, healthy — a repeat read of one unchanged
    series is a cache hit and equals the reference."""
    rs._ema.__defaults__[0].clear()
    b = _series(2, start=40.0)
    first = rs._ema(b, 600, 26)
    entries = dict(rs._ema.__defaults__[0])
    second = rs._ema(b, 601, 26)
    assert math.isclose(first, _ema_ref(b, 600, 26), rel_tol=1e-12)
    assert math.isclose(second, _ema_ref(b, 601, 26), rel_tol=1e-12)
    assert dict(rs._ema.__defaults__[0]).keys() == entries.keys()


def test_a_series_grown_in_place_is_recomputed():
    rs._ema.__defaults__[0].clear()
    s = _series(3, n=700)
    rs._ema(s, 650, 12)
    s.extend(_series(4, n=50, start=s[-1][1]))
    assert math.isclose(rs._ema(s, 740, 12), _ema_ref(s, 740, 12),
                        rel_tol=1e-12)


def test_an_endpoint_rewritten_in_place_is_recomputed():
    rs._ema.__defaults__[0].clear()
    s = _series(5, n=700)
    rs._ema(s, 650, 12)
    s[-1] = (s[-1][0], s[-1][1] * 3.0)
    assert math.isclose(rs._ema(s, 699, 12), _ema_ref(s, 699, 12),
                        rel_tol=1e-12)


def test_the_cache_is_bounded():
    """A standing loop sees thousands of series; the defect's cache grew
    with every one of them."""
    rs._ema.__defaults__[0].clear()
    keep = []
    for k in range(rs.EMA_CACHE_SERIES + 20):
        s = _series(100 + k, n=80)
        keep.append(s)
        rs._ema(s, 70, 9)
    assert len(rs._ema.__defaults__[0]) <= rs.EMA_CACHE_SERIES


def test_macd_positions_follow_their_own_series_across_a_recycled_id():
    """End to end through the rule: macd on B after A's entries were left
    under B's id equals macd on B with a cleared cache."""
    p = rs.GRIDS["macd"][1]
    a, b = _series(11), _series(12, start=7.0)
    rs._ema.__defaults__[0].clear()
    truth = [rs.SINGLE["macd"](b, i, p, 0) for i in range(rs.WARMUP, len(b))]
    rs._ema.__defaults__[0].clear()
    for i in range(rs.WARMUP, len(a)):
        rs.SINGLE["macd"](a, i, p, 0)
    _plant_recycled_id(a, b)
    got = [rs.SINGLE["macd"](b, i, p, 0) for i in range(rs.WARMUP, len(b))]
    assert got == truth


def _unread(fam, grid, cand):
    """The gate's own detector (`scripts/mc_f67_rule_fidelity.py`), on the
    test's seeds: the crossed keys the rule never reads, None where the rule
    never trades on a price series."""
    import scripts.mc_f67_rule_fidelity as g
    sers = [g.series(seed, 900) for seed in (21, 22, 23, 24, 25, 26)]
    return g.unread_crossed_keys(fam, grid, cand, sers)


def test_plant_a_grid_crossing_an_unread_parameter_is_caught():
    """RED plant on the detector itself: the pre-F67 martingale grid."""
    old = [{"step": st, "take": tk, "look": 63}
           for st in (0.05, 0.10) for tk in (0.05, 0.10)]
    assert _unread("martingale_dca", old, rs.GRIDS["martingale_dca"][1]) == ["step"]


def test_twin_a_rare_coincidence_is_not_an_unread_parameter():
    """bollinger N=50 k=2.5 coincides at pct 0.10 and 0.20 on some synthetic
    samples; pct is read, and the extremes show it."""
    cand = {"N": 50, "k": 2.5, "pct": 0.20}
    grid = [dict(cand, pct=0.10), cand]
    assert _unread("bollinger_squeeze", grid, cand) == []


def test_no_grid_in_the_library_crosses_an_unread_parameter():
    """GREEN twin over every family the runner can score on a price series."""
    found = {}
    for fam in sorted(rs.GRIDS):
        grid, cand = rs.GRIDS[fam]
        if fam not in rs.SINGLE or not isinstance(grid, list) or len(grid) < 2:
            continue
        u = _unread(fam, grid, cand)
        if u:
            found[fam] = u
    assert not found, found


def test_martingale_candidate_identity_is_unchanged():
    """The candidate keeps its params, so its strategy signature and every
    pool id built from it are the ones already on the stores."""
    grid, cand = rs.GRIDS["martingale_dca"]
    assert cand == {"step": 0.05, "take": 0.10, "look": 63}
    assert cand in grid and len(grid) == 2
