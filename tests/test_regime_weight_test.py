"""The nested test: the refusals that keep it honest, and the one trial it costs."""

from __future__ import annotations

import random

import pytest

from adaptive_apex.research.regime_lag import measure_lag
from adaptive_apex.research.regime_weight_test import (
    MAX_WEIGHT, RegimeWeightTestRefused, run_nested_test)
from adaptive_apex.research.spawn import spawn
from adaptive_apex.research.trial_registry import count, read

E_FIELDS = {
    "E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
    "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
    "E11_holding": "none (conditional exit)",
    "E12_lookback": "20 bars + 252 warm-up",
    "E13_sizing": "full",
    "E14_benchmark": "buy-and-hold of the same instrument",
}


def _strategy(tmp_path, w_form="flat"):
    return spawn(tmp_path / "spawn.jsonl", strategy_id="N1",
                 spawned_on="2026-08-28", shape="breakout",
                 convention_cutoff="2026-08-25", instrument="SPY",
                 bar_size="1d", origin="mechanism-cited",
                 origin_reference="Dennis & Eckhardt (1983)",
                 mechanism_stated=True, e_fields=E_FIELDS, w_form=w_form,
                 route="harness")


def _passing_lag():
    truth = {f"t{i:03d}": ("A" if i < 10 else "B", "SMOOTHED") for i in range(20)}
    calls = {f"t{i:03d}": ("A" if i < 10 else "B", "FILTERED") for i in range(20)}
    return measure_lag(calls, truth)


def _returns(n=300, seed=4):
    rng = random.Random(seed)
    return {f"d{i:04d}": rng.gauss(0.0005, 0.01) for i in range(n)}


def _run(pool, strategy, **overrides):
    r = _returns()
    kw = dict(strategy=strategy, dated_returns=r,
              benchmark_returns={d: 0.0003 for d in r},
              lag=_passing_lag(), median_hold_bars=10.0,
              pool_returns={"other": [0.0001] * len(r)},
              run_on="2026-08-28", seed=7)
    kw.update(overrides)
    return run_nested_test(pool, **kw)


# ------------------------------------------------------------- the refusals

def test_the_challenger_cases_are_refused_with_the_specs_own_arithmetic(tmp_path):
    pool = tmp_path / "pool.jsonl"
    s = _strategy(tmp_path, w_form="extremes-only")
    with pytest.raises(RegimeWeightTestRefused, match="16 against a floor of 80"):
        _run(pool, s)
    assert count(pool) == 0, "a refused test must not have consumed a trial"


def test_a_failing_lag_precondition_refuses_the_test(tmp_path):
    """Conditioning on a label that arrives after the holding period trades
    yesterday's regime; the result would measure the label, not the edge."""
    pool = tmp_path / "pool.jsonl"
    truth = {f"t{i:03d}": ("A" if i < 10 else "B", "SMOOTHED") for i in range(20)}
    asleep = {f"t{i:03d}": ("A", "FILTERED") for i in range(20)}
    bad_lag = measure_lag(asleep, truth)
    with pytest.raises(RegimeWeightTestRefused, match="lag test"):
        _run(pool, _strategy(tmp_path), lag=bad_lag)


def test_volatility_scaling_without_its_inputs_is_refused(tmp_path):
    pool = tmp_path / "pool.jsonl"
    s = _strategy(tmp_path, w_form="volatility-scaled")
    with pytest.raises(RegimeWeightTestRefused, match="pre-registered policy"):
        _run(pool, s)


# ----------------------------------------------------------------- the cases

def test_flat_w_carries_the_signal_unchanged(tmp_path):
    pool = tmp_path / "pool.jsonl"
    r = _returns()
    result = _run(pool, _strategy(tmp_path), dated_returns=r)
    assert result.weighted_returns == pytest.approx(r)


def test_volatility_scaling_derisks_and_never_levers(tmp_path):
    """The cap at 1 is the Mandate gate: a long-only estate scales DOWN only."""
    pool = tmp_path / "pool.jsonl"
    s = _strategy(tmp_path, w_form="volatility-scaled")
    r = _returns()
    n = len(r)
    sigma = [0.005] * (n // 2) + [0.04] * (n - n // 2)   # calm, then wild
    result = _run(pool, s, dated_returns=r, realised_sigma=sigma,
                  target_sigma=0.01)
    dates = sorted(r)
    calm = result.weighted_returns[dates[10]] / r[dates[10]]
    wild = result.weighted_returns[dates[-10]] / r[dates[-10]]
    assert calm == pytest.approx(MAX_WEIGHT), (
        "calm periods run at full size — the cap forbids levering up")
    assert wild == pytest.approx(0.25), "wild periods de-risk to target/realised"


def test_an_unmeasurable_sigma_runs_full_size_not_an_invented_weight(tmp_path):
    pool = tmp_path / "pool.jsonl"
    s = _strategy(tmp_path, w_form="volatility-scaled")
    r = _returns(n=100)
    sigma = [None] * 100
    result = _run(pool, s, dated_returns=r, realised_sigma=sigma,
                  target_sigma=0.01,
                  pool_returns={"other": [0.0001] * 100})
    assert result.weighted_returns == pytest.approx(r)


# ------------------------------------------------------- the controls + trial

def test_the_test_costs_exactly_one_trial_registered_then_resolved(tmp_path):
    pool = tmp_path / "pool.jsonl"
    result = _run(pool, _strategy(tmp_path))
    assert count(pool) == 1, "ONE trial per R-CL-09 — nested, not three"
    (t,) = read(pool)
    assert t.trial_id == result.trial_id == "N1-NESTED"
    assert t.is_resolved
    assert "ONE trial per R-CL-09" in t.basis
    assert "SPA consistent p=" in t.result_summary


def test_the_spa_control_runs_at_the_ruled_parameters(tmp_path):
    pool = tmp_path / "pool.jsonl"
    result = _run(pool, _strategy(tmp_path))
    assert 0.0 <= result.spa_p_value <= 1.0
    assert isinstance(result.spa_significant, bool)


def test_the_rejected_placebos_are_a_note_never_a_verdict(tmp_path):
    pool = tmp_path / "pool.jsonl"
    with_placebos = _run(pool, _strategy(tmp_path), rejected_placebo_count=12)
    assert "SECONDARY" in with_placebos.placebo_note
    assert "biased" in with_placebos.placebo_note
    assert not hasattr(with_placebos, "placebo_verdict")


def test_it_is_deterministic(tmp_path):
    (tmp_path / "s1").mkdir(); (tmp_path / "s2").mkdir()
    a = _run(tmp_path / "a.jsonl", _strategy(tmp_path / "s1"))
    b = _run(tmp_path / "b.jsonl", _strategy(tmp_path / "s2"))
    assert a.spa_p_value == b.spa_p_value
    assert a.weighted_returns == b.weighted_returns
