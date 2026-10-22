"""NOT pre-registered; written after the S6 round, reported as such. S7 = "an act that only ADDS
families reads HOLDS; every other act reads S0". On the pre-registered acts S7 equals S0 except
E and E0 (HOLDS by construction), so those acts cannot test it. This is its own attack:
BRIDGE-THEN-DROP. Act 1 adds a bridging family C (HOLDS under S7). Act 2 then drops B, the
source C merged with A. Does act 2 read FALL, as dropping B reads without the bridge?"""
import json, math, multiprocessing as mp, random, sys
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research import breadth_admission as ba

T, REPS = 3300, 20


def one(seed, rep, w):
    rng = random.Random(seed * 1000 + rep)
    g = lambda: [rng.gauss(0, 1) for _ in range(T)]
    I = {f"I{i}": g() for i in range(3)}
    f, ea, eb, ec = g(), g(), g(), g()
    mix = lambda a, e: [a * x + math.sqrt(1 - a * a) * y for x, y in zip(f, e)]
    s = dict(I, A=mix(0.67, ea), B=mix(0.67, eb), C=mix(w, ec))
    base = sorted(I) + ["A"]
    out = {}
    for label, old, new in (("drop_B_no_bridge", base + ["B"], base),
                            ("drop_B_after_bridge", base + ["B", "C"], base + ["C"])):
        p = ba.paired(s, old, new, lambda x: ba.representative_rank(x, 0.50), seed=seed * 1000 + rep, draws=100)
        out[label] = (p.delta < -max(ba.FALL_Z * p.sd, ba.FALL_FLOOR), p.delta)
    return out


if __name__ == "__main__":
    res = {}
    with mp.Pool(14) as pool:
        for w in (0.80, 0.85, 0.90):
            rows = pool.starmap(one, [(11, i, w) for i in range(REPS)])
            res[f"w={w}"] = {k: {"fall_rate": sum(r[k][0] for r in rows) / REPS,
                                 "median_delta": sorted(r[k][1] for r in rows)[REPS // 2]} for k in rows[0]}
            print(w, res[f"w={w}"], flush=True)
    json.dump(res, open(sys.argv[1], "w"), indent=1)
