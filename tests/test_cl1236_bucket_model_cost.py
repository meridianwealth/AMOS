"""CL-1236 (F291-BUCKET-COST-IGNORED): `BucketModel` must compute its bucket
statistics at the round-trip cost it was BUILT with, record that cost on the
statistics, and refuse statistics computed at any other cost.

The fixture is the register row's own (dossier E01): five rows of 130 bps
gross, a model built at 160 bps. At HEAD f1192fc9 the model reports net
+50 bps and edge_to_cost 1.625, so `tradable=True` -- a gross winner admitted
as a net winner. At 160 the truth is net -30 bps and 0.8125, `tradable=False`.

Note: research/R-CL1236-bucket-model-cost.md.
"""
from __future__ import annotations

import math

import pytest

from adaptive_apex.research.bucket_model import (
    BucketModel,
    BucketStatsCostMismatch,
)
from adaptive_apex.research.calibration_dataset import (
    CalibrationDataset,
    CalibrationRow,
    compute_all_bucket_stats,
    compute_bucket_statistics,
)


def _row(gross_bps: float, t: float = 0.0) -> CalibrationRow:
    return CalibrationRow(
        trend_strength=0.8,
        adx_14=35.0,
        atr_pct=0.02,
        breakout_up=True,
        range_expansion=True,
        volume_confirmed=True,
        stop_bps=113.2,
        target_bps=150.0,
        forward_return_bps=float(gross_bps),
        max_favorable_bps=150.0,
        max_adverse_bps=-50.0,
        hit_target=False,
        hit_stop=False,
        holding_period_bars=15,
        exit_reason="horizon",
        information_anchor=1_700_000_000.0 + t,
        entry_at=1_700_000_060.0 + t,
        resolved_at=1_700_100_000.0 + t,
    )


def _dataset(returns) -> CalibrationDataset:
    ds = CalibrationDataset()
    ds.extend([_row(r, t=i * 86_400.0) for i, r in enumerate(returns)])
    return ds


E01 = [130.0] * 5


def test_plant_model_built_at_160_judges_e01_at_160():
    """RED on HEAD: the model fitted at 160 bps reported net +50 / 1.625 /
    tradable, the 80 bps default's answer."""
    model = BucketModel(round_trip_cost_bps=160.0, min_edge_to_cost=1.5)
    model.fit(_dataset(E01))
    pred = model.predict_row(_row(0.0))
    assert pred is not None
    assert pred.expected_net_return_bps == pytest.approx(-30.0)
    assert pred.edge_to_cost == pytest.approx(130.0 / 160.0)
    assert pred.tradable is False


def test_twin_model_at_default_80_still_admits_e01():
    """GREEN twin, same path: at 80 bps (HEAD's default, now passed) the same
    fixture is net +50 and tradable, before and after the fix."""
    model = BucketModel(round_trip_cost_bps=80.0, min_edge_to_cost=1.5)
    model.fit(_dataset(E01))
    pred = model.predict_row(_row(0.0))
    assert pred is not None
    assert pred.expected_net_return_bps == pytest.approx(50.0)
    assert pred.edge_to_cost == pytest.approx(130.0 / 80.0)
    assert pred.tradable is True


def test_statistics_record_the_cost_they_were_computed_at():
    stats = compute_all_bucket_stats(_dataset(E01), round_trip_cost_bps=160.0)
    (only,) = stats.values()
    assert only["round_trip_cost_bps"] == 160.0


def test_model_refuses_statistics_computed_at_another_cost():
    """`bucket_stats` is a public attribute and `run_calibration` produces the
    same dicts at its own configured cost: statistics carried across at a
    different cost are refused at the read, never silently re-labelled."""
    model = BucketModel(round_trip_cost_bps=160.0, min_edge_to_cost=1.5)
    model.bucket_stats = compute_all_bucket_stats(_dataset(E01), round_trip_cost_bps=80.0)
    with pytest.raises(BucketStatsCostMismatch):
        model.predict_row(_row(0.0))


def test_model_refuses_statistics_with_no_recorded_cost():
    model = BucketModel(round_trip_cost_bps=80.0, min_edge_to_cost=1.5)
    stats = compute_all_bucket_stats(_dataset(E01), round_trip_cost_bps=80.0)
    for s in stats.values():
        del s["round_trip_cost_bps"]
    model.bucket_stats = stats
    with pytest.raises(BucketStatsCostMismatch):
        model.predict_row(_row(0.0))


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0])
def test_model_refuses_a_cost_that_is_not_a_cost(bad):
    with pytest.raises(ValueError):
        BucketModel(round_trip_cost_bps=bad, min_edge_to_cost=1.5)


def test_model_and_statistics_carry_no_default_cost_or_edge_bar():
    """The 80 bps and 1.5 defaults were a second, undated owner of figures
    the registry (160 round trip) and config (2.0) own; none remains."""
    with pytest.raises(TypeError):
        BucketModel()
    with pytest.raises(TypeError):
        BucketModel(round_trip_cost_bps=160.0)
    with pytest.raises(TypeError):
        compute_all_bucket_stats(_dataset(E01))
    with pytest.raises(TypeError):
        compute_bucket_statistics([_row(130.0)])


def test_net_t_stat_tests_the_net_mean_with_the_same_sem():
    """The recorded `t_stat` tests the GROSS mean against zero (unchanged,
    run_calibration prints it); `t_stat_net` tests the net mean."""
    returns = [100.0, 140.0, 180.0, 120.0, 160.0]
    s = compute_bucket_statistics([_row(r) for r in returns], round_trip_cost_bps=160.0)
    n = len(returns)
    mean = sum(returns) / n
    sem = math.sqrt(sum((r - mean) ** 2 for r in returns) / (n - 1)) / math.sqrt(n)
    assert s["t_stat"] == pytest.approx(mean / sem)
    assert s["t_stat_net"] == pytest.approx((mean - 160.0) / sem)
    assert s["t_stat_net"] < 0.0 < s["t_stat"]
