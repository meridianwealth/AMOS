"""The CROSS-ASSET regime loop — one joint view, not several single-asset ones.

**WHY THIS IS A SEPARATE LOOP.** `regime_loop.py` runs the SINGLE-ASSET
estimator independently per instrument and emits one call each. Two parallel
single-asset views are not a cross-asset view: they cannot see participation
collapsing across a universe, or correlations converging, which is the whole
content of R-VOC-4's CROSS_ASSET_STATES and the thing this model exists for.

**IT RUNS ON A DAILY CADENCE, DELIBERATELY.** Its inputs are end-of-day —
realised volatility, the advance/decline breadth series, cross-sectional
dispersion — and EODHD serves no intraday on this plan (403, measured
2026-08-25). Polling this every minute would recompute an unchanged panel and
manufacture the appearance of activity. It emits when the panel gains a bar.

THE FOUR INPUTS, AND HOW HONEST EACH ONE IS
============================================
`participation` — **REAL, not a proxy.** The advancing share across the 804
point-in-time S&P 500 constituents, computed 2026-08-25 from the
survivorship-free roster. Available on 4,181 of 4,989 panel rows; before that
the loop falls back to the advancing share of a 15-ETF universe, which is a
much narrower measure. **The row count is reported rather than smoothed
over.**

`vix` — **A PROXY, and the weakest of the four.** SPY's trailing 21-bar
realised volatility. Real VIX is FORWARD-looking implied volatility; this is
backward-looking realised. They diverge exactly when it matters — realised vol
is low right up until it isn't.

`term_ratio` — a proxy: 21-bar over 63-bar realised vol. Rises when trouble is
recent, which is the shape of a term structure inverting, arrived at
differently.

`rho_proxy` — cross-sectional dispersion of same-day returns, negated. Low
dispersion means everything moved together.

**THE MODEL WAS FITTED ON 60% AND EMITS ON THE REST**, and its parameter set
carries `effective_from`, so `ParameterStore` refuses to answer for any date
before the model existed. That refusal is the bitemporal guarantee, not an
inconvenience — it is what stops a call being attributed to a model that had
not been fitted yet.

FRAGILITY, RECORDED — NOT ACTED ON (added 2026-10-07, F11 / fault CL-04)
=========================================================================
`runtime/regime_exit` had passed its own gate and reached no caller. This
loop is its consumer now, as a RECORDER: the decay monitor is fitted on the
first `FRAGILITY_FIT_SHARE` of the loop's own held-out calls (labels the
estimator emitted, covariates from the panel), and every later call carries

* `fragility` — P(this regime ends within five bars), its basis (MODEL or
  BASE_RATE), and the model version that produced it;
* `forecast_5` — the state distribution five bars ahead from
  `HorizonClimatology` (the baseline) and from `AlignedForecaster` (the
  candidate that beat it on an untouched holdout), never the ruled
  `RegimeForecaster` alone, whose measured skill against the climatology is
  negative (`scripts/mc_f11_regime_modules.py`).

Nothing reads these fields to decide anything: a sizing response keyed on
fragility is the 2026-08-19 sizing ruling's unruled half. What they buy is a
FORWARD test — `--score` reads the log back and scores every recorded call
whose five-bar outcome has since arrived, so the monitor's AUC and the
candidate's skill accrue on bars no fit has seen.

RESTART SAFETY AND A DEAD INPUT (CL-123, 2026-10-07)
====================================================
**THE SWEEP NO LONGER DUPLICATES.** `main()` recomputes the historical sweep
on every start, and the daemon manager restarts a loop on any change to code
it imports, so an appending sweep wrote its whole 1,696 rows again per
restart. The FIT still runs over the entire sweep — no parameter moves — and
only bars already on the log are skipped when WRITING.

**AND THE PANEL'S STALL IS ON THE RECORD.** `artifacts/cross_asset_panel.csv`
has no producer in this tree: `scripts/build_cross_asset_panel.py` writes
`cross_asset_panel.json`, which is a DIFFERENT panel (3,926 rows from
2011-01-04 against the CSV's 4,989 from 2006-10-19, and every column a
different definition — the CSV's `vix` is SPY's 21-bar realised vol at 0.0669,
the JSON's is FRED VIXCLS at 17.38). So `if len(panel) <= seen` holds for
ever and this loop can look alive while emitting nothing. It now writes one
`panel-stalled` row per distinct stalled bar instead of polling silently. The
row carries no `as_of_bar`, because a stall is not a call and would otherwise
shadow the real call for that bar in `score_recorded_calls`.

Repointing this loop at the JSON is NOT the fix and was not done: the
parameter set is fitted on the CSV's definitions, so switching inputs would
silently change what every call means. Logged as its own fault.

ONE PANEL, PRODUCED, CONTRACT-CHECKED, FIT PINNED (F33 / CL-130, 2026-10-08)
==========================================================================
*Supersedes the two sections above where they disagree; they are left as
written so the reasoning that was overturned stays readable.*

The paragraph above was right that switching inputs changes what every call
means, and the F33 measurement showed the meaning it would have preserved was
not the estimator's: `runtime/cross_asset_regime.py` scales its logistics in
VIX points, inverts the term structure at a structural 1.0 and reads
`participation` as the share BELOW the 200-day MA — the JSON's definitions.
Fed the CSV, its `together` term ranged 0.487..0.501 (dead) and it declared
DISLOCATION on 33.1% of held-out days, against 1.0% on its own definition,
which fires on every named stress episode in its span. So:

* the panel is `runtime/cross_asset_panel.py`'s `PANEL-I1`, read through
  `load`, which REFUSES a panel with no identity, another identity, or values
  outside the declared units — the retired CSV fails on all three;
* it is PRODUCED: `refresh` runs before the sweep and at every poll, extending
  the frozen history through the newest day FRED publishes, after the live
  series reproduce the frozen history's last 60 days within tolerance;
* the fit is PINNED to `FIT_SPAN_END` / `EFFECTIVE_FROM` (the old 60% rule
  applied once to the frozen history), so a growing panel never folds an
  already-scored held-out day into a refit; the fragility monitor's 40% is
  likewise taken over the sweep through `HISTORY_THROUGH` only;
* every row carries `panel_definition`, and the restart guard and the scorer
  key on it: the 2,7xx rows written on the retired CSV stay on the log
  untouched and are scored apart, never shadowed by or mixed with a call on
  another definition.

`scripts/mc_f11_regime_modules.py` still reads the retired CSV and the frozen
`artifacts/` call log, deliberately: its measurement is of THAT record.

THE ESTIMATOR'S SCALES ARE FITTED, AND ITS VERSION KEYS THE RECORD (F40 / CL-137, 2026-10-08)
==========================================================================================
`runtime/cross_asset_regime.py` CROSS-2 fits its four logistic scales on the
same pinned span as its thresholds, in each input's own robust dispersion;
CROSS-1's absolute constants made VIX a near-step and two inputs near-flat.
Every row now carries `estimator_version`, and the restart guard and
`--score` key on it beside `panel_definition`: the CROSS-1 rows already on the
log stay untouched and are scored as their own model, and the CROSS-2 sweep is
written in full rather than skipped as "already recorded".

THE CO-MOVEMENT INPUT IS A WINDOW, AND THE PANEL IS PANEL-I2 (F49 / CL-149, 2026-10-08)
=====================================================================================
`PANEL-I1`'s `rho_proxy` was one day's cross-section, so the DISLOCATION
conjunction followed single days once CROSS-2 made its term live. The loop now
reads `runtime/cross_asset_panel.py`'s `PANEL-I2`: I1 exactly, with
`rho_proxy` the mean of the same-day ratio over the trailing `RHO_WINDOW`
rows, and the same-day value kept as `rho_day`. I2 is DERIVED from I1 on every
refresh and, with no network, at start-up (`sync_i2_from`), so a vendor
failure cannot leave the loop without a panel. Rows carry `panel_definition`
`PANEL-I2`; the guard and `--score` already key on (definition, version), so
the I1 / CROSS-2 record stays on the log untouched and is scored apart. The
decay monitor's `rho_proxy` covariate is the windowed value too — it reads the
same row — which is why the monitor is refitted on the I2 sweep, not reused.

DETERMINISM
===========
The clock is read at the edge and threaded into the record, never inside a
decision.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
from datetime import datetime, timezone

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from adaptive_apex.runtime import cross_asset_panel as CP  # noqa: E402
from adaptive_apex.runtime import cross_asset_regime as C  # noqa: E402
from adaptive_apex.runtime import regime_exit as RX  # noqa: E402
from adaptive_apex.runtime import regime_forecast as RF  # noqa: E402
from adaptive_apex.runtime.parameter_store import ParameterStore  # noqa: E402
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: F33 / CL-130: the ONE panel, produced and contract-checked
#: (`runtime/cross_asset_panel.py`). The retired proxy CSV is
#: `CP.RETIRED_PROXY_CSV`, frozen, read by nothing live.
#: F49 / CL-149: the loop reads `PANEL-I2`, I1 with `rho_proxy` averaged over
#: `CP.RHO_WINDOW` rows. `CP.LIVE` still holds I1, produced and seam-checked;
#: `CP.refresh` derives I2 from it on every call.
PANEL = CP.LIVE_I2
#: The definition the rows this loop writes are keyed on. A row carrying no
#: `panel_definition` was written on the retired proxy CSV.
DEFINITION = CP.DEFINITION_I2
LEGACY_DEFINITION = "PANEL-R0 (retired proxy CSV)"
#: F40 / CL-137: the ESTIMATOR version the rows this loop writes are keyed on,
#: beside the panel definition. A row carrying no `estimator_version` was
#: written by CROSS-1 (absolute logistic scales). Same panel, two models: a
#: guard keyed on the definition alone would read every CROSS-1 bar as already
#: recorded and the recalibrated sweep would write NOTHING — F33's §4b trap,
#: one level down — and a score keyed on it alone would pool two models.
ESTIMATOR_VERSION = C.MODEL_VERSION
LEGACY_VERSION = C.CROSS_1
#: CL-131 (ruled by Hussain in session, 2026-10-07; ledger addendum 633,
#: "adopt it"): under `data/`, where the store-liveness census already looks.
#: See `scripts/regime_loop.py`'s own note for the reasoning and the
#: alternative he declined. The old `artifacts/cross_asset_regime_calls.jsonl`
#: is FROZEN by the same ruling; its 2,718 rows were copied here
#: byte-identical, so the restart guard still sees every bar it already
#: recorded and the forward record is continuous rather than re-swept.
#:
#: `scripts/mc_f11_regime_modules.py` still reads the FROZEN artifacts copy.
#: That is deliberate and not an oversight: the F11 measurement's basis is a
#: recorded window, and freezing it keeps that measurement reproducible.
LOG = REPO / "data" / "loop_state" / "cross_asset_regime_calls.jsonl"


def _stamp(row: dict) -> dict:
    """CL-244 (addendum 717, ruling 1): every record row carries the release id."""
    from adaptive_apex.governance.live_root import stamp_row
    return stamp_row(row)
POLL_SECONDS = 900          # 15 minutes; the panel changes once a day
WINDOW = 300

#: Share of the held-out calls the decay monitor is fitted on before it is
#: allowed to speak. R1 — BASIS: chosen a priori, and the same 40% the F11
#: gate measured on, so the forward record continues that measurement rather
#: than starting a differently-cut one.
FRAGILITY_FIT_SHARE = 0.4

#: The first day the CL-725 refit route may put a refitted set into effect.
#: R1 — BASIS: a fact, not a tuning: the day the route was built
#: (2026-11-16, session A5). The newest call on the log when it was built is
#: dated 2026-11-12, so no recorded bar is answered by a set that did not
#: exist when the bar was recorded. A refit is never back-dated to the day a
#: count crossed the floor: RISK_ON_TREND crossed it with its outcome known
#: on 2023-12-11, and the sweep rows from then on are already on the log
#: with the pinned set's base rate. Back-dating would make the parameter
#: store say one set governed those calls while the record says another.
REFIT_ROUTE_FROM = "2026-11-16"


def fragility_models(calls, panel_by_ts, *, fit_through=None,
                     route_from=REFIT_ROUTE_FROM):
    """Fit the monitor, the aligned monitor and the climatology on the first
    `FRAGILITY_FIT_SHARE` of `calls` ([{"as_of_bar", "declared_regime",
    "margin"}], oldest first). Returns None, with the reason, where the fit
    floor is not met — a recorder that cannot fit records nothing rather than
    a number with no model behind it.

    `fit_through` PINS the share (F33): it is taken over the calls dated on or
    before that day only, so a sweep that grows as the panel advances does not
    move the monitor's fit forward over calls it has already scored. None
    keeps the share over every call, as before.

    CL-725: the pinned set is the FIRST of a chain. `refit_route` then adds
    a dated set wherever a state it refused for lack of observations reaches
    the floor, on bars from `route_from`; the models carry both chains."""
    series = [(c["as_of_bar"], c["declared_regime"]) for c in calls]
    margins = {c["as_of_bar"]: float(c.get("margin", 0.0)) for c in calls}
    basis = series if fit_through is None else \
        [s for s in series if s[0] <= fit_through]
    cut = int(len(basis) * FRAGILITY_FIT_SHARE)
    if cut < 250 or cut >= len(series):
        return None, (f"{cut} calls in the fit share against R-EST-5's floor "
                      "of 250; fragility not recorded")
    fit_end, eff = series[cut - 1][0], series[cut][0]
    # Stamped KNOWN at the fit's span end — this loop's own convention for
    # its sweep (`C.fit(..., recorded_at=end)`), so the parameter store's
    # look-ahead guard reads the sweep as the simulation it is labelled.
    recorded_at = fit_end
    obs = RX.observations(series[:cut], panel_by_ts, margins=margins)
    decided = {"decided_by": "cross_asset_loop (F11 recorder)",
               "decision_basis": (f"fitted on the first {FRAGILITY_FIT_SHARE:.0%}"
                                  " of the loop's own held-out calls")}
    mon, amon, cst = ParameterStore(), ParameterStore(), ParameterStore()
    mon.register(RX.fit(obs, fit_input_span_end=fit_end, recorded_at=recorded_at,
                        effective_from=eff, **decided))
    amon.register(RX.fit(RX.aligned(obs), fit_input_span_end=fit_end,
                         recorded_at=recorded_at, effective_from=eff, **decided))
    cst.register(RF.fit_climatology({"cross": dict(series[:cut])},
                                    fit_input_span_end=fit_end,
                                    recorded_at=recorded_at, effective_from=eff,
                                    horizon_bars=RX.HORIZON_BARS, **decided))
    clim = RF.HorizonClimatology(cst)
    models = {"monitor_sets": list(mon), "aligned_sets": list(amon),
              "climatology": clim, "candidate": RF.AlignedForecaster(clim),
              "effective_from": eff, "fit_end": fit_end, "refits": [],
              "refit_checked_through": None}
    _monitors(models)
    return refit_route(models, calls, panel_by_ts, route_from=route_from)[0], ""


def _monitors(models) -> None:
    """(Re)build the two monitors from their parameter-set chains, and the
    regime predictor over them (F11 / CL-1370, 2026-12-10).

    The predictor is `regime_forecast.RegimePredictor`: the ONE call that folds
    the decay monitor and the forecaster, so this loop no longer composes them
    by hand. `haircut=1.0` because this loop RECORDS the monitor's raw answer,
    as it always has; the predictor carries both and says which acted. The
    state is the cross-asset estimator's call, which this loop already holds,
    so it is passed in rather than re-estimated."""
    models["monitor"] = RX.ExitMonitor(ParameterStore(models["monitor_sets"]))
    models["aligned"] = RX.ExitMonitor(ParameterStore(models["aligned_sets"]))
    models["predictor"] = RF.RegimePredictor(
        monitor=models["monitor"], forecaster=models["candidate"],
        aligned_monitor=models["aligned"], haircut=1.0)


def refit_route(models, calls, panel_by_ts, *, route_from=REFIT_ROUTE_FROM):
    """**THE REFIT ROUTE (CL-725).** Walk the bars of `calls` dated on or
    after `route_from` that this route has not yet checked; at each bar j,
    count every observation whose five-bar outcome had arrived by bar j-1,
    and where a state the current set answers with a BASE RATE for lack of
    observations now has `RX.MIN_OBSERVATIONS`, register a NEW set fitted
    through bar j-1 and effective from bar j (`RX.refit_states`). Returns
    `(models, [refit events])`; `models` is a new dict, the input untouched.

    WHAT IT CHANGES, AND WHAT IT LEAVES PINNED. F33's pin stands: the first
    set is still fitted on the share through `HISTORY_THROUGH`, and a growing
    sweep never moves it. The route adds sets AFTER it, each dated, each
    closing the one before with `effective_to`, so every call already
    recorded resolves to the set it was answered by and nothing is rescored.
    A state that already had a model keeps it, carried unchanged.

    ONE PATH FOR THE SWEEP AND THE POLL. The startup sweep runs this over
    every bar; the poll runs it again with each new call appended, and it
    checks only the bars after `refit_checked_through`. The same calls give
    the same chain either way, so a restart does not change which set
    answered a bar.

    Before the route existed the monitor was fitted once and never again:
    RISK_ON_TREND had 149 observations in the pinned share and was answered
    at its base rate on every live call, while the record held 694.
    """
    if models is None:
        return None, []
    series = [(c["as_of_bar"], c["declared_regime"]) for c in calls]
    margins = {c["as_of_bar"]: float(c.get("margin", 0.0)) for c in calls}
    checked = models["refit_checked_through"]
    todo = [j for j in range(1, len(series))
            if series[j][0] >= route_from
            and (checked is None or series[j][0] > checked)]
    if not todo:
        return models, []
    H = RX.HORIZON_BARS
    at = {ts: k for k, (ts, _) in enumerate(series)}
    obs = RX.observations(series, panel_by_ts, margins=margins)
    out = dict(models, monitor_sets=list(models["monitor_sets"]),
               aligned_sets=list(models["aligned_sets"]),
               refits=list(models["refits"]))
    events = []
    for j in todo:
        known = [o for o in obs if at[o["ts"]] + H <= j - 1]
        counts = {}
        for o in known:
            counts[o["state"]] = counts.get(o["state"], 0) + 1
        states = RX.needs_refit(out["monitor_sets"][-1], counts)
        if states:
            fit_end, eff = series[j - 1][0], series[j][0]
            decided = {
                "decided_by": "cross_asset_loop (CL-725 refit route)",
                "decision_basis": (
                    f"{', '.join(states)} reached {RX.MIN_OBSERVATIONS} "
                    f"observations with outcomes arrived by {fit_end}; "
                    "fitted on every one of them, effective from the next "
                    "bar, the other states carried")}
            for key, rows in (("monitor_sets", known),
                              ("aligned_sets", RX.aligned(known))):
                closed, new = RX.refit_states(
                    out[key][-1], rows, states, fit_input_span_end=fit_end,
                    recorded_at=fit_end, effective_from=eff, **decided)
                out[key][-1:] = [closed, new]
            event = {"states": states, "fit_end": fit_end,
                     "effective_from": eff,
                     "counts": {s: counts[s] for s in states},
                     "instance_id": out["monitor_sets"][-1].instance_id}
            events.append(event)
            out["refits"].append(event)
    out["refit_checked_through"] = series[todo[-1]][0]
    if events:
        _monitors(out)
    return out, events


def fragility_fields(models, *, ts: str, state: str, margin: float, age: int,
                     row, prior) -> dict:
    """The recorded fields for one call. Empty before the models exist."""
    if models is None or ts < models["effective_from"]:
        return {}
    # F11 / CL-1370: one call to the regime predictor, which builds the
    # covariates, asks the monitor and the aligned candidate, and names
    # anything missing. The climatology is the BASELINE a forecast is scored
    # against, not a component of the prediction, so it is still read here.
    pr = models["predictor"].predict(computed_at=ts, state=state, row=row,
                                     prior=prior, margin=margin, age=age)
    ex, ca = pr.assessment, pr.forecast
    cl = models["climatology"].forecast(state=state, computed_at=ts)
    return {
        "fragility": {"p_exit_within_5": ex.probability, "basis": ex.basis,
                      "model_version": models["monitor"].model_version},
        "forecast_5": {"climatology": cl.distribution,
                       "candidate": ca.distribution,
                       "candidate_basis": ca.basis,
                       "candidate_version": RF.ALIGNED_VERSION,
                       "note": "recorded, not acted on; candidate is not "
                               "the ruled forecaster (R-EST-16)"},
    }


def row_definition(row) -> str:
    """The panel definition a recorded row was computed on."""
    return row.get("panel_definition", LEGACY_DEFINITION) \
        if isinstance(row, dict) else LEGACY_DEFINITION


def row_version(row) -> str:
    """The estimator version a recorded row was computed by (F40)."""
    return row.get("estimator_version", LEGACY_VERSION) \
        if isinstance(row, dict) else LEGACY_VERSION


def score_recorded_calls(rows, definition=None, version=None) -> dict:
    """Forward score of every recorded call whose outcome has arrived.

    Reads only rows that CARRY the fields, so a call recorded before the
    recorder existed is never scored retroactively against a model that was
    fitted after it. Duplicate bars (a restarted loop re-writes its sweep)
    are collapsed to the last row per bar.

    `definition` (F33) scores the calls of ONE panel definition only. Without
    it a bar recorded under two definitions collapses to whichever came last,
    and a score would silently average two models' calls as if they were one.

    `version` (F40) does the same for the ESTIMATOR: CROSS-1 and CROSS-2 calls
    on one panel are two models and are scored apart.
    """
    by_bar = {}
    for r in rows:
        # CL-123: a `panel-stalled` diagnostic is not a call and carries no
        # `as_of_bar`. Keying it by one would shadow the real call for that
        # bar and drop it from the score.
        if "as_of_bar" not in r:
            continue
        # CL-973: a back-label is a label, not a call: never forward-scored.
        if r.get("phase") == BACK_LABEL:
            continue
        if definition is not None and row_definition(r) != definition:
            continue
        if version is not None and row_version(r) != version:
            continue
        by_bar[r["as_of_bar"]] = r
    bars = sorted(by_bar)
    H = RX.HORIZON_BARS
    p, ends, fc, clim, actual = [], [], {}, {}, {}
    by_state = {}
    for i, b in enumerate(bars[:-H] if len(bars) > H else []):
        r = by_bar[b]
        if "fragility" not in r:
            continue
        st = r["declared_regime"]
        later = [by_bar[bars[i + k]]["declared_regime"] for k in range(1, H + 1)]
        if r["fragility"]["p_exit_within_5"] is not None \
                and r["fragility"]["basis"] == "MODEL":
            p.append(r["fragility"]["p_exit_within_5"])
            ends.append(any(x != st for x in later))
            ps, es = by_state.setdefault(st, ([], []))
            ps.append(p[-1])
            es.append(ends[-1])
        fc[b] = RF.Forecast(distribution=r["forecast_5"]["candidate"],
                            from_state=st, horizon_bars=H, basis="RECORDED")
        clim[b] = RF.Forecast(distribution=r["forecast_5"]["climatology"],
                              from_state=st, horizon_bars=H, basis="RECORDED")
        actual[b] = later[-1]
    return {"n_scored": len(actual), "monitor_auc": RX.auc(p, ends),
            "monitor_n": len(p),
            # CL-725: per state, so a state the refit route gave a model is
            # read on its own forward record, not inside a pooled figure.
            "monitor_by_state": {s: {"auc": RX.auc(ps, es), "n": len(ps)}
                                 for s, (ps, es) in sorted(by_state.items())},
            "candidate": RF.score_probabilistic(
                fc, actual, references={"climatology": clim}) if actual else
            {"n": 0}}


def load_panel(path=None):
    """The validated panel of `DEFINITION`, oldest first, one dict per row with `ts`.

    Raises `CP.PanelContractBroken` on a panel with no identity, another
    identity or values outside the declared units — the retired CSV is all
    three, and reading it here is what CL-130 was. Since F49 that identity is
    `PANEL-I2`, so the I1 document is refused here too: the loop's fit and its
    record are keyed on the definition it actually read.
    """
    return CP.load(path or PANEL, DEFINITION)


def recorded_bars(log=None, *, requiring=(), definition=None,
                  version=None) -> set:
    """The `as_of_bar` values already on the log — CL-123's restart guard.

    With `requiring`, only the bars whose NEWEST row carries every named
    field. **This parameter is the difference between a guard and a
    regression**, and it was found by running `--score` on the real log after
    the guard went in: every one of the 1,696 rows on disk PREDATES the F11
    fragility recorder, so a guard keyed on the bar alone skipped them all
    and the recorder could never populate the log — the guard would have
    silently blocked the very thing CL-04 built. `score_recorded_calls`
    collapses by bar and the last row wins, so rewriting a bar once to gain
    the fields is correct and not a duplicate.

    A row with no `as_of_bar` (a `panel-stalled` diagnostic) is not a call and
    contributes nothing here. A malformed line is skipped rather than ending
    the loop: a recorder that dies on one bad row records nothing thereafter.

    The `isinstance` is not defensive noise and was not reasoned — the gate's
    own test planted the line `"not json at all"`, which is VALID json (a
    string), so `json.loads` returns a `str` and `.get` raised
    `AttributeError` straight past the `ValueError` guard. A guard that
    catches only the error it was written for is a guard whose docstring is
    false for the rest.

    `definition` (F33) reads only rows of that panel definition. **Without it
    the guard would skip every bar the retired CSV had already called** — the
    whole 2021-2026 span — so a sweep on the produced panel would write
    nothing and the change of definition would be invisible on the log.

    `version` (F40) reads only rows of that ESTIMATOR version, for the same
    reason one level down: without it every CROSS-1 bar on `PANEL-I1` reads
    as recorded and a CROSS-2 sweep writes nothing.
    """
    p = log or LOG
    if not p.exists():
        return set()
    newest = {}
    with p.open(encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            bar = row.get("as_of_bar") if isinstance(row, dict) else None
            if bar and definition is not None \
                    and row_definition(row) != definition:
                continue
            if bar and version is not None and row_version(row) != version:
                continue
            if bar:
                newest[bar] = row          # last row per bar wins, as scored
    return {b for b, r in newest.items()
            if all(r.get(f) for f in requiring)}


def sweep_bars_to_skip(present: set, complete: set, *,
                       effective_from=None) -> set:
    """Which sweep bars this run must NOT write again.

    A bar is settled when it is recorded WITH the recorder's fields, or when
    it is recorded and sits before `effective_from`, where the recorder
    declines to speak at all (`fragility_fields` returns `{}` there). Without
    that second clause the pre-`effective_from` bars would never read as
    complete and would be rewritten on EVERY restart — the unbounded growth
    this guard exists to stop, reintroduced for the oldest third of the log.

    `effective_from` of None means no models were fitted, so no bar can gain
    fields and everything already present is settled.
    """
    if effective_from is None:
        return set(present)
    return set(complete) | {b for b in present if b < effective_from}


#: CL-973 (F32; RULED by Hussain, ledger note 905f4bc5, run-5 decision 5,
#: "back-label regime history ... with CROSS-2"): the `phase` of a LABEL the
#: loop writes for a panel bar BEFORE its historical sweep begins. A back-label
#: is not a call the model could have made that day, and nothing scores it:
#: `score_recorded_calls` skips it. See `back_label_rows`.
BACK_LABEL = "back-label"


def back_label_rows(panel, est, params, *, recorded_at: str,
                    effective_from: str = None, fit_span_end: str = None,
                    window: int = WINDOW) -> list:
    """CROSS-2 labels for every panel bar the historical sweep does not reach.

    **THE GAP (CL-973).** The sweep emits from `panel[cut + window - 1]`
    (2021-07-22 on the live panel), so the panel's first ten years carry no
    CROSS-2 label at all, HIGH_VOLATILITY_DISLOCATION had 22 labelled days
    (about one episode), and S1-7 has no history to read a rare regime on.

    **TWO KINDS OF BAR, AND THEY ARE NOT THE SAME EVIDENCE.** Each row carries
    ARCH-06 §35's `information_set`:

    * bars on or after `effective_from` (held out of the fit, 2020-05-14 ..
      the sweep's first bar) are answered by the ESTIMATOR through its
      parameter store, exactly as the sweep answers its bars: `FILTERED`. They
      lay unlabelled only because the sweep's window was taken wholly after
      the cut, and `estimate` reads the window's last row alone;
    * bars before `effective_from` lie inside the span the thresholds and
      scales were FITTED on. The store refuses them, correctly: no set was in
      force then. They are labelled by the same arithmetic over the same
      fitted set (`params`) - the path `C.dislocation_days` already takes for
      inspection - and are `SMOOTHED`: hindsight labels in §35's sense, which
      never reach a decision path. They say how often and when the regime
      occurred; they do not say what the model would have called then.

    A row also carries `fit_span_end`, so a reader can draw the line again
    without trusting the tag. A bar missing a required column is a
    `DATA_GAP` call, as `estimate` returns one. Nothing here reads a clock.
    """
    effective_from = effective_from or CP.EFFECTIVE_FROM
    fit_span_end = fit_span_end or CP.FIT_SPAN_END
    pos_of = {r["ts"]: i for i, r in enumerate(panel)}
    cut = pos_of.get(effective_from)
    if cut is None:
        return []
    out = []
    for j in range(window, min(cut + window, len(panel) + 1)):
        w = panel[j - window:j]
        ts = w[-1]["ts"]
        if ts >= effective_from:
            dist, note = est.estimate(w, computed_at=ts)
            info = "FILTERED"
        elif any(c not in w[-1] for c in C.REQUIRED):
            dist, note = ({s: 1.0 / len(C.EMITTED) for s in C.EMITTED},
                          "DATA_GAP")
            info = "SMOOTHED"
        else:
            dist, note = C._distribute(w[-1], params)
            info = "SMOOTHED"
        vals = sorted(dist.values())
        out.append({
            "recorded_at": recorded_at, "as_of_bar": ts,
            "declared_regime": max(dist, key=dist.get), "distribution": dist,
            "margin": round(vals[-1] - vals[-2], 4), "note": note,
            "phase": BACK_LABEL, "information_set": info,
            "fit_span_end": fit_span_end,
            "panel_definition": DEFINITION,
            "estimator_version": ESTIMATOR_VERSION,
        })
    return out


def back_labelled_bars(log=None, *, definition=None, version=None) -> set:
    """Bars already carrying a `BACK_LABEL` row of this definition and
    version: the back-label's restart guard (CL-123's reason: `main` runs it
    on every start, and an appending label would duplicate per restart)."""
    p = log or LOG
    if not p.exists():
        return set()
    out = set()
    with p.open(encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict) or row.get("phase") != BACK_LABEL:
                continue
            if definition is not None and row_definition(row) != definition:
                continue
            if version is not None and row_version(row) != version:
                continue
            if row.get("as_of_bar"):
                out.add(row["as_of_bar"])
    return out


#: The `phase` a stalled-panel diagnostic carries. Not a call: no `as_of_bar`.
PANEL_STALLED = "panel-stalled"
#: The `phase` of a row recording that the producer REFUSED to extend the
#: panel (seam disagreement, a contract violation, or a raise). Not a call.
PANEL_REFUSED = "panel-refused"


def run_refresh(fetched_on: str, *, refresh=None):
    """Run the producer once; never let it end the loop.

    Returns `CP.refresh`'s result, or None where it raised — the caller
    records that as a refusal. A loop that dies on a vendor timeout emits
    nothing thereafter, which is the silence CL-123 and CL-130 were about.
    """
    try:
        res = (refresh or CP.refresh)(fetched_on=fetched_on)
    except Exception as exc:  # noqa: BLE001 — recorded by the caller
        print(f"  panel refresh raised {type(exc).__name__}: {exc}")
        return None
    print("  panel refresh: " + refresh_outcome(res))
    return res


def refresh_outcome(res) -> str:
    """One line saying what the producer did, for the log and a stall row."""
    if res is None:
        return "the refresh raised; see the loop's log"
    if res.get("unchanged"):
        return f"already current through {res['built_through']}"
    parts = [f"built through {res['built_through']}", f"added {res['added']}"]
    if res.get("refused"):
        parts.append(f"REFUSED: {res['refused']}")
    if res.get("stopped"):
        parts.append(f"stopped: {res['stopped']}")
    if res.get("failed"):
        parts.append(f"{len(res['failed'])} name(s) failed to fetch")
    return "; ".join(parts)


def panel_has_stalled(*, sweep_len: int, already: int, written: int) -> bool:
    """Has the panel gained nothing this loop can emit a call for?

    Named rather than inlined so the GATE can plant the condition and not
    only the row it produces — the first version of the stall was tested
    through `panel_stall_row` alone, and the trigger beside it was wrong in a
    way no plant could see (`scripts/mc_cl123_regime_loops.py`, P6).

    `already` is how many call bars were on the log BEFORE this run, so a
    first-ever run (nothing recorded yet) is not a stall, it is a cold start.
    `written == 0` with a non-empty sweep is the stall: every bar the sweep
    could emit was already recorded.
    """
    return bool(sweep_len > 0 and already > 0 and written == 0)


def panel_stall_row(*, newest_bar: str, recorded_at: str, panel_rows: int,
                    newest_call_bar: str = "", note: str = "") -> dict:
    """One row saying the panel has not advanced, so the silence is a RECORD.

    `newest_bar` is the PANEL's own last bar and `newest_call_bar` the newest
    bar the sweep can actually emit for. **They differ by one, always**, and
    the row carries both rather than one: the sweep walks
    `range(cut + WINDOW, len(panel))` and takes `panel[j - WINDOW:j]`, so its
    last window ends at `panel[len(panel) - 2]`. MEASURED on the live panel
    2026-10-07: 4,989 rows, panel max `2026-08-20`, newest emittable call
    `2026-08-19`.

    That off-by-one is why the stall is triggered by the sweep having written
    NOTHING rather than by comparing the panel's max bar to the log — the
    first version of this compared the panel's max and could never fire,
    because that bar is never on the log by construction. It was found by
    RUNNING the loop, not by the gate: the gate planted this row builder and
    not the condition that calls it.

    Nothing here reads a clock and nothing here decides.
    """
    return {
        "recorded_at": recorded_at,
        "phase": PANEL_STALLED,
        "panel_newest_bar": newest_bar,
        "newest_call_bar": newest_call_bar,
        "panel_rows": panel_rows,
        "note": note or ("the panel has gained no bar since the last run, so "
                         "this loop can emit no call; its producer "
                         "(runtime/cross_asset_panel.refresh) found no newer "
                         "emittable day"),
    }


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    if argv is None:
        argv = sys.argv[1:]
    if "--score" in argv:
        from adaptive_apex.governance import jsonl_rows as _jr  # CL-544
        rows = _jr.rows(LOG)
        # F33: scored PER DEFINITION, never pooled across two panels; F40:
        # and per ESTIMATOR VERSION within a definition, never pooled across
        # two models. Every pair present on the log is scored, plus the
        # current pair, so an empty current record reads n 0, not absent.
        pairs = {(row_definition(r), row_version(r)) for r in rows
                 if isinstance(r, dict) and "as_of_bar" in r}
        pairs |= {(DEFINITION, ESTIMATOR_VERSION),
                  (LEGACY_DEFINITION, LEGACY_VERSION)}
        out = {}
        for d, v in sorted(pairs):
            out.setdefault(d, {})[v] = score_recorded_calls(
                rows, definition=d, version=v)
        print(json.dumps(out, indent=1, sort_keys=True))
        return 0
    # F33 / CL-130: produce before reading. The clock is read HERE, at the
    # edge, and threaded as the fetch day; nothing inside decides on it.
    refreshed = run_refresh(datetime.now(timezone.utc).date().isoformat())
    # F49: I2 is derived from the I1 on disk even when the refresh raised, so
    # a vendor failure on the first start after F49 cannot leave the loop
    # without a panel to read.
    CP.sync_i2_from(CP.LIVE)
    panel = load_panel()
    pos_of = {r["ts"]: i for i, r in enumerate(panel)}
    cut = pos_of[CP.EFFECTIVE_FROM]
    end = CP.FIT_SPAN_END
    ps = C.fit({r["ts"]: r for r in panel[:cut]}, fit_input_span_end=end,
               recorded_at=end, effective_from=CP.EFFECTIVE_FROM,
               decided_by="cross-asset loop, F33 2026-10-08",
               decision_basis=("fit span PINNED to the 60% rule applied once "
                               f"to the frozen {CP.DEFINITION} history; the "
                               "remainder, and every day the producer adds, "
                               "is held out and emitted on"),
               model_version=ESTIMATOR_VERSION)
    store = ParameterStore()
    store.register(ps)
    est = C.CrossAssetEstimator(store)
    print(f"  panel {len(panel)} rows, fitted to {end}, emitting from "
          f"{panel[cut]['ts']}; estimator {ESTIMATOR_VERSION}")

    # **THE HISTORICAL SWEEP IS THE SIMULATION RECORD.** One call per held-out
    # bar, written before the loop starts polling, so "how the market ran" is
    # a series and not a single reading.
    LOG.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat()
    sweep = []
    for j in range(cut + WINDOW, len(panel)):
        w = panel[j - WINDOW:j]
        try:
            dist, note = est.estimate(w, computed_at=w[-1]["ts"])
        except Exception:  # noqa: BLE001
            continue
        top = max(dist, key=dist.get)
        sweep.append({
            "recorded_at": now, "as_of_bar": w[-1]["ts"],
            "declared_regime": top, "distribution": dist,
            "margin": round(sorted(dist.values())[-1]
                            - sorted(dist.values())[-2], 4),
            "note": note, "phase": "historical-sweep",
            "panel_definition": DEFINITION,
            "estimator_version": ESTIMATOR_VERSION,
        })
    panel_by_ts = {r["ts"]: r for r in panel}
    pos = {r["ts"]: i for i, r in enumerate(panel)}
    models, why = fragility_models(sweep, panel_by_ts,
                                   fit_through=CP.HISTORY_THROUGH)
    if models is None:
        print(f"  fragility recorder: {why}")
    else:
        print(f"  fragility recorder: fitted to {models['fit_end']}, "
              f"recording from {models['effective_from']}")
        for ev in models["refits"]:
            print(f"  fragility refit (CL-725): {ev['states']} fitted to "
                  f"{ev['fit_end']}, effective {ev['effective_from']}")
    calls = list(sweep)
    # CL-123: the restart guard. `age` must still advance across EVERY sweep
    # row — it is the run length of the declared regime and a model input —
    # so the skip happens at the WRITE, never in the walk.
    already = sweep_bars_to_skip(
        recorded_bars(definition=DEFINITION, version=ESTIMATOR_VERSION),
        recorded_bars(requiring=("fragility",), definition=DEFINITION,
                      version=ESTIMATOR_VERSION),
        effective_from=models["effective_from"] if models else None)
    age, prev, written = 0, None, 0
    from adaptive_apex.governance.locked_append import open_append
    with open_append(LOG, "a", encoding="utf-8") as fh:
        for rec in sweep:
            age = age + 1 if rec["declared_regime"] == prev else 0
            prev = rec["declared_regime"]
            i = pos[rec["as_of_bar"]]
            rec.update(fragility_fields(
                models, ts=rec["as_of_bar"], state=rec["declared_regime"],
                margin=rec["margin"], age=age, row=panel[i],
                prior=panel[i - RX.HORIZON_BARS] if i >= RX.HORIZON_BARS
                else None))
            if rec["as_of_bar"] in already:
                continue
            fh.write(json.dumps(_stamp(rec)) + "\n")
            fh.flush()  # F98 / CL-336: one write call per record
            written += 1
    skipped = len(sweep) - written
    if skipped:
        print(f"  restart guard: {skipped} sweep bar(s) already on the log, "
              f"{written} appended")

    # CL-123: a panel that has not advanced is said, not left as silence.
    # THE CONDITION IS "THE SWEEP WROTE NOTHING", not "the panel's newest bar
    # is on the log" — the latter can never fire, because the sweep's last
    # window ends one bar short of the panel by construction. See
    # `panel_stall_row`: found by running the loop, not by the gate.
    if panel_has_stalled(sweep_len=len(sweep), already=len(already),
                         written=written):
        stall = panel_stall_row(
            newest_bar=max(b["ts"] for b in panel),
            newest_call_bar=sweep[-1]["as_of_bar"], recorded_at=now,
            panel_rows=len(panel),
            note=("the panel has gained no bar since the last run, so this "
                  "loop can emit no call; its producer "
                  "(runtime/cross_asset_panel.refresh) reported: "
                  + refresh_outcome(refreshed)))
        stall["panel_definition"] = DEFINITION
        stall["estimator_version"] = ESTIMATOR_VERSION
        from adaptive_apex.governance.locked_append import open_append
        with open_append(LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(_stamp(stall)) + "\n")
        print(f"  PANEL STALLED — panel ends {stall['panel_newest_bar']}, "
              f"newest emittable call {stall['newest_call_bar']}, nothing "
              f"new to emit; recorded as phase={PANEL_STALLED}")
    last = (sweep[-1]["as_of_bar"], sweep[-1]["declared_regime"]) if sweep \
        else None
    print(f"  historical sweep: {len(sweep)} calls ({written} newly "
          f"written), last {last}")

    # CL-973: the panel's bars before the sweep, labelled once and tagged by
    # §35 information set (see `back_label_rows`). Written after the sweep so
    # nothing about the sweep, its fit or its guard moves.
    labels = back_label_rows(panel, est, ps.parameters, recorded_at=now)
    have = back_labelled_bars(definition=DEFINITION,
                              version=ESTIMATOR_VERSION)
    new = [r for r in labels if r["as_of_bar"] not in have]
    if new:
        from adaptive_apex.governance.locked_append import open_append
        with open_append(LOG, "a", encoding="utf-8") as fh:
            for rec in new:
                fh.write(json.dumps(_stamp(rec)) + "\n")
                fh.flush()  # F98 / CL-336: one write call per record
    print(f"  back-label (CL-973): {len(labels)} bars "
          f"({sum(r['information_set'] == 'SMOOTHED' for r in labels)} "
          f"SMOOTHED), {len(new)} newly written")

    print(f"  now polling every {POLL_SECONDS}s for new panel bars\n")
    seen = len(panel)
    last_refusal = None
    while True:
        time.sleep(POLL_SECONDS)
        res = run_refresh(datetime.now(timezone.utc).date().isoformat())
        reason = None if res is None else (res.get("refused") or None)
        if res is None:
            reason = "refresh raised"
        if reason and reason != last_refusal:
            # One row per DISTINCT refusal, so a producer that cannot advance
            # is on the record without a row every fifteen minutes.
            from adaptive_apex.governance.locked_append import open_append
            with open_append(LOG, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(_stamp({
                    "recorded_at": datetime.now(timezone.utc).isoformat(),
                    "phase": PANEL_REFUSED, "panel_definition": DEFINITION,
                    "reason": reason})) + "\n")
        last_refusal = reason
        try:
            panel = load_panel()
        except Exception as exc:  # noqa: BLE001
            print(f"  panel reload failed: {type(exc).__name__}")
            continue
        if len(panel) <= seen:
            continue                       # nothing new; emit nothing
        seen = len(panel)
        w = panel[-WINDOW:]
        try:
            dist, note = est.estimate(w, computed_at=w[-1]["ts"])
        except Exception as exc:  # noqa: BLE001
            print(f"  estimate failed: {type(exc).__name__}")
            continue
        top = max(dist, key=dist.get)
        age = age + 1 if top == prev else 0
        prev = top
        margin = round(sorted(dist.values())[-1] - sorted(dist.values())[-2], 4)
        rec = {
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "as_of_bar": w[-1]["ts"], "declared_regime": top,
            "distribution": dist, "margin": margin, "note": note,
            "phase": "live", "panel_definition": DEFINITION,
            "estimator_version": ESTIMATOR_VERSION,
        }
        # CL-725: the refit route checks the new bar BEFORE it is answered,
        # on the same terms as the sweep, so a restart reproduces the chain.
        calls.append(rec)
        panel_by_ts = {r["ts"]: r for r in panel}
        models, refits = refit_route(models, calls, panel_by_ts)
        for ev in refits:
            print(f"  fragility refit (CL-725): {ev['states']} fitted to "
                  f"{ev['fit_end']}, effective {ev['effective_from']}")
        rec.update(fragility_fields(
            models, ts=w[-1]["ts"], state=top, margin=margin, age=age,
            row=w[-1], prior=w[-1 - RX.HORIZON_BARS]))
        from adaptive_apex.governance.locked_append import open_append
        with open_append(LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(_stamp(rec)) + "\n")
        print(f"  new bar {w[-1]['ts']}  ->  {top}")


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("cross_asset", __file__)
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("cross_asset")
    except Exception:
        pass
    raise SystemExit(main())
