"""Folds that walk forward through time, inside the development span only.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `research/holdout.py` reserves the
most-recent 25% and says in its own words: *"This module makes the
reservation; **it does not build the walk-forward.**"* Nothing did. So the
estate could separate a holdout and had no way to validate anything inside
what remained — S023 consumed its whole span in one in-sample pass.

RESEARCH: WHAT A DEFENSIBLE WALK-FORWARD MUST REPORT
=====================================================
The literature is unusually specific about the REPORTING, not just the
splitting. A walk-forward is reproducible only if it states:

  1. the number of steps
  2. training and test window lengths
  3. **purge and embargo lengths**
  4. anchored or rolling
  5. whether the result is robust to alternative window configurations

`WalkForwardPlan` carries all five, and `summary()` emits them, because a
fold structure reported as "5-fold walk-forward" is not reproducible and this
estate has been bitten by unreproducible claims before.

**ANCHORED VS ROLLING IS A DIAGNOSTIC, NOT A PREFERENCE.** The finding worth
having: if anchored and rolling give similar results the strategy is
regime-stable; **if rolling beats anchored, stale data is hurting you and the
regime has shifted.** So `compare_windows()` exists — running both and
reporting the difference is information no single configuration produces.

**PURGE AND EMBARGO ARE DIFFERENT THINGS**, and conflating them is the
standard error. A PURGE drops training rows whose outcome resolves inside the
test window. An EMBARGO drops rows immediately after the test window before
training resumes. This module takes both and defaults neither silently.

**CPCV IS THE MORE RIGOROUS ALTERNATIVE AND IS NOT BUILT HERE.** López de
Prado's Combinatorial Purged CV forms C(N,K) train/test combinations rather
than one forward path. It is a larger build and is named so the choice is
visible: this module gives the standard forward path, and
`research/pbo.py`'s CSCV covers the combinatorial ground for the overfitting
question specifically.

DETERMINISM
===========
No clock, no randomness. Folds are derived arithmetically from the row count.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence

#: Fewest rows on either side of a fold before it is called thin.
#:
#: R1 — BASIS: **chosen a priori**, matching `holdout.thin_holdout_note`'s own
#: reporting threshold so the two modules do not disagree about what "thin"
#: means. Reported, never acted on — the fold structure is NOT resized to
#: reach it, on holdout.py's stated grounds that adjusting a split because a
#: result is thin is the overfitting mechanism the split exists to prevent.
MIN_FOLD_ROWS = 30


class WalkForwardMisuse(Exception):
    """A fold structure was requested that cannot be formed or reported."""


@dataclass(frozen=True)
class Fold:
    """One train/test pair. Both sides lie inside the development span."""

    index: int
    train: tuple
    test: tuple
    purged: int = 0
    embargoed: int = 0

    @property
    def thin(self) -> bool:
        return (len(self.train) < MIN_FOLD_ROWS
                or len(self.test) < MIN_FOLD_ROWS)


@dataclass(frozen=True)
class WalkForwardPlan:
    """The folds, and the five facts that make them reproducible."""

    folds: tuple
    anchored: bool
    train_window: int
    test_window: int
    purge: int
    embargo: int
    notes: tuple = field(default_factory=tuple)

    @property
    def steps(self) -> int:
        return len(self.folds)

    @property
    def thin_folds(self) -> tuple:
        return tuple(f.index for f in self.folds if f.thin)

    def summary(self) -> str:
        """All five reporting requirements in one line, by design."""
        return (f"{self.steps} steps · "
                f"{'ANCHORED' if self.anchored else 'ROLLING'} · "
                f"train~{self.train_window} test~{self.test_window} · "
                f"purge={self.purge} embargo={self.embargo}"
                + (f" · THIN {self.thin_folds}" if self.thin_folds else ""))


def plan(development: Sequence, *, steps: int = 5, anchored: bool = True,
         purge: int = 0, embargo: int = 0) -> WalkForwardPlan:
    """Build the folds. **`development` only — the holdout is unreachable.**

    This takes `HoldoutPartition.development` and has no access to the
    reserved rows at all, which makes holdout.py's rule (*"any fold structure
    lives inside `development` — never across the boundary"*) structural
    rather than remembered.
    """
    rows = list(development)
    if steps < 2:
        raise WalkForwardMisuse(
            f"steps={steps} is not a walk. One split reports nothing about "
            "stability THROUGH time, which is the only thing a walk-forward "
            "measures that a single holdout does not.")
    if purge < 0 or embargo < 0:
        raise WalkForwardMisuse("purge and embargo cannot be negative")
    window = len(rows) // (steps + 1)
    if window < 1:
        raise WalkForwardMisuse(
            f"{len(rows)} rows cannot form {steps} train/test pairs. "
            "Reducing the step count to fit is the overfitting mechanism the "
            "split exists to prevent; report the shortfall instead.")

    notes = []
    if purge == 0 and embargo == 0:
        notes.append(
            "PURGE AND EMBARGO BOTH ZERO: a training row whose outcome "
            "resolves inside the test window will leak. Correct ONLY where "
            "label horizons do not overlap — stated because zero is a choice "
            "here, not a default.")

    folds = []
    for i in range(steps):
        split = window * (i + 1)
        train_end = max(0, split - purge)
        start = 0 if anchored else max(0, train_end - window)
        train = rows[start:train_end]
        test = rows[split + embargo:split + embargo + window]
        if not train or not test:
            continue
        folds.append(Fold(index=i, train=tuple(train), test=tuple(test),
                          purged=purge, embargoed=embargo))

    built = WalkForwardPlan(
        folds=tuple(folds), anchored=anchored, train_window=window,
        test_window=window, purge=purge, embargo=embargo, notes=tuple(notes))
    if built.thin_folds:
        notes.append(
            f"THIN FOLDS {built.thin_folds}: under {MIN_FOLD_ROWS} rows on "
            "one side. Reported, never resized.")
        built = WalkForwardPlan(
            folds=tuple(folds), anchored=anchored, train_window=window,
            test_window=window, purge=purge, embargo=embargo,
            notes=tuple(notes))
    return built


@dataclass(frozen=True)
class WindowComparison:
    """What anchored and rolling say about each other."""

    anchored_score: float
    rolling_score: float

    @property
    def rolling_advantage(self) -> float:
        return self.rolling_score - self.anchored_score

    @property
    def verdict(self) -> str:
        """**The diagnostic, stated rather than left to the reader.**"""
        if abs(self.rolling_advantage) < 1e-9:
            return ("IDENTICAL — the two configurations cannot distinguish "
                    "anything about this series")
        if self.rolling_advantage > 0:
            return ("ROLLING BEATS ANCHORED — stale history is hurting the "
                    "fit, which is evidence the regime has shifted")
        return ("ANCHORED BEATS ROLLING — the strategy is regime-stable and "
                "early history still carries information")


def compare_windows(development: Sequence, score, *, steps: int = 5,
                    purge: int = 0, embargo: int = 0) -> WindowComparison:
    """Run BOTH configurations and report the difference.

    `score` takes a `WalkForwardPlan` and returns a number. The comparison is
    the point: neither configuration alone tells you whether early history
    still helps, and that answer is information about the MARKET rather than
    about the strategy.
    """
    a = plan(development, steps=steps, anchored=True, purge=purge,
             embargo=embargo)
    r = plan(development, steps=steps, anchored=False, purge=purge,
             embargo=embargo)
    return WindowComparison(anchored_score=float(score(a)),
                            rolling_score=float(score(r)))
