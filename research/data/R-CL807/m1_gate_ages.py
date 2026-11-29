"""R-CL807 M1: per interval, the two staleness readings on the live data gate record.

Read-only. Reads <root>/data/loop_state/bg_data_gate.json (the live store) and prints,
per interval, the age-in-days distribution of stale_age_days, the same age in BARS
(age_days * bars-per-day at the interval: an upper bound, calendar not applied), and
the stale_missing_bars excess. Usage: py -3.14 m1_gate_ages.py <root>
"""
import json, re, sys
from collections import defaultdict

root = sys.argv[1]
d = json.load(open(root + "/data/loop_state/bg_data_gate.json", encoding="utf-8"))
BPD = {"15m": 96, "1h": 24, "4h": 6, "8h": 3, "1d": 1, "daily": 1}
age = defaultdict(list); exc = defaultdict(list); breach = defaultdict(lambda: [0, 0])
for key, rec in d["records"].items():
    iv = key.split("@")[1] if "@" in key else "?"
    for f in (rec.get("decision") or {}).get("findings", []):
        if f["check"] == "stale_age_days":
            m = re.search(r"is (-?\d+)d old", f["measured"])
            if m:
                age[iv].append(int(m.group(1)))
            if f["breach"]:
                breach[iv][0] += 1
        if f["check"] == "stale_missing_bars":
            m = re.match(r"(\d+) newest bar", f["measured"])
            if m:
                exc[iv].append(int(m.group(1)))
            if f["breach"]:
                breach[iv][1] += 1
print("run_on", d.get("run_on"), "records", len(d["records"]))
def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None
for iv in sorted(set(age) | set(exc)):
    a = age[iv]; e = exc[iv]
    print(f"{iv}: n_age={len(a)} age_days p50={q(a,.5)} p90={q(a,.9)} p99={q(a,.99)} max={max(a) if a else None}"
          f" | >2d={sum(x>2 for x in a)} >7d={sum(x>7 for x in a)} >30d={sum(x>30 for x in a)}"
          f" | max age in bars<= {max(a)*BPD.get(iv,1) if a else None}"
          f" | missing-at-fetch n={len(e)} max={max(e) if e else None}"
          f" | breaches age={breach[iv][0]} missing(shadow)={breach[iv][1]}")
