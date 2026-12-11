import json
root = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\prospecting"
b = json.load(open(root + r"\screen_buckets.json", encoding="utf-8"))
s = json.load(open(root + r"\universe_u-2026-12-11.json", encoding="utf-8"))
snap = {n["instrument"] for n in s["nodes"]}
exp = sorted(v["instrument"] for v in b["verdicts"] if v["bucket"]=="approved" and v["valid_until"]<"2026-12-11")
rev = [e for e in exp if (e[3:6]+e[0:3]+".FOREX") in snap]
print(len(exp), "reverse-spelling in snapshot:", len(rev)); print(exp)
# when did they leave the snapshot?
import glob, os
last = {}
for f in sorted(glob.glob(root + r"\universe_u-2026-*.json")):
    d = os.path.basename(f)[11:21]
    try: ns = {n["instrument"] for n in json.load(open(f, encoding="utf-8"))["nodes"]}
    except Exception as e: continue
    for e in exp:
        if e in ns: last[e] = d
import collections
print(collections.Counter(last.values()), len(exp)-len(last), "never in any snapshot")
