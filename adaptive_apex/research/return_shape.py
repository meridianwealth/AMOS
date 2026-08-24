"""The shape of a return distribution, not just its centre.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The library's `Post-test outcomes`
reserves `Realized trade-return skew`, and nothing computed it. A mean and a
return-per-maxDD hide payoff shape completely: a strategy that wins often and
loses enormously reports well on both.

That shape is the scorecard's own dimension 7 — *"Does the payoff hide tail
risk (selling vol, martingale averaging-down, picking up pennies)?"* — judged
at screen by a panel and never MEASURED afterwards.

RESEARCH: WHY G1 AND NOT g1
============================
Two estimators are in common use and they are not interchangeable:

  * **g1** — the plain Fisher-Pearson moment coefficient, `m3 / m2**1.5`.
  * **G1** — the same, bias-corrected by `sqrt(N(N-1))/(N-2)`.

**g1 is biased toward ZERO in small samples**, and that direction is exactly
wrong here. Under-reporting the magnitude of skew makes a negatively-skewed
payoff look more symmetric than it is — the flattering direction, on the one
measure whose whole job is to refuse flattery. The literature's finding is
that G1's power for detecting asymmetry approaches 1.0 while alternatives lag,
with Type II error near zero by n≈70.

R1 — BASIS: **primary source cited.** G1 is what R, SciPy and SPSS compute as
the default and is the standard reporting choice for financial returns. This
module computes G1 and reports g1 alongside it, so a reader can see how much
the correction moved and at what sample size.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT REFUSES TO REPORT A SHAPE IT CANNOT SEE.** Below `MIN_SAMPLE` the answer
is None with a stated reason, never 0.0. Zero is the skew of a SYMMETRIC
distribution — returning it for an unmeasurable sample would report a measured
absence of tail risk where nothing was measured.

**AND IT REPORTS THE TAIL DIRECTLY.** Skew is a single number over the whole
distribution and can be dragged by one observation. `worst_share` — how much
of total loss sits in the single worst observation — answers the question a
practitioner actually asks, and no oracle or column requires it.

DETERMINISM
===========
Pure functions over the supplied sequence. No clock, no randomness, no
dependence on iteration order beyond the caller's own.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

#: Fewest observations before a shape is reported at all.
#:
#: R1 — BASIS: **chosen a priori**, informed by the cited finding that G1's
#: Type II error approaches zero around n=70. 8 is far below that and is NOT
#: a claim of reliability — it is the floor below which the third moment is
#: arithmetic noise. Between 8 and 70, `low_confidence` says so.
MIN_SAMPLE = 8

#: Sample size below which a reported skew carries a confidence caveat.
#: R1 — BASIS: **primary source cited**, the n≈70 figure above.
LOW_CONFIDENCE_BELOW = 70


class ReturnShapeMisuse(Exception):
    """A distribution's shape was requested in a way that cannot be answered."""


@dataclass(frozen=True)
class ReturnShape:
    """What the distribution of realised returns looks like."""

    count: int
    mean: float
    stdev: float
    #: Bias-corrected. **The figure to report.**
    skew_g1_corrected: Optional[float]
    #: Uncorrected, for comparison only.
    skew_g1_raw: Optional[float]
    #: Excess kurtosis, Fisher convention (normal = 0.0).
    excess_kurtosis: Optional[float]
    worst: Optional[float]
    #: Share of all losses concentrated in the single worst observation.
    worst_share: Optional[float]
    unmeasurable_reason: Optional[str] = None

    @property
    def low_confidence(self) -> bool:
        return self.count < LOW_CONFIDENCE_BELOW

    @property
    def negatively_skewed(self) -> bool:
        """The payoff shape dimension 7 exists to catch."""
        return (self.skew_g1_corrected is not None
                and self.skew_g1_corrected < 0)

    def summary(self) -> str:
        if self.skew_g1_corrected is None:
            return f"shape NOT MEASURED: {self.unmeasurable_reason}"
        note = (" (LOW CONFIDENCE: n<%d)" % LOW_CONFIDENCE_BELOW
                if self.low_confidence else "")
        return (f"n={self.count} skew(G1)={self.skew_g1_corrected:+.3f} "
                f"kurt={self.excess_kurtosis:+.3f} "
                f"worst={self.worst:+.4f} "
                f"({self.worst_share:.0%} of all loss){note}")


def measure(returns: Sequence[float]) -> ReturnShape:
    """Describe the distribution, or say why it cannot be described."""
    xs = [float(x) for x in returns]
    n = len(xs)
    if n == 0:
        raise ReturnShapeMisuse(
            "an empty return series has no shape. Zero observations is not a "
            "symmetric distribution — it is the absence of one.")

    mean = sum(xs) / n
    m2 = sum((x - mean) ** 2 for x in xs) / n
    stdev = math.sqrt(m2)

    losses = [x for x in xs if x < 0]
    total_loss = sum(losses)
    worst = min(xs) if xs else None
    worst_share = (worst / total_loss if total_loss < 0 and worst is not None
                   and worst < 0 else None)

    if n < MIN_SAMPLE:
        return ReturnShape(
            count=n, mean=mean, stdev=stdev, skew_g1_corrected=None,
            skew_g1_raw=None, excess_kurtosis=None, worst=worst,
            worst_share=worst_share,
            unmeasurable_reason=(
                f"{n} observations is below the floor of {MIN_SAMPLE}; the "
                "third moment would be arithmetic noise"))
    if m2 <= 0:
        return ReturnShape(
            count=n, mean=mean, stdev=stdev, skew_g1_corrected=None,
            skew_g1_raw=None, excess_kurtosis=None, worst=worst,
            worst_share=worst_share,
            unmeasurable_reason=(
                "every return is identical, so the distribution has no "
                "dispersion and no shape to describe"))

    m3 = sum((x - mean) ** 3 for x in xs) / n
    m4 = sum((x - mean) ** 4 for x in xs) / n
    g1 = m3 / (m2 ** 1.5)
    # **THE BIAS CORRECTION.** `sqrt(N(N-1))/(N-2)` — see the module note on
    # why the uncorrected figure is wrong in the flattering direction.
    correction = math.sqrt(n * (n - 1)) / (n - 2) if n > 2 else 1.0
    return ReturnShape(
        count=n, mean=mean, stdev=stdev,
        skew_g1_corrected=g1 * correction,
        skew_g1_raw=g1,
        excess_kurtosis=(m4 / (m2 ** 2)) - 3.0,
        worst=worst, worst_share=worst_share)
