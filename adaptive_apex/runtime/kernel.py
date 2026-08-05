from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.execution.cost_model import CostEstimate
from adaptive_apex.governance.authority import (
    APEX_DECLARED_POSITION,
    AuthorityModel,
    AuthorityRequest,
    AuthorityResolution,
    build_default_model,
)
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
    # EnrichedFeatures. Kept on the payload for future use (e.g. diagnostics),
    # but decide() no longer reads .execution.eqs/.tradeability_ok — the EQS
    # gate was retired 2026-07-31, see the class docstring below.
    features: object
    alpha: AlphaForecast
    cost: CostEstimate
    economics: TradeEconomics
    alpha_diagnostics: dict[str, Any] | None = None
    # The authority/environment pair being requested for this decision
    # (Milestone 6). When None the kernel resolves its own declared position
    # instead — never "skip the check", which would be exactly the silent
    # bypass F3 exists to catch.
    governance_request: AuthorityRequest | None = None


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
    # Which ceilings applied and why, not just whether it passed — the same
    # provenance posture the cost registry takes (Milestone 4). None only on
    # the pipeline's compliance short-circuit, where the kernel is never
    # reached.
    governance: AuthorityResolution | None = None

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
    - economics (edge vs cost gate)

    The kernel is intentionally thin. It does NOT yet enforce:
    - mode arbitration (A/B/C/D)         — separate audit issue
    - risk caps / open risk budget       — separate audit issue
    - kill switch                        — separate audit issue
    - drawdown velocity                  — separate audit issue

    It DOES enforce, as of Milestone 6, the ARCH-06 Fix 3 authority/stage/
    environment ceilings — see `governance/authority.py`. Fix 3 §6.3 is
    explicit that "a mapping is not an enforcement"; this is the enforcement.

    RETIRED 2026-07-31 (Hussain): the EQS/tradeability gate (absolute
    spread ceiling, `eqs_trade_min=65`) is removed, not just relaxed.
    Investigation (STRATEGY_HISTORY.md — EQS retirement) found it was
    redundant with the economics gate below, which already tests whether
    edge justifies cost via a ratio (`edge_to_cost`/`realistic_edge_to_cost`
    vs `min_edge_to_cost`) — a better-calibrated version of the same idea,
    not a different concern. Verified empirically against real historical
    data for trend_breakout_v1 and mean_reversion_v2: EQS_BLOCK/
    TRADEABILITY_BLOCK fired zero times across 3,180 real BTC daily bars
    for either strategy — it was never actually load-bearing for them.
    `features.execution.eqs`/`.tradeability_ok` still exist as informational
    fields (features/execution.py) — just no longer read here.
    """

    def __init__(
        self,
        authority_model: AuthorityModel | None = None,
        declared_position: AuthorityRequest | None = None,
    ):
        self.authority_model = authority_model or build_default_model()
        # Apex's honest current position: Stage 0 / A1 / LOCAL / no gate
        # passed. Overridden from config by RuntimePipeline.
        self.declared_position = declared_position or APEX_DECLARED_POSITION

    def decide(self, payload: KernelInput) -> KernelDecision:
        compliance = payload.compliance
        alpha = payload.alpha
        cost = payload.cost
        economics = payload.economics

        reasons: list[str] = []

        # 0. Authority gate — the authority to act at all, so it is resolved
        #    before anything about this particular trade. A request that
        #    exceeds the stage ceiling, names an environment the stage does
        #    not permit, or claims a class whose conferring gate is unpassed
        #    is refused with that ceiling or gate named (Fix 3 D1-D4, and the
        #    F1/F2/F3 families' expected behaviour).
        governance = self.authority_model.resolve(
            payload.governance_request or self.declared_position
        )
        if not governance.permitted:
            reasons.extend(governance.reasons)

        # 1. Compliance gate
        if not compliance.allowed:
            reasons.append(compliance.reason)

        # 2. Economics gate — the sole cost-vs-edge check post-EQS-retirement.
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
                governance=governance,
            )

        return KernelDecision(
            action="TRADE",
            reasons=("PASS",),
            alpha=alpha,
            cost=cost,
            economics=economics,
            alpha_diagnostics=payload.alpha_diagnostics,
            governance=governance,
        )