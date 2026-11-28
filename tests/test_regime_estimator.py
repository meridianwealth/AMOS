"""The fitted regime estimator: is it still point-in-time, and still scoreable?

**THE TWO WAYS THIS BUILD CAN GO WRONG SILENTLY.**

1. **Lookahead.** A model fitted on the whole history and labelled backwards
   produces beautiful, worthless labels. `RegimeAssess.assess` says its own
   FILTERED mark was *"HALF VERIFIED, HALF ASSERTED"* — the observation side
   checked, the PARAMETER side not. This estimator closes the parameter side
   by resolving a dated `ParameterSet`, and the checks below are what stop
   that closing from rotting.

2. **Scoring against itself.** A regime label has no ground truth, so the
   target is a SMOOTHED hindsight label. If a filtered call were ever scored
   against another filtered call, the number would measure two guesses
   agreeing and would read as accuracy.
"""
import pytest

from adaptive_apex.contracts.regime import (
    CROSS_ASSET_STATES, SINGLE_ASSET_STATES,
)
from adaptive_apex.runtime.parameter_store import (
    ParameterSetAbsent, ParameterStore,
)
from adaptive_apex.runtime.regime_assess import RegimeAssess
from adaptive_apex.runtime.regime_estimator import (
    FAMILY, MIN_BARS, FittedQuantileEstimator, RegimeEstimatorError, fit,
    score_agreement, smoothed_labels,
)


def series(n=1200, start="2016-01-01"):
    """A deterministic series with a calm stretch and a volatile drawdown."""
    import datetime as dt
    d0 = dt.date.fromisoformat(start)
    out, px = [], 100.0
    for i in range(n):
        if i < int(n * 0.62):
            px *= 1.0004 if i % 2 else 0.9998        # calm drift up
        elif i < int(n * 0.62) + 120:
            px *= 0.975 if i % 3 else 1.012          # volatile drawdown
        else:
            px *= 1.02 if i % 3 else 0.99            # volatile advance
        out.append({"ts": (d0 + dt.timedelta(days=i)).isoformat(),
                    "close": round(px, 6)})
    return out


def fitted_store(bars, upto=None):
    upto = upto or len(bars) // 2
    end = bars[upto - 1]["ts"]
    store = ParameterStore()
    store.register(fit(bars[:upto], fit_input_span_end=end, recorded_at=end,
                       effective_from=end, decided_by="test",
                       decision_basis="test fixture"))
    return store, end


# ── lookahead: the defect this build exists to close ─────────────────────────

def test_a_fit_whose_bars_postdate_its_declared_span_is_refused():
    """**The span end is what a later resolution CHECKS.** Declaring one the
    fit violates would make every downstream lookahead check pass on a false
    claim — worse than having no check."""
    bars = series()
    with pytest.raises(RegimeEstimatorError, match="after the declared"):
        fit(bars, fit_input_span_end=bars[10]["ts"], recorded_at="2020-01-01",
            effective_from="2020-01-01")


def test_estimating_before_the_parameters_existed_is_refused():
    """**SELECTION lookahead.** A call at a moment when the fit had not yet
    been recorded would be using a model chosen with knowledge of what
    happened — R-PS-1's second conjunct."""
    bars = series()
    store, end = fitted_store(bars)
    est = FittedQuantileEstimator(store)
    with pytest.raises(ParameterSetAbsent):
        est.estimate(bars[:50], computed_at="2015-01-01")


def test_the_model_version_carries_the_knowledge_time():
    """`assess` records that `model_version` *"identifies a model but carries
    no knowledge time, so there is nothing to compare against"*. It does now,
    and `RegimeAssess` copies it onto the call."""
    bars = series()
    store, end = fitted_store(bars)
    est = FittedQuantileEstimator(store)
    est.estimate(bars, computed_at=bars[-1]["ts"])
    assert "known=" in est.model_version and "span=" in est.model_version
    assert end in est.model_version


def test_the_service_still_refuses_a_window_containing_the_future():
    """The observation-side half, unchanged — asserted here so this build
    cannot be read as having replaced it."""
    from adaptive_apex.runtime.regime_assess import RegimeCallInvalid
    bars = series()
    store, end = fitted_store(bars)
    svc = RegimeAssess(estimator=FittedQuantileEstimator(store))
    with pytest.raises(RegimeCallInvalid, match="was handed the future"):
        svc.assess(bars, computed_at=bars[-1]["ts"],
                   effective_at=bars[len(bars) // 2]["ts"])


def test_features_read_only_bars_at_or_before_the_index():
    """The one rule that keeps this point-in-time. Truncating the series
    after the index must not change the features at it."""
    from adaptive_apex.runtime.regime_estimator import _closes, features_at
    bars = series()
    closes = _closes(bars)
    i = 300
    assert features_at(closes, i) == features_at(closes[:i + 1], i)


# ── R-VOC-4: what this estimator may emit ────────────────────────────────────

def test_it_emits_only_single_asset_states():
    """**Ruled by Hussain 2026-08-14.** A model reading one instrument's
    returns cannot see capital rotating between asset classes, so the
    cross-asset names are not its to place mass on."""
    bars = series()
    store, _ = fitted_store(bars)
    est = FittedQuantileEstimator(store)
    # From the FIT POINT onward: a call before `effective_from` is refused
    # by the store, which is the guard tested separately above.
    for i in range(len(bars) // 2, len(bars), 37):
        dist, _ = est.estimate(bars[:i], computed_at=bars[i - 1]["ts"])
        assert set(dist) <= SINGLE_ASSET_STATES
        assert not set(dist) & CROSS_ASSET_STATES


def test_a_short_window_says_insufficient_history_rather_than_guessing():
    bars = series()
    store, _ = fitted_store(bars)
    est = FittedQuantileEstimator(store)
    # A window shorter than MIN_BARS, but a call moment the store covers —
    # isolating the history question from the parameter-resolution one.
    dist, reason = est.estimate(bars[len(bars)//2:len(bars)//2 + 40],
                                computed_at=bars[-1]["ts"])
    assert reason == "INSUFFICIENT_HISTORY"
    assert len(set(round(v, 9) for v in dist.values())) == 1   # flat


def test_a_fit_on_too_little_history_is_refused():
    bars = series(n=MIN_BARS + 200)
    with pytest.raises(RegimeEstimatorError, match="order statistic of noise"):
        fit(bars[:120], fit_input_span_end=bars[119]["ts"],
            recorded_at=bars[119]["ts"], effective_from=bars[119]["ts"])


def test_the_distribution_is_soft_not_one_hot():
    """`RegimeCall` derives confidence from the distribution's margin, so a
    one-hot assignment would report every call as maximally confident —
    including the ones sitting on a threshold."""
    bars = series()
    store, _ = fitted_store(bars)
    est = FittedQuantileEstimator(store)
    dist, _ = est.estimate(bars, computed_at=bars[-1]["ts"])
    assert all(0.0 < v < 1.0 for v in dist.values())


def test_calls_are_well_formed_through_the_real_service():
    """End-to-end: every invariant `RegimeCall` enforces still holds."""
    bars = series()
    store, _ = fitted_store(bars)
    svc = RegimeAssess(estimator=FittedQuantileEstimator(store))
    for i in range(len(bars) // 2, len(bars), 29):
        c = svc.assess(bars[:i], computed_at=bars[i - 1]["ts"])
        assert c.information_set == "FILTERED"
        assert abs(sum(c.distribution.values()) - 1.0) < 1e-9
        assert 0.0 <= c.regime_confidence <= 1.0


# ── scoring cannot be done against another guess ─────────────────────────────

def test_scoring_against_an_unmarked_target_is_refused():
    """**Scoring a filtered call against another filtered call measures two
    guesses agreeing and reads as accuracy.**"""
    calls = {"2020-01-01": ("LOW_VOLATILITY_RANGE", 0.8)}
    with pytest.raises(RegimeEstimatorError, match="not marked SMOOTHED"):
        score_agreement(calls, {"2020-01-01": ("LOW_VOLATILITY_RANGE", "FILTERED")})


def test_smoothed_labels_are_marked_as_such():
    labels = smoothed_labels(series())
    assert labels and all(v[1] == "SMOOTHED" for v in labels.values())


def test_the_baseline_is_reported_beside_the_agreement():
    """**A single-state estimator scores whatever that state's base rate is.**
    Agreement without the majority-class baseline reads as skill."""
    bars = series()
    labels = smoothed_labels(bars)
    calls = {ts: ("LOW_VOLATILITY_RANGE", 0.9) for ts in labels}
    s = score_agreement(calls, labels)
    assert s["agreement"] == pytest.approx(s["majority_class_baseline"])


def test_persistence_falls_when_the_declared_state_flips():
    """A state that flips every bar is not a regime, however accurate each
    flip is."""
    labels = smoothed_labels(series())
    ts = sorted(labels)
    flipping = {t: (("LOW_VOLATILITY_RANGE" if i % 2 else "VOLATILE_DRAWDOWN"),
                    0.5) for i, t in enumerate(ts)}
    steady = {t: ("LOW_VOLATILITY_RANGE", 0.5) for t in ts}
    assert score_agreement(flipping, labels)["persistence"] < 0.1
    assert score_agreement(steady, labels)["persistence"] == 1.0


def test_no_overlap_reports_none_rather_than_a_number():
    labels = smoothed_labels(series())
    s = score_agreement({"1999-01-01": ("LOW_VOLATILITY_RANGE", 0.5)}, labels)
    assert s["n"] == 0 and s["agreement"] is None


def test_it_reads_no_clock():
    import inspect

    from adaptive_apex.runtime import regime_estimator
    src = inspect.getsource(regime_estimator)
    for forbidden in ("datetime.now", "date.today", "time.time", "utcnow",
                      "random."):
        assert forbidden not in src, f"{forbidden} reached the estimator"
