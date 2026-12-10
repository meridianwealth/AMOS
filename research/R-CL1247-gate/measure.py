"""CL-1247 own measurement, read-only: each stage's XmR deadline as built (all spacings) and under
the exclusion replay (a spacing above the deadline in force when it closed is left out; RUN admitted
in a row are taken as a cadence change). Reads data/health/alive_baselines.json from argv[1]."""
import json, statistics as st, sys
XMR, FLOOR, RUN = 2.66, 6, 3

def limit(xs):
    if len(xs) < FLOOR: return None
    mr = [abs(b - a) for a, b in zip(xs, xs[1:])]
    m = st.fmean(mr) if mr else 0.0
    return None if m == 0 else st.fmean(xs) + XMR * m

def admitted(xs):
    keep, run = [], []
    for x in xs:
        d = limit(keep)
        if d is not None and x > d:
            run.append(x)
            if len(run) >= RUN:
                keep.extend(run); run = []
        else:
            keep.append(x); run = []
    return keep

d = json.load(open(sys.argv[1], encoding="utf-8"))
rows = []
for k, xs in sorted(d.items()):
    a, b = limit(xs), limit(admitted(xs))
    if a is None: continue
    rows.append((k, len(xs), len(xs) - len(admitted(xs)), st.median(xs), a, b))
print("stages with a deadline:", len(rows))
tighter = [r for r in rows if r[5] is not None and r[5] < r[4] - 1e-9]
print("deadline tighter under exclusion:", len(tighter), "| unchanged:", sum(1 for r in rows if r[5] is not None and abs(r[5]-r[4])<1e-9), "| none after exclusion:", sum(1 for r in rows if r[5] is None))
ratio = sorted(r[4] / r[5] for r in tighter)
if ratio: print("as-built / exclusion deadline ratio: median %.2f, max %.2f" % (st.median(ratio), ratio[-1]))
for r in rows:
    if "presence" in r[0] or r[4] / (r[5] or r[4]) > 4:
        print(f"  {r[0]}: n={r[1]} excluded={r[2]} median={r[3]:.2f} deadline as built={r[4]:.2f} exclusion={r[5] if r[5] is None else round(r[5],2)}")
