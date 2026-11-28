"""CL-473 (F04, 2026-11-02) — the swing horizon, its trend filter, its scope and
its admission.

The gap: no daily cell had tested a 1-to-10-day hold, no rule carried a trend
filter, and the published fast-default swing families were absent. These tests
pin the mechanism on planted series, independently of the cache. Connors &
Alvarez's RSI(2) is admitted. Double 7s was built and measured, then refused
by addendum 533 R2's breadth conjunct (+0.18 against the ruled 0.5). The gate
`scripts/mc_cl473_swing_families.py` checks the same mechanism on real series
and carries the pre-registered admission simulation.
"""
from __future__ import annotations

import math

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import family_scope as fs
from adaptive_apex.research import shape_family_map as sfm
from adaptive_apex.research import theme_variants as tv

NEW = ("rsi2_trend",)


def _series(closes, start=0):
    return [(f"2020-{1 + (k // 28) % 12:02d}-{1 + k % 28:02d}#{k}", float(v))
            for k, v in enumerate(closes, start)]


def _pos(fam, s, p):
    fn, pos, out = rs.SINGLE[fam], 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = fn(s, i, p, pos)
        out.append(1 if pos else 0)
    return out


# ------------------------------------------------------------------ the rules
def test_wilder_rsi_is_the_smoothed_form_not_a_simple_average():
    # a long rise then two falls: Wilder's average remembers the rise, a
    # simple 2-bar average does not
    s = _series([100 + k for k in range(60)] + [150, 140])
    i = len(s) - 1
    r = rs._wilder_rsi(s, i, 2)
    assert r is not None and 0 < r < 100
    # simple 2-bar average of the last two changes: both losses -> RSI 0
    assert r > 1.0, "Wilder's smoothing keeps weight on the earlier gains"


def test_wilder_seed_truncation_is_negligible():
    s = _series([100 + 5 * math.sin(k / 3.0) + 0.1 * k for k in range(600)])
    i = len(s) - 1
    # reference: Wilder from the first bar
    n = 2
    ag = sum(max(s[j][1] - s[j - 1][1], 0) for j in range(1, n + 1)) / n
    al = sum(max(s[j - 1][1] - s[j][1], 0) for j in range(1, n + 1)) / n
    for j in range(n + 1, i + 1):
        d = s[j][1] - s[j - 1][1]
        ag = (ag * (n - 1) + max(d, 0)) / n
        al = (al * (n - 1) + max(-d, 0)) / n
    ref = 100 - 100 / (1 + ag / al)
    assert abs(rs._wilder_rsi(s, i, 2) - ref) < 1e-9


def test_the_trend_filter_is_an_element_with_an_off_arm():
    up = _series([100 + 0.5 * k for k in range(300)])
    down = _series([300 - 0.5 * k for k in range(300)])
    i = 299
    assert rs._trend_ok(up, i, 200) and not rs._trend_ok(down, i, 200)
    assert rs._trend_ok(down, i, 0), "trend 0 switches the filter off"
    assert not rs._trend_ok(up, 50, 200), "too short a history never admits"


def test_rsi2_enters_on_a_dip_in_an_uptrend_and_exits_on_the_bounce():
    closes = [100 + 0.3 * k for k in range(320)]
    closes += [closes[-1] - 3, closes[-1] - 6]                 # a 2-day dip
    closes += [closes[-1] + 8, closes[-1] + 9, closes[-1] + 10]  # the bounce
    s = _series(closes)
    p = rs.GRIDS["rsi2_trend"][1]
    pos = _pos("rsi2_trend", s, p)
    dip = len(closes) - 4 - rs.WARMUP
    assert pos[dip] == 1, "entered at the dip's close"
    assert pos[-1] == 0, "exited once the close cleared the 5-day average"


def test_rsi2_filtered_arm_stays_out_of_a_downtrend_the_open_arm_does_not():
    closes = [300 - 0.3 * k for k in range(320)]
    closes += [closes[-1] - 3, closes[-1] - 6, closes[-1] - 7]
    s = _series(closes)
    filt = _pos("rsi2_trend", s, {"trend": 200, "entry": 10, "exit_ma": 5})
    open_ = _pos("rsi2_trend", s, {"trend": 0, "entry": 10, "exit_ma": 5})
    assert sum(filt) == 0 and sum(open_) > 0


@pytest.mark.parametrize("fam", NEW)
def test_a_rule_never_reads_a_later_bar(fam):
    closes = [100 + 10 * math.sin(k / 4.0) + 0.2 * k for k in range(500)]
    s = _series(closes)
    p = rs.GRIDS[fam][1]
    full = _pos(fam, s, p)
    for cut in range(rs.WARMUP, len(s) - 1, 7):
        fut = s[:cut + 1] + [(d, 1.0) for d, _ in s[cut + 1:]]
        assert _pos(fam, fut, p)[cut - rs.WARMUP] == full[cut - rs.WARMUP]


@pytest.mark.parametrize("fam", NEW)
def test_rules_read_closes_only(fam):
    """R-CL473-2: no range input. A 2-tuple series is all a rule may read."""
    s = _series([100 + k % 9 for k in range(300)])
    assert all(len(r) == 2 for r in s)
    _pos(fam, s, rs.GRIDS[fam][1])


# ------------------------------------------------------- grids and the horizon
def test_the_grid_carries_the_filter_off_arm_and_the_published_candidate():
    g, cand = rs.GRIDS["rsi2_trend"]
    assert cand == {"trend": 200, "entry": 10, "exit_ma": 5}
    assert {x["trend"] for x in g} == {200, 0} and cand in g and len(g) == 4
    assert {x["entry"] for x in g} == {10, 5}


# --------------------------------------------------------- map, theme, scope
def test_shapes_and_theme_are_filed_and_marked_provisional():
    assert sfm.FAMILY_SHAPE["rsi2_trend"] == "oscillator_extreme"
    for f in NEW:
        assert sfm.theme_of(f) == "short_term_reversal"
        assert f in sfm.PROVISIONAL_SHAPES
        assert sfm.bias_of(f) == sfm.REVERSION


def _ctx():
    return fs.ScopeContext(root=".", pass_equities=(), aux={}, vix={})


@pytest.mark.parametrize("sym,iv,want", [
    ("SPY.US", "1d", True), ("AAPL.US", "1d", True), ("ISUS.LSE", "1d", True),
    ("BTC-USD.CC", "1d", False), ("EURUSD.FOREX", "1d", False),
    ("XAUUSD.FOREX", "1d", False), ("SPY.US", "1h", False),
    ("AAPL.US", "4h", False)])
def test_scope_is_daily_equity_only(sym, iv, want):
    for f in NEW:
        sc = _ctx().decide(f, sym, iv, "2026-11-02")
        assert sc.applies is want, (f, sym, iv, sc.reason)
        assert sc.stale_feed is None, "a close-only rule never parks on a feed"


def test_the_swing_family_rides_the_scoped_path():
    assert set(fs.SWING_FAMILIES) == set(NEW)
    assert set(NEW) <= set(fs.F04_FAMILIES)


def test_the_plan_admits_both_by_dated_ruling_and_keeps_the_cap():
    plan = tv.load(".")
    assert plan.cap == tv.RULED_CAP == 8
    for f in NEW:
        v = plan.allowed(f)
        assert v.allowed and v.admission is not None
        assert v.admission.ruled == "2026-11-02"
        assert "R-CL473-1" in v.admission.ruling and "PROVISIONAL" in v.admission.ruling
        assert "trend-0 arm" in v.admission.tests


def test_refused_candidates_are_not_hunted():
    import scripts.loop_background as lb
    fams = {f for _, f in lb.EFFECTS}
    assert set(NEW) <= fams
    for refused in ("double_seven", "ibs", "turtle_soup", "td_setup",
                    "cum_rsi2", "pct_b"):
        assert refused not in fams and refused not in rs.SINGLE


def test_the_loop_tables_carry_both():
    import scripts.loop_background as lb
    for f in NEW:
        assert f in lb.TURNOVER and f in lb.KU_HYPS and f in lb.E_FIELDS
        assert f in lb.FORM_BASIS
        assert lb.KU_HYPS[f][0] == sfm.FAMILY_SHAPE[f]
