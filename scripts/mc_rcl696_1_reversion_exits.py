r"""R-CL696-1 step 4 gate: does any exit help the reversion rules on held-out equities, and can the check see one that does?

F175 / CL-696 (session A4, 2026-12-21). Pre-registered in `research/R-CL696-1-reversion-exits-four-steps.md` section 4
(d19123d4) BEFORE this file existed; committed alone after it and run once as committed.

    py -3.14 scripts/mc_rcl696_1_reversion_exits.py [--record artifacts/mc_rcl696_1_reversion_exits/run_2026-12-21.json]

Reuses `research/cl696/step1_breaks.py` (and through it `scripts/measure_cl696_reversion_exits.py`) unchanged: the
rule replay, the arms, the evaluation and the half-life fit. Writes only with --record, through
`gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import random
import statistics as st
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

_spec = importlib.util.spec_from_file_location("_cl696_s1", REPO / "research" / "cl696" / "step1_breaks.py")
S1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S1)
X, M, rs = S1.X, S1.M, S1.rs
from adaptive_apex.governance.live_root import live_root        # noqa: E402

R24 = {
    "red": ["plant world (OU reversion with 60-bar downtrend regimes at rate 1/300): the time exit at N raises "
            "stretch_reversion's median Sharpe in both halves at both seeds, so the check can see an exit that helps"],
    "green": ["green twin (the same generator with no trend regimes): reported; decision world (held-out equities, "
              "index 1 mod 4): no arm above zero in both halves for any family, for CONFIRM O1"],
    "same_path": ("every world runs the SAME rule replay, arms and evaluation (research/cl696/step1_breaks.py over "
                  "scripts/measure_cl696_reversion_exits.py); worlds differ only in the series fed to them"),
    "seeds": {"fixed": [696], "fresh": [6960]},
}

ARMS = ("time_N", "time_2N", "stop", "hl1", "hl3")
N_SYN, BARS = 200, 2000
SD, HALF_LIFE, TREND_P, TREND_BARS, TREND_DRIFT = 0.015, 5.0, 1 / 300, 60, -0.005


def arm_paths(series, fam):
    params = rs.GRIDS[fam][1]
    L = params[X.LOOK[fam]]
    base = X.base_path(series, fam, params)
    half = len(series) // 2
    hl = [S1.half_life(series, L, half, len(series)), S1.half_life(series, L, 0, half)]
    out = {"base": [base, base]}
    for v in ("time_N", "time_2N", "stop"):
        p = X.variant_path(series, base, L, v)
        out[v] = [p, p]
    for name, mult in (("hl1", 1), ("hl3", 3)):
        out[name] = [base if h is None else S1.capped_path(base, max(1, math.ceil(mult * h))) for h in hl]
    return out, half


def cell_reads(series, fam, cost):
    paths, half = arm_paths(series, fam)
    spans = ((0, half), (half, len(series)))
    return {a: [X.evaluate(series, paths[a][k], cost, lo, hi) for k, (lo, hi) in enumerate(spans)]
            for a in ("base",) + ARMS}


def summarise(cells, arms):
    out = {}
    for h in (0, 1):
        ok = [c for c in cells if c["base"][h]["trades"] >= S1.MIN_TRADES]
        for a in arms:
            d = [c[a][h]["sharpe"] - c["base"][h]["sharpe"] for c in ok]
            out[f"{a}|h{h}"] = {"cells": len(ok), "median_dsharpe": round(st.median(d), 4) if d else None,
                                "share_better": round(sum(x > 0 for x in d) / len(d), 3) if d else None}
    return out


def synthetic(rng, trends):
    lam = math.log(2) / HALF_LIFE
    lvl, x, left, out = 0.0, 0.0, 0, []
    d0 = date(2000, 1, 3)
    for i in range(BARS):
        if trends:
            if left == 0 and rng.random() < TREND_P:
                left = TREND_BARS
            if left:
                lvl += TREND_DRIFT
                left -= 1
        x = x - lam * (x - lvl) + rng.gauss(0.0, SD)
        out.append(((d0 + timedelta(days=i)).isoformat(), 100.0 * math.exp(x)))
    return out


def synthetic_world(seed, trends):
    rng = random.Random(f"{seed}-{'plant' if trends else 'green'}")
    cost = M.SIDE_COST_BY_CLASS["equity"]
    cells = [cell_reads(synthetic(rng, trends), "stretch_reversion", cost) for _ in range(N_SYN)]
    return summarise(cells, ("time_N",))


def decision_world():
    cache = M.CACHE
    cost = M.SIDE_COST_BY_CLASS["equity"]
    by_fam = {f: [] for f in X.FAMILIES}
    n = 0
    for path in sorted(cache.glob("*_US_daily.csv"))[1::4]:
        sym, venue = path.name[:-len("_daily.csv")].rsplit("_", 1)
        try:
            series, _ = M._clean_series(M._series(f"{sym}.{venue}"))
        except (OSError, ValueError):
            continue
        if len(series) < X.MIN_BARS:
            continue
        n += 1
        for fam in X.FAMILIES:
            by_fam[fam].append(cell_reads(series, fam, cost))
    return n, {f: summarise(c, ARMS) for f, c in by_fam.items()}


def verdict(plant, decision):
    held = all(plant[s][f"time_N|h{h}"]["median_dsharpe"] is not None
               and plant[s][f"time_N|h{h}"]["median_dsharpe"] > 0 for s in plant for h in (0, 1))
    if not held:
        return "PLANT FAILED: no verdict", []
    winners = [(f, a) for f, t in decision.items() for a in ARMS
               if all(t[f"{a}|h{h}"]["median_dsharpe"] is not None and t[f"{a}|h{h}"]["median_dsharpe"] > 0
                      for h in (0, 1))]
    if winners:
        return "DO NOT CONFIRM: an arm helps in both halves; to Hussain with the table", winners
    return "CONFIRM O1", []


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record")
    a = ap.parse_args()
    X._point_live(live_root(REPO))
    seeds = R24["seeds"]["fixed"] + R24["seeds"]["fresh"]
    plant = {str(s): synthetic_world(s, True) for s in seeds}
    green = {str(s): synthetic_world(s, False) for s in seeds}
    n, decision = decision_world()
    v, winners = verdict(plant, decision)
    out = {"gate": "scripts/mc_rcl696_1_reversion_exits.py", "prereg": "d19123d4", "R24": R24,
           "plant": plant, "green_twin": green, "decision_instruments": n, "decision": decision,
           "verdict": v, "winners": winners}
    text = json.dumps(out, indent=1)
    print(text)
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.record)


if __name__ == "__main__":
    main()
