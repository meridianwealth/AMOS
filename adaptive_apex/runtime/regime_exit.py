"""The DECAY MONITOR: how fragile is the regime we are in?

RE-MEASURED 2026-10-07 — AND WHERE IT IS CALLED (F11, fault CL-04)
===================================================================
*Nothing below this block was deleted.*

**The discrimination claim HOLDS; the figures it was stated with do not
reproduce, because the script that made them was never committed.** Addendum
88's AUC 0.846 / 0.753 was fitted on a labelling of the cross-asset panel in
which HIGH_VOLATILITY_DISLOCATION had 55 observations; the estimator's own
emitted calls (`artifacts/cross_asset_regime_calls.jsonl`) carry 554. Re-run
from this file's code by `scripts/mc_f11_regime_modules.py` (seed 7, byte-
identical on re-run), fitted on the first 40% by calendar, scored on the
last 40%:

    world                          state                   AUC     n test
    cross-asset calls              HIGH_VOL_DISLOCATION    0.814     209
                                   RISK_ON_TREND           0.699     349
                                   RISK_OFF_TREND          base rate (n < 200)
    9 ETFs, filtered labels        LOW_VOLATILITY_RANGE    0.761  19,139
                                   VOLATILE_DRAWDOWN       0.685   2,961
                                   VOLATILE_ADVANCE        0.576   2,569
    11 US stocks, untouched        LOW_VOLATILITY_RANGE    0.782  33,590
                                   VOLATILE_DRAWDOWN       0.663   3,293
                                   VOLATILE_ADVANCE        0.568   2,639

With the covariates shuffled among observations the same code reads 0.51 /
0.42 — the RED plant — and on a world whose exit hazard IS a logistic in one
covariate it reads 0.83-0.91, the GREEN twin. The single-asset covariates are
price-derived proxies named in the gate; it is shown to discriminate ON
THOSE INPUTS.

**Where it is called now.** `scripts/cross_asset_loop.py` fits it on the
first 40% of its own held-out calls and RECORDS, on every later call, the
fragility and the five-bar forecasts beside the climatology — a recorded
value that selects nothing, scored forward by the same loop's `--score`.
Its designed DECISION consumer is still absent and is not engineering's to
supply: a sizing response keyed on fragility is the 2026-08-19 sizing
ruling's unruled half (`ExitAssessment.is_fragile` refuses for that reason).
And note the composition finding in `regime_forecast`: P(ends WITHIN H) is
not P(differs AT H) — `aligned` below fits this same monitor on the second.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Detection answers *"what regime is
this?"* and stops. Nothing in the estate answers *"is it about to end?"* —
`liquidity_regime`'s `persistence` counter is a debounce, `regime_events`
reports a change AFTER it happens, and `score_agreement`'s persistence figure
is one backward-looking diagnostic that nothing consumes.

**What Apex does in its absence:** it treats day 1 of a dislocation and day 25
of a calm stretch as the same claim, because a declared state carries no
fragility. A sizing rule keyed on the state alone would size those identically.

WHY THIS IS ITS OWN MODULE
===========================
Three questions, three components, each usable alone:

  * **Detection** — `regime_assess` + an estimator. Which state is it?
  * **DECAY (here)** — given the state and its covariates, how likely is it to
    END within the horizon? Answers fragility, names no successor.
  * **Prediction** — `regime_forecast`. Composes the two and adds a
    transition matrix to say WHICH state comes next.

A caller wanting only fragility does not need a forecaster; a caller wanting a
forecast can supply no monitor and get persistence. The seams are separate
because the questions are.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT IS STATE-CONDITIONAL, AND THAT IS THE WHOLE FINDING.** Measured out of
sample, the same covariate points OPPOSITE ways depending on the state:
leaving RISK_ON_TREND is predicted by RISKING VIX (+1.30σ); leaving
RISK_OFF_TREND by FALLING VIX (−0.48σ), because risk-off ends by calming down.
A single pooled hazard averages those to nothing. One model per state.

**IT REFUSES A STATE IT CANNOT FIT.** HIGH_VOLATILITY_DISLOCATION ends within
five days 98.2% of the time across 55 observations — one persisting case.
There is no variation to fit, and a model trained on it would report a
coefficient with the authority of a fit and the content of a single day. The
state gets its measured BASE RATE and a stated reason, not a model.

**AGE IS A COVARIATE AND ITS SIGN IS THE OPPOSITE OF THE OBVIOUS ONE.** The
naive hazard assumption is that regimes get more fragile as they age. Measured:
they get MORE STABLE. Regimes that end soon are young (11 days in risk-off
against 34 for those that persist), in both fittable states. Recorded here
because the first reading of this file will assume otherwise.

DETERMINISM
===========
No clock, no randomness. The fit is gradient descent with a fixed iteration
count from a fixed zero start, so one input gives one answer.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Mapping, Optional, Sequence

from adaptive_apex.runtime.parameter_store import ParameterSet, ParameterStore

FAMILY = "regime.exit.logistic"
MODEL_VERSION = "EXIT-1"

#: **PRE-REGISTERED.** The horizon the monitor answers for, fixed before any
#: coefficient was fitted. R1 — BASIS: chosen a priori. Five trading days is
#: one week; it is short enough that an answer is actionable and long enough
#: that a one-day flicker does not dominate the label.
HORIZON_BARS = 5

#: **PRE-REGISTERED**, in this order, before fitting. Age and margin are
#: state-agnostic; the rest are the panel's own columns and their five-bar
#: changes, because a level and a move are different evidence.
COVARIATES = ("age", "margin", "vix", "term_ratio", "participation",
              "rho_proxy", "d_vix", "d_term_ratio")

#: Observations a state needs before it gets a fitted model rather than a base
#: rate. R1 — BASIS: chosen a priori, and stated because it decides whether a
#: model exists. Eight covariates against fewer than 200 observations is a fit
#: with more freedom than evidence.
MIN_OBSERVATIONS = 200

#: Minority-class share a state needs before a fit is attempted. At 98.2%
#: one way there is nothing to separate. R1 — BASIS: chosen a priori.
MIN_MINORITY_SHARE = 0.05

#: Deterministic optimiser settings. Fixed count, fixed start, no tolerance
#: test — a convergence criterion would make the answer depend on floating
#: point ordering.
_ITERATIONS = 400
_LEARNING_RATE = 0.35


class ExitMonitorError(ValueError):
    """The monitor was asked for something it cannot honestly answer."""


@dataclass(frozen=True)
class ExitAssessment:
    """How fragile the current regime is. **Names no successor.**"""

    state: str
    #: P(this regime ends within HORIZON_BARS). None where neither a model
    #: nor a base rate exists for the state.
    probability: Optional[float]
    #: MODEL or BASE_RATE. A caller sizing on this must be able to tell a
    #: fitted answer from a frequency, and one field is cheaper than a
    #: convention nobody reads.
    basis: str
    horizon_bars: int
    #: Present only where `basis == "BASE_RATE"`, naming why no model exists.
    reason: str = ""
    #: The covariate contributions, for a reader asking WHY it is fragile.
    #: Empty for a base rate, which has no covariates by definition.
    contributions: Mapping[str, float] = None

    @property
    def is_fragile(self) -> bool:
        """**Deliberately NOT a threshold on `probability`.** Where the line
        sits is a sizing decision, and this object refuses to make it: a
        caller that wants a boolean states its own threshold."""
        raise ExitMonitorError(
            "there is no ruled fragility threshold. `probability` is the "
            "answer; where to cut is a capital decision (the 2026-08-19 "
            "sizing ruling's unruled half), and baking one in here would "
            "make a governance choice inside a measurement.")


def features_from(row: Mapping, *, age: int, margin: float,
                  prior: Optional[Mapping]) -> dict:
    """One observation's covariates. **`prior` is the bar HORIZON ago.**

    Returns deltas of 0.0 where no prior exists rather than dropping the row:
    the start of a series is not evidence of a flat market, and a monitor that
    silently skipped its own first bars would be least available exactly when
    a regime has just begun — which is when it is most fragile.
    """
    return {
        "age": float(age),
        "margin": float(margin),
        "vix": float(row.get("vix", 0.0)),
        "term_ratio": float(row.get("term_ratio", 0.0)),
        "participation": float(row.get("participation", 0.0)),
        "rho_proxy": float(row.get("rho_proxy", 0.0)),
        "d_vix": float(row.get("vix", 0.0)) - float(prior.get("vix", 0.0))
                 if prior else 0.0,
        "d_term_ratio": (float(row.get("term_ratio", 0.0))
                         - float(prior.get("term_ratio", 0.0))) if prior else 0.0,
    }


def observations(series: Sequence[tuple], covariates: Mapping[str, Mapping],
                 *, margins: Optional[Mapping[str, float]] = None,
                 unit: str = "", horizon_bars: int = HORIZON_BARS) -> list:
    """`[(ts, state), ...]`, oldest first -> one observation per bar.

    **THE ONE BUILDER** (added 2026-10-07, F11). The monitor's labels were
    built by uncommitted scripts twice, and the two disagree; this is the
    builder the gate, the loop and any future fit share.

    Each row carries TWO labels, because the record had conflated them:

    * `ends` — the regime changes at least once within the horizon. What
      `fit` reads and what this monitor answers: FRAGILITY.
    * `target` — the state AT t + horizon. What a forecast is scored on.

    They differ whenever a regime leaves and returns inside the horizon;
    `aligned` swaps the second into `ends` for a monitor that must answer
    the forecaster's question. Bars with no covariate row are skipped; the
    last `horizon_bars` bars have no outcome yet and are not emitted.
    """
    margins = margins or {}
    out, age = [], 0
    for i in range(len(series) - horizon_bars):
        ts, state = series[i]
        age = age + 1 if i and series[i - 1][1] == state else 0
        row = covariates.get(ts)
        if row is None:
            continue
        prior = covariates.get(series[i - horizon_bars][0]) \
            if i >= horizon_bars else None
        feats = features_from(row, age=age, margin=margins.get(ts, 0.0),
                              prior=prior)
        out.append({"ts": ts, "unit": unit, "state": state,
                    "ends": any(series[i + k][1] != state
                                for k in range(1, horizon_bars + 1)),
                    "target": series[i + horizon_bars][1], **feats})
    return out


def aligned(rows: Sequence[Mapping]) -> list:
    """Copies of `observations` rows with `ends` := state differs AT the
    horizon — the label `regime_forecast.AlignedForecaster` needs its monitor
    fitted on. The monitor's code is unchanged; only its question is."""
    return [dict(r, ends=r["target"] != r["state"]) for r in rows]


def _standardise(rows: Sequence[Mapping]) -> tuple:
    """Per-covariate mean and stdev. **Fitted, so they travel with the set.**

    Standardising with statistics computed at PREDICT time would let the
    live distribution move the coefficients' meaning without anything
    changing in the model.
    """
    stats = {}
    for c in COVARIATES:
        vals = [r[c] for r in rows]
        m = sum(vals) / len(vals)
        sd = (sum((v - m) ** 2 for v in vals) / max(len(vals) - 1, 1)) ** 0.5
        stats[c] = (m, sd if sd > 1e-12 else 1.0)
    return stats


def _z(features: Mapping, stats: Mapping) -> list:
    return [(features[c] - stats[c][0]) / stats[c][1] for c in COVARIATES]


def _sigmoid(x: float) -> float:
    x = max(-60.0, min(60.0, x))
    return 1.0 / (1.0 + math.exp(-x))


def _fit_logistic(xs: Sequence, ys: Sequence) -> tuple:
    """Deterministic gradient descent from zero. Returns (weights, bias)."""
    n, k = len(xs), len(COVARIATES)
    w, b = [0.0] * k, 0.0
    for _ in range(_ITERATIONS):
        gw, gb = [0.0] * k, 0.0
        for x, y in zip(xs, ys):
            p = _sigmoid(sum(wi * xi for wi, xi in zip(w, x)) + b)
            e = p - y
            for j in range(k):
                gw[j] += e * x[j]
            gb += e
        w = [wi - _LEARNING_RATE * gj / n for wi, gj in zip(w, gw)]
        b -= _LEARNING_RATE * gb / n
    return w, b


def fit(observations: Sequence[Mapping], *, fit_input_span_end: str,
        recorded_at: str, effective_from: str, decided_by: str = "",
        decision_basis: str = "") -> ParameterSet:
    """Fit one model PER STATE. Refuses states it cannot honestly fit.

    Each observation is `{"ts", "state", "ends", **covariates}`. Only rows at
    or before `fit_input_span_end` are read — selection, not trust.
    """
    rows = [o for o in observations if str(o["ts"]) <= fit_input_span_end]
    if not rows:
        raise ExitMonitorError(
            f"no observations at or before {fit_input_span_end}")

    per_state, refused = {}, {}
    by_state = {}
    for r in rows:
        by_state.setdefault(r["state"], []).append(r)

    for state, obs in sorted(by_state.items()):
        minority = min(sum(1 for o in obs if o["ends"]),
                       sum(1 for o in obs if not o["ends"])) / len(obs)
        base = sum(1 for o in obs if o["ends"]) / len(obs)
        if len(obs) < MIN_OBSERVATIONS:
            refused[state] = (
                f"{len(obs)} observations against a floor of "
                f"{MIN_OBSERVATIONS}; base rate {base:.3f} recorded instead")
            per_state[state] = {"base_rate": base, "n": len(obs)}
            continue
        if minority < MIN_MINORITY_SHARE:
            refused[state] = (
                f"minority class is {minority:.1%} of {len(obs)} observations "
                f"— there is no variation to separate; base rate {base:.3f} "
                "recorded instead")
            per_state[state] = {"base_rate": base, "n": len(obs)}
            continue
        stats = _standardise(obs)
        xs = [_z(o, stats) for o in obs]
        ys = [1.0 if o["ends"] else 0.0 for o in obs]
        w, b = _fit_logistic(xs, ys)
        per_state[state] = {
            "weights": dict(zip(COVARIATES, w)), "bias": b,
            "standardisation": {c: list(v) for c, v in stats.items()},
            "base_rate": base, "n": len(obs),
        }

    return ParameterSet(
        family=FAMILY, instance_id=f"{FAMILY}@{fit_input_span_end}",
        model_version=MODEL_VERSION, recorded_at=recorded_at,
        fit_input_span_end=fit_input_span_end, effective_from=effective_from,
        effective_from_decided_by=decided_by,
        effective_from_decision_basis=decision_basis,
        window_depth_bars=len(rows), rng_seed=0,
        parameters={"per_state": per_state, "horizon_bars": HORIZON_BARS,
                    "covariates": list(COVARIATES), "refused": refused},
        stated_gaps=tuple(
            [f"{s}: NO MODEL — {why}" for s, why in sorted(refused.items())]
            + ["Horizon is fixed at 5 bars; a monitor answering several "
               "horizons would need a fit per horizon.",
               "Logistic on standardised covariates, not a survival model: "
               "it answers P(ends within horizon), not a full hazard curve."]))


def needs_refit(parameter_set: ParameterSet, counts: Mapping[str, int]) -> list:
    """The states a set answers with NO MODEL for lack of observations, and
    which now have `MIN_OBSERVATIONS` in `counts` (CL-725).

    Only a COUNT refusal reopens. A state refused for its minority share at a
    count already at the floor is a state with nothing to separate, and more
    bars of the same are not a reason to fit it again; a state the set never
    saw is treated as count-refused at zero. So the route is bounded: each
    state is refitted at most once for crossing the floor.
    """
    per_state = parameter_set.parameters["per_state"]
    return sorted(
        s for s, n in counts.items()
        if n >= MIN_OBSERVATIONS
        and "weights" not in per_state.get(s, {})
        and per_state.get(s, {}).get("n", 0) < MIN_OBSERVATIONS)


def refit_states(previous: ParameterSet, observations: Sequence[Mapping],
                 states: Sequence[str], *, fit_input_span_end: str,
                 recorded_at: str, effective_from: str, decided_by: str = "",
                 decision_basis: str = "") -> tuple:
    """**THE REFIT ROUTE (CL-725).** A NEW parameter set that fits `states`
    on every observation at or before `fit_input_span_end` and CARRIES every
    other state's entry from `previous` unchanged. Returns
    `(previous closed at effective_from, the new set)`.

    Why per state and carried, not a whole refit: the monitor is one model
    PER STATE already, standardised per state, so fitting one state touches
    nothing of another's. A state that was fitted keeps the model whose
    forward record is running; only the state that had none gains one.

    Bitemporal, as `regime_parameters` supersedes a fit: `previous` is
    closed with `effective_to`, never edited or removed, and the new set
    names it in `supersedes`. Nothing already answered is re-answered — a
    call resolves to the set in effect on its own date.

    Refuses a set that would answer before its data ended, or before the
    set it replaces began.
    """
    if not states:
        raise ExitMonitorError("refit_states needs at least one state")
    if fit_input_span_end >= effective_from:
        raise ExitMonitorError(
            f"fit_input_span_end {fit_input_span_end} is not before "
            f"effective_from {effective_from}: the set would answer a call "
            "with data the call cannot have seen")
    if effective_from <= previous.effective_from:
        raise ExitMonitorError(
            f"effective_from {effective_from} does not follow the replaced "
            f"set's {previous.effective_from}")
    fresh = fit([o for o in observations if o["state"] in set(states)],
                fit_input_span_end=fit_input_span_end, recorded_at=recorded_at,
                effective_from=effective_from, decided_by=decided_by,
                decision_basis=decision_basis)
    per_state = dict(previous.parameters["per_state"])
    refused = dict(previous.parameters["refused"])
    for s in states:
        entry = fresh.parameters["per_state"].get(s)
        if entry is None:
            raise ExitMonitorError(
                f"{s} has no observation at or before {fit_input_span_end}")
        per_state[s] = dict(entry, fitted_through=fit_input_span_end)
        refused.pop(s, None)
        if s in fresh.parameters["refused"]:
            refused[s] = fresh.parameters["refused"][s]
    refitted = dict(previous.parameters.get("refitted", {}))
    refitted.update({s: fit_input_span_end for s in states})
    new = ParameterSet(
        family=FAMILY, instance_id=f"{FAMILY}@{fit_input_span_end}",
        model_version=MODEL_VERSION, recorded_at=recorded_at,
        fit_input_span_end=fit_input_span_end, effective_from=effective_from,
        effective_from_decided_by=decided_by,
        effective_from_decision_basis=decision_basis,
        window_depth_bars=fresh.window_depth_bars, rng_seed=0,
        parameters={"per_state": per_state,
                    "horizon_bars": previous.parameters["horizon_bars"],
                    "covariates": list(COVARIATES), "refused": refused,
                    "refitted": refitted},
        stated_gaps=tuple(
            [f"{s}: NO MODEL — {why}" for s, why in sorted(refused.items())]
            + [f"{s}: refitted through {d} by the CL-725 route"
               for s, d in sorted(refitted.items())]
            + [f"carried unchanged from {previous.instance_id}: every state "
               f"not in {sorted(states)}"]
            + [g for g in previous.stated_gaps if "NO MODEL" not in g
               and "CL-725 route" not in g
               and not g.startswith("carried unchanged")]),
        supersedes=previous.full_id)
    return replace(previous, effective_to=effective_from), new


class ExitMonitor:
    """**Standalone.** Give it a state and covariates; it answers fragility."""

    def __init__(self, store: ParameterStore):
        self._store = store
        self._resolved: Optional[ParameterSet] = None

    @property
    def model_version(self) -> str:
        if self._resolved is None:
            return MODEL_VERSION
        return (f"{MODEL_VERSION}@{self._resolved.instance_id}"
                f"/known={self._resolved.recorded_at}")

    def assess(self, *, state: str, features: Mapping,
               computed_at: str) -> ExitAssessment:
        self._resolved = self._store.resolve(effective_at=computed_at,
                                             family=FAMILY)
        per_state = self._resolved.parameters["per_state"]
        horizon = self._resolved.parameters["horizon_bars"]
        entry = per_state.get(state)
        if entry is None:
            return ExitAssessment(
                state=state, probability=None, basis="BASE_RATE",
                horizon_bars=horizon, contributions={},
                reason=(f"{state} was not present in the fit window, so "
                        "neither a model nor a base rate exists for it"))
        if "weights" not in entry:
            return ExitAssessment(
                state=state, probability=entry["base_rate"],
                basis="BASE_RATE", horizon_bars=horizon, contributions={},
                reason=self._resolved.parameters["refused"].get(state, ""))

        stats = {c: tuple(v) for c, v in entry["standardisation"].items()}
        z = _z(features, stats)
        w = [entry["weights"][c] for c in COVARIATES]
        contributions = {c: wi * zi for c, wi, zi in zip(COVARIATES, w, z)}
        p = _sigmoid(sum(contributions.values()) + entry["bias"])
        return ExitAssessment(state=state, probability=p, basis="MODEL",
                              horizon_bars=horizon,
                              contributions=contributions)


def auc(scores: Sequence[float], labels: Sequence[bool]) -> Optional[float]:
    """Rank-based AUC. **The metric, because accuracy lies here.**

    RISK_ON_TREND ends within the horizon 16% of the time, so a monitor that
    always answered "it will not end" scores 84% accuracy and is worthless.
    AUC asks whether the scores RANK the exits above the survivals, which is
    the only question a fragility number is used for.
    """
    pos = [s for s, y in zip(scores, labels) if y]
    neg = [s for s, y in zip(scores, labels) if not y]
    if not pos or not neg:
        return None
    wins = ties = 0
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1
            elif p == n:
                ties += 1
    return (wins + 0.5 * ties) / (len(pos) * len(neg))


def single_asset_covariates(closes_by: Mapping[str, Sequence[tuple]]) -> dict:
    """The decay monitor's covariates for SINGLE-ASSET series, per (unit, ts).

    F11 / CL-04 (2026-12-10, session A1): the library home of
    `scripts/mc_f11_regime_modules._single_covariates`, which fitted the world-S
    monitor that D-S reads (`research/R-CL04-step1-break.py` `world_s`). That gate
    script is pinned by its pre-registrations and keeps its copy; the shadow record
    (`testing/regime_sizing_shadow.py`) reads this one, and
    `tests/test_cl04_shadow_ds_bs.py` pins the two byte-equal. Each is a proxy:

    vix           21-bar annualised realised vol (trailing, not implied)
    term_ratio    21-bar over 63-bar realised vol
    participation share of up days in the last 21 bars (the unit's own)
    rho_proxy     minus the cross-sectional stdev of same-day returns across the
                  units trading that day (one value per date, shared), so it depends
                  on WHICH units are passed together
    """
    rets = {}
    for u, cl in closes_by.items():
        rets[u] = {cl[i][0]: math.log(cl[i][1] / cl[i - 1][1])
                   for i in range(1, len(cl))}
    disp = {}
    for d in sorted(set().union(*[set(r) for r in rets.values()])):
        xs = [r[d] for r in rets.values() if d in r]
        if len(xs) >= 3:
            m = sum(xs) / len(xs)
            disp[d] = -(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5
    out = {}
    for u, cl in closes_by.items():
        dates = [d for d, _ in cl][1:]
        r = [rets[u][d] for d in dates]
        for i in range(63, len(r)):
            def vol(n):
                w = r[i - n + 1:i + 1]
                m = sum(w) / n
                return (sum((x - m) ** 2 for x in w) / (n - 1)) ** 0.5
            v21, v63 = vol(21), vol(63)
            out[(u, dates[i])] = {
                "vix": v21 * 252 ** 0.5,
                "term_ratio": v21 / v63 if v63 > 0 else 1.0,
                "participation": sum(1 for x in r[i - 20:i + 1] if x > 0) / 21,
                "rho_proxy": disp.get(dates[i], 0.0)}
    return out
