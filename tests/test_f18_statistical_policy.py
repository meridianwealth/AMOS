"""F18 STATISTICAL-POLICY (CL-15, CL-97): the sufficiency attribution and the
outlier policy, pinned on hand-built inputs whose answers are known."""

from __future__ import annotations

import math
import os
import random

import pytest

from adaptive_apex.research import outlier_policy as op
from adaptive_apex.research import sufficiency_attribution as sa

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------- CL-15 the door's own arithmetic

@pytest.mark.parametrize("obs,c,sk,ku", [
    (1100, 0.0, 0.0, 3.0), (1917, 0.0, -0.8, 9.0), (240, 0.01, 0.3, 4.0),
    (47112, 0.0, -2.0, 25.0)])
def test_minimum_detectable_sharpe_is_mintrls_exact_inverse(obs, c, sk, ku):
    from adaptive_apex.research.deflated_sharpe import (
        minimum_detectable_sharpe, minimum_track_record_length)
    sr = minimum_detectable_sharpe(observations=obs, threshold=c,
                                   skewness=sk, kurtosis=ku)
    assert sr > c
    assert minimum_track_record_length(sharpe=sr, threshold=c, skewness=sk,
                                       kurtosis=ku) == pytest.approx(obs, rel=1e-9)


def test_the_certifiable_annual_sharpe_does_not_fall_with_more_bars():
    """Merton 1980 in the estate's own arithmetic: the same calendar span
    sampled k times as often certifies the same ANNUAL Sharpe."""
    from adaptive_apex.research.deflated_sharpe import minimum_detectable_sharpe
    years = 1917 / 252
    annual = [minimum_detectable_sharpe(observations=years * 252 * k,
                                        threshold=0.0, skewness=0.0,
                                        kurtosis=3.0) * math.sqrt(252 * k)
              for k in (1, 7, 26)]
    assert max(annual) - min(annual) < 0.005
    # and four times the span halves it
    four = minimum_detectable_sharpe(observations=4 * years * 252, threshold=0.0,
                                     skewness=0.0, kurtosis=3.0) * math.sqrt(252)
    assert four == pytest.approx(annual[0] / 2, rel=0.01)


def test_minimum_detectable_sharpe_refuses_what_it_cannot_answer():
    from adaptive_apex.research.deflated_sharpe import (
        DeflatedSharpeMisuse, minimum_detectable_sharpe)
    with pytest.raises(DeflatedSharpeMisuse):
        minimum_detectable_sharpe(observations=1, threshold=0.0,
                                  skewness=0.0, kurtosis=3.0)
    with pytest.raises(DeflatedSharpeMisuse):   # kurtosis outruns the evidence
        minimum_detectable_sharpe(observations=10, threshold=0.0,
                                  skewness=0.0, kurtosis=40.0)


# ------------------------------------------------------------- CL-15 reader

def _row(state, value, threshold, reason, interval="1d", others=None):
    doors = {"sample_sufficiency": state}
    doors.update(others or {})
    return {"strategy_id": "S", "interval": interval, "g1_doors": doors,
            "g1_door_values": {"sample_sufficiency": {
                "state": state, "value": value, "threshold": threshold,
                "reason": reason}}}


def test_a_holdout_sharpe_at_or_below_zero_reads_never_not_short():
    # door_records persists inf as None and keeps the fact in the reason
    r = sa.read_row(_row("FAILED", 2346.0, None,
                         "2346 observations against a MinTRL of inf"))
    assert r.reading == sa.NEVER and r.calendar_multiple is None


def test_short_and_sufficient_are_read_from_the_doors_own_pair():
    short = sa.read_row(_row("FAILED", 1000.0, 4000.0, "x"))
    ok = sa.read_row(_row("PASSED", 1000.0, 500.0, "x"))
    assert short.reading == sa.SHORT and short.calendar_multiple == 4.0
    assert ok.reading == sa.SUFFICIENT


def test_the_sharpe_multiple_inverts_mintrls_inverse_square_law():
    r = sa.read_row(_row("FAILED", 1001.0, 4001.0, "x"))
    assert r.sharpe_multiple == pytest.approx(2.0)


def test_a_row_without_a_door_record_is_unrecorded_never_guessed():
    r = sa.read_row({"strategy_id": "S", "g1_doors": {"sample_sufficiency": "FAILED"}})
    assert r.reading == sa.UNRECORDED and r.sole_killer


def test_an_unevaluable_door_is_unavailable():
    r = sa.read_row(_row("CANNOT_EVALUATE", None, None, "MinTRL unavailable"))
    assert r.reading == sa.UNAVAILABLE


def test_breadth_is_capped_at_one_over_rho():
    assert sa.instruments_for_sharpe_multiple(2.0, 0.0) == pytest.approx(4.0)
    # m^2 rho = 4 * 0.3 >= 1: no number of instruments suffices
    assert sa.instruments_for_sharpe_multiple(2.0, 0.3) is None
    # m = 1.5: M = 2.25 * 0.7 / (1 - 0.675)
    assert sa.instruments_for_sharpe_multiple(1.5, 0.3) == pytest.approx(
        2.25 * 0.7 / (1 - 0.675))
    with pytest.raises(sa.SufficiencyAttributionMisuse):
        sa.instruments_for_sharpe_multiple(2.0, 1.0)


def test_attribution_tallies_readings_bands_and_sole_killers():
    rows = [_row("FAILED", 1000.0, None, "1000 observations against a MinTRL of inf"),
            _row("FAILED", 1000.0, 1500.0, "x"),                # x1.5
            _row("FAILED", 1000.0, 20000.0, "x", interval="15m",
                 others={"kc1_risk_gate": "FAILED"}),          # x20, not sole
            _row("PASSED", 1000.0, 900.0, "x")]
    a = sa.attribute(rows, rhos=(0.0, 0.3)).as_record()
    assert a["by_reading"] == {"NEVER": 1, "SHORT": 2, "SUFFICIENT": 1}
    assert a["sole_killer"] == {"NEVER": 1, "SHORT": 1}
    assert a["short_calendar_bands"]["x1-x2"] == 1
    assert a["short_calendar_bands"]["x10-xinf"] == 1
    assert a["short_breadth"]["rho=0.3"]["unreachable"] == 1


def test_attribution_refuses_without_a_stated_correlation():
    with pytest.raises(sa.SufficiencyAttributionMisuse):
        sa.attribute([], rhos=())


# --------------------------------------------------------- CL-97 the policy

def test_the_policy_file_is_dated_and_bans_evaluation_winsorizing():
    p = op.load_policy(REPO)
    assert p["written_on"] == "2026-10-07"
    assert op.evaluation_may_winsorize(p) is False
    assert p["evaluation"]["trim_pnl"] is False
    for rid in ("R50", "R6Z", "R8MAD"):
        assert rid in p["registered_rules"]


def test_the_rule_values_are_the_primary_sources():
    rule = op.load_policy(REPO)["data_errors"]["rule"]
    # BNHLS 2009 Q4: 10 mean absolute deviations, 25 either side
    assert (rule["k"], rule["half_window"]) == (10.0, 25)
    # Brownlees & Gallo 2006: gamma two price increments
    assert rule["granularity_ticks"] == 2.0


def _walk(n, seed, vol=0.01):
    rnd = random.Random(seed)
    p, out = 100.0, []
    for _ in range(n):
        p *= math.exp(rnd.gauss(0, vol))
        out.append(p)
    return out


def _scan(prices, **kw):
    args = dict(half_window=25, k=10.0, min_side=12, granularity_ticks=2.0,
                rule_version=1)
    args.update(kw)
    return op.neighbour_flags(prices, **args)


def test_a_decimal_shift_print_is_excluded_with_its_rule_recorded():
    p = _walk(200, 1)
    p[100] *= 10.0
    scan = _scan(p)
    assert scan.indices == [100]
    e = scan.exclusions[0]
    assert e.rule == op.NEIGHBOUR and e.rule_version == 1 and e.band == 10.0
    assert e.statistic > 10.0


def test_a_persistent_crash_is_never_excluded():
    p = _walk(200, 2)
    p = p[:100] + [x * 0.6 for x in p[100:]]       # a 40% step that stays
    assert _scan(p).exclusions == ()


def test_a_nonpositive_price_is_an_error_without_a_statistic():
    p = _walk(200, 3)
    p[50] = 0.0
    ex = _scan(p).exclusions
    assert [e.index for e in ex] == [50] and ex[0].rule == op.NONPOSITIVE


def test_a_bar_without_neighbours_on_both_sides_is_not_judged():
    p = _walk(100, 4)
    scan = _scan(p)
    # the first and last min_side bars have a short side
    assert scan.unjudged_edge == 2 * 12
    assert scan.judged + scan.unjudged_edge + scan.unjudged_degenerate == 100


def test_a_stale_neighbourhood_is_not_judged_rather_than_excluded():
    p = [5.0] * 60
    p[30] = 5.5
    scan = _scan(p)
    assert scan.exclusions == () and scan.unjudged_degenerate > 0


def test_granularity_keeps_a_single_price_increment_of_a_coarse_series():
    # the MXNZAR shape: four decimals, so 0.0007 -> 0.0008 is one increment
    p = [0.0007] * 30 + [0.0008] + [0.0007] * 15 + [0.0008] * 2 + [0.0007] * 30
    p[10] = 0.0008
    assert _scan(p).exclusions == ()
    assert _scan(p, granularity_ticks=0.0).exclusions != ()


def test_the_rule_refuses_an_incoherent_window():
    with pytest.raises(op.OutlierPolicyMisuse):
        _scan([1.0] * 10, min_side=30)
    with pytest.raises(op.OutlierPolicyMisuse):
        _scan([1.0] * 10, k=0.0)


def test_winsorizing_a_short_vol_pnl_flatters_its_sharpe_and_psr():
    rnd = random.Random(7)
    x = [(-0.05 if rnd.random() < 0.01 else 0.0) + rnd.gauss(0, 0.006) + 0.0005
         for _ in range(2000)]
    f = op.winsorization_flattery(x, lower_q=0.01, upper_q=0.99)
    assert f.sharpe_inflation > 0 and f.psr_winsorized > f.psr_raw
    assert f.skew_winsorized > f.skew_raw


def test_an_undeclared_family_is_refused_unless_the_file_says_none_in_use():
    p = op.load_policy(REPO)
    assert op.declared_level(p, "macd") is None
    strict = {"features": {"declarations": {"x": {"lower_q": 0.01, "upper_q": 0.99}}}}
    assert op.declared_level(strict, "x") == (0.01, 0.99)
    with pytest.raises(op.OutlierPolicyMisuse):
        op.declared_level(strict, "macd")
