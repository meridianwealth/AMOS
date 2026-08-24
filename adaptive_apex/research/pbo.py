"""Probability of Backtest Overfitting, by combinatorially symmetric CV.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The library reserves
`OOS / deflated t-stat + PBO` and nothing computed either. PBO answers the
question the estate has been circling all along in a different form: **not "is
this strategy good" but "was the PROCESS THAT SELECTED IT overfit".**

RESEARCH: WHAT THE PAPER ACTUALLY SPECIFIES
============================================
Bailey, Borwein, López de Prado & Zhu. Four things the first draft of this
module got wrong, corrected here:

  1. **S=16, not 4.** The paper's own worked parameter is S=16, which forms
     **12,780 combinations**. S=4 gives six splits — a coin toss reported as
     a probability. `DEFAULT_GROUPS = 16`.
  2. **Sharpe is the performance measure**, not mean return. The paper uses
     the Sharpe ratio; implementations may substitute (e.g. Omega), but the
     default must be the paper's.
  3. **PBO is one of FOUR outputs.** CSCV yields probability of overfit,
     **performance degradation**, **probability of loss**, and **stochastic
     dominance**. Reporting only PBO discards three-quarters of what the
     procedure produces — and degradation is the one that says HOW MUCH the
     in-sample winner falls off, which a probability cannot.
  4. The splits are **enumerated, never sampled** — `itertools.combinations`
     over C(S, S/2). That is what makes the result reproducible without a
     seed, which matters to an estate that forbids unseeded randomness.

**IT NEEDS THE LOSERS.** `trial_returns` must carry one series per
configuration TRIED, not just the winner. PBO measures selection, so a
single-trial call is refused rather than answered with 0.0.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT REPORTS ALL FOUR STATISTICS**, and `summary()` reads them together —
because a PBO of 0.4 with a large negative degradation is a worse finding than
a PBO of 0.55 with none, and a single number cannot say so.

**AND IT REFUSES A SINGLE TRIAL.** With one configuration there was no
selection to overfit; returning 0.0 would claim the question had been asked
and answered when it was never asked.

DETERMINISM
===========
No clock. No randomness, and none is needed: every symmetric partition is
enumerated exactly once.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from typing import Callable, Optional, Sequence

#: Number of CSCV groups. **The paper's own worked parameter.**
#:
#: R1 — BASIS: **primary source cited**, Bailey et al., where S=16 forms
#: 12,780 combinations. S must be even so the groups halve into equal
#: train/test sets. Lower values are permitted and warned about: S=4 yields
#: six splits, which is a coin toss dressed as a probability.
DEFAULT_GROUPS = 16

#: Below this, the split count is too small for the result to mean anything.
#: R1 — BASIS: **chosen a priori**, from the same reasoning.
LOW_SPLIT_WARNING = 20


class PBOMisuse(Exception):
    """PBO was requested in a way that cannot be answered."""


def sharpe(xs: Sequence[float]) -> float:
    """The paper's performance measure. Zero-variance gives 0.0, not an error.

    A flat series has no risk-adjusted return to report, and raising here
    would abort a whole CSCV run because one split happened to be constant.
    """
    xs = list(xs)
    if len(xs) < 2:
        return 0.0
    mean = sum(xs) / len(xs)
    var = sum((x - mean) ** 2 for x in xs) / (len(xs) - 1)
    return mean / math.sqrt(var) if var > 0 else 0.0


@dataclass(frozen=True)
class PBOResult:
    """All four CSCV outputs. **PBO alone is a quarter of the answer.**"""

    pbo: float
    #: Median out-of-sample performance of the in-sample winner MINUS the
    #: median out-of-sample performance overall. Negative means the selected
    #: configuration degrades.
    performance_degradation: float
    #: Fraction of splits where the selected configuration lost money OOS.
    probability_of_loss: float
    #: Whether the selected configuration's OOS distribution dominates the
    #: median. False is the warning.
    stochastic_dominance: bool
    splits: int
    trials: int
    groups: int
    logits: tuple = field(default_factory=tuple)
    notes: tuple = field(default_factory=tuple)

    @property
    def overfit(self) -> bool:
        """Above 0.5 the SELECTION is worse than a coin toss: the in-sample
        winner lands below the out-of-sample median more often than not."""
        return self.pbo > 0.5

    def summary(self) -> str:
        """Read together, because one number cannot carry this."""
        verdict = "OVERFIT" if self.overfit else "not overfit"
        dom = "dominates" if self.stochastic_dominance else "DOES NOT dominate"
        return (f"PBO={self.pbo:.1%} ({verdict}) · "
                f"degradation={self.performance_degradation:+.4f} · "
                f"P(loss)={self.probability_of_loss:.1%} · {dom} · "
                f"{self.splits} splits over {self.trials} trials (S={self.groups})")


def compute(trial_returns: Sequence[Sequence[float]], *,
            groups: int = DEFAULT_GROUPS,
            performance: Optional[Callable] = None) -> PBOResult:
    """CSCV over every symmetric partition of `groups` blocks.

    `trial_returns` — one per-period series PER CONFIGURATION TRIED.
    """
    trials = [list(map(float, t)) for t in trial_returns]
    if len(trials) < 2:
        raise PBOMisuse(
            f"PBO needs more than one trial; {len(trials)} given. With one "
            "configuration there was no SELECTION to overfit, and returning "
            "0.0 would claim the question had been answered.")
    lengths = {len(t) for t in trials}
    if len(lengths) != 1:
        raise PBOMisuse(
            f"trials span differing lengths {sorted(lengths)}. They must "
            "cover the same periods, or the comparison is between windows "
            "rather than between configurations.")
    if groups < 2 or groups % 2:
        raise PBOMisuse(
            f"groups={groups} must be even and at least 2 so the blocks "
            "halve into equal train and test sets.")
    n = lengths.pop()
    if n < groups:
        raise PBOMisuse(
            f"{n} periods cannot form {groups} groups. Reducing the group "
            "count to fit would change the procedure to suit the data.")

    score = performance or sharpe
    size = n // groups
    blocks = [list(range(i * size, (i + 1) * size)) for i in range(groups)]

    logits, winner_oos, median_oos = [], [], []
    for train_idx in itertools.combinations(range(groups), groups // 2):
        test_idx = [g for g in range(groups) if g not in train_idx]
        tr = [i for g in train_idx for i in blocks[g]]
        te = [i for g in test_idx for i in blocks[g]]

        in_sample = [score([t[i] for i in tr]) for t in trials]
        best = max(range(len(trials)), key=lambda k: in_sample[k])
        out_sample = [score([t[i] for i in te]) for t in trials]

        rank = sorted(out_sample).index(out_sample[best]) + 1
        omega = rank / (len(trials) + 1)
        # Clamped: a winner at either extreme gives an infinite logit, and one
        # infinity would silently dominate every aggregate below.
        omega = min(max(omega, 1e-9), 1 - 1e-9)
        logits.append(math.log(omega / (1 - omega)))

        winner_oos.append(out_sample[best])
        ordered = sorted(out_sample)
        mid = len(ordered) // 2
        median_oos.append(ordered[mid] if len(ordered) % 2
                          else (ordered[mid - 1] + ordered[mid]) / 2)

    if not logits:
        raise PBOMisuse("no symmetric splits were formed")

    def _median(xs):
        s = sorted(xs)
        m = len(s) // 2
        return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2

    notes = []
    if len(logits) < LOW_SPLIT_WARNING:
        notes.append(
            f"ONLY {len(logits)} SPLITS at S={groups}. The paper's own worked "
            f"parameter is S={DEFAULT_GROUPS} (12,780 combinations); a "
            "probability from this few splits is close to a coin toss and "
            "should be read as indicative, not measured.")

    return PBOResult(
        pbo=sum(1 for lg in logits if lg <= 0) / len(logits),
        performance_degradation=_median(winner_oos) - _median(median_oos),
        probability_of_loss=sum(1 for w in winner_oos if w < 0) / len(winner_oos),
        stochastic_dominance=_median(winner_oos) > _median(median_oos),
        splits=len(logits), trials=len(trials), groups=groups,
        logits=tuple(logits), notes=tuple(notes))
