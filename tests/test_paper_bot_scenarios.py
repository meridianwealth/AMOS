from __future__ import annotations

from dataclasses import dataclass

import pytest

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.kernel import KernelDecision
from adaptive_apex.runtime.paper_bot import PaperBot
from adaptive_apex.runtime.trade_recorder import TradeRecorder


@dataclass(frozen=True)
class StubCompliance:
    allowed: bool = True
    reason: str = "OK"
    purification_required: bool = False


@dataclass(frozen=True)
class StubAlpha:
    direction: str = "long"
    gross_edge_bps: float = 220.0
    confidence: float = 0.90
    horizon_days: int = 15
    stop_bps: float = 120.0
    target_bps: float = 150.0
    regime_alignment: float = 0.8
    model_name: str = "stub_alpha"


@dataclass(frozen=True)
class StubCost:
    round_trip_cost_bps: float = 20.0


@dataclass(frozen=True)
class StubEconomics:
    expected_net_edge_bps: float = 200.0
    edge_to_cost: float = 11.0
    realistic_net_edge_bps: float = 50.0
    realistic_edge_to_cost: float = 4.0
    trade_score: float = 0.9
    pass_trade: bool = True
    reason: str = "OK"


class StubTradePipeline:
    """
    Test-only pipeline that always returns a valid TRADE.
    This isolates PaperBot lifecycle behavior from production gate calibration.
    """

    def process_market_event(self, instrument: InstrumentSpec, market_event: dict):
        symbol = str(market_event["symbol"])
        venue = str(market_event["venue"])

        return type(
            "StubPipelineResult",
            (),
            {
                "status": "PROCESSED",
                "stage": "COMPLETE",
                "symbol": symbol,
                "venue": venue,
                "compliance": StubCompliance(),
                "features": None,
                "alpha": StubAlpha(),
                "cost": StubCost(),
                "economics": StubEconomics(),
                # The real RuntimePipeline returns a KernelDecision dataclass, not a
                # dict. Consumers read decision.action (attribute access), so the
                # stub must match that contract.
                "decision": KernelDecision(
                    action="TRADE",
                    reasons=("PASS",),
                    alpha=StubAlpha(),
                    cost=StubCost(),
                    economics=StubEconomics(),
                ),
                "intent": {
                    "action": "BUY",
                    "symbol": symbol,
                },
            },
        )()


def build_instrument() -> InstrumentSpec:
    return InstrumentSpec(
        symbol="BTC-USD",
        asset_class="crypto",
        instrument_type="spot",
        # Milestone 5: the eligibility registry resolves (asset, venue) pairs
        # and has one interim record, BTC-USD/kraken (DR02). "coinbase" was
        # inert before this milestone (ShariaComplianceGate only read the
        # boolean `sharia_approved`); now it would raise EligibilityAbsent in
        # test_blocked_trade_due_to_cost, the one test in this file that runs
        # the real RuntimePipeline. Re-venued to match the market event's
        # actual venue ("kraken") and every other fixture in the suite —
        # the assertion under test (cost blocks the trade) is unchanged.
        venue="kraken",
        sharia_approved=True,
        spot_only=True,
        uses_leverage=False,
        swap_free=False,
        purification_required=False,
    )


def build_bot_with_stub_pipeline(tmp_path) -> PaperBot:
    return PaperBot(
        pipeline=StubTradePipeline(),
        quantity=1.0,
        recorder=TradeRecorder(output_dir=str(tmp_path)),
    )


def build_bot_with_real_pipeline(tmp_path) -> PaperBot:
    return PaperBot(quantity=1.0, recorder=TradeRecorder(output_dir=str(tmp_path)))


def test_entry_then_take_profit(tmp_path):
    instrument = build_instrument()
    bot = build_bot_with_stub_pipeline(tmp_path)

    events = [
        {
            "ts": "2026-04-19T08:00:00Z",
            "symbol": "BTC-USD",
            "venue": "coinbase",
            "liquidity_role": "maker_like",
            "fees_bps": 10.0,
            "close_d": 105.0,
            "ema_50_d": 100.0,
            "ema_200_d": 92.0,
            "adx_14_d": 38.0,
            "atr_20_d": 2.5,
            "close_4h": 111.0,
            "highest_high_20_4h": 100.0,
            "atr_20_4h": 1.2,
            "true_range_4h": 1.8,
            "volume_4h": 1800.0,
            "volume_sma_20_4h": 900.0,
            "spread_bps": 4.0,
            "slippage_bps": 2.0,
        },
        {
            "ts": "2026-04-21T08:00:00Z",
            "symbol": "BTC-USD",
            "venue": "coinbase",
            "close_4h": 113.5,
            "spread_bps": 4.0,
            "slippage_bps": 2.0,
            "fees_bps": 10.0,
        },
    ]

    out1 = bot.on_market_event(instrument, events[0])
    assert out1["status"] == "ENTERED"

    out2 = bot.on_market_event(instrument, events[1])
    assert out2["status"] == "EXITED"
    assert out2["exit_reason"] == "TAKE_PROFIT"


def test_entry_then_stop_loss(tmp_path):
    instrument = build_instrument()
    bot = build_bot_with_stub_pipeline(tmp_path)

    events = [
        {
            "ts": "2026-04-19T08:00:00Z",
            "symbol": "BTC-USD",
            "venue": "coinbase",
            "liquidity_role": "maker_like",
            "fees_bps": 10.0,
            "close_d": 105.0,
            "ema_50_d": 100.0,
            "ema_200_d": 92.0,
            "adx_14_d": 38.0,
            "atr_20_d": 2.5,
            "close_4h": 111.0,
            "highest_high_20_4h": 100.0,
            "atr_20_4h": 1.2,
            "true_range_4h": 1.8,
            "volume_4h": 1800.0,
            "volume_sma_20_4h": 900.0,
            "spread_bps": 4.0,
            "slippage_bps": 2.0,
        },
        {
            "ts": "2026-04-20T08:00:00Z",
            "symbol": "BTC-USD",
            "venue": "coinbase",
            "close_4h": 108.0,
            "spread_bps": 4.0,
            "slippage_bps": 2.0,
            "fees_bps": 10.0,
        },
    ]

    out1 = bot.on_market_event(instrument, events[0])
    assert out1["status"] == "ENTERED"

    out2 = bot.on_market_event(instrument, events[1])
    assert out2["status"] == "EXITED"
    assert out2["exit_reason"] == "STOP_LOSS"


def test_blocked_trade_due_to_cost(tmp_path):
    instrument = build_instrument()
    bot = build_bot_with_real_pipeline(tmp_path)

    # The only test in this file that runs the real RuntimePipeline, and so
    # the only one that reaches the cost registry. Venue and date name a tuple
    # the registry actually has a measured schedule for: "coinbase" has none,
    # and 2026-04-19 predates the Kraken schedule's effective date, so both
    # would now (correctly) raise CostScheduleAbsent rather than being priced
    # off a default. The assertion under test — cost blocks the trade — is
    # unchanged, and is now made against the measured 80bps rather than
    # FeeEngine's 20bps maker fallback.
    event = {
        "ts": "2026-06-01T08:00:00Z",
        "symbol": "BTC-USD",
        "venue": "kraken",
        "liquidity_role": "maker_like",
        "fees_bps": 10.0,
        "close_d": 105.0,
        "ema_50_d": 100.0,
        "ema_200_d": 92.0,
        "adx_14_d": 28.0,
        "atr_20_d": 2.5,
        "close_4h": 106.0,
        "highest_high_20_4h": 104.0,
        "atr_20_4h": 1.2,
        "true_range_4h": 1.8,
        "volume_4h": 1500.0,
        "volume_sma_20_4h": 900.0,
        "spread_bps": 45.0,
        "slippage_bps": 20.0,
    }

    out = bot.on_market_event(instrument, event)
    assert out["status"] == "NO_TRADE"
    assert bot.open_positions_snapshot() == []


def test_no_duplicate_entry_while_open(tmp_path):
    instrument = build_instrument()
    bot = build_bot_with_stub_pipeline(tmp_path)

    entry_event = {
        "ts": "2026-04-19T08:00:00Z",
        "symbol": "BTC-USD",
        "venue": "coinbase",
        "liquidity_role": "maker_like",
        "fees_bps": 10.0,
        "close_d": 105.0,
        "ema_50_d": 100.0,
        "ema_200_d": 92.0,
        "adx_14_d": 38.0,
        "atr_20_d": 2.5,
        "close_4h": 111.0,
        "highest_high_20_4h": 100.0,
        "atr_20_4h": 1.2,
        "true_range_4h": 1.8,
        "volume_4h": 1800.0,
        "volume_sma_20_4h": 900.0,
        "spread_bps": 4.0,
        "slippage_bps": 2.0,
    }

    hold_event = {
        "ts": "2026-04-20T08:00:00Z",
        "symbol": "BTC-USD",
        "venue": "coinbase",
        "close_4h": 111.5,
        "spread_bps": 4.0,
        "slippage_bps": 2.0,
        "fees_bps": 10.0,
    }

    out1 = bot.on_market_event(instrument, entry_event)
    assert out1["status"] == "ENTERED"

    out2 = bot.on_market_event(instrument, hold_event)
    assert out2["status"] == "HOLDING"

    snapshot = bot.portfolio_snapshot()
    assert snapshot["open_positions"]["BTC-USD"]["quantity"] == 1.0


def test_time_exit(tmp_path):
    instrument = build_instrument()
    bot = build_bot_with_stub_pipeline(tmp_path)

    entry_event = {
        "ts": "2026-04-19T08:00:00Z",
        "symbol": "BTC-USD",
        "venue": "coinbase",
        "liquidity_role": "maker_like",
        "fees_bps": 10.0,
        "close_d": 105.0,
        "ema_50_d": 100.0,
        "ema_200_d": 92.0,
        "adx_14_d": 38.0,
        "atr_20_d": 2.5,
        "close_4h": 111.0,
        "highest_high_20_4h": 100.0,
        "atr_20_4h": 1.2,
        "true_range_4h": 1.8,
        "volume_4h": 1800.0,
        "volume_sma_20_4h": 900.0,
        "spread_bps": 4.0,
        "slippage_bps": 2.0,
    }

    exit_event = {
        "ts": "2026-05-10T08:00:00Z",
        "symbol": "BTC-USD",
        "venue": "coinbase",
        "close_4h": 111.2,
        "spread_bps": 4.0,
        "slippage_bps": 2.0,
        "fees_bps": 10.0,
    }

    out1 = bot.on_market_event(instrument, entry_event)
    assert out1["status"] == "ENTERED"

    out2 = bot.on_market_event(instrument, exit_event)
    assert out2["status"] == "EXITED"
    assert out2["exit_reason"] == "TIME_EXIT"