"""CL-1346 measurement leg, step 3/4 (C, D, power): null rejection rates on the
rebuilt door series, and power.

SEED 1346 (numpy default_rng([1346, cell_index, scheme_id])); scheme ids:
0 IID null, 1 CBB L=20 null, 2 CBB L=20 as-is (power), 3 CBB L=20 centred +
drift to annualised SR 1.0 (power). Usage: p3_calibrate.py R_NULL R_POWER.

Cells: rebuilt.json rows with ok, n_rebuilt >= 30, non-constant series.
Artefact flag (reported with and without): any |bar| > 0.5 log, OR the
rebuilt door SR differs from the stored door SR by more than 0.5/sqrt(n)
(half a standard error), OR n_rebuilt != stored observations.

For each null draw (series centred to mean 0, resampled): door_p; C = door_p
with p := 1 where the DRAW's sample raw kurtosis > K (K 10, 20, 50, 100);
D = batch-means t (k 8, 16). door_p None (PSR variance term <= 0) counts as
no rejection and is counted. Output: calib_counts.json (per-cell counts).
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

SEED = 1346
L = 20
ALPHAS = (1e-2, 1e-3, 1e-4, 2e-5)
KS = (10, 20, 50, 100)
KB = (8, 16)
BPY = {"1d": 252, "4h": 6 * 365, "8h": 3 * 365, "1h": 24 * 365, "15m": 96 * 365}


def eval_draws(X):
    sr, sk, ku, n = cl.stats_rows(X)
    dp = cl.door_p_vec(sr, sk, ku, n)
    out = {"door_p": dp}
    for K in KS:
        out[f"C_K{K}"] = np.where(ku > K, 1.0, dp)
    for k in KB:
        out[f"D_k{k}"] = cl.batch_means_p(X, k)
    return out, int(np.isnan(dp).sum())


def run_cell(args):
    ci, x, bpy, R_null, R_pow = args
    x = np.asarray(x, dtype=float)
    n = len(x)
    xc = x - x.mean()
    sd = x.std(ddof=1)
    drift = sd / math.sqrt(bpy)          # per-bar SR = 1/sqrt(bpy): annualised 1.0
    res = {}
    t0 = time.perf_counter()
    for sid, name, base, LL, R in ((0, "null_iid", xc, 1, R_null),
                                   (1, "null_cbb20", xc, L, R_null),
                                   (2, "pow_asis_cbb20", x, L, R_pow),
                                   (3, "pow_drift_cbb20", xc + drift, L, R_pow)):
        rng = np.random.default_rng([SEED, ci, sid])
        alphas = ALPHAS if name.startswith("null") else (1e-3, 2e-5)
        cnt, nan = {}, 0
        done = 0
        step = cl.chunk_rows(n)
        while done < R:
            c = min(step, R - done)
            idx = cl.cbb_index(rng, c, n, LL)
            ps, nn = eval_draws(base[idx])
            nan += nn
            for k, p in ps.items():
                d = cnt.setdefault(k, [0] * len(alphas))
                for j, a in enumerate(alphas):
                    d[j] += int(np.sum(p <= a))
            done += c
        res[name] = {"draws": R, "alphas": list(alphas), "counts": cnt, "door_p_none": nan}
    res["secs"] = time.perf_counter() - t0
    return ci, res


def main():
    R_null = int(sys.argv[1])
    R_pow = int(sys.argv[2])
    reb = json.loads((HERE / "rebuilt.json").read_text(encoding="utf-8"))
    cells = []
    for i, r in enumerate(reb):
        if not r.get("ok") or r.get("n_rebuilt", 0) < 30:
            continue
        xs = r["series"]
        if max(xs) == min(xs):
            continue
        n = len(xs)
        art = (r["max_abs_bar"] > 0.5
               or abs(r["sr_rebuilt"] - (r["sharpe_per_bar"] or 0.0)) * math.sqrt(n) > 0.5
               or not r["n_match"])
        cells.append((i, r, art))
    print("cells", len(cells), "artefact-flagged", sum(1 for c in cells if c[2]))
    jobs = [(i, r["series"], BPY[r["interval"]], R_null, R_pow) for i, r, _ in cells]
    jobs.sort(key=lambda j: -len(j[1]))
    t0 = time.perf_counter()
    out = {}
    with Pool(16) as pool:
        for ci, res in pool.imap_unordered(run_cell, jobs):
            out[ci] = res
    print("elapsed_s %.1f" % (time.perf_counter() - t0))
    meta = {i: {"instrument": r["instrument"], "interval": r["interval"],
                "family": r["family"], "n": r["n_rebuilt"], "kurt": r["kurt_rebuilt"],
                "skew": r["skew_rebuilt"], "artefact": art,
                "group": "daily" if r["interval"] == "1d" else "intraday"}
            for i, r, art in cells}
    (HERE / "calib_counts.json").write_text(json.dumps(
        {"seed": SEED, "L": L, "R_null": R_null, "R_pow": R_pow,
         "meta": {str(k): v for k, v in meta.items()},
         "res": {str(k): v for k, v in out.items()}}), encoding="utf-8")
    print("wrote calib_counts.json")


if __name__ == "__main__":
    main()
