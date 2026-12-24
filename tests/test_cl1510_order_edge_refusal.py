"""F268 / CL-1510, RULED R-CL1510-1 ("yes", ledger addendum 1949): T2's live
order edge refuses a send when the venue's quote lies more than 20% from the
decision price, when there is no decision price (fail closed), and on IBKR when
the quote came with no market-data grade (NO_ANSWER). No age bound. Four steps:
research/R-CL1510-1-order-edge-refusal.md (gate scripts/mc_cl1510_1_band.py).

The plants are the four steps' break-test, carried into the build as the ruling
asked: a quote x100 and /100 (a unit slip), the 82%-low quote (A14's fixture), a
wrong instrument's quote, and a missing decision price; and the IBKR NO_ANSWER
grade. The twins are real moves just inside the band (19.9% each way) and the
graded and ungraded quotes the edge must still send. On the base (before this
build) every plant SENDS an order; that is the defect.
No network, no wall clock (S8): the send time is threaded."""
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

SEND = dt.datetime(2026, 12, 23, 15, 0, tzinfo=dt.timezone.utc)
NOTIONAL = 25.0
BTC = 70000.0


class Venue:
    def __init__(self, event):
        self.event, self.sent = dict(event), []

    def connect(self):
        return {"ok": True}

    def get_latest_market_event(self, symbol):
        return dict(self.event)

    def get_account_snapshot(self):
        return {"balances": {"ZUSD": 1e12, "ZGBP": 1e12}, "held": {}, "basis": "BalanceEx",
                "cash": 1e12, "currency": "GBP"}

    def get_open_positions(self):
        return []

    def submit_order(self, order):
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
    env = tmp_path / "t2_envelope_v1.json"
    env.write_text(json.dumps({"pilot_notional_gbp": NOTIONAL, "max_concurrent_pilots": 40,
                               "pilot_capital_ceiling_gbp": 1000.0}), encoding="utf-8")
    monkeypatch.setattr(t2, "ENVELOPE", env)
    from adaptive_apex.execution import auction_capacity, order_session
    monkeypatch.setattr(auction_capacity, "resolve", lambda inst, venue, t, n:
                        order_session.resolve("BTC-USD.CC", "kraken", t))
    return tmp_path


def _bar(monkeypatch, px):
    close = (SEND - dt.timedelta(hours=1)).timestamp()
    monkeypatch.setattr(t2, "_decision_bar", lambda i, on, at_epoch=None:
                        (("2026-12-22", px, close) if px is not None else (None, None, None)))


def _send(world, v, venue="kraken", inst="BTC-USD.CC"):
    j = oel.OrderEventLog(str(world / "events.jsonl"), clock=lambda: SEND.timestamp(), run_id="r")
    return t2._live_order_held(lambda a, c: v, LiveOrderRouter, venue, inst, NOTIONAL, "S-1510",
                               SEND.date().isoformat(), send_time=SEND, journal=j)


def _kinds(world):
    p = world / "events.jsonl"
    return [r["kind"] for r in oel.read(str(p)).rows] if p.exists() else []


# ---- plants: the four steps' break-test, each refused and nothing sent -------

@pytest.mark.parametrize("label, quote", [("x100 (unit slip)", BTC * 100),
                                          ("/100 (unit slip)", BTC / 100),
                                          ("82% low (A14's fixture)", BTC * 0.18),
                                          ("wrong instrument (an ETH-level quote)", 3500.0)])
def test_plant_cl1510_a_quote_beyond_the_band_is_refused_and_nothing_sent(world, monkeypatch,
                                                                         label, quote):
    _bar(monkeypatch, BTC)
    v = Venue({"price": quote})
    st = _send(world, v)
    assert st["state"] == "REFUSED", (label, st)
    assert "CL-1510" in st["why"] and "20% band" in st["why"], st
    assert v.sent == [] and "SUBMIT_INTENT" not in _kinds(world)


def test_plant_cl1510_the_refusal_states_both_prices_and_the_band(world, monkeypatch):
    _bar(monkeypatch, BTC)
    st = _send(world, Venue({"price": 12600.0}))
    assert "12600" in st["why"] and "70000" in st["why"] and "82.0%" in st["why"], st


def test_plant_cl1510_no_decision_price_fails_closed(world, monkeypatch):
    _bar(monkeypatch, None)
    v = Venue({"price": BTC})
    st = _send(world, v)
    assert st["state"] == "REFUSED" and "no decision price" in st["why"], st
    assert v.sent == []


def test_plant_cl1510_an_ibkr_quote_with_no_grade_is_refused(world, monkeypatch):
    """IBKR answered without field 6509 (`quote_mode` present, None): NO_ANSWER."""
    _bar(monkeypatch, 7650.0)
    v = Venue({"close": 7650.0, "bid": 7640.0, "ask": 7660.0, "quote_mode": None})
    st = _send(world, v, venue="ibkr", inst="ISUS")
    assert st["state"] == "REFUSED" and "NO_ANSWER" in st["why"], st
    assert v.sent == []


# ---- twins: the same path, healthy, still sends ------------------------------

@pytest.mark.parametrize("move", [0.199, -0.199, 0.0])
def test_twin_cl1510_a_real_move_inside_the_band_is_sent(world, monkeypatch, move):
    _bar(monkeypatch, BTC)
    v = Venue({"price": BTC * (1 + move)})
    st = _send(world, v)
    assert st["state"] == "LIVE_ORDER_SUBMITTED", (move, st)
    assert len(v.sent) == 1


def test_twin_cl1510_an_ibkr_delayed_graded_quote_is_still_sent(world, monkeypatch):
    """O4a (refuse every non-realtime grade) was NOT ruled: a DELAYED grade sends."""
    _bar(monkeypatch, 7650.0)
    v = Venue({"close": 7650.0, "bid": 7640.0, "ask": 7660.0, "quote_mode": "DPB"})
    st = _send(world, v, venue="ibkr", inst="ISUS")
    assert st["state"] == "LIVE_ORDER_SUBMITTED", st


def test_twin_cl1510_a_kraken_quote_without_a_grade_field_is_still_sent(world, monkeypatch):
    """Kraken has no grade field at all: the NO_ANSWER rule is IBKR's alone."""
    _bar(monkeypatch, BTC)
    st = _send(world, Venue({"price": BTC}))
    assert st["state"] == "LIVE_ORDER_SUBMITTED", st


def test_twin_cl1510_the_pure_edge_admits_the_band_edges_and_refuses_beyond():
    assert t2.QUOTE_DECISION_BAND == 0.20
    assert t2._edge_refusal("kraken", 80.0, 100.0, {}) is None          # exactly 20% low
    assert t2._edge_refusal("kraken", 120.0, 100.0, {}) is None         # exactly 20% high
    assert t2._edge_refusal("kraken", 79.9, 100.0, {}) is not None
    assert t2._edge_refusal("kraken", 120.1, 100.0, {}) is not None
    assert t2._edge_refusal("kraken", 100.0, 0.0, {}) is not None        # no usable decision
    assert t2._edge_refusal("kraken", 100.0, "x", {}) is not None
