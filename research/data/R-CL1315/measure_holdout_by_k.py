"""CL-1315 step 10 (read-only): holdout g2 Sharpe of judged rows grouped by the
family's registered parameter_count and axis_count. Stores: the live tree's
data/loop_state/bg_failures.jsonl and bg_passes.jsonl (path given as argv[1]).
Question: does a family with more free parameters show a lower holdout Sharpe
(the out-of-sample cost the row asserts)? A flat profile says the judge's
pre-registered, grid-averaged object already carries no complexity premium."""
import sys, json, statistics, collections
sys.path.insert(0, '.')
import scripts.run_specifications as rs
from adaptive_apex.research.parameter_plateau import discover_axes
root = sys.argv[1]
K = {}
for fam, entry in rs.GRIDS.items():
    grid = list(entry[0]) if isinstance(entry, tuple) else list(entry)
    if grid and all(isinstance(p, dict) for p in grid):
        K[fam] = (len({k for p in grid for k in p}), len(discover_axes(grid)), len(grid))
by_k, by_a, fams, seen = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list), set()
n_rows = n_used = 0
for name in ("bg_failures.jsonl", "bg_passes.jsonl"):
    with open(f"{root}/data/loop_state/{name}", encoding="utf-8") as fh:
        for line in fh:
            n_rows += 1
            try: r = json.loads(line)
            except Exception: continue
            gi = r.get("g2_inputs") or {}
            s, fam = gi.get("sharpe"), r.get("family")
            if s is None or fam not in K: continue
            key = (fam, r.get("instrument"), r.get("interval"))
            if key in seen: continue          # first judged read per cell only
            seen.add(key); n_used += 1
            k, a, g = K[fam]
            by_k[k].append(s); by_a[a].append(s); fams[fam].append(s)
def summ(d):
    return {k: {"n": len(v), "median": round(statistics.median(v), 4),
                "mean": round(statistics.fmean(v), 4),
                "share_pos": round(sum(x > 0 for x in v) / len(v), 3)} for k, v in sorted(d.items())}
out = {"rows_read": n_rows, "cells_used": n_used,
       "by_parameter_count": summ(by_k), "by_axis_count": summ(by_a),
       "by_family": {f: {"k": K[f][0], "axes": K[f][1], "n": len(v),
                         "median": round(statistics.median(v), 4)} for f, v in sorted(fams.items())}}
# rank correlation k vs sharpe across cells (Spearman, ties averaged)
pairs = [(K[f][0], s) for f, v in fams.items() for s in v]
def ranks(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i]); r = [0.0]*len(xs); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and xs[o[j+1]] == xs[o[i]]: j += 1
        for t in range(i, j+1): r[o[t]] = (i + j) / 2
        i = j + 1
    return r
if len(pairs) > 2:
    rx, ry = ranks([p[0] for p in pairs]), ranks([p[1] for p in pairs])
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    cov = sum((a-mx)*(b-my) for a, b in zip(rx, ry))
    out["spearman_k_vs_holdout_sharpe"] = round(cov / (sum((a-mx)**2 for a in rx) * sum((b-my)**2 for b in ry)) ** 0.5, 4)
print(json.dumps(out, indent=1))
