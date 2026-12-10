"""Regression tests for breadth_advance_pct (added 2026-07-31 for S023's
Zweig Breadth Thrust build). This field is a cross-sectional statistic
supplied on the event, not derived from the instrument's own OHLC the way
every other DailyFeatures field is -- these tests lock that contract."""

from adaptive_apex.features.daily import DailyFeatureBuilder


def _base_event(**overrides) -> dict:
    event = {
        "close_d": 100.0,
        "ema_50_d": 95.0,
        "ema_200_d": 90.0,
        "adx_14_d": 20.0,
        "atr_20_d": 2.0,
    }
    event.update(overrides)
    return event


def test_breadth_advance_pct_defaults_neutral_when_absent():
    """Existing strategies/fixtures never set breadth_advance_pct_d -- they
    must be unaffected by this field's addition.

    *Dated note, 2026-12-10 (F11 / CL-1195, session A1):* ~~assert
    features.breadth_advance_pct == 0.5~~ struck. The 0.5 was a manufactured
    number that S023 appended to its thrust history as if measured (R-TB-2).
    The intent above still holds and is what is asserted now: the build does
    not fail for an event without breadth, and the field is ABSENT, refusing
    only where it is read."""
    from adaptive_apex.contracts.resolution import AbsentField, FieldAbsent
    import pytest
    features = DailyFeatureBuilder().build(_base_event())
    assert isinstance(features.breadth_advance_pct, AbsentField)
    with pytest.raises(FieldAbsent):
        float(features.breadth_advance_pct)


def test_breadth_advance_pct_reads_precomputed_value_when_supplied():
    features = DailyFeatureBuilder().build(
        _base_event(breadth_advance_pct_d=0.72)
    )
    assert features.breadth_advance_pct == 0.72
