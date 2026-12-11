"""F286 / CL-1229, 1230, 1231, 1278, 1282, 1283, 1291, 1292, 1357, 1376.

A gate whose refusals are `<` / `>` comparisons admits NaN, because every
comparison with NaN is False (IEEE 754-2019 §5.11: NaN is UNORDERED with
everything). Each PLANT below is a measured case from its register row and was
RED on the base commit; each TWIN is the same path with a finite input and
keeps the verdict it had before the fix.

Research and the route: `research/R-F286-nonfinite-gate-inputs.md`.
"""
from __future__ import annotations

import math
import types

import pytest

NAN = float("nan")
INF = float("inf")


# ─────────────────────────────── CL-1229 the economics gate

def _alpha(gross=700.0, conf=0.8):
    from adaptive_apex.alpha.types import AlphaForecast
    return AlphaForecast(direction="long", gross_edge_bps=gross, confidence=conf,
                         horizon_days=15, stop_bps=113.0, target_bps=150.0,
                         regime_alignment=0.5, model_name="t")


def _cost(rt=160.0):
    from adaptive_apex.execution.cost_model import CostEstimate
    return CostEstimate(entry_cost_bps=rt / 2, exit_cost_bps=rt / 2,
                        round_trip_cost_bps=rt, spread_bps=0.0, fees_bps=rt / 2,
                        slippage_bps=0.0, liquidity_role="taker",
                        schedule_id="t", schedule_version="1",
                        schedule_effective_from="2026-01-01",
                        schedule_recorded_at="2026-01-01", as_of="2026-12-09",
                        source_values={})


@pytest.mark.parametrize("gross,conf,rt", [
    (NAN, 0.8, 160.0), (INF, 0.8, 160.0), (700.0, NAN, 160.0),
    (700.0, 0.8, NAN), (700.0, 0.8, INF)])
def test_plant_cl1229_economics_refuses_a_non_finite_input(gross, conf, rt):
    from adaptive_apex.runtime.economics import EconomicsEngine
    out = EconomicsEngine().evaluate(_alpha(gross, conf), _cost(rt))
    assert out.pass_trade is False
    assert out.reason == "NON_FINITE_INPUT"


@pytest.mark.parametrize("kw", ["min_net_edge_bps", "min_edge_to_cost",
                                "min_confidence", "edge_realization_haircut"])
def test_plant_cl1229_economics_constructor_refuses_a_non_finite_threshold(kw):
    from adaptive_apex.runtime.economics import EconomicsEngine
    with pytest.raises(ValueError):
        EconomicsEngine(**{kw: NAN})


def test_twin_cl1229_economics_finite_verdicts_unchanged():
    from adaptive_apex.runtime.economics import EconomicsEngine
    eng = EconomicsEngine()
    assert eng.evaluate(_alpha(700.0), _cost()).pass_trade is True
    low = eng.evaluate(_alpha(500.0), _cost())
    assert (low.pass_trade, low.reason) == (False, "REALISTIC_EDGE_TO_COST_TOO_LOW")
    assert eng.evaluate(_alpha(640.0), _cost()).pass_trade is True
    assert eng.evaluate(_alpha(639.0), _cost()).pass_trade is False


def test_plant_cl1229_producer_does_not_turn_a_nan_hit_rate_into_full_confidence(monkeypatch):
    import adaptive_apex.alpha.empirical_bucket_forecast as ebf
    monkeypatch.setattr(ebf, "build_runtime_lookup_row", lambda **k: {})
    pred = types.SimpleNamespace(tradable=True, hit_target_rate=NAN,
                                 edge_to_cost=1.5, expected_return_bps=700.0)
    model = ebf.EmpiricalBucketForecastModel(
        bucket_model=types.SimpleNamespace(predict_row=lambda row: pred))
    fc = model.forecast(features=None)
    assert not fc.confidence == 1.0
    from adaptive_apex.runtime.economics import EconomicsEngine
    assert EconomicsEngine().evaluate(fc, _cost()).pass_trade is False


def test_twin_cl1229_producer_clamps_a_finite_hit_rate_as_before(monkeypatch):
    import adaptive_apex.alpha.empirical_bucket_forecast as ebf
    monkeypatch.setattr(ebf, "build_runtime_lookup_row", lambda **k: {})
    for rate, want in ((0.7, 0.7), (1.4, 1.0), (-0.2, 0.0)):
        pred = types.SimpleNamespace(tradable=True, hit_target_rate=rate,
                                     edge_to_cost=1.5, expected_return_bps=700.0)
        model = ebf.EmpiricalBucketForecastModel(
            bucket_model=types.SimpleNamespace(predict_row=lambda row, p=pred: p))
        assert model.forecast(features=None).confidence == want


# ─────────────────────────────── CL-1230 / CL-1282 the data-integrity gate

DAY = 86_400


def _warm_gate(n=25):
    from adaptive_apex.runtime.data_integrity import DataIntegrityGate
    gate = DataIntegrityGate(required_fields=("close_d",), outlier_sigma=6.0)
    t0 = 1_700_000_000
    for i in range(n):
        v = gate.evaluate({"symbol": "X", "ts": t0 + i * DAY,
                           "close_d": 100.0 + (i % 3)})
        assert v.ok, v
    return gate, t0 + n * DAY


@pytest.mark.parametrize("bad", [NAN, INF, -INF])
def test_plant_cl1230_non_finite_close_is_refused_and_not_learned(bad):
    gate, ts = _warm_gate()
    v = gate.evaluate({"symbol": "X", "ts": ts, "close_d": bad})
    assert v.ok is False and v.event_kind == "FIELD_MALFORMED"
    nxt = gate.evaluate({"symbol": "X", "ts": ts + DAY, "close_d": 101.0})
    assert nxt.ok is True, nxt


def test_plant_cl1230_nan_close_in_warm_up_is_refused_too():
    from adaptive_apex.runtime.data_integrity import DataIntegrityGate
    gate = DataIntegrityGate(required_fields=("close_d",))
    v = gate.evaluate({"symbol": "X", "ts": 1_700_000_000, "close_d": NAN})
    assert v.ok is False and v.event_kind == "FIELD_MALFORMED"


def test_twin_cl1230_finite_outlier_still_refused_and_normal_bar_passes():
    gate, ts = _warm_gate()
    out = gate.evaluate({"symbol": "X", "ts": ts, "close_d": 1000.0})
    assert (out.ok, out.event_kind) == (False, "PLAUSIBILITY_FAILED")
    assert gate.evaluate({"symbol": "X", "ts": ts + DAY, "close_d": 101.0}).ok


@pytest.mark.parametrize("bad", [NAN, INF])
def test_plant_cl1282_non_finite_timestamp_is_refused_and_does_not_poison(bad):
    gate, ts = _warm_gate(8)
    v = gate.evaluate({"symbol": "X", "ts": bad, "close_d": 101.0})
    assert v.ok is False and v.event_kind == "FIELD_MALFORMED"
    assert gate.evaluate({"symbol": "X", "ts": ts, "close_d": 101.0}).ok


@pytest.mark.parametrize("future", [1_700_000_000 + 400 * DAY, "2027-12-31T00:00:00Z"])
def test_plant_cl1282_future_timestamp_is_refused_against_the_threaded_clock(future):
    gate, ts = _warm_gate(8)
    v = gate.evaluate({"symbol": "X", "ts": future, "close_d": 101.0}, now=ts)
    assert v.ok is False and v.event_kind == "FUTURE_TIMESTAMP"
    nxt = gate.evaluate({"symbol": "X", "ts": ts, "close_d": 101.0}, now=ts)
    assert nxt.ok is True, nxt


def test_twin_cl1282_present_timestamp_with_clock_and_frozen_feed_unchanged():
    gate, ts = _warm_gate(8)
    assert gate.evaluate({"symbol": "X", "ts": ts, "close_d": 101.0}, now=ts).ok
    frozen = gate.evaluate({"symbol": "X", "ts": ts, "close_d": 101.0}, now=ts)
    assert (frozen.ok, frozen.event_kind) == (False, "STALENESS_DETECTED")


# ─────────────────────────────── CL-1231 / CL-1376 the sizing stage

def _inc(minimum=1.0, lot=1.0):
    from adaptive_apex.runtime.sizing import VenueIncrements
    return VenueIncrements(instrument="X", venue="v", lot_size=lot,
                           venue_minimum=minimum)


@pytest.mark.parametrize("kw", [dict(minimum=NAN), dict(lot=NAN), dict(lot=INF)])
def test_plant_cl1231_non_finite_venue_rule_is_refused(kw):
    with pytest.raises(ValueError):
        _inc(**kw)


def test_plant_cl1231_non_finite_fx_rate_is_refused():
    from adaptive_apex.runtime.sizing import FxRate
    for bad in (NAN, INF):
        with pytest.raises(ValueError):
            FxRate(pair="GBPUSD", rate=bad, as_of="2026-12-09")


@pytest.mark.parametrize("as_of,reason", [
    ("garbage", "FX_RATE_UNDATED"), ("2026-12-10", "FX_RATE_FROM_THE_FUTURE"),
    ("2027-01-01", "FX_RATE_FROM_THE_FUTURE")])
def test_plant_cl1231_unreadable_or_future_fx_as_of_is_refused(as_of, reason):
    from adaptive_apex.runtime.sizing import FxRate, SizingStage
    v = SizingStage().size(computed_qty=5.0, increments=_inc(),
                           decision_date="2026-12-09",
                           fx=FxRate(pair="GBPUSD", rate=1.27, as_of=as_of))
    assert v.refused is True and v.reason == reason


def test_plant_cl1231_non_finite_computed_quantity_is_refused():
    from adaptive_apex.runtime.sizing import SizingStage
    for bad in (NAN, INF):
        v = SizingStage().size(computed_qty=bad, increments=_inc(),
                               decision_date="2026-12-09")
        assert v.refused is True and v.reason == "NON_FINITE_QUANTITY"


def test_plant_cl1231_missing_fx_pair_is_not_defaulted_to_gbpusd():
    from adaptive_apex.runtime.sizing import fx_from_event
    with pytest.raises(ValueError):
        fx_from_event({"fx_rate": 1.1, "fx_rate_asof": "2026-12-09"})


def test_plant_cl1376_declared_lot_without_minimum_is_not_minimum_zero():
    from adaptive_apex.runtime.sizing import increments_from_event
    with pytest.raises(ValueError):
        increments_from_event({"lot_size": 1}, instrument="X", venue="v")


def test_twin_cl1231_cl1376_finite_sizing_unchanged():
    from adaptive_apex.runtime.sizing import (
        FxRate, SizingStage, fx_from_event, increments_from_event)
    st = SizingStage()
    ok = st.size(computed_qty=5.4, increments=_inc(), decision_date="2026-12-09",
                 fx=FxRate(pair="GBPUSD", rate=1.27, as_of="2026-12-09"))
    assert (ok.refused, ok.rounded_qty, ok.fx_rate) == (False, 5.0, 1.27)
    below = st.size(computed_qty=0.5, increments=_inc(minimum=0.0, lot=0.25),
                    decision_date="2026-12-09")
    assert below.refused is False
    stale = st.size(computed_qty=5.0, increments=_inc(), decision_date="2026-12-09",
                    fx=FxRate(pair="GBPUSD", rate=1.27, as_of="2026-12-01"))
    assert stale.reason == "FX_RATE_STALE"
    assert increments_from_event({}, instrument="X", venue="v") is None
    inc = increments_from_event({"lot_size": 1, "venue_minimum": 0.0},
                                instrument="X", venue="v")
    assert inc.venue_minimum == 0.0
    assert fx_from_event({"fx_rate": 1.1, "fx_rate_asof": "2026-12-09",
                          "fx_pair": "GBPEUR"}).pair == "GBPEUR"


# ─────────────────────────────── CL-1278 / CL-1291 the T2 live gate

@pytest.mark.parametrize("kw", [
    dict(venue_minimum=5.0, modelled_impact_bps=NAN, cost_dial_bps=160.0),
    dict(venue_minimum=5.0, modelled_impact_bps=50.0, cost_dial_bps=NAN),
    dict(venue_minimum=NAN, modelled_impact_bps=1.0, cost_dial_bps=160.0),
    dict(venue_minimum=INF, modelled_impact_bps=1.0, cost_dial_bps=160.0)])
def test_plant_cl1278_pilot_size_refuses_non_finite(kw):
    from adaptive_apex.testing.t2_live_gate import LiveGateMisuse, pilot_size
    with pytest.raises(LiveGateMisuse):
        pilot_size(impact_provenance="m", **kw)


def test_twin_cl1278_pilot_size_finite_unchanged():
    from adaptive_apex.testing.t2_live_gate import LiveGateMisuse, pilot_size
    assert pilot_size(venue_minimum=5.0, modelled_impact_bps=10.0,
                      impact_provenance="m", cost_dial_bps=160.0) == 5.0
    with pytest.raises(LiveGateMisuse):
        pilot_size(venue_minimum=5.0, modelled_impact_bps=20.0,
                   impact_provenance="m", cost_dial_bps=160.0)


@pytest.mark.parametrize("qty,price,cash", [
    (1.0, 100.0, NAN), (NAN, 100.0, 50.0), (1.0, -100.0, 0.0),
    (1.0, NAN, 500.0), (INF, 100.0, 50.0)])
def test_plant_cl1291_net_book_check_refuses_non_finite_or_negative_price(qty, price, cash):
    from adaptive_apex.testing.t2_live_gate import LiveGateMisuse, net_book_check
    with pytest.raises(LiveGateMisuse):
        net_book_check(instrument="X", live_positions={}, order_qty=qty,
                       price=price, cash_available=cash)


def test_plant_cl1291_net_book_check_refuses_a_non_finite_book_position():
    from adaptive_apex.testing.t2_live_gate import LiveGateMisuse, net_book_check
    with pytest.raises(LiveGateMisuse):
        net_book_check(instrument="X", live_positions={"X": {"s1": NAN}},
                       order_qty=1.0, price=100.0, cash_available=500.0)


def test_twin_cl1291_net_book_check_finite_unchanged():
    from adaptive_apex.testing.t2_live_gate import LiveGateMisuse, net_book_check
    assert net_book_check(instrument="X", live_positions={"X": {"s1": 2.0}},
                          order_qty=1.0, price=100.0, cash_available=500.0) == 3.0
    assert net_book_check(instrument="X", live_positions={"X": 2.0},
                          order_qty=-2.0, price=100.0, cash_available=0.0) == 0.0
    with pytest.raises(LiveGateMisuse):
        net_book_check(instrument="X", live_positions={}, order_qty=1.0,
                       price=100.0, cash_available=50.0)
    with pytest.raises(LiveGateMisuse):
        net_book_check(instrument="X", live_positions={}, order_qty=-1.0,
                       price=100.0, cash_available=50.0)


# ─────────────────────────────── CL-1283 / CL-1292 the two correlations

def test_plant_cl1283_pearson_refuses_unequal_lengths_and_nan():
    from adaptive_apex.stats.alignment import pearson
    with pytest.raises(ValueError):
        pearson([1, 2, 3], [1, 2])
    assert pearson([1, 2, NAN], [1, 2, 3]) is None
    assert pearson([1, 2, INF], [1, 2, 3]) is None


def test_twin_cl1283_pearson_finite_unchanged():
    from adaptive_apex.stats.alignment import pearson
    assert pearson([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)
    assert pearson([1, 1, 1], [1, 2, 3]) is None


def test_plant_cl1292_series_clock_pearson_refuses_unequal_lengths_and_nan():
    from adaptive_apex.series.series_clock import _pearson
    with pytest.raises(ValueError):
        _pearson([1, 2, 3], [1, 2])
    assert _pearson([1, 2, NAN], [1, 2, 3]) is None


def _clock_fixture(nan_at=None):
    import datetime as dt
    import random
    rng = random.Random(1)
    start = dt.date(2026, 1, 4)
    days = [start + dt.timedelta(days=i) for i in range(45)]
    keys = [d.isoformat() for d in days]
    a = {k: rng.gauss(0, 1) for k in keys}
    y = {keys[i]: a[keys[i + 1]] for i in range(len(keys) - 1)}
    period_keys = keys[1:41]       # every lag in (-1, 0, 1) forms 40 pairs
    if nan_at is not None:
        y[period_keys[nan_at]] = NAN
    return period_keys, y, a


def test_plant_cl1292_one_nan_reads_unmeasured_not_a_verdict():
    from adaptive_apex.series import series_clock as sc
    keys, y, a = _clock_fixture(nan_at=5)
    out = sc.read_period("P", keys, y, a, "anchor")
    assert out.verdict == sc.UNMEASURED


def test_twin_cl1292_clean_period_still_reads_offset():
    from adaptive_apex.series import series_clock as sc
    keys, y, a = _clock_fixture()
    assert sc.read_period("P", keys, y, a, "anchor").verdict == sc.OFFSET


# ─────────────────────────────── CL-1357 the order boundary

class _Session:
    session = "CONTINUOUS"

    def fields(self):
        return {}


@pytest.mark.parametrize("bad", [NAN, INF, 0.0, -1.0])
def test_plant_cl1357_router_refuses_a_non_finite_or_non_positive_quantity(bad):
    from adaptive_apex.execution.live_order_router import LiveOrderRouter
    r = LiveOrderRouter()
    with pytest.raises(ValueError):
        r.build_entry_order("XBTGBP", "kraken", bad, {}, session=_Session())
    with pytest.raises(ValueError):
        r.build_exit_order("XBTGBP", "kraken", bad, "x", session=_Session())


def test_twin_cl1357_router_builds_a_finite_order():
    from adaptive_apex.execution.live_order_router import LiveOrderRouter
    req = LiveOrderRouter().build_entry_order("XBTGBP", "kraken", 0.0004, {},
                                              session=_Session())
    assert req["quantity"] == 0.0004


def _kraken():
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    ad = LiveKrakenAdapter.__new__(LiveKrakenAdapter)
    sent = []
    ad._private_request = lambda *a, **k: sent.append((a, k)) or {"result": {}}
    return ad, sent


@pytest.mark.parametrize("bad", [NAN, INF])
def test_plant_cl1357_kraken_adapter_sends_no_non_finite_volume(bad):
    ad, sent = _kraken()
    with pytest.raises(ValueError):
        ad.submit_order({"kraken_pair": "XXBTZGBP", "symbol": "XBTGBP",
                         "side": "buy", "order_type": "MKT", "quantity": bad,
                         "validate": True})
    assert sent == []


def test_plant_cl1357_ibkr_adapter_refuses_a_non_finite_quantity():
    from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter
    ad = LiveIBKRAdapter.__new__(LiveIBKRAdapter)
    for bad in (NAN, INF, 0.0, "nan"):
        with pytest.raises(ValueError, match="quantity"):
            ad.submit_order({"symbol": "ISUS", "side": "BUY", "quantity": bad})


def test_twin_cl1357_kraken_adapter_still_refuses_zero_and_the_cap():
    ad, sent = _kraken()
    for q in (0.0, 0.01):
        with pytest.raises(ValueError):
            ad.submit_order({"kraken_pair": "XXBTZGBP", "symbol": "XBTGBP",
                             "side": "buy", "order_type": "MKT", "quantity": q,
                             "validate": True})
    assert sent == []
