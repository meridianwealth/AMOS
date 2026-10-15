"""CL-266 options: S0..S5 on F13's acts plus the add and two-cluster acts. See prereg.md."""
import json, math, multiprocessing as mp, sys, time
import numpy as np
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research import breadth_admission as ba
from scripts.mc_f13_breadth import clustered, _member, _cluster_heads

T, REPS, DRAWS = 3300, int(sys.argv[2]) if len(sys.argv) > 2 else 40, 100
SEEDS = (11, 7, 20261015)
CUTS = [0.30 + 0.05 * i for i in range(9)]
STAT = {
    "S0": lambda s: ba.representative_rank(s, 0.50),
    "S1": ba.effective_rank,
    "S2": lambda s: ba.representative_rank(s, 0.70),
    "S3": lambda s: ba.representative_rank(s, 0.30),
    "S4": lambda s: sum(ba.representative_rank(s, c) for c in CUTS) / len(CUTS),
}


def fall(streams, old, new, f, seed):
    p = ba.paired(streams, old, new, f, seed=seed, draws=DRAWS)
    return p.delta < -max(ba.FALL_Z * p.sd, ba.FALL_FLOOR), p.delta


def world(seed, rep):
    rng = np.random.default_rng([seed, rep])
    book, market = clustered(rng)
    g = lambda: rng.standard_normal(T)
    shared = g()
    mix = lambda w: (w * shared + math.sqrt(1 - w * w) * g()).tolist()
    streams = dict(book, dupA=_member(rng, book["f00"], 0.999),
                   solo=(math.sqrt(0.35) * market + math.sqrt(0.65) * g()).tolist(),
                   P=mix(0.67), Q=mix(0.67), C85=mix(0.85), C80=mix(0.80))
    names = sorted(book)
    heads = _cluster_heads()
    three = [f"f{i:02d}" for i in range(4, 10)]          # the two 3-clusters
    acts = {"A": (names + ["dupA"], names), "B": (names + ["solo"], names),
            "C": (names, [n for n in names if n != "f00"]),
            "D": (names, [n for n in names if n in heads]),
            "E": (names + ["P", "Q"], names + ["P", "Q", "C85"]),
            "E0": (names + ["P", "Q"], names + ["P", "Q", "C80"]),
            "G": (names, [n for n in names if n not in three])}
    out = {}
    for a, (old, new) in acts.items():
        s = seed * 1000 + rep
        r = {k: fall(streams, old, new, f, s) for k, f in STAT.items()}
        r["S5"] = (r["S0"][0] and r["S1"][0], None)
        out[a] = {k: v[0] for k, v in r.items()}
        out[a + "_delta"] = {k: v[1] for k, v in r.items() if v[1] is not None}
    return out


def step(seed):
    rng = np.random.default_rng([seed, 999])
    base = {f"I{i}": rng.standard_normal(T).tolist() for i in range(3)}
    z1, z2 = rng.standard_normal(T), rng.standard_normal(T)
    vals = {k: [] for k in STAT}
    for r in [0.20 + 0.02 * i for i in range(36)]:   # 0.20..0.90 (DEVIATION.md)
        s = dict(base, A=z1.tolist(), B=(r * z1 + math.sqrt(1 - r * r) * z2).tolist())
        for k, f in STAT.items():
            vals[k].append(f(s))
    return {k: round(max(abs(b - a) for a, b in zip(v, v[1:])), 4) for k, v in vals.items()}


def main():
    res = {"reps": REPS, "draws": DRAWS, "seeds": {}}
    for seed in SEEDS:
        t0 = time.time()
        with mp.Pool(14) as pool:
            rows = pool.starmap(world, [(seed, i) for i in range(REPS)])
        acts = [a for a in rows[0] if not a.endswith("_delta")]
        rate = {a: {k: sum(r[a][k] for r in rows) / REPS for k in rows[0][a]} for a in acts}
        med = {a: {k: float(np.median([r[a + "_delta"][k] for r in rows])) for k in rows[0][a + "_delta"]}
               for a in acts}
        st = step(seed)
        st["S5"] = None
        res["seeds"][seed] = {"fall_rate": rate, "median_delta": med, "step": st}
        print(seed, round(time.time() - t0), "s", json.dumps(rate), "STEP", st, flush=True)

    verdict = {}
    for k in ("S0", "S1", "S2", "S3", "S4", "S5"):
        fails = []
        for seed, d in res["seeds"].items():
            fr = d["fall_rate"]
            fails += [f"{seed}:{a} {fr[a][k]:.2f}<0.90" for a in ("B", "G") if fr[a][k] < 0.90]
            fails += [f"{seed}:{a} {fr[a][k]:.2f}>0.05" for a in ("A", "C", "D", "E", "E0") if fr[a][k] > 0.05]
            sv = d["step"][k] if k != "S5" else max(d["step"]["S0"], d["step"]["S1"])
            if k != "S5" and sv > 0.10:
                fails.append(f"{seed}:STEP {sv}>0.10")
        verdict[k] = {"passes": not fails, "fails": fails}
    res["verdict"] = verdict
    print(json.dumps(verdict, indent=1))
    json.dump(res, open(sys.argv[1], "w"), indent=1)


if __name__ == "__main__":
    main()
