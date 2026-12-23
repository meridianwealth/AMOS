"""CL-1565 sim 1 DIAGNOSTIC D3: does the null over-rejection (0.095 at alpha 0.05,
at 2.5 bps AND at zero cost) come from KC4's block length 5 being short against
persistent position differentials? Same null worlds and seeds as the gate's K3
draw (seed 20261223 stream), SPA re-run at block lengths 5, 20 and 50 on
IDENTICAL worlds. Diagnostic only: the gate and hansen_spa are unchanged.
Also reports the lag-1..20 autocorrelation of the best arm's differential vs B.
"""
import json, math, random, sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import scripts.mc_cl1565_weighted_ensemble as m
from adaptive_apex.research import hansen_spa as hs

SEED = 20261223
rng = random.Random(SEED + 303)
rates = {5.0: 0, 20.0: 0, 50.0: 0}
acf_acc = [0.0] * 21
N = 200
for j in range(N):
    fam_pos, ret = m.world(rng, "N")
    sp = m.spans_of(len(ret))
    pos = m.arm_positions(fam_pos, ret, m.LOW_COST, sp["fit"])
    nets = m.arm_nets(pos, ret, m.LOW_COST)
    a, b = sp["holdout"]
    hold = {k: v[a:b] for k, v in nets.items()}
    cand = max(m.WEIGHTED, key=lambda k: (m._mean(hold[k]), k))
    pool = {k: v for k, v in hold.items() if k != "B"}
    for L in rates:
        r = hs.spa_test(candidate=cand, candidate_returns=hold[cand], pool_returns=pool,
                        benchmark_returns=hold["B"], block_length=L,
                        resamples=m.WORLD_RESAMPLES, seed=SEED + j)
        rates[L] += hs.kc4_verdict(r, alpha=0.05)
    d = [x - y for x, y in zip(hold[cand], hold["B"])]
    mu = sum(d) / len(d); v = sum((x - mu) ** 2 for x in d)
    for k in range(1, 21):
        acf_acc[k] += (sum((d[i] - mu) * (d[i - k] - mu) for i in range(k, len(d))) / v) if v else 0
bound = 0.05 + 3 * math.sqrt(0.05 * 0.95 / N)
print(json.dumps({"worlds": N, "bound": round(bound, 4),
                  "reject_rate_by_block": {str(k): v / N for k, v in rates.items()},
                  "mean_acf_diff_lag1_5_10_20": [round(acf_acc[k] / N, 4) for k in (1, 5, 10, 20)]},
                 indent=1))
