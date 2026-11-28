"""Performance split by regime — and the multiplicity that splitting creates.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The library reserves
`Regime-conditional performance` and nothing computed it. `regime_assess.py`
declares a regime at each decision; nothing ever asked whether returns differ
across those declarations.

RESEARCH: SPLITTING BY REGIME *IS* MULTIPLE TESTING
====================================================
The finding that shaped this module, and the reason it is not a groupby.

Every regime split is **another test**. Slice a return series four ways and
report the regime where it worked, and you have performed four tests and
reported the best — the same data-snooping the literature treats with White's
Reality Check, Hansen's SPA and stepwise multiple-testing procedures. A
regime-conditional table presented without its trial count is a menu of
opportunities to find something.

So `RegimeBreakdown` carries `implied_trials` and refuses to be read without
it. **That count is the same `k` KC4 needs** (R-KILL-2, unruled), and it is
now produced rather than argued about: a strategy tested across four regimes
has consumed four comparisons, and the estate's multiple-comparisons ledger
should know.

**DETECTABILITY IS SEPARATE FROM CONDITIONALITY.** The scorecard's dimension 6
asks two things — does it only work in one regime, AND can that regime be
detected in real time? A split on hindsight labels answers the first and
silently fails the second. `declared_in_real_time` is therefore a REQUIRED
argument, not an option: a caller must state whether the labels were available
at decision time, and `summary()` reports the answer either way.

**THIN SLICES ARE LABELLED, NEVER MERGED.** Merging a small regime into a
neighbour because it has few observations is how a regime-dependent strategy
gets reported as general.

R1 — BASIS: **primary source cited** for the multiple-testing treatment
(White's Reality Check / Hansen's SPA as the canonical corrections); the
detectability distinction is the scorecard's own dimension 6.

DETERMINISM
===========
Pure functions. Regimes are reported in sorted order so two runs over the same
data produce identical tables.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence

from adaptive_apex.research.return_shape import ReturnShape, measure as shape_of

#: Fewest observations before a regime slice is called measurable.
#:
#: R1 — BASIS: **chosen a priori**, matching `walk_forward.MIN_FOLD_ROWS` and
#: `holdout.thin_holdout_note` so the three modules agree what "thin" means.
#: Reported, never acted on — a thin slice is labelled, not merged away.
MIN_SLICE_ROWS = 30


class RegimePerformanceMisuse(Exception):
    """A regime split was requested in a way that cannot be answered."""


@dataclass(frozen=True)
class RegimeSlice:
    """One regime's returns, with its shape."""

    regime: str
    count: int
    mean_return: float
    total_return: float
    shape: ReturnShape

    @property
    def thin(self) -> bool:
        return self.count < MIN_SLICE_ROWS


@dataclass(frozen=True)
class RegimeBreakdown:
    """The table, and the multiplicity reading it creates."""

    slices: tuple
    declared_in_real_time: bool
    notes: tuple = field(default_factory=tuple)

    @property
    def implied_trials(self) -> int:
        """**The comparisons this split consumed.**

        One per regime examined. This is the same `k` KC4 deflates for, and
        it is produced here rather than asserted later.
        """
        return len(self.slices)

    @property
    def thin_regimes(self) -> tuple:
        return tuple(s.regime for s in self.slices if s.thin)

    @property
    def best(self) -> Optional[RegimeSlice]:
        """The best-performing regime. **Never read without
        `implied_trials`** — it is the maximum of `k` draws."""
        return max(self.slices, key=lambda s: s.mean_return, default=None)

    @property
    def worst(self) -> Optional[RegimeSlice]:
        return min(self.slices, key=lambda s: s.mean_return, default=None)

    @property
    def spread(self) -> Optional[float]:
        """How much regime actually matters. Near zero means the split found
        nothing, which is a result and not a failure."""
        if not self.slices:
            return None
        return self.best.mean_return - self.worst.mean_return

    def summary(self) -> str:
        if not self.slices:
            return "no regimes measured"
        detect = ("declared IN REAL TIME" if self.declared_in_real_time
                  else "HINDSIGHT LABELS — conditionality shown, "
                       "detectability NOT")
        thin = (f" · THIN {self.thin_regimes}" if self.thin_regimes else "")
        return (f"{self.implied_trials} regimes ({detect}) · "
                f"best {self.best.regime} {self.best.mean_return:+.4f} · "
                f"worst {self.worst.regime} {self.worst.mean_return:+.4f} · "
                f"spread {self.spread:+.4f} · "
                f"consumed {self.implied_trials} comparisons{thin}")


def breakdown(returns_by_regime: dict, *,
              declared_in_real_time: bool) -> RegimeBreakdown:
    """Split returns by the regime declared at the time.

    `declared_in_real_time` is REQUIRED and has no default. A caller who has
    not decided whether the labels were available at decision time has not
    decided whether the table shows detectable conditionality or a hindsight
    artefact, and the two support opposite conclusions.
    """
    if not isinstance(declared_in_real_time, bool):
        raise RegimePerformanceMisuse(
            "declared_in_real_time must be stated explicitly. Hindsight "
            "labels answer whether a strategy is regime-CONDITIONAL and say "
            "nothing about whether the regime is DETECTABLE, which is the "
            "half that decides whether it can be traded.")
    if not returns_by_regime:
        raise RegimePerformanceMisuse(
            "no regimes supplied. An empty split is not 'works everywhere' — "
            "it is 'nobody looked', and reporting them the same way is how a "
            "regime-dependent strategy passes as general.")

    slices = []
    for regime in sorted(returns_by_regime):
        xs = [float(x) for x in returns_by_regime[regime]]
        if not xs:
            continue
        slices.append(RegimeSlice(
            regime=str(regime), count=len(xs),
            mean_return=sum(xs) / len(xs), total_return=sum(xs),
            shape=shape_of(xs)))

    if not slices:
        raise RegimePerformanceMisuse(
            "every supplied regime was empty; there is nothing to compare")

    notes = []
    if not declared_in_real_time:
        notes.append(
            "HINDSIGHT LABELS: this table shows regime CONDITIONALITY and is "
            "NOT evidence the regime could be detected when it mattered. "
            "Scorecard dimension 6 requires both.")
    if len(slices) > 1:
        notes.append(
            f"MULTIPLICITY: {len(slices)} regimes examined is "
            f"{len(slices)} comparisons. The best-performing regime is the "
            "maximum of that many draws and must not be reported alone — "
            "this count is the same k KC4 deflates for.")
    thin = [s.regime for s in slices if s.thin]
    if thin:
        notes.append(
            f"THIN SLICES {tuple(thin)}: under {MIN_SLICE_ROWS} observations. "
            "Labelled, never merged — merging a small regime into a "
            "neighbour is how regime dependence disappears from a report.")

    return RegimeBreakdown(slices=tuple(slices),
                           declared_in_real_time=declared_in_real_time,
                           notes=tuple(notes))
