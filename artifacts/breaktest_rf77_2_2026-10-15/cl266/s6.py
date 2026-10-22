"""CL-266 round two: S6 (one partition, clustered on the union of both memberships). prereg_s6.md."""
import json, math, multiprocessing as mp, random, statistics, sys
import numpy as np
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research import breadth_admission as ba
from adaptive_apex.research import family_collinearity as fc
from scripts.mc_f13_breadth import clustered, _member, _cluster_heads

T, DRAWS, CUT = 3300, 100, 0.50
SEEDS = (11, 7, 20261015)


def side_rank(streams, part, members):
    reps = {}
    for g in part:
        mem = [m for m in g if m in members]
        if mem:
            z = [ba._standardised(streams[m]) for m in mem]
            reps["+".join(mem)] = [sum(c) / len(z) for c in zip(*z)]
    return ba.effective_rank(reps)


def s6_delta(streams, old, new):
    union = sorted(set(old) | set(new))
    part = ba.clusters({k: streams[k] for k in union}, CUT)
    return side_rank(streams, part, set(new)) - side_rank(streams, part, set(old))


def s6_paired(streams, old, new, seed, draws=DRAWS, block=ba.BOOT_BLOCK):
    d = s6_delta(streams, old, new)
    n = len(next(iter(streams.values())))
    rng = random.Random(seed)
    diffs = []
    for _ in range(draws):
        idx = ba._block_indices(n, rng, block)
        bs = {k: [streams[k][i] for i in idx] for k in set(old) | set(new)}
        try:
            diffs.append(s6_delta(bs, old, new))
        except (ba.BreadthMisuse, fc.CollinearityMisuse):
            continue
    sd = statistics.stdev(diffs)
    return d < -max(ba.FALL_Z * sd, ba.FALL_FLOOR), d


def d8(streams, old, new, f, seed):
    p = ba.paired(streams, old, new, f, seed=seed, draws=DRAWS)
    return p.delta < -max(ba.FALL_Z * p.sd, ba.FALL_FLOOR), p.delta


def score(streams, old, new, s):
    f6, d6 = s6_paired(streams, old, new, s)
    f0, d0 = d8(streams, old, new, lambda x: ba.representative_rank(x, CUT), s)
    f1, _ = d8(streams, old, new, ba.effective_rank, s)
    return {"S6": f6, "S0": f0, "S5": f0 and f1, "d6": d6, "d0": d0}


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
    three = [f"f{i:02d}" for i in range(4, 10)]
    acts = {"A": (names + ["dupA"], names), "B": (names + ["solo"], names),
            "C": (names, [n for n in names if n != "f00"]),
            "D": (names, [n for n in names if n in _cluster_heads()]),
            "E": (names + ["P", "Q"], names + ["P", "Q", "C85"]),
            "E0": (names + ["P", "Q"], names + ["P", "Q", "C80"]),
            "G": (names, [n for n in names if n not in three])}
    if rep < 20:
        for k, rho in ((2, 0.70), (3, 0.70), (2, 0.90)):
            dups = {f"h{k}_{int(rho * 100)}_{j}": _member(rng, book[f"f{(4 * j) % 16:02d}"], rho) for j in range(k)}
            streams.update(dups)
            acts[f"H{k}@{rho}"] = (names + ["solo"], names + sorted(dups))
    return {a: score(streams, o, n, seed * 1000 + rep) for a, (o, n) in acts.items()}


def dstep(seed):
    rng = random.Random(seed)
    N = T
    gg = lambda: [rng.gauss(0, 1) for _ in range(N)]
    I = {f"I{i}": gg() for i in range(3)}
    f, ea, eb, ec = gg(), gg(), gg(), gg()
    mix = lambda w, e: [w * x + math.sqrt(1 - w * w) * y for x, y in zip(f, e)]
    base = dict(I, A=mix(0.67, ea), B=mix(0.67, eb))
    old = sorted(I) + ["A", "B"]
    d0s, d6s = [], []
    for w in [0.70 + 0.01 * i for i in range(26)]:
        s = dict(base, C=mix(w, ec))
        d0s.append(ba.representative_rank({k: s[k] for k in old + ["C"]}, CUT) - ba.representative_rank({k: s[k] for k in old}, CUT))
        d6s.append(s6_delta(s, old, old + ["C"]))
    j = lambda v: round(max(abs(b - a) for a, b in zip(v, v[1:])), 4)
    return {"S0": j(d0s), "S6": j(d6s), "S0_min_delta": round(min(d0s), 4), "S6_min_delta": round(min(d6s), 4)}


def main():
    res = {"seeds": {}, "dstep": {s: dstep(s) for s in (11, 7)}}
    print("DSTEP", res["dstep"], flush=True)
    with mp.Pool(14) as pool:
        for seed in SEEDS:
            rows = pool.starmap(world, [(seed, i) for i in range(40)])
            acts = sorted({a for r in rows for a in r})
            rate = {a: {k: sum(r[a][k] for r in rows if a in r) / sum(1 for r in rows if a in r)
                        for k in ("S6", "S0", "S5")} for a in acts}
            med = {a: {k: float(np.median([r[a][k] for r in rows if a in r])) for k in ("d6", "d0")} for a in acts}
            res["seeds"][seed] = {"fall_rate": rate, "median_delta": med}
            print(seed, json.dumps(rate), flush=True)
    fails = {k: [] for k in ("S6", "S0", "S5")}
    for seed, d in res["seeds"].items():
        for a, r in d["fall_rate"].items():
            must = a in ("B", "G") or a.startswith("H")
            for k in fails:
                if must and r[k] < 0.90:
                    fails[k].append(f"{seed}:{a} {r[k]:.2f}<0.90")
                if not must and r[k] > 0.05:
                    fails[k].append(f"{seed}:{a} {r[k]:.2f}>0.05")
    for s, d in res["dstep"].items():
        for k in ("S6", "S0"):
            if d[k] > 0.10:
                fails[k].append(f"{s}:DSTEP {d[k]}>0.10")
    res["verdict"] = {k: {"passes": not v, "fails": v} for k, v in fails.items()}
    print(json.dumps(res["verdict"], indent=1))
    json.dump(res, open(sys.argv[1], "w"), indent=1)


if __name__ == "__main__":
    main()
