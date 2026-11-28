from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace

from adaptive_apex.strategy_testing.t1_strategy_tester import StrategyTester
import pytest


@dataclass
class FakeEvent:
    symbol: str
    venue: str
    ts: float
    open: float
    high: float
    low: float
    close: float
    volume: float
    price: float


class FakeAdapter:
    # R-TB-1/R-TB-2: an adapter must state a resolution its source supports,
    # and StrategyTester refuses one that cannot. A fake source states its own
    # — the two bars below are 60s apart, so "1m" is the honest answer for it.
    # 4h, and the bars below are spaced to match it. A fake source may state
    # its own resolution — but it must state one the feature layer can build,
    # and it must not state one its bars contradict, which is why the second
    # bar moved from t=60 to t=14400.
    resolution = "4h"

    def iter_market_events(self):
        yield FakeEvent("BTC-USD", "replay", 0.0, 100.0, 101.0, 99.0, 100.0, 10.0, 100.0)
        yield FakeEvent("BTC-USD", "replay", 14400.0, 100.0, 106.0, 100.5, 105.0, 10.0, 105.0)

class FakePipeline:
    def process_market_event(self, instrument, market_event):
        alpha = SimpleNamespace(
            direction="long",
            gross_edge_bps=120.0,
            confidence=0.9,
            horizon_days=1,
            stop_bps=100.0,
            target_bps=400.0,
            regime_alignment=1.0,
            model_name="fake_alpha",
        )
        cost = SimpleNamespace(entry_cost_bps=10.0, exit_cost_bps=10.0, round_trip_cost_bps=20.0)
        economics = SimpleNamespace(
            expected_net_edge_bps=100.0,
            realistic_net_edge_bps=90.0,
            edge_to_cost=5.0,
            realistic_edge_to_cost=4.5,
        )
        return SimpleNamespace(
            symbol="BTC-USD",
            venue="replay",
            alpha=alpha,
            cost=cost,
            economics=economics,
            decision={"action": "TRADE"},
        )


def test_gated_strategy_tester_closes_take_profit_after_costs():
    tester = StrategyTester(
        replay_adapter=FakeAdapter(),
        pipeline=FakePipeline(),
        mode="gated",
        quantity=1.0,
    )
    report = tester.run()
    summary = report.summary()

    assert summary["closed_trades"] == 1
    assert summary["exit_reason_counts"] == {"TAKE_PROFIT": 1}
    assert summary["total_gross_pnl_bps"] == pytest.approx(400.0)
    assert summary["total_net_pnl_bps"] < 400.0
    assert summary["avg_round_trip_cost_bps"] == 20.0


@dataclass(frozen=True)
class FakeKernelDecision:
    """Mirrors runtime.kernel.KernelDecision: attribute access, not dict."""
    action: str
    reasons: tuple


class FakeKernelDecisionPipeline(FakePipeline):
    """Same as FakePipeline but returns a KernelDecision-shaped object, which is
    what the real RuntimePipeline emits. Regression guard for the bug where the
    tester read result.decision.get('action') and crashed on the dataclass.
    """

    def process_market_event(self, instrument, market_event):
        result = super().process_market_event(instrument, market_event)
        return SimpleNamespace(
            symbol=result.symbol,
            venue=result.venue,
            alpha=result.alpha,
            cost=result.cost,
            economics=result.economics,
            decision=FakeKernelDecision(action="TRADE", reasons=("PASS",)),
        )


def test_gated_tester_accepts_kerneldecision_object():
    tester = StrategyTester(
        replay_adapter=FakeAdapter(),
        pipeline=FakeKernelDecisionPipeline(),
        mode="gated",
        quantity=1.0,
    )
    report = tester.run()
    summary = report.summary()

    assert summary["closed_trades"] == 1
    assert summary["exit_reason_counts"] == {"TAKE_PROFIT": 1}
