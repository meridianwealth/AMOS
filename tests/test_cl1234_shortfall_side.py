"""F289 / CL-1234: the Perold implementation-shortfall arithmetic carries the ORDER'S SIDE.

The gap (research/R-CL1234-shortfall-side.md, Gap): `research/implementation_shortfall` computed
delay, implicit and opportunity as `(price - decision_price)` for every order, so a SELL's adverse
fill read as a gain; the paper twin's trade rows recorded the raw `delay` move with no side, so the
part could not be summed across sides, and 78 of 89 rows on the live store carry no side at all.

PLANTS (red on HEAD 6a5f45b03 / ed5861593): the register row's own OMS16 sell fixture reads +180 bps;
a sell's Perold total equals the paper-minus-real P&L oracle; an order with no side is refused, not
read as a buy; a simulated fill's side reaches the measure; a paper trade row records its side; the
one signed reader turns a sell's raw move into its cost and recovers a legacy row's side from the
twin's own construction. TWINS (green before and after where the API allows): the buy arithmetic
is unchanged, and a row that can say nothing about its side says so rather than guessing.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from adaptive_apex.research import implementation_shortfall as isf
from adaptive_apex.testing import averaged_position as ap
from adaptive_apex.testing import t1_paper as tp
from adaptive_apex.testing import telemetry_store as ts

SERIES = [(f"2026-01-{i:02d}", 100.0 + i) for i in range(1, 29)]


def _rows(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def _oracle_bps(side, d, arr, fill, final, q_int, q_fill):
    """Perold 1988's definition, independent of the class: paper portfolio (all of Q at the
    decision price, marked at `final`) minus the real one (q_fill at `fill`, marked at `final`),
    in bps of the paper notional, adverse positive. Fees zero."""
    s = 1.0 if side == "buy" else -1.0
    paper = s * q_int * (final - d)
    real = s * q_fill * (final - fill)
    return (paper - real) / (q_int * d) * 1e4


# --------------------------------------------------------------------------- plants


def test_plant_the_registers_oms16_sell_fixture_reads_plus_180():
    """CL-1234's worked case: sell Q100, decision 100, 60 filled at 99, horizon 97. Selling below
    the decision and missing a falling market are both COSTS: +60 implicit, +120 opportunity."""
    s = isf.measure(side="sell", decision_price=100.0, arrival_price=100.0,
                    average_fill_price=99.0, intended_quantity=100.0, filled_quantity=60.0,
                    final_price=97.0, explicit_cost_bps=0.0, modelled_cost_bps=0.0)
    assert s.implicit_bps == pytest.approx(60.0)
    assert s.opportunity_bps == pytest.approx(120.0)
    assert s.total_bps == pytest.approx(180.0)


def test_plant_both_sides_match_the_paper_minus_real_oracle():
    rng = random.Random(1234)
    for _ in range(500):
        side = rng.choice(("buy", "sell"))
        d = rng.uniform(10, 200)
        arr = d * (1 + rng.gauss(0, 0.01))
        fill = arr * (1 + rng.gauss(0, 0.005))
        final = d * (1 + rng.gauss(0, 0.03))
        q = rng.uniform(1, 1000)
        qf = q * rng.choice((0.0, rng.random(), 1.0))
        s = isf.measure(side=side, decision_price=d, arrival_price=arr,
                        average_fill_price=fill if qf > 0 else None, intended_quantity=q,
                        filled_quantity=qf, final_price=final, explicit_cost_bps=0.0,
                        modelled_cost_bps=0.0)
        assert s.total_bps == pytest.approx(
            _oracle_bps(side, d, arr, fill, final, q, qf), abs=1e-6), (side, d, fill, final, q, qf)


def test_plant_an_order_with_no_side_is_refused_not_read_as_a_buy():
    base = dict(decision_price=100.0, arrival_price=100.0, average_fill_price=99.0,
                intended_quantity=100.0, filled_quantity=60.0, final_price=97.0,
                explicit_cost_bps=0.0, modelled_cost_bps=0.0)
    with pytest.raises(isf.ShortfallMisuse, match="side"):
        isf.measure(**base)
    with pytest.raises(isf.ShortfallMisuse, match="side"):
        isf.measure(side="short", **base)


def test_plant_a_simulated_sell_fill_is_measured_as_a_sell():
    class _Fill:
        side, quantity, price, reference_price = "sell", 100.0, 99.5, 100.0
    s, _ = isf.from_simulated_fill(_Fill(), intended_quantity=100.0, final_price=100.0,
                                   modelled_cost_bps=50.0)
    assert s.side == "sell"
    assert s.implicit_bps == pytest.approx(50.0)     # sold below the reference: a cost
    assert s.model_error_bps == pytest.approx(0.0)


def test_plant_a_sell_market_adjustment_strips_the_markets_move_in_the_orders_direction():
    """A sell that missed a market falling 5% with it carries +500 bps of opportunity; stripping
    the market's own -5% move must take that out, not double it."""
    s = isf.measure(side="sell", decision_price=100.0, arrival_price=100.0,
                    average_fill_price=None, intended_quantity=100.0, filled_quantity=0.0,
                    final_price=95.0, explicit_cost_bps=0.0, modelled_cost_bps=0.0,
                    benchmark_return=-0.05)
    assert s.total_bps == pytest.approx(500.0)
    assert s.market_adjusted_total_bps == pytest.approx(0.0)


def test_plant_a_paper_trade_row_records_its_side(tmp_path, monkeypatch):
    sig = {d: (1 if i < 15 else 0) for i, (d, _) in enumerate(SERIES)}
    monkeypatch.setattr(tp, "_rule_signals", lambda f, p, s: sig)
    tp.step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl", strategy_id="S", family="planted",
                  instrument="X", params={}, series=SERIES, cost_side=0.001,
                  start_after=SERIES[9][0])
    trades = [r for r in _rows(tmp_path / "t.jsonl") if r.get("shape") == "trade"]
    assert [r.get("side") for r in trades] == ["buy", "sell"], trades


def test_plant_an_averaged_paper_trade_row_records_its_side(tmp_path, monkeypatch):
    monkeypatch.setattr(ap, "position_path",
                        lambda f, p, s: {d: (1.0 if i < 15 else 0.0) for i, (d, _) in enumerate(s)})
    tp.step_paper_averaged(tmp_path / "s.jsonl", tmp_path / "t.jsonl", strategy_id="S",
                           family="planted", instrument="X", params={}, series=SERIES,
                           cost_side=0.001, start_after=SERIES[9][0])
    trades = [r for r in _rows(tmp_path / "t.jsonl") if r.get("shape") == "trade"]
    assert [r.get("side") for r in trades] == ["buy", "sell"], trades


def test_plant_the_signed_reader_turns_a_sells_raw_move_into_its_cost():
    """A sell whose fill bar closed 2% BELOW the decision close sold late into a fall: +200 bps of
    delay cost, though the row records the raw move as -200."""
    row = {"shape": "trade", "side": "sell", "order_route": "paper-pessimistic-v1",
           "decision_price": 100.0, "fills": [{"px": 97.902, "qty": 1.0}],
           "shortfall": {"delay": -200.0, "explicit": 10.0,
                         "implicit": {"not_applicable": "paper"},
                         "opportunity": {"not_applicable": "paper"}}}
    got = ts.shortfall_cost_bps(row)
    assert got["side"] == "sell" and got["side_basis"] == "recorded"
    assert got["parts"]["delay"] == pytest.approx(200.0)
    assert got["parts"]["explicit"] == pytest.approx(10.0)
    assert got["parts"]["implicit"] is None and "paper" in got["reasons"]["implicit"]


def test_plant_the_signed_reader_recovers_a_legacy_rows_side_from_the_twins_construction():
    """78 live rows carry no side. The twin fills a buy at close*(1+c) and a sell at close*(1-c),
    and close = decision*(1+delay/1e4), so the side is exact wherever the charge c > 0, and the
    reader says it DERIVED it."""
    row = {"shape": "trade", "order_route": "paper-pessimistic-v1", "decision_price": 100.0,
           "fills": [{"px": 98.0 * (1 - 0.0005), "qty": 1.0}],
           "shortfall": {"delay": -200.0, "explicit": 5.0,
                         "implicit": {"not_applicable": "paper"},
                         "opportunity": {"not_applicable": "paper"}}}
    got = ts.shortfall_cost_bps(row)
    assert got["side"] == "sell" and got["side_basis"].startswith("derived")
    assert got["parts"]["delay"] == pytest.approx(200.0)


# --------------------------------------------------------------------------- twins


def test_twin_the_buy_arithmetic_is_unchanged():
    s = isf.measure(side="buy", decision_price=100.0, arrival_price=100.5,
                    average_fill_price=101.0, intended_quantity=1000.0, filled_quantity=800.0,
                    final_price=102.0, explicit_cost_bps=5.0, modelled_cost_bps=5.0)
    assert s.delay_bps == pytest.approx(50.0 * 0.8)
    assert s.implicit_bps == pytest.approx(50.0 * 0.8)
    assert s.explicit_bps == pytest.approx(5.0 * 0.8)
    assert s.opportunity_bps == pytest.approx(200.0 * 0.2)


def test_twin_a_row_that_cannot_say_its_side_says_so():
    """No recorded side, a route the reader does not know the construction of: no guess."""
    row = {"shape": "trade", "order_route": "venue-x", "decision_price": 100.0,
           "fills": [{"px": 99.0, "qty": 1.0}],
           "shortfall": {"delay": -100.0, "explicit": 5.0,
                         "implicit": {"not_applicable": "x"},
                         "opportunity": {"not_applicable": "x"}}}
    got = ts.shortfall_cost_bps(row)
    assert got["side"] is None and got["parts"]["delay"] is None
    assert "side" in got["reasons"]["delay"]
    assert got["parts"]["explicit"] == pytest.approx(5.0)   # a fee is a cost on either side


def test_twin_write_trade_refuses_a_side_that_is_not_buy_or_sell(tmp_path):
    with pytest.raises(ts.StoreRefused, match="side"):
        ts.write_trade(tmp_path / "t.jsonl", strategy_id="S", decided_on="2026-01-02",
                       stage="T1", decision_price=1.0, order_route="r",
                       fills=[{"px": 1.0, "qty": 1.0}],
                       shortfall={"delay": 0.0, "explicit": 0.0, "implicit": 0.0,
                                  "opportunity": 0.0},
                       execution_delay_bars=1.0, regime_at_decision="u",
                       regime_realised="u", venue_fees_bps=0.0, side="long")
