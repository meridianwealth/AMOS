r"""R6's THIRD VERDICT: is a cell's edge inside its own cost band?

`G09 CP-FABRIC-COST`'s done-when, verbatim from the register: *"fabric
publishes the cost block and creation reads it; a cell inside its own cost
band returns NOT SURE and PARKS (R6)"*. `execution/cost_surface.py` names
this module's job in its own docstring: *"the row that makes the band decide
anything is `G09 CP-FABRIC-COST`, where R6's NOT SURE verdict parks a cell
inside its own cost band."*

WHAT THE RULING WAS, AND HOW IT RESOLVED (ledger addendum 487)
===============================================================
`G23 CP-RELOOK`'s register cell held that this needed a governance act:
*"`adaptive_apex/research/trial_registry.py`'s `TrialType` is a closed enum
whose widening is declared a governance act."* **Checked in the code and it
does not apply.** `TrialType` enumerates the KIND OF ACT — episode, sweep
variant, pilot adjustment, estimator config, phase re-ruling, held-out batch
— while a trial's ANSWER lives in `Trial.result_summary`, which is FREE
TEXT. A cost-abstained cell is still an EPISODE; NOT SURE is an OUTCOME, not
a seventh kind. Nothing is widened, so no governance act is required.

The vocabulary is not invented here either. `research/robustness_gate.py`
already carries `DoorState.CANNOT_EVALUATE` — *"Evaluated-and-unknowable,
with the reason stated. **Not a pass and not a fail**"* — and `GateVerdict`
deliberately exposes no `passed` field so a caller cannot collapse the third
state by accident. This module reuses both.

THE PRE-SCREEN THAT IS NOT BUILT HERE, AND WHY — THE LOAD-BEARING PART
=======================================================================
The obvious companion to a NOT SURE verdict is a cost PRE-SCREEN: drop a
cell before testing it when the instrument is too dear, and then divide the
multiple-testing hurdle by the SURVIVORS rather than the candidates. The
genomics literature licenses exactly that shape — **Bourgon, Gentleman &
Huber (2010), PNAS** (grade A, shipped in Bioconductor): a filter
*"independent under the null hypothesis but correlated under the
alternative"* raises power *"without even looking at their test statistic"*,
and gave **50% more discoveries** on a microarray. Against it, **Harvey, Liu
& Zhu (2016), RFS** (grade A): every tried test counts, and unobserved
failures mean the true count EXCEEDS the visible one.

`scripts/break_cost_screen_selection.py` measured both halves on this
estate's own cost distribution (105 Kraken pairs, addendum 479). Three
seeds, six robustness settings:

      FWER under a true null, alpha = 0.05, bar = alpha + 3 s.e. = 0.0646
        A  no filter,      alpha/200   0.0565   calibrated
        B  COST filter,    alpha/50    0.0490   at/under alpha
        C  EDGE-vs-cost,   alpha/50    0.1865   3.8x alpha
        D  C's cells,      alpha/200   0.0520   at/under alpha

**So the multiplicity question is settled twice over.** A filter on cost
alone may divide by the survivors (B). A filter that compares the EDGE to
the cost may not (C), and the divisor is the entire defect (D fixes it on
the same cells). C's inflation held in every setting tried — worst at keep
10%, where FWER reached **0.3380, 6.8x alpha**.

**AND THE POWER HALF DID NOT TRANSFER, which is why no pre-screen is built.**
Measured as TRUE DISCOVERIES per world, not "any rejection":

      edge   test     A      B
      0.02   gross  0.263  0.200   no gain
      0.05   gross  1.798  1.238   no gain
      0.05   net    0.058  0.090   GAIN, 1.55x
      0.10   gross 21.885 10.057   no gain
      0.20   net   61.585 28.250   no gain

Bourgon's gain appears in ONE narrow band — the net test at a marginal edge
— and reverses everywhere else, because their setting has most hypotheses
null while ours has a comparable edge on every instrument, so discarding
three quarters of the candidates discards three quarters of the chances.
**A cost pre-screen in this estate would lose discoveries to buy a hurdle
reduction it does not need.** It is therefore NOT built, and this module has
no path that grants multiplicity relief: see `CostVerdict.counts_as_trial`,
which is unconditional and pinned.

WHAT THIS MODULE DOES NOT DECIDE
=================================
It does not park anything and it writes nothing. It answers one question
about one cell and names its basis. Parking a cell and re-judging it when the
cost becomes measured is `G23 CP-RELOOK`, which is a separate row with its
own eight pins.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .robustness_gate import DoorState


class CostAbstainMisuse(Exception):
    """Raised rather than guessed. A cost verdict reached by accident is
    worse than no cost verdict."""


#: Why a verdict could not be reached. Two reasons that must never be read as
#: one: `INSIDE_BAND` is a statement about the STRATEGY (its edge is not
#: distinguishable from what trading it costs), `BAND_UNRESOLVED` is a
#: statement about the MEASUREMENT (the estate does not know how wrong its own
#: cost figure is). Addendum 485 measured that all 105 venue-measured rows are
#: in the second state today, because their three samples were taken 1.2 s
#: apart and read the same book.
INSIDE_BAND = "INSIDE_BAND"
BAND_UNRESOLVED = "BAND_UNRESOLVED"


@dataclass(frozen=True)
class CostVerdict:
    """One cell's cost answer, with its basis and its trial accounting."""

    state: DoorState
    #: Set only when `state is CANNOT_EVALUATE`. One of the two reasons above.
    cannot_evaluate_because: Optional[str] = None
    edge_bps: Optional[float] = None
    best_case_bps: Optional[float] = None
    worst_case_bps: Optional[float] = None
    basis: str = ""

    #: `passed` is deliberately absent, exactly as `GateVerdict` omits it: a
    #: caller writing `if verdict.passed` would collapse CANNOT_EVALUATE into
    #: one of the other two by accident. Inspect `state`.

    @property
    def counts_as_trial(self) -> bool:
        """ALWAYS True, and the unconditionality is the point.

        Reaching any verdict here means the cell's EDGE was compared to its
        cost, and `break_cost_screen_selection.py` measured that dividing the
        multiple-testing hurdle by the survivors of such a comparison inflates
        the family-wise error rate to 3.8x alpha (6.8x at a 10% keep rate),
        while the same cells under the candidate-count divisor land at 0.0520
        against alpha 0.05. Harvey, Liu & Zhu (2016) require the same thing
        from the other direction: every tried test counts.

        There is no parameter and no branch that can turn this off. A caller
        wanting relief from the multiplicity hurdle must not get it from a
        comparison that used the edge.
        """
        return True

    @property
    def not_sure(self) -> bool:
        """The R6 verdict proper: evaluated, and the edge is not
        distinguishable from its own cost."""
        return (self.state is DoorState.CANNOT_EVALUATE
                and self.cannot_evaluate_because == INSIDE_BAND)

    @property
    def unmeasured(self) -> bool:
        """Not R6's verdict at all: the estate cannot say how wrong its cost
        figure is, so it has not asked the question yet."""
        return (self.state is DoorState.CANNOT_EVALUATE
                and self.cannot_evaluate_because == BAND_UNRESOLVED)


def cost_verdict(*, edge_bps: float, band) -> CostVerdict:
    """Compare a cell's measured edge against its instrument's cost BAND.

    `band` must expose `point_bps`, `resolved`, and — when resolved —
    `best_case_bps` and `worst_case_bps`. `execution/cost_surface.CostBand`
    satisfies this, and so does `measured_band` below. **A bare number is
    refused**: a point estimate cannot answer "inside its own band", and
    accepting one is how the question gets silently un-asked (`G08`'s pin).

    `edge_bps` is the cell's GROSS edge per round trip in basis points, which
    is the quantity a cost is comparable with. Both are per round trip or the
    comparison is meaningless, and that is the caller's to get right.
    """
    if isinstance(band, (int, float)) or band is None:
        raise CostAbstainMisuse(
            "a cost BAND is required and a point estimate is refused: "
            "'is the edge inside its own cost band' cannot be answered by a "
            "number, and answering it anyway is how the uncertainty gets read "
            "as zero (G08)")
    if edge_bps is None:
        raise CostAbstainMisuse(
            "edge_bps is required: a cell with no measured edge has not been "
            "tested, and an untested cell is not a NOT SURE — it is untested")
    try:
        resolved = bool(band.resolved)
        point = float(band.point_bps)
    except (AttributeError, TypeError) as exc:
        raise CostAbstainMisuse(
            f"the band does not expose `resolved` and `point_bps`: {exc}")

    if not resolved:
        unmeasured = tuple(getattr(band, "unmeasured", ()) or ())
        return CostVerdict(
            DoorState.CANNOT_EVALUATE, BAND_UNRESOLVED,
            edge_bps=float(edge_bps), best_case_bps=None,
            worst_case_bps=None,
            basis=(f"the cost band is UNRESOLVED (point {point:.4g} bps"
                   + (f"; unmeasured: {', '.join(unmeasured)}" if unmeasured
                      else "")
                   + "), so how wrong the cost figure is has not been "
                     "measured. R6 asks whether the edge is inside the BAND; "
                     "with no width that question has not been asked, and an "
                     "unresolved width is NOT a width of zero (addendum 485)"))

    lo = float(band.best_case_bps)
    # `G31 CP-COVERAGE-CONSUMERS` (2026-10-02): the BOUND, not `worst_case_bps`.
    #
    # **The audit's finding.** Two band types reach this function through one
    # duck-typed interface and meant different things by `worst_case_bps`:
    # `MeasuredBand` returns `point +` half the observed RANGE, while
    # `cost_surface.CostBand` returns `point + u_c`, a 1-sigma dispersion
    # covering 57.7% of a rectangular range. So the same comparison applied two
    # strictnesses depending on which object arrived, and nothing said so — a
    # cell evaluated against a `CostBand` was PASSED whenever its edge cleared
    # a 57% interval.
    #
    # A band must now DECLARE its bound. There is no fallback to
    # `worst_case_bps`: a band that cannot say what its bound is cannot be
    # decided against, and guessing is how the asymmetry got in.
    try:
        hi = float(band.bound_bps)
        basis = str(band.bound_basis)
    except AttributeError as exc:
        raise CostAbstainMisuse(
            f"the band does not declare `bound_bps` and `bound_basis`: {exc}. "
            f"A gate comparing an edge to a cost needs to know WHETHER the "
            f"figure it compares against is a coverage bound or a 1-sigma "
            f"dispersion -- `worst_case_bps` meant both, on two different band "
            f"types, which is the defect G31 CP-COVERAGE-CONSUMERS repaired.")
    e = float(edge_bps)
    if e > hi:
        return CostVerdict(
            DoorState.PASSED, None, e, lo, hi,
            basis=(f"edge {e:.4g} bps clears the cost band's BOUND "
                   f"{hi:.4g} bps [{lo:.4g}, {hi:.4g}], so it pays on the "
                   f"pessimistic figure too. Bound basis: {basis}"))
    if e < lo:
        return CostVerdict(
            DoorState.FAILED, None, e, lo, hi,
            basis=(f"edge {e:.4g} bps is below the cost band's BEST case "
                   f"{lo:.4g} bps [{lo:.4g}, {hi:.4g}], so it cannot pay its "
                   f"cost on any figure inside the band. Bound basis: "
                   f"{basis}"))
    return CostVerdict(
        DoorState.CANNOT_EVALUATE, INSIDE_BAND, e, lo, hi,
        basis=(f"NOT SURE — edge {e:.4g} bps is INSIDE its own cost band "
               f"[{lo:.4g}, {hi:.4g}] (point {point:.4g}), so whether this "
               f"cell pays depends on which figure inside the band is true. "
               f"The trial COUNTS: the edge was compared to the cost "
               f"(break_cost_screen_selection.py — survivor-divided FWER "
               f"0.1865 vs alpha 0.05)"))


@dataclass(frozen=True)
class MeasuredBand:
    """A band built from the venue-measured store rather than the registry.

    Deliberately the same surface `cost_surface.CostBand` presents, so
    `cost_verdict` cannot tell them apart and neither can a caller — and
    deliberately UNRESOLVED when the measurement has no width, which is every
    row on record today (addendum 485).
    """

    point_bps: float
    width_bps: Optional[float] = None
    source: str = "venue-measured"

    @property
    def resolved(self) -> bool:
        return self.width_bps is not None

    @property
    def unmeasured(self) -> tuple:
        return () if self.resolved else ("quoted_spread_width",)

    @property
    def best_case_bps(self) -> float:
        if not self.resolved:
            raise CostAbstainMisuse(
                "the measured band has no width; best case is undefined")
        return max(0.0, self.point_bps - float(self.width_bps))

    @property
    def worst_case_bps(self) -> float:
        if not self.resolved:
            raise CostAbstainMisuse(
                "the measured band has no width; worst case is undefined")
        return self.point_bps + float(self.width_bps)

    @property
    def bound_basis(self) -> str:
        """WHAT `bound_bps` is. `G31 CP-COVERAGE-CONSUMERS` (2026-10-02).

        **Required because this band and `cost_surface.CostBand` disagreed
        about `worst_case_bps` while sharing its name.** Here the width is
        `execution/per_instrument_cost.py`'s `quoted_spread_width_bps` =
        `(max - min) / 2`, HALF THE OBSERVED RANGE, whose own basis string says
        *"a range at this n is a crude scale estimate and is not a sigma
        claim"*. There it is a standard uncertainty. One name, two statistics.

        **AND THIS ONE UNDERSTATES, BUT NOT BY A KNOWN FACTOR.**

        ~~For a sample of `n` from a bounded quantity the range has expectation
        `m(n-1)/(n+1)`, so the half-range understates the true half-width by
        `(n+1)/(n-1)` — 2.00x at n = 3 and 1.18x at n = 12.~~ **CORRECTED
        2026-10-03 (`G33 CP-RANGE-BIAS`): that factor is UNIFORM-DERIVED and
        the data refutes uniformity**, so quoting it was importing a formula
        from outside the regime that justifies it — the same error `G28` had
        just removed from the impact form.

        What the store actually holds: **65 rows with all three samples
        identical, 38 with exactly two distinct values, and NOT ONE with
        three.** Every resolved width is therefore half of ONE observed
        difference between two book states. The median sits exactly at an
        endpoint of the range in 38 of 38 resolved cases against 7.6 expected
        under uniformity (P < 0.0001). A two-valued sample has no shape to
        estimate.

        **What CAN be said, and it holds for any distribution:** an observed
        range never exceeds the true range, so this is a LOWER BOUND on the
        half-width. That is what `G33` declared, and it is why no arithmetic
        correction was applied.
        """
        return ("half the observed range over the sampled walks; a crude "
                "scale estimate, NOT a sigma, and a distribution-free LOWER "
                "BOUND on the half-width - see G33 CP-RANGE-BIAS")

    @property
    def bound_bps(self) -> float:
        """The figure a gate may compare a threshold against. `G31`.

        Equal to `worst_case_bps` here, so **the live path's behaviour is
        unchanged** — a half-range already behaves like a bound. The point of
        declaring it is that `CostBand` does NOT, and now has to say so.
        """
        return self.worst_case_bps


def measured_band(row: dict) -> MeasuredBand:
    """Build a band from one `per_instrument_cost.jsonl` row.

    The width comes from `quoted_spread_width_bps`, which `fold_samples`
    leaves None where no dispersion was OBSERVED — so a stale book yields an
    UNRESOLVED band and R6 declines, rather than a zero-width band and a
    false certainty.
    """
    if not isinstance(row, dict):
        raise CostAbstainMisuse("a measured row is required")
    pt = row.get("all_in_round_trip_bps")
    if pt is None:
        raise CostAbstainMisuse(
            f"{row.get('instrument')!r}: no all_in_round_trip_bps, so there is "
            "no point to band")
    w = row.get("quoted_spread_width_bps")
    # the width is a SPREAD width; a round trip pays one full spread (R2/G22),
    # so the round-trip width is the spread width, not twice it.
    return MeasuredBand(point_bps=float(pt),
                        width_bps=None if w is None else float(w))
