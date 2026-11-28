"""CL-276 — a venue fill's realised cost, in the paper sample's unit: the
definition (`exchange_rate_wire.realised_fill_cost`), the one reader of
`live_orders.jsonl` (`live_costs`, under `live_shortfalls`), the writer's
reference quote and bounded fill wait (`scripts/t2_live_run.py`), and T2's
venue fidelity reading at the pilot size. Everything planted; the live path
stays closed behind R-CL-21. research/R-CL276-venue-fill-cost.md."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from adaptive_apex.testing import exchange_rate_wire as xw
from adaptive_apex.testing import containment as ct
from adaptive_apex.testing.t2_live_gate import shortfall_vs_twin

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import t2_live_run as t2  # noqa: E402


def _row(**kw):
    r = {"as_of": "2026-10-15", "order": {"intent": {"strategy_id": "S-1"}},
         "result": {"order_id": "X"}, "side": "buy", "reference_px": 100.0,
         "reference_basis": "mid",
         "fill": {"filled": True, "avg_fill_price": 100.05, "filled_quantity": 2.0,
                  "fee": 0.16}}
    r.update(kw)
    return r


def test_the_cost_is_fee_bps_plus_signed_slippage_from_the_reference():
    buy = xw.realised_fill_cost(side="buy", fill_px=100.05, filled_qty=2.0,
                                fee=0.16, reference_px=100.0)
    assert buy["explicit_bps"] == pytest.approx(0.16 / 200.1 * 1e4)
    assert buy["implicit_bps"] == pytest.approx(5.0)
    sell = xw.realised_fill_cost(side="sell", fill_px=99.95, filled_qty=2.0,
                                 fee=0.16, reference_px=100.0)
    assert sell["implicit_bps"] == pytest.approx(5.0)       # adverse is positive both ways
    assert buy["cost_bps"] == pytest.approx(buy["explicit_bps"] + buy["implicit_bps"])


@pytest.mark.parametrize("kw", [dict(side="hold"), dict(fill_px=0), dict(filled_qty=0),
                                dict(fee=-1.0), dict(reference_px=None), dict(fee="x")])
def test_a_malformed_fill_is_refused_never_guessed(kw):
    base = dict(side="buy", fill_px=100.0, filled_qty=1.0, fee=0.1, reference_px=100.0)
    base.update(kw)
    with pytest.raises(xw.FillCostMisuse):
        xw.realised_fill_cost(**base)


def test_live_costs_reads_the_row_and_its_intent_and_counts_every_gap():
    rows = [_row(),
            _row(fill=None, fill_why="no fill within 30 s (last: open)"),
            _row(fill={"filled": True, "avg_fill_price": 100.0, "filled_quantity": 1.0}),
            _row(reference_px=None),
            _row(fill={"filled": False}),
            {"as_of": "x", "order": {}, "result": {}}]
    costs, gaps = xw.live_costs(rows)
    assert list(costs) == ["S-1"] and len(costs["S-1"]) == 1
    reasons = [w for _, w in gaps]
    assert reasons == ["no fill within 30 s (last: open)",
                       "the venue reported no fee for the fill",
                       "no reference quote was recorded at submission",
                       "the order did not fill",
                       "no strategy id on the row or its order intent"]
    by_sid, without = xw.live_shortfalls(rows)
    assert by_sid == costs and without == 5


def test_a_recorded_shortfall_still_wins_and_the_old_contract_holds():
    costs, gaps = xw.live_costs([{"strategy_id": "A", "shortfall_bps": 7.0},
                                 {"strategy_id": "B"}])
    assert costs == {"A": [7.0]} and gaps == [("B", "no fill recorded on the row")]


def test_t_r2_live_minus_twin_is_not_the_cost():
    # the twin fills 5.51 bps above the close; the venue fills 3 bps above mid
    close, c = 100.0, 5.51 / 1e4
    twin = close * (1 + c)
    live = close * (1 + 3 / 1e4)
    tr2 = shortfall_vs_twin(decision_price=close, live_fill=live, twin_fill=twin,
                            fees_bps=0.0, filled_qty=1.0, ordered_qty=1.0,
                            close_after=close, side="buy")
    cost = xw.realised_fill_cost(side="buy", fill_px=live, filled_qty=1.0, fee=0.0,
                                 reference_px=close)["cost_bps"]
    assert cost == pytest.approx(3.0)
    assert tr2["explicit"] + tr2["implicit"] == pytest.approx(3.0 - 5.51, abs=1e-6)


def test_the_reference_is_the_midpoint_and_last_only_without_a_quote():
    assert t2._reference_quote({"bid": 99.0, "ask": 101.0, "last": 100.7}) == (100.0, "mid")
    assert t2._reference_quote({"last": 100.7}) == (100.7, "last")
    assert t2._reference_quote({"bid": 101.0, "ask": 99.0, "last": 100.7}) == (100.7, "last")
    assert t2._reference_quote({}) == (None, "none")


class _FakeAdapter:
    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = 0

    def get_order_status(self, oid):
        self.calls += 1
        a = self.answers.pop(0) if self.answers else {"status": "OPEN"}
        if isinstance(a, Exception):
            raise a
        return a


def _clock():
    t = [0.0]
    return (lambda: t[0]), (lambda s: t.__setitem__(0, t[0] + s))


def test_await_fill_reads_the_submit_result_first():
    blk, why = t2._await_fill(_FakeAdapter([]), {"filled": True, "avg_fill_price": 50.0,
                                                 "status": "Filled"})
    assert blk["avg_fill_price"] == 50.0 and blk["fee"] is None
    assert why == "from the submit result"


def test_await_fill_polls_the_venue_status_until_the_fill():
    clock, sleep = _clock()
    ad = _FakeAdapter([{"status": "PENDING_LOOKUP"}, RuntimeError("blip"),
                       {"status": "FILLED", "filled_quantity": 0.0005,
                        "avg_fill_price": 60000.0, "fee": 0.12}])
    blk, why = t2._await_fill(ad, {"order_id": "T1", "status": "SUBMITTED"},
                              sleep=sleep, clock=clock)
    assert why == "from the venue's order status" and blk["fee"] == 0.12
    assert ad.calls == 3


def test_await_fill_gives_up_with_a_reason_never_a_zero():
    clock, sleep = _clock()
    blk, why = t2._await_fill(_FakeAdapter([]), {"order_id": "T1"},
                              wait_s=6.0, poll_s=2.0, sleep=sleep, clock=clock)
    assert blk is None and why.startswith("no fill within 6 s")
    blk, why = t2._await_fill(object(), {"status": "SUBMITTED"})
    assert blk is None and "no order id" in why


class _Dial:
    at_notional = {"total_round_trip_bps": 20.0, "flat_round_trip_bps": 4.0}


def test_t2_reads_live_costs_against_the_pilot_all_in_as_venue():
    blk = t2._venue_fidelity([30.0] * 40, [], _Dial())
    assert blk["sample_source"] == "venue" and blk["decides"] is False
    assert blk["all_in"]["model_bps"] == 10.0 and blk["flat_per_fill_bps"] == 2.0
    assert blk["all_in"]["state"] == ct.UNDERSTATED


def test_t2_declares_the_absence_with_the_count_of_rows_without_a_cost():
    blk = t2._venue_fidelity([], ["the venue reported no fee for the fill"] * 2, _Dial())
    assert blk["all_in"]["state"] == ct.UNMEASURED
    assert "2 live row(s) without one" in blk["all_in"]["reason"]
    assert "no fee" in blk["all_in"]["reason"]
