"""R-CL1416-3 step 1, derived from data: how late do RESOLVED screen rows reach
data/trials/kc4_pool.jsonl after the date they carry? Read from the dated
evidence snapshots on evidence/live-stores (CL-167), consecutive pairs: a row
new in snapshot B (absent from A) arrived in (capture A, capture B]; its lag
is bounded by [capture A + 1 - date, capture B - date] in days. Read-only.
Usage: py -3.14 research/data/R-CL1416/r3_step1_pool_lag.py"""
import collections, json, subprocess, sys
from datetime import date

P = "live-stores/data/trials/kc4_pool.jsonl"
log = subprocess.run(["git", "log", "--reverse", "--format=%H %cs", "evidence/live-stores", "--", P],
                     capture_output=True, text=True, check=True).stdout.split("\n")
snaps = [l.split() for l in log if l.strip()]
# one snapshot per capture day (the last of the day)
byday = {}
for h, d in snaps:
    byday[d] = h
days = sorted(byday)

def screen_rows(h):
    out = set()
    raw = subprocess.run(["git", "show", f"{h}:{P}"], capture_output=True, check=True).stdout
    for l in raw.decode("utf-8", "replace").splitlines():
        if '"SCREEN-' not in l or '"RESOLVED"' not in l:
            continue
        try:
            r = json.loads(l)
        except ValueError:
            continue
        if r.get("event") == "RESOLVED" and str(r.get("trial_id", "")).startswith("SCREEN-"):
            out.add((r["trial_id"], str(r.get("date") or "")[:10], l))
    return out

prev = None; prevday = None
lo_hist = collections.Counter(); hi_hist = collections.Counter(); n = 0; per_pair = []
for d in days:
    cur = screen_rows(byday[d])
    if prev is not None:
        new = cur - prev
        dA, dB = date.fromisoformat(prevday), date.fromisoformat(d)
        k = 0
        for _, rd, _ in new:
            try:
                x = date.fromisoformat(rd)
            except ValueError:
                continue
            lo = max(0, (dA - x).days + 1); hi = (dB - x).days
            lo_hist[min(lo, 30)] += 1; hi_hist[min(hi, 30)] += 1; n += 1; k += 1
        per_pair.append((prevday, d, k))
    prev, prevday = cur, d
print(f"snapshot capture days: {len(days)} ({days[0]} .. {days[-1]}); new RESOLVED screen rows placed: {n}")
for name, h in (("lower bound", lo_hist), ("upper bound", hi_hist)):
    cum = 0
    print(f"lag {name} (days; 30 = 30 or more):")
    for k in sorted(h):
        cum += h[k]; print(f"  {k:>2}: {h[k]:>7}  cumulative {cum / n:.4f}")
print("rows placed per snapshot pair:", per_pair)
