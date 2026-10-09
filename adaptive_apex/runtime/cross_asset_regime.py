"""A CROSS-ASSET regime estimator — the model R-VOC-4 reserved states for.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `runtime/regime_estimator.py` reads
one instrument, so R-VOC-4 (Hussain, 2026-08-14) forbids it the cross-asset
names. `c1_1_oracle` requires exactly one of them —
`regime_declared == "HIGH_VOLATILITY_DISLOCATION"` — so C1 was not scoreable
however good the single-asset model got. Addendum 86 recorded that the gap had
been misidentified: not *"Apex declares no regime"* but *"Apex has no
cross-asset regime model"*.

**What Apex does in its absence:** C1×4 and C4×3 stay NOT_REGISTRABLE, and any
strategy conditioning on market-wide stress reads a single instrument's
volatility and calls it a regime.

WHAT THIS READS THAT A SINGLE-ASSET MODEL CANNOT
=================================================
R-VOC-4's own grounds for the division: risk-on/risk-off *"is defined by
capital rotating BETWEEN asset classes and is measured across many markets at
once"*, and dislocation *"denotes cross-market arbitrage-parity violations,
not single-asset volatility"*. Four inputs, none of them one price series:

  * **term_ratio = VIXCLS / VXVCLS.** Above 1.0 is BACKWARDATION — near-term
    fear priced above three-month. **This is the load-bearing input and the
    only one that is a market-STRUCTURE signal rather than a level**: a high
    VIX says the market is frightened, an inverted term structure says it
    expects the fright to resolve faster than it can hedge. Backwardation on
    7.6% of days 2011-2026.
  * **rho_proxy** — index variance over mean single-name variance across the
    point-in-time universe. Rises toward 1.0 when names stop moving
    independently, which is what a market that has stopped discriminating
    looks like numerically.
  * **participation** — share of the PIT universe below its 200-day MA.
  * **vix** — the level, as the volatility term.

WHAT IT REFUSES TO EMIT, AND WHY THAT IS NOT A GAP IN THE BUILD
================================================================
R-VOC-4 lists five cross-asset states. **This model emits three and declares
the other two unavailable with the input that is missing**, rather than
inferring them from what happens to be at hand:

  * `LIQUIDITY_STRESS` — needs bid/ask depth ACROSS markets. The estate has
    Kraken order-book depth for crypto and nothing for equities, so a
    liquidity claim about the equity market would rest on no liquidity data.
  * `COMMODITY_OR_INFLATION_SHOCK` — no commodity series is in the stack.
    Breakevens (T10YIE) are reachable and are not a commodity shock; calling
    one the other is the substitution this estate keeps being bitten by.

`MAX_SUPPORT_STATES` is 3, so the three emitted are also the most a call may
carry — the cap and the capability coincide here by accident, and the two are
not the same fact.

POINT-IN-TIME, ON THE SAME TERMS AS THE SINGLE-ASSET MODEL
===========================================================
Thresholds are expanding-window quantiles fitted only on panel rows at or
before `fit_input_span_end`, and the estimator resolves a dated `ParameterSet`
through `ParameterStore` before it will estimate — so both R-PS-1 conjuncts
bind and the `FILTERED` mark SVC-024 stamps stays checkable rather than
asserted.

DETERMINISM
===========
No clock, no randomness. Quantiles are exact order statistics.
"""

from __future__ import annotations

import math
from typing import Mapping, Optional, Sequence

from adaptive_apex.runtime.parameter_store import ParameterSet, ParameterStore
from adaptive_apex.runtime.regime_estimator import (
    FLOOR, RegimeEstimatorError, _quantile,
)

FAMILY = "regime.cross_asset.panel"
#: CROSS-2 (F40 / CL-137, 2026-10-08): the four logistic scales are FITTED on
#: the fit span in each input's own dispersion; CROSS-1 had absolute
#: constants. Two versions are two models — the loop keys its record on this.
MODEL_VERSION = "CROSS-2"
#: The retired model, kept REPRODUCIBLE rather than deleted: `fit(...,
#: model_version=CROSS_1)` records these constants as its scales, so every
#: call written under CROSS-1 can still be recomputed from its own set.
CROSS_1 = "CROSS-1"
MODEL_VERSIONS = (CROSS_1, MODEL_VERSION)

#: R-EST-5's floor, same as the single-asset model. Panel rows, not bars —
#: the panel is already one row per trading day with its own warm-up spent.
MIN_ROWS = 250

#: The three this model may emit. The other two cross-asset names are
#: DECLARED UNAVAILABLE below rather than silently unused, because "the model
#: never emits it" and "the model cannot see it" are different facts.
EMITTED = ("RISK_ON_TREND", "RISK_OFF_TREND", "HIGH_VOLATILITY_DISLOCATION")

#: name -> the input that is missing. Carried so a reader asking "why does
#: this never fire" gets an answer instead of an absence.
NOT_EMITTABLE = {
    "LIQUIDITY_STRESS":
        "needs bid/ask depth across markets; the estate holds Kraken crypto "
        "depth and nothing for equities",
    "COMMODITY_OR_INFLATION_SHOCK":
        "no commodity series is in the stack; T10YIE breakevens are reachable "
        "and are a different quantity",
}

#: Columns every panel row must carry before the estimator will use it.
REQUIRED = ("vix", "term_ratio", "participation", "rho_proxy")

#: column -> the parameter holding its threshold.
THRESHOLD_OF = {"vix": "vix_high", "term_ratio": "term_inversion",
                "rho_proxy": "rho_high", "participation": "participation_weak"}


def scale_key(column: str) -> str:
    """The parameter name a fitted set records `column`'s logistic scale under."""
    return f"scale_{column}"


#: CROSS-1's four scales, in each input's own units. **R1 — BASIS: none was
#: ever stated** (commit `79444a6` gives a basis for its other constants and
#: none for these). On `PANEL-I1`'s fit span they are 0.035 of VIX's standard
#: deviation and 1.4 of `rho_proxy`'s — a step and a near-constant in one
#: model (CL-137). Kept ONLY so a CROSS-1 set can be rebuilt; nothing new is
#: fitted on them.
CROSS_1_SCALES = {"vix": 0.25, "term_ratio": 0.06, "rho_proxy": 0.30,
                  "participation": 0.25}

#: The logistic is 0.95 at z = ln 19 (and 0.05 at -ln 19). Dividing by it makes
#: a scale read as "the 5%-95% band spans the threshold +/- WIDTH dispersions".
SOFT_BAND_Z = math.log(19.0)

#: How many robust standard deviations either side of a threshold the 5%-95%
#: band spans, ONE value shared by all four inputs. R1 — BASIS: chosen a
#: priori — one dispersion is the conventional "clearly past it" distance, and
#: sharing it is what makes the four terms comparable: CL-137's defect was
#: that the effective width ran from 0.035 to 1.4 standard deviations with no
#: stated reason. **This is a choice of SHARPNESS, not of weight**, and not an
#: estimate: the smooth-transition literature estimates sharpness per
#: transition against a dependent variable (van Dijk, Terasvirta & Franses
#: 2002, s.5.2), and this unsupervised model has none to estimate against.
#: The F40 measurement (`research/R-F40-cross-asset-scales.md`) is the record
#: of what was tried and why this was not tuned to it.
SOFT_BAND_WIDTH = 1.0

#: Qn's consistency constant for the Gaussian (Rousseeuw & Croux 1993, JASA
#: 88:1273). Primary source cited.
QN_GAUSSIAN = 2.2219


def qn_scale(values: Sequence[float]) -> float:
    """Rousseeuw & Croux's Qn: 2.2219 x the k-th smallest |x_i - x_j|, i < j,
    k = C(h, 2), h = n // 2 + 1. Exact, deterministic, O(n log n) per probe.

    **Qn, not the standard deviation and not the MAD.** Measured on
    `PANEL-I1`'s fit span (F40): 2% of rows planted as spikes move the SD by
    +43% to +220% and Qn by +4% to +6%, so an SD-scaled model would soften
    VIX threefold the first time a crash entered its fit. Qn keeps the MAD's
    50% breakdown point at 82% Gaussian efficiency against the MAD's 37%, and
    needs no location estimate — VIX and the variance ratio are skewed, which
    the MAD's symmetric construction assumes away (Rousseeuw & Croux 1993).

    The k-th order statistic of the n(n-1)/2 differences is found without
    materialising them: bisection on the value, counting pairs at or below a
    probe with two pointers over the sorted sample, then the largest
    difference not above the bracket. No randomness; the result is one of
    the sample's own differences, exactly.
    """
    xs = sorted(float(v) for v in values)
    n = len(xs)
    if n < 2:
        raise RegimeEstimatorError("Qn needs at least two values")
    h = n // 2 + 1
    k = h * (h - 1) // 2

    def count_le(t: float) -> int:
        c, j = 0, 0
        for i in range(n):
            if j < i + 1:
                j = i + 1
            while j < n and xs[j] - xs[i] <= t:
                j += 1
            c += j - i - 1
        return c

    if count_le(0.0) >= k:
        return 0.0            # the k-th difference is a tie; the caller refuses
    lo, hi = 0.0, xs[-1] - xs[0]
    for _ in range(2000):
        if hi - lo <= 0.0:
            break
        mid = lo + (hi - lo) / 2.0
        if mid <= lo or mid >= hi:
            break
        if count_le(mid) >= k:
            hi = mid
        else:
            lo = mid
    # `hi` now brackets the k-th difference from above; return the sample's
    # own largest difference not exceeding it.
    best, j = 0.0, 0
    for i in range(n):
        if j < i:
            j = i
        while j + 1 < n and xs[j + 1] - xs[i] <= hi:
            j += 1
        if j > i:
            best = max(best, xs[j] - xs[i])
    return QN_GAUSSIAN * best


def fitted_scales(rows: Mapping[str, Mapping], *, model_version: str) -> dict:
    """The four logistic scales a set of `model_version` records.

    CROSS-2: SOFT_BAND_WIDTH x Qn of the column over the FIT rows / ln 19. A
    column with no dispersion over its fit span is REFUSED, not given a
    default: a transition "almost constant in the whole sample" is the case
    the smooth-transition literature names as one where estimation fails
    (van Dijk, Terasvirta & Franses 2002, s.5.2), and a zero scale is a step.
    """
    if model_version == CROSS_1:
        return {scale_key(c): v for c, v in CROSS_1_SCALES.items()}
    if model_version != MODEL_VERSION:
        raise RegimeEstimatorError(
            f"unknown model version {model_version!r}; known: {MODEL_VERSIONS}")
    out = {}
    for c in REQUIRED:
        q = qn_scale([r[c] for r in rows.values()])
        if not q > 0.0:
            raise RegimeEstimatorError(
                f"{c} has no dispersion over the fit span (Qn = 0); a logistic "
                "scaled by it would be a step. Refused rather than defaulted.")
        out[scale_key(c)] = SOFT_BAND_WIDTH * q / SOFT_BAND_Z
    return out


def fit(panel: Mapping, *, fit_input_span_end: str, recorded_at: str,
        effective_from: str, decided_by: str = "",
        decision_basis: str = "",
        model_version: str = MODEL_VERSION) -> ParameterSet:
    """Fit thresholds AND logistic scales on rows at or before `fit_input_span_end`.

    **The span is enforced by SELECTION, not by trust.** The caller may hand
    the whole panel; only rows up to the declared span end are read, and the
    count of what was used is recorded on the set. The scales are measured on
    the SAME selected rows, so a panel that grows cannot move them — the
    pinned-fit guarantee F33 gave the thresholds now covers the scales too.

    `model_version=CROSS_1` rebuilds the retired model, its absolute scales
    recorded on the set, so a CROSS-1 call stays recomputable.
    """
    rows = {d: r for d, r in panel.items()
            if d <= fit_input_span_end and all(c in r for c in REQUIRED)}
    if len(rows) < MIN_ROWS:
        raise RegimeEstimatorError(
            f"{len(rows)} complete panel rows to {fit_input_span_end} against "
            f"R-EST-5's floor of {MIN_ROWS}. A threshold fitted on less is an "
            "order statistic of noise.")

    vix = sorted(r["vix"] for r in rows.values())
    rho = sorted(r["rho_proxy"] for r in rows.values())
    part = sorted(r["participation"] for r in rows.values())
    scales = fitted_scales(rows, model_version=model_version)
    return ParameterSet(
        family=FAMILY, instance_id=f"{FAMILY}@{fit_input_span_end}",
        model_version=model_version, recorded_at=recorded_at,
        fit_input_span_end=fit_input_span_end, effective_from=effective_from,
        effective_from_decided_by=decided_by,
        effective_from_decision_basis=decision_basis,
        window_depth_bars=len(rows), rng_seed=0,
        parameters={
            "vix_high": _quantile(vix, 0.80),
            "rho_high": _quantile(rho, 0.80),
            "participation_weak": _quantile(part, 0.70),
            # **NOT a fitted quantile, and that is deliberate.** 1.0 is where
            # the term structure INVERTS — a structural boundary, not a
            # distributional one. Fitting it would move the definition of
            # backwardation to wherever this sample happened to sit.
            "term_inversion": 1.0,
            "fit_rows": len(rows),
            **scales,
        },
        stated_gaps=(
            "Credit spreads absent: BAMLH0A0HYM2 is licence-restricted on "
            "FRED's keyless endpoint, so no credit input reaches this model.",
            f"Two of R-VOC-4's five cross-asset states are NOT EMITTABLE: "
            f"{'; '.join(f'{k} ({v})' for k, v in NOT_EMITTABLE.items())}.",
            "Thresholds are empirical quantiles, not a fitted mixture; the "
            "state count is taken from R-VOC-4's vocabulary rather than "
            "selected by an information criterion.",
        ) + (() if model_version == CROSS_1 else (
            f"Logistic scales are {SOFT_BAND_WIDTH:g} Qn robust standard "
            "deviation(s) of each input over the fit span, ONE width chosen a "
            "priori for all four: sharpness is not estimated per input, "
            "because no labelled target exists to estimate it against.",
        )))


class CrossAssetEstimator:
    """Emits the cross-asset states R-VOC-4 reserved for a model like this.

    Same `estimate(window, computed_at)` seam as the single-asset estimator,
    so `RegimeAssess` takes either without change. The WINDOW here is panel
    rows rather than bars — each already a cross-sectional summary of one day.
    """

    def __init__(self, store: ParameterStore):
        self._store = store
        self._resolved: Optional[ParameterSet] = None

    @property
    def model_version(self) -> str:
        if self._resolved is None:
            return MODEL_VERSION
        # The RESOLVED set's version, not the module's: a CROSS-1 set rebuilt
        # for a reproduction must never be labelled with the newer model.
        return (f"{self._resolved.model_version}@{self._resolved.instance_id}"
                f"/known={self._resolved.recorded_at}"
                f"/span={self._resolved.fit_input_span_end}")

    def estimate(self, window: Sequence[Mapping], *,
                 computed_at: str) -> tuple:
        self._resolved = self._store.resolve(effective_at=computed_at,
                                             family=FAMILY)
        if not window:
            return ({s: 1.0 / 3 for s in EMITTED}, "DATA_GAP")
        latest = window[-1]
        missing = [c for c in REQUIRED if c not in latest]
        if missing:
            # **DATA_GAP, not INSUFFICIENT_HISTORY.** §21's set routes each
            # reason to a different response: a missing column is a feed to
            # repair, a short window is history to wait for.
            return ({s: 1.0 / 3 for s in EMITTED}, "DATA_GAP")
        if len(window) < MIN_ROWS:
            return ({s: 1.0 / 3 for s in EMITTED}, "INSUFFICIENT_HISTORY")
        return _distribute(latest, self._resolved.parameters)


def _distribute(row: Mapping, p: Mapping) -> tuple:
    """Three cross-asset states, soft, with an uncertainty reason.

    **DISLOCATION IS A CONJUNCTION AND THAT IS THE WHOLE MODEL.** A high VIX
    alone is fear, which RISK_OFF_TREND already names. Dislocation is fear
    the market cannot lay off: the term structure inverted AND names moving
    together. Either alone is common; both at once is not, and that is what
    makes the state worth a name.

    **The scales come from the SET, never from here** (F40 / CL-137). Each is
    in its own input's units and was fitted with the thresholds; a set that
    carries none is refused rather than given CROSS-1's constants, because a
    default here would silently re-introduce the model the set does not say
    it is.
    """
    missing = [c for c in REQUIRED if scale_key(c) not in p]
    if missing:
        raise RegimeEstimatorError(
            f"parameter set carries no logistic scale for {missing}; refit it "
            f"(CROSS-2) or rebuild it as {CROSS_1} — no default is applied")
    vix_hot = _soft(row["vix"], p["vix_high"], scale=p[scale_key("vix")])
    inverted = _soft(row["term_ratio"], p["term_inversion"],
                     scale=p[scale_key("term_ratio")])
    together = _soft(row["rho_proxy"], p["rho_high"],
                     scale=p[scale_key("rho_proxy")])
    weak = _soft(row["participation"], p["participation_weak"],
                 scale=p[scale_key("participation")])

    dislocation = inverted * together
    risk_off = max(0.0, (vix_hot + weak) / 2.0 - dislocation)
    risk_on = max(0.0, 1.0 - vix_hot - weak / 2.0)

    dist = {
        "HIGH_VOLATILITY_DISLOCATION": dislocation,
        "RISK_OFF_TREND": risk_off,
        "RISK_ON_TREND": risk_on,
    }
    dist = {k: max(v, FLOOR) for k, v in dist.items()}
    total = math.fsum(dist.values())
    dist = {k: v / total for k, v in dist.items()}

    top = max(dist.values())
    reason = None
    if top <= 1.0 / len(dist) + 1e-12:
        reason = "CONFLICTING_INDICATORS"
    return dist, reason


def _soft(value: float, threshold: float, *, scale: float) -> float:
    """Logistic in units of `scale` around `threshold`, in [0, 1].

    Soft rather than a step because `RegimeCall` derives confidence from the
    distribution's margin: a hard threshold would report maximal confidence
    on the bar that crosses it.
    """
    if scale <= 0:
        raise RegimeEstimatorError("scale must be positive")
    z = (value - threshold) / scale
    z = max(-60.0, min(60.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def dislocation_days(panel: Mapping, params: Mapping,
                     minimum: float = 0.5) -> list:
    """Dates whose DISLOCATION mass exceeds `minimum`. For inspection.

    Exists so the state can be checked against events a human recognises —
    a dislocation series that misses March 2020 is wrong however well it
    scores, and no aggregate statistic would say so.
    """
    out = []
    for d in sorted(panel):
        row = panel[d]
        if any(c not in row for c in REQUIRED):
            continue
        dist, _ = _distribute(row, params)
        if dist["HIGH_VOLATILITY_DISLOCATION"] >= minimum:
            out.append(d)
    return out
