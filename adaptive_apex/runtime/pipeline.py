from __future__ import annotations

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.compliance.sharia import ShariaComplianceGate
from adaptive_apex.features.engine import FeatureEngine
from adaptive_apex.alpha.base import BaseAlphaModel
from adaptive_apex.alpha.registry import get_strategy_class
from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.execution.cost_registry import as_of_date
from adaptive_apex.runtime.economics import EconomicsEngine
from adaptive_apex.runtime.kernel import Kernel, KernelInput, KernelDecision
from adaptive_apex.strategy.simple_v0 import SimpleV0Strategy
from adaptive_apex.runtime.types import PipelineResult
from adaptive_apex.config import (
    load_yaml,
    get_cost_config,
    get_economics_config,
    get_strategy_config,
)

# Apex is long-only per the compliance gate — there is no SELL_TO_CLOSE entry
# path to thread through, so the entry leg is always a BUY. Revisit if
# Milestone 13's strategy ever opens a short side.
ENTRY_SIDE = "BUY"

class RuntimePipeline:
    """
    Authoritative pre-trade orchestration pipeline.

    Owns:
    - compliance
    - features
    - alpha
    - cost
    - economics
    - kernel approval
    - intent construction

    Does not own:
    - execution
    - portfolio
    - lifecycle
    - attribution
    - reporting
    """

    def __init__(
        self,
        compliance_gate: ShariaComplianceGate | None = None,
        feature_engine: FeatureEngine | None = None,
        alpha_model: BaseAlphaModel | None = None,
        cost_model: CostModel | None = None,
        economics_engine: EconomicsEngine | None = None,
        kernel: Kernel | None = None,
        strategy: SimpleV0Strategy | None = None,
        config_path: str = "config/system.yaml",
    ):
        cfg = load_yaml(config_path)
        econ_cfg = get_economics_config(cfg)
        cost_cfg = get_cost_config(cfg)

        self.account_class = cost_cfg["account_class"]
        # See config/system.yaml: sizing happens after this point, so there is
        # no real notional to price against yet. Size-invariant under the only
        # registered schedule; load-bearing as soon as that stops being true.
        self.placeholder_notional_usd = cost_cfg["placeholder_notional_usd"]

        self.compliance_gate = compliance_gate or ShariaComplianceGate()
        self.feature_engine = feature_engine or FeatureEngine()

        if alpha_model is not None:
            self.alpha_model = alpha_model
        else:
            strat_cfg = get_strategy_config(cfg)
            StrategyClass = get_strategy_class(strat_cfg["active"])
            self.alpha_model = StrategyClass()

        self.cost_model = cost_model or CostModel()
        self.economics_engine = economics_engine or EconomicsEngine(
            min_net_edge_bps=econ_cfg["min_net_edge_bps"],
            min_edge_to_cost=econ_cfg["min_edge_to_cost"],
            min_confidence=econ_cfg["min_confidence"],
            edge_realization_haircut=econ_cfg["edge_realization_haircut"],
            use_realistic_edge_gate=econ_cfg["use_realistic_edge_gate"],
        )
        self.kernel = kernel or Kernel()
        self.strategy = strategy or SimpleV0Strategy()

    def process_market_event(
        self,
        instrument: InstrumentSpec,
        market_event: dict,
    ) -> PipelineResult:
        symbol = market_event["symbol"]
        venue = market_event["venue"]

        # Threaded from the event, never read off a clock (Milestone 3) — a
        # decision made in 2024 must resolve eligibility, like cost, against
        # what was known in 2024. Shared with the cost lookup below so a
        # missing `ts` fails once, at the point closest to the market event,
        # rather than differently depending on which gate runs first.
        as_of = as_of_date(market_event.get("ts"))

        compliance = self.compliance_gate.evaluate(instrument, as_of=as_of)
        if not compliance.allowed:
            # Compliance short-circuit: produce a typed KernelDecision so
            # downstream consumers see a consistent shape regardless of which
            # gate blocked the trade. alpha/cost/economics are None here
            # because the kernel was never reached.
            decision = KernelDecision(
                action="NO_TRADE",
                reasons=(compliance.reason,),
                alpha=None,
                cost=None,
                economics=None,
                alpha_diagnostics=None,
            )
            return PipelineResult(
                status="SKIPPED",
                stage="COMPLIANCE",
                symbol=symbol,
                venue=venue,
                compliance=compliance,
                features=None,
                alpha=None,
                cost=None,
                economics=None,
                decision=decision,
                intent=None,
            )

        features = self.feature_engine.enrich(market_event)

        alpha = self.alpha_model.forecast(features)
        alpha_diagnostics = (
            self.alpha_model.diagnose(features)
            if hasattr(self.alpha_model, "diagnose")
            else None
        )

        # Every cost figure below originates here and nowhere else. The
        # registry raises if this tuple has no measured schedule; that is the
        # intended failure, not something to catch and default around.
        #
        # `as_of` is threaded from the event, never read off a clock — a
        # decision made in 2024 must resolve against the schedule that was
        # known in 2024 (Fix 2 §5.2). `liquidity_role` is deliberately no
        # longer passed: it is a property of the resolved schedule, and a
        # caller-supplied one was R-002's transmission mechanism.
        cost = self.cost_model.estimate(
            instrument_id=instrument.symbol,
            venue=venue,
            account_class=self.account_class,
            size_usd=self.placeholder_notional_usd,
            as_of=as_of,
            purification_required=instrument.purification_required,
        )

        economics = self.economics_engine.evaluate(alpha, cost)

        decision = self.kernel.decide(
            KernelInput(
                compliance=compliance,
                features=features,
                alpha=alpha,
                cost=cost,
                economics=economics,
                alpha_diagnostics=alpha_diagnostics,
            )
        )

        intent = self.strategy.build_intent(
            symbol=symbol,
            decision=decision,
        )

        return PipelineResult(
            status="PROCESSED",
            stage="COMPLETE",
            symbol=symbol,
            venue=venue,
            compliance=compliance,
            features=features,
            alpha=alpha,
            cost=cost,
            economics=economics,
            decision=decision,
            intent=intent,
            # Cost provenance: the schedule identity, not just the figure, so
            # a recorded decision stays reproducible after a schedule changes
            # (Fix 2 §9, `test_run`). Milestone 2 reserved these fields.
            cost_source_values=cost.source_values,
            cost_resolved_bps=cost.round_trip_cost_bps,
            schedule_effective_from=cost.schedule_effective_from,
            schedule_recorded_at=cost.schedule_recorded_at,
        )