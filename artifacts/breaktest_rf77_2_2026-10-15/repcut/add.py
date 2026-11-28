"""Does ADDING a family read FALL? A, B at rho 0.45 (two clusters); C correlated with
both pulls the average linkage under the cut and merges them. Real never_fall."""
import math, random, sys
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research import breadth_admission as ba
N = 3300
for seed in (11, 7):
    rng = random.Random(seed)
    g = lambda: [rng.gauss(0, 1) for _ in range(N)]
    I = {f"I{i}": g() for i in range(3)}
    f, ea, eb, ec = g(), g(), g(), g()
    mix = lambda w, e: [w * x + math.sqrt(1 - w * w) * y for x, y in zip(f, e)]
    for wc in (0.80, 0.85, 0.90):
        s = dict(I, A=mix(0.67, ea), B=mix(0.67, eb), C=mix(wc, ec))
        old = sorted(I) + ["A", "B"]; new = old + ["C"]
        act = ba.never_fall(s, old, new, label="add C", seed=seed, draws=60)
        print(seed, wc, "clusters old", len(ba.clusters({k: s[k] for k in old})), "new", len(ba.clusters({k: s[k] for k in new})),
              "rep delta %.3f sd %.3f raw delta %+.3f" % (act.representative.delta, act.representative.sd, act.raw.delta), act.state)
