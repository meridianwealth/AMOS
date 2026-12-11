"""CL-1408 step 1: the shipped change detector and derived_discount run on the live fabric ledger's sentinel
yields (per patch per day: quality-passed anomaly finds / looks). Writes no file.
Usage (repo root): py -3.14 research/data/R-CL1408/measure_detector.py LEDGER"""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.prospecting.change_detector import breakpoint_counts, page_hinkley_flags
from adaptive_apex.prospecting.attention_index import derived_discount

y = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
for line in open(sys.argv[1], encoding="utf-8"):
    if '"stage": "sentinel"' not in line:
        continue
    r = json.loads(line); f = r.get("findings") or ""
    c = y[r["patch_id"]][r["recorded_on"]]
    c[0] += 1; c[1] += ("quality=PASS" in f and "anomaly=True" in f)
days = sorted({d for v in y.values() for d in v})
hist = {p: [v[d][1] / v[d][0] for d in sorted(v)] for p, v in y.items()}
bc = breakpoint_counts(hist)
B, T = sum(bc.values()), len(days)
print(f"days T={T} ({days[0]} to {days[-1]}), patches {len(hist)}, ticks per patch median {sorted(len(h) for h in hist.values())[len(hist)//2]}")
print(f"breakpoints total B={B}; per patch: max {max(bc.values())}, zero on {sum(1 for v in bc.values() if v == 0)} patches")
print("derived_discount:", derived_discount(breakpoints=B, horizon=T))
top = sorted(bc.items(), key=lambda kv: -kv[1])[:5]
print("most alarms:", top)
last = [p for p, h in hist.items() if page_hinkley_flags(h)[0] and page_hinkley_flags(h)[0][-1] == len(h) - 1]
print(f"patches alarming on their last day: {len(last)}")

# Step 2 addition (2026-12-11): Garivier-Moulines count breakpoints as TIME INSTANTS ("abrupt changes ... that
# occur before time T"), so the count is the number of distinct days on which any patch alarms, not the sum.
alarm_days = set()
for p, v in y.items():
    ds = sorted(v)
    for i in page_hinkley_flags(hist[p])[0]:
        alarm_days.add(ds[i])
print(f"distinct alarm days (instants): {len(alarm_days)} of {T}")
print("derived_discount on instants:", derived_discount(breakpoints=len(alarm_days), horizon=T))
