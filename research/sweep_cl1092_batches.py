"""F118 / CL-1092: put each UNOWNED failing node of the routed table into one batch, by its kind, its tail
and its run history (rules below, applied in order; the first that matches wins). Read-only.

    py -3.14 research/sweep_cl1092_batches.py ROUTE.jsonl SWEEP.jsonl HIST.jsonl > batches.json
"""
import json
import sys
from collections import defaultdict

route = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
sweep = {json.loads(l)["node"]: json.loads(l) for l in open(sys.argv[2], encoding="utf-8") if l.strip()}
hist = {json.loads(l)["gate"]: json.loads(l) for l in open(sys.argv[3], encoding="utf-8") if l.strip()}
B = defaultdict(list)
for r in route:
    if r["key"] != "UNOWNED":
        continue
    n, tail = r["node"], sweep[r["node"]].get("tail") or ""
    g = n[5:]
    h = hist.get(g, {})
    if not n.startswith("gate:"):
        b = "TESTS"
    elif r["kind"] == "REFUSED":
        b = "REFUSED_ARGS"
    elif r["kind"] == "BLOB_PIN" or "old text found 0 times" in tail:
        b = "STALE_PIN"
    elif "MemoryError" in tail:
        b = "MEMORY"
    elif "EODHD_API_KEY" in tail:
        b = "NO_VENDOR_KEY"
    elif "exit status 128" in tail or "held file" in tail or ("exit status 1." in tail and "commit" in tail):
        b = "SCRATCH_GIT"
    elif r["kind"] == "TIMEOUT" and h.get("green", 0) == 0:
        b = "TIMEOUT_NEVER_GREEN"
    elif r["kind"] == "TIMEOUT":
        b = "TIMEOUT_OUTGREW_900"
    elif h.get("green", 0) == 0:
        b = "RED_NEVER_GREEN"
    else:
        b = "RED_WAS_GREEN"
    B[b].append({"node": n, "kind": r["kind"], "green": h.get("green"), "green_med_s": h.get("green_med_s"),
                 "tail": tail[-120:]})
print(json.dumps({k: v for k, v in sorted(B.items())}, indent=1))
