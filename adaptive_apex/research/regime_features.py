"""R-EST-7 — the observable is a feature vector, not raw returns.

THE DIAGNOSIS THIS ANSWERS
===========================
The first fit (addendum 63) separated quiet days from violent days rather than
persistent regimes: two states at 24% and 67% annualised volatility, diagonals
0.75/0.64 (durations 4.0 and 2.8 bars), and **the high-volatility state
carrying the HIGHER mean return** — the signature of a two-component Gaussian
mixture absorbing fat tails.

**The cause is the observable, not the fit.** Raw returns separate states by
mean and variance; adding realized volatility, drawdown or range pushes the
model toward regimes defined by those instead, because returns alone discard
the structure traders care about. Recorded verbatim from the source, because
it is the principle and not an implementation note:

    "this choice is not a minor implementation detail — it changes what
    'regime' means in your model."

THREE REQUIREMENTS, AND EVERY FEATURE MEETS ALL THREE
======================================================
1. **STATIONARY.** A trending indicator misleads the model and must be
   differenced or detrended. Each feature's basis is stated below.
2. **COMPUTABLE FROM THE TRUSTED PREFIX ALONE** (R-TB-4) — no feature reads a
   bar the series declares incomplete.
3. **R-TB-3 COMPLIANT** — no feature reads a bar that had not closed at the
   decision moment. Every window here is BACKWARD-LOOKING and inclusive of the
   current bar: feature at index t uses bars in [t-L+1, t] and never t+1.
   `test_no_feature_reaches_forward` asserts this by perturbation rather than
   by inspection.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

#: Realized-volatility lookback, in bars.
#:
#: R1 — BASIS: **chosen a priori at the conventional monthly window.** 20
#: trading days is the standard realized-volatility horizon, and it is near
#: the shortest window that gives a usable second moment: the relative
#: standard error of a standard-deviation estimate from n observations is
#: about 1/sqrt(2(n-1)), which at n=20 is ~16% and at n=10 is ~24%. Shorter
#: windows make the volatility feature mostly estimation noise; much longer
#: ones smooth away the regime changes the model is meant to find.
RV_LOOKBACK = 20

#: Rolling-peak lookback for the drawdown feature, in bars.
#:
#: R1 — BASIS: **chosen a priori at one quarter (~60 trading days).** The
#: feature answers "how far below its recent high is this market", and the
#: horizon has to be long enough that the peak is a real high rather than last
#: week's noise, but short enough that the measure returns to zero within a
#: normal cycle. A quarter is the shortest conventional horizon meeting both.
#: It is not measured and should be revisited against out-of-sample evidence.
DRAWDOWN_LOOKBACK = 60

#: The warm-up the feature set costs, in RETURN observations.
WARMUP_BARS = max(RV_LOOKBACK, DRAWDOWN_LOOKBACK)

FEATURE_NAMES = ("log_return", "log_realized_vol", "drawdown")


@dataclass(frozen=True)
class FeatureSpec:
    """One feature, with everything R-EST-7 requires recorded against it."""

    name: str
    lookback_bars: int
    stationarity_basis: str
    reaches_forward: bool = False


#: The specification, as data, so a reader gets the bases without the code.
FEATURE_SPECS: tuple = (
    FeatureSpec(
        name="log_return",
        lookback_bars=1,
        stationarity_basis=(
            "A first difference of the log price. Log prices are I(1) for "
            "financial series; their first difference is I(0) by "
            "construction, which is the standard basis for taking returns "
            "rather than levels as the observable. This is also the feature "
            "R-EST-7 names as the minimum."),
    ),
    FeatureSpec(
        name="log_realized_vol",
        lookback_bars=RV_LOOKBACK,
        stationarity_basis=(
            "The LOG of the rolling standard deviation, not the level. Raw "
            "realized volatility is right-skewed, bounded below at zero and "
            "strongly persistent; its logarithm is approximately Gaussian and "
            "far closer to stationary — the standard treatment in the "
            "realized-volatility literature. Taking the log also matters for "
            "a GAUSSIAN emission model specifically: a right-skewed input "
            "would be fitted by a mixture that puts a state on the skew, "
            "which is the same failure mode as the first fit."),
    ),
    FeatureSpec(
        name="drawdown",
        lookback_bars=DRAWDOWN_LOOKBACK,
        stationarity_basis=(
            "Bounded in (-1, 0] by construction — a ratio of the current "
            "close to the maximum close over a fixed backward window — so it "
            "cannot trend and needs no differencing. Included because it is "
            "the one feature here that is NOT a volatility measure: it "
            "carries position-within-the-cycle, which volatility discards. "
            "Its orthogonality is measured rather than assumed — see "
            "`feature_correlations`."),
    ),
)


def _rolling_std(values: Sequence[float], end: int, window: int) -> float:
    """Sample standard deviation of `values[end-window+1 : end+1]`.

    INCLUSIVE OF `end` AND NOTHING AFTER IT — this is the R-TB-3 boundary,
    and it is the whole of the feature layer's compliance.
    """
    sample = values[end - window + 1: end + 1]
    n = len(sample)
    mean = sum(sample) / n
    var = sum((v - mean) ** 2 for v in sample) / (n - 1)
    return math.sqrt(var)


def build_features(closes: Sequence[float]) -> tuple:
    """The feature matrix, and the index of the first bar it covers.

    Returns `(rows, first_close_index)` where `rows[i]` is the vector for
    `closes[first_close_index + i]`.

    **THE WARM-UP SHORTENS THE USABLE SPAN, AND THE COST IS REPORTED RATHER
    THAN ABSORBED.** Returns cost one bar; the realized-volatility and
    drawdown windows cost `WARMUP_BARS` more.
    """
    if len(closes) < WARMUP_BARS + 2:
        raise ValueError(
            f"{len(closes)} closes cannot support a {WARMUP_BARS}-bar warm-up")

    returns = []
    for i in range(1, len(closes)):
        previous, current = float(closes[i - 1]), float(closes[i])
        if previous <= 0 or current <= 0:
            raise ValueError(
                f"non-positive close at index {i}: log returns are undefined "
                "and substituting zero would invent an observation")
        returns.append(math.log(current / previous))

    rows = []
    # `r` indexes `returns`; the corresponding close is `r + 1`.
    for r in range(WARMUP_BARS - 1, len(returns)):
        close_index = r + 1
        rv = _rolling_std(returns, r, RV_LOOKBACK)
        if rv <= 0:
            raise ValueError(
                f"zero realized volatility at close index {close_index}: the "
                "log is undefined, and a floor would be a value nobody "
                "measured")
        window = closes[close_index - DRAWDOWN_LOOKBACK + 1: close_index + 1]
        peak = max(float(c) for c in window)
        rows.append((returns[r], math.log(rv),
                     float(closes[close_index]) / peak - 1.0))

    return tuple(rows), WARMUP_BARS


def feature_correlations(rows: Sequence[Sequence[float]]) -> list:
    """Pearson correlations between features.

    **Collinearity is MEASURED, not assumed away.** A multivariate Gaussian
    HMM with near-collinear features has a near-singular covariance and will
    either fail to fit or fit something meaningless, so the number belongs in
    the record beside the fit rather than in a reviewer's head.
    """
    k = len(rows[0])
    columns = [[row[j] for row in rows] for j in range(k)]
    means = [sum(c) / len(c) for c in columns]

    def corr(a, b):
        ca, cb = columns[a], columns[b]
        ma, mb = means[a], means[b]
        num = sum((x - ma) * (y - mb) for x, y in zip(ca, cb))
        da = math.sqrt(sum((x - ma) ** 2 for x in ca))
        db = math.sqrt(sum((y - mb) ** 2 for y in cb))
        return num / (da * db) if da and db else 0.0

    return [[1.0 if i == j else corr(i, j) for j in range(k)] for i in range(k)]
