"""Reproduce the REP_CUT_RHO step: two streams whose correlation crosses 0.50 among
k independent streams, 3,300 bars, the REAL breadth_admission functions."""
import math, random, sys, json
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research import breadth_admission as ba
N = 3300
out = {}
for k in (3, 6):
    for seed in (11, 7):
        rng = random.Random(seed)
        base = {f"I{i}": [rng.gauss(0, 1) for _ in range(N)] for i in range(k)}
        z1 = [rng.gauss(0, 1) for _ in range(N)]; z2 = [rng.gauss(0, 1) for _ in range(N)]
        rows = []
        for r in [x / 100 for x in range(40, 61, 2)]:
            b = [r * a + math.sqrt(1 - r * r) * c for a, c in zip(z1, z2)]
            s = dict(base, A=z1, B=b)
            names, m = ba.correlation({"A": z1, "B": b})
            rows.append((r, round(m[0][1], 4), len(ba.clusters(s)), round(ba.representative_rank(s), 4),
                         round(ba.effective_rank(s), 4)))
        out[f"k={k}/seed={seed}"] = rows
        print(k, seed); [print("  rho_set %.2f rho_meas %.4f clusters %d rep_rank %.4f raw_rank %.4f" % x) for x in rows]
json.dump(out, open(sys.argv[1], "w"), indent=1)
