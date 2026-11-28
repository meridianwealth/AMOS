"""MC gate — F176 / CL-697: the per-fold refit reading ON THE SHIPPED PATH.
Session A3, 2026-11-16.

    py -3.14 scripts/mc_cl697_fold_refit.py                    # fixed seed
    py -3.14 scripts/mc_cl697_fold_refit.py --seed 20261117    # fresh seed
    py -3.14 scripts/mc_cl697_fold_refit.py --plant-peek-fold  # must go RED
    py -3.14 scripts/mc_cl697_fold_refit.py --quick            # smoke

WHY THIS GATE EXISTS. The ruling (f5c169cc) stood on
`scripts/mc_cl697_sample_size_basket.py`, whose selection is the argmax of K
variants INSIDE a cell, every cell judged. The live judge differs twice: it
reads the STATION (no argmax), and a cell reaches the judge only after the
toll gate and the screen have read the WHOLE development span. A fold's test
span lies inside that span, so the outer selection may still bias the fold
reads even with every step re-fit per fold. This gate measures it on the
code that ships: `station_doors.build`, `fold_refit.capture_per_trip`,
`fold_refit.screen`, `fold_refit.refit_reading`, and the door's own
`deflated_sharpe.minimum_track_record_length`.

PRE-REGISTRATION — FIXED BEFORE THE FIRST RUN (sha256 in the note)
=================================================================
WORLDS (all a priori). T = 4,032 daily bars (half live-review's 8,064, for
run time; the fold arithmetic scales), log returns sigma 0.01 with Student-t(5)
shocks, AR(1) coefficient phi: 0 (NULL) or 0.04 (EDGE: momentum earns).
Labels alternate two states every 25 bars (the pilot's two-regime condition
is not modelled; the pilot is not re-fit, `fold_refit`'s docstring). Rule:
long-only momentum, position 1 where close > close N bars back; grid N in
{3, 10, 20, 40, 60}; the screen's and toll gate's CANDIDATE is N = 20. Round-
trip cost 0.001, toll multiple 1.0. Purge = embargo = `fold_refit.max_hold_bars`
over the development span, as the judge sets them.
PIPELINE. A cell reaches the judge only if, on the FULL development span:
window feasible (100 bars, a priori), toll capture >= cost, and the screen
present. Only those cells are scored.
READINGS. H: holdout only (today's door). WFR: `refit_reading` with the
selector re-asked on each fold's training dates (the shipped selector's
logic). Door: pass iff MinTRL at 95% (Sharpe > 0) <= observations, exactly
as `judge_survivor` computes it.
MEASURES. Null false pass among judge-reaching null cells, per reading;
true pass among judge-reaching EDGE cells, per reading.
DECISION RULE.
  G1  GREEN only if WFR's null false pass lies inside the binomial 99% band
      of 0.05 at its judge-reaching null count (the research MC's D1).
  G2  H's null false pass inside the same band (the harness is calibrated).
  G3  reported, not graded: WFR true pass against H true pass.
  A G1 breach UNPLANTED is the finding that the outer selection leaks into
  the folds; it is reported as such and the gate exits 1.
PLANT (R24). --plant-peek-fold: each fold's selector is also handed its own
test span (the research MC's --plant-leak-fold on this path) -> G1 must
breach -> RED. WFN (the folds read with the development merge and the
full-development selection, nothing re-fit) is computed every run and
REPORTED, never graded.
CORRECTED AFTER THE --quick SMOKE, BEFORE ANY FULL RUN (construction only;
G1-G3 unchanged): phi EDGE 0.04 -> 0.08 (0.04 gave 7% power on both
readings, so G3 said nothing); the plant was the WFN reading, which is now
reported every run instead, because on this path the outer selection is a
weak one (about 29% of null cells reach the judge) and a plant must be a
fault the gate is built to catch, which a fold reading its own test span is.
Deterministic: seeded numpy Generator; no clock.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys

import numpy as np
from scipy.stats import binom

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import fold_refit as fr  # noqa: E402
from adaptive_apex.research import station_doors as sd  # noqa: E402
from adaptive_apex.research.deflated_sharpe import (  # noqa: E402
    minimum_track_record_length)
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["--plant-peek-fold: each fold's selector also reads its own test span; WFR null false pass leaves the 99% band -> RED"],
    "green": ["unplanted: WFR and H null false pass inside the 99% binomial band of 0.05 among judge-reaching cells; exit 0"],
    "same_path": "station_doors.build, fold_refit, deflated_sharpe.minimum_track_record_length: the judge's own code",
    "seeds": {"fixed": [20261116], "fresh": "--seed <run day> on demand"},
}

T = 4032
WARMUP = 61
GRID = [{"N": n} for n in (3, 10, 20, 40, 60)]
CAND = {"N": 20}
COST = 0.001
TOLL = 1.0
NEED = 100
PHI_EDGE = 0.08
OUT = os.path.join("artifacts", "mc_cl697_fold_refit.json")


def rule(series, i, params, pos):
    n = params["N"]
    if i < n:
        return 0
    return 1 if series[i][1] > series[i - n][1] else 0


D0 = dt.date(2000, 1, 3)
DATES = [(D0 + dt.timedelta(days=k)).isoformat() for k in range(T)]
LABELS = {d: ("calm" if k % 50 < 25 else "storm") for k, d in enumerate(DATES)}


def world(rng, phi):
    e = rng.standard_t(5, size=T) * 0.01 / math.sqrt(5 / 3)
    r = np.empty(T)
    prev = 0.0
    for k in range(T):
        prev = phi * prev + e[k]
        r[k] = prev
    px = 100.0 * np.exp(np.cumsum(r))
    return [(DATES[k], float(px[k])) for k in range(T)]


def sharpe(xs):
    m = sum(xs) / len(xs)
    v = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return m / math.sqrt(v) if v > 0 else 0.0


def moments(xs):
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / n
    if v == 0:
        return 0.0, 3.0
    sdv = math.sqrt(v)
    return (sum((x - m) ** 3 for x in xs) / n / sdv ** 3,
            sum((x - m) ** 4 for x in xs) / n / sdv ** 4)


def door(xs):
    if len(xs) < 3:
        return False
    s = sharpe(xs)
    if s <= 0:
        return False
    sk, ku = moments(xs)
    try:
        mtrl = minimum_track_record_length(sharpe=s, threshold=0.0,
                                           skewness=sk, kurtosis=ku)
    except Exception:  # noqa: BLE001
        return False
    return len(xs) >= mtrl


def selector(series, posmap, iidx, trips_bar):
    def sel(train_dates):
        if NEED > len(train_dates):
            return False, "infeasible"
        cap = fr.capture_per_trip(series, posmap, iidx, train_dates,
                                  warmup=WARMUP, trips_per_bar=trips_bar)
        if cap < TOLL * COST:
            return False, "toll"
        if not fr.screen(series, posmap, iidx, train_dates,
                         warmup=WARMUP).present:
            return False, "screen"
        return True, ""
    return sel


def one_cell(rng, phi, plant_peek):
    series = world(rng, phi)
    pos, posmap, flips = 0, {}, 0
    for i in range(WARMUP, len(series)):
        nxt = rule(series, i, CAND, pos)
        flips += nxt != pos
        pos = nxt
        posmap[i] = pos
    trips_bar = flips / len(posmap) or 0.02
    iidx = {d: i for i, (d, _) in enumerate(series)}
    sb = sd.build(series, rule, GRID, cost=COST, labels=LABELS, warmup=WARMUP)
    dates = [d for d, _ in sb.dated]
    dev_dates = dates[:sb.dev_n]
    sel = selector(series, posmap, iidx, trips_bar)
    ok, _ = sel(dev_dates)
    if not ok:
        return None
    held = [r for _, r in sb.dated[sb.dev_n:]]
    dev_raw = sum(1 for d in sb.station.dates if d <= dev_dates[-1])
    hold = fr.max_hold_bars(sb.positions, dev_raw)
    # WFN, reported every run and never graded: the same folds read with
    # the development merge and the full-development selection — nothing
    # re-fit (the research MC's break, on this path).
    net = [r for _, r in sb.dated]
    window = sb.dev_n // (fr.STEPS + 1)
    oos = []
    for i in range(fr.STEPS):
        split = window * (i + 1)
        oos.extend(net[split + hold:min(split + hold + window, sb.dev_n)])
    wfn = oos + held
    use = sel
    if plant_peek:
        # the PLANT: a fold's selection also reads its own test span
        def use(train_dates):
            k = len(train_dates) + 2 * hold
            return sel(list(train_dates) + dates[k:k + window])
    rr = fr.refit_reading(sb, use, purge=hold, embargo=hold)
    return door(held), door(list(rr.returns)), door(wfn)


def band(n, p=0.05):
    lo, hi = binom.ppf(0.005, n, p), binom.ppf(0.995, n, p)
    return lo / n, hi / n


def run(seed, n_null, n_edge, plant_peek):
    rng = np.random.default_rng(seed)
    res = {}
    for name, phi, n in (("null", 0.0, n_null), ("edge", PHI_EDGE, n_edge)):
        h = w = x = reached = 0
        for _ in range(n):
            out = one_cell(rng, phi, plant_peek)
            if out is None:
                continue
            reached += 1
            h += out[0]
            w += out[1]
            x += out[2]
        res[name] = {"cells": n, "reached_judge": reached,
                     "H_pass": h / max(reached, 1),
                     "WFR_pass": w / max(reached, 1),
                     "WFN_pass_reported": x / max(reached, 1)}
    nn = res["null"]["reached_judge"]
    lo, hi = band(nn)
    res["band99"] = [float(lo), float(hi)]
    res["G1_wfr_in_band"] = bool(lo <= res["null"]["WFR_pass"] <= hi)
    res["G2_h_in_band"] = bool(lo <= res["null"]["H_pass"] <= hi)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261116)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plant-peek-fold", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    n_null, n_edge = (300, 100) if a.quick else (6000, 1500)
    res = run(a.seed, n_null, n_edge, a.plant_peek_fold)
    res.update({"seed": a.seed, "plant_peek_fold": a.plant_peek_fold, "quick": a.quick,
                "R24": R24})
    breach = not (res["G1_wfr_in_band"] and res["G2_h_in_band"])
    res["verdict"] = "RED" if breach else "GREEN"
    text = json.dumps(res, indent=2, sort_keys=True)
    print(text)
    out = a.out or (OUT if (a.seed == 20261116 and not a.plant_peek_fold
                            and not a.quick) else None)
    if out:
        write_record(text + "\n", os.path.join(REPO, out)
                     if not os.path.isabs(out) else out)
    return 1 if breach else 0


if __name__ == "__main__":
    sys.exit(main())
