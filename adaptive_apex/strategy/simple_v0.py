from __future__ import annotations

from adaptive_apex.runtime.kernel import KernelDecision
from adaptive_apex.strategy.base import StrategyConfig


class SimpleV0Strategy:
    """
    Intent builder only.
    Strategy no longer estimates edge or evaluates economics.
    It converts an approved kernel decision into an executable long intent.
    """

    def __init__(self, config: StrategyConfig | None = None):
        self.config = config or StrategyConfig()

    def build_intent(
        self,
        symbol: str,
        decision: KernelDecision,
    ) -> dict | None:
        if decision.action != "TRADE":
            return None

        alpha = decision.alpha
        economics = decision.economics

        return {
            "symbol": symbol,
            "side": "buy",
            "direction": alpha.direction,
            "qty": self.config.qty,
            "notional": self.config.notional,
            "entry_offset_bps": self.config.entry_offset_bps,
            "time_in_force": self.config.time_in_force,
            "allow_partial_fills": self.config.allow_partial_fills,
            "stop_bps": alpha.stop_bps,
            "target_bps": alpha.target_bps,
            "horizon_days": alpha.horizon_days,
            "expected_net_edge_bps": economics.expected_net_edge_bps,
            "edge_to_cost": economics.edge_to_cost,
            "trade_score": economics.trade_score,
            "model_name": alpha.model_name,
        }