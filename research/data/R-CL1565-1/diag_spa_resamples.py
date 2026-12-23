"""CL-1565 DIAGNOSTIC D4: is the null SPA rejection on the simulation worlds
(55 of 700 = 0.079 pooled across sims 1-2) caused by the 300-resample bootstrap
used on worlds? Same 150 simulation-1 null worlds, SPA at 300 and at 1500
resamples, identical seeds. Also the rejection rate of a single UNSELECTED arm
(V against B), which needs no search correction: its size isolates the
bootstrap from the search deflation. Diagnostic only; nothing in the judge moves.
"""
import json, math, random, sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import scripts.mc_cl1565_weighted_ensemble as m
from adaptive_apex.research import hansen_spa as hs

SEED = 20261223
N = 150
rng = random.Random(SEED + 404)
rej = {300: 0, 1500: 0}
rej_v = {300: 0, 1500: 0}
for j in range(N):
    fam_pos, ret = m.world(rng, "N")
    sp = m.spans_of(len(ret))
    pos = m.arm_positions(fam_pos, ret, m.LOW_COST, sp["fit"])
    nets = m.arm_nets(pos, ret, m.LOW_COST)
    a, b = sp["holdout"]
    hold = {k: v[a:b] for k, v in nets.items()}
    cand = max(m.WEIGHTED, key=lambda k: (m._mean(hold[k]), k))
    pool = {k: v for k, v in hold.items() if k != "B"}
    for R in rej:
        r = hs.spa_test(candidate=cand, candidate_returns=hold[cand], pool_returns=pool,
                        benchmark_returns=hold["B"], block_length=hs.KC4_BLOCK_LENGTH, resamples=R, seed=SEED + j)
        rej[R] += hs.kc4_verdict(r, alpha=0.05)
        rv = hs.spa_test(candidate="V", candidate_returns=hold["V"], pool_returns={"V": hold["V"]},
                         benchmark_returns=hold["B"], block_length=hs.KC4_BLOCK_LENGTH, resamples=R, seed=SEED + j)
        rej_v[R] += hs.kc4_verdict(rv, alpha=0.05)
se = math.sqrt(0.05 * 0.95 / N)
print(json.dumps({"worlds": N, "binomial_se": round(se, 4),
                  "search_reject_rate": {str(k): v / N for k, v in rej.items()},
                  "single_V_reject_rate": {str(k): v / N for k, v in rej_v.items()}}, indent=1))
