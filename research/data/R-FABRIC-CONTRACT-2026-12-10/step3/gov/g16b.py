import json, re
D = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\prospecting"
pr = json.load(open(D + r"\presence_records.json", encoding="utf-8"))
for r in pr["records"]:
    if re.search("returns", r.get("source_citation") or "", re.I): print("PR", r["family"], r["instrument"], r["tier"], (r["source_citation"])[:400]); 
tt = json.load(open(D + r"\targeting_table.json", encoding="utf-8"))
for r in tt["rows"]:
    if "return" in r["screen_ref"]: print("SR", r["instrument"], r["screen_ref"][:400])
import collections
print(collections.Counter(r["tier"] for r in pr["records"]))
