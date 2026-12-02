"""R-EST-16 — the calibration haircut, ruled by Hussain 2026-08-25.

**WHY THIS FILE EXISTS AT ALL.** The haircut changed what
`RegimeForecaster.forecast` returns for every exit-weighted call, and the 16
tests in `test_regime_exit_and_forecast.py` all passed UNCHANGED. That is not
reassurance — it is a coverage gap. Not one of them pinned a probability or a
distribution value on the EXIT_WEIGHTED path, so the behaviour could be
altered arbitrarily without any test noticing.

WHAT WAS RULED, AND ON WHAT EVIDENCE
=====================================
The exit monitor's problem is CALIBRATION, not DISCRIMINATION:

  * it ranks fragile above stable with AUC 0.814, above 0.55 on 23 of 23
    instruments — the ranking is sound;
  * it says 90-100% and 52.7% happen; it says 70-80% and 48.4% happen. It is
    over-confident by up to 42 percentage points, and ONLY at the loud end —
    below 50% it is accurate to within a point.

So the fix shrinks the level and leaves the ranking alone. Measured on a
held-out 40%, with the shrinkage chosen on a separate validation slice:

    Brier, persistence point mass   0.2858
    Brier, raw monitor              0.2732    accuracy -6.02% vs persistence
    Brier, haircut 0.5              0.2354    accuracy +0.00% vs persistence

**THE TRAP THESE TESTS GUARD AGAINST.** Accuracy is FLAT across every haircut
at or below 0.5 — the argmax does not move. So a test written against
`most_likely` would pass identically whether the ruling were implemented,
reverted, or corrupted. Every assertion here is on the DISTRIBUTION or on the
probability, deliberately.
"""
import pytest

from adaptive_apex.runtime import regime_exit as ex
from adaptive_apex.runtime import regime_forecast as rf
from adaptive_apex.runtime.parameter_store import ParameterStore

STATE = "LOW_VOLATILITY_RANGE"
OTHER = "VOLATILE_DRAWDOWN"


@pytest.fixture()
def forecaster():
    """A fitted transition model. 300 bars clears R-EST-5's floor of 250."""
    lab = {f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}":
           (STATE if i % 7 else OTHER) for i in range(300)}
    ds = sorted(lab)
    ps = rf.fit(lab, fit_input_span_end=ds[-1], recorded_at=ds[-1],
                effective_from="2021-01-01",
                decided_by="test fixture", decision_basis="test fixture")
    store = ParameterStore()
    store.register(ps)
    return rf.RegimeForecaster(store)


def call(f, p, **kw):
    a = ex.ExitAssessment(state=STATE, probability=p, basis="MODEL",
                          horizon_bars=5)
    return f.forecast(state=STATE, computed_at="2021-02-01",
                      exit_assessment=a, **kw)


# ── the ruled behaviour ──────────────────────────────────────────────────────

def test_a_loud_alarm_is_shrunk_toward_the_base_rate(forecaster):
    """0.95 raw, base 0.5, haircut 0.5 -> 0.725. The arithmetic of the ruling,
    pinned so a silent change to HAIRCUT cannot pass."""
    r = call(forecaster, 0.95)
    assert r.exit_probability == pytest.approx(0.725)
    assert r.distribution[STATE] == pytest.approx(0.275)


def test_a_quiet_signal_is_barely_moved(forecaster):
    """**THE HALF THAT MUST NOT BE BROKEN.** Below 50% the monitor is accurate
    to within a point, so the haircut must leave those calls close to where
    they were. Shrinking everything equally would fix the loud end by
    destroying the quiet end."""
    raw, r = 0.45, call(forecaster, 0.45)
    assert abs(r.exit_probability - raw) < 0.03


def test_the_probability_reported_is_the_one_that_acted(forecaster):
    """Reporting the RAW figure on the result would describe a forecast nobody
    made. The raw value stays recoverable from the note."""
    r = call(forecaster, 0.95)
    assert r.exit_probability == pytest.approx(0.725)
    assert "0.9500" in r.note and "0.7250" in r.note


def test_haircut_one_recovers_the_pre_ruling_behaviour(forecaster):
    """The ruling's effect must be MEASURABLE, not merely asserted — so the
    old behaviour has to remain reachable to compare against."""
    r = call(forecaster, 0.95, haircut=1.0)
    assert r.exit_probability == pytest.approx(0.95)
    assert "DISABLED" in r.note


def test_a_caller_may_supply_its_own_base_rate(forecaster):
    """A state's own exit rate beats the neutral fallback. With base 0.1 and
    haircut 0.5, a 0.9 alarm lands at 0.5 rather than 0.7."""
    r = call(forecaster, 0.9, base_rate=0.1)
    assert r.exit_probability == pytest.approx(0.5)


def test_the_default_is_the_ruled_value(forecaster):
    """A caller that passes nothing must get the RULED behaviour, not the raw
    one. If the default ever reverts to 1.0 this is the test that says so."""
    assert rf.HAIRCUT == 0.5
    assert call(forecaster, 0.95).exit_probability == pytest.approx(0.725)


# ── the anti-vacuity probe ───────────────────────────────────────────────────

def test_the_argmax_cannot_see_the_ruling_at_all(forecaster):
    """**R-COV-14. THE REASON EVERY OTHER ASSERTION HERE READS THE
    DISTRIBUTION.**

    At 0.95 raw, both the haircut and no-haircut versions still name the same
    most-likely state. A test written against `most_likely` would therefore
    pass whether the ruling were implemented or not — which is exactly how the
    16 pre-existing tests passed unchanged through this behaviour change.
    """
    a = call(forecaster, 0.95)
    b = call(forecaster, 0.95, haircut=1.0)
    assert a.most_likely == b.most_likely, (
        "the fixture no longer demonstrates the blind spot, so this probe "
        "proves nothing — pick a probability where the argmax agrees")
    assert a.distribution != b.distribution, (
        "the distributions are identical, so the haircut is NOT being applied")


def test_no_exit_assessment_still_degrades_to_persistence(forecaster):
    """The haircut must not quietly turn an absence into a 50% exit claim.
    None means 'not measured', and that is unchanged by the ruling."""
    r = forecaster.forecast(state=STATE, computed_at="2021-02-01")
    assert r.basis == "PERSISTENCE_ONLY"
    assert r.distribution == {STATE: 1.0}
    assert r.exit_probability is None


def test_the_model_version_records_the_behaviour_change(forecaster):
    """Two different models under one version string are indistinguishable in
    the record, which is the whole reason the field exists."""
    assert rf.MODEL_VERSION == "FORECAST-2"


def test_the_distribution_carries_a_warning_against_reading_the_label():
    """The measured gain is 17.6% on Brier and 0.00% on accuracy. A consumer
    reading `most_likely` gets none of it and would be right to call the
    forecaster worthless — so the field says so where it will be read."""
    import inspect
    src = inspect.getsource(rf.Forecast)
    assert "most_likely" in src and "17.6%" in src
