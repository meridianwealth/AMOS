"""Classify every OPEN work order: why is it not retiring?"""
import json, os, sys, collections
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
os.chdir(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.health import fix_loop as fl
from adaptive_apex.health.closure_chain import latest_findings, latest_orders

H = "data/health"
RUN_ON = sys.argv[1] if len(sys.argv) > 1 else "2026-10-16"
orders = latest_orders(H)
findings = latest_findings(H)
by_cond = {}
for fid in sorted(findings, key=lambda k: str(findings[k].get("run_on", ""))):
    by_cond[fl.condition_key(fid)] = findings[fid]
cp, ap = fl.loop_paths(H)
rows = fl.fold(fl._rows(cp), fl._rows(ap))
ledger = fl._rows(os.path.join(H, "harness_ledger.jsonl"))

st = collections.Counter(o.get("status") for o in orders.values())
print("order statuses (latest row per id):", dict(st))
live = [o for o in orders.values() if o.get("status") in ("OPEN", "BLOCKED_STALE_LOCATOR")]
cls = collections.Counter(); tonight_c = collections.Counter(); ex = collections.defaultdict(list)
lens_c = collections.Counter(); qprefix = collections.Counter(); age = collections.Counter()
for o in live:
    rid = fl.row_id(o)
    cond = fl.condition_key(sorted(o.get("finding_ids"))[0])
    f = by_cond.get(cond) or {}
    qids = list(f.get("question_ids") or [])
    if not qids:
        k = "no question_ids on its finding"
        cls[k] += 1; ex[k].append(o["order_id"]); continue
    days = fl.detector_days(ledger, qids, RUN_ON, cond)
    last3 = [days[d] for d in sorted(days)[-3:]]
    tn = days.get(RUN_ON, "NO_RECEIPT_TONIGHT")
    tonight_c[tn] += 1
    r = rows.get(rid)
    rstate = r["state"] if r else "NO_ROW"
    k = f"tonight={tn} row={rstate} last3={'/'.join(last3)}"
    cls[k] += 1; ex[k].append((o["order_id"], qids[:2], (f.get("symptom") or "")[:90]))
    for q in qids[:1]:
        qprefix[".".join(q.split(".")[:2])] += 1
    age[o["order_id"][3:13]] += 1
print("live orders:", len(live))
print("tonight:", dict(tonight_c))
for k, v in cls.most_common():
    print(f"{v:4d}  {k}")
    for e in ex[k][:3]:
        print("        ", e)
print("question prefixes:", qprefix.most_common(25))
print("filed on:", sorted(age.items()))
