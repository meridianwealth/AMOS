"""CL-1346 measurement leg, step 5: harness controls.

SEED 13466 (numpy default_rng([13466, config_id, chunk_id])).
(a) FRESH draws (no bootstrap): IID Normal and Student-t(5) at n = 700 and
    1,700, R_FRESH draws each; AR(1) phi 0.3 Normal innovations at n = 1,700,
    R_AR draws. door_p rejection at 1e-2, 1e-3, 1e-4, 2e-5; batch-means k 8, 16
    on the same draws.
(b) BOOTSTRAP harness: 40 base IID Normal series and 40 base AR(1) phi 0.3
    series at n = 1,700, each centred and resampled IID and CBB L=20,
    R_BOOT draws per base series, read exactly as p3_calibrate reads a cell.
Usage: p6_controls.py R_FRESH R_AR R_BOOT
"""
import json
import pathlib
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import calib_lib as cl  # noqa: E402

SEED = 13466
ALPHAS = (1e-2, 1e-3, 1e-4, 2e-5)
CHUNK = 1000


def ar1(rng, c, n, phi):
    e = rng.standard_normal((c, n + 200))
    x = np.empty_like(e)
    x[:, 0] = e[:, 0]
    for t in range(1, n + 200):
        x[:, t] = phi * x[:, t - 1] + e[:, t]
    return x[:, 200:]


def fresh_chunk(args):
    cid, kind, n, c, chunk = args
    rng = np.random.default_rng([SEED, cid, chunk])
    if kind == "normal":
        X = rng.standard_normal((c, n))
    elif kind == "t5":
        X = rng.standard_t(5, size=(c, n))
    else:
        X = ar1(rng, c, n, 0.3)
    sr, sk, ku, nn = cl.stats_rows(X)
    out = {"door_p": cl.door_p_vec(sr, sk, ku, nn)}
    for k in (8, 16):
        out[f"D_k{k}"] = cl.batch_means_p(X, k)
    return cid, {k: [int(np.sum(p <= a)) for a in ALPHAS] for k, p in out.items()}, c


def boot_base(args):
    cid, kind, b, R = args
    rng = np.random.default_rng([SEED, cid, 10_000 + b])
    n = 1700
    x = rng.standard_normal(n) if kind == "normal" else ar1(rng, 1, n, 0.3)[0]
    xc = x - x.mean()
    res = {}
    for LL, name in ((1, "iid"), (20, "cbb20")):
        cnt = [0] * len(ALPHAS)
        done = 0
        while done < R:
            c = min(cl.chunk_rows(n), R - done)
            X = xc[cl.cbb_index(rng, c, n, LL)]
            sr, sk, ku, nn = cl.stats_rows(X)
            p = cl.door_p_vec(sr, sk, ku, nn)
            for j, a in enumerate(ALPHAS):
                cnt[j] += int(np.sum(p <= a))
            done += c
        res[name] = cnt
    return cid, kind, res, R


def main():
    R_FRESH, R_AR, R_BOOT = (int(a) for a in sys.argv[1:4])
    configs = [(0, "normal", 700, R_FRESH), (1, "normal", 1700, R_FRESH),
               (2, "t5", 700, R_FRESH), (3, "t5", 1700, R_FRESH),
               (4, "ar1_0.3", 1700, R_AR)]
    jobs = []
    for cid, kind, n, R in configs:
        for ch in range(R // CHUNK):
            jobs.append((cid, kind, n, CHUNK, ch))
    t0 = time.perf_counter()
    tot = {}
    with Pool(16) as pool:
        for cid, cnt, c in pool.imap_unordered(fresh_chunk, jobs, chunksize=4):
            d = tot.setdefault(cid, {"draws": 0})
            d["draws"] += c
            for k, v in cnt.items():
                d[k] = [a + b for a, b in zip(d.get(k, [0] * 4), v)]
        print("fresh draws elapsed_s %.1f" % (time.perf_counter() - t0))
        print("\n(a) FRESH draws, rejection rate / nominal (count)")
        for cid, kind, n, R in configs:
            d = tot[cid]
            for stat in ("door_p", "D_k8", "D_k16"):
                cells = [f"a={a:g}: {c / d['draws']:.3g} ratio {c / d['draws'] / a:.2f} ({c})"
                         for a, c in zip(ALPHAS, d[stat])]
                print(f" {kind:8s} n={n:5d} R={d['draws']:8d} {stat:7s} | " + " | ".join(cells))
        bj = [(5, "normal", b, R_BOOT) for b in range(40)] + \
             [(6, "ar1_0.3", b, R_BOOT) for b in range(40)]
        agg = {}
        for cid, kind, res, R in pool.imap_unordered(boot_base, bj):
            for name, cnt in res.items():
                d = agg.setdefault((kind, name), {"draws": 0, "c": [0] * 4})
                d["draws"] += R
                d["c"] = [a + b for a, b in zip(d["c"], cnt)]
    print("\n(b) BOOTSTRAP harness on 40 base series n=1700, door_p rejection rate / nominal (count)")
    for (kind, name), d in sorted(agg.items()):
        cells = [f"a={a:g}: {c / d['draws']:.3g} ratio {c / d['draws'] / a:.2f} ({c})"
                 for a, c in zip(ALPHAS, d["c"])]
        print(f" base {kind:8s} resample {name:6s} R={d['draws']} | " + " | ".join(cells))
    print("theory: AR(1) phi 0.3, se(SR) inflation sqrt((1+phi)/(1-phi)) = %.3f" % ((1.3 / 0.7) ** 0.5))
    print("total elapsed_s %.1f" % (time.perf_counter() - t0))


if __name__ == "__main__":
    main()
