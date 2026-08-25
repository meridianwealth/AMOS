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
MODEL_VERSION = "CROSS-1"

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


def fit(panel: Mapping, *, fit_input_span_end: str, recorded_at: str,
        effective_from: str, decided_by: str = "",
        decision_basis: str = "") -> ParameterSet:
    """Fit thresholds on panel rows at or before `fit_input_span_end`.

    **The span is enforced by SELECTION, not by trust.** The caller may hand
    the whole panel; only rows up to the declared span end are read, and the
    count of what was used is recorded on the set.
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
    return ParameterSet(
        family=FAMILY, instance_id=f"{FAMILY}@{fit_input_span_end}",
        model_version=MODEL_VERSION, recorded_at=recorded_at,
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
        },
        stated_gaps=(
            "Credit spreads absent: BAMLH0A0HYM2 is licence-restricted on "
            "FRED's keyless endpoint, so no credit input reaches this model.",
            f"Two of R-VOC-4's five cross-asset states are NOT EMITTABLE: "
            f"{'; '.join(f'{k} ({v})' for k, v in NOT_EMITTABLE.items())}.",
            "Thresholds are empirical quantiles, not a fitted mixture; the "
            "state count is taken from R-VOC-4's vocabulary rather than "
            "selected by an information criterion.",
        ))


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
        return (f"{MODEL_VERSION}@{self._resolved.instance_id}"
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
    """
    vix_hot = _soft(row["vix"], p["vix_high"], scale=0.25)
    inverted = _soft(row["term_ratio"], p["term_inversion"], scale=0.06)
    together = _soft(row["rho_proxy"], p["rho_high"], scale=0.30)
    weak = _soft(row["participation"], p["participation_weak"], scale=0.25)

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
