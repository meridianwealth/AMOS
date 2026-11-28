"""Does any fault-log row name an open order, its condition, or its question id?"""
import json, os, sys, re, collections
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
os.chdir(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.health import fix_loop as fl
from adaptive_apex.health.closure_chain import latest_findings, latest_orders
from adaptive_apex.governance.id_registry import FAULT_LOG_HEADER, _cells, CL_DISPOSITION

F = os.path.expanduser("~/Documents/AMOS-vault/05-build/open-items.md")
text = open(F, encoding="utf-8").read().splitlines()
start = next(i for i, l in enumerate(text) if l.startswith("| ID | Fault"))
cl = {}
for l in text[start + 2:]:
    if not l.startswith("|"):
        break
    c = _cells(l)
    c = [x.strip() for x in c]; c[0] = c[0].strip("*")
    if len(c) == len(FAULT_LOG_HEADER) and c[0].startswith("CL-"):
        cl[c[0]] = dict(zip(FAULT_LOG_HEADER, c))
stat = collections.Counter(re.split(r"[ \u2014(-]", v["Status"].strip("* "))[0] for v in cl.values())
print("fault rows:", len(cl), "status heads:", stat.most_common(8))

H = "data/health"
orders = latest_orders(H); findings = latest_findings(H)
by_cond = {}
for fid in sorted(findings, key=lambda k: str(findings[k].get("run_on", ""))):
    by_cond[fl.condition_key(fid)] = findings[fid]
ledger = fl._rows(os.path.join(H, "harness_ledger.jsonl"))
live = [o for o in orders.values() if o.get("status") in ("OPEN", "BLOCKED_STALE_LOCATOR")]
hits = []
blob = {k: " ".join(v.values()) for k, v in cl.items()}
for o in live:
    cond = fl.condition_key(sorted(o.get("finding_ids"))[0])
    f = by_cond.get(cond) or {}
    qids = list(f.get("question_ids") or [])
    keys = [o["order_id"], cond] + [q for q in qids if len(q) > 5]
    # a module path from the symptom (CAP.G8 orphans name a file)
    m = re.findall(r"adaptive_apex/[\w/]+\.py", f.get("symptom") or "")
    keys += m
    named = sorted({clid for clid, b in blob.items() for k in keys if k and k in b})
    days = fl.detector_days(ledger, qids, "2026-10-16", cond) if qids else {}
    tn = days.get("2026-10-16", "NO_RECEIPT")
    if named:
        hits.append((o["order_id"], tn, qids[:2], [(c, cl[c]["Status"][:40], cl[c]["Register row"][:20]) for c in named][:4]))
print("live orders named by a fault row:", len(hits), "of", len(live))
for h in hits:
    print(" ", h)
print("CL_DISPOSITION entries:", len(CL_DISPOSITION))
