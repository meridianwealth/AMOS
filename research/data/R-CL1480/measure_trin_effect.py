"""R-CL1480 step 1c: how many live TRIN days do the CL-1499 seams move?

Read-only; prints. Usage: py -3.14 research/data/R-CL1480/measure_trin_effect.py LIVE_ROOT
Builds each day's (advancing, declining) from the live constituent_volume.csv as
`scripts/build_breadth_series.py` does, twice: as held, and with every symbol's
closes after the seed's end replaced by its point-in-time closes (one basis), and
counts the days whose advancing or declining count differs."""
import csv, json, os, sys
from collections import defaultdict
root = sys.argv[1]
vol = defaultdict(dict)
with open(os.path.join(root, "data", "aux", "constituent_volume.csv"), encoding="utf-8") as fh:
    r = csv.reader(fh); next(r)
    for row in r:
        try:
            vol[row[0]][row[1]] = (float(row[2]), float(row[3]))
        except (IndexError, ValueError):
            continue
pit_dir = os.path.join(root, "data", "aux", "breadth_pit")


def votes(series):
    out = defaultdict(lambda: [0, 0])
    for s, v in series.items():
        ds = sorted(v)
        for a, b in zip(ds, ds[1:]):
            if v[a][1] <= 0 or v[b][0] <= 0:
                continue
            if v[b][1] > v[a][1]:
                out[b][0] += 1
            elif v[b][1] < v[a][1]:
                out[b][1] += 1
    return out


fixed = {}
for s, v in vol.items():
    p = os.path.join(pit_dir, s.replace("_", ".") + ".json")
    pit = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    pit = pit if isinstance(pit, dict) else {}
    # one basis: the pit's closes wherever both hold the day; days the pit lacks keep the held close
    fixed[s] = {d: (x[0], float(pit[d]) if d in pit and d >= "2026-08-24" else x[1]) for d, x in v.items()}
a, b = votes(vol), votes(fixed)
since = sorted(d for d in a if d >= "2026-08-25")
moved = [(d, a[d], b[d]) for d in since if a[d] != b[d]]
print("days since 2026-08-25:", len(since), "| days whose adv/dec moved with one basis:", len(moved))
seam = {"2026-08-25", "2026-11-18", "2026-12-07", "2026-12-09", "2026-12-10", "2026-12-11"}
print("of which seam days:", sum(1 for d, *_ in moved if d in seam))
for m in moved[:15]:
    print("  ", m)
