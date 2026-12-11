"""Read-only (R-CL1403-1 step 1): under the built index order, which rows a
reserved floor of n FX and n commodity table rows would displace, and at
what index each displaced and each admitted row stands.

    py -3.14 research/data/R-CL1403/floor_displace.py <live data/prospecting> <day> [n] [top_n]
"""
import collections as C
import json
import re
import sys

D, day = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 10
top_n = int(sys.argv[4]) if len(sys.argv) > 4 else 120
uni = {(x["instrument"], x["venue"]): x
       for x in json.load(open(f"{D}/universe_u-{day}.json"))["nodes"]}
sb = {(v["instrument"], v["venue"]): v
      for v in json.load(open(f"{D}/screen_buckets.json"))["verdicts"]}
pat = re.compile(r"vol=([0-9.eE-]+|None) quality=(PASS|\S.*?) anomaly")
looks, focus, idx = [], [], {}
with open(f"{D}/fabric_ledger.jsonl", encoding="utf-8") as f:
    for line in f:
        if f'"recorded_on": "{day}"' not in line:
            continue
        r = json.loads(line)
        e = r["entry_id"]
        if r["event"] == "LOOK" and r.get("stage") == "sentinel" and e.startswith(f"{day}-sentinel-"):
            inst, ven = e[len(f"{day}-sentinel-"):].rsplit("@", 1)
            m = pat.search(r["findings"])
            looks.append((inst, ven, r["patch_id"],
                          float(m.group(1)) if m and m.group(1) != "None" else 0.0,
                          bool(m) and m.group(2) == "PASS"))
        elif r["event"] == "FOCUS_DECISION" and e.startswith(f"{day}-"):
            focus.append(r["patch_id"])
        elif r["event"] == "INDEX_VALUE" and e.startswith(f"{day}-idx-"):
            idx[r["patch_id"]] = float(r["expected_value"])
cands = [(i, uni.get((i, v), {}).get("asset_class", "?"), p, vol)
         for i, v, p, vol, q in looks
         if q and sb.get((i, v), {}).get("bucket") == "approved"]
fr = {p: k for k, p in enumerate(focus)}
rest = sorted((p for p in idx if p not in fr), key=lambda p: (-idx[p], p))
rank = dict(fr)
rank.update({p: len(focus) + k for k, p in enumerate(rest)})
order = sorted(cands, key=lambda c: (rank.get(c[2], 10 ** 6), -c[3]))
table = order[:top_n]
floor = []
for cls in ("forex", "commodity"):
    floor += [c for c in order if c[1] == cls][:n]
admit = [c for c in floor if c not in table]
keep = [c for c in table if c[2] not in fr]
displaced = keep[len(keep) - len(admit):] if admit else []
print(f"day {day} floor n={n} per class, top_n {top_n}")
print("admitted by the floor:", dict(C.Counter((c[1], c[2]) for c in admit)))
print("  their indexes:", sorted({round(idx.get(c[2], float('nan')), 4) for c in admit}))
print("displaced (lowest-ranked unfocused rows):", dict(C.Counter((c[1], c[2]) for c in displaced)))
print("  their indexes:", sorted({round(idx.get(c[2], float('nan')), 4) for c in displaced}))
tot = len(cands)
share = C.Counter(c[1] for c in cands)
print("candidate class shares -> proportional quota of", top_n, ":",
      {k: round(top_n * v / tot, 1) for k, v in share.items()})
