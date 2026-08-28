"""The creation score — R-CL-23's number, composed from parts that already exist.

**THE RULING, VERBATIM WHERE IT BINDS:** the creation score is *"the DEFLATED
SHARPE RATIO of the per-period return series on the held-out window, deflated
against the clustered effective trial count from the trial registry; the
haircut Sharpe is recorded alongside it."*

**THE GAP (R3).** Every ingredient existed and nothing composed them:

  * `deflated_sharpe.deflate` — the DSR, requiring trials and
    `kurtosis_is_excess` explicitly;
  * `return_shape.measure` — the moments, in the Fisher (EXCESS) convention;
  * `trial_clustering.cluster_trials` — the clustered effective count
    (R-CL-17's object: blocs by lower-tail correlation, not a shrunken
    nominal).

A judge composing these inline at its call site would re-make, silently, the
two decisions this module makes once and states: which kurtosis convention
crosses the boundary, and which multiple-testing adjustment the haircut uses.

THE HAIRCUT SHARPE, AND WHY BONFERRONI
=======================================
Harvey & Liu, *"Backtesting"* (Journal of Portfolio Management, 2015) —
**grade A**. The observed Sharpe's p-value is adjusted for the number of
trials and mapped back to a Sharpe; the difference is the haircut. Their
finding, carried here: the haircut is NONLINEAR — high Sharpes are trimmed
modestly, marginal ones heavily — which is precisely why a flat 50% haircut
is (their words) a serious mistake.

They offer three adjustments (Bonferroni, Holm, BHY) and recommend blending.
**Bonferroni is used here, alone, and the choice is the protocol's rule
applied:** Holm and BHY need the full ordered p-value ladder of every trial in
the pool — per-trial statistics the registry does not yet carry (its backfill
records one episode per measurement, without per-trial Sharpes) — and
inventing a ladder would be fabricating data. Bonferroni needs only the
count, is the MOST conservative of the three, and therefore is the option
that does not depend on the unmeasured thing. When per-trial statistics exist
in the pool, moving to the blend is a loosening and takes a ruling.

**The trial count the haircut uses is the CLUSTERED effective count, the same
`N` the DSR is deflated against.** Using nominal for one and effective for
the other would make the two numbers disagree about how much searching
happened — one question, one answer.

WHAT THIS MODULE REFUSES
=========================
* Effective trials below 1 — a pool that contains this strategy contains at
  least one trial, and zero would mean "no search happened", which recording
  a score would itself contradict.
* A held-out series too short for moments — `return_shape.measure`'s own
  floors apply; a DSR on six observations is a number wearing a method's
  name.
* Deciding the SIZE of the pool. The count arrives from the caller, computed
  by `trial_clustering` over the registry — supplying it here as a default
  would be the governance act `deflate`'s own docstring forbids.

DETERMINISM
===========
Pure composition. No clock, no randomness, no I/O.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

from adaptive_apex.research.deflated_sharpe import (
    DeflatedSharpeMisuse, _norm_cdf, _norm_ppf, _sharpe, deflate)
from adaptive_apex.research.return_shape import measure


class CreationScoreMisuse(Exception):
    """The score was asked for on inputs that cannot honestly produce one."""


@dataclass(frozen=True)
class CreationScore:
    """R-CL-23's record: the score, its companions, and what they rest on."""

    #: **The creation score**: DSR against the clustered effective count.
    deflated_sharpe: float
    #: PSR against zero — the undeflated companion, for the record.
    probabilistic_sharpe: float
    #: The raw per-period Sharpe of the held-out series.
    sharpe: float
    #: **Recorded alongside, as the ruling requires.** The
    #: Bonferroni-adjusted Sharpe after the multiple-testing haircut.
    haircut_sharpe: float
    #: The fraction the haircut removed: (SR - HSR) / SR. Harvey & Liu's
    #: nonlinearity is visible here — marginal Sharpes lose most.
    haircut_fraction: float
    #: The clustered effective trial count both numbers were computed against.
    effective_trials: int
    observations: int
    skewness: float
    #: NON-excess, as `deflate` consumed it.
    kurtosis: float
    #: The expected maximum Sharpe among `effective_trials` tries — the
    #: threshold the DSR deflated against.
    expected_max_sharpe: float


def haircut_sharpe(*, sharpe: float, observations: int,
                   trials: int) -> tuple:
    """(haircut Sharpe, fraction removed), Bonferroni.

    Harvey & Liu (2015): p = 2 * (1 - Phi(|SR| * sqrt(T-1))), adjusted
    p_B = min(p * N, 1), mapped back through the same transform. The sign of
    the Sharpe is preserved; a negative Sharpe is not "improved" by the
    adjustment — its magnitude shrinks toward zero like any other.
    """
    if observations < 2:
        raise CreationScoreMisuse(
            "a haircut on fewer than two observations has no sampling "
            "distribution to adjust")
    if trials < 1:
        raise CreationScoreMisuse(
            f"{trials} trials: the pool that contains this strategy contains "
            "at least one trial")
    scale = math.sqrt(observations - 1)
    p = 2.0 * (1.0 - _norm_cdf(abs(sharpe) * scale))
    p_adj = min(p * trials, 1.0)
    if p_adj >= 1.0:
        adjusted = 0.0
    else:
        adjusted = _norm_ppf(1.0 - p_adj / 2.0) / scale
    hsr = math.copysign(adjusted, sharpe) if sharpe != 0 else 0.0
    fraction = 0.0 if sharpe == 0 else (abs(sharpe) - abs(hsr)) / abs(sharpe)
    return hsr, fraction


def compute(heldout_returns: Sequence[float], *,
            effective_trials: int,
            trial_sr_variance: float) -> CreationScore:
    """The creation score from a held-out return series and the pool's count.

    `effective_trials` comes from `trial_clustering.cluster_trials` over the
    KC4 registry — the CLUSTERED count, per R-CL-23, never the nominal one.
    `trial_sr_variance` is the variance of Sharpe across those trials, which
    the caller measures from the pool; there is no default, for `deflate`'s
    own stated reason.
    """
    if effective_trials < 1:
        raise CreationScoreMisuse(
            f"effective_trials={effective_trials}: a pool that contains this "
            "strategy holds at least one trial. Zero would claim no search "
            "happened, which recording a score itself contradicts.")
    if trial_sr_variance < 0:
        raise CreationScoreMisuse(
            f"a negative Sharpe variance ({trial_sr_variance}) is not a "
            "variance")

    shape = measure(list(heldout_returns))
    if shape.skew_g1_corrected is None or shape.excess_kurtosis is None:
        raise CreationScoreMisuse(
            "the held-out series is too short or too degenerate for moment "
            "estimates; a DSR computed on defaulted moments would be a number "
            "wearing a method's name. return_shape.measure's own floors "
            "governed this refusal.")
    sharpe = _sharpe(list(heldout_returns))

    try:
        result = deflate(
            sharpe=sharpe, observations=len(heldout_returns),
            skewness=shape.skew_g1_corrected, kurtosis=shape.excess_kurtosis,
            trials=effective_trials, trial_sr_variance=trial_sr_variance,
            kurtosis_is_excess=True)
    except DeflatedSharpeMisuse as exc:
        raise CreationScoreMisuse(str(exc)) from exc

    hsr, fraction = haircut_sharpe(
        sharpe=sharpe, observations=len(heldout_returns),
        trials=effective_trials)

    return CreationScore(
        deflated_sharpe=result.deflated_sharpe,
        probabilistic_sharpe=result.probabilistic_sharpe,
        sharpe=sharpe, haircut_sharpe=hsr, haircut_fraction=fraction,
        effective_trials=effective_trials,
        observations=len(heldout_returns),
        skewness=result.skewness, kurtosis=result.kurtosis,
        expected_max_sharpe=result.expected_max_sr)
