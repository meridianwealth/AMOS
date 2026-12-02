"""The Deflated Sharpe Ratio — Bailey & López de Prado (2014).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The library reserves
`OOS / deflated t-stat + PBO`. PBO was built 2026-08-21; the deflated
statistic was recorded as *structurally blocked* because it needs `k`, the
trial count, and R-KILL-2 leaves that unruled.

**THAT CLASSIFICATION WAS WRONG AND IS CORRECTED HERE.** The RULING gates the
CALL, not the build. `k` is a required parameter with no default — supplying
it is a governance act, and the method refuses without one rather than
choosing quietly. Three sources can now produce it:
`regime_performance.implied_trials`, a sweep's configuration count, and the
244-row library's own `n_trials (Bonferroni)` column.

RESEARCH: THE FORMULAS, FROM THE AUTHORS' OWN PAPER
====================================================
Taken from Bailey & López de Prado's own copy of *The Deflated Sharpe Ratio:
Correcting for Selection Bias, Backtest Overfitting and Non-Normality*, not
from a secondary summary. **The cross-check mattered**: a secondary source
gave the PSR denominator as `sqrt(1 + (S/6)SR - (K-3)/24 SR^2)`, which is not
the published form and would have been encoded here undetected.

**Probabilistic Sharpe Ratio** — the probability the true SR exceeds a
threshold, correcting for sample length and the first four moments:

    PSR(SR0) = Z[ (SR - SR0) * sqrt(T - 1)
                  / sqrt(1 - g3*SR + ((g4 - 1)/4) * SR^2) ]

  * `SR`  — the estimated Sharpe ratio of the selected strategy
  * `SR0` — the rejection threshold
  * `T`   — sample length
  * `g3`  — SKEWNESS of the returns
  * `g4`  — KURTOSIS, **not excess**: a Normal has g4 = 3, giving
            (3-1)/4 = 0.5. Passing excess kurtosis here silently changes the
            denominator, so `kurtosis_is_excess` is explicit at the call.
  * `Z`   — the standard Normal CDF

**Expected maximum SR across N independent trials** (equation 1):

    E[max SR] ~ E[SR] + sqrt(V[SR]) * ( (1 - y) * Zinv[1 - 1/N]
                                        + y * Zinv[1 - 1/(N*e)] )

  * `y`  — the Euler-Mascheroni constant, ~0.5772
  * `e`  — Euler's number
  * `V[SR]` — the VARIANCE ACROSS THE TRIALS' estimated Sharpe ratios

**DSR** is then PSR evaluated at that expected maximum as its threshold. In
the paper's own words: *"DSR is a PSR where the rejection threshold is
adjusted to reflect the multiplicity of trials."* The threshold drops
`E[SR]`, because the null being tested is that every trial's true SR is zero.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT REFUSES TO DEFAULT `k` OR THE TRIAL VARIANCE.** Both are required. A DSR
computed at N=1 is just a PSR and would report a strategy as significant
having corrected for no selection at all — the exact inflation the statistic
exists to remove.

**AND IT REPORTS THE THRESHOLD IT DEFLATED AGAINST.** `expected_max_sr` is on
the result, so a reader can see how high the bar was raised by multiplicity
rather than only whether the strategy cleared it. A probability alone hides
whether `k` did any work.

**NON-INDEPENDENT TRIALS ARE THE CALLER'S PROBLEM, AND IT SAYS SO.** The
paper's Appendix 3 covers determining N when trials are not independent; this
module does not implement it. A sweep over 45 correlated parameter settings
is NOT 45 independent trials, and passing 45 would over-deflate. The
`effective_trials()` helper applies the estate's own
`shortlist.effective_count` for that case and names what it is doing.

DETERMINISM
===========
No clock, no randomness. `Zinv` is a closed-form rational approximation with
a stated accuracy bound, so results do not vary with a library version.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

#: Euler-Mascheroni constant. R1 — BASIS: **primary source cited**, the
#: paper's own equation 1.
EULER_MASCHERONI = 0.5772156649015329


class DeflatedSharpeMisuse(Exception):
    """A deflated Sharpe was requested in a way that cannot be answered."""


def _norm_cdf(x: float) -> float:
    """Standard Normal CDF, via the error function."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_ppf(p: float) -> float:
    """Inverse standard Normal CDF (Acklam's rational approximation).

    Closed-form rather than a library call, so the result cannot move with a
    SciPy version. Relative error is below 1.15e-9 across the open interval,
    which is far tighter than any input this module receives.
    """
    if not 0.0 < p < 1.0:
        raise DeflatedSharpeMisuse(
            f"the inverse Normal CDF is undefined at p={p}; N is too large "
            "or too small for the multiplicity term to be computed")
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00)
    plow, phigh = 0.02425, 1 - 0.02425
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
                ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
           (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


@dataclass(frozen=True)
class DeflatedSharpeResult:
    """The statistic, and the bar it was measured against."""

    sharpe: float
    deflated_sharpe: float
    probabilistic_sharpe: float
    expected_max_sr: float
    trials: int
    observations: int
    skewness: float
    kurtosis: float

    @property
    def significant(self) -> bool:
        """**At 95%, the paper's own convention.** Below this the observed
        Sharpe is indistinguishable from the best of `trials` lucky draws.

        **A READING, NOT AN ESTATE VERDICT (F02, CL-01, addendum 621).** In
        the paper one investor judges one strategy on it. In this estate the
        DSR is the creation score, ruled a RANKING score that gates nothing;
        the many-tries door is KC4. Nothing in the estate may decide on this
        property — `summary()` below was its only reader and now says so."""
        return self.deflated_sharpe > 0.95

    @property
    def multiplicity_cost(self) -> float:
        """How much of the raw Sharpe the trial count consumed.

        Reported because a probability alone hides whether `k` did any work —
        a DSR of 0.99 at N=2 and at N=500 are different findings.
        """
        return self.expected_max_sr

    def summary(self) -> str:
        # ~~'SIGNIFICANT' / 'not significant'~~ — struck 2026-10-08 (CL-01):
        # the word read as a verdict, and addendum 621 rules the DSR a
        # ranking score. The paper's 0.95 is still SHOWN, as a reading.
        return (f"SR={self.sharpe:.3f} · PSR={self.probabilistic_sharpe:.3f} · "
                f"DSR={self.deflated_sharpe:.3f} "
                f"({'above' if self.significant else 'at or below'} the "
                f"paper's 0.95 — a ranking reading, not a verdict) "
                f"· deflated against E[max SR]={self.expected_max_sr:.3f} "
                f"over N={self.trials} trials, T={self.observations}")


def expected_max_sharpe(*, trials: int, trial_sr_variance: float,
                        trial_sr_mean: float = 0.0) -> float:
    """Equation 1: the Sharpe the LUCKIEST of `trials` would show by chance.

    `trial_sr_mean` defaults to 0.0 because DSR's null is that every trial's
    true SR is zero — the paper's own construction. Supply it only when
    testing against a non-null benchmark.
    """
    if trials < 1:
        raise DeflatedSharpeMisuse("there cannot be fewer than one trial")
    if trials == 1:
        raise DeflatedSharpeMisuse(
            "N=1 deflates against nothing: with one trial there was no "
            "selection, so DSR reduces to PSR and reporting it as deflated "
            "would claim a correction that was not applied.")
    if trial_sr_variance < 0:
        raise DeflatedSharpeMisuse("a variance cannot be negative")

    term = ((1.0 - EULER_MASCHERONI) * _norm_ppf(1.0 - 1.0 / trials)
            + EULER_MASCHERONI * _norm_ppf(1.0 - 1.0 / (trials * math.e)))
    return trial_sr_mean + math.sqrt(trial_sr_variance) * term


def probabilistic_sharpe(*, sharpe: float, threshold: float,
                         observations: int, skewness: float,
                         kurtosis: float) -> float:
    """PSR: the probability the true SR exceeds `threshold`.

    `kurtosis` is NON-EXCESS — a Normal is 3.0. See `deflate` for the
    explicit conversion.
    """
    if observations < 2:
        raise DeflatedSharpeMisuse(
            "PSR needs at least two observations; sqrt(T-1) is undefined "
            "below that and the correction it applies is for SHORT samples")
    denom_sq = (1.0 - skewness * sharpe
                + ((kurtosis - 1.0) / 4.0) * sharpe ** 2)
    if denom_sq <= 0:
        raise DeflatedSharpeMisuse(
            f"the PSR variance term is {denom_sq:.4f}, which is not positive. "
            "The moment estimates and the Sharpe are mutually inconsistent — "
            "reporting a probability from a negative variance would be a "
            "number with no meaning.")
    return _norm_cdf((sharpe - threshold) * math.sqrt(observations - 1)
                     / math.sqrt(denom_sq))


#: Confidence for the minimum track record length.
#:
#: R1 — BASIS: **primary source cited.** Bailey & López de Prado (2012), "The
#: Sharpe Ratio Efficient Frontier", state MinTRL "subject to a confidence level
#: of 95%": the level is their choice, adopted here, and the drawdown stop-out
#: quantile uses the same level. Picking a different one here would put two
#: confidence levels in one gate. *(Corrected 2026-12-02, CL-106 / R-CL106-1,
#: provisional: this comment quoted R-CL-16 as stating the level; the register
#: text of R-CL-16 states none.)*
MINTRL_CONFIDENCE = 0.95


def minimum_track_record_length(*, sharpe: float, threshold: float,
                                skewness: float, kurtosis: float,
                                confidence: float = MINTRL_CONFIDENCE) -> float:
    """How many observations are needed before this Sharpe means anything.

    **GATE 1'S FIRST DOOR (R-CL-15).** Bailey & López de Prado's Minimum Track
    Record Length: the fewest observed returns required to be `confidence`
    sure the true Sharpe exceeds `threshold`, given the sample's skewness and
    kurtosis. **Grade A — peer-reviewed and replicated.**

    **DERIVED AS THE EXACT INVERSE OF `probabilistic_sharpe` ABOVE, NOT
    TRANSCRIBED FROM THE PAPER.** PSR is

        PSR = Phi( (SR - c) * sqrt(T-1) / sqrt(V) ),
        V = 1 - skew*SR + ((kurt-1)/4) * SR^2

    so setting PSR = `confidence` and solving for T gives

        T = 1 + V * ( z_confidence / (SR - c) )^2

    Writing the published closed form independently would have been a second
    implementation of `V` — R-002's shape — and the two could then disagree
    about, say, whether kurtosis is excess. They cannot disagree if one is the
    other's inverse, and `test_mintrl_and_psr_are_exact_inverses` asserts the
    round trip rather than trusting this docstring.

    `kurtosis` is NON-EXCESS, as elsewhere in this module: a Normal is 3.0.

    **REFUSES rather than returning a large number where the Sharpe does not
    beat the threshold.** No track record length whatsoever makes a SR at or
    below `c` significant against `c`; the honest answer is that the question
    has no solution, and returning `inf` would let a caller compare it against
    a sample size and read "not yet" where the truth is "never".
    """
    if not 0.0 < confidence < 1.0:
        raise DeflatedSharpeMisuse(
            f"confidence {confidence} is not a probability in (0, 1)")
    if sharpe <= threshold:
        raise DeflatedSharpeMisuse(
            f"Sharpe {sharpe:.4f} does not exceed the threshold {threshold:.4f}, "
            "so NO track record length makes it significant against that "
            "threshold. This is 'never', not 'not yet', and returning a large "
            "number would let a caller read it as the latter.")
    variance_term = (1.0 - skewness * sharpe
                     + ((kurtosis - 1.0) / 4.0) * sharpe ** 2)
    if variance_term <= 0:
        raise DeflatedSharpeMisuse(
            f"the PSR variance term is {variance_term:.4f}, which is not "
            "positive. The moment estimates and the Sharpe are mutually "
            "inconsistent — a track record length derived from a negative "
            "variance would be a number with no meaning.")
    z = _norm_ppf(confidence)
    return 1.0 + variance_term * (z / (sharpe - threshold)) ** 2


def minimum_detectable_sharpe(*, observations: float, threshold: float,
                              skewness: float, kurtosis: float,
                              confidence: float = MINTRL_CONFIDENCE) -> float:
    """The smallest per-bar Sharpe that `observations` can certify.

    **F18 / CL-15 (2026-10-07). The question MinTRL answers, turned round.**
    MinTRL asks how long a record a given Sharpe needs. A holdout has a
    FIXED length, so the useful question for a cell that failed the door is
    the other one: what Sharpe could this span have certified at all? That is
    the bar the door actually sets, and it is set by the span: under iid
    sampling at k bars per period it scales as 1/sqrt(k), so it is the SAME
    annualised bar at every sampling frequency (Merton 1980; Bailey & López
    de Prado 2012, p.11: *"MinTRL is expressed in terms of number of
    observations, not annual or calendar terms"*). More bars of the same
    calendar span do not lower it.

    **THE EXACT INVERSE OF `minimum_track_record_length`, solved from the
    same V**, never a second formula. Setting T = 1 + V(SR) (z/(SR-c))^2 with
    V(SR) = 1 - g3 SR + a SR^2, a = (g4-1)/4, gives the quadratic

        (T-1 - z^2 a) SR^2 - (2c(T-1) - z^2 g3) SR + (c^2 (T-1) - z^2) = 0

    whose root above `c` is returned. `test_minimum_detectable_sharpe_is_
    mintrls_exact_inverse` asserts the round trip.

    **REFUSES where no Sharpe is certifiable** — when the leading coefficient
    is not positive, the kurtosis term grows as fast as the evidence and no
    finite Sharpe clears the bar at this length; returning a number would
    invent one. `kurtosis` is NON-EXCESS, as everywhere in this module.
    """
    if not 0.0 < confidence < 1.0:
        raise DeflatedSharpeMisuse(
            f"confidence {confidence} is not a probability in (0, 1)")
    if observations <= 1:
        raise DeflatedSharpeMisuse(
            "a track record of one observation certifies nothing")
    z2 = _norm_ppf(confidence) ** 2
    n1 = observations - 1.0
    a = (kurtosis - 1.0) / 4.0
    qa = n1 - z2 * a
    qb = -(2.0 * threshold * n1 - z2 * skewness)
    qc = threshold * threshold * n1 - z2
    if qa <= 0:
        raise DeflatedSharpeMisuse(
            f"at {observations:g} observations and kurtosis {kurtosis:.3f} "
            "no Sharpe is certifiable: the kurtosis term grows as fast as the "
            "evidence does")
    disc = qb * qb - 4.0 * qa * qc
    if disc < 0:
        raise DeflatedSharpeMisuse(
            "the moments admit no Sharpe that clears the threshold at this "
            "length")
    root = (-qb + math.sqrt(disc)) / (2.0 * qa)
    if root <= threshold:
        raise DeflatedSharpeMisuse(
            "the only solution sits at or below the threshold, which no "
            "track record certifies against itself")
    return root


def deflate(*, sharpe: float, observations: int, skewness: float,
            kurtosis: float, trials: int, trial_sr_variance: float,
            kurtosis_is_excess: bool) -> DeflatedSharpeResult:
    """The Deflated Sharpe Ratio.

    **`trials` and `trial_sr_variance` are REQUIRED.** Defaulting either
    would apply a correction nobody chose — and `trials` is exactly the `k`
    R-KILL-2 leaves unruled, so supplying it is a governance act performed at
    the call site rather than a constant hidden in this module.

    **`kurtosis_is_excess` is REQUIRED and has no default.** The formula takes
    NON-EXCESS kurtosis; `return_shape.measure` reports EXCESS. Getting this
    wrong shifts the denominator by 3.0 and changes the answer silently, so
    the caller states which it holds.
    """
    if kurtosis_is_excess:
        kurtosis = kurtosis + 3.0
    threshold = expected_max_sharpe(trials=trials,
                                    trial_sr_variance=trial_sr_variance)
    dsr = probabilistic_sharpe(sharpe=sharpe, threshold=threshold,
                               observations=observations, skewness=skewness,
                               kurtosis=kurtosis)
    psr = probabilistic_sharpe(sharpe=sharpe, threshold=0.0,
                               observations=observations, skewness=skewness,
                               kurtosis=kurtosis)
    return DeflatedSharpeResult(
        sharpe=sharpe, deflated_sharpe=dsr, probabilistic_sharpe=psr,
        expected_max_sr=threshold, trials=trials, observations=observations,
        skewness=skewness, kurtosis=kurtosis)


def _sharpe(series) -> float:
    """Per-period Sharpe. **Not annualised** — the DSR's `observations` term
    already carries the sample length, and annualising here would apply the
    same sqrt(T) twice."""
    n = len(series)
    if n < 2:
        raise DeflatedSharpeMisuse("a Sharpe needs at least two observations")
    mean = sum(series) / n
    var = sum((x - mean) ** 2 for x in series) / (n - 1)
    if var <= 0:
        raise DeflatedSharpeMisuse(
            "a series with no variance has no Sharpe — this is usually a "
            "constant fixture rather than a riskless strategy")
    return mean / math.sqrt(var)


def from_trials(returns, trial_returns):
    """Deflate a run's Sharpe using **the sweep's own trial count**.

    **THIS IS WHY `k` STOPPED BEING A GUESS.** Every input the deflation needs
    is derived from evidence the run recorded rather than supplied by whoever
    wants the answer:

      * `k` — how many configurations were tried, counted from the sweep.
      * `trial_sr_variance` — the OBSERVED dispersion of those trials' Sharpes,
        which is the paper's own prescription and not a modelling choice.
      * skewness and kurtosis — from `return_shape`, using the BIAS-CORRECTED
        G1 rather than the raw moment: the raw g1 understates skew in small
        samples, and understating negative skew flatters the PSR.

    A caller can still deflate against a number they picked by calling
    `deflate` directly. What they cannot do is call this and claim the trial
    count came from the data when it did not.

    **The kurtosis conversion happens HERE and once.** `return_shape` reports
    EXCESS kurtosis; the PSR denominator takes non-excess. That is the seam
    where a silent 3.0 shift would enter, so it is made explicit rather than
    left to each caller.
    """
    from adaptive_apex.research.return_shape import measure

    if not trial_returns or len(trial_returns) < 2:
        raise DeflatedSharpeMisuse(
            "deflation needs at least two trials. With one configuration "
            "there was no selection to correct for, and reporting a deflated "
            "figure would claim a correction that was not applied.")
    shape = measure(returns)
    trial_sharpes = [_sharpe(t) for t in trial_returns if len(t) >= 2]
    if len(trial_sharpes) < 2:
        raise DeflatedSharpeMisuse(
            "fewer than two trials were long enough to have a Sharpe")
    bar = sum(trial_sharpes) / len(trial_sharpes)
    variance = (sum((x - bar) ** 2 for x in trial_sharpes)
                / (len(trial_sharpes) - 1))
    return deflate(
        sharpe=_sharpe(returns), observations=len(returns),
        skewness=shape.skew_g1_corrected, kurtosis=shape.excess_kurtosis,
        kurtosis_is_excess=True, trials=len(trial_sharpes),
        trial_sr_variance=variance)


def effective_trials(trial_returns: dict) -> float:
    """`N` for trials that are NOT independent — the paper's Appendix 3 case.

    **NOT THE ROUTE THE CREATION SCORE TAKES. Read this before wiring it to
    g2.** *(Note added 2026-08-27.)* R-CL-23 rules the creation score
    *"deflated against the CLUSTERED effective trial count from the trial
    registry"*, and R-CL-17 rules that clustering uses LOWER-TAIL correlation.
    This function does neither: it is Kish's design effect on FULL-SAMPLE
    correlation, which is a continuous shrinkage of the nominal count rather
    than a count of blocs.

    The two disagree. On EFA/GSG/IEF/SPY/VNQ this route gives 1.86 while
    `research/trial_clustering.cluster_trials` gives 2 by ONC and 3 by the
    ruled hierarchical fallback. **Fewer effective trials is a LOWER deflation
    hurdle**, so wiring the wrong one here is generous in the direction that
    lets a result through.

    This function is kept, unwired and correct for what it is — the general
    Appendix-3 approximation, useful wherever a design effect is genuinely
    what is wanted. It has no production caller today.

    A sweep over 45 correlated parameter settings is not 45 independent
    trials, and passing 45 would OVER-deflate. This applies the estate's own
    `shortlist.effective_count`, which is §18's `n/(1+(n-1)*rho-bar)` — the
    same primitive KC5 and the breadth work use, imported rather than
    reimplemented.

    **This is an approximation and is not the paper's Appendix 3 method.**
    Stated plainly: it uses the estate's existing correlation deflation
    because that is what exists and is already tested, not because it is what
    Bailey & López de Prado specify.
    """
    from adaptive_apex.compliance.shortlist import (
        effective_count, mean_pairwise_correlation)

    if len(trial_returns) < 2:
        raise DeflatedSharpeMisuse(
            "effective trials needs at least two trial series to correlate")
    rho = mean_pairwise_correlation(trial_returns)
    return effective_count(len(trial_returns), rho)
