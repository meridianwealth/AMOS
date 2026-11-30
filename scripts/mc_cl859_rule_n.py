"""MC gate for R-CL859-1 (F158-VRP-PATH-CACHE-KEY / CL-859): which paired-interval reading of the CL-655 gate's
D2-or-D1 decision to adopt, I-r, I+r, I-m or I+m, against designs far from and near CL-655's 0.10 line, quiet and
under load.

    py -3.14 scripts/mc_cl859_rule_n.py --seed N [--runs 20] [--burners 24] [--out]

Pre-registered in research/R-CL859-1-interval-rule-four-steps.md section 4 (committed with this file, before it
ran). Re-committed ALONE after it, with this docstring line only (no logic change), so ask_readiness G1 reads the
order; run 2 is scored against both runs by the dated note under section 4. This gate MEASURES wall time on purpose (it is a gate about timing), reads no store, and prints JSON; exit 0
when the run is valid, the plant fired and at least one option meets every bar, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import random
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_cl655_vrp_path_key as gate  # noqa: E402

R24 = {
    "red": ["point rule P (as built: best-of-15, two sequential blocks, ratio < 0.10): it must pick D2 at least "
            "once in the 120 runs (K0); the record saw 10 in 120"],
    "green": ["each option I-r, I+r, I-m, I+m: D2 picked 0 times and the +20% design 0 times, quiet and loaded "
              "(K1, K3); the cheapest option meeting every bar is adopted"],
    "negative": "the cheap design (shipped against itself): K2, an adopted option picks it in every quiet run",
    "same_path": "every option times the same `walk` over `r_vrp_timing` on the same seeded world as the CL-655 gate",
    "seeds": {"fixed": [655, 20261111], "fresh": "the run day, as --seed"},
}
LINE = 0.10
EXACT = ["D1_shipped", "D2"]
OPTIONS = {"I-r": (15, 1), "I+r": (31, 1), "I-m": (15, 3), "I+m": (31, 3)}     # (pairs, best-of a leg)
WALKS = {k: 2 * n * m for k, (n, m) in OPTIONS.items()}
DESIGNS = ("D2", "cheap", "f05", "f20")
FRACTION = {"cheap": 0.0, "f05": 0.05, "f20": 0.20}
SPIN_UNIT = 200_000


def _burn(stop):
    x = 0
    while not stop.is_set():
        for i in range(100000):
            x += i * i


def _spin(iters):
    x = 0
    for i in range(iters):
        x += i
    return x


def _spin_rate():
    """Iterations of `_spin` a second, best of 3 (Chen and Revels: the minimum time is one design's own)."""
    best = None
    for _ in range(3):
        t = time.perf_counter()
        _spin(SPIN_UNIT)
        dt = time.perf_counter() - t
        best = dt if best is None else min(best, dt)
    return SPIN_UNIT / best


def paired(seed, design, pairs, best_of, order_rng):
    """Sorted per-pair ratios (t_other - t_shipped) / t_shipped. Each leg is the best of `best_of` back-to-back walks;
    which leg goes first in a pair is drawn from `order_rng` (seeded, S8). `design` D2 is the CL-655 D2 path on its
    own cache; the others are the shipped walk plus a busy-wait of FRACTION[design] of the shipped walk's best time,
    in loop iterations calibrated at the start of the call, so it costs CPU as the walk does."""
    rng = random.Random(seed)
    dates = gate._dates(1733)
    vix = gate._vix(rng, dates)
    s = gate._series(rng, dates, 0.012)
    with gate._store(vix):
        other_fn = gate.d2_content({}) if design == "D2" else gate.SHIPPED_PATH
        for fn in (gate.SHIPPED_PATH, other_fn):               # warm both
            with gate._patched(fn):
                gate.walk(s)
        iters = 0
        if design != "D2":
            with gate._patched(gate.SHIPPED_PATH):
                t_best = None
                for _ in range(5):
                    t0 = time.perf_counter()
                    gate.walk(s)
                    dt = time.perf_counter() - t0
                    t_best = dt if t_best is None else min(t_best, dt)
            iters = int(round(FRACTION[design] * t_best * _spin_rate()))

        def leg(name):
            best = None
            with gate._patched(gate.SHIPPED_PATH if name == "shipped" else other_fn):
                for _ in range(best_of):
                    t0 = time.perf_counter()
                    gate.walk(s)
                    if name == "other" and iters:
                        _spin(iters)
                    dt = time.perf_counter() - t0
                    best = dt if best is None else min(best, dt)
            return best

        ratios = []
        for _ in range(pairs):
            order = ("shipped", "other") if order_rng.random() < 0.5 else ("other", "shipped")
            t = {name: leg(name) for name in order}
            ratios.append((t["other"] - t["shipped"]) / t["shipped"])
    return sorted(ratios)


def one_run(seed, run_index):
    sh = gate._walk_cost(None, seed)
    d2 = gate._walk_cost(gate.d2_content, seed)
    point = (d2 - sh) / sh
    out = {"point": point, "point_pick": "D2" if point < LINE else "D1_shipped", "options": {}}
    for opt, (n, m) in OPTIONS.items():
        per = {}
        for design in DESIGNS:
            order_rng = random.Random(f"{seed}-{run_index}-{opt}-{design}")
            r = paired(seed, design, n, m, order_rng)
            iv = gate.median_interval(r)
            per[design] = {"interval": iv, "median": statistics.median(r), "pick": gate.decide(EXACT, 0, iv)}
        out["options"][opt] = per
    return out


def state(seeds, runs):
    return [one_run(s, k) for s in seeds for k in range(runs)]


def _count(rows, opt, design):
    return sum(r["options"][opt][design]["pick"] == "D2" for r in rows)


def _summary(rows, opt, design):
    up = [r["options"][opt][design]["interval"][1] for r in rows]
    w = [r["options"][opt][design]["interval"][1] - r["options"][opt][design]["interval"][0] for r in rows]
    md = [r["options"][opt][design]["median"] for r in rows]
    return {"D2_picks": _count(rows, opt, design), "upper_min": round(min(up), 3), "upper_max": round(max(up), 3),
            "width_median": round(statistics.median(w), 3), "median_of_medians": round(statistics.median(md), 3)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True, help="the fresh seed (the run day)")
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--burners", type=int, default=24)
    ap.add_argument("--out", action="store_true")
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [a.seed]
    started = time.perf_counter()
    quiet = state(seeds, a.runs)
    stop = mp.Event()
    procs = [mp.Process(target=_burn, args=(stop,)) for _ in range(a.burners)]
    for p in procs:
        p.start()
    time.sleep(1)
    try:
        loaded = state(seeds, a.runs)
    finally:
        stop.set()
        for p in procs:
            p.join()
    n = a.runs * len(seeds)
    summ = {st: {opt: {d: _summary(rows, opt, d) for d in DESIGNS} for opt in OPTIONS}
            for st, rows in (("quiet", quiet), ("loaded", loaded))}
    q = summ["quiet"]
    # V1, validity: the constructed designs cost what they were built to cost, read on the quiet I+m medians
    valid = {"f05": 0.03 <= q["I+m"]["f05"]["median_of_medians"] <= 0.08,
             "f20": 0.15 <= q["I+m"]["f20"]["median_of_medians"] <= 0.25}
    k0 = sum(r["point_pick"] == "D2" for r in quiet + loaded)
    bars = {}
    for opt in OPTIONS:
        bars[opt] = {
            "K1": summ["quiet"][opt]["D2"]["D2_picks"] == 0 and summ["loaded"][opt]["D2"]["D2_picks"] == 0,
            "K2": summ["quiet"][opt]["cheap"]["D2_picks"] == n,
            "K3": summ["quiet"][opt]["f20"]["D2_picks"] == 0 and summ["loaded"][opt]["f20"]["D2_picks"] == 0,
        }
    passing = [opt for opt in sorted(OPTIONS, key=WALKS.get) if all(bars[opt].values())]
    adopted = passing[0] if (all(valid.values()) and passing) else None
    report = {
        "prereg": "research/R-CL859-1-interval-rule-four-steps.md section 4", "seeds": seeds,
        "runs_per_seed": a.runs, "runs_per_state": n, "burners": a.burners, "cpus": os.cpu_count(),
        "walks_per_call": WALKS, "valid_V1": valid, "K0_point_D2_picks_of_" + str(2 * n): k0,
        "bars": bars, "passing_cheapest_first": passing, "adopted": adopted, "summary": summ,
        "point": {"quiet": sorted(round(r["point"], 3) for r in quiet),
                  "loaded": sorted(round(r["point"], 3) for r in loaded)},
        "elapsed_s": round(time.perf_counter() - started, 1),
    }
    report["gate"] = "GREEN" if (all(valid.values()) and k0 >= 1 and adopted) else "RED"
    text = json.dumps(report, indent=1, sort_keys=True)
    print(text)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, os.path.join(REPO, "artifacts", "mc_cl859_rule_n", f"gate_seed{a.seed}.json"))
    return 0 if report["gate"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
