"""F11 — the regime modules: re-measured, recorded, and reachable.

Faults CL-04 (`regime_exit` reaches no consumer), CL-05 (`regime_forecast`
failed and the file does not say so) and CL-52 (the nested regime-weight
station has zero callers). Every test here pins a BEHAVIOUR the fold added,
or a sentence the fold had to make true; none re-asserts a measured figure,
which lives in `artifacts/mc_f11_regime_modules.json`.
"""
from __future__ import annotations

import inspect
import json
import pathlib
import random
import sys

import pytest

from adaptive_apex.research import regime_weight_test as rw
from adaptive_apex.research.regime_lag import measure_lag
from adaptive_apex.research.spawn import spawn
from adaptive_apex.research.trial_registry import count
from adaptive_apex.runtime import regime_exit as ex
from adaptive_apex.runtime import regime_forecast as rf
from adaptive_apex.runtime.parameter_store import ParameterStore

REPO = pathlib.Path(__file__).resolve().parent.parent
DECIDED = {"decided_by": "test", "decision_basis": "test fixture"}


def _flicker(n=600, seed=3):
    """A label series that leaves and RETURNS within five bars — the shape
    on which P(ends within H) and P(differs at H) come apart."""
    rng = random.Random(seed)
    out, state = [], "A"
    for i in range(n):
        if state == "A" and rng.random() < 0.15:
            state = "B"
        elif state == "B" and rng.random() < 0.6:
            state = "A"
        out.append((f"t{i:04d}", state))
    return out


def _climatology(series, end="t0399"):
    st = ParameterStore()
    st.register(rf.fit_climatology({"u": dict(series)}, fit_input_span_end=end,
                                   recorded_at=end, effective_from="t0400",
                                   horizon_bars=5, **DECIDED))
    return rf.HorizonClimatology(st)


# ---------------------------------------------------------------- CL-05 --

def test_the_climatology_counts_bars_not_changes():
    """`count_transitions` counts CHANGES (what follows an exit); the
    climatology must count every bar, or it restates the exit question."""
    m = rf.count_horizon_transitions([["A", "A", "A", "B", "A", "A"]], 1)
    assert m["A"] == {"A": 0.75, "B": 0.25}
    assert rf.count_transitions(["A", "A", "A", "B", "A", "A"])["A"] == {"B": 1.0}


def test_no_pair_spans_two_instruments():
    m = rf.count_horizon_transitions([["A", "A"], ["B", "B"]], 1)
    assert m == {"A": {"A": 1.0}, "B": {"B": 1.0}}


def test_a_point_mass_loses_to_the_climatology_on_a_flickering_series():
    """THE DEFECT CL-05's record carried: skill against a point mass is not
    skill. On a series that flickers, the covariate-free climatology beats
    persistence by a wide margin — so a forecaster 'better than persistence'
    has shown nothing until it beats this."""
    s = _flicker()
    clim = _climatology(s)
    states = [st for _, st in s]
    fc, pm, act = {}, {}, {}
    for i in range(400, len(s) - 5):
        ts, st = s[i]
        fc[ts] = clim.forecast(state=st, computed_at=ts)
        pm[ts] = rf.PersistenceOnly().forecast(state=st)
        act[ts] = states[i + 5]
    r = rf.score_probabilistic(fc, act, references={"climatology": fc,
                                                    "persistence": pm})
    assert r["skill"]["persistence"]["brier_skill"] > 0.3


def test_a_probabilistic_skill_without_a_climatology_reference_is_refused():
    with pytest.raises(ValueError, match="climatology"):
        rf.score_probabilistic({}, {}, references={"persistence": {}})


def test_the_aligned_candidate_degrades_to_the_climatology_not_persistence():
    s = _flicker()
    clim = _climatology(s)
    cand = rf.AlignedForecaster(clim)
    f = cand.forecast(state="A", computed_at="t0450")
    assert f.basis == "CLIMATOLOGY"
    assert f.distribution == clim.forecast(state="A",
                                           computed_at="t0450").distribution


def test_the_aligned_candidate_spreads_its_exit_over_where_the_state_goes():
    s = _flicker()
    cand = rf.AlignedForecaster(_climatology(s))
    ea = ex.ExitAssessment(state="A", probability=0.4, basis="MODEL",
                           horizon_bars=5)
    f = cand.forecast(state="A", computed_at="t0450", exit_assessment=ea)
    assert f.basis == "ALIGNED_EXIT"
    assert abs(f.distribution["A"] - 0.6) < 1e-12
    assert abs(sum(f.distribution.values()) - 1.0) < 1e-12
    assert f.exit_probability == 0.4


def test_the_candidate_is_not_the_ruled_forecaster():
    """Adopting it would re-open R-EST-16; it must not borrow the ruled
    version string or apply the ruled haircut silently."""
    assert rf.ALIGNED_VERSION != rf.MODEL_VERSION
    assert "haircut" not in inspect.signature(
        rf.AlignedForecaster.forecast).parameters


def test_the_file_now_says_what_was_measured():
    """CL-05 was a DOCUMENT fault: the file explained its design and never
    its outcome. The outcome block must precede the design and name both the
    loss and the reference it was measured against."""
    doc = rf.__doc__
    assert doc.index("THE MEASURED OUTCOME") < doc.index("THE GAP, NAMED")
    assert "LOSES" in doc and "HorizonClimatology" in doc
    assert "scripts/mc_f11_regime_modules.py" in doc


# ---------------------------------------------------------------- CL-04 --

def test_ends_and_target_are_separate_labels():
    """A regime that leaves and returns within the horizon ENDED (the
    monitor's label) but does not DIFFER at the horizon (the forecast's)."""
    series = [("d0", "A"), ("d1", "B"), ("d2", "A"), ("d3", "A"),
              ("d4", "A"), ("d5", "A"), ("d6", "A")]
    cov = {d: {"vix": 0.1} for d, _ in series}
    obs = ex.observations(series, cov, horizon_bars=5)
    assert obs[0]["ends"] is True and obs[0]["target"] == "A"
    al = ex.aligned(obs)
    assert al[0]["ends"] is False
    assert obs[0]["ends"] is True, "aligned() must copy, not mutate"


def test_the_last_horizon_bars_have_no_outcome_and_are_not_emitted():
    series = [(f"d{i}", "A") for i in range(12)]
    obs = ex.observations(series, {d: {} for d, _ in series}, horizon_bars=5)
    assert [o["ts"] for o in obs] == [f"d{i}" for i in range(7)]


def test_the_cross_asset_loop_is_now_a_caller():
    """CL-04's fault was ZERO callers. The loop imports the monitor and
    records its answer; nothing in the loop reads the answer to decide."""
    src = (REPO / "scripts" / "cross_asset_loop.py").read_text(encoding="utf-8")
    assert "regime_exit as RX" in src and "RX.ExitMonitor" in src
    assert "recorded, not acted on" in src


def _loop():
    sys.path.insert(0, str(REPO / "scripts"))
    import cross_asset_loop as L  # noqa: PLC0415
    return L


def test_the_recorder_records_nothing_before_its_models_exist():
    L = _loop()
    assert L.fragility_fields(None, ts="2024-01-02", state="RISK_ON_TREND",
                              margin=0.1, age=3, row={}, prior=None) == {}


def test_the_forward_score_reads_only_rows_that_carry_the_fields():
    L = _loop()
    rows = [{"as_of_bar": f"2024-01-{i:02d}", "declared_regime": "A"}
            for i in range(1, 20)]
    assert L.score_recorded_calls(rows)["n_scored"] == 0


def test_the_forward_score_collapses_a_rewritten_sweep():
    L = _loop()
    rec = {"fragility": {"p_exit_within_5": 0.2, "basis": "MODEL"},
           "forecast_5": {"candidate": {"A": 0.8, "B": 0.2},
                          "climatology": {"A": 0.7, "B": 0.3}}}
    rows = []
    for rep in range(2):            # a restarted loop writes the sweep twice
        for i in range(1, 16):
            rows.append({"as_of_bar": f"2024-01-{i:02d}",
                         "declared_regime": "A" if i % 4 else "B", **rec})
    assert L.score_recorded_calls(rows)["n_scored"] == 10


def test_the_recorder_obeys_the_parameter_stores_lookahead_guard():
    """The sweep is stamped known at the fit's span end, the loop's own
    convention; a stamp of today would be refused for every sweep bar."""
    src = inspect.getsource(_loop().fragility_models)
    assert "recorded_at = fit_end" in src


# ---------------------------------------------------------------- CL-52 --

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


def _lag():
    truth = {f"t{i:03d}": ("A" if i < 10 else "B", "SMOOTHED") for i in range(20)}
    calls = {f"t{i:03d}": ("A" if i < 10 else "B", "FILTERED") for i in range(20)}
    return measure_lag(calls, truth)


def _station(tmp_path, strategy, **over):
    rng = random.Random(4)
    r = {f"d{i:04d}": rng.gauss(0.0005, 0.01) for i in range(400)}
    kw = dict(strategy=strategy, dated_returns=r,
              benchmark_returns={d: 0.0003 for d in r}, lag=_lag(),
              median_hold_bars=10.0, pool_returns={"other": [0.0001] * len(r)},
              run_on="2026-08-28", seed=7, cost_basis="net of registry cost")
    kw.update(over)
    # F06 / CL-1469: the station registers no look without its window's
    # FILTERED composition, so the helper hands labels over the stream's dates.
    kw.setdefault("regime_labels", {d: ("LOW_VOLATILITY_RANGE", "FILTERED") for d in kw["dated_returns"]})
    return rw.run_station(tmp_path / "pool.jsonl", **kw)


def test_a_refusal_is_a_record_not_an_exception(tmp_path):
    """A station that raises cannot sit in a per-cell loop: one refused cell
    would end the cell. The refusal reaches the judge as a record and costs
    no trial."""
    rec = _station(tmp_path, _strategy(tmp_path, "extremes-only"))
    assert rec.status == "REFUSED" and "Phase 4" in rec.reason
    assert rec.result is None
    assert count(tmp_path / "pool.jsonl") == 0


def test_a_blank_cost_basis_is_a_caller_bug_and_raises(tmp_path):
    with pytest.raises(rw.RegimeWeightTestRefused, match="cost_basis"):
        _station(tmp_path, _strategy(tmp_path), cost_basis=" ")


def test_a_run_carries_the_specs_checklist_fields(tmp_path):
    rec = _station(tmp_path, _strategy(tmp_path))
    assert rec.status == "RAN"
    assert rec.w_cases_run == ("flat",)
    assert any("SPA" in c for c in rec.controls_used)
    assert rec.cost_basis == "net of registry cost"
    assert set(rec.lag_evidence) >= {"median_lag", "unresolved",
                                     "unresolved_share"}
    assert count(tmp_path / "pool.jsonl") == 1


def test_the_causal_weight_never_sees_the_future():
    """PLANTED LOOK-AHEAD: change only the LAST bars; every earlier weight
    must be unchanged. A full-sample target would move them all."""
    rng = random.Random(9)
    a = [rng.gauss(0, 0.01) for _ in range(600)]
    b = a[:500] + [x * 10 for x in a[500:]]
    wa, wb = rw.causal_volatility_weights(a), rw.causal_volatility_weights(b)
    assert wa[:501] == wb[:501]
    assert wa != wb


def test_the_causal_weight_derisks_never_levers_and_waits_for_history():
    rng = random.Random(5)
    r = [rng.gauss(0, 0.01 if i < 400 else 0.04) for i in range(700)]
    w = rw.causal_volatility_weights(r)
    assert all(x == 1.0 for x in w[:rw.VOL_LOOKBACK_BARS + rw.TARGET_MIN_HISTORY])
    assert max(w) <= rw.MAX_WEIGHT and min(w) >= rw.BASE_FLOOR
    assert min(w[450:]) < 0.5, "the high-volatility tail must be de-risked"


def test_a_volatility_scaled_station_uses_the_causal_rule(tmp_path):
    rec = _station(tmp_path, _strategy(tmp_path, "volatility-scaled"))
    assert rec.status == "RAN"
    dates = sorted(rec.result.weighted_returns)
    rng = random.Random(4)
    raw = [rng.gauss(0.0005, 0.01) for _ in range(400)]
    w = rw.causal_volatility_weights(raw)
    for d, x, wt in zip(dates, raw, w):
        assert abs(rec.result.weighted_returns[d] - wt * x) < 1e-12


def test_the_stale_n_is_quoted_as_superseded_not_deleted():
    src = inspect.getsource(rw.run_nested_test)
    assert "16 against a floor of 80" in src
    assert "SUPERSEDED" in src and "addendum 608" in src


def test_the_pre_registered_percentiles_are_recorded_before_any_challenger():
    assert rw.EXTREME_PERCENTILES == (10, 90)
    assert "PRE-REGISTERED" in inspect.getsource(rw)


# ----------------------------------------------------------------- gate --

def test_the_gate_carries_a_conforming_r24_declaration():
    from tools.r24_conformance import conforms, read_r24
    decl = read_r24(str(REPO / "scripts" / "mc_f11_regime_modules.py"))
    assert conforms(decl) == []


def test_the_gate_artifact_records_both_plants_and_they_held():
    art = json.loads((REPO / "artifacts" / "mc_f11_regime_modules.json")
                     .read_text(encoding="utf-8"))
    v = art["verdicts"]
    assert v["plants_run"] == 2
    assert v["RED_shuffle"].startswith("RED")
    assert v["GREEN_signal"].startswith("GREEN")
