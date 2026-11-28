"""F11 — re-measure the decay monitor and the forecaster, against the RIGHT bar.

**WHY THIS EXISTS (CL-04, CL-05).** Every figure the record carries for
`runtime/regime_exit.py` and `runtime/regime_forecast.py` — AUC 0.846 / 0.753
(addendum 88), accuracy -3.41% (addendum 88), Brier 0.2354 against 0.2858 and
"17.6% better than persistence" (addendum 82, R-EST-9's basis) — came from
research scripts that were never committed. None can be re-run. This gate
re-measures them from the modules' OWN code, on stores in this tree, so the
claims become checkable and the files can say what is actually true.

**THE QUESTION ADDENDUM 82 DID NOT ASK.** Its reference forecast was a POINT
MASS on the current state. A point mass is the worst possible probabilistic
reference: ANY forecast that moves some mass off the current state at the
climatological rate beats it on Brier without knowing anything about the bar
in front of it. The honest reference for a probabilistic forecast is
climatology (Murphy 1973; Wilks, ch. 9) — here, the state-conditional one:
the empirical P(state at t+H | state at t) counted on the fit window
(`MARKOV_H` below). A monitor earns its place only by beating THAT.

TWO WORLDS, BOTH FROM THIS TREE
================================
* **cross** — `artifacts/cross_asset_regime_calls.jsonl` (1,696 causal labels,
  the cross-asset estimator fitted on the first 60% of the panel and emitting
  on the rest) joined to `artifacts/cross_asset_panel.csv` for covariates and
  to the call's own `margin`. The panel addendum 88 fitted on.
* **single** — `regime_estimator.filtered_labels` (causal) on the daily series
  of the instruments in `SINGLE_UNIVERSE` that the cache holds; covariates are
  price-derived proxies named at `_single_covariates`. Addendum 82 used 23
  instruments; the cache holds 10 of any plausible list, stated.

Both split by CALENDAR DATE, 40 / 20 / 40: monitor and transition counts fitted
on the first slice, any haircut CHOSEN on the second, everything scored on the
third. Pooling instruments with a per-instrument split would let one
instrument's test year sit in another's fit slice.

TWO PLANTS, SAME PATH (R-24)
=============================
* RED — `shuffle`: the covariate vectors are permuted among observations, so
  the monitor has nothing to read. Its AUC must fall to ~0.5 and no monitor-
  driven forecast may beat `MARKOV_H` beyond its bootstrap interval.
* GREEN — `signal`: a synthetic three-state chain whose exit hazard IS a
  logistic function of one covariate. The same monitor, forecaster and scorer
  must find it: AUC well above 0.5 and a Brier gain over `MARKOV_H` whose
  interval excludes zero.
The plants differ from the real worlds only in the covariates' content; labels,
splits, the fit, the forecaster and the scorer are the same code path.

DETERMINISM
===========
No clock inside the measurement; the run day is an argument. Every random draw
comes from `random.Random(seed)` — never `hash()`, which Python salts per
process (the L09 harness learned that the hard way). Run it twice and diff.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import random
import sys
from typing import Dict, List, Mapping, Sequence

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime import regime_exit as RX  # noqa: E402
from adaptive_apex.runtime import regime_forecast as RF  # noqa: E402
from adaptive_apex.runtime.parameter_store import ParameterStore  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402

R24 = {
    "red": ["--plant shuffle: covariates permuted among observations; no "
            "state's AUC may exceed 0.5 + 2 Hanley-McNeil SE and no monitor-driven "
            "forecast may beat MARKOV_H with a bootstrap interval clear of 0"],
    "green": ["--plant signal: a three-state chain whose exit hazard is a "
              "logistic in one covariate; AUC must exceed 0.70 and the "
              "calibrated monitor forecast must beat MARKOV_H with its "
              "interval clear of 0"],
    "same_path": ("regime_exit.fit + ExitMonitor.assess + "
                  "RegimeForecaster.forecast + this file's scorer, on the same "
                  "40/20/40 calendar split; only the covariates' content "
                  "differs between plant, twin and the real worlds"),
    "seeds": {"fixed": [7, 11], "fresh": "the run day"},
}

H = RX.HORIZON_BARS
PANEL = REPO / "artifacts" / "cross_asset_panel.csv"
CALLS = REPO / "artifacts" / "cross_asset_regime_calls.jsonl"
CACHE = REPO / "data" / "cache"
OUT = REPO / "artifacts" / "mc_f11_regime_modules.json"

#: R1 — BASIS: chosen a priori, before any figure was read. BTC plus the
#: broad cross-asset ETFs addendum 82 describes ("BTC-USD and 22 ETFs"); only
#: those the cache holds are used and the count is printed.
SINGLE_UNIVERSE = ("BTC-USD_CC", "SPY_US", "QQQ_US", "EEM_US", "EFA_US",
                   "GLD_US", "SLV_US", "IEF_US", "USO_US", "VNQ_US", "IWM_US",
                   "TLT_US", "DIA_US", "XLE_US", "XLF_US", "XLK_US", "HYG_US",
                   "LQD_US", "XLU_US", "XLV_US", "XLY_US", "XLP_US", "XLI_US")

#: R1 — BASIS: chosen a priori. The haircut grid validation chooses from;
#: 0.0 is "base rate only" and 1.0 the raw monitor. Every grid point is a
#: counted look and the count is written into the result.
HAIRCUT_GRID = tuple(round(0.1 * i, 1) for i in range(11))

#: R1 — BASIS: chosen a priori. Block length for the paired bootstrap of the
#: Brier difference — the label is a 5-bar-ahead state, so neighbouring
#: scores share four of five bars; 20 bars spans four horizons.
BOOT_BLOCK = 20
BOOT_RESAMPLES = 2000

#: The parameter store requires a named decider for `effective_from`. Here the
#: date is the first validation bar by construction of the split.
DECIDED = {"decided_by": "mc_f11_regime_modules (measurement harness)",
           "decision_basis": "effective from the first bar after the fit "
                             "slice of a 40/20/40 calendar split"}


# ---------------------------------------------------------------- scoring --

# The estate's multi-category Brier and log score, reused rather than
# re-implemented (capability inventory, 2026-10-07: identical definitions).
from adaptive_apex.research.cell_prediction import brier, log_score  # noqa: E402,F401


def block_boot_ci(diffs: Sequence[float], seed: int) -> tuple:
    """Paired moving-block bootstrap 95% interval of mean(diffs)."""
    n = len(diffs)
    if n < BOOT_BLOCK * 2:
        return (None, None)
    rng = random.Random(seed)
    nb = math.ceil(n / BOOT_BLOCK)
    means = []
    for _ in range(BOOT_RESAMPLES):
        tot, k = 0.0, 0
        for _ in range(nb):
            s = rng.randrange(0, n - BOOT_BLOCK + 1)
            for v in diffs[s:s + BOOT_BLOCK]:
                tot += v
                k += 1
        means.append(tot / k)
    means.sort()
    return (means[int(0.025 * len(means))], means[int(0.975 * len(means)) - 1])


# ----------------------------------------------------------- observations --

def observations(series: Sequence[tuple], cov: Mapping[str, Mapping],
                 margin: Mapping[str, float], unit: str) -> List[dict]:
    """The module's own builder (`regime_exit.observations`), so the gate
    measures the labels the code builds rather than a private copy of them."""
    return RX.observations(series, cov, margins=margin, unit=unit,
                           horizon_bars=H)


def calendar_split(obs: Sequence[dict]) -> tuple:
    dates = sorted({o["ts"] for o in obs})
    a, b = dates[int(len(dates) * 0.4) - 1], dates[int(len(dates) * 0.6) - 1]
    return (a, b,
            [o for o in obs if o["ts"] <= a],
            [o for o in obs if a < o["ts"] <= b],
            [o for o in obs if o["ts"] > b])


# ----------------------------------------------------------------- worlds --

def world_cross() -> tuple:
    panel = {r["ts"]: {k: float(v) for k, v in r.items() if k != "ts"}
             for r in csv.DictReader(PANEL.open(encoding="utf-8"))}
    calls = sorted((json.loads(l) for l in CALLS.open(encoding="utf-8")),
                   key=lambda r: r["as_of_bar"])
    series = [(c["as_of_bar"], c["declared_regime"]) for c in calls]
    margin = {c["as_of_bar"]: float(c.get("margin", 0.0)) for c in calls}
    return {"cross": series}, panel, {"cross": margin}


def _load_closes(name: str) -> List[tuple]:
    p = CACHE / f"{name}_daily.csv"
    if not p.exists():
        return []
    out = []
    for r in csv.DictReader(p.open(encoding="utf-8")):
        try:
            v = float(r.get("value") or r.get("close") or r.get("adjusted_close"))
        except (TypeError, ValueError):
            continue
        if v > 0:
            out.append((r.get("date") or r.get("ts"), v))
    return sorted(out)


def _single_covariates(closes_by: Mapping[str, List[tuple]]) -> Dict[str, Dict]:
    """Per (unit, ts) price-derived proxies — named, because each is a proxy.

    vix          21-bar annualised realised vol (trailing, not implied)
    term_ratio   21-bar over 63-bar realised vol
    participation share of up days in the last 21 bars (the unit's own)
    rho_proxy    minus the cross-sectional stdev of same-day returns across
                 the units trading that day (one value per date, shared)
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


#: THE UNTOUCHED HOLDOUT, its rule fixed in code BEFORE it was first run
#: (2026-10-07). The ALIGNED composition was designed after both worlds'
#: test slices had been read, so those slices are spent for judging it. This
#: universe is chosen mechanically and was never looked at: every cached
#: `*_US_daily.csv` NOT in SINGLE_UNIVERSE with at least HOLDOUT_MIN_ROWS
#: rows, sorted by name, the first HOLDOUT_SIZE. R1 — BASIS: chosen a priori;
#: 12 units at 5,000+ rows each gives a test slice of the same order as the
#: single world's.
HOLDOUT_SIZE = 12
HOLDOUT_MIN_ROWS = 5000


def holdout_universe() -> tuple:
    taken = set(SINGLE_UNIVERSE)
    picked = []
    for p in sorted(CACHE.glob("*_US_daily.csv")):
        name = p.name[:-len("_daily.csv")]
        if name in taken:
            continue
        with p.open(encoding="utf-8") as fh:
            if sum(1 for _ in fh) - 1 < HOLDOUT_MIN_ROWS:
                continue
        picked.append(name)
        if len(picked) == HOLDOUT_SIZE:
            break
    return tuple(picked)


def world_single(universe: Sequence[str] = SINGLE_UNIVERSE) -> tuple:
    closes_by = {u: c for u in universe if (c := _load_closes(u))}
    cov = _single_covariates(closes_by)
    series = {}
    for u, cl in closes_by.items():
        lab = filtered_labels([{"ts": d, "close": v} for d, v in cl])
        series[u] = [(d, lab[d][0]) for d, _ in cl if d in lab]
    return series, cov, {u: {} for u in series}


# ---------------------------------------------------------------- measure --

def measure(series_by: Mapping[str, list], cov, margin_by, *, seed: int,
            plant: str = "") -> dict:
    keyed = isinstance(next(iter(cov)), tuple)
    obs = []
    for u, s in series_by.items():
        c = {d: cov[(u, d)] for (uu, d) in cov if uu == u} if keyed else cov
        obs.extend(observations(s, c, margin_by.get(u, {}), u))
    obs.sort(key=lambda o: (o["ts"], o["unit"]))

    if plant == "shuffle":
        rng = random.Random(seed)
        vecs = [{c: o[c] for c in RX.COVARIATES} for o in obs]
        rng.shuffle(vecs)
        for o, v in zip(obs, vecs):
            o.update(v)

    a, b, fit_o, val_o, test_o = calendar_split(obs)
    # A unit with fewer fit-slice labels than R-EST-5's floor cannot have a
    # transition matrix; it is EXCLUDED whole and named, never scored on a
    # matrix it does not have.
    excluded = sorted(u for u, s in series_by.items()
                      if sum(1 for d, _ in s if d <= a) < 250)
    if excluded:
        series_by = {u: s for u, s in series_by.items() if u not in excluded}
        fit_o, val_o, test_o = ([o for o in xs if o["unit"] not in excluded]
                                for xs in (fit_o, val_o, test_o))
    first_val = val_o[0]["ts"]

    mstore = ParameterStore()
    mstore.register(RX.fit(fit_o, fit_input_span_end=a, recorded_at=a,
                           effective_from=first_val, **DECIDED))
    monitor = RX.ExitMonitor(mstore)
    per_state = mstore.resolve(effective_at=first_val,
                               family=RX.FAMILY).parameters["per_state"]
    base = {s: e["base_rate"] for s, e in per_state.items()}

    fstores = {}
    for u, s in series_by.items():
        fs = {d: st for d, st in s if d <= a}
        st = ParameterStore()
        st.register(RF.fit(fs, fit_input_span_end=a, recorded_at=a,
                           effective_from=first_val, horizon_bars=H,
                           **DECIDED))
        fstores[u] = RF.RegimeForecaster(st)
    # The module's climatology baseline, fitted on the same slice.
    cstore = ParameterStore()
    cstore.register(RF.fit_climatology(
        {u: dict(s) for u, s in series_by.items()}, fit_input_span_end=a,
        recorded_at=a, effective_from=first_val, horizon_bars=H, **DECIDED))
    clim = RF.HorizonClimatology(cstore)
    aligned_fc = RF.AlignedForecaster(clim)
    states = sorted({o["state"] for o in obs} | {o["target"] for o in obs})

    def raw_p(o):
        return monitor.assess(state=o["state"], features=o,
                              computed_at=o["ts"]).probability

    for o in val_o + test_o:
        o["p_raw"] = raw_p(o)

    def fc(o, *, p, h, own_base):
        if p is None:
            return {o["state"]: 1.0}
        ea = RX.ExitAssessment(state=o["state"], probability=p, basis="MODEL",
                               horizon_bars=H)
        return fstores[o["unit"]].forecast(
            state=o["state"], computed_at=o["ts"], exit_assessment=ea,
            base_rate=base.get(o["state"]) if own_base else None,
            haircut=h).distribution

    # Validation chooses (h, base) — every grid point a counted look.
    looks, best = 0, None
    for own in (False, True):
        for h in HAIRCUT_GRID:
            looks += 1
            sc = sum(brier(fc(o, p=o["p_raw"], h=h, own_base=own),
                           o["target"], states) for o in val_o) / len(val_o)
            if best is None or sc < best[0] - 1e-12:
                best = (sc, h, own)

    # ALIGNED — the improvement this gate tests (pre-registered here, before
    # its test score was read): the SAME monitor code fitted on the
    # forecaster's OWN target, P(state at t+H differs), and the successor
    # mass spread by the H-step matrix's off-diagonal. The ruled composition
    # feeds P(ends WITHIN H) into a slot that means P(differs AT H); where
    # labels flicker and return, the two are far apart.
    astore = ParameterStore()
    astore.register(RX.fit(RX.aligned(fit_o), fit_input_span_end=a,
                           recorded_at=a, effective_from=first_val, **DECIDED))
    amon = RX.ExitMonitor(astore)
    a_base = {s_: e["base_rate"] for s_, e in astore.resolve(
        effective_at=first_val, family=RX.FAMILY).parameters["per_state"].items()}
    for o in val_o + test_o:
        o["p_al"] = amon.assess(state=o["state"], features=o,
                                computed_at=o["ts"]).probability

    def aligned(o, h):
        """`AlignedForecaster` itself; h != 1 shrinks toward the aligned
        monitor's own base rate first (the counted validation grid only)."""
        p = o["p_al"]
        if p is not None and h != 1.0:
            b0 = a_base.get(o["state"], p)
            p = max(0.0, min(1.0, b0 + h * (p - b0)))
        ea = None if p is None else RX.ExitAssessment(
            state=o["state"], probability=p, basis="MODEL", horizon_bars=H)
        return aligned_fc.forecast(state=o["state"], computed_at=o["ts"],
                                   exit_assessment=ea).distribution

    a_best = None
    for h in HAIRCUT_GRID:
        looks += 1
        sc = sum(brier(aligned(o, h), o["target"], states)
                 for o in val_o) / len(val_o)
        if a_best is None or sc < a_best[0] - 1e-12:
            a_best = (sc, h)

    variants = {
        "PERSIST": lambda o: {o["state"]: 1.0},
        "MARKOV_H": lambda o: clim.forecast(
            state=o["state"], computed_at=o["ts"]).distribution,
        "BASE_EXIT": lambda o: fc(o, p=base.get(o["state"]), h=1.0,
                                  own_base=False),
        "RAW": lambda o: fc(o, p=o["p_raw"], h=1.0, own_base=False),
        "RULED_0.5_DEFAULT": lambda o: fc(o, p=o["p_raw"], h=RF.HAIRCUT,
                                          own_base=False),
        "0.5_OWN_BASE": lambda o: fc(o, p=o["p_raw"], h=0.5, own_base=True),
        "VAL_CHOSEN": lambda o: fc(o, p=o["p_raw"], h=best[1],
                                   own_base=best[2]),
        "ALIGNED_RAW": lambda o: aligned(o, 1.0),
        "ALIGNED_VAL": lambda o: aligned(o, a_best[1]),
    }
    scores = {k: [] for k in variants}
    out = {}
    for name, f in variants.items():
        hits = turns = turn_hits = 0
        ll = 0.0
        for o in test_o:
            d = f(o)
            scores[name].append(brier(d, o["target"], states))
            ll += log_score(d, o["target"])
            ml = max(d, key=d.get)
            hits += ml == o["target"]
            if o["state"] != o["target"]:
                turns += 1
                turn_hits += ml == o["target"]
        out[name] = {"brier": sum(scores[name]) / len(test_o),
                     "log_score": ll / len(test_o),
                     "accuracy": hits / len(test_o),
                     "turn_accuracy": turn_hits / turns if turns else None}
    for name in variants:
        for ref in ("PERSIST", "MARKOV_H"):
            diffs = [x - y for x, y in zip(scores[name], scores[ref])]
            lo, hi = block_boot_ci(diffs, seed)
            out[name][f"vs_{ref}"] = {
                "skill": 1 - out[name]["brier"] / out[ref]["brier"],
                "diff_ci95": [lo, hi]}

    auc = {}
    for s in states:
        rows = [o for o in test_o if o["state"] == s and o["p_raw"] is not None]
        basis = per_state.get(s, {})
        auc[s] = {"n_test": len(rows),
                  "basis": "MODEL" if "weights" in basis else "BASE_RATE",
                  "auc": RX.auc([o["p_raw"] for o in rows],
                                [o["ends"] for o in rows])
                  if "weights" in basis else None,
                  "n_pos": sum(1 for o in rows if o["ends"]),
                  "n_neg": sum(1 for o in rows if not o["ends"]),
                  "test_exit_rate": (sum(o["ends"] for o in rows) / len(rows))
                  if rows else None,
                  "fit_base_rate": basis.get("base_rate")}
    return {"n": {"fit": len(fit_o), "val": len(val_o), "test": len(test_o),
                  "units": len(series_by)},
            "units_excluded_below_fit_floor": excluded,
            "units": sorted(series_by),
            "split": {"fit_end": a, "val_end": b},
            "val_chosen": {"haircut": best[1], "toward_own_base": best[2],
                           "aligned_haircut": a_best[1], "looks": looks},
            "auc": auc, "forecasts": out}


def world_signal(seed: int) -> tuple:
    """GREEN twin: exit hazard is a logistic in `vix`, by construction."""
    rng = random.Random(seed)
    names = ("A", "B", "C")
    series, cov, x, state, d0 = [], {}, 0.0, "A", 0
    for i in range(4000):
        ts = f"S{i:05d}"
        x = 0.9 * x + rng.gauss(0, 1)
        cov[ts] = {"vix": x, "term_ratio": rng.gauss(0, 1),
                   "participation": rng.gauss(0, 1), "rho_proxy": rng.gauss(0, 1)}
        series.append((ts, state))
        if rng.random() < 1 / (1 + math.exp(-(-3.5 + 1.2 * x))):
            state = rng.choice([n for n in names if n != state])
        d0 += 1
    return {"signal": series}, cov, {"signal": {}}


def auc_null_se(n_pos: int, n_neg: int) -> float:
    """Hanley & McNeil (1982) standard error of an AUC at the null, A = 0.5."""
    a = 0.5
    q1, q2 = a / (2 - a), 2 * a * a / (1 + a)
    return math.sqrt((a * (1 - a) + (n_pos - 1) * (q1 - a * a)
                      + (n_neg - 1) * (q2 - a * a)) / (n_pos * n_neg))


def verdicts(res: dict) -> dict:
    """The plants' verdicts.

    **CORRECTED BEFORE FIRST USE (2026-10-07, break test).** The RED plant
    first required every shuffled AUC inside 0.5 +/- 0.06. Run once, it
    "failed to alarm" on RISK_ON_TREND's 0.416 — an AUC BELOW chance, which
    is no signal, at n_neg = 59, where 0.06 is about 1.4 standard errors. The
    claim the plant tests is ONE-SIDED (the monitor finds nothing), so the
    bound is now one-sided at two Hanley-McNeil standard errors, sized to each
    state's own counts. Recorded rather than silently widened.
    """
    v = {}
    sh = res.get("cross_shuffle")
    if sh:
        over = [s for s, a in sh["auc"].items() if a["auc"] is not None
                and a["auc"] > 0.5 + 2 * auc_null_se(a["n_pos"], a["n_neg"])]
        beat = [k for k in ("RAW", "RULED_0.5_DEFAULT", "VAL_CHOSEN")
                if (sh["forecasts"][k]["vs_MARKOV_H"]["diff_ci95"][1] or 0) < 0]
        v["RED_shuffle"] = ("RED (alarm raised as required)"
                            if not over and not beat
                            else f"FAILED TO ALARM: above-null {over}, beat {beat}")
    sg = res.get("signal")
    if sg:
        aucs = [a["auc"] for a in sg["auc"].values() if a["auc"] is not None]
        hi = sg["forecasts"]["VAL_CHOSEN"]["vs_MARKOV_H"]["diff_ci95"][1]
        v["GREEN_signal"] = ("GREEN (found the planted signal)"
                             if aucs and min(aucs) > 0.70 and hi is not None
                             and hi < 0 else
                             f"MISSED: aucs {aucs}, ci_hi {hi}")
    v["plants_run"] = sum(1 for k in ("RED_shuffle", "GREEN_signal") if k in v)
    return v


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--run-on", required=True,
                    help="the run day, recorded; never read from the clock")
    ap.add_argument("--skip-single", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)

    res = {"run_on": a.run_on, "seed": a.seed, "horizon_bars": H}
    s, c, m = world_cross()
    res["cross"] = measure(s, c, m, seed=a.seed)
    res["cross_shuffle"] = measure(s, c, m, seed=a.seed, plant="shuffle")
    s, c, m = world_signal(a.seed)
    res["signal"] = measure(s, c, m, seed=a.seed)
    if not a.skip_single:
        s, c, m = world_single()
        res["single"] = measure(s, c, m, seed=a.seed)
        s, c, m = world_single(holdout_universe())
        res["holdout"] = measure(s, c, m, seed=a.seed)
    res["verdicts"] = verdicts(res)
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True),
                                   encoding="utf-8")
    for w in ("cross", "single", "holdout", "cross_shuffle", "signal"):
        if w not in res:
            continue
        r = res[w]
        print(f"\n== {w}  n={r['n']}  val chose {r['val_chosen']}")
        for st, x in r["auc"].items():
            print(f"   AUC {st:30s} {x}")
        for k, x in r["forecasts"].items():
            print(f"   {k:18s} brier {x['brier']:.4f} log {x['log_score']:.4f} "
                  f"acc {x['accuracy']:.4f} turn {x['turn_accuracy']} "
                  f"skill/P {x['vs_PERSIST']['skill']:+.3f} "
                  f"skill/M {x['vs_MARKOV_H']['skill']:+.3f} "
                  f"ciM {x['vs_MARKOV_H']['diff_ci95']}")
    print("\nVERDICTS", res["verdicts"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
