"""CL-1565 sim 1 DIAGNOSTICS after the gate's first run (K2 RED, K3 at its bound).
Not the gate; changes none of its constants on disk. Two questions:
 D1  is K3's 0.095 null rejection a real cost saving (averaged arms trade less
     than B), i.e. does it fall to ~0.05 at zero cost?
 D2  at what rotation period can the forgetting arms track the edge:
     the gate's 56 bars, and 4x E99's half-life (276 bars)?
Run: py -3.14 research/data/R-CL1565-1/diag_k2_k3.py
"""
import json, math, random, sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import scripts.mc_cl1565_weighted_ensemble as m

SEED = 20261223
out = {}
rng = random.Random(SEED + 101)
rej = 0
turn = {k: [] for k in m.ARMS}
for j in range(200):
    w = m.run_world(rng, "N", 0.0, spa=True, resamples=m.WORLD_RESAMPLES, seed=SEED + j)
    rej += w["spa"]["reject"]
for j in range(20):
    w = m.run_world(rng, "N", m.LOW_COST, spa=False, resamples=0, seed=0)
    for k, p in w["pos"].items():
        held, s = 0.0, 0.0
        for x in p:
            s += abs(x - held); held = x
        turn[k].append(s / len(p) * 252)
out["D1_null_zero_cost_reject_rate"] = rej / 200
out["D1_bound"] = 0.05 + 3 * math.sqrt(0.05 * 0.95 / 200)
out["D1_annual_turnover_mean"] = {k: round(sum(v) / len(v), 1) for k, v in turn.items()}
for period in (56, 276):
    m.ROTATE_EVERY = period
    rng = random.Random(SEED + period)
    diffs = {k: [] for k in m.WEIGHTED}
    for _ in range(30):
        w = m.run_world(rng, "R", m.LOW_COST, spa=False, resamples=0, seed=0)
        for k in m.WEIGHTED:
            diffs[k].append(w["sr"][k] - w["sr"]["B"])
    out[f"D2_rotate_{period}"] = {k: {a: round(b, 3) for a, b in m.paired(v).items()} for k, v in diffs.items()}
print(json.dumps(out, indent=1, sort_keys=True))
