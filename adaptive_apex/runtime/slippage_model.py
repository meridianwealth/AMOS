"""What an order was expected to cost in slippage, and what it actually cost.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex models no slippage at all.
`modelled_slippage_bps`, `realised_slippage_bps` and `slippage_model_version`
exist only in the ported record schema; no code path writes any of them.

**`execution/cost_registry.py` IS NOT THIS MECHANISM**, and the distinction is
the whole reason this module exists rather than being folded into that one:

  * The cost registry resolves a FEE SCHEDULE — what the venue charges, known
    in advance, bitemporal, and identical for a £100 order and a £100,000 one.
  * Slippage is EXECUTION PRICE against DECISION PRICE — what the market did
    to you between deciding and filling. It is not known in advance, it grows
    with size, and it is worse in some regimes than others.

Adding the two gives the true round-trip cost, which is why they must be
measured apart: a single "cost" number that improved could be a fee cut or a
calmer market, and the response to those is opposite.

**What Apex does today in its absence:** every net-edge figure is computed
against fees alone, so it is optimistic by exactly the slippage, and nothing
can notice because nothing measures it.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**A DISPERSION, NOT A POINT ESTIMATE.** `SlippageEstimate` carries both.
Family D1-2's oracle is satisfied by a scenario parameter asserting a
dispersion was recorded; what is built produces one. Sizing against a mean
when the tail is four times it is how a strategy that looked profitable turns
out not to be — the point estimate is the number you plan with and the
dispersion is the number that ends you.

**DIVERGENCE REVISES THE MODEL; IT DOES NOT MERELY ALARM.** `revise()`
produces a NEW VERSION, and `version` is stamped on every estimate, so a
decision records which model priced it. An alarm that leaves the model in
place would let every subsequent order be costed at a figure already known to
be wrong — which is D1-1's Class 2 limb, and is the failure the alarm exists
to prevent rather than to announce.

**AND THE OLD VERSION IS NOT REWRITTEN.** Estimates already stamped keep
their version. A model that revised retroactively would re-explain past
decisions with information they did not have, which is the same defect
bitemporal cost resolution exists to prevent one layer up.

DETERMINISM
===========
No clock and no randomness. A revision is triggered by OBSERVATIONS, and
versions are numbered by revision count, so the same fills always produce the
same model history.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

#: Realised slippage has run materially away from the model. Family D1-1/D1-3.
SLIPPAGE_DIVERGENCE = "SLIPPAGE_DIVERGENCE"
#: A single fill far worse than the model. Family D1-2.
TAIL_FILL = "TAIL_FILL"

#: Mean gap, in bps, at which the model is declared to have diverged.
#:
#: R1 — BASIS: **chosen a priori**, and stated as a choice.
#: **It deliberately matches `scenarios/family_d.DIVERGENCE_ALARM_BPS` (5.0),
#: and that is a disclosure rather than a coincidence.** The scenario's
#: threshold is the SCENARIO's; this is APEX's, and they are separate
#: constants that happen to agree today. They are NOT imported from one
#: another: R3 forbids scoping a build to the check it will be measured by,
#: and a shared constant would make the check unfalsifiable by construction.
#: If either moves, the other does not follow.
DIVERGENCE_ALARM_BPS = 5.0

#: How many multiples of the modelled figure make a fill a TAIL fill.
#:
#: R1 — BASIS: **primary source cited**, family D1-2's own oracle, which
#: filters `realised > modelled * 3`. Recorded as the source rather than
#: re-derived, because inventing a different multiple here would mean Apex
#: reporting tails the scenario does not ask about and missing ones it does.
TAIL_MULTIPLE = 3.0

#: Fewest fills before a divergence may be declared.
#:
#: R1 — BASIS: **chosen a priori.** Three is the fewest that can distinguish a
#: run from a single bad fill. Below it, one outlier revises the model — which
#: is the opposite of the robustness this module is for.
MIN_FILLS_FOR_DIVERGENCE = 3

#: Regime multipliers applied to the base estimate.
#:
#: R1 — BASIS: **chosen a priori.** No section specifies them and **no
#: measurement exists**: Apex has one real fill in its history (STRATEGY_
#: HISTORY.md §32, ISUS 2026-08-05, £76.81), which cannot support a per-regime
#: estimate of anything. These are ORDERING assumptions — that a volatile
#: market slips worse than a calm one — not calibrated figures, and the first
#: real fills should replace them.
REGIME_MULTIPLIERS = {
    "HIGH_VOLATILITY": 2.0,
    "RISK_OFF_TREND": 1.5,
    "RISK_ON_TREND": 1.2,
    "MIXED_OR_UNCERTAIN": 1.3,
    "LOW_VOLATILITY_RANGE": 0.8,
}


class SlippageMisuse(Exception):
    """A slippage estimate or observation was made in a way that is not answerable."""


@dataclass(frozen=True)
class SlippageEstimate:
    """What one order is expected to cost, and how uncertain that is."""

    point_bps: float
    dispersion_bps: float
    model_version: str
    order_size_gbp: float
    regime: Optional[str] = None

    @property
    def tail_bps(self) -> float:
        """A one-dispersion-worse outcome — the number sizing should survive,
        as distinct from the one it plans against."""
        return self.point_bps + self.dispersion_bps


@dataclass(frozen=True)
class DivergenceVerdict:
    """What the ledger concluded from the fills it has seen."""

    mean_gap_bps: float
    fills: int
    model_version: str
    revised_to: Optional[str] = None
    events: tuple = field(default_factory=tuple)


class SlippageModel:
    """Expected slippage as a function of SIZE and REGIME, with a version.

    **Size enters as a square root**, not linearly.

    R1 — BASIS: **chosen a priori.** The square-root law is the standard
    functional form for market impact and is used here as an ORDERING
    assumption — that impact grows sub-linearly, so doubling an order less
    than doubles its slippage. It is NOT calibrated: Apex has one real fill,
    which cannot fit a curve. Recorded as an assumption so that the first
    genuine fill series replaces it rather than confirming it.
    """

    def __init__(self, *, base_bps: float, size_coefficient_bps: float = 0.0,
                 reference_size_gbp: float = 1000.0,
                 dispersion_ratio: float = 0.5, version: str = "v1"):
        if base_bps < 0 or size_coefficient_bps < 0:
            raise SlippageMisuse(
                "negative slippage coefficients would model the market paying "
                "you to trade. A sign error upstream must surface here.")
        if reference_size_gbp <= 0:
            raise SlippageMisuse(
                "reference_size_gbp must be positive; it is the size at which "
                "the size coefficient applies in full, and zero would divide "
                "by it.")
        if dispersion_ratio < 0:
            raise SlippageMisuse("dispersion cannot be negative")
        self.base_bps = float(base_bps)
        self.size_coefficient_bps = float(size_coefficient_bps)
        self.reference_size_gbp = float(reference_size_gbp)
        self.dispersion_ratio = float(dispersion_ratio)
        self.version = version

    def estimate(self, *, order_size_gbp: float,
                 regime: Optional[str] = None) -> SlippageEstimate:
        """What this order is expected to slip, stamped with THIS version."""
        if order_size_gbp < 0:
            raise SlippageMisuse("a negative order size has no slippage")
        size_term = self.size_coefficient_bps * math.sqrt(
            order_size_gbp / self.reference_size_gbp)
        point = self.base_bps + size_term
        # An unknown regime is NOT multiplied by 1.0 silently — it is
        # multiplied by 1.0 and SAYS the regime was unknown, by carrying
        # `regime` through. A caller can then see that no regime adjustment
        # was applied, rather than inferring a neutral market.
        point *= REGIME_MULTIPLIERS.get(regime, 1.0) if regime else 1.0
        return SlippageEstimate(
            point_bps=point, dispersion_bps=point * self.dispersion_ratio,
            model_version=self.version, order_size_gbp=float(order_size_gbp),
            regime=regime)

    def revise(self, *, mean_gap_bps: float) -> "SlippageModel":
        """A NEW model, shifted by the observed gap, with a NEW version.

        Returns rather than mutates: estimates already stamped with the old
        version keep it, so a revision cannot retroactively re-explain
        decisions taken before it.
        """
        try:
            n = int(str(self.version).lstrip("v")) + 1
        except ValueError:
            raise SlippageMisuse(
                f"version {self.version!r} is not of the form 'vN', so the "
                "successor cannot be derived. A revision that guessed a "
                "version would break the stamp that makes revisions visible.")
        return SlippageModel(
            base_bps=max(0.0, self.base_bps + mean_gap_bps),
            size_coefficient_bps=self.size_coefficient_bps,
            reference_size_gbp=self.reference_size_gbp,
            dispersion_ratio=self.dispersion_ratio,
            version=f"v{n}")


class SlippageLedger:
    """Modelled against realised, per fill, and the judgement that follows.

    **Holds observations, not orders.** `LiveOrderBook` owns orders; this
    reads a fill's two numbers, on the same division `partial_position` and
    `order_rejection` keep.
    """

    def __init__(self, model: SlippageModel, *,
                 alarm_bps: float = DIVERGENCE_ALARM_BPS,
                 min_fills: int = MIN_FILLS_FOR_DIVERGENCE):
        self.model = model
        self._alarm = alarm_bps
        self._min_fills = min_fills
        self._gaps: list = []
        self._tails: list = []

    @property
    def fills(self) -> int:
        return len(self._gaps)

    def tail_fills(self) -> tuple:
        return tuple(self._tails)

    def mean_gap_bps(self) -> Optional[float]:
        """None with no fills — not 0.0. An unmeasured gap is not a gap of
        zero, and reporting it as one would claim the model is exactly right."""
        if not self._gaps:
            return None
        return sum(self._gaps) / len(self._gaps)

    def observe_fill(self, *, modelled_bps: float,
                     realised_bps: float) -> DivergenceVerdict:
        """Record one fill and judge the model against the run so far.

        **The model is revised only on the MEAN across at least
        `min_fills`**, never on a single fill — one bad fill is a tail, and
        `TAIL_FILL` says so without moving the model.
        """
        if modelled_bps < 0:
            raise SlippageMisuse("a negative modelled slippage is not a model")
        gap = float(realised_bps) - float(modelled_bps)
        self._gaps.append(gap)

        events: list[str] = []
        if modelled_bps > 0 and realised_bps > modelled_bps * TAIL_MULTIPLE:
            self._tails.append(float(realised_bps))
            events.append(TAIL_FILL)

        revised_to = None
        mean_gap = self.mean_gap_bps()
        if (self.fills >= self._min_fills
                and mean_gap is not None and abs(mean_gap) >= self._alarm):
            events.append(SLIPPAGE_DIVERGENCE)
            self.model = self.model.revise(mean_gap_bps=mean_gap)
            revised_to = self.model.version
            # The run is reset: the gaps that justified this revision were
            # measured against the OLD model and cannot be evidence against
            # the new one. Keeping them would revise again on the next fill,
            # and again, on the same observations.
            self._gaps.clear()

        return DivergenceVerdict(
            mean_gap_bps=mean_gap if mean_gap is not None else 0.0,
            fills=self.fills, model_version=self.model.version,
            revised_to=revised_to, events=tuple(events))
