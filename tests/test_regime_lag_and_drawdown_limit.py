"""Doors 3 and 4: the lag that fails on missing evidence, the limit that is
calculated and never chosen.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.research.drawdown_limit import (
    DRAWDOWN_CONFIDENCE, PENANCE_MULTIPLE, DrawdownLimitMisuse, ar1_moments,
    calculate, quantile_loss_path)
from adaptive_apex.research.regime_lag import (
    LagMeasurement, RegimeLagMisuse, measure_lag)


def _ts(i):
    return f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}"


def _series(states, marking):
    return {_ts(i): (s, marking) for i, s in enumerate(states)}


# ------------------------------------------------------------ regime lag

def test_a_filter_k_bars_late_measures_k():
    truth = ["CALM"] * 10 + ["STRESS"] * 10
    late = ["CALM"] * 13 + ["STRESS"] * 7          # catches 3 bars late
    m = measure_lag(_series(late, "FILTERED"), _series(truth, "SMOOTHED"))
    assert m.transitions == 1
    assert m.lags == (3,)
    assert m.median_lag == 3


def test_an_instant_filter_measures_zero_not_one():
    truth = ["A"] * 5 + ["B"] * 5
    m = measure_lag(_series(truth, "FILTERED"), _series(truth, "SMOOTHED"))
    assert m.lags == (0,)
    assert m.median_lag == 0


def test_a_regime_the_filter_never_catches_is_unresolved_not_averaged():
    """**'Never caught up' is worse than any lag number** and must not be
    blended into a mean that then reads as a delay."""
    truth = ["A"] * 5 + ["B"] * 4 + ["A"] * 5       # B lasts 4 bars
    calls = ["A"] * 14                               # filter sleeps through B
    m = measure_lag(_series(calls, "FILTERED"), _series(truth, "SMOOTHED"))
    assert m.unresolved >= 1
    assert 4 not in m.lags


def test_the_door_compares_median_lag_to_median_hold():
    truth = (["A"] * 10 + ["B"] * 10) * 3
    late2 = (["A"] * 12 + ["B"] * 8) + (["A"] * 12 + ["B"] * 8) + (["A"] * 12 + ["B"] * 8)
    m = measure_lag(_series(late2, "FILTERED"), _series(truth, "SMOOTHED"))
    assert m.door_passes(median_holding_period_bars=10) is True
    assert m.door_passes(median_holding_period_bars=2) is False


def test_an_unmeasurable_lag_fails_the_door():
    """A door that passed on missing evidence would wave through exactly the
    estimator the check exists to stop."""
    truth = ["A"] * 6 + ["B"] * 6
    calls = ["A"] * 12                                # never catches B
    m = measure_lag(_series(calls, "FILTERED"), _series(truth, "SMOOTHED"))
    assert m.median_lag is None
    assert m.door_passes(median_holding_period_bars=100) is False


def test_more_misses_than_catches_fails_even_with_a_good_median():
    truth = (["A"] * 4 + ["B"] * 4) * 4               # 7 transitions
    # a filter stuck on A: every return TO A is "caught" at zero lag (3 of
    # them, a flattering median), while every move to B is missed (4).
    calls = ["A"] * 32
    m = measure_lag(_series(calls, "FILTERED"), _series(truth, "SMOOTHED"))
    assert m.unresolved > len(m.lags)
    assert m.door_passes(median_holding_period_bars=100) is False


def test_lag_against_a_smoothed_call_or_filtered_truth_is_refused():
    """The same refusal score_agreement makes: lag against a filtered 'truth'
    flatters the filter by however much the truth itself lags."""
    a = _series(["A", "B"], "FILTERED")
    b = _series(["A", "B"], "SMOOTHED")
    with pytest.raises(RegimeLagMisuse, match="marked SMOOTHED"):
        measure_lag(b, b)
    with pytest.raises(RegimeLagMisuse, match="marked FILTERED"):
        measure_lag(a, a)


def test_a_zero_or_negative_holding_period_is_refused():
    truth = ["A"] * 5 + ["B"] * 5
    m = measure_lag(_series(truth, "FILTERED"), _series(truth, "SMOOTHED"))
    with pytest.raises(RegimeLagMisuse, match="never holds"):
        m.door_passes(median_holding_period_bars=0)


def test_warmup_gap_shortens_the_sample_rather_than_counting_as_lag():
    truth = _series(["A"] * 10 + ["B"] * 10, "SMOOTHED")
    calls = {_ts(i): ("A" if i < 13 else "B", "FILTERED")
             for i in range(5, 20)}                   # starts 5 bars late
    m = measure_lag(calls, truth)
    assert m.transitions == 1
    assert m.lags == (3,)


# ------------------------------------------------------ drawdown limit

def _ar1(n, mu, sd, phi, seed=7):
    import random
    rng = random.Random(seed)
    out, x = [], mu
    for _ in range(n):
        x = (1 - phi) * mu + phi * x + sd * rng.gauss(0, 1)
        out.append(x)
    return out


def test_the_iid_case_collapses_to_the_textbook_quantile():
    """With phi=0 the minimum of T*mu + z*sigma*sqrt(T) is analytic:
    t* = (z*sigma / (2*mu))^2 and MaxQL = z^2 sigma^2 / (4 mu). Pinning the
    recursion against the closed form catches an index error in either."""
    from adaptive_apex.research.deflated_sharpe import _norm_ppf
    mu, sd = 0.001, 0.02
    loss, t_star, recovery = quantile_loss_path(
        mean=mu, innovation_sd=sd, autocorrelation=0.0)
    z = abs(_norm_ppf(1.0 - DRAWDOWN_CONFIDENCE))
    assert loss == pytest.approx(z * z * sd * sd / (4 * mu), rel=0.02)
    assert t_star == pytest.approx((z * sd / (2 * mu)) ** 2, rel=0.02)
    # and the exact recovery in the IID case is 4*t* — the triple penance.
    assert recovery == pytest.approx(4 * t_star, rel=0.05)


def test_positive_autocorrelation_deepens_the_loss_quantile():
    """The reason the ruling names serial correlation: clustering bad runs
    deepens the loss, and an IID limit would retire healthy strategies."""
    iid_loss, _, _ = quantile_loss_path(
        mean=0.001, innovation_sd=0.02, autocorrelation=0.0)
    ar_loss, _, _ = quantile_loss_path(
        mean=0.001, innovation_sd=0.02, autocorrelation=0.3)
    assert ar_loss > iid_loss


def test_the_time_limit_is_the_penance_multiple():
    limit = calculate(_ar1(2000, 0.001, 0.02, 0.1))
    assert limit.time_under_water_limit_bars == pytest.approx(
        limit.bars_to_loss * (1 + PENANCE_MULTIPLE))


def test_worse_of_takes_the_deeper_loss():
    """R-CL-19: the WORSE of closed-form and bootstrap binds — a thin-tailed
    model cannot loosen what the data already showed, and vice versa."""
    returns = _ar1(2000, 0.001, 0.02, 0.0)
    shallow = calculate(returns, bootstrap_p95=0.0001)
    assert shallow.binding_source == "closed_form"
    deep = calculate(returns, bootstrap_p95=0.99)
    assert deep.binding_source == "bootstrap"
    assert deep.binding_loss == 0.99


def test_the_door_and_the_hard_floor():
    """Broker margin binds only when TIGHTER: a calculation cannot relax what
    the broker will actually do."""
    limit = calculate(_ar1(2000, 0.001, 0.02, 0.0))
    inside = limit.binding_loss * 0.5
    outside = limit.binding_loss * 1.5
    assert limit.door_passes(resampled_p95_drawdown=inside) is True
    assert limit.door_passes(resampled_p95_drawdown=outside) is False
    # a LOOSER floor changes nothing; a TIGHTER one binds
    assert limit.door_passes(resampled_p95_drawdown=inside,
                             hard_floor=limit.binding_loss * 10) is True
    assert limit.door_passes(resampled_p95_drawdown=inside,
                             hard_floor=inside * 0.5) is False


def test_a_non_positive_mean_is_never_not_a_deep_limit():
    with pytest.raises(DrawdownLimitMisuse, match="never"):
        quantile_loss_path(mean=-0.001, innovation_sd=0.02, autocorrelation=0.0)


def test_too_short_a_series_is_refused():
    with pytest.raises(DrawdownLimitMisuse, match="too few"):
        ar1_moments([0.01] * 50)


def test_the_moments_recover_planted_parameters():
    mu, sd, phi = ar1_moments(_ar1(20000, 0.001, 0.02, 0.4, seed=11))
    assert mu == pytest.approx(0.001, abs=5e-4)
    assert sd == pytest.approx(0.02, rel=0.05)
    assert phi == pytest.approx(0.4, abs=0.05)


def test_it_is_deterministic():
    r = _ar1(1500, 0.001, 0.02, 0.2)
    assert calculate(r) == calculate(r)
