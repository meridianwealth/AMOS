"""The screening CORE — the statistics a screen is made of, ONCE.

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-76's modularity note:
*"the three proof harnesses ... each re-implement the shared core — the
Newey-West t, the direction test, the block bootstrap, the hold screen — so the
core exists three times in the PROOFS and zero times in the estate."* What the
estate runs instead, on every cell of every family, is
``present = m_on > m_off`` (`scripts/loop_background.py:1689`): the mean log
return on-position against the mean off-position. No statistic, no null, no
bar, no p-value. **What the system does in the mechanism's absence** is spend a
counted KC4 trial on a comparison that passes 52% of planted nulls and record
the outcome as the English words "edge present".

Measured at this cluster's station 1 (`scripts/measure_screen_core.py`,
`artifacts/measure_screen_core.json`, 2026-10-06), and every figure restated
from the row's own:

* the core exists **23 times across 11 concepts** in the harnesses, not three;
* **0 times** in `adaptive_apex/`, by an AST search over every module;
* of the 8 concepts duplicated across harnesses, **exactly 1 is behaviourally
  identical** — 7 diverge by return arity, by a short-sample guard, or by
  signature. They are not copies. They are variants nobody adjudicated;
* **0 of 9,542** screen trials in `data/trials/kc4_pool.jsonl` carry a p-value,
  so CL-77 component (5) — *"every look's p-value logged, BHY over the vector
  at phase end"* — is not computable from anything on disk.

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
=============================================
It returns a **calibrated p-value per look** and makes it the primary result.
No scenario asks for that; the gap asks for it. A screen whose output is a
boolean cannot be aggregated across looks, so no phase-end control exists
however good the single-look statistic is. The p-value is the unit the
accounting needs, and it is why this module is more than a de-duplication.

THE BANDWIDTH, AND WHY THE TEXTBOOK RULE IS KEPT DELIBERATELY
==============================================================
R1 — BASIS: **primary source cited, and the objection cited with it.**

All five HAC implementations in the harnesses use
``L = floor(4 * (n/100) ** (2/9))``. That is **Wooldridge (2012, sec. 12.5)**'s
textbook rule, identified as such by Lazarus, Lewis, Stock & Watson, *HAR
Inference: Recommendations for Practice*, JBES 36(4), 2018 — who recommend
AGAINST it:

    "If Newey-West tests are used, we recommend the truncation parameter rule
    S = 1.3T^(1/2) and (nonstandard) fixed-b critical values."

    "In the 23 regressions with empirical errors and the unrestricted NW
    estimator using the textbook rule, the 95th percentile of size distortions
    ranges from 0.04 to 0.14, with a mean of 0.077."

At a 3,300-bar dev frame the textbook rule gives ``L = 8`` and LLSW's gives
``S = 75``: nine times the bandwidth, and different critical values.

**The rule is kept, and the reason is structural rather than a preference.**
LLSW's distortions are measured against ASYMPTOTIC critical values. This module
never uses one: a look's p-value comes from the statistic's own simulated
distribution under a null fitted to that cell's own dev returns. A bandwidth
that biases the statistic biases it identically under the null and under the
alternative, so the size distortion cancels and what remains is the
bandwidth's effect on POWER — where LLSW's own size-power tradeoff puts the
textbook rule at the better end:

    "The textbook rule represents an extreme case of low power loss but high
    size distortion."

That was a falsifiable claim, it was measured rather than asserted, and **the
measurement PARTLY REFUTED IT.** `scripts/mc_screen_core.py` I3 sweeps a
spurious-regression world over the regressors' persistence (120 reps, 199
draws, 3-sigma bound 0.110 on the ruled 5%):

    rho    calibrated   asymptotic
    0.00     0.050        0.058
    0.40     0.025        0.033
    0.80     0.050        0.067
    0.95     0.092        0.225
    0.99     0.133        0.275

The calibration does absorb the textbook bandwidth's distortion — the
asymptotic route rejects 4.5x its nominal level at rho 0.95 where the
calibrated route still holds — **but it does not absorb it everywhere: at rho
0.99 the calibrated level BREACHES, at 0.133.**

So the claim is true over a domain and false outside it. The response is to
DECLARE the domain, not to widen the tolerance: `MAX_SCREENABLE_PERSISTENCE`
refuses a cell at or above 0.95, and `persistence_guard` runs before any
statistic. **The bandwidth therefore stays**, because inside the admitted
domain the measurement supports it, and the undefended regime is refused
instead of being screened badly.

It does not bind in practice: the estate's own series top out at |rho_1| 0.428
(134 cached series, 2026-10-06), nowhere near the bound. The reasoning is in
`research/R-CL22-76-screen-core.md` leg 2, and the estate reached the same
posture independently for the ratio shape in addendum 492.

WHAT IS NOT HERE
================
* **The eleven per-shape statistics.** This is the core; a shape owns its own
  statistic and bar. `SHAPE_REQUIREMENTS` declares what each shape needs so the
  routing is visible, but the shape screens are their own act.
* **A dev/holdout boundary.** The estate ALREADY OWNS IT. L03
  `CR-BOUNDARY-OWNER` consolidated 18 re-derivation sites across 9 files onto
  `holdout.boundary_for_dated` (CL-95). `dev_frame` here CALLS that owner. A
  24th copy would re-open a folded cluster.
* **A PSR.** `deflated_sharpe.probabilistic_sharpe` exists and is called, not
  reimplemented.

DETERMINISM
===========
No wall clock anywhere. Every date is a parameter. Every random draw comes from
a `numpy.random.Generator` the caller seeds, and the seed is recorded ON the
result, so a p-value can be recomputed from its own record.
"""

from __future__ import annotations

import dataclasses
import json
import math
from dataclasses import dataclass, field
from typing import Callable, Optional, Sequence

import numpy as np

from adaptive_apex.research.deflated_sharpe import (
    DeflatedSharpeMisuse, probabilistic_sharpe)
from adaptive_apex.research.holdout import boundary_for_dated
from adaptive_apex.research.shape_family_map import SHAPE_TO_FAMILY, SpecSilent

# --------------------------------------------------------------------------
# Refusals. Each one is a state a caller must handle, never a value it can
# mistake for a measurement.
# --------------------------------------------------------------------------


class ScreenRefused(Exception):
    """The screen did not run, and no p-value exists.

    Deliberately NOT a returned sentinel. A screen that returns 1.0 when it
    could not look is indistinguishable from one that looked and found
    nothing, and the estate has already paid for that confusion once: the
    live loop's `present = False` is returned both for "edge absent" and for
    "one side has no sample" (`loop_background.py`), so the progress ledger
    cannot tell a measurement from a refusal.
    """


class ScreenUnregistered(ScreenRefused):
    """No registered trial id. The look may not be spent.

    `edge_screen.open_screen` registers the question before the answer exists
    and the trial registry refuses a registration arriving with a result. This
    refusal is the other half: the statistic will not compute without the id
    that proves the registration happened first.
    """


class CostGateRefused(ScreenRefused):
    """The cell's cost could not be resolved, or exceeds the shape's break-even.

    Carries `absent` to separate the two: a cell too expensive to trade was
    MEASURED and excluded; a cell whose schedule is missing was NOT measured
    and is parked. Reading the second as the first is how a fail-closed
    registry turns into a silent zero.
    """

    def __init__(self, message: str, *, absent: bool, reason: str = ""):
        super().__init__(message)
        self.absent = absent
        self.reason = reason


class DataRequirementUnmet(ScreenRefused):
    """The shape needs a mark the cell does not carry (e.g. volume).

    Addendum 492: *"volume is a HARD fail for the oscillator shape, never a
    waiver."* The oscillator shape read WITH a volume mark is 89% power / 2%
    false; close-only it is 76% / 22% and reads bid-ask bounce as reversal.
    """


# --------------------------------------------------------------------------
# R1 provenance for every constant in this module. Never blank.
# --------------------------------------------------------------------------

#: The false-pass level. CL-76 ruling (a), self-resolved under Hussain's
#: delegation of 2026-10-01 (addendum 477) as *"the false-pass level per shape
#: (5%, the estate's existing level, CITED NOT CHOSEN)"*. Provisional pending
#: his confirm; it is the estate's level everywhere else, not a new number.
FALSE_PASS_LEVEL = 0.05

#: Wooldridge (2012, sec. 12.5), as identified by LLSW 2018. See the module
#: docstring for why the textbook rule is kept and what measures the decision.
HAC_BANDWIDTH_RULE = "wooldridge-2012-textbook: floor(4*(n/100)**(2/9))"

#: LLSW 2018's recommendation, carried so the alternative is in the code rather
#: than only in the research note. Not used; `hac_t` can be asked for it, and
#: `mc_screen_core.py` measures both.
HAC_BANDWIDTH_RULE_LLSW = "lazarus-lewis-stock-watson-2018: ceil(1.3*sqrt(n))"

#: Pesaran & Timmermann (1992) is an ASYMPTOTIC normal test. Below this many
#: observations the normal approximation is not trusted and the test refuses.
#: R1 — BASIS: **chosen a priori**, and it is the guard one of the three
#: harness copies already had (`mc_edge_screen.py:pt_p`) while the other two
#: lacked it. Measured IMMATERIAL at the estate's own n: a dev frame is in the
#: hundreds-to-thousands of bars (the data gate's own floor is 1,512 bars for
#: 8h), so this branch is the cheap safe one rather than a behaviour change.
DIRECTION_MIN_OBSERVATIONS = 10

#: Draws for a calibrated null. R1 — BASIS: **chosen a priori** at the value
#: the harnesses used, so a figure measured there is reproducible here. The
#: resolution floor it implies is stated on every result: the smallest
#: attainable p-value is 1/(draws+1), so a draw count below ~200 cannot
#: resolve the 5% level at all.
CALIBRATION_DRAWS = 999

#: Block length for the dependent-bootstrap null, in bars.
#: R1 — BASIS: **chosen a priori**, the value `mc_edge_screen_shapes3.py`
#: used (`block_idx(..., block=20)`), kept so its measurements reproduce.
#: **The named route NOT taken**, stated rather than left blank: Politis &
#: White (2004), with the Patton, Politis & White (2009) correction, estimate
#: the optimal block length from the series' own spectrum. It is not
#: implemented here; what IS implemented is their published upper bound as a
#: refusal, so an over-long block cannot pass silently.
NULL_BLOCK_BARS = 20


def politis_white_block_upper_bound(n: int) -> int:
    """Politis & White (2004)'s default upper bound, ceil(min(3*sqrt(n), n/3)).

    Used as a REFUSAL bound, not as a selection rule — the estimator itself is
    the route not taken (see `NULL_BLOCK_BARS`). A block longer than this
    cannot be defended from the paper that bounds it.
    """
    if n <= 0:
        raise ScreenRefused("a block bound on an empty series is undefined")
    return int(math.ceil(min(3.0 * math.sqrt(n), n / 3.0)))


# --------------------------------------------------------------------------
# The statistics. One each. Every divergence station 1 found is adjudicated
# here, in the open, rather than by whichever copy was read first.
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class HacResult:
    """The HAC regression's output.

    THE ADJUDICATION: five implementations, two return arities — three handed
    back only `t`, one handed back `(t, slope)`. Neither caller was wrong; they
    were working around a return type. One result object carries both, so a
    caller that wants the slope does not need a different function.
    """

    t: float
    slope: float
    intercept: float
    bandwidth: int
    bandwidth_rule: str
    observations: int


def hac_bandwidth(n: int, *, rule: str = HAC_BANDWIDTH_RULE) -> int:
    """The Bartlett truncation parameter. Both published rules, named."""
    if n <= 0:
        raise ScreenRefused("a bandwidth on an empty sample is undefined")
    if rule == HAC_BANDWIDTH_RULE:
        return int(math.floor(4 * (n / 100) ** (2 / 9)))
    if rule == HAC_BANDWIDTH_RULE_LLSW:
        return int(math.ceil(1.3 * math.sqrt(n)))
    raise ScreenRefused(
        f"bandwidth rule {rule!r} is not one of the two DECLARED rules. A "
        "third rule is a parameter nobody sourced; both of these carry a "
        "citation in this module's docstring.")


def hac_t(y: Sequence[float], x: Sequence[float], *,
          rule: str = HAC_BANDWIDTH_RULE, on: str = "slope") -> HacResult:
    """HAC (Newey-West, Bartlett) t-statistic for ``y = a + b*x + e``.

    `on` selects which coefficient the `t` reports — the SLOPE for a
    predictive regression, the INTERCEPT for an alpha. The harnesses had these
    as two near-identical functions (`nw_t`, `nw_t_alpha`); they are one
    regression asked two questions.
    """
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    if y.shape != x.shape:
        raise ScreenRefused(
            f"y has {y.shape} and x has {x.shape}: a regression of a series on "
            "a differently-shaped one is a misalignment, not a statistic")
    n = len(y)
    if n < 3:
        raise ScreenRefused(
            f"a HAC regression on {n} observations has no residual degrees of "
            "freedom; refused rather than returned as a number")

    X = np.column_stack([np.ones(n), x])
    try:
        XtX_inv = np.linalg.inv(X.T @ X)
    except np.linalg.LinAlgError as exc:
        raise ScreenRefused(
            "the regressor is collinear with the intercept (a constant "
            "position series screens nothing)") from exc
    beta = XtX_inv @ X.T @ y
    e = y - X @ beta
    L = hac_bandwidth(n, rule=rule)
    u = X * e[:, None]
    S = u.T @ u
    for lag in range(1, L + 1):
        w = 1.0 - lag / (L + 1)
        G = u[lag:].T @ u[:-lag]
        S = S + w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    idx = 0 if on == "intercept" else 1
    if on not in ("slope", "intercept"):
        raise ScreenRefused(f"`on` is 'slope' or 'intercept', not {on!r}")
    return HacResult(
        t=float(beta[idx] / math.sqrt(max(V[idx, idx], 1e-30))),
        slope=float(beta[1]), intercept=float(beta[0]),
        bandwidth=L, bandwidth_rule=rule, observations=n)


def hac_t_mean(x: Sequence[float], *,
               rule: str = HAC_BANDWIDTH_RULE) -> HacResult:
    """HAC t of a series' MEAN — the regression on a constant.

    Kept as its own entry point because a mean has no slope, so routing it
    through `hac_t` would require a fabricated regressor.
    """
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 3:
        raise ScreenRefused(
            f"a HAC mean on {n} observations is refused, not estimated")
    m = float(x.mean())
    e = x - m
    L = hac_bandwidth(n, rule=rule)
    S = float(e @ e)
    for lag in range(1, L + 1):
        S += 2 * (1.0 - lag / (L + 1)) * float(e[lag:] @ e[:-lag])
    return HacResult(t=float(m / math.sqrt(max(S, 1e-30) / n ** 2)),
                     slope=m, intercept=m, bandwidth=L,
                     bandwidth_rule=rule, observations=n)


#: The persistence beyond which this core REFUSES to screen.
#:
#: R1 — BASIS: **derived from data**, and the data is this cluster's own break
#: test. `scripts/mc_screen_core.py` I3 sweeps a spurious-regression world over
#: rho and measures the calibrated route's realised level against the ruled 5%
#: (120 reps, 199 draws, 3-sigma bound 0.110):
#:
#:     rho    calibrated   asymptotic
#:     0.00     0.050        0.058
#:     0.40     0.025        0.033
#:     0.80     0.050        0.067
#:     0.95     0.092        0.225
#:     0.99     0.133        0.275
#:
#: The calibration absorbs the textbook bandwidth's distortion up to 0.95 and
#: **BREACHES at 0.99** — the local-to-unity regime. So the design claim is
#: true over a domain and false outside it, and the honest response is to
#: DECLARE the domain rather than widen the tolerance.
#:
#: The bound is set at **0.95, the first rho where the margin disappears**
#: (0.092 against a 0.110 bound), not at 0.99 where it actually failed: a
#: bound placed at the failure point has no margin.
#:
#: **It does not bind in practice today, and that is stated so nobody reads it
#: as a live constraint:** measured over the 134 cached series with 400+ bars
#: (2026-10-06), daily log returns have median |rho_1| 0.024, p95 0.112, p99
#: 0.194, max 0.428, and NONE above 0.5.
#:
#: The estate reached this same posture independently from the other
#: direction: addendum 492 ships `|delta_hat| > 0.125 -> the null-imposing
#: bootstrap or IVX` for the ratio shape, and records the Campbell-Yogo
#: pretest as flagging the dangerous regime. **The named route NOT taken
#: here** is that pretest and IVX; this core refuses and names them rather
#: than implementing them, so a persistent cell waits for the shape screen
#: that owns it instead of being screened by a statistic that cannot hold its
#: level.
#: **Corrected during this cluster's attack pass:** the guard reads the
#: RETURNS' persistence only. See `persistence_guard` — reading the positions
#: too would have refused 12.8% of real SMA(200) cells, which measurement
#: shows are safe, while still missing the short-lookback case.
MAX_SCREENABLE_PERSISTENCE = 0.95


def lag1_autocorrelation(x: Sequence[float]) -> float:
    """Lag-1 autocorrelation. The persistence the guard reads."""
    a = np.asarray(x, dtype=float)
    if len(a) < 3:
        raise ScreenRefused("lag-1 autocorrelation needs at least 3 points")
    if float(a.std()) == 0.0:
        raise ScreenRefused("a constant series has no autocorrelation")
    return float(np.corrcoef(a[1:], a[:-1])[0, 1])


class PersistenceUndefended(ScreenRefused):
    """The cell is in the near-unit-root regime this core cannot hold a level in.

    Not a pass and not a fail: the look is NOT SPENT and the cell waits for a
    screen that owns the regime (the null-imposing bootstrap, or IVX with
    Campbell-Yogo's pretest — addendum 492's route for the ratio shape).
    Returning a verdict here would be reporting a 13% false-pass rate as if
    it were the ruled 5%.
    """


def persistence_guard(returns: Sequence[float],
                      positions: Sequence[float]) -> dict:
    """Refuse a cell whose RETURN persistence puts it outside the measured domain.

    **IT READS THE RETURNS ONLY, AND THE FIRST VERSION READ BOTH.** That was
    wrong in both directions and the attack pass measured it:

    * **A PERSISTENT POSITION IS SAFE.** A real SMA(200) rule's position
      series has lag-1 autocorrelation 0.93-0.97 (measured over 133 cached
      series), which the both-series form would have refused — 12.8% of
      SMA(200) cells, and `faber_sma` is the estate's most-used effect. On a
      genuine null with benign returns and exactly such a position, the
      calibrated level HOLDS: 0.025, 0.033, 0.033 at return persistences
      0.0 / 0.1 / 0.4, against a 0.110 bound. The position is held FIXED
      across every null draw, so its own dependence cannot bias the null
      distribution; only the resampled series' dependence can.
    * **THE BOTH-SERIES FORM ALSO MISSED THE REAL RISK**, which is return
      persistence at a SHORT lookback — an SMA(20) rule's position reads only
      0.77 and sails under a 0.95 bound.

    And the short-lookback case is NOT a calibration failure, which is why
    the guard does not try to catch it. On AR(1) returns an SMA(20) rule
    passes 14% at rho 0.1 and 82% at rho 0.4 — but **an AR(1) return series
    IS predictable at one bar, so those are TRUE passes of a real edge**, not
    false ones. CL-76 records the same thing: *"with the real series' own
    lag-1 dependence a past-return predictor passes 13-17% because it IS
    predictive at one bar (the toll gate's job)."* Killing a real-but-
    untradeable edge is the COST GATE's job and the toll gate's, not this
    guard's; a screen that refused it would be hiding an edge rather than
    pricing it.

    `positions` is still taken, and still reported, so a reader can see the
    position's persistence beside the verdict — it is just not a refusal
    criterion.
    """
    readings = {}
    for name, series in (("returns", returns), ("positions", positions)):
        try:
            readings[name] = lag1_autocorrelation(series)
        except ScreenRefused:
            readings[name] = None
    ret = readings.get("returns")
    worst = abs(ret) if ret is not None else 0.0
    if worst >= MAX_SCREENABLE_PERSISTENCE:
        raise PersistenceUndefended(
            f"lag-1 persistence {worst:.3f} is at or above the declared "
            f"bound of {MAX_SCREENABLE_PERSISTENCE}: measured, the calibrated "
            f"level breaches its 5% at this persistence (0.133 at rho 0.99, "
            f"mc_screen_core I3). The look is NOT spent — this cell waits for "
            f"the null-imposing bootstrap or IVX route (addendum 492), which "
            f"this core does not implement. Readings: {readings}")
    return {"lag1": readings, "worst_abs": worst,
            "read_for_refusal": "returns",
            "positions_reported_not_gated": readings.get("positions"),
            "bound": MAX_SCREENABLE_PERSISTENCE}


def normal_upper_tail(z: float) -> float:
    """P(Z > z) for a standard normal. The one copy; both harnesses agreed.

    This is the ASYMPTOTIC tail. It is here for the comparison `mc_screen_core`
    makes against the calibrated route, and it is deliberately NOT what
    `run_screen` reports — see the module docstring on the bandwidth.
    """
    return float(0.5 * math.erfc(z / math.sqrt(2)))


@dataclass(frozen=True)
class OnOff:
    """The on-position / off-position mean difference, and its sufficiency.

    THE ADJUDICATION: two implementations, two return arities — one returned
    `(difference, ok)` and one returned the difference alone. The FLAG IS NOT
    OPTIONAL. The live loop has an `undecidable: one side has no sample`
    branch precisely because a difference computed against an empty side is
    not a measurement, and a core that dropped the flag would hand that case
    back as a number.
    """

    difference: float
    sufficient: bool
    n_on: int
    n_off: int
    #: F321 / CL-1402: the two legs the difference is made of (mean log return
    #: per bar while on, while off), None when a side is insufficient. Kept so
    #: the record says which leg carried an edge (C-O8: a short-leg-only effect
    #: scores exactly zero; `prospecting/long_leg.py` reads them).
    mean_on: Optional[float] = None
    mean_off: Optional[float] = None


def on_off(returns: Sequence[float], positions: Sequence[float], *,
           min_side: int = 2) -> OnOff:
    """Mean return while on-position minus mean while off. The estate's own
    comparison, kept as a REPORTED quantity rather than as a verdict."""
    r = np.asarray(returns, dtype=float)
    p = np.asarray(positions, dtype=float)
    if r.shape != p.shape:
        raise ScreenRefused("returns and positions differ in length")
    on, off = r[p > 0], r[p <= 0]
    if len(on) < min_side or len(off) < min_side:
        return OnOff(difference=0.0, sufficient=False,
                     n_on=len(on), n_off=len(off))
    return OnOff(difference=float(on.mean() - off.mean()), sufficient=True,
                 n_on=len(on), n_off=len(off),
                 mean_on=float(on.mean()), mean_off=float(off.mean()))


def direction_statistic(returns: Sequence[float],
                        positions: Sequence[float]) -> float:
    """Pesaran-Timmermann (1992) directional accuracy, as a z-score.

    THE ADJUDICATION: three implementations, and the one in `mc_edge_screen.py`
    carried a `n < 10 -> return 1.0` guard the other two lacked. The guard is
    KEPT (see `DIRECTION_MIN_OBSERVATIONS`) and raised to a refusal rather
    than a p-value of 1.0, because 1.0 is a value a caller cannot tell from a
    computed "no evidence".

    Returns the z-score, not a p-value: the p-value is the calibrated one.
    """
    r = np.asarray(returns, dtype=float)
    p = np.asarray(positions, dtype=float)
    if r.shape != p.shape:
        raise ScreenRefused("returns and positions differ in length")
    n = len(r)
    if n < DIRECTION_MIN_OBSERVATIONS:
        raise ScreenRefused(
            f"Pesaran-Timmermann on {n} observations is below the declared "
            f"floor of {DIRECTION_MIN_OBSERVATIONS}: the test is asymptotic "
            "normal and its variance expression is not trusted here")
    y = (r > 0).astype(float)
    x = (p > 0).astype(float)
    P = float((y == x).mean())
    py, px = float(y.mean()), float(x.mean())
    Pstar = py * px + (1 - py) * (1 - px)
    var_P = Pstar * (1 - Pstar) / n
    var_Pstar = ((2 * py - 1) ** 2 * px * (1 - px) / n
                 + (2 * px - 1) ** 2 * py * (1 - py) / n
                 + 4 * py * px * (1 - py) * (1 - px) / n ** 2)
    denom = var_P - var_Pstar
    if denom <= 0:
        raise ScreenRefused(
            "the Pesaran-Timmermann variance is non-positive on this sample "
            "(a degenerate position or return sign); refused, not floored")
    return float((P - Pstar) / math.sqrt(denom))


def hold_screen_psr(returns: Sequence[float], *,
                    threshold: float = 0.0) -> float:
    """PSR of the cell's own return stream against `threshold`.

    THE ADJUDICATION: two implementations, differing in guard and signature.
    Both wrapped the SAME estate function. This is one wrapper over
    `deflated_sharpe.probabilistic_sharpe`, which is called and not
    reimplemented — the inventory check's whole point.

    The hold screen is the one screen CL-76 puts on every cell regardless of
    shape: measured 44% power / 6% false and 2.3 judge calls per true edge,
    against the mean comparison's 10.4 (addendum 464).
    """
    x = np.asarray(returns, dtype=float)
    if len(x) < 10:
        raise ScreenRefused(
            f"PSR on {len(x)} observations is refused: the sqrt(T-1) "
            "correction it applies is for short samples, not a licence to "
            "report one")
    sd = float(x.std(ddof=1))
    if sd <= 0:
        raise ScreenRefused("a zero-variance return stream has no Sharpe")
    sharpe = float(x.mean()) / sd
    z = (x - x.mean()) / x.std()
    try:
        return float(probabilistic_sharpe(
            sharpe=sharpe, threshold=threshold, observations=len(x),
            skewness=float((z ** 3).mean()), kurtosis=float((z ** 4).mean())))
    except DeflatedSharpeMisuse as exc:
        raise ScreenRefused(f"PSR refused this sample: {exc}") from exc


# --------------------------------------------------------------------------
# The calibrated null — the station that makes the p-value mean something.
# --------------------------------------------------------------------------

#: The two null models CL-76 names: *"one calibrated null (seeded block /
#: random-walk resampling)"*.
NULL_IID = "iid-resample"          # BLL 1992 random-walk-with-drift
NULL_BLOCK = "block-resample"      # preserves the series' own dependence
NULL_MODELS = (NULL_IID, NULL_BLOCK)


def resample_indices(rng: np.random.Generator, n: int, *, model: str,
                     block: int = NULL_BLOCK_BARS) -> np.ndarray:
    """Indices for one null draw. Seeded by the caller; never a global RNG."""
    if n <= 0:
        raise ScreenRefused("a resample of an empty series is undefined")
    if model == NULL_IID:
        return rng.integers(0, n, size=n)
    if model != NULL_BLOCK:
        raise ScreenRefused(
            f"null model {model!r} is not one of {NULL_MODELS}")
    if block < 1:
        raise ScreenRefused("a block shorter than one bar is not a block")
    bound = politis_white_block_upper_bound(n)
    if block > bound:
        raise ScreenRefused(
            f"block={block} exceeds Politis & White (2004)'s own upper bound "
            f"of {bound} at n={n}: a longer block has no published defence")
    starts = rng.integers(0, max(n - block, 1), size=int(math.ceil(n / block)))
    idx = np.concatenate([np.arange(s, s + block) for s in starts])[:n]
    return np.minimum(idx, n - 1)


@dataclass(frozen=True)
class CalibratedResult:
    """A statistic, and its p-value under a null fitted to this cell's series.

    `p_value` is EMPIRICAL — the (1 + #{null >= observed}) / (1 + draws) form,
    so it is never zero and its resolution floor is explicit. `floor` says the
    smallest p-value this draw count can express; a bar below the floor is
    unreachable and `run_screen` refuses rather than passes everything.
    """

    statistic: float
    p_value: float
    draws: int
    floor: float
    null_model: str
    seed: int
    asymptotic_p: Optional[float] = None

    def band(self, line: float):
        """The p's Monte Carlo error against `line` (F302 / CL-1695).

        The screen's statistic is computed ONCE on the real series and only
        the null draws move with the seed, so the exceedance count is
        binomial and sqrt(p(1 - p) / draws) IS the p's seed error
        (Phipson & Smyth 2010; Davidson & MacKinnon 2000 s5) -- unlike
        KC4's SPA, whose omega is re-estimated per seed (research/
        R-F302-performance-resampling.md s10). A RECORD: `present` reads
        the p, never the band."""
        from adaptive_apex.research.performance_resampling import mc_p_band
        return mc_p_band(self.p_value, self.draws, line)

    def band_clause(self, line: float) -> str:
        """The summary's band clause. It carries neither verdict phrase
        (`loop_background` reads the verdict by substring) and is never
        first (`look_ledger.p_from_summary` reads the `p=` prefix)."""
        # read as a plain function of `p_value` and `draws`, so any calibration
        # record carrying those two (a test's namespace too) states its band
        from adaptive_apex.research.performance_resampling import mc_p_band
        b = mc_p_band(self.p_value, self.draws, line)
        tail = ("straddles the level: another seed could cross it"
                if b.straddles else "clear of the level")
        return (f"Monte Carlo band +/-{b.half_width:.4f} "
                f"(se {b.se:.4f}, {self.draws} draws) {tail}")


def calibrated_p(statistic_of: Callable[[np.ndarray], float],
                 returns: Sequence[float], *, seed: int,
                 draws: int = CALIBRATION_DRAWS, model: str = NULL_BLOCK,
                 block: int = NULL_BLOCK_BARS,
                 asymptotic_p: Optional[float] = None) -> CalibratedResult:
    """The statistic on the real series, and its rank among null draws.

    `statistic_of` takes a return array and returns one number, larger meaning
    more edge. The null re-runs the SAME callable on resampled returns, so
    whatever bias the statistic carries is carried identically under the null —
    which is the whole argument for keeping the textbook bandwidth (module
    docstring, and `mc_screen_core.py` I3).
    """
    r = np.asarray(returns, dtype=float)
    if draws < 1:
        raise ScreenRefused("a calibrated null needs at least one draw")
    observed = float(statistic_of(r))
    rng = np.random.default_rng(seed)
    exceed = 0
    for _ in range(draws):
        exceed += _null_exceeds(rng, statistic_of, r, observed, model, block)
    return CalibratedResult(
        statistic=observed, p_value=(exceed + 1) / (draws + 1), draws=draws,
        floor=1.0 / (draws + 1), null_model=model, seed=seed,
        asymptotic_p=asymptotic_p)


def _null_exceeds(rng: np.random.Generator, statistic_of: Callable[[np.ndarray], float],
                  r: np.ndarray, observed: float, model: str, block: int) -> bool:
    """One null draw: does the resampled statistic reach the observed one?

    The ONE draw both `calibrated_p` and `continued_p` take, so the continued
    stream's first draws are the calibrated p's draws by construction.
    """
    idx = resample_indices(rng, len(r), model=model, block=block)
    try:
        return float(statistic_of(r[idx])) >= observed
    except ScreenRefused:
        # A refused draw is not evidence FOR the alternative. Counting it
        # as an exceedance would make a fragile statistic look
        # significant; counting it as a non-exceedance would do the
        # reverse. It is counted as an exceedance, the conservative side,
        # and the choice is stated rather than silent.
        return True


# --------------------------------------------------------------------------
# The phase-end continuation — F08 / CL-77, R-CL77-1 O2c (PROVISIONAL).
# --------------------------------------------------------------------------

#: The sequential stopping count h of Besag & Clifford (1991, Biometrika 78(2),
#: "Sequential Monte Carlo p-values"): stop at the h-th exceedance at draw L and
#: report h/L. R1 — BASIS: **primary source cited**, Sandve et al. (2011,
#: Bioinformatics 27(23)): *"suggest setting h=10 or 20"*; the lower end is
#: taken because the gate (research/R-CL77-1-phase-end-bhy-reach-four-steps.md
#: section 6, scripts/mc_cl77_bhy_reach.py) measured it valid (C1) and loses no
#: power against an exact oracle (C3) at h = 10.
CONTINUATION_EXCEEDANCES = 10


@dataclass(frozen=True, eq=False)
class PhaseP:
    """A look's phase-end p: the 999-draw stream CONTINUED, never restarted.

    THE GAP (R3, CL-77 component (5), note R-CL77-1): a calibrated p cannot fall
    below 1/(draws+1), and BHY's lone-discovery bar at a phase's m sits far
    below 1/1000, so the ruled phase-end control could discover nothing at 999
    draws, and running every look to `draws_needed(m)` costs about 24 CPU-hours
    a day at the sweep's m (note, step 1, O1). This continues the SAME seeded
    stream past the draws the 5% verdict reads, sequentially (Besag & Clifford,
    h = `CONTINUATION_EXCEEDANCES`), to a cap sized to the FORECAST m:

    * g at `first` draws >= h: the phase p is the fixed (g+1)/(first+1), the
      very p the verdict reads (Phipson & Smyth 2010's exact estimator);
    * else the stream continues to the h-th exceedance at draw L: p = h/L;
    * else, at the cap: p = (g+1)/(cap+1), `capped`, and the generator state and
      the frame are SNAPSHOT so `top_up` can resume it at phase end, when m is
      known. A resumed stream equals an uninterrupted one (note E2; the gate's
      amended C4 measured 0 mismatched p).

    The frame is snapshot, not re-read: a top-up that re-read the cache would
    resume on restated bytes (`series/fingerprint.py`: 40 of 74 `.US` pairs
    differ between two fetch days), which is a different test, not a
    continuation (note step 3, O2b; the gate's `--plant-restated`).
    """

    p_value: float
    draws: int
    exceedances: int
    cap: int
    capped: bool
    first: int
    h: int
    statistic: str
    seed: int
    null_model: str
    block: int
    observed: float
    #: The generator's `bit_generator.state` at the cap, as JSON-safe data.
    state: Optional[dict] = None
    #: The frame snapshot: the dev returns and positions the stream ran on.
    returns: Optional[np.ndarray] = None
    positions: Optional[np.ndarray] = None
    topped_up_from: Optional[int] = None

    def summary(self) -> str:
        how = (f"capped at {self.cap}" if self.capped
               else f"stopped at {self.draws} draws, h={self.h}"
               if self.draws > self.first else f"fixed at {self.first} draws")
        top = f", topped up from {self.topped_up_from}" if self.topped_up_from else ""
        return f"phase_p={self.p_value:.3e} ({how}{top})"


def statistic_callable(statistic: str, positions) -> Callable[[np.ndarray], float]:
    """The null-draw callable for a declared statistic, given the positions.

    `run_screen` builds its statistic here, and `top_up` rebuilds a capped
    look's from its snapshot here, so the two cannot drift.
    """
    p = positions
    if statistic == "direction":
        def stat_of(rr):
            return direction_statistic(rr, p)
    elif statistic == "on_off_calibrated":
        def stat_of(rr):
            o = on_off(rr, p)
            if not o.sufficient:
                raise ScreenRefused("a side has no sample in this draw")
            return o.difference
    elif statistic == "hold":
        def stat_of(rr):
            return hold_screen_psr(rr)
    elif statistic == "hac_slope":
        def stat_of(rr):
            return hac_t(rr, p).t
    else:
        raise ScreenRefused(f"statistic {statistic!r} is not in {STATISTICS}")
    return stat_of


def continued_p(statistic_of: Callable[[np.ndarray], float],
                returns: Sequence[float], *, seed: int, cap: int,
                statistic: str, positions=None,
                first: int = CALIBRATION_DRAWS,
                h: int = CONTINUATION_EXCEEDANCES,
                model: str = NULL_BLOCK, block: int = NULL_BLOCK_BARS,
                asymptotic_p: Optional[float] = None):
    """`(CalibratedResult, PhaseP)`: the first `first` draws exactly as
    `calibrated_p` takes them, then the same stream continued to the cap.

    The CalibratedResult equals `calibrated_p(..., draws=first)` bit for bit,
    so a caller's 5% verdict reads what it read before (the gate's C2: 0 of
    6,000 mismatches per seed).
    """
    if cap < first:
        raise ScreenRefused(
            f"a continuation cap of {cap} is below the {first} draws the "
            "verdict reads: the phase p would be coarser than the per-look p")
    if h < 1 or first < 1:
        raise ScreenRefused("a continuation needs h >= 1 and first >= 1")
    r = np.asarray(returns, dtype=float)
    observed = float(statistic_of(r))
    rng = np.random.default_rng(seed)
    g = 0
    for _ in range(first):
        g += _null_exceeds(rng, statistic_of, r, observed, model, block)
    calibration = CalibratedResult(
        statistic=observed, p_value=(g + 1) / (first + 1), draws=first,
        floor=1.0 / (first + 1), null_model=model, seed=seed,
        asymptotic_p=asymptotic_p)
    common = dict(cap=cap, first=first, h=h, statistic=statistic, seed=seed,
                  null_model=model, block=block, observed=observed)
    if g >= h:
        return calibration, PhaseP(p_value=calibration.p_value, draws=first,
                                   exceedances=g, capped=False, **common)
    for i in range(first + 1, cap + 1):
        g += _null_exceeds(rng, statistic_of, r, observed, model, block)
        if g >= h:
            return calibration, PhaseP(p_value=h / i, draws=i, exceedances=g,
                                       capped=False, **common)
    state = json.loads(json.dumps(rng.bit_generator.state))
    pos = None if positions is None else np.asarray(positions, dtype=float).copy()
    return calibration, PhaseP(p_value=(g + 1) / (cap + 1), draws=cap,
                               exceedances=g, capped=True, state=state,
                               returns=r.copy(), positions=pos, **common)


def top_up(phase: PhaseP, *, to_cap: int) -> PhaseP:
    """Resume a capped look's stream from its snapshot to `to_cap` draws.

    A look not capped, or a target at or below its cap, is returned unchanged:
    its p already rests on at least the draws the phase needs. A look whose
    snapshot is lost is REFUSED here, and the caller keeps its capped p and
    counts it (it is never dropped from m).
    """
    if not phase.capped or to_cap <= phase.cap:
        return phase
    if phase.state is None or phase.returns is None:
        raise ScreenRefused(
            f"the look's snapshot is lost (state {'kept' if phase.state else 'lost'}, "
            f"frame {'kept' if phase.returns is not None else 'lost'}): it cannot be "
            "resumed, and re-reading the series would be a different test")
    statistic_of = statistic_callable(phase.statistic, phase.positions)
    rng = np.random.default_rng()
    rng.bit_generator.state = phase.state
    r, g = phase.returns, phase.exceedances
    for i in range(phase.cap + 1, to_cap + 1):
        g += _null_exceeds(rng, statistic_of, r, phase.observed,
                           phase.null_model, phase.block)
        if g >= phase.h:
            return dataclasses.replace(
                phase, p_value=phase.h / i, draws=i, exceedances=g, cap=to_cap,
                capped=False, state=None, returns=None, positions=None,
                topped_up_from=phase.cap)
    return dataclasses.replace(
        phase, p_value=(g + 1) / (to_cap + 1), draws=to_cap, exceedances=g,
        cap=to_cap, capped=True, state=json.loads(json.dumps(rng.bit_generator.state)),
        topped_up_from=phase.cap)


# --------------------------------------------------------------------------
# The dev frame — via the owner L03 consolidated onto. Not a 24th copy.
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class DevFrame:
    """The development span, and the promise that the holdout was not read."""

    returns: np.ndarray
    positions: np.ndarray
    dev_bars: int
    total_bars: int
    holdout_bars: int
    holdout_is_thin: bool


def dev_frame(dated: Sequence, positions_of: Callable[[Sequence], Sequence],
              *, warmup: int = 0) -> DevFrame:
    """Build the dev frame from `[(date, close)]`, holdout untouched.

    THE ADJUDICATION: `dev_frame` was one of the duplicated concepts (two
    copies, two arities) — and the estate ALREADY OWNS the boundary. L03
    `CR-BOUNDARY-OWNER` put 18 re-derivation sites across 9 files onto
    `holdout.boundary_for_dated`, whose docstring says *"ONE owner for a
    figure that had eighteen (CL-95)"*. This calls it.

    `positions_of` is given the DEV ROWS ONLY. A position rule cannot see a
    bar the screen may not see, which is the structural half of the
    no-reused-holdout guarantee: there is no path here that hands the rule the
    full series.
    """
    boundary = boundary_for_dated(dated)
    dev_rows = list(dated[:boundary.index])
    if len(dev_rows) <= warmup + 2:
        raise ScreenRefused(
            f"a {len(dev_rows)}-bar dev span with a {warmup}-bar warmup leaves "
            "nothing to screen")
    pos = np.asarray(list(positions_of(dev_rows)), dtype=float)
    closes = np.asarray([c for _, c in dev_rows], dtype=float)
    if len(pos) != len(dev_rows):
        raise ScreenRefused(
            f"the position rule returned {len(pos)} marks for "
            f"{len(dev_rows)} dev bars")
    if np.any(closes <= 0):
        raise ScreenRefused("a non-positive close has no log return")
    rets = np.diff(np.log(closes))
    # The position is lagged by one bar: a bar's return is earned by the
    # position held going INTO it. Reading the same bar's position is the
    # hindsight-label defect, so the alignment is fixed here rather than left
    # to each caller.
    pos_lagged = pos[:-1]
    if warmup:
        rets, pos_lagged = rets[warmup:], pos_lagged[warmup:]
    return DevFrame(
        returns=rets, positions=pos_lagged, dev_bars=len(dev_rows),
        total_bars=len(dated),
        holdout_bars=len(dated) - boundary.index,
        holdout_is_thin=bool(getattr(boundary, "thin", False)))


# --------------------------------------------------------------------------
# The cost gate, and the shape's data requirement — the two stations
# addendum 492 added BEFORE the look.
# --------------------------------------------------------------------------

#: Break-even cost per trade, in basis points, per shape. A cell whose registry
#: cost exceeds its shape's break-even is not screened and spends no trial.
#:
#: R1 — BASIS for every entry: **primary source cited**, from addendum 492's
#: reading pass, and each is the figure that reading recorded:
#:   * `ma_cross` — Han, Yang & Zhou's own break-even table for MA(10),
#:     28.8-64.5 bps per trade. The LOW end is taken, a priori, because the
#:     table's high end is a portfolio and the estate trades single names.
#:   * `oscillator_extreme` / `stretch` — de Groot's reversal arithmetic is
#:     "dead at 160 bps round trip by two orders", so the break-even is far
#:     below any schedule the estate holds. Entered at the measured 28.8 floor
#:     rather than zero so the gate's refusal names a number.
#: Shapes with no measured break-even are ABSENT from this map deliberately —
#: `cost_gate` refuses on an absent shape rather than defaulting, which is the
#: registry's own no-default rule applied one level up.
SHAPE_BREAK_EVEN_BPS = {
    "ma_cross": 28.8,
    "oscillator_extreme": 28.8,
    "stretch": 28.8,
}

#: What each shape must have on the cell before it may be screened.
#: Addendum 492: *"volume is a HARD fail for the oscillator shape, never a
#: waiver"* — the post-shock reversal read with a volume mark is 89% power / 2%
#: false, close-only 76% / 22% and reads bid-ask bounce as reversal.
SHAPE_REQUIREMENTS = {
    "oscillator_extreme": ("volume",),
}


@dataclass(frozen=True)
class CostVerdict:
    """What the gate resolved, with the schedule that answered it."""

    round_trip_bps: float
    break_even_bps: float
    passes: bool
    schedule_id: str
    as_of: str


def cost_gate(registry, *, shape: str, instrument_id: str, venue_id: str,
              account_class: str, size_usd: float, as_of,
              share_price: Optional[float] = None) -> CostVerdict:
    """Resolve the cell's round-trip cost and compare it to the shape's bar.

    **FAIL-CLOSED, and this is the point.** `cost_registry` enforces no
    default, no nearest match and no silent zero: an unregistered
    (instrument, venue, account_class) raises `CostScheduleAbsent`
    deliberately. This function does NOT catch that into a number. It
    re-raises as `CostGateRefused(absent=True)` so the caller parks the cell
    and the absence is named — because a gate that read an absent schedule as
    zero would screen exactly the cells it exists to exclude, silently.

    Resolution is bitemporal: `as_of` is REQUIRED and threaded, never a clock.
    A per-share schedule additionally requires `share_price`; without one the
    correct answer is ABSENT with a reason, never a figure.
    """
    from adaptive_apex.execution.cost_registry import CostScheduleAbsent

    if shape not in SHAPE_BREAK_EVEN_BPS:
        raise CostGateRefused(
            f"shape {shape!r} has no MEASURED break-even cost, so no cost "
            f"comparison is defined for it. Declared shapes: "
            f"{sorted(SHAPE_BREAK_EVEN_BPS)}. Refused rather than defaulted — "
            "a default here is the silent zero one level up from the registry.",
            absent=True, reason="no break-even measured for this shape")
    break_even = SHAPE_BREAK_EVEN_BPS[shape]

    legs = {}
    # The registry's own vocabulary, and it is not arbitrary: it refuses
    # anything but these two because "Long-only spot: there is no short side."
    # A screen that asked for a SELL leg would be pricing a position this
    # mandate cannot take.
    for side in ("BUY", "SELL_TO_CLOSE"):
        kwargs = dict(instrument_id=instrument_id, venue_id=venue_id,
                      account_class=account_class, side=side,
                      size_usd=size_usd, as_of_timestamp=as_of)
        if share_price is not None:
            kwargs["share_price_usd"] = share_price
        try:
            legs[side] = registry.resolve(**kwargs)
        except CostScheduleAbsent as exc:
            raise CostGateRefused(
                f"no cost schedule for ({instrument_id}, {venue_id}, "
                f"{account_class}) as of {as_of}: {exc}. The cell is PARKED, "
                "not screened — an absent schedule is not a zero cost.",
                absent=True, reason=str(exc)) from exc
        except TypeError as exc:
            raise CostGateRefused(
                f"the registry refused the lookup's shape for "
                f"{instrument_id}: {exc}. A per-share schedule needs the share "
                "price at lookup; without one the answer is ABSENT, never a "
                "number.", absent=True, reason=str(exc)) from exc

    round_trip = sum(_bps_of(legs[s]) for s in ("BUY", "SELL_TO_CLOSE"))
    passes = round_trip <= break_even
    verdict = CostVerdict(
        round_trip_bps=round_trip, break_even_bps=break_even, passes=passes,
        schedule_id=(f"{legs['BUY'].schedule_id}"
                     f"+{legs['SELL_TO_CLOSE'].schedule_id}"),
        as_of=str(as_of))
    if not passes:
        raise CostGateRefused(
            f"{instrument_id} {shape}: round trip {round_trip:.1f} bps exceeds "
            f"the shape's break-even of {break_even:.1f} bps. MEASURED and "
            "excluded; no trial is spent.", absent=False,
            reason=f"{round_trip:.1f} > {break_even:.1f} bps")
    return verdict


def _bps_of(estimate) -> float:
    """Total cost of one leg in basis points of notional.

    Reads the estimate's own components rather than a single field, because
    `RegistryCostEstimate` deliberately splits commission, spread, slippage,
    impact, tax, fx and custody — and a gate that read only the commission
    would pass a cell whose spread is the cost.
    """
    total = 0.0
    for name, component in estimate.components.items():
        bps = getattr(component, "bps", None)
        if bps is None:
            raise CostGateRefused(
                f"component {name!r} carries no bps figure, so the round trip "
                "cannot be totalled. Refused rather than treated as zero.",
                absent=True, reason=f"{name} has no bps")
        total += float(bps)
    return total


def require_data(shape: str, available_marks: Sequence[str]) -> None:
    """Refuse a shape whose required mark the cell does not carry."""
    needed = SHAPE_REQUIREMENTS.get(shape, ())
    missing = [m for m in needed if m not in set(available_marks)]
    if missing:
        raise DataRequirementUnmet(
            f"shape {shape!r} requires {needed} and the cell carries "
            f"{sorted(set(available_marks))}; missing {missing}. Addendum 492: "
            "volume is a HARD fail for the oscillator shape, never a waiver — "
            "close-only it reads bid-ask bounce as reversal (22% false).")


# --------------------------------------------------------------------------
# The shape routing table, keyed off the map's own closed vocabulary.
# --------------------------------------------------------------------------

#: Which statistic screens which shape, and at what bar. Keyed off
#: `shape_family_map.SHAPE_TO_FAMILY`'s closed eleven-shape vocabulary — the
#: same key the screen record already carries and the live loop already has in
#: scope 18 lines below its mean comparison.
#:
#: A shape absent from this table is SPEC SILENT, exactly as an unmapped shape
#: is in `shape_family_map`: *"A shape the map does not know is SPEC SILENT,
#: not 'nearest neighbour'."* Applying a neighbouring shape's statistic is the
#: 74-collapse's error one level down, and `mc_screen_core.py` plants it.
SHAPE_STATISTIC = {
    "trend": "direction",
    "ma_cross": "direction",
    "breakout": "direction",
    "stretch": "on_off_calibrated",
    "oscillator_extreme": "on_off_calibrated",
    "inverse_volatility": "hold",
    "calendar": "direction",
}

STATISTICS = ("direction", "on_off_calibrated", "hold", "hac_slope")


def statistic_for(shape: str) -> str:
    """The shape's statistic, or SPEC SILENT. Never a nearest neighbour."""
    if shape not in SHAPE_TO_FAMILY:
        raise SpecSilent(
            f"shape {shape!r} is outside the map's closed vocabulary; the "
            "screen declines to invent a statistic for it")
    if shape not in SHAPE_STATISTIC:
        raise SpecSilent(
            f"shape {shape!r} is in the map but no statistic is DECLARED for "
            f"it. Declared: {sorted(SHAPE_STATISTIC)}. A neighbouring shape's "
            "statistic is the 74-collapse's error at the statistic level — "
            "the strategy WAITS for a ruling.")
    return SHAPE_STATISTIC[shape]


# --------------------------------------------------------------------------
# The one entry point.
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class ScreenOutcome:
    """One look's result: a p-value, a bar, a verdict, and its own provenance.

    `present` is DERIVED from `p_value <= level` and is not independently
    settable, so the verdict cannot disagree with the number that produced it.
    """

    instrument: str
    shape: str
    statistic: str
    trial_id: str
    calibration: CalibratedResult
    level: float
    dev_bars: int
    observations: int
    on_off_reported: OnOff
    cost: Optional[CostVerdict] = None
    #: The guard's own reading, carried so a reader can see the persistence
    #: the verdict was computed at rather than having to re-derive it.
    persistence: Optional[dict] = None
    notes: tuple = field(default_factory=tuple)
    #: The phase-end p (R-CL77-1 O2c), when `run_screen` was given a cap. A
    #: READING for the phase-end control; the verdict never reads it.
    phase: Optional[PhaseP] = None

    @property
    def p_value(self) -> float:
        return self.calibration.p_value

    @property
    def present(self) -> bool:
        return self.calibration.p_value <= self.level

    def _legs_clause(self) -> str:
        """F321 / CL-1402: the legs, after the contrast, so a reader of the pool
        can see which side carried the edge. Words chosen to contain neither
        'edge present' nor 'edge absent' (`loop_background` reads the verdict
        by substring)."""
        oo = self.on_off_reported
        if not oo.sufficient or oo.mean_on is None or oo.mean_off is None:
            return ""
        return (f"; legs: on {oo.mean_on * 1e4:.2f} vs off "
                f"{oo.mean_off * 1e4:.2f} bps/day (reported, not the verdict)")

    def result_summary(self) -> str:
        """The line the trial registry records. Carries the p-value.

        Measured 2026-10-06: 0 of 9,542 screen resolutions in
        `data/trials/kc4_pool.jsonl` carry a p-value, which is why CL-77
        component (5)'s phase-end BHY control over the vector of looks is not
        computable from anything on disk. This string is where that changes,
        and the p-value is first so a reader cannot miss it.
        """
        return (
            f"p={self.calibration.p_value:.4f} "
            f"(floor {self.calibration.floor:.4f}, "
            f"{self.calibration.draws} draws, "
            f"null {self.calibration.null_model}, "
            f"seed {self.calibration.seed}) "
            f"{'edge present' if self.present else 'edge absent'} "
            f"at level {self.level:.3f}: {self.statistic} on {self.shape}, "
            f"statistic {self.calibration.statistic:.4f}, "
            f"{self.observations} dev observations of {self.dev_bars} bars; "
            f"on-off {self.on_off_reported.difference * 1e4:.2f} bps/day "
            f"(reported, not the verdict)"
            + self._legs_clause()
            # F302 / CL-1695: the p's own simulation error at the level
            + f"; {CalibratedResult.band_clause(self.calibration, self.level)}"
            + (f"; {self.phase.summary()}" if self.phase is not None else ""))


def run_screen(*, instrument: str, shape: str, trial_id: str,
               frame: DevFrame, seed: int, level: float = FALSE_PASS_LEVEL,
               draws: int = CALIBRATION_DRAWS, null_model: str = NULL_BLOCK,
               cost: Optional[CostVerdict] = None,
               available_marks: Sequence[str] = (),
               phase_cap: Optional[int] = None) -> ScreenOutcome:
    """Screen one cell: route by shape, calibrate, and return a p-value.

    `trial_id` is REQUIRED and non-empty. There is no path to a computed
    statistic that has not passed through `edge_screen.open_screen` first —
    the registration row is written while the result does not exist, and this
    refusal is the other half of that guarantee.

    The holdout is structurally unreachable: this function takes a `DevFrame`
    and never the series, and `dev_frame` hands the position rule the dev rows
    only.

    `phase_cap` (F08 / CL-77, R-CL77-1 O2c, PROVISIONAL): when given, the same
    seeded stream continues past `draws` for the PHASE-END p only
    (`continued_p`), and the outcome carries it as `phase`. The verdict and
    `p_value` still read the `draws`-draw p, bit for bit.
    """
    if not (trial_id or "").strip():
        raise ScreenUnregistered(
            "a screen without a registered trial id is an uncounted look — "
            "the exact defect the KC4 apparatus prices. Call "
            "`edge_screen.open_screen` first and pass its trial id.")
    if not 0.0 < level < 1.0:
        raise ScreenRefused(f"level={level} is not a proper significance level")

    statistic = statistic_for(shape)          # SPEC SILENT, never a neighbour
    require_data(shape, available_marks)

    floor = 1.0 / (draws + 1)
    if level < floor:
        raise ScreenRefused(
            f"level {level} is below this calibration's resolution floor of "
            f"{floor:.5f} at {draws} draws: no observed statistic could ever "
            "reach it, so every cell would pass as absent. Raise the draws or "
            "the level; do not run a bar that cannot be met.")

    r, p = frame.returns, frame.positions

    # The persistence guard runs BEFORE any statistic and before the trial is
    # treated as spent: a cell in the near-unit-root regime is one this core
    # cannot hold a level in, measured, so it waits rather than receiving a
    # verdict worth 13% where 5% was ruled.
    persistence = persistence_guard(r, p)

    reported = on_off(r, p)

    # The statistic is built by the ONE builder `top_up` also uses, so a
    # capped look resumed at phase end runs the statistic its stream began on.
    stat_of = statistic_callable(statistic, p)
    asym = None
    if statistic == "direction":
        try:
            asym = normal_upper_tail(direction_statistic(r, p))
        except ScreenRefused:
            asym = None
    elif statistic == "hac_slope":
        asym = normal_upper_tail(hac_t(r, p).t)

    if not reported.sufficient and statistic == "on_off_calibrated":
        raise ScreenRefused(
            f"{instrument} {shape}: one side has no sample "
            f"({reported.n_on} on, {reported.n_off} off). Refused, so the "
            "ledger can tell this from a measured absence — which the live "
            "loop's shared `present = False` cannot.")

    phase = None
    if phase_cap is None:
        calibration = calibrated_p(stat_of, r, seed=seed, draws=draws,
                                   model=null_model, asymptotic_p=asym)
    else:
        calibration, phase = continued_p(
            stat_of, r, seed=seed, cap=phase_cap, statistic=statistic,
            positions=p, first=draws, model=null_model, asymptotic_p=asym)
    return ScreenOutcome(
        instrument=instrument, shape=shape, statistic=statistic,
        trial_id=trial_id, calibration=calibration, level=level,
        dev_bars=frame.dev_bars, observations=len(r),
        on_off_reported=reported, cost=cost, persistence=persistence,
        phase=phase,
        notes=(("holdout is THIN and was reported, never resized",)
               if frame.holdout_is_thin else ()))
