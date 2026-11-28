"""NOT pre-registered: an attack on S5 (the conjunction) written after the counted run, reported as
such. Act H: drop the independent source `solo` AND add k near-duplicates of an existing family,
so the raw rank's duplicate credit offsets the lost source. Does S5 hide a real loss?"""
import json, math, multiprocessing as mp, sys
import numpy as np
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\artifacts\breaktest_rf77_2_2026-10-15\cl266")
from adaptive_apex.research import breadth_admission as ba
from scripts.mc_f13_breadth import clustered, _member
from options import fall, T

REPS = 20


def one(seed, rep, k, rho):
    rng = np.random.default_rng([seed, rep, k])
    book, market = clustered(rng)
    names = sorted(book)
    dups = {f"d{j}": _member(rng, book[f"f{(4 * j) % 16:02d}"], rho) for j in range(k)}
    solo = (math.sqrt(0.35) * market + math.sqrt(0.65) * rng.standard_normal(T)).tolist()
    s = dict(book, solo=solo, **dups)
    old, new = names + ["solo"], names + sorted(dups)
    r0 = fall(s, old, new, lambda x: ba.representative_rank(x, 0.50), seed * 1000 + rep)
    r1 = fall(s, old, new, ba.effective_rank, seed * 1000 + rep)
    return r0[0], r1[0], r0[1], r1[1]


if __name__ == "__main__":
    out = {}
    with mp.Pool(14) as pool:
        for k in (1, 2, 3):
            for rho in (0.90, 0.70):
                rows = pool.starmap(one, [(11, i, k, rho) for i in range(REPS)])
                out[f"k={k},rho={rho}"] = {
                    "S0_fall": sum(r[0] for r in rows) / REPS, "S1_fall": sum(r[1] for r in rows) / REPS,
                    "S5_fall": sum(r[0] and r[1] for r in rows) / REPS,
                    "S0_median": float(np.median([r[2] for r in rows])),
                    "S1_median": float(np.median([r[3] for r in rows]))}
                print(k, rho, out[f"k={k},rho={rho}"], flush=True)
    json.dump(out, open(sys.argv[1], "w"), indent=1)
