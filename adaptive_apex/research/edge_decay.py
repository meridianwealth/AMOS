"""Whether an edge is fading, and — where it can be told — why.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The library reserves `Sub-period
edge decay` and no reusable module computed it. S023 got a one-off version by
hand through KC3 (removing its largest drawdown-avoidance episode), which
tests EPISODE dependence, not decay through time. They are different
questions and only one of them has a column.

RESEARCH: THE TWO DROPS MEAN DIFFERENT THINGS
==============================================
McLean & Pontiff reconstructed 97 published predictors and measured what
happened to each after its original sample ended, and again after publication:

  * **~26% lower out-of-sample** — same method, later data.
  * **~58% lower post-publication.**

**The decomposition is the finding, not the slope.** The out-of-sample drop is
the unwinding of IN-SAMPLE FITTING — premium that was never there. The
ADDITIONAL post-publication drop is genuine edge being COMPETED AWAY now that
it is public. One says the backtest lied; the other says the world changed.
A single decay number cannot distinguish them, and the responses are opposite:
the first invalidates the strategy, the second dates it.

So `three_plateau()` implements their design where a publication boundary is
known, and `trend()` gives the general sub-period slope where it is not.

R1 — BASIS: **primary source cited**, McLean & Pontiff (2016) for the
three-plateau structure and both magnitudes.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT CHECKS THE MEASUREMENT AGAINST THE PANEL'S PREDICTION.** The scorecard's
dimension 4 already classifies each strategy's decay root —
*structural-durable / behavioural-crowdable / risk-premium-semi-durable /
macro-regime-dependent*. `contradicts_durability_claim()` asks whether the
measured decay agrees with what the judges said in advance. That is the
calibration loop the README describes and nothing implemented: a
`structural-durable` strategy decaying fast is a finding about the JUDGES as
well as about the strategy.

**AND IT REFUSES A SLOPE THROUGH TOO FEW POINTS.** Two sub-periods define a
line through any noise; the module states a floor and reports below it rather
than fitting.

DETERMINISM
===========
No clock and no randomness. Sub-periods are cut by position, and the caller
supplies any date boundary rather than the module reading one.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence

#: Fewest sub-periods before a trend is reported.
#:
#: R1 — BASIS: **chosen a priori.** Three is the fewest that can distinguish
#: a trend from a single step — two points define a line through any noise,
#: which is the same reasoning `latency_monitor.TREND_WINDOW` uses.
MIN_SUBPERIODS = 3

#: Fraction of the original figure below which decay is called MATERIAL.
#:
#: R1 — BASIS: **primary source cited**, McLean & Pontiff's ~26% out-of-sample
#: decline. A strategy losing a quarter of its edge outside its own sample is
#: at the level their 97-predictor study found typical, so this is where
#: "ordinary" ends rather than an invented bar.
MATERIAL_DECAY = 0.26

#: The decay roots the scorecard's dimension 4 assigns, and what each PREDICTS
#: about measured decay. Read, never re-derived — the panel owns this
#: vocabulary and a second copy here would drift from it.
DURABILITY_EXPECTS_DECAY = {
    "structural-durable": False,
    "behavioural-crowdable": True,
    "risk-premium-semi-durable": False,
    "macro-regime-dependent": None,     # conditional, not monotone
}


class EdgeDecayMisuse(Exception):
    """Decay was requested in a way that cannot be answered."""


@dataclass(frozen=True)
class SubPeriod:
    index: int
    count: int
    mean_return: float
    total_return: float


@dataclass(frozen=True)
class DecayTrend:
    """Sub-period performance and its direction."""

    periods: tuple
    #: Ordinary-least-squares slope of mean return against period index.
    slope: float
    first_half_mean: float
    second_half_mean: float
    notes: tuple = field(default_factory=tuple)

    @property
    def decline_fraction(self) -> Optional[float]:
        """How much of the early edge is gone. None when there was none to
        lose — a decline from zero is not a decay."""
        if self.first_half_mean <= 0:
            return None
        return 1.0 - (self.second_half_mean / self.first_half_mean)

    @property
    def material(self) -> bool:
        frac = self.decline_fraction
        return frac is not None and frac >= MATERIAL_DECAY

    def contradicts_durability_claim(self, root: Optional[str]) -> Optional[bool]:
        """Does the measurement disagree with the panel's predicted root?

        None where the root is unknown or conditional — an unanswerable
        comparison must not report as agreement.
        """
        expects = DURABILITY_EXPECTS_DECAY.get(str(root or "").strip().lower())
        if expects is None:
            return None
        return self.material != expects

    def summary(self) -> str:
        frac = self.decline_fraction
        moved = ("no early edge to decay" if frac is None
                 else f"{frac:.0%} of early edge gone")
        return (f"{len(self.periods)} sub-periods · slope {self.slope:+.5f} · "
                f"{moved}"
                + (" · MATERIAL" if self.material else ""))


@dataclass(frozen=True)
class ThreePlateau:
    """McLean & Pontiff's design: in-sample, out-of-sample, post-publication."""

    in_sample_mean: float
    out_of_sample_mean: float
    post_publication_mean: Optional[float]

    @property
    def fitting_illusion(self) -> Optional[float]:
        """The IN-SAMPLE drop — premium that was never there.

        **Invalidates the backtest.** Their measured figure was ~26%.
        """
        if self.in_sample_mean <= 0:
            return None
        return 1.0 - (self.out_of_sample_mean / self.in_sample_mean)

    @property
    def competed_away(self) -> Optional[float]:
        """The ADDITIONAL post-publication drop — real edge being arbitraged.

        **Dates the strategy rather than invalidating it.** Their measured
        figure was the gap from ~26% to ~58%.
        """
        if self.post_publication_mean is None or self.out_of_sample_mean <= 0:
            return None
        return 1.0 - (self.post_publication_mean / self.out_of_sample_mean)

    def summary(self) -> str:
        illusion = self.fitting_illusion
        competed = self.competed_away
        parts = [f"IS {self.in_sample_mean:+.4f}",
                 f"OOS {self.out_of_sample_mean:+.4f}"]
        if self.post_publication_mean is not None:
            parts.append(f"post-pub {self.post_publication_mean:+.4f}")
        detail = []
        if illusion is not None:
            detail.append(f"fitting illusion {illusion:.0%}")
        if competed is not None:
            detail.append(f"competed away {competed:.0%}")
        else:
            detail.append("competed-away UNMEASURABLE (no publication "
                          "boundary supplied)")
        return " · ".join(parts) + " → " + ", ".join(detail)


def _mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def trend(returns: Sequence[float], *, periods: int = 4) -> DecayTrend:
    """Split the series into equal sub-periods and measure the direction."""
    xs = [float(x) for x in returns]
    if periods < MIN_SUBPERIODS:
        raise EdgeDecayMisuse(
            f"periods={periods} cannot show a trend. Two points define a line "
            "through any noise; the minimum is {MIN_SUBPERIODS}.")
    if len(xs) < periods * 2:
        raise EdgeDecayMisuse(
            f"{len(xs)} observations cannot form {periods} sub-periods with "
            "more than one point each. Reducing the period count to fit is "
            "the overfitting mechanism the split exists to prevent.")

    size = len(xs) // periods
    slices = [xs[i * size:(i + 1) * size] for i in range(periods)]
    means = [_mean(s) for s in slices]

    n = len(means)
    x_bar = (n - 1) / 2
    y_bar = _mean(means)
    denom = sum((i - x_bar) ** 2 for i in range(n))
    slope = (sum((i - x_bar) * (means[i] - y_bar) for i in range(n)) / denom
             if denom else 0.0)

    half = n // 2
    notes = []
    if n < MIN_SUBPERIODS + 1:
        notes.append(
            f"ONLY {n} SUB-PERIODS: the slope is fitted through the minimum "
            "number of points and is indicative rather than measured.")

    return DecayTrend(
        periods=tuple(SubPeriod(index=i, count=len(slices[i]),
                                mean_return=means[i], total_return=sum(slices[i]))
                      for i in range(n)),
        slope=slope,
        first_half_mean=_mean(means[:half]),
        second_half_mean=_mean(means[half:]),
        notes=tuple(notes))


def three_plateau(*, in_sample: Sequence[float],
                  out_of_sample: Sequence[float],
                  post_publication: Optional[Sequence[float]] = None
                  ) -> ThreePlateau:
    """McLean & Pontiff's three plateaus, separating the two causes of decay.

    `post_publication` is optional and its ABSENCE is reported rather than
    filled: without a publication boundary the two causes cannot be told
    apart, and reporting a single decay figure as though they had been is the
    error this design exists to prevent.
    """
    if not list(in_sample) or not list(out_of_sample):
        raise EdgeDecayMisuse(
            "both an in-sample and an out-of-sample period are required; with "
            "one plateau there is no drop to attribute.")
    return ThreePlateau(
        in_sample_mean=_mean(in_sample),
        out_of_sample_mean=_mean(out_of_sample),
        post_publication_mean=(_mean(post_publication)
                               if post_publication else None))
