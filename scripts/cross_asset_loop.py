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

DETERMINISM
===========
The clock is read at the edge and threaded into the record, never inside a
decision.
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys
import time
from datetime import datetime, timezone

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from adaptive_apex.runtime import cross_asset_regime as C  # noqa: E402
from adaptive_apex.runtime import regime_exit as RX  # noqa: E402
from adaptive_apex.runtime import regime_forecast as RF  # noqa: E402
from adaptive_apex.runtime.parameter_store import ParameterStore  # noqa: E402

PANEL = REPO / "artifacts" / "cross_asset_panel.csv"
LOG = REPO / "artifacts" / "cross_asset_regime_calls.jsonl"
POLL_SECONDS = 900          # 15 minutes; the panel changes once a day
WINDOW = 300

#: Share of the held-out calls the decay monitor is fitted on before it is
#: allowed to speak. R1 — BASIS: chosen a priori, and the same 40% the F11
#: gate measured on, so the forward record continues that measurement rather
#: than starting a differently-cut one.
FRAGILITY_FIT_SHARE = 0.4


def fragility_models(calls, panel_by_ts):
    """Fit the monitor, the aligned monitor and the climatology on the first
    `FRAGILITY_FIT_SHARE` of `calls` ([{"as_of_bar", "declared_regime",
    "margin"}], oldest first). Returns None, with the reason, where the fit
    floor is not met — a recorder that cannot fit records nothing rather than
    a number with no model behind it."""
    series = [(c["as_of_bar"], c["declared_regime"]) for c in calls]
    margins = {c["as_of_bar"]: float(c.get("margin", 0.0)) for c in calls}
    cut = int(len(series) * FRAGILITY_FIT_SHARE)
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
    return {"monitor": RX.ExitMonitor(mon), "aligned": RX.ExitMonitor(amon),
            "climatology": clim, "candidate": RF.AlignedForecaster(clim),
            "effective_from": eff, "fit_end": fit_end}, ""


def fragility_fields(models, *, ts: str, state: str, margin: float, age: int,
                     row, prior) -> dict:
    """The recorded fields for one call. Empty before the models exist."""
    if models is None or ts < models["effective_from"]:
        return {}
    feats = RX.features_from(row, age=age, margin=margin, prior=prior)
    ex = models["monitor"].assess(state=state, features=feats, computed_at=ts)
    al = models["aligned"].assess(state=state, features=feats, computed_at=ts)
    cl = models["climatology"].forecast(state=state, computed_at=ts)
    ca = models["candidate"].forecast(state=state, computed_at=ts,
                                      exit_assessment=al)
    return {
        "fragility": {"p_exit_within_5": ex.probability, "basis": ex.basis,
                      "model_version": models["monitor"].model_version},
        "forecast_5": {"climatology": cl.distribution,
                       "candidate": ca.distribution,
                       "candidate_basis": ca.basis,
                       "candidate_version": RF.ALIGNED_VERSION,
                       "note": "recorded, not acted on; candidate is not "
                               "the ruled forecaster (R-EST-9)"},
    }


def score_recorded_calls(rows) -> dict:
    """Forward score of every recorded call whose outcome has arrived.

    Reads only rows that CARRY the fields, so a call recorded before the
    recorder existed is never scored retroactively against a model that was
    fitted after it. Duplicate bars (a restarted loop re-writes its sweep)
    are collapsed to the last row per bar.
    """
    by_bar = {}
    for r in rows:
        by_bar[r["as_of_bar"]] = r
    bars = sorted(by_bar)
    H = RX.HORIZON_BARS
    p, ends, fc, clim, actual = [], [], {}, {}, {}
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
        fc[b] = RF.Forecast(distribution=r["forecast_5"]["candidate"],
                            from_state=st, horizon_bars=H, basis="RECORDED")
        clim[b] = RF.Forecast(distribution=r["forecast_5"]["climatology"],
                              from_state=st, horizon_bars=H, basis="RECORDED")
        actual[b] = later[-1]
    return {"n_scored": len(actual), "monitor_auc": RX.auc(p, ends),
            "monitor_n": len(p),
            "candidate": RF.score_probabilistic(
                fc, actual, references={"climatology": clim}) if actual else
            {"n": 0}}


def load_panel():
    rows = list(csv.DictReader(PANEL.open(encoding="utf-8")))
    return [{k: (v if k == "ts" else float(v)) for k, v in r.items()}
            for r in rows]


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if "--score" in argv:
        rows = [json.loads(l) for l in LOG.open(encoding="utf-8")] \
            if LOG.exists() else []
        print(json.dumps(score_recorded_calls(rows), indent=1, sort_keys=True))
        return 0
    panel = load_panel()
    cut = int(len(panel) * 0.6)
    end = panel[cut - 1]["ts"]
    ps = C.fit({r["ts"]: r for r in panel[:cut]}, fit_input_span_end=end,
               recorded_at=end, effective_from=panel[cut]["ts"],
               decided_by="cross-asset loop 2026-08-26",
               decision_basis="fitted on the first 60% of the panel; the "
                              "remainder is held out and emitted on")
    store = ParameterStore()
    store.register(ps)
    est = C.CrossAssetEstimator(store)
    print(f"  panel {len(panel)} rows, fitted to {end}, emitting from "
          f"{panel[cut]['ts']}")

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
            "participation_source": "breadth-804" if w[-1]["ts"] >= "2010-01-05"
                                    else "etf-15-fallback",
        })
    panel_by_ts = {r["ts"]: r for r in panel}
    pos = {r["ts"]: i for i, r in enumerate(panel)}
    models, why = fragility_models(sweep, panel_by_ts)
    if models is None:
        print(f"  fragility recorder: {why}")
    else:
        print(f"  fragility recorder: fitted to {models['fit_end']}, "
              f"recording from {models['effective_from']}")
    age, prev = 0, None
    with LOG.open("a", encoding="utf-8") as fh:
        for rec in sweep:
            age = age + 1 if rec["declared_regime"] == prev else 0
            prev = rec["declared_regime"]
            i = pos[rec["as_of_bar"]]
            rec.update(fragility_fields(
                models, ts=rec["as_of_bar"], state=rec["declared_regime"],
                margin=rec["margin"], age=age, row=panel[i],
                prior=panel[i - RX.HORIZON_BARS] if i >= RX.HORIZON_BARS
                else None))
            fh.write(json.dumps(rec) + "\n")
    written = len(sweep)
    last = (sweep[-1]["as_of_bar"], sweep[-1]["declared_regime"]) if sweep \
        else None
    print(f"  historical sweep: {written} calls, last {last}")

    print(f"  now polling every {POLL_SECONDS}s for new panel bars\n")
    seen = len(panel)
    while True:
        time.sleep(POLL_SECONDS)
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
            "phase": "live",
        }
        rec.update(fragility_fields(
            models, ts=w[-1]["ts"], state=top, margin=margin, age=age,
            row=w[-1], prior=w[-1 - RX.HORIZON_BARS]))
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(f"  new bar {w[-1]['ts']}  ->  {top}")


if __name__ == "__main__":
    raise SystemExit(main())
