"""R-F77-3 break-test on REAL reference streams with the REAL breadth_admission
functions. See prereg.md. Policy A (ruled): every record compares with the
scheduled baseline M0. Policy B: every record compares with the newest record."""
import sys, os, pickle, random, json, statistics, itertools
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research import breadth_admission as ba

HERE = os.path.dirname(os.path.abspath(__file__))
D = pickle.load(open(os.path.join(HERE, "streams_2026-10-13.pkl"), "rb"))
P = {lab: ba.prepare(D[lab]["streams"]).streams for lab in D}
LABS = sorted(P)
ALL = sorted(set.intersection(*[set(P[l]) for l in LABS]))   # families computable everywhere
REAL5 = ["breakout", "rsi_reversion", "seasonality", "stretch_reversion", "ts_momentum"]

_rr = {}
def rr(lab, mem):
    key = (lab, frozenset(mem))
    if key not in _rr:
        _rr[key] = ba.representative_rank({k: P[lab][k] for k in mem})
    return _rr[key]

_sd = {}
def verdict(lab, old, new, seed=20261014):
    """R5's rule exactly: FALL iff rep delta < -max(FALL_Z*sd, FALL_FLOOR).
    The sd is only computed when the point delta could FALL (else it cannot)."""
    delta = rr(lab, new) - rr(lab, old)
    if delta >= -ba.FALL_FLOOR:
        return False, delta
    key = (lab, frozenset(old), frozenset(new))
    if key not in _sd:
        _sd[key] = ba.paired(P[lab], sorted(old), sorted(new), ba.representative_rank,
                             seed=seed, draws=25).sd
    return delta < -max(ba.FALL_Z * _sd[key], ba.FALL_FLOOR), delta

def estate(old, new):
    vs = [verdict(l, old, new) for l in LABS]
    falls = sum(v[0] for v in vs)
    return falls * 2 > len(LABS), [round(v[1], 3) for v in vs]

def truth(m0, m12):
    """TRUE FALL: the year act's point delta < -0.10 (R5's sd) on a majority."""
    ds = [rr(l, m12) - rr(l, m0) for l in LABS]
    return sum(d < -ba.FALL_FLOOR for d in ds) * 2 > len(LABS), ds

def moves(mem, pool):
    out = []
    for f in mem:
        if len(mem) > 2: out.append(tuple(sorted(set(mem) - {f})))
    for g in pool:
        if g not in mem: out.append(tuple(sorted(set(mem) | {g})))
    for f in mem:
        for g in pool:
            if g not in mem: out.append(tuple(sorted((set(mem) - {f}) | {g})))
    return out

def step_ok_under_B(old, new):
    """The operator's own screen: the step must not read FALL at estate level."""
    ds = [rr(l, new) - rr(l, old) for l in LABS]
    return sum(d < -ba.FALL_FLOOR for d in ds) * 2 <= len(LABS)

def salami_path(m0, rng, avail=0.5):
    path = [tuple(sorted(m0))]
    for _ in range(12):
        cur = path[-1]
        cands = [m for m in moves(cur, ALL) if rng.random() < avail and step_ok_under_B(cur, m)]
        if not cands:
            path.append(cur); continue
        # adversary: minimise the median cumulative delta vs M0
        best = min(cands, key=lambda m: (statistics.median(rr(l, m) - rr(l, path[0]) for l in LABS), rng.random()))
        path.append(best)
    return path

def churn_path(m0, rng):
    path = [tuple(sorted(m0))]
    for _ in range(12):
        path.append(rng.choice(moves(path[-1], ALL)))
    return path

def null_path(m0, rng):
    """swap between near-duplicates: a member for a non-member with |rho|>=0.9 on every series."""
    import numpy as np
    path = [tuple(sorted(m0))]
    for _ in range(12):
        cur = path[-1]; c = []
        for f in cur:
            for g in ALL:
                if g in cur: continue
                if all(abs(float(np.corrcoef(P[l][f], P[l][g])[0, 1])) >= 0.9 for l in LABS):
                    c.append(tuple(sorted((set(cur) - {f}) | {g})))
        path.append(rng.choice(c) if c and rng.random() < 0.5 else cur)
    return path

def evaluate(path):
    m0 = path[0]
    A = [estate(m0, m)[0] for m in path[1:]]              # every record vs the scheduled baseline
    B = [estate(path[i], path[i + 1])[0] for i in range(12)]  # every record vs the newest record
    t, ds = truth(m0, path[-1])
    first_A = next((i + 1 for i, x in enumerate(A) if x), None)
    return {"truth_fall": t, "A_sched": A[-1], "A_any": any(A), "B_sched": B[-1], "B_any": any(B),
            "A_first_month": first_A, "A_intra_fall_then_holds": any(A[:-1]) and not A[-1],
            "year_delta": [round(x, 3) for x in ds]}

def tally(rows):
    tf = [r for r in rows if r["truth_fall"]]; th = [r for r in rows if not r["truth_fall"]]
    f = lambda xs, k: (sum(r[k] for r in xs), len(xs))
    return {"n": len(rows), "true_fall": len(tf),
            "hidden_A_sched": f([r for r in tf], "A_sched") and (len(tf) - sum(r["A_sched"] for r in tf), len(tf)),
            "hidden_A_any": (len(tf) - sum(r["A_any"] for r in tf), len(tf)),
            "hidden_B_sched": (len(tf) - sum(r["B_sched"] for r in tf), len(tf)),
            "hidden_B_any": (len(tf) - sum(r["B_any"] for r in tf), len(tf)),
            "fake_A_sched": f(th, "A_sched"), "fake_A_any": f(th, "A_any"),
            "fake_B_sched": f(th, "B_sched"), "fake_B_any": f(th, "B_any"),
            "A_intra_fall_then_holds": sum(r["A_intra_fall_then_holds"] for r in rows),
            "A_first_month_median": statistics.median([r["A_first_month"] for r in tf if r["A_first_month"]]) if any(r["A_first_month"] for r in tf) else None}

def dip_rows(m0):
    rows = []
    singletons = [f for f in m0 if all(any(c == (f,) for c in ba.clusters({k: P[l][k] for k in m0})) for l in LABS)]
    for f in m0:
        mid = tuple(sorted(set(m0) - {f}))
        path = [tuple(sorted(m0))] * 3 + [mid] * 6 + [tuple(sorted(m0))] * 4
        r = evaluate(path); r["dropped"] = f; r["singleton_everywhere"] = f in singletons
        rows.append(r)
    return rows

if __name__ == "__main__":
    out = {"families": ALL, "real5": REAL5}
    for name, m0 in (("real5", REAL5), ("full", ALL)):
        res = {}
        for seed in (11, 7, 20261014):
            rng = random.Random(seed)
            sal = [evaluate(salami_path(m0, random.Random(seed * 1000 + i))) for i in range(5)]
            ch = [evaluate(churn_path(m0, random.Random(seed * 1000 + i))) for i in range(20)]
            nu = [evaluate(null_path(m0, random.Random(seed * 1000 + i))) for i in range(10)]
            print(name, seed, "done", flush=True)
            for k, rows in (("salami", sal), ("churn", ch), ("null", nu)):
                res.setdefault(k, []).extend(rows)
        res["dip"] = dip_rows(m0)
        out[name] = {k: tally(v) for k, v in res.items()}
        out[name]["salami_examples"] = [r["year_delta"] for r in res["salami"][:5]]
        print(name, json.dumps(out[name], indent=1), flush=True)
    json.dump(out, open(os.path.join(HERE, "r3_results.json"), "w"), indent=1)
