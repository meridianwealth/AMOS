"""F268 / CL-1118, CL-1260 — both live senders sized a pilot as GBP notional over a
price quoted in the venue's own unit, with no currency or pence conversion and no
lot rounding: a pence-quoted LSE order was 1/100 of the pilot and a USD order
about 0.8 of it. Note: research/R-F268-pilot-quantity.md.
No network, no wall clock (S8)."""
from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import t2_live_run as t2  # noqa: E402
from adaptive_apex.execution.live_order_router import LiveOrderRouter  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402

SEND = dt.datetime(2026, 12, 22, 15, 0, tzinfo=dt.timezone.utc)
DAY = SEND.date().isoformat()
NOTIONAL = 25.0
GBPUSD = 1.30


def _fx_cache(d: pathlib.Path, gbpusd=GBPUSD, day="2026-12-19") -> pathlib.Path:
    d.mkdir(parents=True, exist_ok=True)
    (d / "GBPUSD_FOREX_daily.csv").write_text(f"date,close\n{day},{gbpusd}\n", encoding="utf-8")
    return d


class Venue:
    """A venue with an account that covers every order; `quote` is its last trade,
    in its own price unit. `increments` is what a Kraken-shaped adapter declares."""

    def __init__(self, quote, kind="kraken", increments=None):
        self.quote, self.kind, self.sent = float(quote), kind, []
        if increments is not None:
            self.volume_increments = lambda vsym: increments

    def connect(self):
        return {"ok": True}

    def get_latest_market_event(self, symbol):
        q = self.quote
        return {"price": q, "last": q, "bid": q * 0.9999, "ask": q * 1.0001}

    def get_account_snapshot(self):
        if self.kind == "kraken":
            return {"venue": "kraken", "balances": {"ZUSD": 1e9, "XXBT": 0.0},
                    "held": {"ZUSD": 0.0}, "basis": "BalanceEx"}
        return {"equity": 1e9, "cash": 1e9, "currency": "GBP"}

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
    monkeypatch.setattr(t2, "CACHE_DIR", _fx_cache(tmp_path / "cache"))
    monkeypatch.setattr(t2, "_await_fill", lambda a, r: (None, "not waited"))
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


def _t2(world, v, venue, instrument):
    j = oel.OrderEventLog(str(world / "events.jsonl"), clock=lambda: SEND.timestamp(), run_id="r")
    st = t2._live_order_held(lambda a, c: v, LiveOrderRouter, venue, instrument, NOTIONAL,
                             "S-1118", DAY, send_time=SEND, journal=j)
    return st, j


# ---------------------------------------------------------------- T2 (CL-1118)

def test_plant_cl1118_t2_a_pence_quoted_line_is_sized_in_pence(world):
    v = Venue(7650.0, kind="ibkr")                       # SGLN at 7,650p: GBP 76.50
    st, _ = _t2(world, v, "ibkr", "SGLN.LSE")
    assert st["state"] == "LIVE_ORDER_SUBMITTED", st
    assert v.sent[0]["quantity"] == pytest.approx(NOTIONAL * 100.0 / 7650.0)   # not 25 / 7650


def test_plant_cl1118_t2_a_usd_line_is_sized_at_the_cached_cross(world):
    v = Venue(418.96, kind="ibkr")
    st, _ = _t2(world, v, "ibkr", "AMD.US")
    assert st["state"] == "LIVE_ORDER_SUBMITTED", st
    assert v.sent[0]["quantity"] == pytest.approx(NOTIONAL * GBPUSD / 418.96)


def test_plant_cl1118_t2_an_undeclared_gbp_listing_is_refused(world):
    v = Venue(7269.0, kind="ibkr")                       # DPLM.LSE: pence or pounds?
    st, _ = _t2(world, v, "ibkr", "DPLM.LSE")
    assert st["state"] == "REFUSED" and "CL-1118" in st["why"] and "minor unit" in st["why"], st
    assert v.sent == []


def test_plant_cl1118_t2_no_cached_cross_is_refused(world):
    v = Venue(48.31, kind="ibkr")
    st, _ = _t2(world, v, "ibkr", "1308.HK")
    assert st["state"] == "REFUSED" and "no GBP rate for HKD" in st["why"], st
    assert v.sent == []


def test_plant_cl1118_t2_kraken_rounds_down_to_its_declared_lot(world):
    v = Venue(77832.0, increments={"lot_decimals": 5, "lot_multiplier": 1,
                                   "ordermin": "0.00005", "costmin": "0.5"})
    st, _ = _t2(world, v, "kraken", "BTC-USD.CC")
    assert st["state"] == "LIVE_ORDER_SUBMITTED", st
    raw = NOTIONAL * GBPUSD / 77832.0
    assert v.sent[0]["quantity"] == pytest.approx(math.floor(raw * 1e5) / 1e5)
    assert v.sent[0]["quantity"] <= raw


def test_plant_cl1118_t2_below_the_venue_minimum_is_skipped_not_inflated(world):
    v = Venue(77832.0, increments={"lot_decimals": 8, "lot_multiplier": 1,
                                   "ordermin": "0.001", "costmin": "0.5"})   # 0.001 BTC > pilot
    st, _ = _t2(world, v, "kraken", "BTC-USD.CC")
    assert st["state"] == "REFUSED" and "BELOW_VENUE_MINIMUM" in st["why"], st
    assert v.sent == []


def test_plant_cl1118_t2_journals_the_figures_the_size_stands_on(world):
    v = Venue(418.96, kind="ibkr")
    st, j = _t2(world, v, "ibkr", "AMD.US")
    intent = [r for r in oel.read(j.path).rows if r.get("kind") == "SUBMIT_INTENT"][-1]
    s = intent.get("sizing") or {}
    assert s.get("currency") == "USD" and s.get("fx_as_of") == "2026-12-19", s
    assert s.get("fx_age_days") == 3 and s.get("price_units") == 1.0, s


def test_twin_cl1118_t2_a_usd_pair_at_parity_sizes_as_before(world, monkeypatch):
    monkeypatch.setattr(t2, "CACHE_DIR", _fx_cache(world / "par", gbpusd=1.0))
    v = Venue(70000.0)
    st, _ = _t2(world, v, "kraken", "BTC-USD.CC")
    assert st["state"] == "LIVE_ORDER_SUBMITTED", st
    assert v.sent[0]["quantity"] == pytest.approx(NOTIONAL / 70000.0)


def test_plant_cl1118_the_cash_check_sees_the_cost_in_the_cash_currency():
    from adaptive_apex.runtime.pilot_quantity import pilot_quantity
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        q = pilot_quantity(instrument="AMD.US", venue="ibkr", notional_gbp=NOTIONAL, price=418.96,
                           decision_day=DAY, cache_dir=_fx_cache(pathlib.Path(d)))
        k = pilot_quantity(instrument="BTC-USD.CC", venue="kraken", notional_gbp=NOTIONAL,
                           price=70000.0, decision_day=DAY, cache_dir=pathlib.Path(d))
    assert q.quantity * q.cash_price == pytest.approx(NOTIONAL)            # GBP cash
    assert k.quantity * k.cash_price == pytest.approx(NOTIONAL * GBPUSD)   # USD balance


# ---------------------------------------------------------- bar loop (CL-1260)

def _bar(tmp_path, monkeypatch, v, symbol, venue, px):
    import loop_bars as lb
    from adaptive_apex.execution import live_factory
    from adaptive_apex.runtime import account_lock, bar_orders as bo, money_path

    sent = []

    class Lock:
        def __init__(self, *a, **k):
            pass

        def acquire(self, **k):
            return None

        def release(self):
            return None

    monkeypatch.setattr(lb, "CACHE_DIR", _fx_cache(tmp_path / "cache"), raising=False)
    monkeypatch.setattr(money_path, "live_root_verdict", lambda *a, **k: {"ok": True})
    monkeypatch.setattr(money_path, "paths", lambda *a, **k: type(
        "P", (), {"lock_dir": tmp_path, "journal": tmp_path / "events.jsonl"})())
    monkeypatch.setattr(account_lock, "AccountLock", Lock)
    monkeypatch.setattr(live_factory, "build_configured_adapter", lambda name, config=None, **k: v)
    monkeypatch.setattr(bo, "send_all_then_poll", lambda reqs, *a, **k: sent.extend(reqs) or [])
    from adaptive_apex.execution import order_session       # the session is not under test here
    _res = order_session.resolve
    monkeypatch.setattr(order_session, "resolve", lambda s, vn, t: _res("BTC-USD.CC", "kraken", t))
    it = bo.Intent(strategy_id=f"S-B|{symbol}", symbol=symbol, venue=venue,
                   kind=bo.ENTRY, bar_close=SEND, decided=SEND)
    rows = lb._live_sender(lambda sid: px, clock_epoch=lambda: SEND.timestamp())([(it, NOTIONAL)])
    return sent, rows


def test_plant_cl1260_the_bar_loop_sizes_a_pence_line_in_pence(tmp_path, monkeypatch):
    sent, rows = _bar(tmp_path, monkeypatch, Venue(7650.0, kind="ibkr"), "SGLN.LSE", "ibkr", 7650.0)
    assert len(sent) == 1, rows
    assert sent[0][1]["quantity"] == pytest.approx(NOTIONAL * 100.0 / 7650.0)


def test_plant_cl1260_the_bar_loop_sizes_a_usd_line_at_the_cross(tmp_path, monkeypatch):
    sent, rows = _bar(tmp_path, monkeypatch, Venue(418.96, kind="ibkr"), "AMD.US", "ibkr", 418.96)
    assert len(sent) == 1, rows
    assert sent[0][1]["quantity"] == pytest.approx(NOTIONAL * GBPUSD / 418.96)
    assert (sent[0][1].get("sizing") or {}).get("fx_pair") == "USD/GBP"


def test_plant_cl1260_the_bar_loop_refuses_an_undeclared_pence_line(tmp_path, monkeypatch):
    sent, rows = _bar(tmp_path, monkeypatch, Venue(7269.0, kind="ibkr"), "DPLM.LSE", "ibkr", 7269.0)
    assert sent == []
    assert any("CL-1118" in " ".join(r.get("reasons") or []) for r in rows), rows


def test_twin_cl1260_the_bar_loop_at_parity_sizes_as_before(tmp_path, monkeypatch):
    import loop_bars as lb
    real = _fx_cache
    monkeypatch.setitem(globals(), "_fx_cache", lambda d, **k: real(d, gbpusd=1.0))
    sent, rows = _bar(tmp_path, monkeypatch, Venue(70000.0), "BTC-USD.CC", "kraken", 70000.0)
    assert len(sent) == 1, rows
    assert sent[0][1]["quantity"] == pytest.approx(NOTIONAL / 70000.0)


# ------------------------------------------------- the Kraken adapter's reading

def test_plant_cl1118_kraken_declares_its_volume_increments():
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    a = LiveKrakenAdapter.__new__(LiveKrakenAdapter)
    a._to_kraken_pair = lambda s: "XXBTZUSD"
    a._public_request = lambda path: {"XXBTZUSD": {"lot_decimals": 8, "lot_multiplier": 1,
                                                   "ordermin": "0.00005", "costmin": "0.5"}}
    got = a.volume_increments("BTC-USD")
    assert got == {"lot_decimals": 8, "lot_multiplier": 1, "ordermin": "0.00005", "costmin": "0.5"}
    a._public_request = lambda path: {"XXBTZUSD": {"ordermin": "0.00005"}}
    assert a.volume_increments("BTC-USD") is None       # missing is not zero decimals


def test_twin_cl1118_an_fx_cross_in_a_minor_unit_currency_is_sized_in_its_major_unit(tmp_path):
    """A rate is quoted in the major unit: CHFZAR is rand per franc, never cents."""
    from adaptive_apex.runtime.pilot_quantity import pilot_quantity
    d = _fx_cache(tmp_path)
    (d / "ZARUSD_FOREX_daily.csv").write_text("date,close\n2026-12-19,0.055\n", encoding="utf-8")
    q = pilot_quantity(instrument="CHFZAR.FOREX", venue="ibkr", notional_gbp=NOTIONAL,
                       price=22.5, decision_day=DAY, cache_dir=d)
    assert q.refused is None, q.refused
    assert q.record["price_units"] == 1.0 and q.record["currency"] == "ZAR"
    assert q.quantity == pytest.approx(NOTIONAL / (0.055 / GBPUSD) / 22.5)
