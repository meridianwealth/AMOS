from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.execution.cost_model import CostEstimate
from adaptive_apex.runtime.economics import TradeEconomics


# ─────────────────────────────────────────────────────────────────────────────
# Typed input and output
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class KernelInput:
    """
    Typed input contract for Kernel.decide().
    """
    compliance: object       # ComplianceResult (has .allowed and .reason)
    features: object         # EnrichedFeatures (has .execution.eqs / .tradeability_ok)
    alpha: AlphaForecast
    cost: CostEstimate
    economics: TradeEconomics
    alpha_diagnostics: dict[str, Any] | None = None


@dataclass(frozen=True)
class KernelDecision:
    """
    Typed output of a decision in the runtime pipeline.

    Used in two scenarios:
    1. Kernel.decide() returns this with all fields populated.
    2. Pipeline short-circuit (compliance block) returns this with
       alpha/cost/economics = None — the kernel was never reached.

    Frozen — downstream code cannot mutate the decision. Required for audit
    trail integrity.

    Consumers can safely read decision.action and decision.reasons in all
    scenarios. Reading decision.alpha (or cost/economics) requires a None
    check unless action == "TRADE", because compliance-block decisions
    do not populate those fields.
    """
    action: Literal["TRADE", "NO_TRADE"]
    reasons: tuple[str, ...]
    alpha: AlphaForecast | None = None
    cost: CostEstimate | None = None
    economics: TradeEconomics | None = None
    alpha_diagnostics: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if self.action == "NO_TRADE" and not self.reasons:
            raise ValueError(
                "KernelDecision(action='NO_TRADE') requires a non-empty reasons tuple"
            )
        if self.action == "TRADE" and self.reasons != ("PASS",):
            raise ValueError(
                "KernelDecision(action='TRADE') requires reasons == ('PASS',), "
                f"got {self.reasons!r}"
            )


# ─────────────────────────────────────────────────────────────────────────────
# Kernel
# ─────────────────────────────────────────────────────────────────────────────

class Kernel:
    """
    Final trade approval layer.

    The kernel does not create edge.
    It validates whether a proposed trade passes:
    - compliance
    - execution quality (tradeability + EQS minimum)
    - economics (edge vs cost gate)

    The kernel is intentionally thin. It does NOT yet enforce:
    - mode arbitration (A/B/C/D)         — separate audit issue
    - risk caps / open risk budget       — separate audit issue
    - kill switch                        — separate audit issue
    - drawdown velocity                  — separate audit issue
    """

    def __init__(self, eqs_trade_min: float = 65.0):
        if not (0.0 <= eqs_trade_min <= 100.0):
            raise ValueError(
                f"eqs_trade_min must be in [0.0, 100.0], got {eqs_trade_min}"
            )
        self.eqs_trade_min = float(eqs_trade_min)

    def decide(self, payload: KernelInput) -> KernelDecision:
        compliance = payload.compliance
        features = payload.features
        alpha = payload.alpha
        cost = payload.cost
        economics = payload.economics

        reasons: list[str] = []

        # 1. Compliance gate
        if not compliance.allowed:
            reasons.append(compliance.reason)

        # 2. Execution / tradability gate
        if not features.execution.tradeability_ok:
            reasons.append("TRADEABILITY_BLOCK")

        if features.execution.eqs < self.eqs_trade_min:
            reasons.append("EQS_BLOCK")

        # 3. Economics gate
        if not economics.pass_trade:
            reasons.append(economics.reason)

        if reasons:
            return KernelDecision(
                action="NO_TRADE",
                reasons=tuple(reasons),
                alpha=alpha,
                cost=cost,
                economics=economics,
                alpha_diagnostics=payload.alpha_diagnostics,
            )

        return KernelDecision(
            action="TRADE",
            reasons=("PASS",),
            alpha=alpha,
            cost=cost,
            economics=economics,
            alpha_diagnostics=payload.alpha_diagnostics,
        )