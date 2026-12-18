import json, sys, collections
sys.path.insert(0, r"C:/dev/AdaptiveApex/wt-A1")
from adaptive_apex.prospecting.crowding import quintile_score
rows = json.load(open(sys.argv[1]))
labels = list(rows[0]["values"])  # newest first
cur = labels[0]
meas = [r for r in rows if r["values"][cur] is not None]
print("cells", len(rows), "measured at", cur, ":", len(meas), "patches", len({r['patch'] for r in meas}))
# O-C: own-history backfilled, quarterly, >=10 prior values
oc = []; topq = 0
for r in meas:
    hist = [r["values"][l] for l in labels[1:] if r["values"][l] is not None]
    q, _ = quintile_score(r["values"][cur], hist)
    if q is not None:
        oc.append((r, q, len(hist)))
        topq += q == 1.0
print("O-C scored cells (>=10 prior quarterly values):", len(oc), "patches", len({r['patch'] for r,_,_ in oc}))
qd = collections.Counter(q for _, q, _ in oc); print("  quintile dist", sorted(qd.items()), "null 20% each")
hl = collections.Counter(n for _, _, n in oc); print("  history lengths", sorted(hl.items()))
# value distribution
import statistics as st
vals = [r["values"][cur] for r in meas]
print("current values: mean %.3f median %.3f sd %.3f min %.3f max %.3f; >0: %d of %d" % (st.mean(vals), st.median(vals), st.pstdev(vals), min(vals), max(vals), sum(v>0 for v in vals), len(vals)))
allv = [v for r in rows for l in labels[1:] for v in [r["values"][l]] if v is not None]
print("historical values: mean %.3f sd %.3f n %d; >0 frac %.2f" % (st.mean(allv), st.pstdev(allv), len(allv), sum(v>0 for v in allv)/len(allv)))
# per patch aggregate under O-C, selection-weighted mean
agg = collections.defaultdict(list)
for r, q, _ in oc: agg[r["patch"]].append((q, r["n_sel"]))
for p, l in sorted(agg.items()):
    w = sum(n for _, n in l); m = sum(q*n for q, n in l)/w; mx = max(q for q,_ in l)
    print("  %-40s cells %2d  wmean %.2f  max %.2f  term(1-wmean) %.2f" % (p, len(l), m, mx, 1-min(.999,m)))
# O-D cross-section quintile by asset class
xs = sorted(meas, key=lambda r: r["values"][cur])
n = len(xs); topc = collections.Counter(r["patch"].split("/")[0] for r in xs[int(.8*n):]); allc = collections.Counter(r["patch"].split("/")[0] for r in xs)
print("O-D top cross-section quintile by class:", dict(topc), "of", dict(allc))
# persistence: adjacent-quarter correlation of cell values
import numpy as np
pairs = [(r["values"][labels[i]], r["values"][labels[i+1]]) for r in rows for i in range(len(labels)-1) if r["values"][labels[i]] is not None and r["values"][labels[i+1]] is not None]
a = np.array(pairs); print("adjacent-quarter corr of cell values: %.2f over %d pairs" % (np.corrcoef(a[:,0], a[:,1])[0,1], len(a)))
