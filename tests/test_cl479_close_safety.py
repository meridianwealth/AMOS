"""CL-479 close safety (R-CL479-2, ledger addendum 1028), and CL-492 / CL-493.

An unpriced after-close order to an opening auction goes only within the
auction size cap, else it is refused with the figures named and journaled.
The live bot reads IBKR's INACTIVE as an order that ended unfilled. The T2
runner re-reads a queued order after its fill wait and records its fill, or
its miss with the venue's word, and the cost reader counts each order once.
The acceptance gate is `scripts/mc_cl479_close_safety.py`.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from adaptive_apex.execution import auction_capacity as ac
from adaptive_apex.execution import order_session as osn
from adaptive_apex.runtime import live_lifecycle as llc
from adaptive_apex.runtime import order_event_log as oel
from adaptive_apex.testing import exchange_rate_wire as erw

REPO = Path(__file__).resolve().parents[1]
LON, UTC = ZoneInfo("Europe/London"), dt.timezone.utc
SHUT_LONDON = dt.datetime(2026, 11, 3, 18, 0, tzinfo=LON)       # both venues shut


def _csv(tmp_path, days, close=7836.0, volume=4000.0, start=dt.date(2025, 1, 1)):
    p = tmp_path / "X_LSE_ohlcv.csv"
    rows = ["date,open,high,low,close,adjusted_close,volume"]
    d = start
    for _ in range(days):
        rows.append(f"{d.isoformat()},{close},{close},{close},{close},{close},{volume}")
        d += dt.timedelta(days=1)
    p.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return p


def _room(gbp):
    return lambda s, on: ac.AuctionRoom(s, gbp, 0.013, "planted", gbp, 252, "planted", "planted room")


# ------------------------------------------------------------- the size cap

def test_the_room_is_the_cap_of_the_assumed_share_of_the_median_day_before_the_send(tmp_path):
    p = _csv(tmp_path, 300)
    r = ac.auction_room("ISUS", dt.date(2025, 10, 1), path=p)
    # 7836 pence x 4000 shares = GBP 313,440 a day; 10% x 1.3% of it
    assert r.adv_gbp == pytest.approx(313_440.0)
    assert r.room_gbp == pytest.approx(0.10 * 0.013 * 313_440.0)
    assert r.days == ac.ADV_WINDOW                       # 273 days before, the last 252 read
    assert "assumed 1.3%" in r.share_basis


def test_a_day_on_or_after_the_send_date_never_enters_the_median(tmp_path):
    p = _csv(tmp_path, 100)
    with p.open("a", encoding="utf-8") as fh:
        fh.write("2025-04-11,1,1,1,1,1,99999999999\n")     # the send day itself, huge
    before = ac.auction_room("ISUS", dt.date(2025, 4, 11), path=p)
    assert before.adv_gbp == pytest.approx(313_440.0)


def test_an_unreadable_or_short_record_sizes_nothing(tmp_path):
    assert ac.auction_room("ISUS", dt.date(2025, 10, 1), path=tmp_path / "absent.csv").room_gbp is None
    short = ac.auction_room("ISUS", dt.date(2025, 10, 1), path=_csv(tmp_path, 30))
    assert short.room_gbp is None and "fewer than 60" in short.reason


def test_a_measured_share_replaces_the_assumption(tmp_path, monkeypatch):
    monkeypatch.setitem(ac.MEASURED_AUCTION_SHARE, "ISUS", (0.05, "measured on its own prints"))
    r = ac.auction_room("ISUS", dt.date(2025, 10, 1), path=_csv(tmp_path, 300))
    assert r.room_gbp == pytest.approx(0.10 * 0.05 * 313_440.0) and r.share_basis.startswith("measured")


def test_an_auction_order_within_the_cap_goes_with_its_figures_and_over_it_is_refused():
    s = osn.resolve("ISUS", "ibkr", SHUT_LONDON)
    ok = ac.cap_session(s, "ISUS", 25.0, _room(413.0)("ISUS", None))
    assert (ok.session, ok.tif) == (osn.NEXT_OPEN_AUCTION, "OPG") and "GBP 25.00 of GBP 413.00" in ok.reason
    no = ac.cap_session(s, "ISUS", 5000.0, _room(413.0)("ISUS", None))
    assert no.session == osn.REFUSED and "exceeds the 10% cap" in no.reason and "413.00" in no.reason
    assert "re-decided at the next in-session tick" in no.reason


def test_an_unsized_auction_order_is_refused_never_sent_on_a_guess():
    s = osn.resolve("ISUS", "ibkr", SHUT_LONDON)
    assert ac.cap_session(s, "ISUS", None, _room(413.0)("ISUS", None)).session == osn.REFUSED
    assert ac.cap_session(s, "ISUS", 25.0, _room(None)("ISUS", None)).session == osn.REFUSED


def test_a_session_that_is_not_an_auction_is_not_sized():
    def _never(s, on):
        raise AssertionError("an in-session order read the auction room")
    at = dt.datetime(2026, 11, 3, 12, 0, tzinfo=LON)
    assert ac.resolve("ISUS", "ibkr", at, 1e9, room_reader=_never).session == osn.IN_SESSION
    assert ac.resolve("BTC/USD", "kraken", None, None, room_reader=_never).session == osn.CONTINUOUS


def test_the_gbp_notional_reads_pence_for_london_and_dollars_for_us():
    assert ac.notional_gbp("ISUS", 2, 7836.0) == pytest.approx(156.72)
    assert ac.notional_gbp("AMD.US", 1, 130.0) == pytest.approx(100.0)
    assert ac.notional_gbp("ISUS", 2, None) is None
    assert ac.notional_gbp("MSFT.US", 1, 100.0) is None


# ------------------------------------------- CL-492: INACTIVE on the live bot

def _halted_open(terminal=None):
    from tests.test_live_bot_wiring import _bot
    from adaptive_apex.runtime import live_bot as lb
    saved = (llc.TERMINAL_UNFILLED, lb.TERMINAL_UNFILLED)
    if terminal is not None:
        llc.TERMINAL_UNFILLED = lb.TERMINAL_UNFILLED = terminal
    try:
        bot = _bot()
        bot.lifecycle.on_entry_submitted("H1")
        msg = {"order_id": "H1", "broker": "ibkr",
               "status": {"status": "INACTIVE", "requested_quantity": 0.001,
                          "filled_quantity": 0.0, "remaining_quantity": 0.001,
                          "avg_fill_price": 0.0, "symbol": "BTC-USD"},
               "fills": []}
        for _ in range(2):
            bot.sync_order_into_lifecycle(dict(msg))
        return bot.lifecycle.position.state
    finally:
        llc.TERMINAL_UNFILLED, lb.TERMINAL_UNFILLED = saved


def test_an_entry_ibkr_ends_inactive_leaves_entry_submitted_on_the_shipped_bot():
    assert "INACTIVE" in llc.TERMINAL_UNFILLED
    assert _halted_open() != "ENTRY_SUBMITTED"


def test_the_plant_without_inactive_stays_stuck_so_the_check_can_fire():
    assert _halted_open(frozenset({"CANCELLED", "CANCELED", "REJECTED", "EXPIRED"})) == "ENTRY_SUBMITTED"


# ------------------------------------------------ the live bot's refused send

def _isus_bot(tmp_path, price_pence):
    from tests.test_live_bot_wiring import _bot, _Adapter
    epoch = SHUT_LONDON.timestamp()

    class _Isus(_Adapter):
        def get_latest_market_event(self, symbol):
            return {"symbol": "ISUS", "venue": "ibkr", "price": price_pence, "ts": str(epoch)}
    log = oel.OrderEventLog(str(tmp_path / "events.jsonl"), clock=lambda: epoch)
    bot = _bot(event_log=log)
    bot.adapter = _Isus()                                     # quantity 0.001, the risk cap's
    return bot, log


def test_the_live_bot_refuses_an_over_cap_auction_order_and_journals_it_once(tmp_path, monkeypatch):
    monkeypatch.setattr(ac, "auction_room", _room(413.0))
    bot, log = _isus_bot(tmp_path, 5e7)                       # 0.001 x GBP 500,000 against GBP 413
    inst = SimpleNamespace(symbol="ISUS")
    for _ in range(3):
        out = bot.process_symbol(inst)
        assert out["status"] == "BLOCKED_BY_ORDER_SESSION" and "auction size cap" in out["reason"]
    rows = [r for r in oel.read(log.path).rows if r["kind"] == oel.DECISION]
    assert len(rows) == 1 and rows[0]["event"] == "order_session_refused"
    assert "exceeds the 10% cap" in rows[0]["reason"]
    assert not bot.token_registry.consumed


def test_the_live_bot_sends_an_auction_order_within_the_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(ac, "auction_room", _room(413.0))
    bot, _log = _isus_bot(tmp_path, 7836.0)                   # 0.001 x GBP 78.36
    sent = []
    submit = bot.adapter.submit_order
    bot.adapter.submit_order = lambda o: (sent.append(o), submit(o))[1]
    out = bot.process_symbol(SimpleNamespace(symbol="ISUS"))
    assert out["status"] == "ORDER_SUBMITTED", out
    assert [(o["tif"], o["session"]) for o in sent] == [("OPG", osn.NEXT_OPEN_AUCTION)]
    assert "within the auction size cap" in sent[0]["session_reason"]


# --------------------------------------------- CL-493: the T2 queued order

@pytest.fixture
def t2(tmp_path, monkeypatch):
    sys.path.insert(0, str(REPO / "scripts"))
    import t2_live_run
    monkeypatch.setattr(t2_live_run, "LIVE_ORDERS", tmp_path / "live_orders.jsonl")
    monkeypatch.setattr(t2_live_run, "FILL_WAIT_S", 0.0)
    monkeypatch.setattr(t2_live_run, "FILL_POLL_S", 0.0)
    return t2_live_run


class _Venue:
    def __init__(self, answer):
        self.answer, self.reads = answer, []

    def get_order_status(self, oid):
        self.reads.append(oid)
        return dict(self.answer)


def _order_row(oid="Q1", sid="S1"):
    return {"as_of": "2026-11-02", "strategy_id": sid, "side": "buy",
            "order": {"venue": "ibkr", "session": osn.NEXT_OPEN_AUCTION, "tif": "OPG"},
            "result": {"order_id": oid}, "reference_px": 100.0, "reference_basis": "mid",
            "fill": None, "fill_why": "no fill within 30 s (last: OPEN)"}


def _rows(t2):
    return [json.loads(x) for x in t2.LIVE_ORDERS.read_text(encoding="utf-8").splitlines()]


def test_the_t2_edge_refuses_an_over_cap_auction_order_before_connecting(t2, monkeypatch):
    monkeypatch.setattr(ac, "auction_room", _room(413.0))

    def _no_adapter(v, c):
        raise AssertionError("an over-cap order connected to the venue")
    from adaptive_apex.execution.live_order_router import LiveOrderRouter
    out = t2._live_order_held(_no_adapter, LiveOrderRouter, "ibkr", "ISUS", 5000.0,
                              "S1", "2026-11-03", send_time=SHUT_LONDON)
    assert out["state"] == "REFUSED" and "auction size cap" in out["why"]
    assert not t2.LIVE_ORDERS.exists()


def test_a_queued_order_filled_at_the_open_is_settled_and_costed_once(t2):
    t2.LIVE_ORDERS.write_text(json.dumps(_order_row()) + "\n", encoding="utf-8")
    venue = _Venue({"status": "FILLED", "lifecycle": "terminal", "filled": True,
                    "filled_quantity": 0.25, "avg_fill_price": 100.4, "fee": 0.35})
    got = t2._settle_held(venue, _rows(t2), "2026-11-03")
    assert got["settled"] == [("Q1", "FILLED")]
    rows = _rows(t2)
    assert len(rows) == 2 and rows[0] == _order_row()               # the order row is never rewritten
    assert rows[1]["settles"] == "Q1" and rows[1]["fill"]["avg_fill_price"] == 100.4
    priced, without = erw.live_costs(rows)
    assert len(priced["S1"]) == 1 and without == []
    assert t2._unsettled(rows) == []                                # never re-read again
    # benchmarked at the cross's own print: the cost is the fee, not the
    # overnight move from the pre-close quote (100.0 -> 100.4, 40 bps)
    assert rows[1]["reference_px"] == 100.4 and rows[1]["submission_reference_px"] == 100.0
    assert priced["S1"][0] == pytest.approx(0.35 / (100.4 * 0.25) * 1e4)


def test_an_in_session_order_settled_late_keeps_its_submission_quote(t2):
    row = _order_row()
    row["order"]["session"] = osn.IN_SESSION
    t2.LIVE_ORDERS.write_text(json.dumps(row) + "\n", encoding="utf-8")
    t2._settle_held(_Venue({"status": "FILLED", "filled": True, "filled_quantity": 0.25,
                            "avg_fill_price": 100.4, "fee": 0.35}), _rows(t2), "2026-11-03")
    assert _rows(t2)[1]["reference_px"] == 100.0


def test_a_queued_order_the_venue_ended_inactive_is_a_miss_with_its_word(t2):
    t2.LIVE_ORDERS.write_text(json.dumps(_order_row()) + "\n", encoding="utf-8")
    t2._settle_held(_Venue({"status": "INACTIVE", "lifecycle": "terminal", "filled_quantity": 0}),
                    _rows(t2), "2026-11-03")
    rows = _rows(t2)
    assert rows[1]["outcome"] == "MISS" and "INACTIVE" in rows[1]["fill_why"]
    _priced, without = erw.live_costs(rows)
    assert without == [("S1", rows[1]["fill_why"])]


def test_an_order_the_venue_still_holds_writes_nothing_and_stays_unsettled(t2):
    t2.LIVE_ORDERS.write_text(json.dumps(_order_row()) + "\n", encoding="utf-8")
    got = t2._settle_held(_Venue({"status": "Submitted", "lifecycle": "live", "filled_quantity": 0}),
                          _rows(t2), "2026-11-03")
    assert got["settled"] == [] and got["pending"][0][0] == "Q1"
    assert len(_rows(t2)) == 1 and len(t2._unsettled(_rows(t2))) == 1


def test_a_settlement_without_its_order_row_is_kept_not_dropped():
    s = {"settles": "Z9", "strategy_id": "S2", "fill": None, "fill_why": "the venue ended the order unfilled: INACTIVE"}
    assert erw.fold_settlements([s]) == [s]
