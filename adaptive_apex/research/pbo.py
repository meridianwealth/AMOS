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
     *Dated line, 2026-10-08 (fault **CL-141**): for two years this item was
     true of the module's INTENT and false of its output.* The fourth
     statistic, `stochastic_dominance`, compared two medians — algebraically
     the sign of the degradation — so three were shipped as four.
     `first_order_dominance` / `second_order_dominance` and the `*_vs_mean`
     pair are the paper's actual criteria, over the two DISTRIBUTIONS; the
     mislabelled field is untouched and still pinned. The new fields are
     DESCRIPTIVE and never a test — `PBOResult.first_order_dominance`
     carries the source quotes, the opposing source on dependent samples,
     and the measured power-at-size.
     *Dated line, 2026-11-18 (CL-775):* "the mislabelled field is untouched
     and still pinned" is no longer true. It is RETIRED, its name reserved in
     `RETIRED_FIELDS`, after measuring that every stored value equals the
     sign of the degradation stored beside it (1,138 of 1,138).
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


def _ecdf_suprema(a: Sequence[float], b: Sequence[float]) -> tuple:
    """`(sup(F_a - F_b), sup(F_b - F_a))` over the two empirical CDFs.

    Exact, over the merged support: an empirical CDF is a right-continuous
    step function, so both suprema are attained AT a support point and no
    grid is needed. One merge pass, `O((n+m) log(n+m))` for the sorts.

    **TIES ARE THE WHOLE DIFFICULTY and they are not hypothetical here** —
    CSCV's splits share blocks, so equal OOS scores are common. Both CDFs are
    therefore advanced to the end of a tied value BEFORE the difference is
    read; reading mid-tie compares `F_a(x)` with `F_b(x-)` and manufactures a
    violation out of a tie.
    """
    xs = sorted(set(a) | set(b))
    sa, sb = sorted(a), sorted(b)
    na, nb = len(sa), len(sb)
    i = j = 0
    d_ab = d_ba = 0.0
    for x in xs:
        while i < na and sa[i] <= x:
            i += 1
        while j < nb and sb[j] <= x:
            j += 1
        fa, fb = i / na, j / nb
        d_ab = max(d_ab, fa - fb)
        d_ba = max(d_ba, fb - fa)
    return d_ab, d_ba


def _ssd_min(winner: Sequence[float], other: Sequence[float]) -> tuple:
    """`(min SD2[x], max SD2[x])` for the paper's `SD2` of `winner` over `other`.

    The paper's own expression (§3.3), quoted in `PBOResult`:
    `SD2[x] = ∫(-inf, x] (Prob[other <= u] - Prob[winner <= u]) du`.
    The integrand is piecewise constant between support points, so `SD2` is
    piecewise LINEAR and its extrema over all `x` are attained at a support
    point — or beyond the largest one, where the integrand is identically
    zero and `SD2` is flat. Evaluating at every support point is therefore
    exact, not a discretisation.

    `SD2[x] -> 0` as `x -> -inf`, so the minimum is never positive and the
    test is `min >= 0` with `max > 0` somewhere — never `min > 0`.
    """
    xs = sorted(set(winner) | set(other))
    sw, so_ = sorted(winner), sorted(other)
    nw, no = len(sw), len(so_)
    i = j = 0
    acc = 0.0
    lo = hi = 0.0
    prev = xs[0]
    for x in xs:
        # The integrand over (prev, x] is the CDF difference AT prev.
        acc += (j / no - i / nw) * (x - prev)
        lo, hi = min(lo, acc), max(hi, acc)
        while i < nw and sw[i] <= x:
            i += 1
        while j < no and so_[j] <= x:
            j += 1
        prev = x
    return lo, hi


#: **CL-775 (F01; register L32 (b), CR-HOLDOUT-DISCIPLINE), 2026-11-18:
#: fields this module USED to report and no longer does, by name, with what a
#: stored value meant.** A name here is RESERVED: no field of `PBOResult` and
#: no key of `selection_overfit.pbo_block` may carry it again, because rows
#: written before the retirement still carry it (the stores are append-only)
#: and a reader could not tell the old quantity from a new one under the same
#: name. That is the practice the opposing reading of "just delete it" misses
#: (Protocol Buffers language guide, *"Deleting fields"*: *"you must reserve
#: the deleted field number"* and *"You should also reserve the field name to
#: allow JSON and TextFormat encodings of your message to continue to
#: parse"*; grade B, a vendor documenting its own format). Each entry is
#: `name -> (meaning, the stored key it is recomputable from, how)`.
#:
#: `stochastic_dominance` compared two MEDIANS (`median(winner OOS) >
#: median(split medians)`), so it was the strict sign of
#: `performance_degradation` under the name of the paper's fourth statistic,
#: which the paper defines over DISTRIBUTIONS (see `first_order_dominance`).
#: Measured before retiring it: 1,138 of 1,138 stored blocks in the live
#: `bg_failures` store equal `performance_degradation > 0`, 21 of them at a
#: degradation of exactly 0 reading False
#: (`research/measure_cl775_stored_dominance.py`), so retiring it loses no
#: fact. `first_order_dominance` / `second_order_dominance` (and the
#: `*_vs_mean` pair) are the paper's criterion and are what to read now.
RETIRED_FIELDS = {
    "stochastic_dominance": (
        "the sign of performance_degradation (median of the IS winner's OOS "
        "score above the median of the split medians), NOT stochastic "
        "dominance; retired 2026-11-18 under CL-775, read "
        "first_order_dominance instead",
        "performance_degradation",
        "strictly greater than 0"),
}


def retired_reading(block: dict, name: str) -> dict:
    """What a STORED block's retired key `name` says, read beside the key it
    restated. `value` is the stored value (None when absent); `agrees` is
    whether it equals its recomputation (None when either side is missing);
    `recomputed` is the recomputation's own value. A disagreement is a store
    that does not say what this module wrote, and is reported, never fixed
    here."""
    meaning, source, _how = RETIRED_FIELDS[name]
    value = block.get(name)
    src = block.get(source)
    rec = (src > 0) if isinstance(src, (int, float)) and not isinstance(src, bool) else None
    agrees = None if value is None or rec is None else (bool(value) == rec)
    return {"name": name, "meaning": meaning, "value": value,
            "recomputed": rec, "agrees": agrees}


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
    #: ~~stochastic_dominance: bool~~ *RETIRED 2026-11-18 (CL-775): it was
    #: the sign of `performance_degradation`; its name is reserved in
    #: `RETIRED_FIELDS`, and the notes below that speak of it describe the
    #: field as it stood before the retirement.*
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
    #:
    #: *Dated line, 2026-10-08, same day:* "its own act" has HAPPENED — the
    #: fields below are it, and the shipped field is still left exactly as it
    #: is. `dominance_fraction` is no longer the only second reading, but it
    #: remains the only one asked PER SPLIT rather than between two
    #: distributions, so it is not replaced by them.
    dominance_fraction: Optional[float] = None

    # ---------------- CL-141: the paper's dominance, as the paper states it
    #: **FIRST-ORDER stochastic dominance of the selected configuration's OOS
    #: distribution over the distribution a RANDOM pick would face.** Added
    #: 2026-10-08 under fault **CL-141**, which is the correction the
    #: `stochastic_dominance` note above says is "its own act".
    #:
    #: The paper's definition, quoted from source (Bailey, Borwein, Lopez de
    #: Prado & Zhu, section 3.3; grade A, read in full text):
    #:
    #:   *"In the context of our framework, first-order stochastic dominance
    #:   occurs if Prob [Rn* >= x] >= Prob [Mean(R) >= x] for all x, and for
    #:   some x, Prob [Rn* >= x] > Prob[Mean(R)>= x]. It can be verified
    #:   visually by checking that the cumulative distribution function of
    #:   Rn* is not above the cumulative distribution function of R for all
    #:   possible outcomes, and at least for one outcome the former is
    #:   strictly below the latter."*
    #:
    #: **THE PAPER CONTRADICTS ITSELF ABOUT THE COMPARISON DISTRIBUTION, AND
    #: BOTH READINGS ARE SHIPPED RATHER THAN ONE CHOSEN.** Its section 3.3
    #: prose asks *"whether the distribution of Rn* across all c in CS
    #: stochastically dominates over the distribution of all R"*; its Figure
    #: 4 plots *"the cumulative distribution function of Rn* across all c in
    #: CS (red line) and R (blue line)"*; its section 3.4 names the
    #: alternative as *"randomly choosing one model configuration among the N
    #: alternatives"*. Three places say the comparison is **R pooled**. The
    #: FORMULA says **Mean(R)**. Both are defensible — pooled R is the
    #: distribution a random pick actually faces, Mean(R) is the distribution
    #: of a random pick's EXPECTED score split by split, and Mean(R) is the
    #: less dispersed of the two — so this field takes the three-against-one
    #: reading (pooled R) and the `*_vs_mean` pair below takes the formula's.
    #: Same precedent as this module's header, which corrects the paper's
    #: 12,780 to the enumerated 12,870 rather than carrying it.
    #:
    #: **IT IS A DESCRIPTION, NOT AN INFERENCE, and that is a decision with a
    #: source.** No p-value and no critical value is attached, because the
    #: winner scores come from splits that SHARE blocks of one return series
    #: and the configurations are re-scorings of one grid. Linton, Maasoumi &
    #: Whang, *Consistent Testing for Stochastic Dominance under General
    #: Sampling Schemes* (grade A, read in full text — the OPPOSING source,
    #: because it argues the naive route is not an inference at all):
    #: McFadden's and Barrett & Donald's tests hold *"in the case where the
    #: prospects are mutually independent, and the data are i.i.d."*, and of
    #: Klecan-McFadden, *"although they derived the asymptotic distribution
    #: of the test statistics allowing for time series dependence, the proof
    #: that their critical values were consistent is only valid in the i.i.d.
    #: over time case."* Why it matters, in their words: *"Accommodating
    #: generic dependence between the variables which are to be ranked is
    #: especially necessary in many substantive empirical settings where ...
    #: returns on different funds are compared in the same or interconnected
    #: markets. We are not aware of any evidence suggesting either that such
    #: prospects are independent or exchangeable."* Their remedy is
    #: subsampling critical values, a build this field does not make and does
    #: not pretend to: it reports what the paper itself says can be
    #: *"verified visually"*, and `dominance_violation` reports HOW FAR from
    #: dominance, because a bare boolean over dependent empirical CDFs is
    #: almost always False and says nothing about the margin.
    #:
    #: **MEASURED, 2026-10-08, seed 20261008, grade D (this estate's own
    #: simulation), `research/R-CL140-141-holdout-and-dominance.md` I8/I9 —
    #: and it DISCRIMINATES, which is two conditions and not one.** At the
    #: judge's own shape (S=16, 16 trials, 4,500 bars) a pure-noise world
    #: reads SD1 `False` at violation 0.3774 and a world with one planted
    #: edge reads `True` at 0.0000. At S=8 with 16 trials over 512 bars, 100
    #: worlds each: SD1 is `True` on **0 of 100** noise worlds and **52 of
    #: 100** planted ones — power 52% at size 0%. SD2, the paper's *"less
    #: demanding"* criterion, is `True` on **27 of 100** noise worlds against
    #: 92 of 100 planted: real power, but a size a reader must be told
    #: about, which is why both are reported and neither is called the
    #: answer.
    #:
    #: **AND IT IS STRICTLY STRONGER THAN PBO RATHER THAN COLLINEAR WITH
    #: IT** — the thing CL-141 accuses the shipped field of not being. Over
    #: 240 mixed worlds (I9): PBO reads OVERFIT while SD1 reads dominance in
    #: **0 of 240**, so dominance implies PBO clears; but PBO clears while
    #: SD1 refuses in **112 of 240 (47%)**, one example at `pbo=0.057` with
    #: a violation of 0.0018. It agrees with the mislabelled
    #: `stochastic_dominance` on 124 of 240 — a coin toss — so the
    #: correction carries information, which is the test CL-141 sets.
    #:
    #: `None` where the splits could not be formed. **Gates nothing** —
    #: R-CL-23 rules PBO *"recorded, not gated"*.
    first_order_dominance: Optional[bool] = None
    #: SECOND-order dominance of the same pair, the paper's *"less demanding
    #: criterion"*: *"SD2[x] = integral(-inf, x] (Prob [Mean(R)<=x] - Prob
    #: [Rn*<=x])dx >= 0 for all x, and that SD2[x] > 0 at some x"*. The paper
    #: states the implication this module's own test pins: *"First-order
    #: stochastic dominance is a sufficient condition for second-order
    #: stochastic dominance"*.
    second_order_dominance: Optional[bool] = None
    #: The FORMULA's reading of the same two questions: Rn* against the
    #: PER-SPLIT MEAN of R rather than against pooled R. Reported beside the
    #: pooled pair, never instead of it, because the paper's three other
    #: statements of the question disagree with its formula and this estate
    #: does not get to pick which of a source's sentences counts.
    first_order_dominance_vs_mean: Optional[bool] = None
    second_order_dominance_vs_mean: Optional[bool] = None
    #: `sup_x (F_winner(x) - F_pooled(x))`: the largest amount by which the
    #: selected configuration's CDF sits ABOVE a random pick's. **Zero is
    #: exactly the boundary of first-order dominance**, so this is the margin
    #: `first_order_dominance` thresholds and the number a reader needs when
    #: that boolean is False — which, per the opposing source above, it
    #: usually will be. Never negative.
    dominance_violation: Optional[float] = None

    @property
    def overfit(self) -> bool:
        """Above 0.5 the SELECTION is worse than a coin toss: the in-sample
        winner lands below the out-of-sample median more often than not."""
        return self.pbo > 0.5

    def summary(self) -> str:
        """Read together, because one number cannot carry this."""
        verdict = "OVERFIT" if self.overfit else "not overfit"
        # CL-775: the median "dominates" word is gone with its field; the
        # per-split share below and SD1/SD2 are the dominance readings.
        frac = ("" if self.dominance_fraction is None
                else f" · beats the split median on "
                     f"{self.dominance_fraction:.1%} of splits")
        # CL-141: the paper's own dominance, said as the paper says it, and
        # with the MARGIN beside the boolean — a bare False over dependent
        # empirical CDFs is the usual case and carries no size.
        if self.first_order_dominance is None:
            sd = ""
        else:
            sd = (" · SD1 " + ("yes" if self.first_order_dominance else "no")
                  + "/SD2 " + ("yes" if self.second_order_dominance else "no")
                  + f" vs a random pick (violation {self.dominance_violation:.4f}"
                  + "; descriptive, not a test)")
        return (f"PBO={self.pbo:.1%} ({verdict}) · "
                f"degradation={self.performance_degradation:+.4f} · "
                f"P(loss)={self.probability_of_loss:.1%}{frac}{sd} · "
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
    # CL-141: the two comparison distributions the paper's section 3.3 names.
    # `pooled_oos` is EVERY configuration's OOS score on every split — what a
    # random pick faces; `mean_oos` is each split's mean — what a random pick
    # is worth in expectation on that split. Collected in the same walk the
    # logits are, so no split is re-scored to answer a second question.
    pooled_oos, mean_oos = [], []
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
        pooled_oos.extend(out_sample)
        mean_oos.append(sum(out_sample) / len(out_sample))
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

    # CL-141. `d_up` is how far the winner's CDF rises ABOVE the comparison's
    # — dominance fails the moment it is positive; `d_dn` is how far it falls
    # below, and the paper's "at least for one outcome ... strictly below"
    # requires it positive, so two EQUAL distributions do not dominate.
    d_up, d_dn = _ecdf_suprema(winner_oos, pooled_oos)
    sd2_lo, sd2_hi = _ssd_min(winner_oos, pooled_oos)
    m_up, m_dn = _ecdf_suprema(winner_oos, mean_oos)
    msd2_lo, msd2_hi = _ssd_min(winner_oos, mean_oos)

    return PBOResult(
        pbo=sum(1 for lg in logits if lg <= 0) / len(logits),
        performance_degradation=_median(winner_oos) - _median(median_oos),
        probability_of_loss=sum(1 for w in winner_oos if w < 0) / len(winner_oos),
        splits=len(logits), trials=len(trials), groups=groups,
        logits=tuple(logits), notes=tuple(notes),
        dominance_fraction=beats_split_median / len(logits),
        first_order_dominance=(d_up <= 0.0 and d_dn > 0.0),
        second_order_dominance=(sd2_lo >= 0.0 and sd2_hi > 0.0),
        first_order_dominance_vs_mean=(m_up <= 0.0 and m_dn > 0.0),
        second_order_dominance_vs_mean=(msd2_lo >= 0.0 and msd2_hi > 0.0),
        dominance_violation=d_up)
