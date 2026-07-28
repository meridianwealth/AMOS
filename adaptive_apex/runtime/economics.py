from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.execution.cost_model import CostEstimate


@dataclass(frozen=True)
class TradeEconomics:
    expected_net_edge_bps: float
    edge_to_cost: float
    realistic_net_edge_bps: float
    realistic_edge_to_cost: float
    trade_score: float
    pass_trade: bool
    reason: str

    # Fix 2 §6.3 / conformance test T8: every economics-gate result carries
    # its cost/net amplification factor — how many bps of cost are being paid
    # per bp of net edge retained. Reported on rejections too: an amplification
    # figure on a rejected trade is what tells you whether the strategy was
    # marginal or was never near viable.
    cost_amplification: float = 0.0


def _amplification(round_trip_cost_bps: float, expected_net_edge_bps: float) -> float:
    """cost / net edge, defined as 0.0 when net edge is zero.

    A zero net edge makes the ratio undefined rather than infinite; it is
    reported as 0.0 and paired with a `reason` that already says the trade
    never got as far as having an edge.
    """
    if expected_net_edge_bps == 0.0:
        return 0.0
    return round_trip_cost_bps / expected_net_edge_bps


class EconomicsEngine:
    """
    Converts alpha + cost into trade economics and pass/fail gating.

    Raw metrics:
    - expected_net_edge_bps
    - edge_to_cost

    Realism-adjusted metrics:
    - realistic_net_edge_bps
    - realistic_edge_to_cost

    MVP policy:
    - use realism-adjusted edge for final gating if enabled

    NOTE ON DEFAULTS:
    With default haircut=0.25 and min_edge_to_cost=3.5, the gate effectively
    requires gross_edge_bps >= 14 × round_trip_cost_bps. This is intentionally
    defensive while v1 is known to be unprofitable. When v2 is calibrated
    against real evidence, these defaults should be retuned — most likely
    haircut=0.5 and min_edge_to_cost=2.0 on the realistic edge.
    """

    def __init__(
        self,
        min_net_edge_bps: float = 25.0,
        min_edge_to_cost: float = 3.5,
        min_confidence: float = 0.55,
        edge_realization_haircut: float = 0.25,
        use_realistic_edge_gate: bool = True,
    ):
        self.min_net_edge_bps = float(min_net_edge_bps)
        self.min_edge_to_cost = float(min_edge_to_cost)
        self.min_confidence = float(min_confidence)
        self.edge_realization_haircut = float(edge_realization_haircut)
        self.use_realistic_edge_gate = bool(use_realistic_edge_gate)

        # ── Bounds validation ─────────────────────────────────────────────
        # Prevent silent gate disablement via invalid config.
        if self.min_net_edge_bps < 0.0:
            raise ValueError(
                f"min_net_edge_bps must be >= 0.0, got {self.min_net_edge_bps}"
            )
        if self.min_edge_to_cost < 1.0:
            raise ValueError(
                f"min_edge_to_cost must be >= 1.0 (otherwise the gate accepts "
                f"trades with gross edge below cost), got {self.min_edge_to_cost}"
            )
        if not (0.0 <= self.min_confidence <= 1.0):
            raise ValueError(
                f"min_confidence must be in [0.0, 1.0], got {self.min_confidence}"
            )
        if not (0.0 < self.edge_realization_haircut <= 1.0):
            raise ValueError(
                f"edge_realization_haircut must be in (0, 1], "
                f"got {self.edge_realization_haircut}"
            )

    def evaluate(self, alpha: AlphaForecast, cost: CostEstimate) -> TradeEconomics:
        if alpha.direction != "long":
            return TradeEconomics(
                expected_net_edge_bps=0.0,
                edge_to_cost=0.0,
                realistic_net_edge_bps=0.0,
                realistic_edge_to_cost=0.0,
                trade_score=0.0,
                pass_trade=False,
                reason="NO_LONG_DIRECTION",
            )

        gross_edge_bps = float(alpha.gross_edge_bps)
        round_trip_cost_bps = float(cost.round_trip_cost_bps)

        if round_trip_cost_bps <= 0.0:
            return TradeEconomics(
                expected_net_edge_bps=0.0,
                edge_to_cost=0.0,
                realistic_net_edge_bps=0.0,
                realistic_edge_to_cost=0.0,
                trade_score=0.0,
                pass_trade=False,
                reason="INVALID_COST_ESTIMATE",
            )

        expected_net_edge_bps = gross_edge_bps - round_trip_cost_bps
        edge_to_cost = gross_edge_bps / round_trip_cost_bps

        realistic_net_edge_bps = expected_net_edge_bps * self.edge_realization_haircut
        realistic_edge_to_cost = edge_to_cost * self.edge_realization_haircut

        cost_amplification = _amplification(
            round_trip_cost_bps, expected_net_edge_bps
        )

        net_component = min(1.0, max(0.0, realistic_net_edge_bps / 200.0))
        ratio_component = min(1.0, max(0.0, realistic_edge_to_cost / 3.5))
        confidence_component = min(1.0, max(0.0, float(alpha.confidence)))

        trade_score = (
            0.50 * net_component +
            0.30 * ratio_component +
            0.20 * confidence_component
        )

        if float(alpha.confidence) < self.min_confidence:
            return TradeEconomics(
                expected_net_edge_bps=expected_net_edge_bps,
                edge_to_cost=edge_to_cost,
                realistic_net_edge_bps=realistic_net_edge_bps,
                realistic_edge_to_cost=realistic_edge_to_cost,
                trade_score=trade_score,
                pass_trade=False,
                cost_amplification=cost_amplification,
                reason="CONFIDENCE_TOO_LOW",
            )

        if self.use_realistic_edge_gate:
            if realistic_edge_to_cost < self.min_edge_to_cost:
                return TradeEconomics(
                    expected_net_edge_bps=expected_net_edge_bps,
                    edge_to_cost=edge_to_cost,
                    realistic_net_edge_bps=realistic_net_edge_bps,
                    realistic_edge_to_cost=realistic_edge_to_cost,
                    trade_score=trade_score,
                    pass_trade=False,
                    cost_amplification=cost_amplification,
                    reason="REALISTIC_EDGE_TO_COST_TOO_LOW",
                )

            if realistic_net_edge_bps < self.min_net_edge_bps:
                return TradeEconomics(
                    expected_net_edge_bps=expected_net_edge_bps,
                    edge_to_cost=edge_to_cost,
                    realistic_net_edge_bps=realistic_net_edge_bps,
                    realistic_edge_to_cost=realistic_edge_to_cost,
                    trade_score=trade_score,
                    pass_trade=False,
                    cost_amplification=cost_amplification,
                    reason="REALISTIC_NET_EDGE_TOO_LOW",
                )
        else:
            if edge_to_cost < self.min_edge_to_cost:
                return TradeEconomics(
                    expected_net_edge_bps=expected_net_edge_bps,
                    edge_to_cost=edge_to_cost,
                    realistic_net_edge_bps=realistic_net_edge_bps,
                    realistic_edge_to_cost=realistic_edge_to_cost,
                    trade_score=trade_score,
                    pass_trade=False,
                    cost_amplification=cost_amplification,
                    reason="EDGE_TO_COST_TOO_LOW",
                )

            if expected_net_edge_bps < self.min_net_edge_bps:
                return TradeEconomics(
                    expected_net_edge_bps=expected_net_edge_bps,
                    edge_to_cost=edge_to_cost,
                    realistic_net_edge_bps=realistic_net_edge_bps,
                    realistic_edge_to_cost=realistic_edge_to_cost,
                    trade_score=trade_score,
                    pass_trade=False,
                    cost_amplification=cost_amplification,
                    reason="NET_EDGE_TOO_LOW",
                )

        return TradeEconomics(
            expected_net_edge_bps=expected_net_edge_bps,
            edge_to_cost=edge_to_cost,
            realistic_net_edge_bps=realistic_net_edge_bps,
            realistic_edge_to_cost=realistic_edge_to_cost,
            trade_score=trade_score,
            pass_trade=True,
            cost_amplification=cost_amplification,
            reason="OK",
        )