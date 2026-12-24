"""F268 / CL-1166, CL-1330, CL-1375 — T2 asked the venue in the VENDOR's name
(`BTC-USD.CC`, which Kraken's allowlist refuses), sized only from `last`/`close`
(Kraken names its last trade `price`), and refused a two-sided IBKR quote with no
last trade; the bar loop's order request carried the vendor name too.
Note: research/R-F268-venue-symbol-and-price.md. No network, no wall clock (S8)."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import t2_live_run as t2  # noqa: E402
from adaptive_apex.execution.live_order_router import LiveOrderRouter  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402

SEND = dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc)


class Venue:
    """A venue that knows instruments only by its own names."""

    def __init__(self, names, event):
        self.names, self.event, self.sent, self.asked = set(names), dict(event), [], []

    def connect(self):
        return {"ok": True}

    def get_latest_market_event(self, symbol):
        self.asked.append(symbol)
        if symbol not in self.names:
            raise ValueError(f"Symbol {symbol!r} is not in the allowlist {sorted(self.names)}")
        return dict(self.event)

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
        if order.get("symbol") not in self.names:
            raise ValueError(f"order symbol {order.get('symbol')!r} unknown")
        self.sent.append(order)
        return {"order_id": f"V{len(self.sent)}", "status": "OPEN"}

    def get_order_status(self, oid):
        return {"status": "OPEN"}

    def find_order_by_client_id(self, cid):
        return None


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
    env = tmp_path / "t2_envelope_v1.json"
    env.write_text(json.dumps({"pilot_notional_gbp": 25.0, "max_concurrent_pilots": 40,
                               "pilot_capital_ceiling_gbp": 1000.0}), encoding="utf-8")
    monkeypatch.setattr(t2, "ENVELOPE", env)
    # the order's session is not what these tests are about (CL-479 owns it):
    # every instrument here is given the 24/7 crypto leg's resolved session
    from adaptive_apex.execution import auction_capacity, order_session
    monkeypatch.setattr(auction_capacity, "resolve", lambda inst, venue, t, n:
                        order_session.resolve("BTC-USD.CC", "kraken", t))
    return tmp_path


def _send(world, v, venue, inst):
    j = oel.OrderEventLog(str(world / "events.jsonl"), clock=lambda: SEND.timestamp(), run_id="r")
    return t2._live_order_held(lambda a, c: v, LiveOrderRouter, venue, inst, 25.0, "S-1166",
                               SEND.date().isoformat(), send_time=SEND, journal=j)


def _rows(world):
    p = world / "live_orders.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def test_plant_cl1166_cl1330_a_kraken_pilot_is_asked_and_sent_in_kraken_s_name(world):
    v = Venue({"BTC-USD"}, {"price": 70000.0, "bid": 69990.0, "ask": 70010.0})
    st = _send(world, v, "kraken", "BTC-USD.CC")
    assert st["state"] == "LIVE_ORDER_SUBMITTED", st
    assert v.asked == ["BTC-USD"] and v.sent[0]["symbol"] == "BTC-USD"
    assert v.sent[0]["quantity"] == pytest.approx(25.0 / 70000.0)


def test_plant_cl1375_a_two_sided_quote_with_no_last_trade_is_sized_from_the_mid(world):
    v = Venue({"CHFZAR"}, {"bid": 99.0, "ask": 101.0, "close": None, "last": None})
    st = _send(world, v, "ibkr", "CHFZAR.FOREX")
    assert st["state"] == "LIVE_ORDER_SUBMITTED", st
    assert v.sent[0]["quantity"] == pytest.approx(25.0 / 100.0)


def test_twin_a_last_trade_still_sizes_the_pilot(world):
    v = Venue({"CHFZAR", "CHFZAR.FOREX"}, {"last": 50.0, "bid": 49.0, "ask": 51.0})
    _send(world, v, "ibkr", "CHFZAR.FOREX")
    assert v.sent[0]["quantity"] == pytest.approx(25.0 / 50.0)


def test_twin_the_record_keeps_the_vendor_name(world):
    v = Venue({"BTC-USD", "BTC-USD.CC"}, {"last": 70000.0})
    _send(world, v, "kraken", "BTC-USD.CC")
    assert _rows(world)[0]["order"]["symbol"] == "BTC-USD.CC"
    intent = [r for r in oel.read(str(world / "events.jsonl")).rows
              if r["kind"] == "SUBMIT_INTENT"][0]
    assert intent["symbol"] == "BTC-USD.CC"


def test_plant_cl1166_an_instrument_with_no_venue_name_is_refused_by_name(world):
    v = Venue({"BTC-USD"}, {"price": 1.0})
    st = _send(world, v, "kraken", "AMD.US")
    assert st["state"] == "REFUSED" and "CL-1166" in st["why"] and v.asked == []


def test_twin_no_price_at_all_is_still_refused(world):
    v = Venue({"BTC-USD", "BTC-USD.CC"}, {"bid": None, "ask": None})
    st = _send(world, v, "kraken", "BTC-USD.CC")
    assert st["state"] == "REFUSED" and "no live price" in st["why"]


def test_plant_cl1166_the_bar_loop_request_carries_the_venue_name():
    from adaptive_apex.runtime import bar_orders as bo
    it = bo.Intent(strategy_id="S-B|BTC-USD.CC", symbol="BTC-USD.CC", venue="kraken",
                   kind=bo.ENTRY, bar_close=SEND, decided=SEND)
    from adaptive_apex.execution import order_session
    req = bo.order_request(it, 0.001, order_session.resolve("BTC-USD.CC", "kraken", SEND))
    assert req["symbol"] == "BTC-USD"
