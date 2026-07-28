import pytest
from types import SimpleNamespace

from adaptive_apex.runtime.execution_token import TokenAlreadyUsedError
from adaptive_apex.runtime.kernel import KernelDecision
from adaptive_apex.runtime.live_bot import LiveBot
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
from adaptive_apex.runtime.live_position_state import LivePositionState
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
