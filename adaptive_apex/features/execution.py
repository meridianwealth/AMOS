from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExecutionFeatures:
    spread_bps: float
    fees_bps: float
    slippage_bps: float
    eqs: float
    tradeability_ok: bool


class ExecutionFeatureBuilder:
    """
    Builds execution/tradability features.

    EQS is standardized to 0..100.
    """

    def __init__(self, eqs_trade_min: float = 65.0):
        self.eqs_trade_min = float(eqs_trade_min)

    @staticmethod
    def _eqs_from_spread(spread_bps: float) -> float:
        """
        Simple proxy:
        tighter spreads -> higher EQS

        Standardized to 0..100.
        """
        eqs = 100.0 - (float(spread_bps) * 2.2)
        return max(0.0, min(100.0, eqs))

    def build(self, market_event: dict) -> ExecutionFeatures:
        spread_bps = float(market_event["spread_bps"])
        slippage_bps = float(market_event.get("slippage_bps", 0.0))

        # Informational passthrough only — not the authoritative cost figure.
        # Previously recomputed here via a second FeeEngine call keyed off the
        # same liquidity_role; that was a second, disconnected source for the
        # same number (E3-1's pattern), never consumed downstream (economics
        # reads cost.round_trip_cost_bps from CostModel.estimate() instead).
        fees_bps = float(market_event.get("fees_bps", 0.0))

        eqs = self._eqs_from_spread(spread_bps)
        tradeability_ok = eqs >= self.eqs_trade_min

        return ExecutionFeatures(
            spread_bps=spread_bps,
            fees_bps=fees_bps,
            slippage_bps=slippage_bps,
            eqs=eqs,
            tradeability_ok=tradeability_ok,
        )