"""F28 / CL-1085: the ruled live stop, wired (R-CL1085-1, ledger addendum 1911, "okay accepted").

Each PLANT is the fault the build closes, and fails on the code before it (research/data/R-CL1085/
plants_on_head_*.txt); each TWIN is the same path healthy. Parts: A3+A1 the switch, F1 no stop rule,
G the trigger per class, H1 the level, I the size, B2 the cancel paths spare the stop, C2 the venue
answers a restart, E1 the operator door, and the gate's owed plant at exactly the budget.
"""
from __future__ import annotations

import datetime as dt
import math
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.runtime import exit_plan, live_stops  # noqa: E402
from adaptive_apex.runtime.live_order_state import LiveOrder  # noqa: E402

SYMBOL = "BTC-USD"
ON = live_stops.Switch(live_stops.LIVE_BOT, True, "test: ON, validated by journal row X")


# ------------------------------------------------------------------ A3 + A1: the switch

def test_plant_the_shipped_switch_reads_off_for_every_sender_and_refuses_every_live_entry():
    for sender in live_stops.SENDERS:
        sw = live_stops.read_switch(sender)
        assert sw.on is False, sender
        ok, why = live_stops.entry_gate(sender, 150.0)
        assert not ok and "OFF" in why, (sender, why)


def test_twin_on_needs_enabled_and_a_named_validation(tmp_path):
    p = tmp_path / "s.yaml"
    p.write_text("senders:\n  live_bot: {enabled: true, validated_by: 'journal VENUE_GUARD stop_validate abc'}\n"
                 "  t2: {enabled: true, validated_by: null}\n  bar_loop: {enabled: 'yes'}\n", encoding="utf-8")
    assert live_stops.read_switch("live_bot", p).on is True
    assert live_stops.read_switch("t2", p).on is False            # no validate-only send named
    assert live_stops.read_switch("bar_loop", p).on is False      # not the literal true
    (tmp_path / "bad.yaml").write_text(": : :", encoding="utf-8")
    assert live_stops.read_switch("live_bot", tmp_path / "bad.yaml").on is False
    assert live_stops.read_switch("nobody", p).on is False


@pytest.mark.parametrize("stop", [None, 0.0, -5.0, float("nan"), float("inf"), "x"])
def test_plant_f1_no_stop_rule_no_live_entry_even_with_the_switch_on(stop):
    ok, why = live_stops.entry_gate(live_stops.LIVE_BOT, stop, switch=ON)
    assert not ok and "no stop rule" in why


def test_twin_f1_a_positive_stop_rule_passes():
    assert live_stops.entry_gate(live_stops.LIVE_BOT, 113.0, switch=ON)[0] is True


# ------------------------------------------------------------------ G, H1, I

def test_i3_crypto_widens_the_stop_and_cuts_the_size_at_equal_risk():
    p = live_stops.plan_stop(live_stops.CRYPTO, 100.0)
    assert (p.sizing, p.stop_bps, p.size_factor) == ("I3", 200.0, 0.5)
    assert math.isclose(p.stop_bps * p.size_factor, 100.0)


@pytest.mark.parametrize("cls,g", [(live_stops.EQUITY, 343.0), (live_stops.FX, 832.0)])
def test_i2_equities_and_fx_size_for_the_measured_gap(cls, g):
    p = live_stops.plan_stop(cls, 200.0)
    assert p.sizing == "I2" and p.stop_bps == 200.0
    assert math.isclose(p.size_factor, 200.0 / (200.0 + g))
    # the loss at the stop plus a p95 gap stays inside the budget the strategy's own stop sized for
    assert (p.stop_bps + g) * p.size_factor <= 200.0 + 1e-9


def test_h1_the_level_is_the_plans_distance_from_our_fill():
    assert math.isclose(live_stops.stop_level(50000.0, 200.0), 49000.0)


def test_g_the_trigger_per_class():
    k = live_stops.stop_order_request(asset_class="crypto", symbol=SYMBOL, venue="kraken", quantity=0.001,
                                      stop_price=49000.0, client_order_id="c1")
    assert (k["order_type"], k["trigger"], k["tif"], k["side"], k["role"]) == (
        "STOP", "index", "GTC", "SELL", live_stops.ROLE_PROTECTIVE)
    e = live_stops.stop_order_request(asset_class="equity", symbol="AAPL", venue="ibkr", quantity=3,
                                      stop_price=190.0, client_order_id="c2")
    assert "trigger" not in e                                   # IBKR's default is the ruling
    with pytest.raises(ValueError):
        live_stops.stop_order_request(asset_class="crypto", symbol=SYMBOL, venue="ibkr", quantity=1,
                                      stop_price=1.0, client_order_id="c3")


# ------------------------------------------------------------------ the adapters

class _Kraken:
    @staticmethod
    def make():
        from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter

        class _K(LiveKrakenAdapter):
            def __init__(self):
                super().__init__({"api_key": "k", "api_secret": "a2V5"})
                self.calls = []

            def _private_request(self, path, data=None):
                self.calls.append((path, dict(data or {})))
                return {"txid": ["OSTOP1"]}

            def _public_request(self, path):
                return {"XXBTZUSD": {"pair_decimals": 1}}
        return _K()


def _stop_req(**over):
    r = {"symbol": SYMBOL, "side": "SELL", "order_type": "STOP", "quantity": 0.0005,
         "stop_price": 49000.07, "trigger": "index", "tif": "GTC", "client_order_id": "c" * 32}
    r.update(over)
    return r


def test_twin_kraken_sends_a_stop_loss_on_the_index_trigger_floored_to_the_tick():
    a = _Kraken.make()
    a.submit_order(_stop_req())
    (_, payload), = a.calls
    assert payload["ordertype"] == "stop-loss" and payload["trigger"] == "index"
    assert payload["price"] == "49000.0" and payload["timeinforce"] == "GTC" and payload["type"] == "sell"


@pytest.mark.parametrize("over", [{"side": "BUY"}, {"trigger": None}, {"trigger": "mark"},
                                  {"tif": "IOC"}, {"tif": None}, {"stop_price": 0}, {"price": 1.0}])
def test_plant_kraken_refuses_a_malformed_stop_and_sends_nothing(over):
    a = _Kraken.make()
    with pytest.raises(ValueError):
        a.submit_order(_stop_req(**over))
    assert a.calls == []


def _ibkr(sent):
    from adaptive_apex.connectors.ibkr_adapter import IBKRConfig
    from adaptive_apex.connectors.ibkr_state_provider import IBKRStateConfig
    from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter
    a = LiveIBKRAdapter(IBKRConfig(gateway_url="https://localhost:5000"),
                        IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123"),
                        {"AAPL": "265598"})
    a.market.place_order = lambda account_id, order: sent.append(order) or [{"order_id": "9"}]
    a._resolve_order_confirmations = lambda resp: resp
    return a


def test_twin_ibkr_sends_stp_with_its_price_and_no_trigger_method():
    sent = []
    _ibkr(sent).submit_order({"symbol": "AAPL", "side": "SELL", "order_type": "STOP", "quantity": 3,
                              "stop_price": 190.0, "tif": "GTC"})
    o = sent[0]["orders"][0]
    assert (o["orderType"], o["price"], o["tif"]) == ("STP", 190.0, "GTC")
    assert not any("trigger" in k.lower() for k in o)


@pytest.mark.parametrize("over", [{"side": "BUY"}, {"tif": "DAY"}, {"stop_price": None}])
def test_plant_ibkr_refuses_a_malformed_stop_and_sends_nothing(over):
    sent = []
    req = {"symbol": "AAPL", "side": "SELL", "order_type": "STOP", "quantity": 3, "stop_price": 190.0,
           "tif": "GTC"}
    req.update(over)
    with pytest.raises(ValueError):
        _ibkr(sent).submit_order(req)
    assert sent == []


# ------------------------------------------------------------------ B2: the cancel paths

def test_plant_b2_the_cancel_everything_path_spares_the_protective_stop():
    from adaptive_apex.runtime.tradeability import orders_to_cancel
    stop = LiveOrder("S1", SYMBOL, "kraken", "SELL", 0.001, "WORKING", "1", role=live_stops.ROLE_PROTECTIVE)
    entry = LiveOrder("E1", SYMBOL, "kraken", "BUY", 0.001, "WORKING", "1")
    assert [v.order_id for v in orders_to_cancel([stop, entry], SYMBOL, "halt")] == ["E1"]
    restored = {"order_id": "S2", "symbol": SYMBOL, "status": "WORKING", "role": live_stops.ROLE_PROTECTIVE}
    assert orders_to_cancel([restored], SYMBOL, "halt") == []


# ------------------------------------------------------------------ LiveBot, end to end on a fake venue

class _Venue:
    is_healthy = True
    last_error = None

    def __init__(self):
        self.sent, self.cancelled, self.deadman = [], [], []
        self.status = {}
        self.by_cid = {}
        self.n = 0

    def connect(self):
        pass

    def get_latest_market_event(self, symbol):
        return dict(self.event)

    def submit_order(self, req):
        self.sent.append(dict(req))
        self.n += 1
        oid = f"O{self.n}"
        self.by_cid[req.get("client_order_id")] = oid
        return {"order_id": oid, "status": "SUBMITTED", "submitted_ts": "1"}

    def cancel_order(self, oid):
        self.cancelled.append(oid)
        return {"order_id": oid, "status": "CANCELLED"}

    def cancel_all_orders_after(self, timeout):
        self.deadman.append(timeout)

    def find_order_by_client_id(self, cid):
        return self.found.get(cid) if hasattr(self, "found") else None

    def get_open_positions(self):
        return []

    def list_open_orders(self, symbol=None):
        return []

    def get_ohlc_bars(self, symbol, interval_minutes):
        return []


class _Pipe:
    def __init__(self, stop_bps=100.0, target_bps=300.0, horizon_days=0):
        self.alpha = SimpleNamespace(stop_bps=stop_bps, target_bps=target_bps, horizon_days=horizon_days)

    def process_market_event(self, instrument, market_event):
        from adaptive_apex.runtime.kernel import KernelDecision
        return SimpleNamespace(
            symbol=market_event["symbol"], venue=market_event["venue"], status="PASS", stage="kernel",
            decision=KernelDecision(action="TRADE", reasons=("PASS",)), alpha=self.alpha,
            intent={"direction": "LONG"},
            economics=SimpleNamespace(expected_net_edge_bps=1.0, edge_to_cost=2.0,
                                      realistic_net_edge_bps=1.0, realistic_edge_to_cost=2.0))


def _bot(venue, switch=ON, pipe=None, quantity=0.001):
    from adaptive_apex.runtime.live_bot import LiveBot
    from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
    from adaptive_apex.runtime.live_position_state import LivePositionState
    from adaptive_apex.runtime.live_risk import LiveRiskManager
    return LiveBot(adapter=venue, pipeline=pipe or _Pipe(), live_risk=LiveRiskManager(live_enabled=True),
                   event_enricher=SimpleNamespace(enrich=lambda adapter, market_event: market_event),
                   recorder=SimpleNamespace(record_decision=lambda p: None),
                   lifecycle=LiveLifecycleManager(LivePositionState(symbol=SYMBOL)),
                   quantity=quantity, validate_only=False, stop_switch=switch)


INSTR = SimpleNamespace(symbol=SYMBOL)


def _event(price, ts="1000"):
    return {"symbol": SYMBOL, "venue": "kraken", "price": price, "ts": ts}


def _fill(bot, oid, qty, price, status="FILLED"):
    return bot.sync_order_into_lifecycle({"order_id": oid, "status": {
        "status": status, "filled_quantity": qty, "requested_quantity": qty, "avg_fill_price": price,
        "close_time": 1001.0}, "fills": []})


def test_plant_a_live_bot_with_the_shipped_switch_refuses_the_entry_and_sends_nothing():
    v = _Venue()
    v.event = _event(50000.0)
    bot = _bot(v, switch=None)                       # None reads config/live_stops.yaml: OFF
    r = bot.process_symbol(INSTR)
    assert r["status"] == "BLOCKED_BY_STOP_RULE" and v.sent == []


def test_plant_a_strategy_with_no_stop_rule_is_refused_with_the_switch_on():
    v = _Venue()
    v.event = _event(50000.0)
    r = _bot(v, pipe=_Pipe(stop_bps=0.0)).process_symbol(INSTR)
    assert r["status"] == "BLOCKED_BY_STOP_RULE" and "no stop rule" in r["reason"] and v.sent == []


def _opened(price=50000.0):
    v = _Venue()
    v.event = _event(price)
    bot = _bot(v)
    r = bot.process_symbol(INSTR)
    assert r["status"] == "ORDER_SUBMITTED", r
    entry = v.sent[0]
    assert math.isclose(entry["quantity"], 0.0005)               # I3: the size halved for crypto
    _fill(bot, "O1", 0.0005, price)
    return v, bot


def test_twin_e3_the_fill_books_then_sends_a_venue_stop_at_the_plans_distance():
    v, bot = _opened()
    stop = v.sent[1]
    assert stop["order_type"] == "STOP" and stop["trigger"] == "index" and stop["side"] == "SELL"
    assert math.isclose(stop["stop_price"], 50000.0 * (1 - 200.0 / 1e4))   # I3: 2 x the strategy's 100 bps
    assert math.isclose(stop["quantity"], 0.0005)
    booked = bot.order_book.get("O2")
    assert live_stops.is_protective(booked)
    assert bot.lifecycle.position.metadata["stop"]["state"] == exit_plan.RESTING


def test_plant_b2_the_dead_man_is_never_armed_and_a_halt_never_cancels_a_resting_stop():
    v, bot = _opened()
    v.deadman.clear()
    bot.venue_heartbeat()
    assert all(t == 0 for t in v.deadman)                         # disarm at most, never arm
    bot.halt_and_cancel("kill switch")
    assert v.cancelled == []
    assert bot.lifecycle.position.metadata["stop"]["state"] == exit_plan.RESTING


def test_twin_the_venue_stop_filling_closes_the_position():
    v, bot = _opened()
    r = _fill(bot, "O2", 0.0005, 49000.0)
    assert r["status"] == "STOP_FILL_APPLIED" and bot.lifecycle.position.state == "CLOSED"


def test_plant_the_strategy_exit_never_sells_over_a_resting_stop_cancel_confirm_then_sell():
    v, bot = _opened()
    v.event = _event(52000.0, ts="2000")                          # the 300 bps target is hit
    r1 = bot.process_symbol(INSTR)
    assert r1["status"] == "STOP_CANCEL_SENT" and v.cancelled == ["O2"]
    assert [s["side"] for s in v.sent] == ["BUY", "SELL"]         # no sell yet
    r2 = bot.process_symbol(INSTR)
    assert r2["status"] == "EXIT_WAITS_ON_CANCEL" and len(v.sent) == 2
    bot.sync_order_into_lifecycle({"order_id": "O2", "status": {"status": "CANCELLED",
                                                                "filled_quantity": 0.0}, "fills": []})
    r3 = bot.process_symbol(INSTR)
    assert r3["status"] == "EXIT_SUBMITTED"
    sell = v.sent[-1]
    assert sell["side"] == "SELL" and sell.get("order_type") != "STOP" and math.isclose(sell["quantity"], 0.0005)


def test_plant_a_removed_stop_is_placed_again_rather_than_believed_protecting():
    v, bot = _opened()
    bot.sync_order_into_lifecycle({"order_id": "O2", "status": {"status": "CANCELLED",
                                                                "filled_quantity": 0.0}, "fills": []})
    bot.process_symbol(INSTR)
    assert v.sent[-1]["order_type"] == "STOP" and len(v.sent) == 3


def test_plant_c2_a_restart_asks_the_venue_and_a_stop_that_filled_while_down_closes_the_position():
    v, bot = _opened()
    snap = bot.snapshot_state()
    cid = bot.lifecycle.position.metadata["stop"]["client_order_id"]
    v2 = _Venue()
    v2.event = _event(48000.0, ts="3000")
    v2.found = {cid: {"order_id": "O2", "status": "FILLED", "filled_quantity": 0.0005,
                      "avg_fill_price": 49000.0, "client_order_id": cid}}
    bot2 = _bot(v2)
    bot2.restore_state(snap)
    assert bot2.lifecycle.position.metadata["stop"]["state"] == "VERIFY"
    bot2.reconciliation_required = False
    bot2.pending_unknown.clear()
    r = bot2.process_symbol(INSTR)
    assert r["status"] == "STOP_FILL_APPLIED" and bot2.lifecycle.position.state == "CLOSED"
    assert v2.sent == []                                          # never a sell over a filled stop


def test_twin_c2_a_stop_the_venue_does_not_hold_is_placed_again_after_a_restart():
    v, bot = _opened()
    snap = bot.snapshot_state()
    v2 = _Venue()
    v2.event = _event(50500.0, ts="3000")
    v2.found = {}
    bot2 = _bot(v2)
    bot2.restore_state(snap)
    bot2.reconciliation_required = False
    bot2.pending_unknown.clear()
    bot2.process_symbol(INSTR)
    assert v2.sent and v2.sent[0]["order_type"] == "STOP"


def test_a_harness_bot_is_ungated_and_no_live_entry_point_passes_the_harness_value():
    for f in ("adaptive_apex/run_live_loop.py", "adaptive_apex/run_live_bot.py", "scripts/t2_live_run.py",
              "scripts/loop_bars.py"):
        assert "HARNESS_UNGATED" not in (REPO / f).read_text(encoding="utf-8"), f


# ------------------------------------------------------------------ the bar loop's preflight

def _intent(kind):
    from adaptive_apex.runtime import bar_orders as bo
    t = dt.datetime(2026, 12, 23, tzinfo=dt.timezone.utc)
    return bo.Intent("A|X", "BTC-USD.CC", "kraken", kind, t, t)


GOOD_BAR = dict(live_act=True, t2_status={"status": {"A": {"state": "READY_AWAITING_LIVE_FLAG"}}},
                kill_switch={"enabled": True}, live_root={"ok": True})


def test_plant_the_bar_loop_holds_a_live_entry_while_its_switch_is_off():
    from adaptive_apex.runtime import bar_orders as bo
    pf = bo.preflight(_intent(bo.ENTRY), **GOOD_BAR)
    assert not pf.ok and any(r.startswith("live stop:") for r in pf.reasons)


def test_twin_the_bar_loop_never_holds_an_exit_on_the_stop_gate():
    from adaptive_apex.runtime import bar_orders as bo
    assert bo.preflight(_intent(bo.EXIT), **GOOD_BAR).ok


# ------------------------------------------------------------------ E1: the operator door

class _DoorVenue(_Venue):
    def __init__(self, held=0.0005, confirm=True):
        super().__init__()
        self.held, self.confirm = held, confirm

    def get_open_positions(self):
        return [{"symbol": SYMBOL, "quantity": self.held}] if self.held else []

    def list_open_orders(self, symbol=None):
        return [{"order_id": "STOP9", "symbol": SYMBOL}]

    def get_order_status(self, oid):
        return {"status": "CANCELLED" if self.confirm else "OPEN"}


class _Journal:
    def __init__(self):
        self.rows = []

    def append(self, kind, **kw):
        self.rows.append((kind, kw))
        return True


def _door(v, j, **kw):
    import operator_flatten as door
    t = iter(range(0, 10_000))
    args = dict(adapter=v, journal=j, symbol=SYMBOL, venue="kraken", operator="H", reason="quarantine",
                kill_engaged=True, execute=True, router=SimpleNamespace(
                    build_exit_order=lambda s, ven, q, r, session=None: {"symbol": s, "venue": ven, "side": "SELL",
                                                                         "quantity": q, "order_type": "MKT"}),
                clock=lambda: float(next(t)), sleep=lambda s: None)
    args.update(kw)
    return door.run_door(**args)


def test_plant_e1_the_door_refuses_while_the_bot_is_not_halted_and_sends_nothing():
    v, j = _DoorVenue(), _Journal()
    out = _door(v, j, kill_engaged=False)
    assert out["refused"] and v.sent == [] and v.cancelled == [] and j.rows == []


def test_twin_e1_dry_run_plans_and_sends_nothing():
    v, j = _DoorVenue(), _Journal()
    out = _door(v, j, execute=False)
    assert out["plan"] == ["JOURNAL", "SELL"] and out["resting"] == ["STOP9"]
    assert v.sent == [] and v.cancelled == [] and j.rows == []


def test_twin_e1_execute_journals_first_cancels_confirms_then_sells_the_venues_quantity():
    v, j = _DoorVenue(), _Journal()
    _door(v, j)
    kinds = [k for k, _ in j.rows]
    assert kinds[0] == "DECISION" and kinds.index("CANCEL_REQUEST") < kinds.index("SUBMIT_INTENT")
    assert v.cancelled == ["STOP9"] and v.sent[-1]["side"] == "SELL" and v.sent[-1]["quantity"] == 0.0005


def test_plant_e1_an_unconfirmed_cancel_sells_nothing():
    v, j = _DoorVenue(confirm=False), _Journal()
    out = _door(v, j)
    assert v.sent == [] and any("did not confirm" in r for r in out["refused"])


# ------------------------------------------------------------------ the gate's owed plant at the budget

def test_plant_the_gate_reads_a_stop_filled_exactly_at_its_level_as_no_breach():
    import mc_cl1085_crowd_levels as gate
    at_budget = [-(0.02 * (1 / 0.02)) * (1 + 1e-15), -1.0]           # a fill exactly at the level
    assert gate.breach_share(at_budget) == 0.0
    assert gate.breach_share(at_budget, 0.0) > 0.0                  # the defect, as the old test read it
    assert gate.breach_share([-1.0 - 1e-6]) == 1.0                  # a real excess still counts
