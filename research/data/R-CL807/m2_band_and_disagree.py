"""R-CL807 M2: the series in the 3-30 day band, and where the two staleness checks disagree.

Read-only over <root>/data/loop_state/bg_data_gate.json. Usage: py -3.14 m2_band_and_disagree.py <root>
"""
import json, re, sys
root = sys.argv[1]
d = json.load(open(root + "/data/loop_state/bg_data_gate.json", encoding="utf-8"))
band, dis = [], []
for key, rec in sorted(d["records"].items()):
    fs = {f["check"]: f for f in (rec.get("decision") or {}).get("findings", [])}
    a, s = fs.get("stale_age_days"), fs.get("stale_missing_bars")
    m = re.search(r"is (-?\d+)d old", a["measured"]) if a else None
    age = int(m.group(1)) if m else None
    if age is not None and 2 < age <= 30:
        band.append((key, age, s["measured"] if s else "-", rec.get("cells")))
    if a and s and bool(a["breach"]) != bool(s["breach"]):
        dis.append((key, a["breach"], a["measured"], s["breach"], s["measured"]))
from collections import Counter
print("BAND 3-30d:", len(band), "by age:", sorted(Counter(b[1] for b in band).items()))
print("BAND 8-30d, listed:")
for b in band:
    if b[1] > 7: print("  ", b)
print("DISAGREE (age breach vs missing-bars breach):", len(dis))
for x in dis: print("  ", x)
