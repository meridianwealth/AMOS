from types import SimpleNamespace

from adaptive_apex.runtime.kernel import KernelDecision
from adaptive_apex.runtime.live_bot import LiveBot
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.runtime.live_position_state import LivePositionState
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager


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
        assert order_request["validate"] is True

        return {
            "order_id": "KRAKEN_VALIDATE_ONLY",
            "status": "VALIDATED_NOT_SUBMITTED",
            "submitted_ts": "1000",
            "raw": {"descr": {"order": "buy 0.001 XBTUSD @ market"}},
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


def test_live_bot_validates_order_but_does_not_submit_lifecycle_entry():
    lifecycle = LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))

    bot = LiveBot(
        adapter=FakeAdapter(),
        pipeline=FakePipeline(),
        live_risk=LiveRiskManager(live_enabled=True),
        event_enricher=PassThroughEnricher(),
        recorder=NullRecorder(),
        lifecycle=lifecycle,
        quantity=0.001,
        validate_only=True,
    )

    result = bot.process_symbol(FakeInstrument())

    assert result["status"] == "ORDER_VALIDATED_NOT_SUBMITTED"
    assert result["order_id"] == "KRAKEN_VALIDATE_ONLY"

    # Critical: validation is NOT a real exchange submission.
    assert lifecycle.position.state == "FLAT"

    orders = bot.order_book.all_orders()
    assert len(orders) == 1
    assert orders[0].status == "VALIDATED_NOT_SUBMITTED"