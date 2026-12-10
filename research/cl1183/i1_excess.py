"""F101 / CL-1183 run-1 diagnosis (read-only): for every world of a seed, the largest amount by which a
recommended range exceeds an I1 bound, in GBP. Uses the committed gate's own worlds and estimator call."""
import json, pathlib, random, sys
REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
import scripts.mc_cl1183_book_es as G
from adaptive_apex.testing import budget_estimator as BE
from adaptive_apex.testing.dynamic_envelope import es_budget_fraction
seed, n_worlds = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)
worst = {"hi_vs_1.5p": 0.0, "hi_vs_bound": 0.0, "floor_vs_lo": 0.0}
viol = 0
for _ in range(n_worlds):
    n, book, cand, floor, bound = G._world(rng)
    f = es_budget_fraction(book)
    e = G._estimate(BE, cand, floor, bound, f, "diag", None)
    if e.recommended_gbp is None:
        continue
    lo, hi = e.recommended_gbp
    x = {"hi_vs_1.5p": hi - 1.5 * e.point_gbp, "hi_vs_bound": hi - bound, "floor_vs_lo": floor - lo}
    if any(v > G.TOL for v in x.values()):
        viol += 1
    for k, v in x.items():
        worst[k] = max(worst[k], v)
print(json.dumps({"seed": seed, "worlds": n_worlds, "i1_violations": viol, "max_excess_gbp": worst}))
