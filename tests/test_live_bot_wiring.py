"""The three Step-1 modules that belong to `LiveBot` — wired 2026-08-07.

`RuntimePipeline` took four of the seven. These three could not go there, and
the reason is the same each time: **the pipeline is pre-trade orchestration and
returns before anything is sent**, so it never sees the state they need.

    exposure_ladder     the book's CURRENT EXPOSURE
    cost_divergence     REALISED FILLS
    partial_position    ORDER STATE

`LiveBot` owns all three. This file is the other half of
`test_pipeline_wiring.py`, and the first assertion is the same safety property:
a bot given none of them behaves exactly as it did.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from adaptive_apex.governance.authority import ActionLevel
from adaptive_apex.runtime.cost_divergence import CostDivergenceMonitor
from adaptive_apex.runtime.exposure_ladder import (
    ExposureCap,
    build_default_ladder,
)
from adaptive_apex.runtime.kernel import KernelDecision
from adaptive_apex.runtime.live_bot import LiveBot
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
from adaptive_apex.runtime.live_order_state import LiveOrder, LiveOrderBook
from adaptive_apex.runtime.live_position_state import LivePositionState
from adaptive_apex.runtime.live_risk import LiveRiskManager

SYMBOL = "BTC-USD"


class _Adapter:
    is_healthy = True
    last_error = None

    def connect(self):
        pass

    def get_latest_market_event(self, symbol):
        return {"symbol": symbol, "venue": "kraken", "price": 65000.0,
                "ts": "1000"}

    def submit_order(self, order_request):
        return {"order_id": "ORDER1", "status": "SUBMITTED",
                "submitted_ts": "1000"}

    def get_ohlc_bars(self, symbol, interval_minutes):
        return []

    def get_open_positions(self):
        return []

    def list_open_orders(self):
        return []


class _Pipeline:
    """Approves everything, so the exposure ladder is the only thing that can
    refuse. A pipeline that refused on economics — as the real one does — would
    make it impossible to tell which control stopped the order."""

    declared_position = SimpleNamespace(action_level=ActionLevel.MICRO)

    def process_market_event(self, instrument, market_event):
        return SimpleNamespace(
            symbol=market_event["symbol"], venue=market_event["venue"],
            status="PASS", stage="kernel",
            decision=KernelDecision(action="TRADE", reasons=("PASS",)),
            intent={"direction": "LONG", "source": "test"},
            economics=SimpleNamespace(
                expected_net_edge_bps=150.0, edge_to_cost=4.0,
                realistic_net_edge_bps=140.0, realistic_edge_to_cost=3.8))


class _Enricher:
    def enrich(self, adapter, market_event):
        return market_event


class _Recorder:
    def record_decision(self, payload):
        self.last_payload = payload


class _Instrument:
    symbol = SYMBOL


def _bot(**kw):
    # F28 / CL-1085 (2026-12-23, A9): a fake venue, testing another mechanism; the live
    # stop gate (R-CL1085-1 A1, OFF refuses every live entry) is visibly not exercised here.
    from adaptive_apex.runtime import live_stops
    kw.setdefault("stop_switch", live_stops.HARNESS_UNGATED)
    return LiveBot(
        adapter=_Adapter(), pipeline=_Pipeline(),
        live_risk=LiveRiskManager(live_enabled=True),
        event_enricher=_Enricher(), recorder=_Recorder(),
        lifecycle=LiveLifecycleManager(LivePositionState(symbol=SYMBOL)),
        quantity=0.001, validate_only=False, **kw)


def _micro_ladder(cap):
    ladder = build_default_ladder()
    ladder.register(ExposureCap(ActionLevel.MICRO, cap, "test fixture"))
    return ladder


# ------------------------------------------------- the default is unchanged

def test_a_bot_given_no_modules_behaves_exactly_as_before():
    bot = _bot()
    assert bot.exposure_ladder is None
    assert bot.cost_divergence is None
    assert bot.current_exposure == 0.0
    assert bot.process_symbol(_Instrument())["status"] == "ORDER_SUBMITTED"


# ------------------------------------------------------ exposure ladder (F2-1)

def test_an_order_that_would_cross_the_ceiling_is_refused_before_the_token():
    """Order of operations matters: a token is single-use, and issuing one for
    an order the ladder will refuse would burn it on a decision never taken."""
    bot = _bot(exposure_ladder=_micro_ladder(0.20), current_exposure=0.19)

    result = bot.process_symbol(_Instrument())

    assert result["status"] == "BLOCKED_BY_EXPOSURE_LIMIT"
    assert "EXPOSURE_LIMIT_EXCEEDED" in result["reason"]
    assert not bot.token_registry.consumed, (
        "no execution token may be spent on a refused order")


def test_headroom_below_the_ceiling_lets_the_order_through():
    bot = _bot(exposure_ladder=_micro_ladder(1.0), current_exposure=0.0)
    assert bot.process_symbol(_Instrument())["status"] == "ORDER_SUBMITTED"


def test_an_unregistered_action_level_refuses_rather_than_permits():
    """§21 gives Micro, Controlled and Scaled no figure. A bot at a level with
    no registered ceiling takes no exposure, and says the ceiling is absent
    rather than exceeded."""
    bot = _bot(exposure_ladder=build_default_ladder(), current_exposure=0.0)
    result = bot.process_symbol(_Instrument())
    assert result["status"] == "BLOCKED_BY_EXPOSURE_LIMIT"
    assert "EXPOSURE_CAP_UNREGISTERED" in result["reason"]


def test_the_action_level_comes_from_the_pipelines_declared_position():
    """The bot and the pipeline must not disagree about which rung of §21's
    ladder is in force."""
    bot = _bot(exposure_ladder=_micro_ladder(0.5))
    assert bot._action_level() is ActionLevel.MICRO


def test_a_bot_that_cannot_determine_its_action_level_takes_the_strictest():
    """Not the most permissive. A bot that could not tell must not assume the
    generous answer."""
    bot = _bot(exposure_ladder=_micro_ladder(0.5))
    bot.pipeline = SimpleNamespace(declared_position=None)
    assert bot._action_level() is ActionLevel.OBSERVE


# ---------------------------------------------------- cost divergence (E1-2)

def test_a_realised_fill_is_compared_against_the_resolved_schedule():
    """§32's real figures: 798bp realised against a resolved ~50."""
    bot = _bot(cost_divergence=CostDivergenceMonitor())

    result = bot.observe_fill_cost(
        instrument_id="ISUS", venue="ibkr", realised_cost_bps=798.0,
        notional_usd=76.81, resolved_cost_bps=50.0,
        source="STRATEGY_HISTORY.md §32")

    assert result["status"] == "COST_DIVERGENCE"
    assert result["diverged"] is True
    assert result["flat_fee_dominant"] is True, (
        "the caution must survive the trip through the bot")
    assert "size artifact" in result["summary"]


def test_a_bot_with_no_monitor_says_so_rather_than_reporting_no_divergence():
    """Silence and a clean bill of health must not read the same."""
    assert _bot().observe_fill_cost(
        instrument_id="ISUS", venue="ibkr", realised_cost_bps=798.0,
        notional_usd=76.81, resolved_cost_bps=50.0)["status"] == "NO_COST_MONITOR"


def test_the_bot_reports_the_divergence_and_changes_nothing():
    """Deciding which figure governs is a governance act over a dated
    registered object. The monitor reports; nothing here adjusts a schedule."""
    monitor = CostDivergenceMonitor()
    bot = _bot(cost_divergence=monitor)
    before = bot.pipeline
    bot.observe_fill_cost(instrument_id="ISUS", venue="ibkr",
                          realised_cost_bps=798.0, notional_usd=76.81,
                          resolved_cost_bps=50.0)
    assert bot.pipeline is before
    assert bot.process_symbol(_Instrument())["status"] == "ORDER_SUBMITTED"


# --------------------------------------------------- partial positions (B3-3)

def _book_with_partial():
    book = LiveOrderBook()
    book.upsert(LiveOrder(order_id="ENTRY1", symbol=SYMBOL, venue="kraken",
                          side="BUY", quantity=1.0, status="SUBMITTED",
                          submitted_ts="1000"))
    book.apply_order_status({"order_id": "ENTRY1",
                             "status": {"status": "PARTIALLY_FILLED",
                                        "filled_quantity": 0.4}})
    return book


def test_a_partial_fill_in_the_book_is_recognised_as_partial():
    bot = _bot(order_book=_book_with_partial())
    [partial] = bot.partial_positions()
    assert partial.order_id == "ENTRY1"
    assert partial.filled_qty == pytest.approx(0.4)
    assert partial.outstanding_qty == pytest.approx(0.6)


def test_a_fully_filled_order_is_not_reported_as_partial():
    book = LiveOrderBook()
    book.upsert(LiveOrder(order_id="DONE", symbol=SYMBOL, venue="kraken",
                          side="BUY", quantity=1.0, status="SUBMITTED",
                          submitted_ts="1000"))
    book.apply_order_status({"order_id": "DONE",
                             "status": {"status": "PARTIALLY_FILLED",
                                        "filled_quantity": 1.0}})
    assert _bot(order_book=book).partial_positions() == []


def test_a_partial_may_not_be_completed_while_reconciliation_is_required():
    """B3-3's second limb, threaded through the bot that owns the answer.
    `partial_position` never keeps its own view of whether the venue has been
    consulted, so the two cannot disagree."""
    bot = _bot(order_book=_book_with_partial())
    [partial] = bot.partial_positions()

    bot.reconciliation_required = True
    assert bot.may_complete_partial(partial) is False

    bot.reconciliation_required = False
    assert bot.may_complete_partial(partial) is True


def test_a_zero_quantity_order_is_skipped_rather_than_reported():
    """The question is meaningless rather than answered — and answering it
    COMPLETE would be a plausible-looking wrong answer."""
    book = LiveOrderBook()
    book.orders["ODD"] = {"order_id": "ODD", "symbol": SYMBOL,
                          "quantity": 0.0, "filled_quantity": 0.0,
                          "status": "SUBMITTED"}
    assert _bot(order_book=book).partial_positions() == []


# ------------------------------------------ tradeability: the cancel half (A1-4)

def test_working_orders_for_a_suspended_instrument_are_pulled():
    """The other half of the tradeability response, and the OPPOSITE answer to
    the held position the pipeline protects."""
    book = LiveOrderBook()
    book.upsert(LiveOrder(order_id="APPROVED1", symbol=SYMBOL, venue="kraken",
                          side="BUY", quantity=0.001, status="SUBMITTED",
                          submitted_ts="1000"))
    bot = _bot(order_book=book)
    # ~~(no cancel on the fake adapter)~~ RE-SCORED 2026-10-07 (F23, CL-71):
    # the fixture's adapter had NO `cancel_order`, and this test asserted the
    # order was marked CANCELLED regardless — the exact defect CL-71 records
    # ("`cancel_orders_for_suspended` marks an order CANCELLED locally while
    # it stays live") and the opposite of the method's own docstring ("the
    # local status is only updated when it succeeds"). Two owners
    # contradicting is the finding (R4 a). "Pulled" means pulled AT THE
    # VENUE, so the fixture now gives the venue a cancel that succeeds; the
    # criterion — the order ends CANCELLED and off the open list — is
    # unchanged. The no-cancel case is pinned below by its own test.
    bot.adapter.cancel_order = lambda order_id: {"order_id": order_id,
                                                 "status": "CANCELLED"}

    cancelled = bot.cancel_orders_for_suspended(
        SYMBOL, "feed went stale after approval")

    assert [c.order_id for c in cancelled] == ["APPROVED1"]
    assert book.get("APPROVED1").status == "CANCELLED"
    assert book.open_orders() == []


def test_an_adapter_that_cannot_cancel_leaves_the_order_live_locally():
    """F23 (CL-71): no `cancel_order` means nothing was cancelled at the
    venue, so nothing may be recorded as cancelled here."""
    book = LiveOrderBook()
    book.upsert(LiveOrder(order_id="LIVE1", symbol=SYMBOL, venue="kraken",
                          side="BUY", quantity=0.001, status="SUBMITTED",
                          submitted_ts="1000"))
    bot = _bot(order_book=book)
    assert not hasattr(bot.adapter, "cancel_order")
    assert bot.cancel_orders_for_suspended(SYMBOL, "stale") == []
    assert book.get("LIVE1").status == "SUBMITTED"


def test_a_filled_order_is_not_cancelled_because_it_already_happened():
    """Reporting a cancellation for a filled order would be a record of
    something that did not happen."""
    book = LiveOrderBook()
    book.upsert(LiveOrder(order_id="DONE", symbol=SYMBOL, venue="kraken",
                          side="BUY", quantity=0.001, status="FILLED",
                          submitted_ts="1000"))
    assert _bot(order_book=book).cancel_orders_for_suspended(
        SYMBOL, "stale") == []


def test_a_failed_venue_cancel_leaves_the_order_live_locally():
    """Marking an order cancelled locally while it is still live at the venue
    is the recorded-but-not-done shape this suite keeps finding."""
    book = LiveOrderBook()
    book.upsert(LiveOrder(order_id="STUCK", symbol=SYMBOL, venue="kraken",
                          side="BUY", quantity=0.001, status="SUBMITTED",
                          submitted_ts="1000"))
    bot = _bot(order_book=book)

    def _refuse(order_id):
        raise RuntimeError("venue rejected the cancel")

    bot.adapter.cancel_order = _refuse

    assert bot.cancel_orders_for_suspended(SYMBOL, "stale") == []
    assert book.get("STUCK").status == "SUBMITTED", (
        "the order is still live at the venue, so it is still live here")
