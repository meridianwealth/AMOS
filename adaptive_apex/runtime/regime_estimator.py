"""A FITTED regime estimator, and the wiring that makes FILTERED checkable.

**THE GAP, NAMED BEFORE THE BUILD (R3).** SVC-024 emits well-formed regime
calls from `PlaceholderEstimator`, which says of itself: *"Not fitted, not
calibrated, not an HMM... it exists so SVC-024 can emit a well-formed call
while the estimation model is unruled."* Every regime call the estate can make
today is a deterministic restatement of two fields the caller already had.

**What Apex does in its absence:** `regime_conditional` is null on every
backtest record ever written, because no run has a regime to condition on.
Seven scenario declines (C1×4, C4×3) rest on it.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT CLOSES THE HALF-ASSERTED `FILTERED` MARK.** `RegimeAssess.assess` states
the defect against itself: *"a model fitted on later data would produce a call
stamped FILTERED where the mark is false, and `model_version` carries no
knowledge time to check against."* Addendum 62 found all four mechanisms
existed in `parameter_store` and *"what is missing is the WIRING"*.

This estimator resolves a `ParameterSet` through `ParameterStore.resolve`
before it will estimate, so both of R-PS-1's conjuncts are enforced —
`fit_input_span_end <= effective_at` (no data lookahead) and `recorded_at <=
effective_at` (no selection lookahead). **A call it cannot resolve parameters
for is refused, not estimated with defaults.** The mark stops being a claim.

**IT FITS ON AN EXPANDING WINDOW AND REFUSES TO SEE PAST IT.** Thresholds are
empirical quantiles of the bars up to the fit's own span end. Fitting once on
the whole history and labelling backwards is the ordinary way this is done and
it makes every label know the future — the same shape as the survivorship
defect, in the time dimension.

*(Dated note, 2026-10-09, F60 / CL-171: the paragraph above is about `fit`,
whose window is the caller's. The CAUSAL LABELLER `filtered_labels` — the
path every live caller uses — no longer takes an expanding sample: its
threshold reads the last `THRESHOLD_DEPTH_BARS` bars, per R-EST-5, and the
unbounded labeller survives as FILTERED-1 for reproduction only.)*

**IT EMITS ONLY WHAT R-VOC-4 PERMITS IT TO.** Ruled by Hussain 2026-08-14: a
model reading one instrument's returns, realised volatility and drawdown may
place mass on `LOW_VOLATILITY_RANGE`, `VOLATILE_DRAWDOWN` and
`VOLATILE_ADVANCE` only. The cross-asset names *"become emittable when a model
that reads cross-asset inputs exists"*, and this is not one.

*(`PlaceholderEstimator` emits `RISK_ON_TREND`/`RISK_OFF_TREND`, which are
CROSS_ASSET_STATES. It passes `require_support_state` because they are in the
vocabulary, and it contradicts R-VOC-4's division. Recorded here as a finding
about the placeholder; not fixed in this act, because changing what an
existing estimator emits is a separate change with its own re-scoring.)*

**IT SEPARATES THE CALL FROM ITS SCORING TARGET.** §35 already reserves
`information_set` ∈ {FILTERED, SMOOTHED} and nothing has ever produced a
SMOOTHED one. `smoothed_labels` below does — by labelling with full hindsight
— and it exists ONLY as the target accuracy is measured against. **A smoothed
label must never reach a decision path**; that is what `information_set` is
for, and `score_agreement` refuses a target that is not marked SMOOTHED.

WHY ACCURACY NEEDS THIS SHAPE AT ALL
=====================================
A regime label has no ground truth. Scoring the estimator against the returns
it is meant to condition would be circular. So three separate things are
measured, none of which feeds the label:

  * **agreement** — how often the FILTERED call matches the SMOOTHED label.
  * **persistence** — a state that flips daily is not a regime, however
    accurate each flip is.
  * **confidence calibration** — when it says 0.8, is it right 80% of the
    time? An estimator can be accurate and badly calibrated, and a strategy
    sizing on `regime_confidence` is harmed by the second even if the first
    is fine.

DETERMINISM
===========
No clock: every time is threaded. No randomness — quantiles are exact order
statistics, so a refit on one input gives one answer.
"""

from __future__ import annotations

import bisect
import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

from adaptive_apex.contracts.regime import (
    MIXED_OR_UNCERTAIN, SINGLE_ASSET_STATES,
)
from adaptive_apex.runtime.parameter_store import ParameterSet, ParameterStore

#: The family name this estimator registers and resolves under.
FAMILY = "regime.single_asset.quantile"

MODEL_VERSION = "QUANTILE-1"

#: The trailing window realised volatility and return are measured over.
LOOKBACK = 20

#: Bars required before the estimator will place unequal mass on any state.
#:
#: R1 — BASIS: **primary source cited — R-EST-5**, enforced by
#: `ParameterSet.__post_init__` as a floor of 250 bars, Basel/FRTB-anchored,
#: *"before taking the longest indicator warm-up into account"*.
#:
#: ~~120, chosen a priori as roughly six months of daily data.~~ **Struck
#: 2026-08-24.** The first draft reasoned its own figure out of the 20-bar
#: lookback and landed at 120 — under half the ruled floor — and the
#: parameter store refused the fit. A number reasoned from first principles
#: where a ruling already exists is not a second opinion; it is the ruling
#: not being read. The warm-up clause is why the constant is `250 + LOOKBACK`
#: rather than 250: the floor is on bars the fit CONSUMED, and the first
#: `LOOKBACK` bars of any window produce no features at all.
MIN_BARS = 250 + LOOKBACK

#: The smallest probability any state may carry. See `_distribute`.
FLOOR = 1e-3


class RegimeEstimatorError(ValueError):
    """The estimator was asked for something it cannot honestly answer."""


#: **THE DEPTH OF THE CAUSAL LABELLER'S THRESHOLD SAMPLE, IN BARS** (F60 /
#: CL-171, 2026-10-09). `filtered_labels` takes its calm/volatile threshold
#: as a quantile of the volatilities observed strictly before each bar; this
#: is how many of them. Before this date the sample was every past bar —
#: unbounded — so a falling volatility level carried a high-volatility past
#: into today's boundary and the volatile share drifted to 0.083-0.200 against
#: a declared 0.300 on all ten regime-loop instruments.
#:
#: R1 — BASIS: **primary source cited, then derived from simulation, then
#: confirmed on data the selection never read.** R-EST-5 (Hussain,
#: 2026-08-14) rules that window depth is *"derived, not set"*: a floor of
#: 250 bars, and *"above the floor, depth selected by out-of-sample score
#: with evidence recorded ... fixed to the model version ... never a runtime
#: setting"*. 1,008 is the candidate (of 252, 504, 756, 1,008, 1,512 and
#: unbounded) with the smallest WORST-CASE accuracy regret against a known
#: oracle over six planted worlds (stationary, secular decline, break down,
#: break up, small break, secular rise; 200 seeds each) under a rule written
#: before the run, `scripts/mc_f60_regime_window.py`. Its cost is stated, not
#: hidden: on a STATIONARY world the unbounded window is more accurate (0.929
#: against 0.901, Clark & McCracken's "in the absence of a break, the
#: recursive scheme is always best"), and 1,512 sits within one standard
#: error of 1,008. On each instrument's LAST THIRD — never read by the
#: selection — the corrected coverage occasion fell from 9 of 10 instruments
#: to 1 and from 18 of 40 other cached series to 6, while the label's
#: forward-volatility separation ROSE (1.115 to 1.146; 1.171 to 1.200).
#: `research/R-F60-regime-estimation-window.md` carries all of it.
THRESHOLD_DEPTH_BARS = 1008

#: R-EST-5's floor, quoted: *"Floor = the greater of the longest indicator
#: warm-up and 250 bars"*. The warm-up (`LOOKBACK`) is spent before the first
#: feature exists, so the floor on the threshold SAMPLE is the 250.
MIN_THRESHOLD_DEPTH_BARS = 250

#: **WHICH LABELLER MADE A LABEL.** Two depths are two labellers, exactly as
#: CROSS-1 and CROSS-2 are two models: a record that stores labels, or
#: re-derives them later to score a forecast, must say which one, or a
#: forecast made under one is scored under the other. FILTERED-1 is the
#: unbounded labeller every record before 2026-10-09 was made with; it is
#: kept REPRODUCIBLE (`depth=None`), never deleted.
LABELLER_VERSION = "FILTERED-2"
LABELLER_DEPTHS = {"FILTERED-1": None, "FILTERED-2": THRESHOLD_DEPTH_BARS}


def labeller_depth(version: str) -> Optional[int]:
    """The threshold depth a labeller version used. **Refuses an unknown
    version** rather than defaulting to the current one: a record naming a
    labeller this module does not know is a record nothing here can
    reproduce, and scoring it with today's labeller would be the mix this
    map exists to prevent."""
    try:
        return LABELLER_DEPTHS[version]
    except KeyError:
        raise RegimeEstimatorError(
            f"labeller version {version!r} is not one this module can "
            f"reproduce; known: {sorted(LABELLER_DEPTHS)}") from None


def _check_depth(depth) -> Optional[int]:
    if depth is None:
        return None
    if isinstance(depth, bool) or not isinstance(depth, int):
        raise RegimeEstimatorError(
            f"depth {depth!r} is not a whole number of bars; R-EST-5 "
            "expresses window depth in bars")
    if depth < MIN_THRESHOLD_DEPTH_BARS:
        raise RegimeEstimatorError(
            f"depth {depth} is below R-EST-5's floor of "
            f"{MIN_THRESHOLD_DEPTH_BARS} bars. A quantile over fewer is "
            "an order statistic of noise, and the floor is a ruling, not a "
            "default to be tuned past")
    return depth




@dataclass(frozen=True)
class Features:
    """What one bar looks like to this model. Three numbers, all trailing."""

    #: Annualised realised volatility of the trailing `LOOKBACK` log returns.
    volatility: float
    #: Cumulative trailing log return over the same window.
    trailing_return: float
    #: Fractional drawdown from the trailing peak. Zero at a new high.
    drawdown: float


def _closes(window: Sequence[Mapping]) -> list:
    """(ts, close) pairs, oldest first. **Refuses a window it cannot read.**"""
    out = []
    for i, ev in enumerate(window):
        px = ev.get("close", ev.get("price", ev.get("adjusted_close")))
        if px is None:
            continue
        try:
            px = float(px)
        except (TypeError, ValueError):
            continue
        if px <= 0:
            continue
        out.append((str(ev.get("ts", "")), px))
    return out


def features_at(closes: Sequence, index: int) -> Optional[Features]:
    """Trailing features at `index`, or None where history is short.

    **Reads only bars at or before `index`.** The one-line rule that keeps
    this point-in-time, stated where it is enforced rather than in a comment
    at the top of the file.
    """
    if index < LOOKBACK:
        return None
    rets = []
    for i in range(index - LOOKBACK + 1, index + 1):
        prev, cur = closes[i - 1][1], closes[i][1]
        if prev <= 0:
            return None
        rets.append(math.log(cur / prev))
    n = len(rets)
    mean = sum(rets) / n
    var = sum((r - mean) ** 2 for r in rets) / (n - 1) if n > 1 else 0.0
    vol = math.sqrt(var) * math.sqrt(252.0)
    window_px = [p for _, p in closes[index - LOOKBACK:index + 1]]
    peak = max(window_px)
    dd = (peak - closes[index][1]) / peak if peak > 0 else 0.0
    return Features(volatility=vol, trailing_return=sum(rets), drawdown=dd)


def _quantile(sorted_values: Sequence[float], q: float) -> float:
    """Exact order statistic with linear interpolation. No randomness."""
    if not sorted_values:
        raise RegimeEstimatorError("no values to take a quantile of")
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = q * (len(sorted_values) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = pos - lo
    return sorted_values[lo] * (1 - frac) + sorted_values[hi] * frac


def fit(window: Sequence[Mapping], *, fit_input_span_end: str,
        recorded_at: str, effective_from: str,
        vol_quantile: float = 0.70,
        decided_by: str = "", decision_basis: str = "") -> ParameterSet:
    """Fit thresholds on `window` and return a dated, identified ParameterSet.

    **`fit_input_span_end` is the guarantee, and it is CHECKED, not trusted.**
    A bar in the window postdating it is refused: the field exists to let a
    later resolution prove no data lookahead, and a fit whose own span claim
    is false would make every downstream check pass on a lie.

    R1 — BASIS for `vol_quantile=0.70`: chosen a priori. The volatile states
    are meant to name the tail, not the median bar, and R-VOC-4 records that
    the fitted rising state is *"the SECOND-most volatile of three"* — so the
    boundary sits above the middle of the distribution rather than at it. It
    is a parameter of the set, recorded in it, and refittable.
    """
    closes = _closes(window)
    for ts, _ in closes:
        if ts and ts > fit_input_span_end:
            raise RegimeEstimatorError(
                f"a fit bar is timestamped {ts}, after the declared "
                f"fit_input_span_end {fit_input_span_end}. The span end is "
                "what a later resolution checks to prove there was no data "
                "lookahead; declaring one the fit violates would make that "
                "check pass on a false claim.")
    feats = [f for f in (features_at(closes, i) for i in range(len(closes)))
             if f is not None]
    if len(feats) < MIN_BARS:
        raise RegimeEstimatorError(
            f"{len(feats)} usable bars against a floor of {MIN_BARS}. A "
            "threshold fitted on less would be an order statistic of noise.")

    vols = sorted(f.volatility for f in feats)
    return ParameterSet(
        family=FAMILY, instance_id=f"{FAMILY}@{fit_input_span_end}",
        model_version=MODEL_VERSION,
        recorded_at=recorded_at, fit_input_span_end=fit_input_span_end,
        effective_from=effective_from,
        effective_from_decided_by=decided_by,
        effective_from_decision_basis=decision_basis,
        window_depth_bars=len(feats),
        # **ZERO IS A CLAIM, NOT AN OMISSION**, per `ParameterSet`'s own
        # refusal: this fit draws no random numbers — quantiles are exact
        # order statistics — and recording that as seed 0 says so, where
        # leaving the field out would only say nobody mentioned it.
        rng_seed=0,
        parameters={
            "vol_threshold": _quantile(vols, vol_quantile),
            "vol_quantile": vol_quantile,
            "lookback": LOOKBACK,
            "fit_bars": len(feats),
        },
        stated_gaps=(
            "Thresholds are empirical quantiles, not a fitted mixture. The "
            "state count is ASSUMED at three (R-VOC-4's single-asset set) "
            "rather than selected by any information criterion.",
            "Direction separates VOLATILE_DRAWDOWN from VOLATILE_ADVANCE and "
            "the volatility term is SHARED, per R-VOC-4's finding that "
            "volatility is not monotone in return.",
        ))


class FittedQuantileEstimator:
    """Single-asset regime estimator. **Refuses without resolved parameters.**

    Drop-in for `PlaceholderEstimator`: same `estimate(window, computed_at)`
    seam, same return shape. What differs is that its parameters are dated and
    resolved, so the `FILTERED` mark SVC-024 stamps becomes checkable.
    """

    def __init__(self, store: ParameterStore):
        self._store = store
        self._resolved: Optional[ParameterSet] = None

    @property
    def model_version(self) -> str:
        """**Carries the knowledge time**, which is the whole point.

        `RegimeAssess` copies this onto the call. A bare `"QUANTILE-1"` would
        identify a model and leave the call unable to say which FIT produced
        it — exactly the gap `assess` records against `model_version`.
        """
        if self._resolved is None:
            return MODEL_VERSION
        return (f"{MODEL_VERSION}@{self._resolved.instance_id}"
                f"/known={self._resolved.recorded_at}"
                f"/span={self._resolved.fit_input_span_end}")

    def estimate(self, window: Sequence[Mapping], *,
                 computed_at: str) -> tuple:
        """A distribution over the three single-asset states, and a reason.

        The parameter set is resolved at `computed_at`, so a fit that
        postdates the call raises rather than returning a confident number.
        """
        self._resolved = self._store.resolve(effective_at=computed_at,
                                             family=FAMILY)
        closes = _closes(window)
        if not closes:
            return ({s: 1.0 / 3 for s in sorted(SINGLE_ASSET_STATES)},
                    "DATA_GAP")
        feats = features_at(closes, len(closes) - 1)
        if feats is None or len(closes) < MIN_BARS:
            return ({s: 1.0 / 3 for s in sorted(SINGLE_ASSET_STATES)},
                    "INSUFFICIENT_HISTORY")
        return _distribute(feats, self._resolved.parameters["vol_threshold"])


def _distribute(f: Features, vol_threshold: float) -> tuple:
    """Soft assignment over the three states, plus an uncertainty reason.

    **SOFT, not a hard label, and that is not decoration.** `RegimeCall`
    derives `regime_confidence` from the distribution's margin, so a
    one-hot assignment would report every call as maximally confident —
    including the ones sitting on a threshold.
    """
    calm, volatile = "LOW_VOLATILITY_RANGE", None
    # Volatility decides CALM vs VOLATILE; DIRECTION decides which volatile
    # state. R-VOC-4: the volatility term is shared between the two.
    vol_excess = (f.volatility - vol_threshold) / max(vol_threshold, 1e-9)
    p_volatile = 1.0 / (1.0 + math.exp(-4.0 * vol_excess))

    # Drawdown against advance. Drawdown is a fraction >= 0; trailing return
    # is signed. A bar in drawdown AND falling is unambiguous; the mixed case
    # is where the reason gets recorded.
    falling = f.trailing_return < 0.0
    volatile = "VOLATILE_DRAWDOWN" if falling else "VOLATILE_ADVANCE"
    other = "VOLATILE_ADVANCE" if falling else "VOLATILE_DRAWDOWN"

    # Direction confidence from the magnitude of the trailing move, so a
    # near-flat window does not get a confident direction.
    tilt = 1.0 / (1.0 + math.exp(-40.0 * abs(f.trailing_return)))
    dist = {
        calm: 1.0 - p_volatile,
        volatile: p_volatile * tilt,
        other: p_volatile * (1.0 - tilt),
    }
    # **NO STATE GETS PROBABILITY ZERO.** The direction tilt saturates on a
    # large trailing move, which drove `other` to exactly 0.0 — the estimator
    # asserting a state is IMPOSSIBLE on twenty bars of one instrument. That
    # is a stronger claim than anything here can support, and it propagates:
    # `RegimeCall.margin` and `conviction` are derived from the distribution,
    # so a hard zero reports maximal certainty at the exact moment the model
    # is extrapolating hardest.
    #
    # R1 — BASIS: chosen a priori. FLOOR is a floor, not a fitted prior; it
    # is small enough not to move a call's declared state and large enough
    # that no derived confidence reads as certainty.
    dist = {k: max(v, FLOOR) for k, v in dist.items()}
    total = math.fsum(dist.values())
    dist = {k: v / total for k, v in dist.items()}

    top = max(dist.values())
    reason = None
    if top <= 1.0 / len(dist) + 1e-12:
        reason = "CONFLICTING_INDICATORS"
    return dist, reason


# ─────────────────────────── scoring, and only scoring ───────────────────────

def smoothed_labels(window: Sequence[Mapping], *,
                    vol_quantile: float = 0.70) -> dict:
    """Hindsight labels. **THE SCORING TARGET, NEVER AN INPUT.**

    Uses the whole series — including bars after each labelled one — which is
    exactly what makes it useful as a target and disqualifying as a signal.
    §35 reserves `information_set="SMOOTHED"` for this, and
    `score_agreement` refuses a target not marked as such.

    Returns {ts: (state, "SMOOTHED")}.
    """
    closes = _closes(window)
    feats = {i: features_at(closes, i) for i in range(len(closes))}
    usable = [(i, f) for i, f in feats.items() if f is not None]
    if not usable:
        return {}
    vols = sorted(f.volatility for _, f in usable)
    threshold = _quantile(vols, vol_quantile)
    out = {}
    for i, f in usable:
        if f.volatility <= threshold:
            state = "LOW_VOLATILITY_RANGE"
        else:
            state = ("VOLATILE_DRAWDOWN" if f.trailing_return < 0
                     else "VOLATILE_ADVANCE")
        out[closes[i][0]] = (state, "SMOOTHED")
    return out


def filtered_labels(window: Sequence[Mapping], *,
                    vol_quantile: float = 0.70,
                    min_history: int = 252,
                    depth: Optional[int] = THRESHOLD_DEPTH_BARS) -> dict:
    """Causal labels. **THE SIGNAL, and the only kind a backtest may condition
    on.**

    THE GAP THIS CLOSES, added 2026-08-25. `smoothed_labels` above existed and
    is explicitly disqualified as a signal; there was no public causal
    counterpart, so a backtest that wanted regime-conditional performance had
    only the hindsight labeller to reach for. `measurement_runner` guards
    against exactly that — it refuses to compute `regime_conditional` unless
    the caller states whether the labels were declared in real time, because
    *"hindsight labels show conditionality and say nothing about
    detectability, and the two support opposite conclusions."* The guard was
    right and there was nothing to hand it. This is the missing input, not a
    relaxation of the guard.

    **WHAT MAKES IT CAUSAL.** `features_at` already reads only bars at or
    before its index. The remaining leak was the THRESHOLD: `smoothed_labels`
    takes the volatility quantile over the whole series, so a bar's label
    depends on volatility that had not happened yet. Here the threshold is
    recomputed from the volatilities observed strictly BEFORE each bar, so
    every label could have been declared on the day it applies.

    The first `min_history` usable bars are returned UNLABELLED rather than
    labelled against a thin sample. A quantile over twenty observations is not
    the same estimator as one over two thousand, and letting the early bars
    through would put the least reliable labels on the oldest data, where a
    backtest has the most of them.

    Returns {ts: (state, "FILTERED")} — the `information_set` §35 reserves for
    calls made in real time, which is what lets `score_agreement` tell the two
    apart.

    **THE SAMPLE IS BOUNDED, AND THAT IS A RULING APPLIED, NOT A TUNING**
    (F60 / CL-171, 2026-10-09). The threshold is the quantile of the last
    `depth` volatilities strictly before the bar — `THRESHOLD_DEPTH_BARS`,
    whose R1 note carries the selection and its evidence. Until this date the
    sample was every past bar, which R-EST-5 does not permit (*"depth
    selected by out-of-sample score with evidence recorded"*): `fit` had the
    ruling's floor and this, the path every live caller uses, had nothing.
    WHICH bars are labelled is unchanged — that is `min_history`'s alone —
    so no caller's alignment moves; only states can.

    `depth=None` is the retired unbounded labeller, FILTERED-1, kept so a
    record made under it can be reproduced. A depth below R-EST-5's floor is
    REFUSED. Callers take the default; a caller that passes a depth is a
    research or reproduction path and must say which labeller it made
    (`labeller_depth`).
    """
    depth = _check_depth(depth)
    closes = _closes(window)
    usable = [(i, f) for i, f in
              ((i, features_at(closes, i)) for i in range(len(closes)))
              if f is not None]
    if len(usable) <= min_history:
        return {}
    seen, out = [], {}
    for n, (i, f) in enumerate(usable):
        if n >= min_history:
            # Threshold from the PAST only. `seen` holds the last `depth`
            # volatilities observed strictly before this bar (every one,
            # under FILTERED-1), kept sorted so the quantile is the same
            # order statistic `smoothed_labels` takes — the two differ in
            # their SAMPLE, deliberately, and in nothing else.
            threshold = _quantile(seen, vol_quantile)
            if f.volatility <= threshold:
                state = "LOW_VOLATILITY_RANGE"
            else:
                state = ("VOLATILE_DRAWDOWN" if f.trailing_return < 0
                         else "VOLATILE_ADVANCE")
            out[closes[i][0]] = (state, "FILTERED")
        bisect.insort(seen, f.volatility)
        if depth is not None and n >= depth:
            # The bar leaving the window is the one `depth` places back.
            # Any element equal to its value is the same value, so removing
            # the leftmost match is exact.
            seen.pop(bisect.bisect_left(seen, usable[n - depth][1].volatility))
    return out


def score_agreement(calls: Mapping, targets: Mapping) -> dict:
    """Accuracy, persistence and confidence calibration.

    `calls`   — {ts: (declared_regime, confidence)} from FILTERED calls.
    `targets` — {ts: (state, "SMOOTHED")} from `smoothed_labels`.

    **Refuses a target that is not marked SMOOTHED.** Scoring a filtered call
    against another filtered call measures agreement between two guesses and
    would read as accuracy.
    """
    for ts, value in targets.items():
        if not (isinstance(value, tuple) and len(value) == 2
                and value[1] == "SMOOTHED"):
            raise RegimeEstimatorError(
                f"target at {ts} is not marked SMOOTHED. The target must be "
                "the hindsight label; scoring against another filtered call "
                "measures two guesses agreeing.")

    shared = sorted(set(calls) & set(targets))
    if not shared:
        return {"n": 0, "agreement": None, "persistence": None,
                "calibration": None,
                "note": "no overlap between calls and targets"}

    hits = [1 if calls[t][0] == targets[t][0] else 0 for t in shared]
    agreement = sum(hits) / len(hits)

    declared = [calls[t][0] for t in shared]
    flips = sum(1 for a, b in zip(declared, declared[1:]) if a != b)
    persistence = 1.0 - (flips / max(len(declared) - 1, 1))

    # Calibration: bucket by stated confidence, compare to realised hit rate.
    buckets = {}
    for t, hit in zip(shared, hits):
        conf = calls[t][1]
        if conf is None:
            continue
        b = round(min(max(float(conf), 0.0), 1.0), 1)
        buckets.setdefault(b, []).append(hit)
    calibration = {b: (sum(v) / len(v), len(v))
                   for b, v in sorted(buckets.items())}
    gap = None
    if calibration:
        gap = max(abs(b - rate) for b, (rate, _) in calibration.items())

    return {
        "n": len(shared),
        "agreement": agreement,
        "persistence": persistence,
        "calibration": calibration,
        "worst_calibration_gap": gap,
        "declared_distribution": _tally(declared),
        "target_distribution": _tally(targets[t][0] for t in shared),
        # **The control that stops agreement being read as skill.** A
        # single-state estimator scores whatever that state's base rate is.
        "majority_class_baseline": max(
            _tally(targets[t][0] for t in shared).values()) / len(shared),
    }


def _tally(values) -> dict:
    out = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))
