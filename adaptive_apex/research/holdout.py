"""§46.9's out-of-sample holdout — reserved first, untouched until the gate.

**THE GAP.** Measured 2026-08-19: out-of-sample separation had ZERO
implementations. `runtime/regime_parameters.py:122` states the consequence in
the estate's own words — *"No out-of-sample period was held back — the whole
trusted prefix was consumed — so nothing here is evidence of predictive skill,
only of in-sample description."*

**RESERVE FIRST, WALK FORWARD INSIDE THE REST.** §46.9 requires the holdout be
*"untouched until the gate is run"*, and a walk-forward rolling across the whole
span consumes it. So the partition happens once, at the outermost level, and
any fold structure lives inside `development` — never across the boundary. This
module makes the reservation; **it does not build the walk-forward.**

DENOMINATED IN SPAN, NOT IN TRADES
------------------------------------
§46.9's *"contiguous most-recent holdout of at least 25% of the span"*, taken
literally. Two grounds, and neither is that span is easier to compute:

1. **3:1 is the standard in-sample/out-of-sample ratio**, so 25% is the
   DEFAULT rather than a strict criterion — it is what a reader expects unless
   told otherwise.
2. **Adjusting a split rule because a result is thin is the documented
   overfitting mechanism the split exists to prevent.** Where a 25% window
   holds one trade, the literature's answer is that the strategy trades too
   rarely to validate this way — not that the window is wrong.

So a thin holdout is REPORTED, never resized. `HoldoutPartition` carries the
counts precisely so a caller can see the window is too thin to conclude
anything, and say so, rather than quietly widening it.

WHAT THIS MODULE DOES NOT DECIDE
----------------------------------
No embargo length, no fold count, no train/test ratio beyond §46.9's own 25%.
All three are the next act's rulings and nothing here forecloses them: **a
single contiguous partition has ONE boundary and no inter-fold gap**, which is
exactly why it can land while the embargo length is still unruled. An embargo
applies at fold boundaries created later; it does not change where this one is.

Research-side, per the standing ruling that already homes
`research/detectability.py` here: `runtime/universe.py:4-8` ruled the
research-side measures out of the runtime, and no decision path imports this.

THE REFUSAL IS ASKED FOR, NOT AWAITED
---------------------------------------
A prediction row carries `NOT_AN_OBSERVATION` for all three moments.
`NotAnObservation` defines no comparison operators, so a naive `row.anchor <
boundary` raises `TypeError` — a real refusal, but an unhelpful one that names
neither the row nor the reason. **`require_observation` is the loud refusal and
this module CHOOSES to call it**, before any comparison, so a prediction row in
a training corpus is reported as what it is.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from adaptive_apex.contracts.observation import require_observation

#: §46.9: *"a contiguous most-recent holdout of at least 25% of the span"*.
#: The section's own figure, not a tuning knob.
HOLDOUT_FRACTION = 0.25


class HoldoutUndefinable(ValueError):
    """A partition was asked for where no boundary can be placed.

    Distinct from a thin holdout, deliberately: thin is a finding to report,
    undefinable means the question has no answer — an empty corpus, or one
    whose span is zero because every row shares a moment.
    """


@dataclass(frozen=True)
class HoldoutPartition:
    """One boundary, two sides, and the counts needed to judge the split."""

    boundary: float
    development: tuple
    holdout: tuple
    #: Rows whose anchor precedes the boundary and whose resolution follows
    #: it. **Assigned to `holdout`, and named here so the choice is visible.**
    straddling: tuple
    span_start: float
    span_end: float

    @property
    def span_seconds(self) -> float:
        return self.span_end - self.span_start

    @property
    def holdout_span_seconds(self) -> float:
        return self.span_end - self.boundary

    @property
    def holdout_span_fraction(self) -> float:
        return (self.holdout_span_seconds / self.span_seconds
                if self.span_seconds else 0.0)

    def thin_holdout_note(self, minimum_rows: int = 30) -> str:
        """What to report where the window is too thin to conclude from.

        **Reported, never acted on.** `minimum_rows` is a reporting threshold
        for this message alone; it does not move the boundary, and no code
        branches on it.
        """
        if len(self.holdout) >= minimum_rows:
            return ""
        return (
            f"HOLDOUT IS THIN: {len(self.holdout)} row(s) in the most-recent "
            f"{self.holdout_span_fraction:.0%} of span. §46.9's 25% is a span "
            "rule and is NOT resized to reach a row count — adjusting a split "
            "because the result is thin is the overfitting mechanism the "
            "split exists to prevent. A window this thin means the strategy "
            "trades too rarely to validate this way, which is a finding about "
            "the strategy rather than about the window.")


def partition(rows: Sequence, *, fraction: float = HOLDOUT_FRACTION
              ) -> HoldoutPartition:
    """Reserve the most-recent `fraction` of SPAN as an untouched holdout.

    Span is measured over `information_anchor` — when the information was
    available — because that is the moment a decision could first have used
    the row. Measuring over `resolved_at` would place the boundary by when
    outcomes finished, which is not when the corpus became knowable.

    Every row is checked with `require_observation` FIRST. A prediction row is
    refused by name rather than left to raise `TypeError` on a comparison.
    """
    if not 0.0 < fraction < 1.0:
        raise HoldoutUndefinable(
            f"fraction={fraction} is not a proper fraction of the span")
    if not rows:
        raise HoldoutUndefinable(
            "an empty corpus has no span and therefore no boundary. This is "
            "not a thin holdout — it is a question with no answer.")

    anchors = []
    for index, row in enumerate(rows):
        # ASKED FOR, not awaited. See the module docstring.
        anchor = require_observation(
            getattr(row, "information_anchor", None),
            field="information_anchor", owner=f"row[{index}]")
        require_observation(getattr(row, "resolved_at", None),
                            field="resolved_at", owner=f"row[{index}]")
        anchors.append(float(anchor))

    span_start, span_end = min(anchors), max(anchors)
    if span_end <= span_start:
        raise HoldoutUndefinable(
            f"every row shares one moment ({span_start}); a span of zero has "
            "no most-recent quarter")

    boundary = span_end - (span_end - span_start) * fraction

    development, holdout, straddling = [], [], []
    for row in rows:
        anchor = float(row.information_anchor)
        resolved = float(row.resolved_at)
        if anchor >= boundary:
            holdout.append(row)
        elif resolved > boundary:
            # SAW BOTH SIDES. Assigned to the HOLDOUT, deliberately: its
            # outcome is partly determined by data the development set must
            # not see, so leaving it in development would leak. Assigning it
            # to the holdout costs a row of training data; the reverse costs
            # the holdout its independence, and only one of those is
            # recoverable.
            #
            # **This is what an embargo will later remove entirely** by
            # excluding such rows rather than reassigning them. Act one does
            # not choose that length, so the conservative assignment stands
            # and is named rather than silent.
            straddling.append(row)
            holdout.append(row)
        else:
            development.append(row)

    return HoldoutPartition(
        boundary=boundary,
        development=tuple(development),
        holdout=tuple(holdout),
        straddling=tuple(straddling),
        span_start=span_start,
        span_end=span_end,
    )
