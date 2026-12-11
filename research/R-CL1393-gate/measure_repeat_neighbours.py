"""CL-1393 step 1b: is a repeated stamp a misstamped NEIGHBOUR (the slot just
before or after it missing) or a true repeat? For every repeat in the live
intraday cache: the modal step of the file, the step before the pair and the
step after it, and, for the differing pairs, the rows around them. Read-only.
Usage: py -3.14 research/R-CL1393-gate/measure_repeat_neighbours.py <cache_dir>
"""
import collections, csv, pathlib, sys
from datetime import datetime
cache = pathlib.Path(sys.argv[1])
def t(s): return datetime.strptime(s[:16], "%Y-%m-%d %H:%M")
tally = collections.Counter()
for suf in ("1h", "15m"):
    for p in sorted(cache.glob(f"*_{suf}.csv")):
        rows = [r for r in csv.reader(open(p, encoding="utf-8", newline="")) if r][1:]
        idx = [i for i in range(1, len(rows)) if rows[i][0] == rows[i-1][0]]
        if not idx:
            continue
        steps = collections.Counter((t(rows[k][0]) - t(rows[k-1][0])).total_seconds() / 60
                                    for k in range(1, len(rows)))
        mode = steps.most_common(1)[0][0]
        for i in idx:
            before = (t(rows[i-1][0]) - t(rows[i-2][0])).total_seconds() / 60 if i >= 2 else None
            after = (t(rows[i+1][0]) - t(rows[i][0])).total_seconds() / 60 if i + 1 < len(rows) else None
            same = rows[i][1:] == rows[i-1][1:]
            gap = "+".join(x for x, on in (("gap-before", before and before > mode),
                                           ("gap-after", after and after > mode)) if on)
            tally[(suf, "same" if same else "diff", gap or "no-gap")] += 1
            if not same:
                print(p.name, "mode", mode, "before", before, "after", after,
                      [r[:2] for r in rows[max(0, i-3):i+3]])
for k, v in sorted(tally.items()):
    print(k, v)
