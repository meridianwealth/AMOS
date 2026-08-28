"""The research budget by prior strength — 50/35/15, re-ruled only on survival.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spec's `tier_budget` node — the
station that decides where the loop's tries go — existed only as a line in
the YAML. R-CL-14 rules the numbers and the mechanics; nothing implemented
either.

THE OPENING SPLIT IS A RULING, NOT A MEASUREMENT
=================================================
R1 — BASIS: **primary source cited** — R-CL-14: *"the opening trial-budget
split is 50/35/15 across KK/KU/UU."* The register's entry marks it "RULING,
not measured", and this module carries it the same way: a constant with the
ruling's id on it, never a tunable.

RE-RULING: SURVIVAL COUNTS, SHRUNK, FLOORED — AND REFUSED UNTIL RULED
======================================================================
R-CL-14: re-ruled each phase from realised forward SURVIVAL COUNTS — never
returns or P&L, consistent with the no-rotation rule — SHRUNK toward the
opening prior, and not at all until a minimum forward count exists per tier.

Three consequences, each enforced:

* **The input type admits only counts.** `re_rule` takes integers per tier —
  spawned and survived — and there is no argument a return series could
  arrive through. The temptation is unrepresentable, the same construction as
  the shape map's score-free lookup.
* **The minimum forward count is REQUIRED with provenance** — it is on the
  spec's own `unmeasured_numbers` list, and a default here would measure it
  silently. Below the minimum on ANY tier, the whole re-ruling refuses:
  re-ruling two tiers on evidence and one on its prior would move budget
  between them on asymmetric information.
* **The shrinkage weight is REQUIRED with provenance** — R-CL-14 names the
  direction ("shrunk toward the opening prior") and no weight, exactly as
  R-CL-18's shrinkage rulings name direction without figure. A hard-coded
  weight would be a threshold set by a build.

The arithmetic, once admitted: each tier's survival RATE is blended with its
prior share — `share = w * prior + (1 - w) * rate_normalised` — and the
result renormalised so the three still sum to one. Rates, not raw counts,
so a tier that was given more tries does not win budget merely for having
been given more tries.

DETERMINISM
===========
Pure arithmetic. No clock, no randomness, no I/O.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

#: R-CL-14's opening split. A RULING, not a measurement, and not a tunable.
OPENING_SPLIT = {"known_known": 0.50, "known_unknown": 0.35,
                 "unknown_unknown": 0.15}

TIERS = tuple(OPENING_SPLIT)


class TierBudgetMisuse(Exception):
    """The budget was asked to move on evidence it does not have."""


@dataclass(frozen=True)
class TierReRuling:
    """One phase's re-ruled split, and everything it rests on."""

    split: Mapping
    survival_rates: Mapping
    shrinkage_weight: float
    basis: str


def opening_split() -> dict:
    """The ruled opening. Returned as a copy so nobody edits the ruling."""
    return dict(OPENING_SPLIT)


def re_rule(*, spawned: Mapping, survived: Mapping,
            minimum_forward_count: int,
            minimum_forward_count_provenance: str,
            shrinkage_weight: float,
            shrinkage_weight_provenance: str) -> TierReRuling:
    """One phase's re-ruling, from survival counts alone."""
    if not (minimum_forward_count_provenance or "").strip():
        raise TierBudgetMisuse(
            "the minimum forward count is on the spec's unmeasured list; "
            "supplying one without provenance measures it silently (R1)")
    if not (shrinkage_weight_provenance or "").strip():
        raise TierBudgetMisuse(
            "R-CL-14 names the shrinkage DIRECTION and no weight; a weight "
            "without provenance is a threshold set by a build")
    if not 0.0 <= shrinkage_weight <= 1.0:
        raise TierBudgetMisuse(
            f"shrinkage weight {shrinkage_weight} is not a blend in [0, 1]")
    if set(spawned) != set(TIERS) or set(survived) != set(TIERS):
        raise TierBudgetMisuse(
            f"counts must cover exactly the three tiers {TIERS}; a missing "
            "tier would silently keep its prior while the others move")

    rates = {}
    for tier in TIERS:
        n, k = int(spawned[tier]), int(survived[tier])
        if k > n:
            raise TierBudgetMisuse(
                f"{tier}: {k} survived of {n} spawned — more survivors than "
                "tries is a counting defect, not a good phase")
        if n < minimum_forward_count:
            raise TierBudgetMisuse(
                f"{tier}: {n} forward strategies against a minimum of "
                f"{minimum_forward_count} ({minimum_forward_count_provenance}). "
                "The WHOLE re-ruling refuses — re-ruling two tiers on "
                "evidence and one on its prior would move budget between "
                "them on asymmetric information. The split stays at its "
                "prior until every tier clears the floor.")
        rates[tier] = k / n if n else 0.0

    total_rate = sum(rates.values())
    if total_rate == 0:
        # Every tier died. The evidence says nothing about RELATIVE merit,
        # and a 0/0/0 renormalisation would invent one. Hold the prior.
        return TierReRuling(
            split=opening_split(), survival_rates=dict(rates),
            shrinkage_weight=1.0,
            basis=("every tier's survival was zero: relative merit is "
                   "unmeasured, so the split holds at the opening prior — "
                   "shrinkage weight forced to 1.0, stated rather than "
                   "silently applied"))

    normalised = {t: rates[t] / total_rate for t in TIERS}
    blended = {t: shrinkage_weight * OPENING_SPLIT[t]
               + (1.0 - shrinkage_weight) * normalised[t] for t in TIERS}
    scale = sum(blended.values())
    split = {t: blended[t] / scale for t in TIERS}
    return TierReRuling(
        split=split, survival_rates=dict(rates),
        shrinkage_weight=shrinkage_weight,
        basis=(f"survival rates {rates} normalised and blended toward the "
               f"R-CL-14 prior at w={shrinkage_weight} "
               f"({shrinkage_weight_provenance}); counts, never P&L"))
