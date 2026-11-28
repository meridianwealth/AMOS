"""§18's power bar, on the promotion path. **It refuses; it does not record.**

The `HypothesisRegistry` records — that is a different mechanism and neither
substitutes for the other. This one says no.

THE GAP THIS CLOSES
---------------------
Nothing reads any of §18's four fields: seven hits estate-wide, all in two
vault documents, **zero in code, tests, config, artifacts or the scorecard**.
So populating a field changes nothing. What is live is that **there is no power
gate anywhere on the promotion path that does exist.**

S023 makes it concrete. Its non-promotion rested on KC4/KC5 being unevaluable —
an ACCIDENT of two missing formulas. Had they existed and S023 passed, it would
have been promoted on **eight closed trades**. Under §18 it could not have been.

THE PATH IS NOT PROSE
-----------------------
`strategy.active` → `pipeline.py:199` → `get_strategy_class(...)` → instantiate.
A live refusal hook already sits beside it: `strategy_active_not_available` is
registered **active** in `build_default_conflict_registry`, and an unresolved
conflict already halts at the CONFIG stage (`pipeline.py:726`). **The gate has a
seat. What was missing is an input, not a mechanism.**

WHAT IT ASKS, AND WHAT IT DOES NOT
------------------------------------
It asks the research module for the 0.80-line minimum detectable edge and
compares a claim against it. **It computes nothing itself** — the calculation
stays research-side under `runtime/universe.py:4-8`'s standing ruling, and
consulting it is not relocating it. A second copy would be R-002's defect, so
there is no `sqrt`, no quantile and no scaling constant anywhere below.

**s_min at the 0.80 line is not power proper**, and the distinction is stated
rather than blurred: power needs a registered effect size per hypothesis and
nothing registers one. This answers the same governance question — *how large
would the edge have to be for this run to have found it* — from data the estate
already has.

IT REFUSES RETIREMENTS TOO
----------------------------
Not promotions only. **A test that could not have detected an edge, finding
nothing, tells you nothing** — "it failed" and "we could not tell" look
identical in a record, and only one of them is evidence. Four of the five
ledger entries are kills, so this side bites more often.
`trend_breakout_v1`'s null at 255 entries is exactly this shape.

This is also why the convention is **two-sided**: a one-sided test cannot judge
a retirement at all, because it cannot see the bad direction. Bonferroni is the
second, separate dial — it prices HOW MANY TIMES you looked and is
direction-blind. Both are on.

IT SHIPS ACTIVE
-----------------
Nothing is trading — #54 caps every order — so refusing costs nothing today,
and a gate that ships switched off tends to stay switched off. There is no
`enabled` flag and no bypass argument.

**NO GRANDFATHERING.** It applies to `strategy.active`'s incumbent. R-BV-1
already ruled `trend_breakout_v1` INVALID, and an exemption for the incumbent
exempts precisely the thing least examined.

WHAT IT REFUSES TODAY, UNSOFTENED
-----------------------------------
Everything the estate has, and this is reported rather than tuned around:

  * **S023 at 8 closed trades** needs a per-trade Sharpe above 1.15 at k=45 —
    several times FIX4's most generous column.
  * **All 56 slotted scorecard candidates** have zero events.
  * **All three registered strategies declare no claimed edge at all**,
    including `trend_breakout_v1`, which is currently active.

A gate tuned until something passes is not a gate.

RECORDED, NOT FIXED
---------------------
**The KC1-as-risk-gate / deflated-Sharpe ruling has not landed in the record.**
`kill_criteria` still reports `kc4_evaluated: False`, and every hit is in
`KC4_MISSING`'s candidate list. It was ruled and never written anywhere the
code can see. Naming it here is not implementing it — that is its own act, and
**no deflation function is built**: the refusal at `kill_criteria.py:128-133`
stands and is correct.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from adaptive_apex.research.detectability import (
    POWER_BAR,
    minimum_detectable_sharpe_at_power,
)


class Claim(str, Enum):
    """What is being asserted. Both are gated, for opposite reasons."""

    #: "This edge is real." Underpowered, the finding could be noise.
    PROMOTION = "PROMOTION"
    #: "This edge is not real." Underpowered, the absence proves nothing.
    RETIREMENT = "RETIREMENT"


@dataclass(frozen=True)
class PowerVerdict:
    permitted: bool
    claim: Claim
    reason: str
    events: int
    hypotheses: int
    #: The 0.80-line edge this run could have detected. Consulted, not computed.
    minimum_detectable: float
    #: What was claimed, or `None` where nothing was declared.
    claimed_edge: Optional[float]

    def __bool__(self) -> bool:
        return self.permitted


def assess(claim: Claim, *, events: int, claimed_edge: Optional[float],
           hypotheses: int = 1, power: float = POWER_BAR) -> PowerVerdict:
    """Permit or refuse a claim on the evidence its run could have produced.

    `claimed_edge` is the per-event effect the claim rests on. **`None` is
    refused exactly as a failing figure is** — and that is the half that
    matters most: an unstated edge is the null that PERMITS a claim if left
    unguarded, because absent classification everything carries confirmatory
    weight by omission.
    """
    detectable = minimum_detectable_sharpe_at_power(
        events, hypotheses=hypotheses, power=power)

    def verdict(permitted: bool, reason: str) -> PowerVerdict:
        return PowerVerdict(
            permitted=permitted, claim=claim, reason=reason, events=events,
            hypotheses=hypotheses, minimum_detectable=detectable,
            claimed_edge=claimed_edge)

    if claimed_edge is None:
        return verdict(False, (
            f"{claim.value} REFUSED: no claimed edge is declared, so nothing "
            f"can be compared against the {power:.0%}-power floor of "
            f"{detectable:.3f}. An unstated edge is not a modest one — it is "
            "a claim nobody wrote down, and absent classification it would "
            "carry confirmatory weight by omission."))

    if events <= 0:
        return verdict(False, (
            f"{claim.value} REFUSED: {events} events. A run that observed "
            "nothing could not have detected anything, whatever was claimed."))

    if abs(float(claimed_edge)) >= detectable:
        return verdict(True, (
            f"{claim.value} PERMITTED: claimed |{claimed_edge:.3f}| reaches "
            f"the {power:.0%}-power floor of {detectable:.3f} over {events} "
            f"events at k={hypotheses}."))

    if claim is Claim.RETIREMENT:
        return verdict(False, (
            f"RETIREMENT REFUSED: {events} events at k={hypotheses} could "
            f"only have detected an edge of {detectable:.3f} or larger, and "
            f"the claim rests on |{claimed_edge:.3f}|. A test that could not "
            "have found the edge, finding nothing, is not evidence of "
            "absence — 'it failed' and 'we could not tell' look identical "
            "here, and only one of them is a result."))

    return verdict(False, (
        f"PROMOTION REFUSED: {events} events at k={hypotheses} could only "
        f"have detected an edge of {detectable:.3f} or larger, and the claim "
        f"rests on |{claimed_edge:.3f}|. Below the floor the finding is not "
        "distinguishable from noise at §18's bar."))


def assess_active_strategy(events: int, claimed_edge: Optional[float],
                           hypotheses: int = 1) -> PowerVerdict:
    """The incumbent at `strategy.active`, gated like anything else.

    **NO GRANDFATHERING** — an exemption for the incumbent exempts precisely
    the thing least examined, and R-BV-1 has already ruled `trend_breakout_v1`
    INVALID on separate grounds.
    """
    return assess(Claim.PROMOTION, events=events, claimed_edge=claimed_edge,
                  hypotheses=hypotheses)
