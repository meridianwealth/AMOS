"""The runner that calls the measurements and records what it could not take.

**WHAT THIS FILE GUARDS.** The runner's value is not that it computes — every
measure already did — but that it COUNTS. `coverage` is the number that
separates "backtested" from "described", and S023 spent three weeks on the
wrong side of it because nobody counted.

So the tests here are mostly about ABSENCE: that a measure which could not run
is named, that its reason is preserved, and that the three states — missing
input, structurally blocked, measured — never flatten into one.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.research import measurement_runner as mr
from adaptive_apex.research.post_test_record import read


def _returns(n=200):
    return [math.sin(i * 0.7) * 0.01 + 0.001 for i in range(n)]


def _trials(k=6, n=64):
    return [[math.sin(i * (j + 1) * 0.7) * 0.01 for i in range(n)]
            for j in range(k)]


def _dated(seed, n=200, jitter=0.0):
    return {i: math.sin(i * seed) + jitter * i for i in range(n)}


def _bare(**kw):
    base = dict(strategy_id="TEST", run_id="r1")
    base.update(kw)
    return mr.BacktestOutput(**base)


# ═════════════════════════════════════════ coverage is the headline

def test_a_bare_run_measures_nothing_and_says_so_thirteen_times():
    """**THE STATE S023 WAS IN.** A run that produced only a return series
    can take a few measurements; one that produced nothing takes none — and
    the point is that the number is REPORTED rather than left implicit."""
    result = mr.run(_bare())
    assert result.measured == {}
    assert len(result.skipped) == len(mr.ALL_MEASURES)
    assert result.coverage == f"0 of {len(mr.ALL_MEASURES)} measured"


def test_every_measure_is_either_measured_or_skipped_with_a_reason():
    """A closed list, so 'how many did we take' has a denominator rather
    than being a count of whatever happened to run."""
    result = mr.run(_bare(returns=_returns(), trial_returns=_trials()))
    accounted = set(result.measured) | set(result.skipped)
    assert accounted == set(mr.ALL_MEASURES)
    assert all(v for v in result.skipped.values()), "a skip with no reason"


def test_the_three_absence_states_are_kept_apart():
    """Missing input, structurally blocked, and measured are three different
    things. A `None` alone would flatten them into one, and only one of the
    three is anybody's fault."""
    result = mr.run(_bare(returns=_returns()))
    assert "return_shape" in result.measured
    assert "pbo" in result.missing_inputs
    assert "correlation_to_book" in result.structurally_blocked
    assert not set(result.missing_inputs) & set(result.structurally_blocked)


def test_the_structural_blockers_name_their_cause():
    result = mr.run(_bare())
    assert "factor return series" in result.skipped["factor_residual_alpha"]
    assert "#54" in result.skipped["correlation_to_book"]


def test_a_missing_trial_count_is_a_missing_input_not_a_blocker():
    """**The reclassification of 2026-08-21.** `deflated_t_stat` was recorded
    as structurally blocked on R-KILL-2. That collapsed two different things:
    the STATISTIC needs `k`, which a sweep can supply, while the GATE
    THRESHOLD needs the ruling. Only the second is blocked — and an absence
    someone can fix by collecting must not be filed as one nobody can."""
    result = mr.run(_bare(returns=_returns()))
    assert "deflated_t_stat" not in result.structurally_blocked
    assert "deflated_t_stat" in result.missing_inputs
    assert "k" in result.skipped["deflated_t_stat"]


def test_a_recorded_sweep_buys_the_deflation_and_states_the_unruled_gate():
    """The statistic is reported; the verdict it would feed is not asserted."""
    result = mr.run(_bare(returns=_returns(), trial_returns=_trials(k=6)))
    figure = result.measured["deflated_t_stat"]
    assert "DSR=" in figure and "N=6 trials" in figure
    assert "not as a KC4 verdict" in figure
    assert "R-KILL-2" in figure


# ═══════════════════════════════════════════ measuring what is there

def test_a_return_series_buys_shape_and_decay():
    result = mr.run(_bare(returns=_returns()))
    assert "return_shape" in result.measured
    assert "edge_decay" in result.measured
    assert "skew(G1)" in result.measured["return_shape"]


def test_trial_series_buy_pbo_and_a_single_trial_does_not():
    """PBO measures whether the SELECTION was overfit, so it needs the
    losers. One configuration is refused rather than answered with 0.0."""
    with_trials = mr.run(_bare(trial_returns=_trials()))
    assert "pbo" in with_trials.measured

    one = mr.run(_bare(trial_returns=[_returns(64)]))
    assert "pbo" in one.skipped
    assert "no SELECTION" in one.skipped["pbo"]


def test_regimes_without_a_detectability_answer_are_refused():
    """Hindsight labels show conditionality and say nothing about
    detectability. The runner will not guess which was supplied."""
    unsaid = mr.run(_bare(returns_by_regime={"A": [0.01] * 40,
                                             "B": [0.02] * 40}))
    assert "regime_conditional" in unsaid.skipped
    assert "IN REAL TIME" in unsaid.skipped["regime_conditional"]

    said = mr.run(_bare(returns_by_regime={"A": [0.01] * 40, "B": [0.02] * 40},
                        regimes_declared_in_real_time=True))
    assert "regime_conditional" in said.measured


def test_kc1_to_kc3_are_read_from_kill_criteria_and_never_recomputed():
    """Two implementations of a ratified criterion is R-002's shape, and
    `kill_criteria` is the one §6 points at."""
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(mr))
    imported = {n.module for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module}
    assert not any("kill_criteria" in m for m in imported), (
        "the runner imports kill_criteria — it should receive the result, "
        "not recompute a ratified criterion")

    supplied = mr.run(_bare(kill_criteria_result={"kc1_ratio": 3.42,
                                                  "kc2_ratio": 1.33}))
    assert supplied.measured["kc1_return_per_maxdd"] == 3.42
    assert "kc3_episode_robustness" in supplied.skipped


def test_kc5_needs_a_cross_asset_universe():
    single = mr.run(_bare())
    assert "single one" in single.skipped["kc5_cross_asset"]

    multi = mr.run(_bare(
        kc1_by_asset={"A": True, "B": True, "C": False},
        asset_returns={"A": _dated(0.7), "B": _dated(0.31),
                       "C": _dated(1.1)}))
    assert "kc5_cross_asset" in multi.measured


def test_a_measure_that_raises_is_recorded_not_swallowed():
    """Every measure refuses rather than guessing, and those refusals are the
    honesty of the whole thing — losing one would hide a gap."""
    result = mr.run(_bare(development_rows=[1, 2, 3]))
    assert "walk_forward" in result.skipped
    assert "WalkForwardMisuse" in result.skipped["walk_forward"]


def test_walk_forward_configuration_is_threaded_not_defaulted_silently():
    result = mr.run(_bare(development_rows=list(range(600)),
                          walk_forward_purge=10, walk_forward_embargo=5))
    assert "purge=10" in result.measured["walk_forward"]
    assert "embargo=5" in result.measured["walk_forward"]


# ═══════════════════════════════════════════ the record it writes

def test_the_stated_gaps_are_built_from_what_happened(tmp_path):
    """**Not typed by whoever remembered to.** A hand-written gap statement
    can describe a run that did not occur; this one cannot."""
    output = _bare(strategy_id="GAPTEST", returns=_returns())
    result, path = mr.run_and_record(output, recorded_on="2026-08-21",
                                     root=tmp_path)
    gaps = result.stated_gaps()
    assert "MEASUREMENT COVERAGE:" in gaps
    assert "NOT MEASURED" in gaps and "NOT MEASURABLE BY ANY RUN" in gaps
    assert "#54" in gaps

    rows = read("GAPTEST", root=tmp_path)
    assert len(rows) == 1
    assert rows[0]["stated_gaps"] == gaps


def test_measuring_and_recording_are_one_act(tmp_path):
    """Measuring without recording is how S023's numbers stayed in a ledger
    entry the library could not see."""
    output = _bare(strategy_id="ONEACT", returns=_returns(),
                   trial_returns=_trials())
    result, path = mr.run_and_record(output, recorded_on="2026-08-21",
                                     data_snapshot_hash="abc",
                                     code_hash="def", root=tmp_path)
    assert path.exists()
    row = read("ONEACT", root=tmp_path)[0]
    assert row["data_snapshot_hash"] == "abc" and row["code_hash"] == "def"
    # PBO ran, so the validation field carries a value and the run is no
    # longer in-sample-only.
    assert row["measured"]["deflated_t_and_pbo"] is not None
    assert row["is_in_sample_only"] is False


def test_a_run_with_no_validation_measures_records_as_in_sample_only(tmp_path):
    output = _bare(strategy_id="INSAMPLE", returns=_returns())
    mr.run_and_record(output, recorded_on="2026-08-21", root=tmp_path)
    row = read("INSAMPLE", root=tmp_path)[0]
    assert row["is_in_sample_only"] is True


def test_an_unidentified_run_is_refused():
    with pytest.raises(mr.MeasurementRunnerMisuse, match="strategy id"):
        mr.run(mr.BacktestOutput(strategy_id="", run_id="r"))
    with pytest.raises(mr.MeasurementRunnerMisuse, match="run id"):
        mr.run(mr.BacktestOutput(strategy_id="X", run_id=""))


def test_the_runner_does_not_backtest():
    """A runner that generated returns could quietly generate the ones that
    measure well. The separation is what makes the measurements auditable
    against a run someone else performed."""
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(mr))
    imported = {n.module for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module}
    for forbidden in ("adaptive_apex.runtime.pipeline",
                      "adaptive_apex.alpha.registry"):
        assert forbidden not in imported


def test_the_runner_reads_no_clock():
    """`recorded_on` is threaded. A runner that stamped itself would differ
    between two replays of the same evidence."""
    import inspect

    src = inspect.getsource(mr)
    for forbidden in ("time.time", "datetime.now", "utcnow", "date.today"):
        assert forbidden not in src


def test_two_runs_over_the_same_evidence_agree(tmp_path):
    output = _bare(strategy_id="DETERM", returns=_returns(),
                   trial_returns=_trials())
    a = mr.run(output)
    b = mr.run(output)
    assert a.measured == b.measured and a.skipped == b.skipped
