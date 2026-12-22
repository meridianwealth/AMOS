"""CL-1500 step 1 (read-only): for EVERY consumed T1 series, the chain breaks between the close a
step consumed and the previous close the next step read (the vendor's restatement in between).
A held leg's equity is the chain of consumed returns (measure_chain.py: 39/39 exact on
HOLD-BTC since CL-482), so the sum of the log gaps over held steps is the leg's drift from the
final closes. Session A10, F43, 2026-12-22.  Usage: py -3.14 -I measure_series.py <live root>
"""
import json, math, sys, collections
from pathlib import Path
root = Path(sys.argv[1])
by = collections.defaultdict(dict)
for l in (root / "data/tester/consumed_bars.jsonl").open(encoding="utf-8"):
    c = json.loads(l)
    by[c["series"]].setdefault(c["date"], c)
out = []
for s, rows in by.items():
    dl = sorted(rows)
    gaps = []
    for a, b in zip(dl, dl[1:]):
        if rows[b].get("prev_date") == a and rows[a]["value"] and rows[b]["prev_value"]:
            g = math.log(rows[b]["prev_value"] / rows[a]["value"])
            if abs(g) > 1e-4:
                gaps.append(g)
    tot = sum(gaps)
    out.append((abs(tot), s, len(dl), len(gaps), tot, sum(1 for g in gaps if g < 0)))
out.sort(reverse=True)
print("series", len(out), "with any break >1bp:", sum(1 for o in out if o[3]))
print("series | bars | breaks | sum log gap (leg drift) | breaks down")
for o in out[:15]:
    print("%-22s %4d %4d %+.4f %d" % (o[1], o[2], o[3], o[4], o[5]))
big = [o for o in out if abs(o[4]) > 0.01]
print("series with |drift| > 1%:", len(big))
