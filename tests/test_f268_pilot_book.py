"""F268 batch 3a — one live pilot book both senders read before an entry (CL-1187,
CL-1168). T2 sent a fresh BUY to every gate-passing strategy on every `--live` run,
whatever it held, and no sender capped the book at the ruled envelope (40 pilots,
GBP 1,000). Note: research/R-F268-pilot-book.md. Real journal on a tmp path; no
wall clock (S8)."""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import t2_live_run as t2  # noqa: E402
from adaptive_apex.execution.live_order_router import LiveOrderRouter  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402
from adaptive_apex.runtime import pilot_book as pb  # noqa: E402

_spec = importlib.util.spec_from_file_location("loop_bars_f268b3", REPO / "scripts" / "loop_bars.py")
lb = importlib.util.module_from_spec(_spec)
sys.modules["loop_bars_f268b3"] = lb
_spec.loader.exec_module(lb)

SID = "S-BG-1187"
SEND = dt.datetime(2026, 12, 21, 12, 0, tzinfo=dt.timezone.utc)
CAPS = {"pilot_notional_gbp": 25.0, "max_concurrent_pilots": 40.0,
        "pilot_capital_ceiling_gbp": 1000.0}


class Venue:
    def __init__(self):
        self.sent = []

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
    return tmp_path


# F28 / CL-1085 (2026-12-23, A9): a live bar-loop ENTRY now needs the bar loop's live stop switch ON and a
# stop rule (R-CL1085-1 A1 + F1, ledger addendum 1911). These worlds test other gates, so the switch reads
# ON here and each READY strategy declares a stop; the gate itself is tested in tests/test_cl1085_live_stops.py.
import pytest as _pytest_cl1085  # noqa: E402


@_pytest_cl1085.fixture(autouse=True)
def _cl1085_live_stop_switch_on(monkeypatch):
    from adaptive_apex.runtime import live_stops
    monkeypatch.setattr(live_stops, "read_switch",
                        lambda sender, path=None: live_stops.Switch(sender, True, "test: ON"))


def _j(path, run="r0"):
    return oel.OrderEventLog(str(path / "events.jsonl"), clock=lambda: SEND.timestamp(),
                             run_id=run)


def _t2_send(v, path, sid=SID, run="r1"):
    return t2._live_order_held(lambda a, c: v, LiveOrderRouter, "kraken", "BTC-USD.CC", 25.0,
                               sid, SEND.date().isoformat(), send_time=SEND,
                               journal=_j(path, run))


def _pilot(j, sid, cid, *, side="BUY", sender="t2_live_run", fill=None, status=None,
           ack=True, notional=25.0):
    j.append("SUBMIT_INTENT", client_order_id=cid, strategy_id=sid, side=side, sender=sender,
             symbol="BTC-USD.CC", venue="kraken",
             **({"notional_gbp": notional} if notional is not None else {}))
    if ack:
        j.append("SUBMIT_ACK", client_order_id=cid, venue_order_id="O" + cid, sender=sender)
    if status is not None:
        j.append("ORDER_STATUS", client_order_id=cid, status=status,
                 filled_quantity=fill or 0.0, sender=sender, strategy_id=sid)


def _rows(path):
    return oel.read(str(path / "events.jsonl")).rows


# ------------------------------------------------------------------ CL-1187

def test_plant_cl1187_a_filled_t2_pilot_stops_the_next_t2_buy(world):
    _pilot(_j(world), SID, "c1", status="FILLED", fill=0.0003)
    v = Venue()
    st = _t2_send(v, world)
    assert v.sent == [], "a second BUY went out for a strategy holding a pilot"
    assert st["state"] == "REFUSED" and "CL-1187" in st["why"]


def test_plant_cl1187_an_acknowledged_working_pilot_stops_the_next_buy(world):
    _pilot(_j(world), SID, "c1")                       # ACK, no end on record
    v = Venue()
    st = _t2_send(v, world)
    assert v.sent == [] and "CL-1187" in st["why"]


def test_plant_cl1187_a_pilot_the_bar_loop_holds_stops_a_t2_buy(world):
    _pilot(_j(world), SID, "b1", sender="bar_loop", status="CLOSED", fill=0.0003,
           notional=None)
    v = Venue()
    st = _t2_send(v, world)
    assert v.sent == [] and "CL-1187" in st["why"]


def test_twin_cl1187_an_empty_book_sends(world):
    v = Venue()
    st = _t2_send(v, world)
    assert st["state"] == "LIVE_ORDER_SUBMITTED" and len(v.sent) == 1


def test_twin_cl1187_a_pilot_ended_unfilled_or_refused_frees_its_strategy(world):
    j = _j(world)
    _pilot(j, SID, "c1", status="CANCELED", fill=0.0)
    j.append("SUBMIT_INTENT", client_order_id="c2", strategy_id=SID, side="BUY",
             sender="t2_live_run")
    j.append("SUBMIT_REFUSED", client_order_id="c2", sender="t2_live_run")
    v = Venue()
    assert _t2_send(v, world)["state"] == "LIVE_ORDER_SUBMITTED"


def test_twin_cl1187_a_filled_exit_after_the_entry_closes_the_pilot():
    rows = []
    seq = [0]

    def add(kind, **f):
        seq[0] += 1
        rows.append(dict(f, kind=kind, seq=seq[0]))
    add("SUBMIT_INTENT", client_order_id="e", strategy_id=SID, side="BUY")
    add("ORDER_STATUS", client_order_id="e", status="FILLED", filled_quantity=1.0)
    assert SID in pb.open_pilots(rows)
    add("SUBMIT_INTENT", client_order_id="x", strategy_id=SID, side="SELL")
    add("ORDER_STATUS", client_order_id="x", status="FILLED", filled_quantity=1.0)
    assert SID not in pb.open_pilots(rows)


# ------------------------------------------------------------------ CL-1168

def test_plant_cl1168_forty_open_pilots_stop_a_forty_first(world):
    j = _j(world)
    for k in range(40):
        _pilot(j, f"S-{k:03d}", f"c{k}", status="FILLED", fill=0.001)
    v = Venue()
    st = _t2_send(v, world)
    assert v.sent == [] and "CL-1168" in st["why"] and "40" in st["why"]


def test_plant_cl1168_the_gbp_ceiling_stops_the_next_pilot(world):
    j = _j(world)
    for k in range(10):
        _pilot(j, f"S-{k:03d}", f"c{k}", status="FILLED", fill=0.001, notional=99.0)
    v = Venue()
    st = _t2_send(v, world)                            # 990 + 25 > 1000
    assert v.sent == [] and "CL-1168" in st["why"] and "1000.00" in st["why"]


def test_twin_cl1168_thirty_nine_open_pilots_admit_the_fortieth(world):
    j = _j(world)
    for k in range(39):
        _pilot(j, f"S-{k:03d}", f"c{k}", status="FILLED", fill=0.001)
    v = Venue()
    assert _t2_send(v, world)["state"] == "LIVE_ORDER_SUBMITTED"


def test_plant_cl1168_an_unreadable_envelope_sends_nothing(world, monkeypatch):
    monkeypatch.setattr(t2, "ENVELOPE", world / "missing.json")
    v = Venue()
    st = _t2_send(v, world)
    assert v.sent == [] and st["state"] == "REFUSED" and "envelope" in st["why"]


# ------------------------------------------------------------------ the bar loop

KEY = "S-BAR|BTC-USD.CC"
READY = {"status": {"S-BAR": {"state": "READY_AWAITING_LIVE_FLAG", "stop_bps": 200.0,
                              "dry_order": {"notional_gbp": 25.0}}}}


def _dec(target):
    return {"module": "shadow_decision", "strategy_id": KEY, "decision": target,
            "venue": "kraken", "symbol": "BTC-USD.CC", "decided": SEND.isoformat(),
            "bar_close": SEND.isoformat(), "broker_close": 70000.0}


def _bar_step(state, target, book):
    sent = []
    rows = lb.order_step(REPO, [_dec(target)], state, live_act=True, t2_status=READY,
                         kill_switch={"enabled": True}, live_root_verdict={"ok": True},
                         send=lambda p: sent.append(p) or [], book=book)
    return rows, sent


def _book_from(rows):
    return lambda sid, n, also: pb.refusal(rows, sid, caps=CAPS, notional_gbp=n or 25.0,
                                           also_open=also)


def test_plant_cl1168_the_bar_loop_entry_is_held_with_forty_pilots_open(tmp_path):
    j = _j(tmp_path)
    for k in range(40):
        _pilot(j, f"S-{k:03d}", f"c{k}", status="FILLED", fill=0.001)
    rows, sent = _bar_step({}, 1, _book_from(_rows(tmp_path)))
    held = [r for r in rows if r.get("module") == "order"]
    assert sent == [] and held[0]["state"] == "HELD"
    assert any("CL-1168" in x for x in held[0]["reasons"])


def test_plant_cl1187_the_bar_loop_entry_is_held_when_t2_holds_the_strategy(tmp_path):
    _pilot(_j(tmp_path), "S-BAR", "t1", status="FILLED", fill=0.001)
    rows, sent = _bar_step({}, 1, _book_from(_rows(tmp_path)))
    held = [r for r in rows if r.get("module") == "order"]
    assert sent == [] and any("CL-1187" in x for x in held[0]["reasons"])


def test_twin_the_bar_loop_exit_is_never_capped(tmp_path):
    j = _j(tmp_path)
    for k in range(40):
        _pilot(j, f"S-{k:03d}", f"c{k}", status="FILLED", fill=0.001)
    st = {"position": {KEY: 1}, "live_qty": {KEY: 0.0003}}
    rows, sent = _bar_step(st, 0, _book_from(_rows(tmp_path)))
    assert len(sent) == 1, "an exit was held by the entry cap"
