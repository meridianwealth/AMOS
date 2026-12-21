"""CL-1296 measurement: replay the old and the proposed 'renewal stopped' rule over the live receipts.

Read-only. Prints to stdout. Inputs: the live harness ledger's HC.arch.ruled_behaviour receipts (their
own 'DUE N plant' token) and the live renewal store's run days. Usage: py -3.14 THIS LIVE_ROOT
"""
import datetime as dt
import json
import os
import re
import sys

root = sys.argv[1]
days = sorted({json.loads(l).get("run_on") for l in open(os.path.join(root, "data/health/ruled_behaviour/reruns.jsonl"), encoding="utf-8")})
nights = []
for l in open(os.path.join(root, "data/health/harness_ledger.jsonl"), encoding="utf-8"):
    r = json.loads(l)
    if r.get("question_id") != "HC.arch.ruled_behaviour":
        continue
    m = re.search(r"DUE (\d+) plant", r["detail"])
    nights.append((r["run_on"], int(m.group(1)) if m else None, "renewal stopped" in r["detail"]))

def d(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days

W = 2
old_n = new_n = 0
for i, (night, n, fired) in enumerate(nights):
    if n is None:
        continue
    last = max([x for x in days if x < night], default=None)
    old = bool(n) and (last is None or d(last, night) >= W)
    prior = [(p, k) for p, k, _ in nights[:i] if k and 1 <= d(p, night) <= W]
    new = bool(n) and any(last is None or last < p for p, _k in prior)
    old_n += old
    new_n += new
    if old or new or fired:
        print(night, "due", n, "last", last, "recorded", fired, "old", old, "new", new, "prior-due", prior)
print("nights", len(nights), "old fires", old_n, "new fires", new_n)
