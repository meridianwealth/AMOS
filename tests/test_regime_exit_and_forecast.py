"""Decay and prediction: three components that must stay separable.

**WHY SEPARATE MODULES AT ALL.** Detection, decay and prediction answer three
different questions, and a caller wanting one should not have to construct the
other two. The tests below hold those seams open — a forecaster that could not
run without a monitor, or a monitor that needed a forecaster, would have
merged three questions into one object and the smallest useful call would be
the largest.

**THE RESULT THIS FILE PINS IS A SPLIT ONE.** The decay monitor beats no-skill
comfortably (AUC 0.846 / 0.753 out of sample). The forecaster does NOT beat
persistence (-3.4%). Both are recorded, and the forecaster is not tuned
against the number that failed it — doing so would fit the out-of-sample
result, which is the overfit this whole apparatus exists to catch.
"""
import pytest

from adaptive_apex.runtime.parameter_store import (
    ParameterSetAbsent, ParameterStore,
)
from adaptive_apex.runtime import regime_exit as ex
from adaptive_apex.runtime import regime_forecast as fc


def observations(n=900, start="2014-01-01"):
    """Deterministic runs: long calm, short stress, alternating."""
    import datetime as dt
    d0 = dt.date.fromisoformat(start)
    seq = []
    i = 0
    while len(seq) < n:
        run = 40 if i % 2 == 0 else 6
        state = "RISK_ON_TREND" if i % 2 == 0 else "RISK_OFF_TREND"
        for a in range(run):
            seq.append((state, a + 1))
        i += 1
    seq = seq[:n]
    out = []
    for k, (state, age) in enumerate(seq):
        ends = any(seq[j][0] != state
                   for j in range(k + 1, min(k + 1 + ex.HORIZON_BARS, len(seq))))
        out.append({
            "ts": (d0 + dt.timedelta(days=k)).isoformat(),
            "state": state, "ends": ends,
            "age": float(age), "margin": 0.6 - 0.01 * min(age, 20),
            "vix": 14.0 + (8.0 if state == "RISK_OFF_TREND" else 0.0) + age * 0.05,
            "term_ratio": 0.86 + 0.004 * age,
            "participation": 0.25 + 0.01 * min(age, 20),
            "rho_proxy": 0.10 + 0.005 * min(age, 20),
            "d_vix": 0.4 if age <= 3 else -0.1,
            "d_term_ratio": 0.002 if age <= 3 else -0.0005,
        })
    return out


def fitted():
    obs = observations()
    end = obs[len(obs) // 2]["ts"]
    store = ParameterStore()
    store.register(ex.fit(obs, fit_input_span_end=end, recorded_at=end,
                          effective_from=end, decided_by="test",
                          decision_basis="fixture"))
    states = {o["ts"]: o["state"] for o in obs}
    store.register(fc.fit(states, fit_input_span_end=end, recorded_at=end,
                          effective_from=end, decided_by="test",
                          decision_basis="fixture"))
    return store, obs, end


# ── the seams: each component stands alone ───────────────────────────────────

def test_the_monitor_runs_without_a_forecaster():
    store, obs, _ = fitted()
    a = ex.ExitMonitor(store).assess(state="RISK_ON_TREND", features=obs[-1],
                                     computed_at=obs[-1]["ts"])
    assert a.probability is not None and a.basis == "MODEL"


def test_the_forecaster_runs_without_a_monitor_and_says_so():
    """**The absence is recorded, never treated as zero exit probability** —
    which would be a confident claim manufactured out of a missing input."""
    store, obs, _ = fitted()
    f = fc.RegimeForecaster(store).forecast(
        state="RISK_ON_TREND", computed_at=obs[-1]["ts"])
    assert f.basis == "PERSISTENCE_ONLY"
    assert f.distribution == {"RISK_ON_TREND": 1.0}
    assert "rather than assuming" in f.note


def test_the_baseline_is_a_real_object_not_a_description():
    """96.4% is the bar every forecaster must clear, so it is implemented and
    callable rather than quoted in a docstring."""
    f = fc.PersistenceOnly().forecast(state="RISK_OFF_TREND")
    assert f.most_likely == "RISK_OFF_TREND" and f.basis == "PERSISTENCE_ONLY"


def test_the_three_compose():
    store, obs, _ = fitted()
    mon, fore = ex.ExitMonitor(store), fc.RegimeForecaster(store)
    o = obs[-1]
    f = fore.forecast(state=o["state"], computed_at=o["ts"],
                      exit_assessment=mon.assess(state=o["state"], features=o,
                                                 computed_at=o["ts"]))
    assert f.basis == "EXIT_WEIGHTED"
    assert abs(sum(f.distribution.values()) - 1.0) < 1e-9


# ── the monitor refuses what it cannot fit ───────────────────────────────────

def test_a_state_with_no_variation_gets_a_base_rate_not_a_model():
    """**HIGH_VOLATILITY_DISLOCATION ends 98.2% of the time across 55
    observations.** A model fitted there reports a coefficient with the
    authority of a fit and the content of a single day."""
    obs = observations()
    for o in obs[:60]:
        o["state"], o["ends"] = "HIGH_VOLATILITY_DISLOCATION", True
    end = obs[-1]["ts"]
    ps = ex.fit(obs, fit_input_span_end=end, recorded_at=end,
                effective_from=end, decided_by="t", decision_basis="t")
    entry = ps.parameters["per_state"]["HIGH_VOLATILITY_DISLOCATION"]
    assert "weights" not in entry and "base_rate" in entry
    assert "HIGH_VOLATILITY_DISLOCATION" in ps.parameters["refused"]


def test_the_refusal_reaches_the_caller_as_a_basis_and_a_reason():
    obs = observations()
    for o in obs[:60]:
        o["state"], o["ends"] = "HIGH_VOLATILITY_DISLOCATION", True
    end = obs[-1]["ts"]
    store = ParameterStore()
    store.register(ex.fit(obs, fit_input_span_end=end, recorded_at=end,
                          effective_from=end, decided_by="t",
                          decision_basis="t"))
    a = ex.ExitMonitor(store).assess(
        state="HIGH_VOLATILITY_DISLOCATION", features=obs[0], computed_at=end)
    assert a.basis == "BASE_RATE" and a.reason
    assert a.probability is not None      # a frequency IS an answer


def test_an_unseen_state_returns_None_rather_than_a_number():
    store, obs, end = fitted()
    a = ex.ExitMonitor(store).assess(state="LIQUIDITY_STRESS",
                                     features=obs[-1], computed_at=obs[-1]["ts"])
    assert a.probability is None and "not present in the fit window" in a.reason


def test_there_is_no_ruled_fragility_threshold():
    """**Where to cut is a capital decision.** Baking a threshold in here
    would make a governance choice inside a measurement."""
    store, obs, _ = fitted()
    a = ex.ExitMonitor(store).assess(state="RISK_ON_TREND", features=obs[-1],
                                     computed_at=obs[-1]["ts"])
    with pytest.raises(ex.ExitMonitorError, match="capital decision"):
        a.is_fragile


# ── point-in-time ────────────────────────────────────────────────────────────

def test_assessing_before_the_fit_existed_is_refused():
    store, obs, _ = fitted()
    with pytest.raises(ParameterSetAbsent):
        ex.ExitMonitor(store).assess(state="RISK_ON_TREND", features=obs[0],
                                     computed_at="2010-01-01")


def test_the_fit_reads_only_rows_at_or_before_its_span_end():
    obs = observations()
    end = obs[400]["ts"]
    ps = ex.fit(obs, fit_input_span_end=end, recorded_at=end,
                effective_from=end, decided_by="t", decision_basis="t")
    assert ps.window_depth_bars == 401


# ── the transition matrix counts changes, not bars ───────────────────────────

def test_self_transitions_are_not_counted():
    """**A state that persists 300 bars and moves once contributes ONE
    transition.** Counting self-loops would make every row restate
    persistence rather than describe what follows an exit."""
    t = fc.count_transitions(["A"] * 300 + ["B"] * 5 + ["A"] * 10)
    assert t["A"] == {"B": 1.0}
    assert "A" not in t.get("A", {})


def test_a_state_that_never_exited_falls_back_and_records_why():
    store, obs, _ = fitted()
    fore = fc.RegimeForecaster(store)

    class _A:
        probability, basis, state = 0.9, "MODEL", "NOVEL"
    f = fore.forecast(state="NOVEL", computed_at=obs[-1]["ts"],
                      exit_assessment=_A())
    assert f.basis == "PERSISTENCE_ONLY" and "never exited" in f.note


# ── scoring reports the bar it must clear ────────────────────────────────────

def test_score_reports_the_persistence_baseline_beside_the_result():
    """**Accuracy alone is meaningless here.** Regimes persist across 96.4%
    of bars, so a constant forecast scores 96.4% and a reader without the
    baseline would call that excellent."""
    store, obs, _ = fitted()
    fore = fc.RegimeForecaster(store)
    f = {o["ts"]: fore.forecast(state=o["state"], computed_at=o["ts"])
         for o in obs[500:520]}
    a = {o["ts"]: o["state"] for o in obs[500:520]}
    s = fc.score(f, a)
    for key in ("accuracy", "persistence_baseline", "lift_over_persistence",
                "turns", "turn_accuracy"):
        assert key in s


def test_turn_accuracy_is_reported_separately():
    """**The only bars where a forecaster can add anything.** The aggregate
    is dominated by bars where nothing happened, so a forecaster can look
    excellent while being wrong on every change."""
    store, obs, _ = fitted()
    fore = fc.RegimeForecaster(store)
    f = {o["ts"]: fore.forecast(state=o["state"], computed_at=o["ts"])
         for o in obs[500:600]}
    a = {o["ts"]: ("RISK_OFF_TREND" if i % 3 else o["state"])
         for i, o in enumerate(obs[500:600])}
    s = fc.score(f, a)
    assert s["turns"] > 0
    # Persistence scores ZERO on turns by construction — it never changes.
    assert s["turn_accuracy"] is not None


def test_auc_is_used_because_accuracy_lies_on_imbalanced_labels():
    """A monitor that always answered 'it will not end' scores 84% accuracy
    on RISK_ON_TREND and is worthless. AUC asks whether the scores RANK."""
    assert ex.auc([0.9, 0.8, 0.2, 0.1], [True, True, False, False]) == 1.0
    assert ex.auc([0.1, 0.2, 0.8, 0.9], [True, True, False, False]) == 0.0
    assert ex.auc([0.5] * 4, [True, True, False, False]) == 0.5
    assert ex.auc([0.9, 0.8], [True, True]) is None    # no negatives


def test_neither_module_reads_a_clock():
    import inspect
    for mod in (ex, fc):
        src = inspect.getsource(mod)
        for forbidden in ("datetime.now", "date.today", "time.time",
                          "utcnow", "random."):
            assert forbidden not in src, f"{forbidden} in {mod.__name__}"
