"""The OHLC estimators pinned to their papers, and the ensemble that cannot pick."""

from __future__ import annotations

import math
import random

import pytest

from adaptive_apex.research.spec_ensemble import (
    EnsembleMisuse, average_streams, triple_barrier_exit)
from adaptive_apex.stats.volatility import (
    VolatilityMisuse, rogers_satchell, yang_zhang)


def _bars(n, *, sigma=0.02, drift=0.0, gap=0.0, seed=9):
    """Synthetic OHLC with controllable drift and overnight gap."""
    rng = random.Random(seed)
    bars, close = [], 100.0
    for _ in range(n):
        o = close * math.exp(gap * rng.gauss(0, 1))
        c = o * math.exp(drift + sigma * rng.gauss(0, 1))
        hi = max(o, c) * math.exp(abs(rng.gauss(0, sigma / 2)))
        lo = min(o, c) * math.exp(-abs(rng.gauss(0, sigma / 2)))
        bars.append((o, hi, lo, c))
        close = c
    return bars


# ------------------------------------------------------------- the estimators

def test_rogers_satchell_is_drift_independent():
    """The defining property (Rogers & Satchell 1991): a strong trend must
    not inflate the estimate, where close-to-close variance balloons."""
    flat = rogers_satchell(_bars(500, drift=0.0))
    trending = rogers_satchell(_bars(500, drift=0.01))
    assert trending < flat * 1.5, (
        f"RS moved {flat:.6f} -> {trending:.6f} under drift; the estimator's "
        "whole point is that it does not")


def test_a_bar_with_no_range_has_zero_rs_variance():
    still = [(100.0, 100.0, 100.0, 100.0)] * 30
    assert rogers_satchell(still) == 0.0


def test_scale_invariance():
    bars = _bars(300)
    doubled = [(o * 2, h * 2, l * 2, c * 2) for o, h, l, c in bars]
    assert rogers_satchell(doubled) == pytest.approx(rogers_satchell(bars))
    assert yang_zhang(doubled) == pytest.approx(yang_zhang(bars))


def test_yang_zhang_sees_the_overnight_gap_and_rs_does_not():
    """The division of labour the ensemble's policy rests on: YZ for markets
    that close, RS for markets that do not."""
    no_gap = _bars(500, gap=0.0)
    gapped = _bars(500, gap=0.03)
    rs_delta = rogers_satchell(gapped) / max(rogers_satchell(no_gap), 1e-12)
    yz_delta = yang_zhang(gapped) / max(yang_zhang(no_gap), 1e-12)
    assert yz_delta > rs_delta * 2, (
        "the overnight gap must land in Yang-Zhang's overnight term and be "
        "invisible to Rogers-Satchell's intra-bar ranges")


def test_yang_zhang_recovers_a_planted_sigma():
    bars = _bars(4000, sigma=0.02, gap=0.0)
    est = math.sqrt(yang_zhang(bars))
    assert est == pytest.approx(0.02, rel=0.30), (
        "order-of-magnitude sanity: the per-bar sigma should come back near "
        "the planted 2%")


def test_a_malformed_bar_is_refused_by_name():
    bad = _bars(30)
    bad[7] = (100.0, 99.0, 101.0, 100.0)          # high < low
    with pytest.raises(VolatilityMisuse, match="bar\\[7\\]"):
        rogers_satchell(bad)


def test_too_few_bars_is_refused():
    with pytest.raises(VolatilityMisuse, match="below the minimum"):
        rogers_satchell(_bars(5))


# --------------------------------------------------------------- the ensemble

def _dated(values):
    return {f"d{i:04d}": v for i, v in enumerate(values)}


def test_the_ensemble_averages_and_has_no_way_to_weight():
    result = average_streams({"v1": _dated([0.02] * 10), "v2": _dated([0.00] * 10)})
    assert all(v == pytest.approx(0.01) for v in result.returns.values())
    import inspect
    params = set(inspect.signature(average_streams).parameters)
    assert params == {"variant_returns", "omitted"}, (
        "no weights, ranks or scores: any performance-aware parameter is the "
        "pick re-entering through arithmetic")


def test_one_variant_with_no_stated_omissions_is_refused_as_a_pick():
    with pytest.raises(EnsembleMisuse, match="pre-picked"):
        average_streams({"best": _dated([0.05] * 10)})


def test_one_variant_with_omission_reasons_is_an_honest_gap():
    result = average_streams({"v1": _dated([0.01] * 10)},
                      omitted={"v2": "produced no trades on this instrument"})
    assert result.variant_count == 1
    assert result.omitted == (("v2", "produced no trades on this instrument"),)


def test_partial_dates_are_averaged_over_the_present_and_counted():
    a = _dated([0.02] * 10)
    b = {k: 0.0 for k in list(a)[:5]}          # b stops half way
    result = average_streams({"a": a, "b": b})
    assert result.partial_dates == 5
    assert result.returns["d0007"] == pytest.approx(0.02), (
        "where only `a` exists the average is over `a` alone")


def test_an_empty_ensemble_is_refused():
    with pytest.raises(EnsembleMisuse, match="ensemble of nothing"):
        average_streams({})


# ----------------------------------------------------------- the triple barrier

def _flat_bars(n, price=100.0):
    return [(price, price, price, price)] * n


def test_the_time_barrier_fires_when_nothing_else_does():
    exit_ = triple_barrier_exit(_flat_bars(50), entry_index=10,
                                per_bar_variance=0.0004, k=2.0, max_hold=5)
    assert exit_.barrier == "time"
    assert exit_.exit_index == 15


def test_an_upper_breach_exits_upper():
    bars = _flat_bars(20)
    bars[12] = (100.0, 130.0, 100.0, 129.0)
    exit_ = triple_barrier_exit(bars, entry_index=10,
                                per_bar_variance=0.0004, k=2.0, max_hold=8)
    assert exit_.barrier == "upper"
    assert exit_.exit_index == 12


def test_a_bar_breaching_both_resolves_lower_and_says_ambiguous():
    """The conservative reading: resolving optimistically would flatter every
    backtest containing a volatile bar."""
    bars = _flat_bars(20)
    bars[12] = (100.0, 140.0, 60.0, 100.0)
    exit_ = triple_barrier_exit(bars, entry_index=10,
                                per_bar_variance=0.0004, k=2.0, max_hold=8)
    assert exit_.barrier == "lower"
    assert exit_.ambiguous is True


def test_a_series_ending_first_is_an_open_trade_not_a_completed_one():
    exit_ = triple_barrier_exit(_flat_bars(12), entry_index=10,
                                per_bar_variance=0.0004, k=2.0, max_hold=8)
    assert exit_ is None


def test_the_barrier_widens_with_holding_time():
    """sqrt(held) scaling: a move that breaches at bar 1 does not breach at
    bar 9 if it is three times smaller than the widened barrier."""
    sigma2 = 0.0001                              # sigma = 1%
    bars = _flat_bars(30)
    bars[11] = (100.0, 102.5, 100.0, 100.0)      # +2.5% at held=1
    early = triple_barrier_exit(bars, entry_index=10,
                                per_bar_variance=sigma2, k=2.0, max_hold=15)
    assert early.barrier == "upper", "2.5% breaches a 2-sigma=2% barrier at held=1"

    bars2 = _flat_bars(30)
    bars2[19] = (100.0, 102.5, 100.0, 100.0)     # +2.5% at held=9
    late = triple_barrier_exit(bars2, entry_index=10,
                               per_bar_variance=sigma2, k=2.0, max_hold=15)
    assert late.barrier == "time", (
        "at held=9 the barrier is 2%*3=6%; 2.5% must not breach it")


@pytest.mark.parametrize("kw,match", [
    (dict(per_bar_variance=-1.0), "not a variance"),
    (dict(k=0.0), "never holds"),
    (dict(max_hold=0), "holds nothing"),
    (dict(entry_index=99), "outside the series"),
])
def test_the_barrier_refusals(kw, match):
    base = dict(entry_index=10, per_bar_variance=0.0004, k=2.0, max_hold=5)
    base.update(kw)
    with pytest.raises(EnsembleMisuse, match=match):
        triple_barrier_exit(_flat_bars(30), **base)
