"""F11 / CL-1195 (session A1, 2026-12-10): the Phase-2 feature builders must not turn a missing or malformed
input into a valid-looking value. R-TB-2: "fails clearly rather than receiving a manufactured number".

RED plants (each fails on 61c9b852):
  test_nan_adx_is_refused_not_read_as_zero_trend_strength
  test_absent_breadth_is_marked_absent_not_neutral
  test_string_false_is_not_read_as_true
  test_absent_zscore_and_volume_are_marked_absent_not_zero
GREEN twins (same path, healthy input):
  test_a_well_formed_daily_event_builds_as_before
  test_a_well_formed_h4_event_builds_as_before
"""
from __future__ import annotations

import math

import pytest

from adaptive_apex.contracts.resolution import AbsentField, FieldAbsent
from adaptive_apex.features.daily import DailyFeatureBuilder, DailyFeatureInvalid
from adaptive_apex.features.h4 import H4FeatureBuilder, H4FeatureInvalid


def _daily(**over):
    e = {"close_d": 100.0, "ema_50_d": 98.0, "ema_200_d": 90.0, "adx_14_d": 25.0, "atr_20_d": 2.0}
    e.update(over)
    return e


def _h4(**over):
    e = {"close_4h": 101.0, "highest_high_20_4h": 100.0, "atr_20_4h": 1.5, "true_range_4h": 2.5,
         "volume_4h": 300.0, "volume_sma_20_4h": 150.0, "zscore_4h": -1.2}
    e.update(over)
    return e


def test_nan_adx_is_refused_not_read_as_zero_trend_strength():
    with pytest.raises(DailyFeatureInvalid, match="adx_14_d"):
        DailyFeatureBuilder().build(_daily(adx_14_d=float("nan")))
    for bad in ({"close_d": float("inf")}, {"atr_20_d": "n/a"}, {"close_d": 0.0}):
        with pytest.raises(DailyFeatureInvalid):
            DailyFeatureBuilder().build(_daily(**bad))
    e = _daily()
    del e["ema_200_d"]
    with pytest.raises(DailyFeatureInvalid, match="ema_200_d"):
        DailyFeatureBuilder().build(e)


def test_absent_breadth_is_marked_absent_not_neutral():
    f = DailyFeatureBuilder().build(_daily())
    assert isinstance(f.breadth_advance_pct, AbsentField) and not f.breadth_advance_pct
    with pytest.raises(FieldAbsent, match="breadth_advance_pct_d"):
        float(f.breadth_advance_pct)
    for bad in (float("nan"), 1.5, -0.1):
        with pytest.raises(DailyFeatureInvalid):
            DailyFeatureBuilder().build(_daily(breadth_advance_pct_d=bad))


def test_string_false_is_not_read_as_true():
    f = H4FeatureBuilder().build(_h4(prev_high_available_4h="false"))
    assert f.prev_high_available is False and f.breakout_up is False
    assert H4FeatureBuilder().build(_h4(prev_high_available_4h="true")).prev_high_available is True
    with pytest.raises(H4FeatureInvalid, match="prev_high_available_4h"):
        H4FeatureBuilder().build(_h4(prev_high_available_4h="maybe"))


def test_absent_zscore_and_volume_are_marked_absent_not_zero():
    e = _h4()
    for k in ("zscore_4h", "volume_4h", "volume_sma_20_4h"):
        del e[k]
    f = H4FeatureBuilder().build(e)
    for name in ("zscore", "volume", "volume_sma_20", "volume_confirmed"):
        assert isinstance(getattr(f, name), AbsentField), name
    with pytest.raises(FieldAbsent, match="zscore_4h"):
        f.zscore <= -2.0
    with pytest.raises(H4FeatureInvalid, match="zscore_4h"):
        H4FeatureBuilder().build(_h4(zscore_4h=float("nan")))
    with pytest.raises(H4FeatureInvalid, match="close_4h"):
        H4FeatureBuilder().build(_h4(close_4h=None))


def test_a_well_formed_daily_event_builds_as_before():
    f = DailyFeatureBuilder().build(_daily(breadth_advance_pct_d=0.72))
    assert f.trend_strength == 0.5 and f.trend_up is True
    assert f.atr_pct == pytest.approx(2.0) and f.breadth_advance_pct == 0.72


def test_a_well_formed_h4_event_builds_as_before():
    f = H4FeatureBuilder().build(_h4(prev_high_available_4h=True))
    assert f.breakout_up is True and f.range_expansion is True and f.volume_confirmed is True
    assert f.zscore == -1.2 and math.isfinite(f.breakout_distance_bps)
