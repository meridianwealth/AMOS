from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.execution.fees import FeeEngine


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

    def __init__(self, fee_engine: FeeEngine | None = None, eqs_trade_min: float = 65.0):
        self.fee_engine = fee_engine or FeeEngine()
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
        venue = str(market_event["venue"])
        spread_bps = float(market_event["spread_bps"])
        slippage_bps = float(market_event.get("slippage_bps", 0.0))
        liquidity_role = str(market_event.get("liquidity_role", "maker_like"))

        fees_bps = float(
            self.fee_engine.get_fee_bps(
                venue=venue,
                liquidity_role=liquidity_role,
            )
        )

        eqs = self._eqs_from_spread(spread_bps)
        tradeability_ok = eqs >= self.eqs_trade_min

        return ExecutionFeatures(
            spread_bps=spread_bps,
            fees_bps=fees_bps,
            slippage_bps=slippage_bps,
            eqs=eqs,
            tradeability_ok=tradeability_ok,
        )