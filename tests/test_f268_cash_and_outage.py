"""F268 / CL-809 legs (b) and (d): the reconciler's cash leg gets both sides
(CL-176), and the outage classifier gets a caller and a neutral probe (CL-175).

Plants are RED on HEAD 41fa3419 (the module and the bot's wiring do not exist
there: `runtime/cash_ledger.py` is absent, `LiveBot` takes no `neutral_probe`,
and every reconcile reads CASH_UNOBSERVED); twins are green on both sides of the
change where the path existed. Research: research/R-F268-legs-b-d-e.md.
"""
from __future__ import annotations

import pytest

from adaptive_apex.runtime import order_race_harness as h
from adaptive_apex.runtime import venue_guard as vg
from adaptive_apex.runtime.cash_ledger import (
    PRICED, UNPRICED, UNSEEDED, CashLedger, fee_in_quote,
)
from adaptive_apex.runtime.live_bot import BREAKER_COOLDOWN_TICKS, LiveBot
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager, LivePositionState
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.runtime.reconciler import (
    CASH_MATCHED, CASH_MISMATCH, CASH_UNOBSERVED, PerIdentityReconciler,
)


def _kraken(cost, fee, flags, side="buy", oid="O1"):
    return {"broker": "kraken", "notional_cost": cost, "fee": fee,
            "raw": {"oflags": flags}, "side": side, "order_id": oid}


def _cash_verdict(led, venue):
    r = PerIdentityReconciler().reconcile(
        venue_positions=[], local_positions=[], venue_orders=[], local_orders=[],
        venue_cash=venue, ledger_cash=led.ledger_cash(), cash_tolerance=led.tolerance())
    return [v for v in r["verdicts"] if v["identity"] == "cash"][0]["kind"]


# ------------------------------------------------------------ the ledger, pure
def test_twin_healthy_fills_in_quote_and_in_base_read_matched():
    """Our own real sell (data/tester/probe_sell_leg.json): cost 10.00869, fee
    0.08007, oflags fciq. A buy whose fee was taken in base moves quote by cost."""
    led = CashLedger()
    led.seed(100.0, currency="GBP")
    led.book_fill(side="sell", quantity=0.00016725, price=59842.6,
                  status=_kraken(10.00869, 0.08007, "fciq", side="sell"))
    led.book_fill(side="buy", quantity=0.0001, price=60000.0,
                  status=_kraken(6.0, 0.024, "fcib"))
    venue = round(100.0 + round(10.00869, 4) - round(0.08007, 4) - 6.0, 4)
    assert led.state == PRICED
    assert _cash_verdict(led, venue) == CASH_MATCHED


def test_plant_an_unbooked_fill_reads_mismatch_not_matched():
    led = CashLedger()
    led.seed(100.0, currency="USD")
    venue = 100.0 - 6.0 - 0.024          # the venue filled a buy we never booked
    assert _cash_verdict(led, venue) == CASH_MISMATCH


def test_plant_a_fee_with_no_stated_currency_makes_the_ledger_unpriced():
    led = CashLedger()
    led.seed(100.0, currency="USD")
    r = led.book_fill(side="buy", quantity=0.0001, price=60000.0,
                      status=_kraken(6.0, 0.024, ""))
    assert not r["booked"] and led.state == UNPRICED
    assert "neither fciq nor fcib" in led.reason
    assert led.ledger_cash() is None
    assert _cash_verdict(led, 93.976) == CASH_UNOBSERVED


def test_an_ibkr_fee_withheld_is_unpriced_with_the_adapters_reason():
    fee, why = fee_in_quote({"broker": "ibkr", "fee": None,
                             "fee_why": "an execution carries no commission number"})
    assert fee is None and why == "an execution carries no commission number"
    assert fee_in_quote({"broker": "ibkr", "fee": 1.25}) == (1.25, None)


def test_a_seed_never_overwrites_a_priced_figure():
    led = CashLedger()
    assert led.state == UNSEEDED and led.wants_seed
    led.seed(100.0, currency="USD")
    out = led.seed(50.0, currency="USD")
    assert out["seeded"] is False and led.ledger_cash() == 100.0
    led.mark_unpriced("test")
    assert led.seed(50.0, currency="USD")["seeded"] is True


def test_the_reconcilers_constructor_tolerance_is_unchanged_without_an_override():
    rec = PerIdentityReconciler()
    assert rec.reconcile_cash(100.0, 100.00001).kind == CASH_MISMATCH
    assert rec.reconcile_cash(100.0, 100.00001, 0.0001).kind == CASH_MATCHED


# ------------------------------------------------------------ the bot
class _Venue(h.ScriptedVenue):
    def __init__(self):
        super().__init__()
        self.mode = "online"
        self.cash = {"USD": 1000.0}
        self.down = False

    def connect(self):
        if self.down:
            raise ConnectionError("link")
        return super().connect()

    def system_status(self):
        return {"status": self.mode}

    def get_cash(self):
        return dict(self.cash)


class _Log:
    def __init__(self):
        self.rows = []

    def append(self, kind, durable=False, **fields):
        self.rows.append(dict(fields, kind=kind))


def _bot(venue, **kw):
    return LiveBot(adapter=venue, pipeline=h._AlwaysTradePipeline(),
                   live_risk=LiveRiskManager(live_enabled=True),
                   event_enricher=h._PassThroughEnricher(), recorder=h._NullRecorder(),
                   lifecycle=LiveLifecycleManager(LivePositionState(symbol=h.SYMBOL)),
                   reconciler=PerIdentityReconciler(), quantity=h.QUANTITY,
                   validate_only=False, event_log=_Log(), **kw)


def _cash_kind(result):
    return [v for v in result["verdicts"] if v["identity"] == "cash"][0]["kind"]


def test_plant_the_bot_seeds_at_a_quiet_reconcile_and_then_matches():
    v = _Venue()
    bot = _bot(v)
    first = bot.reconcile()
    assert _cash_kind(first) == CASH_UNOBSERVED            # unseeded until now
    assert first["cash"]["seed"]["seeded"] is True
    second = bot.reconcile()
    assert _cash_kind(second) == CASH_MATCHED
    assert bot.reconciliation_required is False


def test_plant_a_transfer_at_the_venue_reads_mismatch_and_gates_nothing():
    v = _Venue()
    bot = _bot(v)
    bot.reconcile()
    v.cash = {"USD": 999.99}
    r = bot.reconcile()
    assert _cash_kind(r) == CASH_MISMATCH
    assert r["cash"]["seed"] is None                       # never re-seeded over it
    assert r["cash_observed"] is True
    assert bot.reconciliation_required is False            # the cash leg gates nothing
    again = bot.reconcile()                                # K_MISSES = 2 passes
    assert _cash_kind(again) == CASH_MISMATCH
    assert "cash" not in again["quarantined"] and bot.reconciliation_required is False


def test_two_quote_currencies_are_unobserved_with_the_reason():
    v = _Venue()
    v.cash = {"USD": 10.0, "GBP": 5.0}
    r = _bot(v).reconcile()
    assert _cash_kind(r) == CASH_UNOBSERVED
    assert "2 quote currencies" in r["cash"]["unobserved_why"]


def _open_breaker(v, bot):
    v.is_healthy = False
    out = None
    for _ in range(BREAKER_COOLDOWN_TICKS):
        v.tick += 1
        out = bot.process_symbol(h._INSTRUMENT)
    return out


def _outages(bot):
    return [r for r in bot.event_log.rows if r.get("event") == "outage"]


def test_plant_a_venue_in_maintenance_is_theirs_and_holds_for_a_reconcile():
    v = _Venue()
    v.mode = "maintenance"
    bot = _bot(v)
    out = _open_breaker(v, bot)
    assert out["status"] == "BLOCKED_BY_ADAPTER"           # the breaker stays open
    assert _outages(bot)[-1]["side"] == vg.THEIRS
    assert bot.reconciliation_required is True
    v.is_healthy = True
    v.tick += 1
    blocked = bot.process_symbol(h._INSTRUMENT)
    assert blocked["status"] == "BLOCKED_BY_RECONCILIATION"
    assert "outage classified THEIRS" in blocked["reason"]
    v.mode = "online"
    bot.reconcile()
    assert bot.reconciliation_required is False and bot.outage_hold is None


@pytest.mark.parametrize("neutral, expected", [
    (False, vg.OURS), (True, vg.THEIRS), (None, vg.UNDETERMINED)])
def test_plant_a_dead_link_is_classified_by_the_neutral_probe(neutral, expected):
    v = _Venue()
    v.down = True
    probe = None if neutral is None else (lambda: neutral)
    bot = _bot(v, neutral_probe=probe)
    _open_breaker(v, bot)
    assert _outages(bot)[-1]["side"] == expected
    assert bot.reconciliation_required is (expected == vg.THEIRS)


def test_twin_a_healthy_venue_still_closes_the_breaker():
    v = _Venue()
    bot = _bot(v, neutral_probe=lambda: True)
    _open_breaker(v, bot)
    assert v.is_healthy is True
    assert _outages(bot)[-1]["side"] == vg.NONE
    assert bot.reconciliation_required is False


# ------------------------------------------------------------ the neutral probe
class _Conn:
    def __init__(self):
        self.sent = []
        self.closed = False

    def sendall(self, data):           # pragma: no cover - must never be called
        self.sent.append(data)

    def close(self):
        self.closed = True


def test_the_neutral_probe_answers_on_any_host_and_sends_nothing():
    conns, dialled = [], []

    def dial(addr, timeout):
        dialled.append((addr, timeout))
        if addr[0] == "1.1.1.1":
            raise OSError("cloudflare down")
        c = _Conn()
        conns.append(c)
        return c

    assert vg.tcp_neutral_probe(connect=dial)() is True
    assert [a for a, _ in dialled] == list(vg.NEUTRAL_HOSTS)
    assert all(t == vg.NEUTRAL_TIMEOUT_S for _, t in dialled)
    assert conns and conns[0].closed and conns[0].sent == []


def test_the_neutral_probe_is_false_when_no_host_answers():
    def dial(addr, timeout):
        raise OSError("down")
    assert vg.tcp_neutral_probe(connect=dial)() is False


def test_both_running_entry_points_wire_the_neutral_probe():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "adaptive_apex"
    for name in ("run_live_bot.py", "run_live_loop.py"):
        assert "neutral_probe=venue_guard.tcp_neutral_probe()" in (
            root / name).read_text(encoding="utf-8"), name


# ------------------------------------------------------------ CL-1075
def test_plant_cl1075_a_cash_mismatch_is_not_a_picture_disagreement():
    """account_sync's docstring: "The gate is this subset" (positions and
    orders). RED on HEAD 20bcb62f, whose DISAGREE carried CASH_MISMATCH: the
    gate's one owner must say so itself, not rely on a caller's filter."""
    from adaptive_apex.runtime.account_sync import DISAGREE, AccountSync
    assert CASH_MISMATCH not in DISAGREE
    report = {"verdicts": [{"kind": CASH_MISMATCH, "identity": "cash",
                            "detail": "venue 999.99 vs ledger 1000.0"}]}
    sync = AccountSync()
    for _ in range(3):                                   # beyond K_MISSES
        r = sync.assess(report, venue_positions=[], local_positions=[],
                        venue_orders=[], local_order_ids=set())
        assert r.agrees and r.quarantined == [] and r.cash_observed


def test_twin_cl1075_a_quantity_mismatch_still_disagrees():
    from adaptive_apex.runtime.account_sync import AccountSync
    from adaptive_apex.runtime.reconciler import QTY_MISMATCH
    report = {"verdicts": [{"kind": QTY_MISMATCH, "identity": "BTC-USD",
                            "detail": "venue 1 vs local 2"}]}
    r = AccountSync().assess(report, venue_positions=[{"symbol": "BTC-USD", "quantity": 1}],
                             local_positions=[{"symbol": "BTC-USD", "quantity": 2}],
                             venue_orders=[], local_order_ids=set())
    assert not r.agrees
