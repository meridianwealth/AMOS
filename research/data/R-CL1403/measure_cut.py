"""Read-only (F322 / CL-1403): rebuild a day's targeting-table cut from the
fabric's own stores, twice: as shipped (focused patches by focus order, every
other patch tied at 10**6 and ordered by raw daily vol) and as built (focused
patches by focus order, every other patch by its own INDEX_VALUE that tick,
vol only inside a patch). Prints the class mix, the patches that enter and
leave, and where the first forex and commodity rows fall.

    py -3.14 research/data/R-CL1403/measure_cut.py <live data/prospecting> <day> [top_n]

Extends A6's step3/os_reconstruct_cut.py (same LOOK parse, same bucket and
quality filter); adds the INDEX_VALUE read. Writes nothing.
"""
import collections as C
import json
import re
import sys

D = sys.argv[1]
day = sys.argv[2]
top_n = int(sys.argv[3]) if len(sys.argv) > 3 else None
uni = {(n["instrument"], n["venue"]): n
       for n in json.load(open(f"{D}/universe_u-{day}.json"))["nodes"]}
sb = {(v["instrument"], v["venue"]): v
      for v in json.load(open(f"{D}/screen_buckets.json"))["verdicts"]}
looks, focus, index = [], [], {}
pat = re.compile(r"bars=(\d+) vol=([0-9.eE-]+|None) quality=(PASS|\S.*?) anomaly")
with open(f"{D}/fabric_ledger.jsonl", encoding="utf-8") as f:
    for line in f:
        if f'"recorded_on": "{day}"' not in line:
            continue
        r = json.loads(line)
        eid = r["entry_id"]
        if (r["event"] == "LOOK" and r.get("stage") == "sentinel"
                and eid.startswith(f"{day}-sentinel-")):
            inst, ven = eid[len(f"{day}-sentinel-"):].rsplit("@", 1)
            m = pat.search(r["findings"])
            vol = float(m.group(2)) if m and m.group(2) != "None" else None
            looks.append((inst, ven, r["patch_id"], vol,
                          bool(m) and m.group(3) == "PASS"))
        elif r["event"] == "FOCUS_DECISION" and eid.startswith(f"{day}-"):
            focus.append(r["patch_id"])
        elif r["event"] == "INDEX_VALUE" and eid.startswith(f"{day}-idx-"):
            index[r["patch_id"]] = float(r["expected_value"])

cands = []
for inst, ven, pid, vol, q in looks:
    if sb.get((inst, ven), {}).get("bucket") == "approved" and q:
        cands.append((inst, uni.get((inst, ven), {}).get("asset_class", "?"),
                      pid, vol or 0.0))
if top_n is None:
    top_n = len(json.load(open(f"{D}/targeting_table.json"))["rows"])

frank = {p: i for i, p in enumerate(focus)}
shipped = sorted(cands, key=lambda c: (frank.get(c[2], 10 ** 6), -c[3]))
rest = sorted((p for p in index if p not in frank), key=lambda p: (-index[p], p))
brank = dict(frank)
brank.update({p: len(focus) + i for i, p in enumerate(rest)})
built = sorted(cands, key=lambda c: (brank.get(c[2], 10 ** 6), -c[3]))

print(f"day {day}: looks {len(looks)}, candidates {len(cands)}, top_n {top_n}, "
      f"focus {len(focus)}, index rows {len(index)}")
print("candidates by class", dict(C.Counter(c[1] for c in cands)))
for name, order in (("SHIPPED", shipped), ("BUILT", built)):
    top = order[:top_n]
    print(f"\n{name}: by class {dict(C.Counter(c[1] for c in top))}")
    print("  by patch", dict(C.Counter(c[2] for c in top)))
    for cls in ("forex", "commodity"):
        pos = next((i + 1 for i, c in enumerate(order) if c[1] == cls), None)
        print(f"  first {cls} row at position {pos}")
print("\nunfocused patches by index (index, approved+PASS candidates):")
per = C.Counter(c[2] for c in cands)
for p in rest:
    print(f"  {index[p]:.4f}  {per.get(p, 0):4d}  {p}")
