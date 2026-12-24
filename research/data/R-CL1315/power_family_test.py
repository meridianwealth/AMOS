"""CL-1315 simulation leg: what slope can the family-level reading detect on a
book shaped like today's (the live profile's 21 families, their parameter
counts, the spread of their median holdout Sharpe)? A NO_COST_MEASURED reading
is evidence only up to this power (R4 clause (c)). Seeds 1315 (fixed), 2026 (fresh)."""
import json, random, statistics, sys
sys.path.insert(0, '.')
from adaptive_apex.research import complexity_record as cx
live = json.load(open('research/data/R-CL1315/profile_live_seed1315.json'))['recomputed']['by_family']
ks = [v['parameter_count'] for v in live.values()]
sd = statistics.pstdev([v['median_holdout_sharpe'] for v in live.values()])
out = {"families": len(ks), "between_family_sd": sd, "rows": []}
for seed in (1315, 2026):
    rng = random.Random(seed)
    for slope_sd in (0.0, 0.25, 0.5, 1.0):        # slope per parameter, in between-family sds
        hits, reps = 0, 200
        for r in range(reps):
            cells = [{"family": f"f{i}", "parameter_count": k,
                      "holdout_sharpe": -slope_sd * sd * k + rng.gauss(0, sd)} for i, k in enumerate(ks)]
            hits += cx.profile(cells, seed=rng.randrange(10**9), permutations=500)["reading"] == "COST_INDICATED"
        out["rows"].append({"seed": seed, "slope_per_param_in_sd": slope_sd, "power": hits / reps})
print(json.dumps(out, indent=1))
