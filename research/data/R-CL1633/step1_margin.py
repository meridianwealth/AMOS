"""R-CL1633 step 1, second leg: where 6za sits in each night, and what the rest needs.
Input: research/data/R-CL1633/runner_log_phase_lines_2026-12-23.txt (grep "phase: nightly"
of the live data/health/runner.log, 2026-12-23 ~21:05Z). Deterministic."""
import re, statistics as st
from datetime import datetime
from pathlib import Path
SRC = Path(__file__).with_name("runner_log_phase_lines_2026-12-23.txt")
LIMIT = 180 * 60
def ts(s): return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
nights, cur = [], None
for ln in SRC.read_text(encoding="utf-8").splitlines():
    m = re.search(r"nightly (started|finished) (\S+)$", ln)
    if m:
        if m.group(1) == "started": cur = {"start": ts(m.group(2)), "steps": []}; nights.append(cur)
        else: cur["end"] = ts(m.group(2))
        continue
    m = re.search(r"nightly step (\S+) (started|finished) (\S+)$", ln)
    if m and cur is not None:
        if m.group(2) == "started": cur["steps"].append([m.group(1), ts(m.group(3)), None])
        else: cur["steps"][-1][2] = ts(m.group(3))
order = [s[0] for s in nights[-1]["steps"]]
i = order.index("6za")
print("execution order (newest night):", " ".join(order))
print(f"6za is step {i+1} of {len(order)}; after it: {' '.join(order[i+1:])}")
rows = []
for n in nights:
    za = [s for s in n["steps"] if s[0] == "6za"][0]
    before = (za[1] - n["start"]).total_seconds(); dur = (za[2] - za[1]).total_seconds()
    after = (n["end"] - za[2]).total_seconds(); tot = (n["end"] - n["start"]).total_seconds()
    rows.append((n["start"].date().isoformat(), before, dur, after, tot))
    print(f"{rows[-1][0]}  before={before:6.0f}  6za={dur:6.0f}  after={after:6.0f}  total={tot:6.0f}  left={LIMIT-tot:6.0f}")
b = [r[1] for r in rows]; a = [r[3] for r in rows]; t = [r[4] for r in rows]; z = [r[2] for r in rows]
print(f"before: median {st.median(b):.0f} max {max(b):.0f};  after: median {st.median(a):.0f} max {max(a):.0f}")
print(f"6za room at the tightest = LIMIT - max(before) - max(after) = {LIMIT-max(b)-max(a):.0f} s vs 6za max {max(z):.0f}")
def rank(xs):
    o = sorted(range(len(xs)), key=lambda k: xs[k]); r = [0]*len(xs)
    for k, j in enumerate(o): r[j] = k
    return r
def spear(x, y):
    rx, ry = rank(x), rank(y); n = len(x)
    return 1 - 6*sum((p-q)**2 for p, q in zip(rx, ry))/(n*(n*n-1))
d = list(range(len(rows)))
print(f"Spearman vs night order: total {spear(d,t):.2f}, 6za {spear(d,z):.2f}, rest {spear(d,[x-y for x,y in zip(t,z)]):.2f}")
# least-squares slope of total seconds per calendar day
days = [(datetime.fromisoformat(r[0]) - datetime.fromisoformat(rows[0][0])).days for r in rows]
mx, my = st.mean(days), st.mean(t)
sl = sum((x-mx)*(y-my) for x, y in zip(days, t)) / sum((x-mx)**2 for x in days)
print(f"OLS slope of night length: {sl:.1f} s/day; at that slope the median night reaches PT3H in {(LIMIT-st.median(t))/sl:.0f} days" if sl > 0 else f"slope {sl:.1f}")
