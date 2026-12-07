"""CL-1087 step 1 measure (session A9, F257): a machine-speed index from gate_verdicts.jsonl alone.
A gate whose (gate_digest, closure_digest) is unchanged across runs is a fixed unit of work; its GREEN run time
over days, relative to its own first reading, tracks the machine (and the load it ran under). Per day: the median
ratio over every such gate. Read-only. Usage: py -3.14 research/measure_cl1087_machine_index.py <gate_verdicts.jsonl>"""
import json, statistics, sys
from collections import defaultdict

rows = []
for ln in open(sys.argv[1], encoding="utf-8", errors="replace"):
    try:
        r = json.loads(ln)
    except ValueError:
        continue
    if r.get("verdict") == "GREEN" and r.get("seconds") and r.get("on") and r.get("gate_digest") and r.get("closure_digest"):
        rows.append(r)
byunit = defaultdict(list)
for r in rows:
    byunit[(r["gate"], r["gate_digest"], r["closure_digest"])].append((r["on"], float(r["seconds"]), r.get("source")))
first_day = {}
ratios = defaultdict(list)          # day -> [ratio]
src = defaultdict(lambda: defaultdict(list))
for unit, obs in byunit.items():
    obs.sort()
    days = {d for d, _, _ in obs}
    if len(days) < 2:
        continue
    d0 = obs[0][0]
    base = statistics.median(s for d, s, _ in obs if d == d0)
    if base < 20:                   # too short to time: startup noise dominates
        continue
    for d, s, so in obs:
        ratios[d].append(s / base)
        src[d][so].append(s / base)
print("units with >=2 days and base >= 20 s:", sum(1 for u, o in byunit.items() if len({d for d, _, _ in o}) >= 2))
print("day        n   median  p25   p75   | by source (n, median)")
for d in sorted(ratios):
    v = sorted(ratios[d])
    q = statistics.quantiles(v, n=4) if len(v) >= 4 else [v[0], statistics.median(v), v[-1]]
    s = "  ".join(f"{k}:{len(x)},{statistics.median(x):.2f}" for k, x in sorted(src[d].items()))
    print(f"{d}  {len(v):4d}  {statistics.median(v):.2f}  {q[0]:.2f}  {q[2]:.2f}  | {s}")

# ---- the CHAINED index (added after the first read: each unit's own first day as base reads 1.00 on any day a unit
# is first seen, so late units dilute the index). I[d] = median over units seen on d and on an earlier day e of
# (seconds_d / seconds_e) * I[e], days in order, I[first] = 1. Per-unit seconds per day = the median of that day.
per = defaultdict(dict)
for unit, obs in byunit.items():
    byday = defaultdict(list)
    for d, s, _ in obs:
        byday[d].append(s)
    for d, v in byday.items():
        if statistics.median(v) >= 20:
            per[unit][d] = statistics.median(v)
days = sorted({d for u in per.values() for d in u})
I = {}
print("\nCHAINED index (1.00 = the first day)")
print("day        n_links  index")
for d in days:
    links = []
    for u, obs in per.items():
        if d in obs:
            prev = [e for e in obs if e < d and e in I]
            if prev:
                e = max(prev)
                links.append(obs[d] / obs[e] * I[e])
    I[d] = statistics.median(links) if len(links) >= 5 else (1.0 if not I else None)
    if I[d] is None:
        del I[d]
        continue
    print(f"{d}  {len(links):6d}   {I[d]:.2f}")

# ---- the ANCHORED index (added after the chained read drifted: the chain skips days with under 5 links and
# compounds each skip). Base = a unit's median seconds over the reference window REF; per day d, the median over
# units seen in REF and on d of seconds_d / base. Same bytes, so only the machine and its load differ.
REF = ("2026-11-09", "2026-11-10", "2026-11-11")
print("\nANCHORED index (base = each unit's median over", ", ".join(REF), ")")
print("day        n    median  p25   p75")
for d in days:
    if d in REF:
        continue
    v = []
    for u, obs in per.items():
        b = [obs[e] for e in REF if e in obs]
        if b and d in obs:
            v.append(obs[d] / statistics.median(b))
    if len(v) >= 5:
        q = statistics.quantiles(sorted(v), n=4)
        print(f"{d}  {len(v):4d}   {statistics.median(v):.2f}  {q[0]:.2f}  {q[2]:.2f}")
