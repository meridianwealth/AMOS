"""Probability of Backtest Overfitting, by combinatorially symmetric CV.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The library reserves
`OOS / deflated t-stat + PBO` and nothing computed either. PBO answers the
question the estate has been circling all along in a different form: **not "is
this strategy good" but "was the PROCESS THAT SELECTED IT overfit".**

RESEARCH: WHAT THE PAPER ACTUALLY SPECIFIES
============================================
Bailey, Borwein, López de Prado & Zhu. Four things the first draft of this
module got wrong, corrected here:

  1. **S=16, not 4.** The paper's own worked parameter is S=16. S=4 gives six
     splits — a coin toss reported as a probability. `DEFAULT_GROUPS = 16`.
     **The paper's stated combination count is wrong and this module repeated
     it** (found and corrected 2026-10-08, F01; no fault id — the defect is
     closed in the same act and the ledger addendum is its record): it says
     *"For instance, if S = 16,
     we will form 12,780 combinations"*, and again *"for example, S = 16 we
     will obtain 12,780 logits"*, but C(16,8) = **12,870**, which is what
     `itertools.combinations` enumerates and what `splits` reports. The error
     is a transposition in the source and changes nothing the paper concludes
     — σ[f(λ)] < 0.0045 either way — so it is CORRECTED HERE rather than
     carried, and the paper's own words are quoted so a reader can see which
     figure came from where.
     **The second ground for S=16 is conditional and this estate meets it, by
     measurement, not by assumption:** *"if M contains 4 years of daily data,
     S = 16 would equate to quarterly partitions, and the serial correlation
     structure would be preserved."* Measured on the judge's own 14 real cells
     (`artifacts/measure_f01_validators.json`, M1): development windows of
     4,538-6,999 bars give blocks of **283-437 bars**, so the condition holds
     comfortably. On a SHORT series it would not, and `compute` refuses below
     `n < groups` rather than shrinking S to fit.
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
#: R1 — BASIS: **primary source cited**, Bailey et al., whose worked parameter
#: is S=16. (The paper puts the combination count at 12,780; C(16,8) is
#: **12,870** and that is what `splits` reports — see the header, fault
#: the header, corrected 2026-10-08.) S must be even so the groups halve
#: into equal train/test sets.
#: Lower values are permitted and warned about: S=4 yields six splits, which
#: is a coin toss dressed as a probability.
DEFAULT_GROUPS = 16

#: Below this, the split count is too small for the result to mean anything.
#: R1 — BASIS: **chosen a priori**, from the same reasoning.
LOW_SPLIT_WARNING = 20

#: Below this many TRIALS the rank of the winner is too coarse to read as a
#: probability, and a note says so on the result.
#:
#: R1 — BASIS: **derived from data** — `artifacts/measure_f01_validators.json`,
#: M1, 2026-10-08. The creation loop's grids hold 3 to 18 variants (median 5),
#: so PBO's N is single-digit on most cells. At N=5 the winner's relative rank
#: takes five values and the logit five, which makes PBO a five-point statistic
#: however many splits are formed. **`LOW_SPLIT_WARNING` cannot see this**: at
#: S=16 there are always 12,870 splits, so the split warning never fires while
#: the dimension that IS small went unreported until this constant existed
#: (closed 2026-10-08, F01; no fault id — fixed in the same act).
LOW_TRIAL_WARNING = 10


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


def _block_moments(trial: Sequence[float], blocks: Sequence[Sequence[int]]):
    """(count, sum, sumsq) per block, for the Sharpe fast path.

    **WHY THIS IS EXACT AND NOT AN APPROXIMATION.** Sharpe over a union of
    disjoint index sets needs only the count, the sum and the sum of squares
    over that union, and all three are additive across the blocks. So the
    per-split score is O(S/2) additions instead of O(n/2) — the same number,
    reached by a different association order.

    Measured (`scripts/measure_f01_validators.py`, M2, 2026-10-08): over all
    12,870 splits at S=16, N=5, n=3,561 the largest absolute disagreement with
    the slow path is **6.939e-17**, i.e. float noise, and the fast path is
    **267x** quicker. That is why `fast` is OPT-IN and not the default: an
    association-order change is not a byte-identical change, and the shipped
    callers' recorded numbers are not this build's to move.
    """
    out = []
    for b in blocks:
        c = s = q = 0.0
        for i in b:
            v = trial[i]
            c += 1.0
            s += v
            q += v * v
        out.append((c, s, q))
    return out


def _sharpe_from_moments(moments, group_ids) -> float:
    """`sharpe` over the union of `group_ids`, from block moments alone."""
    c = s = q = 0.0
    for g in group_ids:
        bc, bs, bq = moments[g]
        c += bc
        s += bs
        q += bq
    if c < 2:
        return 0.0
    mean = s / c
    var = (q - c * mean * mean) / (c - 1)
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
    #: The share of splits on which the IS winner's OOS score beats the OOS
    #: MEDIAN OF THAT SPLIT. Added 2026-10-08 (F01, fault **CL-141**,
    #: logged through the door on that date and still OPEN) because
    #: `stochastic_dominance` above is NOT what the paper defines and carries
    #: no information the degradation does not:
    #:
    #:   paper §3.4: *"Stochastic dominance: This analysis determines whether
    #:   the procedure used to select a strategy IS is preferable to randomly
    #:   choosing one model configuration among the N alternatives"* — §3.3
    #:   puts it over the DISTRIBUTIONS, *"whether the distribution of Rn*
    #:   across all c∈CS stochastically dominates over the distribution of
    #:   all R"*.
    #:
    #: The shipped field compares two MEDIANS, so it is algebraically the sign
    #: of `performance_degradation`: measured identical in **200 of 200**
    #: random trial sets (`scripts/measure_f01_validators.py`, M4). Two of the
    #: four statistics the module exists to report are therefore one. The
    #: shipped field is LEFT EXACTLY AS IT IS — `tests/test_backtest_measures.py`
    #: `test_a_clean_sweep_is_not_flagged_as_overfit` pins it, and R3 forbids
    #: moving a check to suit a build — and this is the second reading beside
    #: it. None, deliberately, when the splits could not be formed.
    dominance_fraction: Optional[float] = None

    @property
    def overfit(self) -> bool:
        """Above 0.5 the SELECTION is worse than a coin toss: the in-sample
        winner lands below the out-of-sample median more often than not."""
        return self.pbo > 0.5

    def summary(self) -> str:
        """Read together, because one number cannot carry this."""
        verdict = "OVERFIT" if self.overfit else "not overfit"
        dom = "dominates" if self.stochastic_dominance else "DOES NOT dominate"
        frac = ("" if self.dominance_fraction is None
                else f" (beats the split median on "
                     f"{self.dominance_fraction:.1%} of splits)")
        return (f"PBO={self.pbo:.1%} ({verdict}) · "
                f"degradation={self.performance_degradation:+.4f} · "
                f"P(loss)={self.probability_of_loss:.1%} · {dom}{frac} · "
                f"{self.splits} splits over {self.trials} trials (S={self.groups})")


def compute(trial_returns: Sequence[Sequence[float]], *,
            groups: int = DEFAULT_GROUPS,
            performance: Optional[Callable] = None,
            fast: bool = False) -> PBOResult:
    """CSCV over every symmetric partition of `groups` blocks.

    `trial_returns` — one per-period series PER CONFIGURATION TRIED.

    `fast` takes the block-moment route for the DEFAULT Sharpe scorer only
    (`_block_moments`): the same arithmetic in a different association order,
    267x quicker and agreeing to 6.9e-17 over all 12,870 splits. It is
    OPT-IN because that is float noise, not identity, and the shipped
    callers' recorded numbers are not this build's to move. Passing both
    `fast=True` and a `performance` callable is refused rather than silently
    ignored — a caller that supplied Omega and got Sharpe would be reading
    the wrong statistic with no way to tell.
    """
    if fast and performance is not None:
        raise PBOMisuse(
            "fast=True is the block-moment route for the DEFAULT Sharpe "
            "scorer; it cannot accelerate a supplied `performance` callable, "
            "and running Sharpe instead of what was passed would answer a "
            "different question silently.")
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
    moments = [_block_moments(t, blocks) for t in trials] if fast else None

    logits, winner_oos, median_oos = [], [], []
    beats_split_median = 0
    for train_idx in itertools.combinations(range(groups), groups // 2):
        test_idx = [g for g in range(groups) if g not in train_idx]
        if fast:
            in_sample = [_sharpe_from_moments(m, train_idx) for m in moments]
            best = max(range(len(trials)), key=lambda k: in_sample[k])
            out_sample = [_sharpe_from_moments(m, test_idx) for m in moments]
        else:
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
        split_median = (ordered[mid] if len(ordered) % 2
                        else (ordered[mid - 1] + ordered[mid]) / 2)
        median_oos.append(split_median)
        # The paper's question, asked PER SPLIT rather than between two
        # medians: did selecting IS beat picking at random on THIS split?
        if out_sample[best] > split_median:
            beats_split_median += 1

    if not logits:
        raise PBOMisuse("no symmetric splits were formed")

    def _median(xs):
        s = sorted(xs)
        m = len(s) // 2
        return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2

    notes = []
    if len(trials) < LOW_TRIAL_WARNING:
        notes.append(
            f"ONLY {len(trials)} TRIALS. The winner's relative rank takes "
            f"{len(trials)} values, so the logit does too and PBO is a "
            f"{len(trials)}-point statistic however many splits are formed. "
            "Read as indicative of the SELECTION over this grid, not as a "
            "probability to two figures.")
    if len(logits) < LOW_SPLIT_WARNING:
        notes.append(
            f"ONLY {len(logits)} SPLITS at S={groups}. The paper's own worked "
            f"parameter is S={DEFAULT_GROUPS} (12,870 combinations); a "
            "probability from this few splits is close to a coin toss and "
            "should be read as indicative, not measured.")

    return PBOResult(
        pbo=sum(1 for lg in logits if lg <= 0) / len(logits),
        performance_degradation=_median(winner_oos) - _median(median_oos),
        probability_of_loss=sum(1 for w in winner_oos if w < 0) / len(winner_oos),
        stochastic_dominance=_median(winner_oos) > _median(median_oos),
        splits=len(logits), trials=len(trials), groups=groups,
        logits=tuple(logits), notes=tuple(notes),
        dominance_fraction=beats_split_median / len(logits))
