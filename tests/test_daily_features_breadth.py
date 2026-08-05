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
    must be unaffected by this field's addition."""
    features = DailyFeatureBuilder().build(_base_event())
    assert features.breadth_advance_pct == 0.5


def test_breadth_advance_pct_reads_precomputed_value_when_supplied():
    features = DailyFeatureBuilder().build(
        _base_event(breadth_advance_pct_d=0.72)
    )
    assert features.breadth_advance_pct == 0.72
