"""M9b: the YEAR3 bar on a ROLLING five-year window, since M9 found the expanding window
slow (median delay 7-8 years). Same bar, same real scores; a variant tried after M9 and
disclosed as such. Reports real moves and next-year effect, then planted power."""
import glob, json, statistics as st, sys
sys.path.insert(0, "C:/t/f17")
from m2b_persistence import YEARS, tstat
fams = [f for f in (json.load(open(p)) for p in glob.glob("C:/t/f17/m2c/*.json")) if "pooled" in f]
def run(P, book, diffs=None):
    keys = [k for k in P if k != "STN"]
    cur, last, moved = book, 2006, []
    for y in YEARS[3:]:
        sy = str(y)
        if sy not in P[book]:
            continue
        ys = [str(t) for t in range(max(last, y - 5), y)]
        live = [k for k in keys if all(t in P[k] for t in ys)]
        if len(ys) >= 5 and cur in live:
            arg = max(live, key=lambda k: sum(P[k][t] for t in ys))
            if arg != cur:
                t, _, _ = tstat([P[arg][q] - P[cur][q] for q in ys])
                if t is not None and t >= 3.0:
                    moved.append((y, arg)); cur, last = arg, y
        if diffs is not None and sy in P[cur]:
            diffs.append(P[cur][sy] - P[book][sy])
    return moved
d, m = [], 0
for f in fams:
    m += len(run(f["pooled"], f["book"], d))
print("real: moves", m, "family-years", len(d), "per decade", round(10 * m / len(d), 3), "effect (t, mean, n)", tstat(d))
for delta in (0.01, 0.02, 0.04, 0.08):
    n = found = 0; dl = []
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
            hit = [y for y, a in run(Q, book) if a == k and y >= 2014]
            found += bool(hit)
            if hit:
                dl.append(hit[0] - 2014)
    print(f"delta {delta}: found {found}/{n} ({found / n:.2f}) median delay {st.median(dl) if dl else None}")
