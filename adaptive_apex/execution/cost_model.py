from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.execution.fees import FeeEngine


@dataclass(frozen=True)
class CostEstimate:
    entry_cost_bps: float
    exit_cost_bps: float
    round_trip_cost_bps: float
    spread_bps: float
    fees_bps: float
    slippage_bps: float
    liquidity_role: str


class CostModel:
    """
    Minimal dynamic cost model for Phase 1.

    Inputs:
    - venue
    - spread_bps
    - slippage_bps
    - liquidity_role

    Output:
    - round-trip transaction cost in bps
    """

    def __init__(self, fee_engine: FeeEngine | None = None):
        self.fee_engine = fee_engine or FeeEngine()

    def estimate(
        self,
        venue: str,
        spread_bps: float,
        slippage_bps: float = 0.0,
        liquidity_role: str = "maker_like",
    ) -> CostEstimate:
        fee_bps = self.fee_engine.get_fee_bps(
            venue=venue,
            liquidity_role=liquidity_role,
        )

        entry_cost_bps = (0.5 * float(spread_bps)) + float(fee_bps) + (0.5 * float(slippage_bps))
        exit_cost_bps = (0.5 * float(spread_bps)) + float(fee_bps) + (0.5 * float(slippage_bps))
        round_trip_cost_bps = entry_cost_bps + exit_cost_bps

        return CostEstimate(
            entry_cost_bps=entry_cost_bps,
            exit_cost_bps=exit_cost_bps,
            round_trip_cost_bps=round_trip_cost_bps,
            spread_bps=float(spread_bps),
            fees_bps=float(fee_bps),
            slippage_bps=float(slippage_bps),
            liquidity_role=liquidity_role,
        )