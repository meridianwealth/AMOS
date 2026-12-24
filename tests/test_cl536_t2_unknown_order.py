"""F135 / CL-536: T2 resolves an order whose existence is UNKNOWN by client id.

Each fault is a plant (the behaviour that would be wrong) beside a healthy twin
on the same path. The gate is `scripts/mc_cl536_t2_unknown_order.py`; the
research is `research/R-CL536-t2-unknown-order.md`.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import t2_live_run as t2  # noqa: E402
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter  # noqa: E402
from adaptive_apex.execution.live_order_router import LiveOrderRouter  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402
from adaptive_apex.runtime import submit_resolution as sr  # noqa: E402
from adaptive_apex.runtime import t2_unknown_orders as tuo  # noqa: E402

SID = "S-BG-0536"
SEND = dt.datetime(2026, 11, 4, 12, 0, tzinfo=dt.timezone.utc)
T0 = SEND.timestamp()


class Venue:
    """A Kraken-shaped venue: the first submit's answer is lost; whether the
    order reached the engine is the test's choice."""

    def __init__(self, *, reaches, state="CLOSED", filled=0.001, skew=0.0, finder=True):
        self.reaches, self.state, self.filled, self.skew = reaches, state, filled, skew
        self.book, self.sent, self.now = {}, [], T0
        if not finder:
            self.find_order_by_client_id = None

    def clock(self):
        return self.now

    def server_time(self):
        return self.now - self.skew

    def connect(self):
        return {"ok": True}

    def get_latest_market_event(self, instrument):
        return {"last": 70000.0, "bid": 69999.0, "ask": 70001.0}

    # Dated note, 2026-12-22 (F268 / CL-1501, session A3,
    # research/R-F268-account-cash.md): the senders now read the account's
    # cash and holdings before an entry (T-R9), and an account that cannot be
    # read refuses. This venue had no account; it is given one that covers
    # every order it is sent, in both venues' shapes. A world, not a criterion.
    def get_account_snapshot(self):
        return {"balances": {"ZUSD": 1e12, "ZGBP": 1e12}, "held": {}, "basis": "BalanceEx",
                "cash": 1e12, "currency": "GBP"}

    def get_open_positions(self):
        return []

    def submit_order(self, order):
        self.sent.append(order)
        if len(self.sent) == 1:
            if self.reaches:
                self.book[order["client_order_id"]] = {
                    "order_id": "OX1", "status": self.state,
                    "filled_quantity": self.filled, "avg_fill_price": 70000.0}
            raise TimeoutError("the answer was lost")
        return {"order_id": f"OK{len(self.sent)}", "status": "OPEN"}

    def get_order_status(self, oid):
        return {"status": "OPEN"}

    def find_order_by_client_id(self, cid):
        return self.book.get(cid)


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(t2, "LIVE_ORDERS", tmp_path / "live_orders.jsonl")
    # Dated note, 2026-12-24 (F268 / CL-1118, CL-1260; session A3; research/R-F268-pilot-quantity.md):
    # a live pilot is now sized in the listing's currency at the cached GBP cross on or before
    # the decision day, and refused by name where none is cached. This world had no fx cache;
    # it is given each cross it needs AT PARITY, so every quantity it asserts is unchanged. A
    # world, not a criterion: tests/test_f268_pilot_quantity.py tests the conversion.
    _fx = tmp_path / "fx_cache_cl1118"
    _fx.mkdir(exist_ok=True)
    for _c in ("GBPUSD", "ZARUSD"):
        (_fx / f"{_c}_FOREX_daily.csv").write_text("date,close\n2020-01-01,1.0\n", encoding="utf-8")
    monkeypatch.setattr(t2, "CACHE_DIR", _fx)
    monkeypatch.setattr(t2, "_await_fill", lambda a, r: (None, "not waited"))
    # Dated note, 2026-12-23 (F268 / CL-1510, RULED R-CL1510-1, addendum 1949; session A3):
    # a T2 send with no decision price is now refused (fail closed), and one whose
    # quote lies more than 20% from it. This world had no decision bar; it is given
    # one at the price the venue quotes, so the mechanism under test here is reached.
    # A world, not a criterion: tests/test_cl1510_order_edge_refusal.py tests the edge.
    _seen = {}
    _sp = t2._sizing_price
    monkeypatch.setattr(t2, "_sizing_price", lambda ev: _seen.__setitem__("q", _sp(ev)) or _seen["q"])
    monkeypatch.setattr(t2, "_decision_bar",
                        lambda i, on, at_epoch=None: (None, (_seen.get("q") or (None,))[0], None))
    return tmp_path


def _send(venue, path, run):
    j = oel.OrderEventLog(str(path / "events.jsonl"), clock=venue.clock, run_id=run)
    return t2._live_order_held(lambda v, c: venue, LiveOrderRouter, "kraken", "BTC-USD.CC",
                               25.0, SID, SEND.date().isoformat(),
                               send_time=dt.datetime.fromtimestamp(venue.now, dt.timezone.utc),
                               journal=j, clock=venue.clock)


def _kinds(path, cid=None):
    rows = oel.read(str(path / "events.jsonl")).rows
    return [r["kind"] for r in rows if cid is None or r.get("client_order_id") == cid]


def _booked(path):
    p = path / "live_orders.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


# ---------------------------------------------------------------- the order path

def test_plant_an_order_that_reached_the_venue_is_adopted_booked_and_not_sent_twice(world):
    v = Venue(reaches=True)
    first = _send(v, world, "r0")
    assert first["state"] == "REFUSED" and "SUBMIT_UNKNOWN" in first["why"]
    v.now += 3600
    second = _send(v, world, "r1")
    # ~~assert len(v.sent) == 2  # the next decision went out only after adoption~~
    # Dated note, 2026-12-21 (F268 / CL-1187, session A3, research/R-F268-pilot-book.md):
    # the adopted order FILLED (0.001), so the strategy now HOLDS a pilot and the
    # second BUY is refused by the live pilot book; sending it was CL-1187's defect.
    # Every CL-536 assertion stands: adopted, booked once, and never sent twice.
    assert len(v.sent) == 1
    cid = v.sent[0]["client_order_id"]
    assert oel.RESOLVED_ADOPTED in _kinds(world, cid)
    rows = _booked(world)
    adopted = [r for r in rows if r.get("adopted")]
    assert adopted and adopted[0]["result"]["order_id"] == "OX1"
    assert adopted[0]["fill"]["filled_quantity"] == 0.001
    # ~~assert second["state"] == "LIVE_ORDER_SUBMITTED"~~ (CL-1187, dated note above)
    assert second["state"] == "REFUSED" and "CL-1187" in second["why"]


def test_twin_an_order_that_never_reached_the_venue_is_proven_absent_by_its_deadline(world):
    v = Venue(reaches=False)
    _send(v, world, "r0")
    intent = next(r for r in oel.read(str(world / "events.jsonl")).rows
                  if r["kind"] == "SUBMIT_INTENT")
    assert intent["deadline"] == pytest.approx(T0 + sr.DEADLINE_SECONDS)
    assert v.sent[0]["deadline_epoch"] == intent["deadline"]
    v.now += 3600
    st = _send(v, world, "r1")
    assert oel.RESOLVED_ABSENT in _kinds(world, intent["client_order_id"])
    assert st["state"] == "LIVE_ORDER_SUBMITTED" and len(v.sent) == 2
    assert not [r for r in _booked(world) if r.get("adopted")]


def test_plant_an_unverified_clock_sends_no_deadline_and_absence_waits_for_three_runs(world):
    v = Venue(reaches=False, skew=5.0)
    _send(v, world, "r0")
    intent = next(r for r in oel.read(str(world / "events.jsonl")).rows
                  if r["kind"] == "SUBMIT_INTENT")
    assert intent["deadline"] is None and "deadline_epoch" not in v.sent[0]
    for k in (1, 2):
        v.now += 3600
        st = _send(v, world, f"r{k}")
        assert st["state"] == "REFUSED" and "CL-536 lookup" in st["why"]
    v.now += 3600
    st = _send(v, world, "r3")
    assert st["state"] == "LIVE_ORDER_SUBMITTED"
    assert len(v.sent) == 2


def test_twin_no_clock_given_means_no_deadline_and_no_proof(world):
    v = Venue(reaches=False)
    j = oel.OrderEventLog(str(world / "events.jsonl"), clock=v.clock, run_id="r0")
    t2._live_order_held(lambda a, c: v, LiveOrderRouter, "kraken", "BTC-USD.CC", 25.0, SID,
                        SEND.date().isoformat(), send_time=SEND, journal=j)
    assert "deadline_epoch" not in v.sent[0]


def test_plant_a_venue_with_no_lookup_still_holds_with_the_reason(world):
    v = Venue(reaches=True, finder=False)
    _send(v, world, "r0")
    v.now += 3600
    st = _send(v, world, "r1")
    assert st["state"] == "REFUSED" and len(v.sent) == 1
    assert "no lookup by client id" in st["why"]


def test_twin_an_order_ended_unfilled_is_absent_with_its_venue_id(world):
    v = Venue(reaches=True, state="CANCELED", filled=0.0)
    _send(v, world, "r0")
    v.now += 3600
    st = _send(v, world, "r1")
    rows = oel.read(str(world / "events.jsonl")).rows
    res = [r for r in rows if r["kind"] == oel.RESOLVED_ABSENT]
    assert res and res[0]["venue_order_id"] == "OX1"
    assert st["state"] == "LIVE_ORDER_SUBMITTED"
    assert not [r for r in _booked(world) if r.get("adopted")]


def test_plant_a_second_resolution_run_books_no_second_row(world):
    v = Venue(reaches=True)
    _send(v, world, "r0")
    j = oel.OrderEventLog(str(world / "events.jsonl"), clock=v.clock, run_id="r1")
    outs = tuo.resolve_all(oel.read(str(world / "events.jsonl")).rows,
                           finder=v.find_order_by_client_id, journal=j, run_id="r1",
                           now=v.now + 3600, clock_verified=True)
    for o in outs:
        t2._book_adopted(o, "2026-11-04")
        t2._book_adopted(o, "2026-11-04")       # a run that died and re-ran
    assert len([r for r in _booked(world) if r.get("adopted")]) == 1


# ------------------------------------------------------------ the resolver itself

class _J:
    def __init__(self, fail_on=()):
        self.rows, self.fail_on = [], set(fail_on)

    def append(self, kind, **f):
        if kind in self.fail_on:
            raise OSError("disk refused")
        self.rows.append({"kind": kind, **f})
        return f


def _intent(cid="C1", deadline=None):
    return {"kind": "SUBMIT_INTENT", "client_order_id": cid, "sender": tuo.SENDER,
            "strategy_id": SID, "venue": "kraken", "symbol": "BTC-USD.CC",
            "deadline": deadline}


def test_plant_two_lookups_in_one_run_count_once():
    rows = [_intent()]
    for run in ("a", "a", "a"):
        rows.append({"kind": oel.LOOKUP, "client_order_id": "C1", "outcome": "empty",
                     "run_id": run})
    p = tuo.pending(rows)[0]
    assert p["_empty_runs"] == {"a"}
    out = tuo.resolve_one(p, finder=lambda c: None, journal=_J(), run_id="a",
                          now=None, clock_verified=False)
    assert out.verdict == sr.UNKNOWN


def test_twin_three_distinct_runs_take_absence():
    rows = [_intent()] + [{"kind": oel.LOOKUP, "client_order_id": "C1", "outcome": "empty",
                           "run_id": r} for r in ("a", "b")]
    out = tuo.resolve_one(tuo.pending(rows)[0], finder=lambda c: None, journal=_J(),
                          run_id="c", now=None, clock_verified=False)
    assert out.verdict == sr.ABSENT and not out.holds


def test_plant_a_verdict_whose_row_did_not_land_still_holds():
    out = tuo.resolve_one(tuo.pending([_intent(deadline=T0)])[0], finder=lambda c: None,
                          journal=_J(fail_on={oel.RESOLVED_ABSENT}), run_id="a",
                          now=T0 + 3600, clock_verified=True)
    assert out.verdict == sr.ABSENT and not out.journaled and out.holds


def test_twin_an_undecidable_answer_is_never_absent():
    def finder(cid):
        raise tuo.LookupUndecidable("an unreferenced order")
    out = tuo.resolve_one(tuo.pending([_intent(deadline=T0)])[0], finder=finder,
                          journal=_J(), run_id="a", now=T0 + 3600, clock_verified=True)
    assert out.verdict == sr.UNKNOWN and out.lookup == tuo.FAILED


def test_other_senders_intents_are_not_t2s():
    rows = [dict(_intent(), sender="live_bot")]
    assert tuo.pending(rows) == []


# ------------------------------------------------------------------- IBKR

class _IBKRStub:
    """`LiveIBKRAdapter.find_order_by_client_id` over its two reads."""

    def __init__(self, execs=(), orders=()):
        self.state = self
        self.execs, self.orders = list(execs), list(orders)
        self.symbol_to_conid = {"AMD.US": "4391"}

    def fills_recent(self, days=None):
        assert days == 7
        return self.execs

    def _orders(self):
        return self.orders

    def _lookup_order(self, oid):
        return {}, "lookup_failed: HTTP 503"

    def find(self, cid, symbol=None):
        return LiveIBKRAdapter.find_order_by_client_id(self, cid, symbol)


def test_plant_an_unreferenced_order_of_the_instrument_cannot_be_ruled_out():
    stub = _IBKRStub(orders=[{"orderId": 7, "conid": "4391", "status": "Submitted"}])
    with pytest.raises(tuo.LookupUndecidable):
        stub.find("C1", symbol="AMD.US")
    with pytest.raises(tuo.LookupUndecidable):
        stub.find("C1")                      # no instrument: every such row counts


def test_twin_another_instruments_unreferenced_order_does_not_block():
    stub = _IBKRStub(orders=[{"orderId": 7, "conid": "999", "status": "Submitted"}])
    assert stub.find("C1", symbol="AMD.US") is None


def test_an_execution_carrying_the_reference_is_found_with_its_fill():
    stub = _IBKRStub(execs=[{"order_id": 42, "order_ref": "C1", "size": "10",
                             "price": "100", "trade_time_r": 1793750000000,
                             "execution_id": "E", "side": "B"}])
    got = stub.find("C1", symbol="AMD.US")
    assert got["order_id"] == "42" and got["client_order_id"] == "C1"
    assert got["filled_quantity"] == 10.0 and got["avg_fill_price"] == 100.0


def test_a_session_order_carrying_the_reference_is_found():
    stub = _IBKRStub(orders=[{"orderId": 43, "conid": "4391", "status": "Submitted",
                              "order_ref": "C1", "filledQuantity": "0", "totalSize": "10"}])
    got = stub.find("C1", symbol="AMD.US")
    assert got["order_id"] == "43" and got["status"] == "OPEN"


class _Market:
    def __init__(self):
        self.payloads = []

    def place_order(self, account_id, order):
        self.payloads.append(order)
        return [{"order_id": "9", "order_status": "Submitted"}]


def _ibkr_with(market):
    a = LiveIBKRAdapter.__new__(LiveIBKRAdapter)
    a.market = market
    a.symbol_to_conid = {"AMD.US": "4391"}

    class _S:
        class cfg:
            account_id = "U1"
    a.state = _S()
    return a


def test_plant_the_ibkr_order_carries_the_client_id_as_coid():
    m = _Market()
    _ibkr_with(m).submit_order({"symbol": "AMD.US", "side": "BUY", "quantity": 1,
                                "client_order_id": "ab" * 16})
    assert m.payloads[0]["orders"][0]["cOID"] == "ab" * 16


def test_twin_an_order_without_a_client_id_sends_no_coid():
    m = _Market()
    _ibkr_with(m).submit_order({"symbol": "AMD.US", "side": "BUY", "quantity": 1})
    assert "cOID" not in m.payloads[0]["orders"][0]


def test_a_client_id_over_ibkrs_64_characters_is_refused_before_sending():
    m = _Market()
    with pytest.raises(ValueError):
        _ibkr_with(m).submit_order({"symbol": "AMD.US", "side": "BUY", "quantity": 1,
                                    "client_order_id": "x" * 65})
    assert m.payloads == []


def test_lookup_rows_are_a_journal_kind_that_answers_nothing():
    assert oel.LOOKUP in oel.KINDS and oel.LOOKUP not in oel.ANSWERS
