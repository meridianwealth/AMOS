"""F11 / CL-1370, CL-04 (session A1, 2026-12-10): ONE regime predictor folds the estimator, the decay
monitor and the forecaster behind one call (`regime_forecast.RegimePredictor`), degrades openly, and
`scripts/cross_asset_loop.py` reaches the monitor through it with its recorded fields unchanged.

RED plants (the fault: no one call; a missing component read as an answer):
  test_one_call_answers_state_fragility_and_forecast_with_provenance
  test_missing_monitor_is_named_not_read_as_no_exit
  test_cross_asset_loop_reaches_the_monitor_through_the_predictor
GREEN twins (same path, healthy): the haircut, the base-rate and the detector tests below.
"""
from __future__ import annotations

import importlib.util
import random
from pathlib import Path

import pytest

from adaptive_apex.runtime import regime_estimator as RE
from adaptive_apex.runtime import regime_exit as RX
from adaptive_apex.runtime import regime_forecast as RF
from adaptive_apex.runtime.parameter_store import ParameterStore

ROOT = Path(__file__).resolve().parents[1]
S_A, S_B = "CALM", "STRESS"


def _world(n=900, seed=3):
    """A two-state series whose exit hazard is a logistic in `vix`, with dated covariates."""
    rng = random.Random(seed)
    series, cov, state, d0 = [], {}, S_A, 0
    for i in range(n):
        ts = f"2020-{i:05d}"
        v = rng.gauss(0, 1)
        cov[ts] = {"vix": v, "term_ratio": rng.gauss(0, 1), "participation": rng.gauss(0, 1),
                   "rho_proxy": rng.gauss(0, 1)}
        if rng.random() < 1 / (1 + 2.718 ** -(2.5 * v - 2.0)):
            state = S_B if state == S_A else S_A
        series.append((ts, state))
    return series, cov


def _fitted(series, cov):
    obs = RX.observations(series, cov)
    who = dict(decided_by="test_cl1370", decision_basis="a fixed test world")
    end = series[int(len(series) * 0.6)][0]
    eff = series[int(len(series) * 0.6) + 1][0]
    mon, amon, cst, fst = ParameterStore(), ParameterStore(), ParameterStore(), ParameterStore()
    mon.register(RX.fit(obs, fit_input_span_end=end, recorded_at=end, effective_from=eff, **who))
    amon.register(RX.fit(RX.aligned(obs), fit_input_span_end=end, recorded_at=end, effective_from=eff, **who))
    cst.register(RF.fit_climatology({"u": dict(series)}, fit_input_span_end=end, recorded_at=end,
                                    effective_from=eff, horizon_bars=RX.HORIZON_BARS, **who))
    fst.register(RF.fit(dict(series), fit_input_span_end=end, recorded_at=end, effective_from=eff, **who))
    return (RX.ExitMonitor(mon), RX.ExitMonitor(amon), RF.HorizonClimatology(cst),
            RF.RegimeForecaster(fst), eff)


@pytest.fixture(scope="module")
def world():
    series, cov = _world()
    mon, amon, clim, ruled, eff = _fitted(series, cov)
    later = [ts for ts, _ in series if ts >= eff]
    return series, cov, mon, amon, clim, ruled, later


def test_one_call_answers_state_fragility_and_forecast_with_provenance(world):
    series, cov, mon, amon, clim, ruled, later = world
    ts = later[10]
    pr = RF.RegimePredictor(monitor=mon, forecaster=ruled).predict(
        computed_at=ts, state=dict(series)[ts], row=cov[ts], prior=None, margin=0.0, age=3)
    assert pr.complete and pr.missing == {}
    assert pr.state == dict(series)[ts]
    assert pr.fragility_basis == "MODEL" and 0.0 <= pr.fragility <= 1.0
    assert pr.forecast is not None and abs(sum(pr.forecast.distribution.values()) - 1) < 1e-9
    assert set(pr.provenance) >= {"detector", "monitor", "forecaster"}
    assert pr.provenance["monitor"].startswith(RX.MODEL_VERSION)
    assert pr.version == RF.PREDICTOR_VERSION


def test_missing_monitor_is_named_not_read_as_no_exit(world):
    series, cov, mon, amon, clim, ruled, later = world
    ts = later[5]
    pr = RF.RegimePredictor(forecaster=ruled).predict(computed_at=ts, state=dict(series)[ts])
    assert pr.fragility is None and pr.fragility_basis == "ABSENT"
    assert "monitor" in pr.missing and not pr.complete
    # the ruled forecaster, given no exit probability, says persistence and says why
    assert pr.forecast.basis == "PERSISTENCE_ONLY" and "no exit probability" in pr.forecast.note


def test_no_state_and_no_detector_answers_nothing_and_names_all_three():
    pr = RF.RegimePredictor().predict(computed_at="2026-12-10")
    assert pr.state is None and pr.forecast is None and pr.fragility is None
    assert set(pr.missing) == set(RF.COMPONENTS)


def test_haircut_acts_toward_the_states_own_base_rate_and_raw_is_kept(world):
    series, cov, mon, amon, clim, ruled, later = world
    ts = next(t for t in later if dict(series)[t] == S_A)
    kw = dict(computed_at=ts, state=S_A, row=cov[ts], prior=None, margin=0.0, age=2)
    half = RF.RegimePredictor(monitor=mon).predict(**kw)
    raw = RF.RegimePredictor(monitor=mon, haircut=1.0).predict(**kw)
    base = mon._resolved.parameters["per_state"][S_A]["base_rate"]
    assert half.fragility_raw == raw.fragility_raw == raw.fragility
    assert half.fragility == pytest.approx(base + RF.HAIRCUT * (raw.fragility_raw - base))


def test_ruled_forecaster_through_the_predictor_matches_it_called_by_hand(world):
    series, cov, mon, amon, clim, ruled, later = world
    ts = later[20]
    st = dict(series)[ts]
    feats = RX.features_from(cov[ts], age=4, margin=0.0, prior=None)
    ex = mon.assess(state=st, features=feats, computed_at=ts)
    base = mon._resolved.parameters["per_state"][st]["base_rate"]
    by_hand = ruled.forecast(state=st, computed_at=ts, exit_assessment=ex, base_rate=base)
    pr = RF.RegimePredictor(monitor=mon, forecaster=ruled).predict(computed_at=ts, state=st,
                                                                   features=feats)
    assert pr.forecast.distribution == by_hand.distribution
    assert pr.forecast.exit_probability == pytest.approx(pr.fragility)


def test_aligned_candidate_through_the_predictor_matches_it_called_by_hand(world):
    series, cov, mon, amon, clim, ruled, later = world
    ts = later[30]
    st = dict(series)[ts]
    feats = RX.features_from(cov[ts], age=1, margin=0.0, prior=None)
    cand = RF.AlignedForecaster(clim)
    by_hand = cand.forecast(state=st, computed_at=ts,
                            exit_assessment=amon.assess(state=st, features=feats, computed_at=ts))
    pr = RF.RegimePredictor(monitor=mon, forecaster=cand, aligned_monitor=amon).predict(
        computed_at=ts, state=st, features=feats)
    assert pr.forecast.distribution == by_hand.distribution
    assert "aligned_monitor" in pr.provenance


def test_filtered_label_detector_reads_the_causal_label_of_the_last_bar():
    rng = random.Random(11)
    px, window = 100.0, []
    for i in range(700):
        px *= 1 + rng.gauss(0, 0.01 if i % 200 < 120 else 0.03)
        window.append({"ts": f"d{i:05d}", "close": px})
    det = RF.FilteredLabelDetector().detect(window, computed_at=window[-1]["ts"])
    labels = RE.filtered_labels(window)
    assert det.state == labels[window[-1]["ts"]][0]
    run = 0
    for ev in reversed(window[:-1]):
        if labels.get(ev["ts"], (None,))[0] != det.state:
            break
        run += 1
    assert det.age == run
    pr = RF.RegimePredictor(detector=RF.FilteredLabelDetector()).predict(
        computed_at=window[-1]["ts"], window=window)
    assert pr.state == det.state and "monitor" in pr.missing and "forecaster" in pr.missing
    short = RF.FilteredLabelDetector().detect(window[:50], computed_at=window[49]["ts"])
    assert short.state is None and "no causal label" in short.note


def test_the_predictor_sizes_nothing_and_states_no_threshold(world):
    series, cov, mon, amon, clim, ruled, later = world
    ts = later[3]
    pr = RF.RegimePredictor(monitor=mon).predict(computed_at=ts, state=dict(series)[ts],
                                                 row=cov[ts], age=0)
    assert not any(hasattr(pr, a) for a in ("size", "multiplier", "is_fragile"))
    with pytest.raises(RX.ExitMonitorError):
        pr.assessment.is_fragile


def _loop():
    spec = importlib.util.spec_from_file_location("cal_cl1370", ROOT / "scripts" / "cross_asset_loop.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cross_asset_loop_reaches_the_monitor_through_the_predictor(world):
    series, cov, *_ = world
    cal = _loop()
    calls = [{"as_of_bar": ts, "declared_regime": st, "margin": 0.1} for ts, st in series]
    old_share = cal.FRAGILITY_FIT_SHARE
    models, why = cal.fragility_models(calls, cov, route_from="9999")
    assert models is not None, why
    assert isinstance(models["predictor"], RF.RegimePredictor)
    assert models["predictor"].monitor is models["monitor"]
    ts = [c["as_of_bar"] for c in calls if c["as_of_bar"] >= models["effective_from"]][7]
    i = [c["as_of_bar"] for c in calls].index(ts)
    st = calls[i]["declared_regime"]
    got = cal.fragility_fields(models, ts=ts, state=st, margin=0.1, age=2, row=cov[ts],
                               prior=cov[calls[i - RX.HORIZON_BARS]["as_of_bar"]])
    # the hand composition the loop carried until 2026-12-10, recomputed here
    feats = RX.features_from(cov[ts], age=2, margin=0.1, prior=cov[calls[i - RX.HORIZON_BARS]["as_of_bar"]])
    ex = models["monitor"].assess(state=st, features=feats, computed_at=ts)
    al = models["aligned"].assess(state=st, features=feats, computed_at=ts)
    ca = models["candidate"].forecast(state=st, computed_at=ts, exit_assessment=al)
    assert got["fragility"]["p_exit_within_5"] == ex.probability
    assert got["fragility"]["basis"] == ex.basis
    assert got["forecast_5"]["candidate"] == ca.distribution
    assert got["forecast_5"]["candidate_basis"] == ca.basis
    assert cal.FRAGILITY_FIT_SHARE == old_share
