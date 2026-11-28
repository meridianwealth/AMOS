"""M9 (F17 / CL-50): can YEAR3 fire? On the real pooled member-year scores of M2c, add
DELTA per bar to one non-book member from 2014 on (a planted drift off the book), and
run the same rule. Reports the share of family-members it finds and the delay, and the
yearly noise of a pooled member difference. Plant size in per-bar Sharpe: 0.01, 0.02,
0.04, 0.08 (0.16, 0.32, 0.63, 1.27 annualised). Every non-book member planted in turn."""
import glob
import json
import statistics as st
import sys

sys.path.insert(0, "C:/t/f17")
from m2b_persistence import YEARS, tstat  # noqa: E402

fams = [json.load(open(p)) for p in glob.glob("C:/t/f17/m2c/*.json")]
fams = [f for f in fams if "pooled" in f]
sds = []
for f in fams:
    P, book = f["pooled"], f["book"]
    for k in P:
        if k in ("STN", book):
            continue
        d = [P[k][y] - P[book][y] for y in P[book] if y in P[k]]
        if len(d) >= 5:
            sds.append(st.stdev(d))
print("yearly sd of a pooled member-minus-book difference: median", round(st.median(sds), 4), "p90", round(sorted(sds)[int(.9 * len(sds))], 4), "n", len(sds))


def run(P, book):
    keys = [k for k in P if k != "STN"]
    cur, last, moved = book, 2006, []
    for y in YEARS[3:]:
        sy = str(y)
        if sy not in P[book]:
            continue
        ys = [str(t) for t in range(last, y)]
        live = [k for k in keys if all(t in P[k] for t in ys)]
        if len(ys) >= 5 and cur in live:
            arg = max(live, key=lambda k: sum(P[k][t] for t in ys))
            if arg != cur:
                t, _, _ = tstat([P[arg][q] - P[cur][q] for q in ys])
                if t is not None and t >= 3.0:
                    moved.append((y, arg))
                    cur, last = arg, y
    return moved


for delta in (0.01, 0.02, 0.04, 0.08):
    n = found = other = 0
    delays = []
    for f in fams:
        P, book = f["pooled"], f["book"]
        for k in P:
            if k in ("STN", book):
                continue
            Q = {a: dict(b) for a, b in P.items()}
            for y in Q[k]:
                if int(y) >= 2014:
                    Q[k][y] += delta
            n += 1
            m = run(Q, book)
            hit = [y for y, a in m if a == k and y >= 2014]
            found += bool(hit)
            other += any(a != k for _, a in m)
            if hit:
                delays.append(hit[0] - 2014)
    print(f"delta {delta}: planted {n}, found {found} ({found / n:.2f}), a wrong move {other}, median delay "
          f"{st.median(delays) if delays else None} years")
