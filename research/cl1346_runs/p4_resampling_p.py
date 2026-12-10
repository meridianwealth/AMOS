"""CL-1346 measurement leg, step 4 (B): the resampling p.

Candidate B: studentized circular block bootstrap (L = 20) p of the series
itself: t = mean / (sd(ddof 1)/sqrt(n)); the series is centred (null imposed)
and resampled B times by CBB L=20, t* computed the same way, and
p = (1 + #{t* >= t}) / (B + 1). Floor 1/(B+1): p <= 2e-5 needs B >= 49,999.

SEED 13464 (numpy default_rng([13464, cell_index, stage, outer_index])).
Stages:
  T  timing: one p at B = 49,999 on the cells nearest n in {700, 2000, 8000,
     max}, wall seconds (perf_counter, measurement of the harness, not a
     decision input).
  N  null size: OUTER_N outer null draws per cell (CBB L=20 of the centred
     series, as p3's null_cbb20), each tested with B_N inner resamples.
  P  power: OUTER_P outer draws per cell of (as-is) and (centred + drift to
     annualised SR 1.0), each tested with B_N inner (rate at p <= 1e-3).
  Q  power at 2e-5: OUTER_Q outer drift draws per cell at B = 49,999.
Usage: p4_resampling_p.py OUTER_N B_N OUTER_P OUTER_Q
Cells and artefact flag as p3_calibrate.
"""
import json
import math
import pathlib
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import calib_lib as cl  # noqa: E402
from p3_calibrate import BPY  # noqa: E402

SEED = 13464
L = 20
BHIGH = 49_999


def tstat(X):
    n = X.shape[-1]
    m = X.mean(axis=-1)
    sd = X.std(axis=-1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 0, m / (sd / math.sqrt(n)), 0.0)


def boot_p(rng, y, B):
    n = len(y)
    t_obs = float(tstat(y[None, :])[0])
    yc = y - y.mean()
    exc, done = 0, 0
    step = cl.chunk_rows(n)
    while done < B:
        c = min(step, B - done)
        ts = tstat(yc[cl.cbb_index(rng, c, n, L)])
        exc += int(np.sum(ts >= t_obs))
        done += c
    return (1 + exc) / (B + 1)


def run_cell(args):
    ci, x, bpy, ON, BN, OP, OQ = args
    x = np.asarray(x, float)
    n = len(x)
    xc = x - x.mean()
    drift = x.std(ddof=1) / math.sqrt(bpy)
    out = {"null": [], "pow_asis": [], "pow_drift": [], "pow_drift_hi": []}
    for stage, base, O, B, key in ((1, xc, ON, BN, "null"),
                                   (2, x, OP, BN, "pow_asis"),
                                   (3, xc + drift, OP, BN, "pow_drift"),
                                   (4, xc + drift, OQ, BHIGH, "pow_drift_hi")):
        for o in range(O):
            rng = np.random.default_rng([SEED, ci, stage, o])
            y = base[cl.cbb_index(rng, 1, n, L)[0]]
            out[key].append(boot_p(rng, y, B))
    return ci, out


def main():
    ON, BN, OP, OQ = (int(a) for a in sys.argv[1:5])
    reb = json.loads((HERE / "rebuilt.json").read_text(encoding="utf-8"))
    cells = []
    for i, r in enumerate(reb):
        if not r.get("ok") or r.get("n_rebuilt", 0) < 30:
            continue
        if max(r["series"]) == min(r["series"]):
            continue
        cells.append((i, r))
    # T: timing
    ns = sorted((len(r["series"]), i) for i, r in cells)
    print("T timing, one p at B = %d, CBB L=%d (single process)" % (BHIGH, L))
    for target in (700, 2000, 8000, ns[-1][0]):
        n, i = min(ns, key=lambda t: abs(t[0] - target))
        rng = np.random.default_rng([SEED, i, 0, 0])
        x = np.asarray(reb[i]["series"], float)
        t0 = time.perf_counter()
        p = boot_p(rng, x, BHIGH)
        print(f"  n={n:6d} {reb[i]['instrument']} {reb[i]['interval']}: {time.perf_counter() - t0:.2f}s (p={p:.3g})")
    jobs = [(i, r["series"], BPY[r["interval"]], ON, BN, OP, OQ) for i, r in cells]
    jobs.sort(key=lambda j: -len(j[1]))
    t0 = time.perf_counter()
    res = {}
    with Pool(16) as pool:
        for ci, out in pool.imap_unordered(run_cell, jobs):
            res[str(ci)] = out
    print("stages N/P/Q elapsed_s %.1f" % (time.perf_counter() - t0))
    (HERE / "resampling_p.json").write_text(json.dumps(
        {"seed": SEED, "L": L, "OUTER_N": ON, "B_N": BN, "OUTER_P": OP,
         "OUTER_Q": OQ, "B_HIGH": BHIGH, "res": res}), encoding="utf-8")
    print("wrote resampling_p.json")


if __name__ == "__main__":
    main()
