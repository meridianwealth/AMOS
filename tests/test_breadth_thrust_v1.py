"""Regression tests for S023's BreadthThrustModel (Zweig Breadth Thrust),
locked 2026-07-31 (Hussain, Decision 1): 10-day EMA of A/(A+D) crossing
from below 0.40 to above 0.615 within a 10-trading-day window."""

from dataclasses import dataclass

from adaptive_apex.alpha.breadth_thrust_v1 import BreadthThrustModel


@dataclass(frozen=True)
class _FakeDaily:
    breadth_advance_pct: float


@dataclass(frozen=True)
class _FakeFeatures:
    daily: _FakeDaily


def _features(ratio: float) -> _FakeFeatures:
    return _FakeFeatures(daily=_FakeDaily(breadth_advance_pct=ratio))


def test_no_trigger_when_ratio_never_crosses_high_threshold():
    model = BreadthThrustModel()
    for ratio in [0.5, 0.3, 0.2, 0.35, 0.5, 0.6, 0.61]:
        forecast = model.forecast(_features(ratio))
    assert forecast.direction == "flat"
    assert forecast.gross_edge_bps == 0.0
    assert forecast.confidence == 0.0


def test_triggers_when_ratio_dips_below_040_then_crosses_above_0615_within_window():
    model = BreadthThrustModel()
    sequence = [0.5, 0.45, 0.35, 0.38, 0.45, 0.5, 0.55, 0.62]
    forecast = None
    for ratio in sequence:
        forecast = model.forecast(_features(ratio))
    assert forecast.direction == "long"
    assert forecast.gross_edge_bps > 0.0
    assert forecast.confidence >= 0.55  # must clear EconomicsEngine's min_confidence


def test_does_not_trigger_if_dip_below_040_falls_outside_the_10_day_window():
    model = BreadthThrustModel()
    # Dip at t=0, then 11 more days of drift back up -- by the time the
    # ratio crosses 0.615, the sub-0.40 day is 11 bars in the past (window
    # only holds the trailing 10 prior values once WINDOW+1 bars have
    # accumulated), so it should NOT count as "within a 10-trading-day
    # window".
    model.forecast(_features(0.35))  # the dip
    for _ in range(10):
        model.forecast(_features(0.5))  # pushes the dip out of the window
    forecast = model.forecast(_features(0.62))
    assert forecast.direction == "flat"


def test_does_not_trigger_on_todays_value_alone_without_a_prior_dip():
    model = BreadthThrustModel()
    for ratio in [0.5, 0.5, 0.5, 0.5, 0.5, 0.62]:
        forecast = model.forecast(_features(ratio))
    assert forecast.direction == "flat"


def test_stronger_thrust_saturation_increases_edge_and_confidence():
    model_a = BreadthThrustModel()
    model_b = BreadthThrustModel()
    sequence = [0.5, 0.35, 0.45, 0.5]
    for ratio in sequence:
        model_a.forecast(_features(ratio))
        model_b.forecast(_features(ratio))

    barely = model_a.forecast(_features(0.62))   # just above 0.615
    strong = model_b.forecast(_features(0.95))    # well above 0.615

    assert strong.gross_edge_bps > barely.gross_edge_bps
    assert strong.confidence > barely.confidence


def test_flat_forecast_carries_pipeline_required_fields():
    model = BreadthThrustModel()
    forecast = model.forecast(_features(0.5))
    assert forecast.model_name == "breadth_thrust_v1"
    assert forecast.horizon_days == 90
    assert forecast.stop_bps == 0.0
    assert forecast.target_bps == 0.0
