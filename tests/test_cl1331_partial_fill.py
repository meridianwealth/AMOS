"""F268 / CL-1331: T2 read the first non-zero filled quantity as the order's
whole fill and never read the order again.

`_fill_block` counted any `filled_quantity > 0` whatever the status word,
`_await_fill` returned at the first such read, `_unsettled` skipped every row
that carried a fill, and `_settle_held` booked a still-OPEN partial as FILLED.
The rest of a fill that arrives in pieces was never recorded.

The world is the estate's own two-trade Kraken order of 2026-11-20
(`data/forward/fills_unattributed.jsonl`: TO5R5G 0.00013389 BTC fee 0.02423
GBP, then TCEZRQ 0.00002081 fee 0.00377, one BTC-GBP order of 0.0001547 @
45237.0), answered as QueryOrders answers it: 'open' with vol_exec 0.00013389,
then 'closed' with 0.0001547 (Kraken `vol_exec` is cumulative).

Eight plants fail on 830becc2c and four twins pass there (the whole fill on the
first read, the submit result that says filled, the whole or legacy fill row,
the order still held unfilled); record `research/data/R-CL1331/plants_on_head.txt`.
Note: `research/R-CL1331-partial-fill.md`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from adaptive_apex.execution import order_session as osn
from adaptive_apex.runtime import order_event_log as oel
from adaptive_apex.runtime import pilot_book as pb
from adaptive_apex.testing import exchange_rate_wire as erw

REPO = Path(__file__).resolve().parents[1]

WHOLE_Q, PART_Q = 0.0001547, 0.00013389
WHOLE_FEE, PART_FEE = 0.02800, 0.02423
PX = 45237.0
OPEN_PART = {"status": "OPEN", "raw_status": "open", "requested_quantity": WHOLE_Q,
             "filled_quantity": PART_Q, "remaining_quantity": WHOLE_Q - PART_Q,
             "avg_fill_price": PX, "fee": PART_FEE}
CLOSED_WHOLE = {"status": "FILLED", "raw_status": "closed", "requested_quantity": WHOLE_Q,
                "filled_quantity": WHOLE_Q, "remaining_quantity": 0.0,
                "avg_fill_price": PX, "fee": WHOLE_FEE, "close_time": 1763655750.0}
CANCELLED_PART = {"status": "CANCELLED", "raw_status": "canceled", "requested_quantity": WHOLE_Q,
                  "filled_quantity": PART_Q, "remaining_quantity": WHOLE_Q - PART_Q,
                  "avg_fill_price": PX, "fee": PART_FEE, "close_time": 1763655760.0}


@pytest.fixture()
def t2(tmp_path, monkeypatch):
    sys.path.insert(0, str(REPO / "scripts"))
    import t2_live_run
    monkeypatch.setattr(t2_live_run, "LIVE_ORDERS", tmp_path / "live_orders.jsonl")
    return t2_live_run


class _Venue:
    """Answers each status read with the next scripted answer; the last repeats."""

    def __init__(self, *answers):
        self.answers, self.reads = list(answers), 0

    def get_order_status(self, oid):
        self.reads += 1
        a = self.answers[0] if len(self.answers) == 1 else self.answers.pop(0)
        return dict(a)


def _clock():
    t = [0.0]
    return (lambda: t[0]), (lambda s: t.__setitem__(0, t[0] + s))


def _order_row(fill, why="from the venue's order status", oid="K1"):
    return {"as_of": "2026-11-20", "strategy_id": "S1", "side": "buy",
            "order": {"venue": "kraken", "session": osn.IN_SESSION,
                      "client_order_id": "c-K1"},
            "result": {"order_id": oid}, "reference_px": PX, "reference_basis": "mid",
            "fill": fill, "fill_why": why}


def _rows(t2):
    p = t2.LIVE_ORDERS
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


# ------------------------------------------------------------ the fill wait

def test_the_wait_reads_on_past_a_partial_to_the_whole_fill(t2):
    clock, sleep = _clock()
    v = _Venue(OPEN_PART, CLOSED_WHOLE)
    blk, why = t2._await_fill(v, {"order_id": "K1"}, wait_s=30.0, poll_s=2.0,
                              sleep=sleep, clock=clock)
    assert blk["filled_quantity"] == WHOLE_Q and blk["fee"] == WHOLE_FEE
    assert blk["complete"] is True and v.reads == 2


def test_a_partial_still_open_at_the_wait_end_is_kept_and_said_partial(t2):
    clock, sleep = _clock()
    blk, why = t2._await_fill(_Venue(OPEN_PART), {"order_id": "K1"}, wait_s=6.0,
                              poll_s=2.0, sleep=sleep, clock=clock)
    assert blk["filled_quantity"] == PART_Q          # what is known is recorded
    assert blk["complete"] is False
    assert "partial" in why and "OPEN" in why


def test_a_whole_fill_on_the_first_read_returns_at_once(t2):
    clock, sleep = _clock()
    v = _Venue(CLOSED_WHOLE)
    blk, why = t2._await_fill(v, {"order_id": "K1"}, sleep=sleep, clock=clock)
    assert blk["filled_quantity"] == WHOLE_Q and v.reads == 1
    assert why == "from the venue's order status"


def test_a_submit_result_that_says_filled_is_whole(t2):
    blk, why = t2._await_fill(_Venue(OPEN_PART), {"filled": True, "avg_fill_price": 50.0,
                                                  "status": "Filled"})
    assert why == "from the submit result" and blk["avg_fill_price"] == 50.0


# ------------------------------------------------------- the settlement pass

def test_a_row_carrying_a_partial_fill_is_still_unsettled(t2):
    blk = t2._fill_block(OPEN_PART)
    assert t2._unsettled([_order_row(blk)]) != []


def test_a_row_carrying_a_whole_or_legacy_fill_is_settled(t2):
    assert t2._unsettled([_order_row(t2._fill_block(CLOSED_WHOLE))]) == []
    # a row written before CL-1331 whose fill says filled with no status word
    legacy = {"filled": True, "avg_fill_price": 50.0, "filled_quantity": 1.0,
              "fee": None, "status": None}
    assert t2._unsettled([_order_row(legacy)]) == []


def test_an_open_partial_is_never_booked_filled(t2):
    rows = [_order_row(t2._fill_block(OPEN_PART))]
    t2.LIVE_ORDERS.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
    got = t2._settle_held(_Venue(OPEN_PART), rows, "2026-11-20")
    assert got["settled"] == []
    assert got["pending"] and "partial" in got["pending"][0][1]
    assert len(_rows(t2)) == 1                       # nothing appended


def test_the_rest_of_the_fill_is_recorded_when_the_order_closes(t2, tmp_path):
    row = _order_row(t2._fill_block(OPEN_PART))
    t2.LIVE_ORDERS.write_text(json.dumps(row) + "\n", encoding="utf-8")
    jp = tmp_path / "journal.jsonl"
    journal = oel.OrderEventLog(str(jp))
    got = t2._settle_held(_Venue(CLOSED_WHOLE), _rows(t2), "2026-11-20", journal=journal)
    assert got["settled"] == [("K1", "FILLED")]
    rows = _rows(t2)
    assert rows[1]["fill"]["filled_quantity"] == WHOLE_Q and rows[1]["fill"]["fee"] == WHOLE_FEE
    folded = erw.fold_settlements(rows)
    assert len(folded) == 1 and folded[0]["fill"]["filled_quantity"] == WHOLE_Q
    assert t2._unsettled(rows) == []                 # read no more
    fills = [r for r in oel.read(str(jp)).rows if r.get("kind") == "FILL"]
    assert fills and fills[-1]["quantity"] == WHOLE_Q and fills[-1]["status"] == "FILLED"


def test_an_order_the_venue_ended_part_filled_records_the_part_and_says_so(t2):
    row = _order_row(t2._fill_block(OPEN_PART))
    t2.LIVE_ORDERS.write_text(json.dumps(row) + "\n", encoding="utf-8")
    got = t2._settle_held(_Venue(CANCELLED_PART), _rows(t2), "2026-11-20")
    assert got["settled"] == [("K1", "FILLED")]
    s = _rows(t2)[1]
    assert s["fill"]["filled_quantity"] == PART_Q and s["fill"]["complete"] is True
    assert "CANCELLED" in s["fill_why"] and "part" in s["fill_why"]
    assert t2._unsettled(_rows(t2)) == []


def test_the_pilot_book_sees_the_order_end_filled_whole(t2, tmp_path):
    jp = tmp_path / "journal.jsonl"
    journal = oel.OrderEventLog(str(jp))
    journal.append("SUBMIT_INTENT", client_order_id="c-K1", strategy_id="S1", side="BUY",
                   notional_gbp=7.0, sender="t2_live_run", durable=False)
    clock, sleep = _clock()
    blk, _why = t2._await_fill(_Venue(OPEN_PART), {"order_id": "K1"}, wait_s=4.0,
                               poll_s=2.0, sleep=sleep, clock=clock)
    t2._journal_fill(journal, blk, venue_order_id="K1", client_order_id="c-K1",
                     venue="kraken", strategy_id="S1")
    row = _order_row(blk)
    t2.LIVE_ORDERS.write_text(json.dumps(row) + "\n", encoding="utf-8")
    t2._settle_held(_Venue(CLOSED_WHOLE), _rows(t2), "2026-11-20", journal=journal)
    o = pb.orders(oel.read(str(jp)).rows)["c-K1"]
    assert o["state"] == "FILLED" and o["filled"] == WHOLE_Q


def test_a_queued_order_the_venue_still_holds_unfilled_writes_nothing(t2):
    row = _order_row(None, why="no fill within 30 s (last: OPEN)")
    t2.LIVE_ORDERS.write_text(json.dumps(row) + "\n", encoding="utf-8")
    got = t2._settle_held(_Venue({"status": "OPEN", "filled_quantity": 0.0}), _rows(t2),
                          "2026-11-20")
    assert got["settled"] == [] and len(_rows(t2)) == 1


def test_a_closed_order_short_of_its_volume_is_recorded_as_part_filled(t2):
    # Kraken's QueryOrders page defines 'closed' only as "closed order", and its
    # `misc` can say "partial fill": an IOC that swept less than its volume
    row = _order_row(None, why="no fill within 30 s (last: OPEN)")
    t2.LIVE_ORDERS.write_text(json.dumps(row) + "\n", encoding="utf-8")
    closed_short = {**CLOSED_WHOLE, "filled_quantity": PART_Q, "fee": PART_FEE,
                    "remaining_quantity": WHOLE_Q - PART_Q}
    got = t2._settle_held(_Venue(closed_short), _rows(t2), "2026-11-20")
    assert got["settled"] == [("K1", "FILLED")]
    s = _rows(t2)[1]
    assert s["fill"]["filled_quantity"] == PART_Q and "part filled" in s["fill_why"]
