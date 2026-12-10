"""Read-only: universe snapshots, screen buckets, 12-10 sentinel looks (C-G1, G2, G3, G18, G20)."""
import json, glob, os, collections, re
D = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\prospecting"
TODAY = "2026-12-10"
snaps = sorted(glob.glob(os.path.join(D, "universe_u-*.json")))
seen_first = {}; present = {}
status_ct = collections.Counter(); cat_keys = collections.Counter()
for p in snaps:
    day = os.path.basename(p)[11:21]
    s = json.load(open(p, encoding="utf-8"))
    ids = set()
    for n in s["nodes"]:
        key = (n["instrument"], n["venue"]); ids.add(key)
        seen_first.setdefault(key, day)
        if day == TODAY:
            status_ct[n.get("status")] += 1
            cat_keys[tuple(sorted(n.get("catalogue", {})))] += 1
    present[day] = ids
days = sorted(present)
print("snapshots", len(days), days[0], days[-1])
gaps = [ (a,b) for a,b in zip(days, days[1:]) ]
allkeys = set(seen_first)
dropped = allkeys - present[TODAY]
print("instruments ever in a snapshot", len(allkeys), "absent from", TODAY, ":", len(dropped))
print("  examples", sorted(dropped)[:15])
# when did each dropped key last appear
last = {}
for d in days:
    for k in present[d]: last[k] = d
print("  last-seen dates of dropped", collections.Counter(last[k] for k in dropped).most_common(10))
print(TODAY, "status", dict(status_ct)); print(TODAY, "catalogue keysets", dict(cat_keys))
snap = json.load(open(os.path.join(D, f"universe_u-{TODAY}.json"), encoding="utf-8"))
cls = collections.Counter(n["asset_class"] for n in snap["nodes"]); print("class counts", dict(cls))
# buckets
B = json.load(open(os.path.join(D, "screen_buckets.json"), encoding="utf-8"))["verdicts"]
bk = {(v["instrument"], v["venue"]): v for v in B}
print("verdicts", len(B), collections.Counter(v["bucket"] for v in B))
print("verdict missing screened_on/basis", sum(1 for v in B if not v.get("screened_on") or not v.get("basis")))
print("approved with valid_until < today", sum(1 for v in B if v["bucket"]=="approved" and (v.get("valid_until") or "") < TODAY))
print("approved valid_until dist", collections.Counter(v.get("valid_until") for v in B if v["bucket"]=="approved"))
print("screened_on oldest approved", min(v["screened_on"] for v in B if v["bucket"]=="approved"))
print("screened_on dist (month)", collections.Counter(v["screened_on"][:7] for v in B))
print("pending valid_until", collections.Counter(v.get("valid_until") for v in B if v["bucket"]=="pending_screen"))
print("ratio rejects", [v for v in B if v["bucket"]=="rejected_ratio"][:3])
nov = [ (n["instrument"], n["venue"]) for n in snap["nodes"] if (n["instrument"], n["venue"]) not in bk]
print("12-10 nodes with no verdict", len(nov), nov[:5])
rej = {k for k,v in bk.items() if v["bucket"].startswith("rejected")}
# 12-10 sentinel looks & proposals for FX/commodity
cls_of = {(n["instrument"], n["venue"]): n["asset_class"] for n in snap["nodes"]}
looks = collections.Counter(); qpass = collections.Counter(); acq = collections.Counter(); rejlooks = []
with open(os.path.join(D, "fabric_ledger.jsonl"), encoding="utf-8", errors="replace") as fh:
    for line in fh:
        if '"LOOK"' not in line and '"ACQUISITION_PROPOSAL"' not in line: continue
        e = json.loads(line.strip().strip("\x00"))
        m = re.match(r"^[^ ]*?-(sentinel|acq)-(.+)@([^@]+)$", e["entry_id"])
        if not m: continue
        key = (m.group(2), m.group(3))
        if key in rej and m.group(1) == "sentinel": rejlooks.append((e["entry_id"], bk[key]["bucket"], bk[key]["screened_on"]))
        if e["recorded_on"] != TODAY: continue
        c = cls_of.get(key, "?")
        if m.group(1) == "sentinel":
            looks[c] += 1
            if "quality=PASS" in e["findings"]: qpass[c] += 1
        else: acq[c] += 1
print("12-10 sentinel looks by class", dict(looks), "quality PASS", dict(qpass), "acq proposals", dict(acq))
print("sentinel looks ever on an instrument now in a rejected bucket", len(rejlooks), rejlooks[:8])
for c in ("forex", "commodity"):
    nodes = [k for k,v in cls_of.items() if v == c]
    b = collections.Counter(bk[k]["bucket"] if k in bk else "NONE" for k in nodes)
    print(c, "nodes", len(nodes), "buckets", dict(b))
tt = json.load(open(os.path.join(D, "targeting_table.json"), encoding="utf-8"))
print("table", tt["generated_on"], collections.Counter(r["asset_class"] for r in tt["rows"]), collections.Counter(r.get("screen_status") for r in tt["rows"]))
print("table pinned", sum(1 for r in tt["rows"] if r.get("pinned")))
