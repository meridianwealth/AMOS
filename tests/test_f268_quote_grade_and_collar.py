"""F268 / CL-1202, CL-1372 — T2's live order edge sized a MARKET order from
whatever quote the venue gave and never set it against the decision price it
had just read (CL-1372: a quote 82% low sends about 5.6 times the notional),
and it read neither the quote's grade (IBKR field 6509, `quote_mode`) nor its
age, so a DELAYED reference entered the realised cost as if it were the quote
at submission (CL-1202). Note: research/R-F268-quote-grade-and-collar.md.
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
from adaptive_apex.testing import exchange_rate_wire as erw  # noqa: E402

SEND = dt.datetime(2026, 12, 22, 15, 0, tzinfo=dt.timezone.utc)
NOTIONAL = 25.0


class Venue:
    def __init__(self, event):
        self.event, self.sent = dict(event), []

    def connect(self):
        return {"ok": True}

    def get_latest_market_event(self, symbol):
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
                        (("2026-12-21", px, close) if px is not None else (None, None, None)))


def _send(world, v, venue="kraken", inst="BTC-USD.CC"):
    j = oel.OrderEventLog(str(world / "events.jsonl"), clock=lambda: SEND.timestamp(), run_id="r")
    return t2._live_order_held(lambda a, c: v, LiveOrderRouter, venue, inst, NOTIONAL, "S-1372",
                               SEND.date().isoformat(), send_time=SEND, journal=j)


def _intent(world):
    return [r for r in oel.read(str(world / "events.jsonl")).rows if r["kind"] == "SUBMIT_INTENT"][0]


def _row(world):
    return [json.loads(x) for x in (world / "live_orders.jsonl").read_text(
        encoding="utf-8").splitlines()][0]


# ---- CL-1372: the quote's error never passes into size ----------------------

def test_plant_cl1372_a_quote_far_below_the_decision_price_does_not_oversize(world, monkeypatch):
    """A14's fixture: a quote 82% off the decision price. Before, qty was
    NOTIONAL / quote, 5.6 times the notional at the decision price.

    Dated note, 2026-12-23 (F268 / CL-1510, RULED R-CL1510-1, addendum 1949;
    session A3): a quote 82% off is now REFUSED at the order edge, which
    tests/test_cl1510_order_edge_refusal.py plants. The bound this test pins
    is exercised with a quote 15% low, inside the 20% band, where it still
    decides the size."""
    _bar(monkeypatch, 70000.0)
    v = Venue({"price": 70000.0 * 0.85})
    st = _send(world, v)
    assert st["state"] == "LIVE_ORDER_SUBMITTED", st
    assert v.sent[0]["quantity"] * 70000.0 <= NOTIONAL * (1 + 1e-9)


def test_plant_cl1372_the_intent_names_the_price_the_pilot_was_sized_by(world, monkeypatch):
    # Dated note, 2026-12-23 (CL-1510, RULED R-CL1510-1): the quote was 12,600
    # (82% low), now refused at the edge; 59,500 (15% low) is inside the band.
    _bar(monkeypatch, 70000.0)
    _send(world, Venue({"price": 59500.0}))
    it = _intent(world)
    assert it["sizing_price"] == pytest.approx(70000.0)
    assert it["sizing_basis"].startswith("decision_price")
    assert it["quote_price"] == pytest.approx(59500.0)


def test_twin_cl1372_a_quote_above_the_decision_price_sizes_from_the_quote(world, monkeypatch):
    _bar(monkeypatch, 70000.0)
    v = Venue({"price": 71000.0})
    _send(world, v)
    assert v.sent[0]["quantity"] == pytest.approx(NOTIONAL / 71000.0)


def test_twin_cl1372_no_decision_bar_sizes_from_the_quote(world, monkeypatch):
    # Dated note, 2026-12-23 (F268 / CL-1510, RULED R-CL1510-1 (ii), addendum
    # 1949; session A3): a T2 send with no decision price now fails closed. The
    # name is kept (S2: edit by function identity); what it pins is now that
    # nothing is sized from the quote alone, and nothing is sent.
    _bar(monkeypatch, None)
    v = Venue({"price": 12600.0})
    st = _send(world, v)
    assert st["state"] == "REFUSED" and "no decision price" in st["why"], st
    assert v.sent == []


# Dated note, 2026-12-23 (CL-1510, RULED R-CL1510-1): the second case had no
# decision price and is now refused at the edge (pinned above); it is replaced
# by an in-band low quote, which the decision price sizes.
@pytest.mark.parametrize("bar, quote, basis", [(70000.0, 71000.0, "quote"),
                                               (70000.0, 59500.0, "decision_price")])
def test_plant_cl1372_the_basis_names_which_price_sized_it(world, monkeypatch, bar, quote, basis):
    _bar(monkeypatch, bar)
    _send(world, Venue({"price": quote}))
    assert basis in _intent(world)["sizing_basis"]


def test_plant_cl1372_the_bounded_sizing_never_grants_size():
    """Pure: the sizing price is never below either reference."""
    for q, b in ((1.0, 2.0), (2.0, 1.0), (5.0, None), (3.0, 3.0)):
        px, basis = t2._bounded_sizing(q, "last", b)
        assert px >= q and (b is None or px >= b), (q, b, px, basis)


# ---- CL-1202: the quote's grade and age travel, and a DELAYED reference ----
# ---- is not read as the quote at submission ---------------------------------

def test_plant_cl1202_the_grade_and_age_of_the_quote_are_on_the_order_record(world, monkeypatch):
    # Dated note, 2026-12-23 (CL-1510, RULED R-CL1510-1): no decision price now
    # refuses the send; the world is given one at the quote. A world, not a criterion.
    _bar(monkeypatch, 7650.0)
    origin = SEND.timestamp() - 7.0
    v = Venue({"close": 7650.0, "bid": 7640.0, "ask": 7660.0, "quote_mode": "DPB",
               "ts": origin})
    _send(world, v, venue="ibkr", inst="ISUS")
    it, row = _intent(world), _row(world)
    assert it["quote_mode"] == "DPB" and it["reference_grade"] == "DELAYED"
    assert it["quote_age_s"] == pytest.approx(7.0)
    assert it["quote_delay_min"] == 15
    # the cost row carries what its reader reads: the grade and the raw value
    assert row["quote_mode"] == "DPB" and row["reference_grade"] == "DELAYED"


def test_plant_cl1202_a_venue_with_no_grade_field_records_none_not_a_guess(world, monkeypatch):
    # Dated note, 2026-12-23 (CL-1510, RULED R-CL1510-1): as above, a decision price at the quote.
    _bar(monkeypatch, 70000.0)
    _send(world, Venue({"price": 70000.0, "bid": 69990.0, "ask": 70010.0}))
    assert _intent(world)["reference_grade"] is None and _intent(world)["quote_mode"] is None
    # an ungraded venue's cost row is the row it always was (mc_f132 J6)
    assert "reference_grade" not in _row(world) and "quote_mode" not in _row(world)


def _filled(grade, **kw):
    r = {"strategy_id": "S-1202", "side": "buy", "reference_px": 100.0,
         "reference_basis": "mid",
         "fill": {"filled": True, "avg_fill_price": 100.5, "filled_quantity": 1.0, "fee": 0.0}}
    if grade != "absent":
        r["reference_grade"] = grade
    r.update(kw)
    return r


def test_plant_cl1202_a_delayed_reference_gives_no_realised_cost_and_says_why():
    out, without = erw.live_costs([_filled("DELAYED")])
    assert out == {}
    assert without and "DELAYED" in without[0][1]


@pytest.mark.parametrize("grade", ["FROZEN", "NOT_SUBSCRIBED", "NO_ANSWER"])
def test_plant_cl1202_any_ibkr_grade_but_realtime_gives_no_cost(grade):
    out, without = erw.live_costs([_filled(grade)])
    assert out == {} and grade in without[0][1]


@pytest.mark.parametrize("grade", ["REALTIME", None, "absent"])
def test_twin_cl1202_a_realtime_or_ungraded_reference_still_costs(grade):
    out, without = erw.live_costs([_filled(grade)])
    assert out["S-1202"] == [pytest.approx(50.0)] and without == []


def test_twin_cl1202_an_auction_fill_benchmarked_at_its_print_still_costs(world):
    """A market-on-open fill is benchmarked at the cross's print (CL-493),
    not at the quote; the quote's grade does not travel onto the print."""
    order_row = {"as_of": "2026-12-21", "strategy_id": "S-1202", "side": "buy",
                 "order": {"session": "NEXT_OPEN_AUCTION", "client_order_id": "c1",
                           "venue": "ibkr"},
                 "result": {"order_id": "O1"}, "reference_px": 100.0,
                 "reference_basis": "mid", "reference_grade": "DELAYED", "fill": None}

    class A:
        def get_order_status(self, oid):
            return {"status": "Filled", "filled": True, "avg_fill_price": 101.0,
                    "filled_quantity": 1.0, "fee": 0.0}

    t2._settle_held(A(), [order_row], "2026-12-22")
    rows = [order_row] + [json.loads(x) for x in (world / "live_orders.jsonl").read_text(
        encoding="utf-8").splitlines()]
    out, without = erw.live_costs(rows)
    assert out["S-1202"] == [pytest.approx(0.0)], without


def test_plant_cl1202_a_settled_continuous_fill_keeps_its_delayed_grade(world):
    order_row = {"as_of": "2026-12-21", "strategy_id": "S-1202", "side": "buy",
                 "order": {"session": "CONTINUOUS", "client_order_id": "c2", "venue": "ibkr"},
                 "result": {"order_id": "O2"}, "reference_px": 100.0,
                 "reference_basis": "mid", "reference_grade": "DELAYED", "fill": None}

    class A:
        def get_order_status(self, oid):
            return {"status": "Filled", "filled": True, "avg_fill_price": 101.0,
                    "filled_quantity": 1.0, "fee": 0.0}

    t2._settle_held(A(), [order_row], "2026-12-22")
    rows = [order_row] + [json.loads(x) for x in (world / "live_orders.jsonl").read_text(
        encoding="utf-8").splitlines()]
    out, without = erw.live_costs(rows)
    assert out == {} and "DELAYED" in without[0][1]
