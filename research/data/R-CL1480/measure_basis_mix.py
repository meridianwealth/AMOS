"""R-CL1480 step 1b: does constituent_volume.csv mix adjustment bases?

Read-only; prints. Usage: py -3.14 research/data/R-CL1480/measure_basis_mix.py LIVE_ROOT
For each symbol held by BOTH constituent_volume.csv (appended incrementally by
aux_feeds.produce_breadth, never re-read) and data/aux/breadth_pit (re-fetched
whole on any restatement, so one basis): the log ratio volume_store/pit per
shared date. One basis in each => the ratio moves only by the pit's later
dividend adjustments, smoothly. A day-on-day ratio step of more than STEP log
(chosen a priori: 0.05, far above a dividend's ~0.01 and far below a 3:2
split's 0.405) is a basis change inside the volume store. Each step is listed
with the volume store's own one-day log move that day."""
import csv, json, math, os, sys
from collections import defaultdict
root = sys.argv[1]
STEP = 0.05
seed_last = {}
with open(os.path.join(root, "artifacts", "constituent_volume_raw.csv"), encoding="utf-8") as fh:
    r = csv.reader(fh); next(r)
    for row in r:
        if len(row) >= 2 and row[1] > seed_last.get(row[0], ""):
            seed_last[row[0]] = row[1]
print("seed ends (max over symbols):", max(seed_last.values()))
vol = defaultdict(dict)
with open(os.path.join(root, "data", "aux", "constituent_volume.csv"), encoding="utf-8") as fh:
    r = csv.reader(fh); next(r)
    for row in r:
        try:
            vol[row[0]][row[1]] = float(row[3])
        except (IndexError, ValueError):
            continue
pit_dir = os.path.join(root, "data", "aux", "breadth_pit")
steps, compared = [], 0
for sym, v in sorted(vol.items()):
    p = os.path.join(pit_dir, sym.replace("_", ".") + ".json")
    if not os.path.exists(p):
        continue
    with open(p, encoding="utf-8") as fh:
        pit = json.load(fh)
    if not isinstance(pit, dict):
        continue
    ds = sorted(d for d in v if d in pit and v[d] > 0 and float(pit[d]) > 0)
    if len(ds) < 2:
        continue
    compared += 1
    lr = [math.log(v[d] / float(pit[d])) for d in ds]
    for k in range(1, len(ds)):
        if abs(lr[k] - lr[k - 1]) > STEP:
            vd = sorted(v)
            i = vd.index(ds[k])
            own = math.log(v[vd[i]] / v[vd[i - 1]]) if i else None
            steps.append((sym, ds[k], round(lr[k] - lr[k - 1], 3),
                          round(own, 3) if own is not None else None,
                          "appended" if ds[k] > seed_last.get(sym, "") else "seed"))
print("symbols compared:", compared)
print("basis steps:", len(steps), "| in appended rows:", sum(1 for s in steps if s[4] == "appended"),
      "| in seed rows:", sum(1 for s in steps if s[4] == "seed"))
for s in steps:
    print("  ", s)
