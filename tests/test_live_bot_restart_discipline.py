import pytest
from types import SimpleNamespace

from adaptive_apex.runtime.execution_token import TokenAlreadyUsedError
from adaptive_apex.runtime.kernel import KernelDecision
from adaptive_apex.runtime.live_bot import LiveBot, ReconciliationImpossibleError
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
from adaptive_apex.runtime.live_position_state import LivePositionState
from adaptive_apex.runtime.live_reconcile import LiveReconciler
from adaptive_apex.runtime.live_risk import LiveRiskManager


class FakeAdapter:
    is_healthy = True
    last_error = None

    def connect(self):
        pass

    def get_latest_market_event(self, symbol):
        return {
            "symbol": symbol,
            "venue": "kraken",
            "price": 65000.0,
            "ts": "1000",
        }

    def submit_order(self, order_request):
        return {
            "order_id": "ORDER1",
            "status": "SUBMITTED",
            "submitted_ts": "1000",
        }

    def get_ohlc_bars(self, symbol, interval_minutes):
        return []

    def get_open_positions(self):
        return []

    def list_open_orders(self):
        return []


class FakePipeline:
    def process_market_event(self, instrument, market_event):
        return SimpleNamespace(
            symbol=market_event["symbol"],
            venue=market_event["venue"],
            status="PASS",
            stage="kernel",
            decision=KernelDecision(action="TRADE", reasons=("PASS",)),
            intent={"direction": "LONG", "source": "test"},
            economics=SimpleNamespace(
                expected_net_edge_bps=150.0,
                edge_to_cost=4.0,
                realistic_net_edge_bps=140.0,
                realistic_edge_to_cost=3.8,
            ),
        )


class PassThroughEnricher:
    def enrich(self, adapter, market_event):
        return market_event


class NullRecorder:
    def record_decision(self, payload):
        self.last_payload = payload


class FakeInstrument:
    symbol = "BTC-USD"


def make_bot():
    lifecycle = LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))
    return LiveBot(
        adapter=FakeAdapter(),
        pipeline=FakePipeline(),
        live_risk=LiveRiskManager(live_enabled=True),
        event_enricher=PassThroughEnricher(),
        recorder=NullRecorder(),
        lifecycle=lifecycle,
        quantity=0.001,
        validate_only=False,
        # F28 / CL-1085 (2026-12-23, A9): a fake venue, testing restart discipline; the live
        # stop gate (R-CL1085-1 A1) is visibly not exercised here.
        stop_switch=__import__("adaptive_apex.runtime.live_stops",
                               fromlist=["HARNESS_UNGATED"]).HARNESS_UNGATED,
    )


# ---------------------------------------------------------------- G1-3 token


def test_execution_token_blocks_duplicate_order_after_simulated_restart():
    bot = make_bot()

    first = bot.process_symbol(FakeInstrument())
    assert first["status"] == "ORDER_SUBMITTED"

    snapshot = bot.snapshot_state()
    assert snapshot["execution_tokens"], "token must be persisted for restart survival"

    # Simulate: the position closed out, then the process restarted — a
    # fresh LiveBot instance restored from the persisted snapshot.
    snapshot["lifecycle"]["state"] = "CLOSED"
    snapshot["orders"] = {}

    restarted_bot = make_bot()
    restore_result = restarted_bot.restore_state(snapshot)
    assert restore_result["status"] == "RESTORED"

    # The exact same market event recurring after the restart must not
    # resubmit — its execution token was already consumed pre-restart.
    second = restarted_bot.process_symbol(FakeInstrument())
    assert second["status"] == "BLOCKED_BY_EXECUTION_TOKEN_REUSE"


def test_execution_token_registry_rejects_reuse_directly():
    bot = make_bot()
    bot.process_symbol(FakeInstrument())

    [token] = bot.token_registry.consumed

    with pytest.raises(TokenAlreadyUsedError):
        bot.token_registry.consume(token)


# --------------------------------------------------------- G1-4 in-flight order


def test_in_flight_order_resolves_to_unknown_and_blocks_until_reconciled():
    bot = make_bot()

    snapshot = {
        "lifecycle": {
            "symbol": "BTC-USD",
            "state": "ENTRY_SUBMITTED",
            "entry_order_id": "ORDER1",
        },
        "orders": {
            "ORDER1": {
                "order_id": "ORDER1",
                "symbol": "BTC-USD",
                "venue": "kraken",
                "side": "BUY",
                "quantity": 0.001,
                "status": "SUBMITTED",
                "submitted_ts": "999",
            }
        },
    }

    restore_result = bot.restore_state(snapshot)
    assert restore_result["status"] == "RESTORED"
    assert restore_result["reconciliation_required"] is True
    assert bot.order_book.get("ORDER1")["status"] == "UNKNOWN"
    assert bot.reconciliation_required is True

    # No further order — for any symbol — until reconciliation has run.
    blocked = bot.process_symbol(FakeInstrument())
    assert blocked["status"] == "BLOCKED_BY_RECONCILIATION"

    reconcile_result = bot.reconcile()
    assert reconcile_result["venue_order_count"] == 0
    assert bot.reconciliation_required is False


def test_restore_leaves_terminal_orders_untouched():
    bot = make_bot()

    snapshot = {
        "lifecycle": {"symbol": "BTC-USD", "state": "CLOSED"},
        "orders": {
            "ORDER1": {
                "order_id": "ORDER1",
                "symbol": "BTC-USD",
                "venue": "kraken",
                "side": "BUY",
                "quantity": 0.001,
                "status": "FILLED",
                "submitted_ts": "999",
            }
        },
    }

    restore_result = bot.restore_state(snapshot)
    assert restore_result["status"] == "RESTORED"
    assert restore_result["reconciliation_required"] is False
    assert bot.order_book.get("ORDER1")["status"] == "FILLED"
    assert bot.reconciliation_required is False

    # A filled order at restart is not a hazard — trading resumes normally.
    result = bot.process_symbol(FakeInstrument())
    assert result["status"] != "BLOCKED_BY_RECONCILIATION"


# --------------------------------- M7 addendum: open item #12 loud guards


class ResolvesIndividualOrdersReconciler(LiveReconciler):
    resolves_individual_orders = True


def test_two_simultaneously_non_terminal_orders_at_restart_raise_reconciliation_impossible():
    # The primary guard, at the point of reliance: LiveReconciler only
    # compares counts, so it cannot say which of two ambiguous orders is
    # which. Silently taking the single-order reconciliation_required=True
    # path here would be open item #12's blind spot made real.
    bot = make_bot()

    snapshot = {
        "lifecycle": {"symbol": "BTC-USD", "state": "ENTRY_SUBMITTED", "entry_order_id": "ORDER1"},
        "orders": {
            "ORDER1": {
                "order_id": "ORDER1",
                "symbol": "BTC-USD",
                "venue": "kraken",
                "side": "BUY",
                "quantity": 0.001,
                "status": "SUBMITTED",
                "submitted_ts": "999",
            },
            "ORDER2": {
                "order_id": "ORDER2",
                "symbol": "BTC-USD",
                "venue": "kraken",
                "side": "BUY",
                "quantity": 0.001,
                "status": "SUBMITTED",
                "submitted_ts": "998",
            },
        },
    }

    with pytest.raises(ReconciliationImpossibleError):
        bot.restore_state(snapshot)


def test_two_simultaneously_non_terminal_orders_leaves_order_book_unmutated_on_refusal():
    # The guard decides before it mutates: a refusal must not leave one
    # order flipped to UNKNOWN and the other untouched, since that would
    # make the failure order-dependent rather than a clean refusal.
    bot = make_bot()

    snapshot = {
        "lifecycle": {"symbol": "BTC-USD", "state": "ENTRY_SUBMITTED", "entry_order_id": "ORDER1"},
        "orders": {
            "ORDER1": {"order_id": "ORDER1", "symbol": "BTC-USD", "status": "SUBMITTED"},
            "ORDER2": {"order_id": "ORDER2", "symbol": "BTC-USD", "status": "WORKING"},
        },
    }

    with pytest.raises(ReconciliationImpossibleError):
        bot.restore_state(snapshot)

    assert bot.order_book.get("ORDER1")["status"] == "SUBMITTED"
    assert bot.order_book.get("ORDER2")["status"] == "WORKING"


def test_a_single_non_terminal_order_at_restart_is_not_refused_by_the_new_guard():
    # Negative control for the primary guard: without this, a guard that
    # fires on everything would pass a refusal-only suite and be useless.
    # This mirrors test_in_flight_order_resolves_to_unknown_and_blocks_until_reconciled
    # above, re-asserted here explicitly as the addendum's own negative
    # control rather than relying on it silently.
    bot = make_bot()

    snapshot = {
        "lifecycle": {"symbol": "BTC-USD", "state": "ENTRY_SUBMITTED", "entry_order_id": "ORDER1"},
        "orders": {
            "ORDER1": {"order_id": "ORDER1", "symbol": "BTC-USD", "status": "SUBMITTED"},
        },
    }

    result = bot.restore_state(snapshot)

    assert result["status"] == "RESTORED"
    assert result["reconciliation_required"] is True
    assert bot.order_book.get("ORDER1")["status"] == "UNKNOWN"


def test_max_open_orders_above_one_refused_at_construction_with_count_based_reconciler():
    # The secondary guard, defense in depth: fail fast at startup rather
    # than wait for a restart to hit the primary guard.
    lifecycle = LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))

    with pytest.raises(ValueError):
        LiveBot(
            adapter=FakeAdapter(),
            live_risk=LiveRiskManager(max_open_orders=2),
            reconciler=LiveReconciler(),
            lifecycle=lifecycle,
            quantity=0.001,
        )


def test_max_open_orders_above_one_permitted_with_a_reconciler_declaring_per_order_resolution():
    # The guard refuses what it can't verify, not blanket-bans a
    # configuration — a reconciler that actually declares the capability is
    # accepted.
    lifecycle = LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))

    bot = LiveBot(
        adapter=FakeAdapter(),
        live_risk=LiveRiskManager(max_open_orders=2),
        reconciler=ResolvesIndividualOrdersReconciler(),
        lifecycle=lifecycle,
        quantity=0.001,
    )

    assert bot.live_risk.max_open_orders == 2


def test_max_open_orders_default_of_one_is_unaffected_by_the_new_guard():
    # Negative control for the secondary guard: the default configuration
    # (max_open_orders=1, default LiveReconciler) — what every other test in
    # this suite already constructs — must not be refused.
    bot = make_bot()
    assert bot.live_risk.max_open_orders == 1
