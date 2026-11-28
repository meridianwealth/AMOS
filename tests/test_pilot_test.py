"""The pilot: two outcomes, a window nobody chooses, and floors nobody lowers."""

from __future__ import annotations

import pytest

from adaptive_apex.research.pilot_test import (
    PilotRefused, run_pilot, window_bars_for)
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


@pytest.fixture
def strategy(tmp_path):
    return spawn(tmp_path / "spawn_pool.jsonl", strategy_id="P1",
                 spawned_on="2026-08-28", shape="breakout",
                 convention_cutoff="2026-08-25", instrument="SPY",
                 bar_size="1d", origin="mechanism-cited",
                 origin_reference="Dennis & Eckhardt (1983)",
                 mechanism_stated=True, e_fields=E_FIELDS, route="harness")


def _ts(i):
    return f"{i:06d}"


def _labels(states):
    return {_ts(i): (s, "FILTERED") for i, s in enumerate(states)}


def _series(n, active_every=5):
    """A return series with one round trip every `active_every` bars."""
    return [0.01 if i % active_every == 0 else 0.0 for i in range(n)]


def _run(pool, strategy, *, returns, labels, holdout_at, minimum=10,
         trips=0.2, provenance="measured: phase1 turnover table, breakout"):
    return run_pilot(pool, strategy=strategy, in_sample_returns=returns,
                     holdout_start_index=holdout_at,
                     minimum_trades=minimum,
                     minimum_trades_provenance=provenance,
                     trips_per_bar=trips, regime_labels=labels,
                     run_on="2026-08-28")


# ------------------------------------------------------------ the window rule

def test_the_window_length_falls_out_of_turnover_nobody_chooses_it():
    assert window_bars_for(minimum_trades=30, trips_per_bar=0.02708) == 1108
    assert window_bars_for(minimum_trades=10, trips_per_bar=0.2) == 50


def test_the_window_sits_immediately_before_the_holdout(tmp_path, strategy):
    pool = tmp_path / "pool.jsonl"
    n = 400
    v = _run(pool, strategy, returns=_series(n),
             labels=_labels(["A"] * 200 + ["B"] * 200), holdout_at=300)
    assert v.window_end_index == 300
    assert v.window_start_index == 300 - v.window_bars


def test_too_little_history_refuses_rather_than_shrinks(tmp_path, strategy):
    """Never lower the coverage floor to fit available data — the remedy
    routes are the data gate's, not a smaller window here."""
    pool = tmp_path / "pool.jsonl"
    with pytest.raises(PilotRefused, match="does not shrink"):
        _run(pool, strategy, returns=_series(30),
             labels=_labels(["A"] * 30), holdout_at=30, minimum=20)
    assert count(pool) == 0, "a refused pilot must not have consumed a trial"


# --------------------------------------------------------------- the outcomes

def test_enough_trades_across_two_regimes_continues(tmp_path, strategy):
    pool = tmp_path / "pool.jsonl"
    v = _run(pool, strategy, returns=_series(400),
             labels=_labels(["A"] * 275 + ["B"] * 125), holdout_at=300)
    assert v.outcome == "continue"
    assert v.completed_trades >= v.minimum_trades
    assert v.regimes_spanned == 2


def test_too_few_actual_trades_kills_even_though_the_estimate_said_enough(
        tmp_path, strategy):
    """The a-priori sizing is bars x turnover; the pilot is where the ACTUAL
    count is verified (R-CL-22's division of labour)."""
    pool = tmp_path / "pool.jsonl"
    sparse = [0.01 if i % 40 == 0 else 0.0 for i in range(400)]
    v = _run(pool, strategy, returns=sparse,
             labels=_labels(["A"] * 200 + ["B"] * 200), holdout_at=300)
    assert v.outcome == "kill"
    assert "completed trades" in v.reason


def test_one_regime_kills_regardless_of_trade_count(tmp_path, strategy):
    pool = tmp_path / "pool.jsonl"
    v = _run(pool, strategy, returns=_series(400),
             labels=_labels(["A"] * 400), holdout_at=300)
    assert v.outcome == "kill"
    assert "regime" in v.reason


def test_there_is_no_third_outcome_and_no_amend_path(tmp_path, strategy):
    pool = tmp_path / "pool.jsonl"
    v = _run(pool, strategy, returns=_series(400),
             labels=_labels(["A"] * 200 + ["B"] * 200), holdout_at=300)
    assert v.outcome in ("continue", "kill")
    with pytest.raises(Exception):
        v.outcome = "adjust"


def test_poor_performance_does_not_kill_because_no_threshold_is_ruled(
        tmp_path, strategy):
    """Killing on a performance number nobody ruled would be a threshold set
    by a build. Recorded, threshold unruled — g3/g4's posture."""
    pool = tmp_path / "pool.jsonl"
    losing = [-0.01 if i % 5 == 0 else 0.0 for i in range(400)]
    v = _run(pool, strategy, returns=losing,
             labels=_labels(["A"] * 275 + ["B"] * 125), holdout_at=300)
    assert v.outcome == "continue"
    assert v.pilot_sharpe is not None and v.pilot_sharpe < 0
    assert v.performance_threshold == "unruled"


# ------------------------------------------------------------------ the trial

def test_the_pilot_registers_and_resolves_exactly_one_trial(tmp_path, strategy):
    pool = tmp_path / "pool.jsonl"
    _run(pool, strategy, returns=_series(400),
         labels=_labels(["A"] * 200 + ["B"] * 200), holdout_at=300)
    assert count(pool) == 1
    (t,) = read(pool)
    assert t.trial_id == "P1-PILOT"
    assert t.is_resolved
    assert t.retrospective is False, (
        "registered before the verdict — the pool shows the question "
        "preceding the answer")
    assert "position by rule" in t.basis


# ---------------------------------------------------------------- the refusals

def test_an_unprovenanced_minimum_is_refused(tmp_path, strategy):
    """The count is on the spec's unmeasured list; using one without stating
    where it came from is the unmeasured number silently measured (R1)."""
    pool = tmp_path / "pool.jsonl"
    with pytest.raises(PilotRefused, match="provenance"):
        _run(pool, strategy, returns=_series(400),
             labels=_labels(["A"] * 400), holdout_at=300, provenance="  ")


def test_smoothed_labels_are_refused(tmp_path, strategy):
    pool = tmp_path / "pool.jsonl"
    labels = {_ts(i): ("A" if i < 200 else "B", "SMOOTHED") for i in range(400)}
    with pytest.raises(PilotRefused, match="hindsight"):
        _run(pool, strategy, returns=_series(400), labels=labels,
             holdout_at=300)


def test_labels_must_cover_the_series_bar_for_bar(tmp_path, strategy):
    pool = tmp_path / "pool.jsonl"
    with pytest.raises(PilotRefused, match="bar for bar"):
        _run(pool, strategy, returns=_series(400),
             labels=_labels(["A"] * 100), holdout_at=300)


def test_zero_turnover_is_refused_as_the_data_gates_business(tmp_path, strategy):
    pool = tmp_path / "pool.jsonl"
    with pytest.raises(PilotRefused, match="cannot-test"):
        _run(pool, strategy, returns=_series(400),
             labels=_labels(["A"] * 400), holdout_at=300, trips=0.0)
