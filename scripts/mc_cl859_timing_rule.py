"""MC gate for CL-859 (F158-VRP-PATH-CACHE-KEY): the CL-655 gate's D2-or-D1 decision, read on a point ratio or on
a paired interval, quiet and under load.

    py -3.14 scripts/mc_cl859_timing_rule.py [--seed N] [--runs 20] [--burners 24] [--out]

Pre-registered in research/R-CL859-timing-verdict.md section 10 (committed with this file, before either ran).
Bars J1-J3 are counts over runs; J4 is reported. This gate MEASURES wall time on purpose (it is a gate about
timing), reads no store, and prints JSON; exit 0 when J1-J3 hold, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_cl655_vrp_path_key as gate  # noqa: E402

R24 = {
    "red": ["point rule (HEAD's best-of-15, two sequential blocks, ratio < 0.10): J1 must read it picking D2 at "
            "least once in the loaded runs"],
    "green": ["interval rule (paired, alternating order, order statistics 4 and 12 of 15): J2, D2 picked 0 times "
              "quiet and loaded"],
    "negative": "the cheap design (shipped against itself): J3, the interval rule picks it in every quiet run",
    "same_path": "every rule times the same `walk` over `r_vrp_timing` on the same seeded world as the CL-655 gate",
    "seeds": {"fixed": [655, 20261111], "fresh": "the run day, as --seed"},
}
LINE = 0.10
EXACT = ["D1_shipped", "D2"]


def _burn(stop):
    x = 0
    while not stop.is_set():
        for i in range(100000):
            x += i * i


def one_run(seed):
    sh = gate._walk_cost(None, seed)
    d2 = gate._walk_cost(gate.d2_content, seed)
    point = (d2 - sh) / sh
    iv = gate.median_interval(gate._paired_overhead(seed))
    cheap = gate.median_interval(gate._paired_overhead(seed, other=None))
    return {"point": point, "point_pick": "D2" if point < LINE else "D1_shipped",
            "interval": iv, "interval_pick": gate.decide(EXACT, 0, iv),
            "cheap_interval": cheap, "cheap_pick": gate.decide(EXACT, 0, cheap)}


def state(seeds, runs):
    return {str(s): [one_run(s) for _ in range(runs)] for s in seeds}


def _count(block, key):
    return sum(r[key] == "D2" for rows in block.values() for r in rows)


def _widths(block, key):
    w = [r[key][1] - r[key][0] for rows in block.values() for r in rows]
    return {"median": round(statistics.median(w), 3), "min": round(min(w), 3), "max": round(max(w), 3)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True, help="the fresh seed (the run day)")
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--burners", type=int, default=24)
    ap.add_argument("--out", action="store_true")
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [a.seed]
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
    bars = {
        "J1": _count(loaded, "point_pick") >= 1,
        "J2": _count(quiet, "interval_pick") == 0 and _count(loaded, "interval_pick") == 0,
        "J3": _count(quiet, "cheap_pick") == n,
    }
    report = {
        "prereg": "research/R-CL859-timing-verdict.md section 10", "seeds": seeds, "runs_per_seed": a.runs,
        "burners": a.burners, "cpus": os.cpu_count(), "bars": bars,
        "counts_D2_of": n,
        "counts": {"point_quiet": _count(quiet, "point_pick"), "point_loaded": _count(loaded, "point_pick"),
                   "interval_quiet": _count(quiet, "interval_pick"),
                   "interval_loaded": _count(loaded, "interval_pick"),
                   "cheap_quiet": _count(quiet, "cheap_pick"), "cheap_loaded": _count(loaded, "cheap_pick")},
        "J4": {st: {"point": sorted(round(r["point"], 3) for rows in blk.values() for r in rows),
                    "interval_width": _widths(blk, "interval"), "cheap_width": _widths(blk, "cheap_interval"),
                    "interval_upper_min": round(min(r["interval"][1] for rows in blk.values() for r in rows), 3),
                    "cheap_upper_max": round(max(r["cheap_interval"][1] for rows in blk.values() for r in rows), 3)}
               for st, blk in (("quiet", quiet), ("loaded", loaded))},
    }
    report["gate"] = "GREEN" if all(bars.values()) else "RED"
    text = json.dumps(report, indent=1, sort_keys=True)
    print(text)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, os.path.join(REPO, "artifacts", "mc_cl859_timing_rule",
                                                    f"gate_seed{a.seed}.json"))
    return 0 if report["gate"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
