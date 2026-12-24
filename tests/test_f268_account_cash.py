"""F268 / CL-1501 — no order path read the account's cash or holdings before a
send: `t2_live_gate.net_book_check` (T-R9) had no caller, so an entry within the
pilot envelope's caps was sent whatever the account could pay for, and the
venue's funds refusal was the only bound. Note: research/R-F268-account-cash.md.
No network, no wall clock (S8)."""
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

SEND = dt.datetime(2026, 12, 22, 15, 0, tzinfo=dt.timezone.utc)
NOTIONAL = 25.0
PX = 70000.0


class Venue:
    """A Kraken-shaped venue with an account."""

    def __init__(self, zusd=1000.0, held=0.0, unreadable=False, positions=()):
        self.zusd, self.held, self.unreadable = zusd, held, unreadable
        self.positions, self.sent = list(positions), []

    def connect(self):
        return {"ok": True}

    def get_latest_market_event(self, symbol):
        return {"price": PX, "bid": PX - 5, "ask": PX + 5}

    def get_account_snapshot(self):
        if self.unreadable:
            raise RuntimeError("EAPI:Invalid nonce")
        return {"venue": "kraken", "balances": {"ZUSD": self.zusd, "XXBT": 0.0},
                "held": {"ZUSD": self.held}, "basis": "BalanceEx"}

    def get_open_positions(self):
        return list(self.positions)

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
    env.write_text(json.dumps({"pilot_notional_gbp": NOTIONAL, "max_concurrent_pilots": 40,
                               "pilot_capital_ceiling_gbp": 1000.0}), encoding="utf-8")
    monkeypatch.setattr(t2, "ENVELOPE", env)
    from adaptive_apex.execution import auction_capacity, order_session
    monkeypatch.setattr(auction_capacity, "resolve", lambda inst, venue, t, n:
                        order_session.resolve("BTC-USD.CC", "kraken", t))
    return tmp_path


def _send(world, v):
    j = oel.OrderEventLog(str(world / "events.jsonl"), clock=lambda: SEND.timestamp(), run_id="r")
    return t2._live_order_held(lambda a, c: v, LiveOrderRouter, "kraken", "BTC-USD.CC", NOTIONAL,
                               "S-1501", SEND.date().isoformat(), send_time=SEND, journal=j)


def test_plant_cl1501_t2_refuses_an_entry_the_account_cannot_pay_for(world):
    v = Venue(zusd=10.0)
    st = _send(world, v)
    assert st["state"] == "REFUSED" and "CL-1501" in st["why"], st
    assert v.sent == []


def test_plant_cl1501_cash_held_by_working_orders_is_not_available(world):
    v = Venue(zusd=30.0, held=10.0)          # 20 available against a 25 cost
    st = _send(world, v)
    assert st["state"] == "REFUSED" and "CL-1501" in st["why"], st


def test_plant_cl1501_an_unreadable_account_refuses_by_name(world):
    v = Venue(unreadable=True)
    st = _send(world, v)
    assert st["state"] == "REFUSED" and "could not be read" in st["why"], st
    assert v.sent == []


def test_twin_cl1501_an_entry_the_account_can_pay_for_is_sent(world):
    v = Venue(zusd=1000.0)
    st = _send(world, v)
    assert st["state"] == "LIVE_ORDER_SUBMITTED", st
    assert len(v.sent) == 1


def test_plant_cl1501_a_batch_cannot_together_spend_what_one_sees():
    from adaptive_apex.runtime.account_cash import entry_refusals
    v = Venue(zusd=1000.0)
    out = entry_refusals(v, "kraken", [("a", "BTC-USD", 600.0 / PX, PX),
                                       ("b", "BTC-USD", 600.0 / PX, PX)])
    assert "a" not in out and "CL-1501" in out["b"]


def test_plant_cl1501_ibkr_reads_totalcashvalue_and_refuses_beyond_it():
    from adaptive_apex.runtime.account_cash import entry_refusals

    class Ib:
        def get_account_snapshot(self):
            return {"equity": 500.0, "cash": 20.0, "currency": "GBP"}

        def get_open_positions(self):
            return []

    out = entry_refusals(Ib(), "ibkr", [("x", "ISUS", 25.0 / 7650.0, 7650.0)])
    assert "CL-1501" in out["x"] and "totalcashvalue" in out["x"]


def test_plant_cl1501_ibkr_with_no_cash_figure_refuses():
    from adaptive_apex.runtime.account_cash import entry_refusals

    class Ib:
        def get_account_snapshot(self):
            return {"equity": None, "cash": None, "currency": None}

        def get_open_positions(self):
            return []

    out = entry_refusals(Ib(), "ibkr", [("x", "ISUS", 1.0, 1.0)])
    assert "no entry is sent unbounded" in out["x"]


def test_plant_cl1501_the_bar_loop_refuses_an_entry_beyond_cash(tmp_path, monkeypatch):
    import loop_bars as lb
    from adaptive_apex.execution import live_factory
    from adaptive_apex.runtime import account_lock, bar_orders as bo, money_path

    sent = []
    v = Venue(zusd=10.0)

    class Lock:
        def __init__(self, *a, **k):
            pass

        def acquire(self, **k):
            return None

        def release(self):
            return None

    monkeypatch.setattr(money_path, "live_root_verdict", lambda *a, **k: {"ok": True})
    monkeypatch.setattr(money_path, "paths", lambda *a, **k: type(
        "P", (), {"lock_dir": tmp_path, "journal": tmp_path / "events.jsonl"})())
    monkeypatch.setattr(account_lock, "AccountLock", Lock)
    # Dated note, 2026-12-24 (F268 / CL-1260; session A3): the bar loop now sizes at the cached
    # GBP cross; this world is given GBPUSD at parity, so its quantities are unchanged.
    _fx = tmp_path / "fx_cache_cl1260"
    _fx.mkdir(exist_ok=True)
    (_fx / "GBPUSD_FOREX_daily.csv").write_text("date,close\n2020-01-01,1.0\n", encoding="utf-8")
    monkeypatch.setattr(lb, "CACHE_DIR", _fx, raising=False)
    monkeypatch.setattr(live_factory, "build_configured_adapter", lambda name, config=None, **k: v)
    monkeypatch.setattr(bo, "send_all_then_poll",
                        lambda reqs, *a, **k: sent.extend(reqs) or [])
    it = bo.Intent(strategy_id="S-B|BTC-USD.CC", symbol="BTC-USD.CC", venue="kraken",
                   kind=bo.ENTRY, bar_close=SEND, decided=SEND)
    rows = lb._live_sender(lambda sid: PX, clock_epoch=lambda: SEND.timestamp())([(it, NOTIONAL)])
    assert sent == []
    assert any("CL-1501" in " ".join(r.get("reasons") or []) for r in rows), rows


def test_twin_cl1501_the_bar_loop_sends_what_cash_covers(tmp_path, monkeypatch):
    import loop_bars as lb
    from adaptive_apex.execution import live_factory
    from adaptive_apex.runtime import account_lock, bar_orders as bo, money_path

    sent = []
    v = Venue(zusd=1000.0)

    class Lock:
        def __init__(self, *a, **k):
            pass

        def acquire(self, **k):
            return None

        def release(self):
            return None

    monkeypatch.setattr(money_path, "live_root_verdict", lambda *a, **k: {"ok": True})
    monkeypatch.setattr(money_path, "paths", lambda *a, **k: type(
        "P", (), {"lock_dir": tmp_path, "journal": tmp_path / "events.jsonl"})())
    monkeypatch.setattr(account_lock, "AccountLock", Lock)
    # Dated note, 2026-12-24 (F268 / CL-1260; session A3): the bar loop now sizes at the cached
    # GBP cross; this world is given GBPUSD at parity, so its quantities are unchanged.
    _fx = tmp_path / "fx_cache_cl1260"
    _fx.mkdir(exist_ok=True)
    (_fx / "GBPUSD_FOREX_daily.csv").write_text("date,close\n2020-01-01,1.0\n", encoding="utf-8")
    monkeypatch.setattr(lb, "CACHE_DIR", _fx, raising=False)
    monkeypatch.setattr(live_factory, "build_configured_adapter", lambda name, config=None, **k: v)
    monkeypatch.setattr(bo, "send_all_then_poll",
                        lambda reqs, *a, **k: sent.extend(reqs) or [])
    it = bo.Intent(strategy_id="S-B|BTC-USD.CC", symbol="BTC-USD.CC", venue="kraken",
                   kind=bo.ENTRY, bar_close=SEND, decided=SEND)
    lb._live_sender(lambda sid: PX, clock_epoch=lambda: SEND.timestamp())([(it, NOTIONAL)])
    assert len(sent) == 1
