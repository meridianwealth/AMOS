"""CalibrationRow's three moments, and the type that says a row is not one.

Ruled 2026-08-19: the ANCHOR (when the information was actually available),
the ENTRY moment, and the RESOLUTION moment — stored, absolute, and loud in
their absence.

**THE SENTINEL IS A TYPE, NOT A LITERAL.** `exit_reason="PREDICTION_ONLY"`
occurred once in the estate and was read by nothing; it also said the wrong
kind of thing, since `exit_reason` names how an outcome ENDED while this says
the row is not an outcome at all. The literal is left standing and is no
longer load-bearing.

**ABSENT AND NOT-AN-OBSERVATION ARE DIFFERENT REFUSALS**, following
`parameter_store.ParameterSetMalformed` — *"two different facts that must not
share one signal."*
"""
from __future__ import annotations

import dataclasses

import pytest

from adaptive_apex.contracts.observation import (
    NOT_AN_OBSERVATION,
    NotAnObservation,
    NotAnObservationError,
    is_observation,
    require_observation,
)
from adaptive_apex.research.calibration_dataset import (
    CalibrationRow,
    CalibrationRowMalformed,
)

ANCHOR = 1_700_000_000.0
ENTRY = ANCHOR + 90.0
RESOLVED = ANCHOR + 6 * 14_400.0


def _row(**over) -> CalibrationRow:
    kwargs = dict(
        trend_strength=0.4, adx_14=25.0, atr_pct=0.02,
        breakout_up=True, range_expansion=False, volume_confirmed=True,
        stop_bps=100.0, target_bps=150.0,
        forward_return_bps=42.0, max_favorable_bps=60.0,
        max_adverse_bps=-20.0,
        hit_target=False, hit_stop=False,
        holding_period_bars=6, exit_reason="TIME_EXIT",
        information_anchor=ANCHOR, entry_at=ENTRY, resolved_at=RESOLVED,
    )
    kwargs.update(over)
    return CalibrationRow(**kwargs)


# ───────────────────────────── the three fields exist and are stored


def test_the_row_carries_three_distinct_moments():
    row = _row()
    assert row.information_anchor == ANCHOR
    assert row.entry_at == ENTRY
    assert row.resolved_at == RESOLVED
    assert row.is_training_observation is True


def test_resolution_is_stored_because_it_cannot_be_derived():
    """**The real ground, and it is narrower than "safer".**

    Deriving `resolved_at` needs a BAR INTERVAL. No field on this row records
    one: `holding_period_bars` counts bars whose length the row never states.
    Storing is not the safer option — it is the only one.
    """
    fields = {f.name for f in dataclasses.fields(CalibrationRow)}
    assert "resolved_at" in fields
    assert not {f for f in fields if "interval" in f or "bar_seconds" in f}, (
        "an interval field now exists — if a row can state its bar length, "
        "re-examine whether resolution must still be stored")


def test_the_moments_are_absolute_not_bar_counts():
    """Absolute moments answer "did these two rows observe overlapping
    outcomes"; bar counts cannot, because two rows may count bars of different
    lengths. That is what keeps a purge distance buildable."""
    early = _row(information_anchor=ANCHOR, resolved_at=ANCHOR + 3600)
    late = _row(information_anchor=ANCHOR + 1800, resolved_at=ANCHOR + 7200)

    overlap = min(early.resolved_at, late.resolved_at) - max(
        early.information_anchor, late.information_anchor)
    assert overlap > 0, "computable from the row alone, with no interval"


def test_latency_is_the_gap_the_two_moments_exist_to_express():
    assert _row().latency_seconds == pytest.approx(90.0)
    assert _row(entry_at=ANCHOR).latency_seconds == 0.0, (
        "a zero gap is a real measurement, not a missing one")


# ───────────────────────────── absence is LOUD


@pytest.mark.parametrize("field", ["information_anchor", "entry_at",
                                   "resolved_at"])
def test_a_row_missing_any_moment_raises_and_names_which(field):
    """**Ruling 3.** One producer supplying `None` makes every derived
    quantity quietly partial, so the refusal names the field."""
    with pytest.raises(CalibrationRowMalformed, match=field):
        _row(**{field: None})


@pytest.mark.parametrize("field", ["information_anchor", "entry_at",
                                   "resolved_at"])
def test_a_moment_of_the_wrong_type_is_refused_too(field):
    with pytest.raises(CalibrationRowMalformed, match="neither a moment"):
        _row(**{field: "2026-08-19"})


def test_absent_and_not_an_observation_do_not_share_a_signal():
    """**The `ParameterSetMalformed` precedent, applied.** `None` means a
    producer forgot; `NOT_AN_OBSERVATION` means the row truthfully observed
    nothing. Collapsing them would let the first pass as the second."""
    with pytest.raises(CalibrationRowMalformed):
        _row(resolved_at=None)

    sentinel_row = _row(information_anchor=NOT_AN_OBSERVATION,
                        entry_at=NOT_AN_OBSERVATION,
                        resolved_at=NOT_AN_OBSERVATION)
    assert sentinel_row.is_training_observation is False

    assert CalibrationRowMalformed is not NotAnObservationError
    assert not issubclass(CalibrationRowMalformed, NotAnObservationError)


# ───────────────────────────── refused by TYPE, not by string


def test_a_prediction_row_is_refused_by_type_not_by_inspecting_a_string():
    """**The sentinel is a type.** The refusal asks by identity; it never
    matches `exit_reason` or any other text."""
    from adaptive_apex.features.combine import FeatureBundle  # noqa: F401
    from adaptive_apex.research.calibration_dataset import (
        build_runtime_lookup_row)

    class _D:
        trend_strength, adx_14, atr_pct = 0.4, 25.0, 0.02

    class _H:
        breakout_up, range_expansion, volume_confirmed = True, False, True

    class _F:
        daily, h4 = _D(), _H()

    row = build_runtime_lookup_row(features=_F(), stop_bps=100.0,
                                   target_bps=150.0)

    assert row.information_anchor is NOT_AN_OBSERVATION
    assert row.is_training_observation is False

    with pytest.raises(NotAnObservationError, match="resolved_at"):
        require_observation(row.resolved_at, field="resolved_at")

    # Latency is the sentinel, NOT zero — zero would read as instantaneous
    # execution, which is a measurement this row never made.
    assert row.latency_seconds is NOT_AN_OBSERVATION


def test_the_old_literal_is_no_longer_the_signal():
    """It is left standing and is no longer load-bearing. A consumer that
    still matched on it would be reading a string where a type now exists."""
    from adaptive_apex.research.calibration_dataset import (
        build_runtime_lookup_row)

    class _D:
        trend_strength, adx_14, atr_pct = 0.4, 25.0, 0.02

    class _H:
        breakout_up, range_expansion, volume_confirmed = True, False, True

    class _F:
        daily, h4 = _D(), _H()

    row = build_runtime_lookup_row(features=_F(), stop_bps=1.0, target_bps=2.0)
    assert row.exit_reason == "PREDICTION_ONLY"       # still there
    assert row.is_training_observation is False       # and no longer needed

    # A TRAINING row could carry any exit_reason, so the string can never be
    # the discriminator. This is why the type exists.
    assert _row(exit_reason="PREDICTION_ONLY").is_training_observation is True


# ───────────────────────────── the controls on the controls


def test_each_refusal_fires_on_a_constructed_failing_case():
    """**THE CONTROL.** Every producer in the estate supplies all three
    moments today, so the assertions above run over a uniform collection —
    the shape this estate has found four times, where a check is green
    because nothing varies.

    So each failing case is CONSTRUCTED and required to raise, and the
    well-formed case is required NOT to.
    """
    _row()                                            # must not raise

    for field in ("information_anchor", "entry_at", "resolved_at"):
        with pytest.raises(CalibrationRowMalformed):
            _row(**{field: None})

    with pytest.raises(NotAnObservationError):
        require_observation(NOT_AN_OBSERVATION, field="x")
    assert require_observation(0.0, field="x") == 0.0, (
        "0.0 is a legitimate epoch moment and must survive the check — a "
        "truthiness test here would silently reclassify it")


def test_the_sentinel_is_a_singleton_compared_by_identity():
    assert NotAnObservation() is NOT_AN_OBSERVATION
    assert is_observation(NOT_AN_OBSERVATION) is False
    assert is_observation(0.0) is True
    assert bool(NOT_AN_OBSERVATION) is False
    assert repr(NOT_AN_OBSERVATION) == "NOT_AN_OBSERVATION"


def test_no_alpha_model_was_required_to_change():
    """Act one does not touch an alpha model. `build_runtime_lookup_row`'s
    only caller is `alpha/empirical_bucket_forecast.py:41`, so its signature
    is deliberately unchanged — a prediction-time caller has no moments to
    give, and requiring them would have forced that edit."""
    import inspect

    from adaptive_apex.research.calibration_dataset import (
        build_runtime_lookup_row)

    params = inspect.signature(build_runtime_lookup_row).parameters
    assert set(params) == {"features", "stop_bps", "target_bps"}, (
        "the prediction-row signature changed — its caller is an alpha model, "
        "and act one stops rather than editing one")
