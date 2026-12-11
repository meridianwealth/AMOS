from __future__ import annotations

import math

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
    ~~With default haircut=0.25 and min_edge_to_cost=3.5, the gate effectively
    requires gross_edge_bps >= 14 x round_trip_cost_bps. This is intentionally
    defensive while v1 is known to be unprofitable. When v2 is calibrated
    against real evidence, these defaults should be retuned - most likely
    haircut=0.5 and min_edge_to_cost=2.0 on the realistic edge.~~

    **RETUNED 2026-08-21 UNDER R-ECON-1 (Hussain), AND KEPT AFTER THE
    MEASUREMENT BELOW WAS PUT TO HIM.** The retune was applied, measured,
    reverted, reported, and then REAFFIRMED. It is in force on its own
    merits - v1 withdrawn, S023 calibrated - and NOT on the belief that it
    unblocks anything, because it does not.

    **THIS IS RECORDED AS A DELIBERATE DECISION TAKEN AGAINST A KNOWN NULL
    RESULT.** A later reader must not infer that the retune was expected to
    move coverage: it was measured first and shown not to, and was kept
    anyway because the BAR IS NOW WHERE THE EVIDENCE IS. Anyone re-opening
    this should argue about the bar, not about the twelve scenarios.

    **WHAT THE MEASUREMENT SHOWED.** The harness's alpha produces
    `gross_edge_bps=140.4` against a resolved cost of 80.0 - an edge-to-cost
    of **1.755**. The retune drops the effective bar from 14x to 4x, and
    1.755 does not clear 4x. It does not clear 2.67x either (haircut 0.75).
    Solving for what WOULD admit it: haircut 1.0 and min_edge_to_cost 1.75 -
    believe every basis point of a backtest and require the edge to exceed
    cost by 75%. **No defensible setting of these two parameters unblocks
    the suite**, so #54 is not a threshold problem.

    **IT IS A SIGNAL PROBLEM, AND THE SIGNAL IS INVALID.** The 140.4bps comes
    from `model_name='trend_breakout_v1'`, which is RULED INVALID under
    R-BV-1 (the data-fabricating path). The twelve order-gated scenarios are
    therefore blocked behind an alpha model the estate has already
    disqualified - which is a different finding from "the gate is too tight",
    and one no threshold change reaches.

    **AND IT BROKE E1-3**, which is not incidental: E1-3 tests a hypothesis
    the cost used to KILL being re-evaluated when cost falls. Moving the
    gate moves which hypotheses are killed, so that scenario is sensitive to
    this parameter BY DESIGN. A retune that bought no coverage and cost a
    passing scenario is a regression under the standing rule.

    *Dated note, 2026-12-11 (CL-1161 / CL-1136, F74, session A6):* the
    attribution above was measured as wrong. The retune did not stop E1-3's
    hypothesis being killed: at haircut 0.5 this gate still REFUSES it before
    the cut (REALISTIC_EDGE_TO_COST_TOO_LOW, realistic e2c 0.8775, net 30.2bp)
    and PASSES it after (e2c 4.39, net 62.2bp). What broke E1-3 was
    `runtime/fee_change.py` judging "refused" by net edge against
    `min_net_edge_bps` alone, one limb of this gate; it now reads this
    engine's own `pass_trade` on each date. Nothing in this module changed.
    The scenario's 140.4bp still comes from `trend_breakout_v1`, ruled
    invalid above, so E1-3's PASS is evidence about the reconsideration
    mechanism, not about any alpha (research/R-CL1161-fee-change-verdict.md).

    ~~**RETUNED 2026-08-21, under R-ECON-1 (Hussain).** Both
    conditions this note set for itself are met: v1 is withdrawn, and S023 is
    calibrated against real evidence at a measured realistic edge-to-cost of
    3.98-4.16.

    haircut=0.5 and min_edge_to_cost=2.0 give an effective bar of
    **gross_edge_bps >= 4 x round_trip_cost_bps** (the bar is
    min_edge_to_cost / haircut, because realistic_edge_to_cost is the raw
    ratio multiplied by the haircut). That sits ON S023's measurement rather
    than below it.~~ *(Strike closed 2026-10-14, L26 (b): it was opened when
    the header paragraph above superseded these two paragraphs (commit
    8eecb96) and never closed, so it read as striking the rest of this
    docstring. It closes here because the header restates both - the retune
    and the 14x-to-4x bar - and restates nothing below this point.)*

    **WHY 0.5 AND NOT 0.75.** 0.5 is the standard practitioner haircut for
    backtest-to-live, and published degradation for well-built systems is
    10-50%. 0.75 is defensible on IMPLEMENTATION grounds alone - slippage,
    the price moving during execution - which is what `edge_realization`
    names.

    But Harvey & Liu's finding is that a flat haircut is the wrong instrument
    for SELECTION bias, which needs a non-linear correction in the number of
    trials. **That is KC4's job** (Hansen's SPA, R-KILL-1), ~~and KC4 IS NOT
    BUILT: R-KILL-2 leaves its parameters unruled. So today this haircut is
    carrying both jobs whether or not it was designed to, and moving to 0.75
    would drop selection protection that KC4 has not yet arrived to replace.~~

    **0.75 is RULED IN ADVANCE and gated on KC4 going live** - see R-ECON-2,
    ~~which is PENDING_TRIGGER rather than a suggestion,~~ so the change
    happens by decision rather than by drift.

    *Dated correction, 2026-10-14 (L26 (b), F25's fold; ledger addendum of
    this date).* The two struck claims were false when read, and are struck
    rather than rewritten. (1) KC4 is BUILT and DECIDES: R-KILL-2 is ruled,
    `scripts/loop_background.py` sets `final = state == "PASSED" and kc4`,
    and `adaptive_apex/testing/intake.py` halts on a feed row without
    `final_pass`, so nothing reaches paper without KC4. (2) R-ECON-2 is
    registered IN_FORCE with a mechanical `trigger_condition`
    (`adaptive_apex/governance/ruling_register.py`); PENDING_TRIGGER would
    mean not ratified. Its trigger measured TRUE on 2026-10-07 (ledger
    addendum 629) and its consequent - this haircut to 0.75 - is UNAPPLIED:
    a money-path value, raised to Hussain as ADD-672.L26.a and pinned by
    `tests/test_cl115_cited_rulings.py` until the act that changes it. So
    0.5 is today the value in force because the consequent is unapplied, not
    because KC4 is absent. The grade-A evidence on realised versus backtested
    Sharpe points BELOW 0.5, not up to 0.75: McLean & Pontiff (JF 2016)
    measure 26% lower returns out of sample and 58% lower after publication
    across 97 predictors; Suhonen, Lennkh & Perez (JPM 2017) measure a median
    73% Sharpe deterioration from backtest to live over 215 bank strategies.
    A selection correction such as KC4 addresses the first of those and not
    the decay or the costs (`research/R-CL242-sitting-reach.md` §5).

    **A LIMITATION BOTH FIGURES SHARE.** Apex has ONE real fill in its
    history (STRATEGY_HISTORY.md SS32). Neither 0.5 nor 0.75 is measured
    against Apex's own execution; both are borrowed from the literature. The
    first genuine fill series should replace this parameter rather than
    confirm it.
    """

    def __init__(
        self,
        min_net_edge_bps: float = 25.0,
        min_edge_to_cost: float = 2.0,
        min_confidence: float = 0.55,
        edge_realization_haircut: float = 0.5,
        use_realistic_edge_gate: bool = True,
    ):
        self.min_net_edge_bps = float(min_net_edge_bps)
        self.min_edge_to_cost = float(min_edge_to_cost)
        self.min_confidence = float(min_confidence)
        self.edge_realization_haircut = float(edge_realization_haircut)
        self.use_realistic_edge_gate = bool(use_realistic_edge_gate)

        # ── Bounds validation ─────────────────────────────────────────────
        # Prevent silent gate disablement via invalid config.
        # F286 / CL-1229: finite first. `nan < 0.0` and `nan < 1.0` are False,
        # so a NaN threshold passed the checks below and its arm never refused.
        for _name in ("min_net_edge_bps", "min_edge_to_cost", "min_confidence",
                      "edge_realization_haircut"):
            if not math.isfinite(getattr(self, _name)):
                raise ValueError(
                    f"{_name} must be a finite number, got {getattr(self, _name)}")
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

        # F286 / CL-1229: every refusal below is a `<` comparison, False for
        # NaN, so a NaN or infinite forecast or cost passed as OK. An input
        # the gate cannot compare is refused by name, before any arithmetic.
        if not all(math.isfinite(v) for v in (
                gross_edge_bps, round_trip_cost_bps, float(alpha.confidence))):
            return TradeEconomics(
                expected_net_edge_bps=0.0,
                edge_to_cost=0.0,
                realistic_net_edge_bps=0.0,
                realistic_edge_to_cost=0.0,
                trade_score=0.0,
                pass_trade=False,
                reason="NON_FINITE_INPUT",
            )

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