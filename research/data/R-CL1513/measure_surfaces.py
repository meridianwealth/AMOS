"""CL-1513 (F277, session A14, 2026-12-24): is R-CL1086-2's confirm on a rulings surface? Read-only."""
import sys, os
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A14")
from adaptive_apex.alerts import rulings as R
live = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
for repo in (live,):
    P = R.provisionals(repo, run_on="2026-12-24")
    hit = [r for r in P if "1086" in (r.get("id") or "") or "R-CL1086-2" in (r.get("text") or "")]
    print("provisionals", len(P), "matching 1086:", [(r["id"], r["standing"], r["settled"], r["made_on"]) for r in hit])
    pl = R.presentation_list(repo, run_on="2026-12-24")
    print("presentation", len(pl), [r["id"] for r in pl if "1086" in r["id"] or "R-CL1086-2" in r["text"]])
q = R.queue(live)
def blob(i): return " ".join(str(getattr(i,a,"")) for a in ("id","title","waits_on","proposed"))
print("queue", len(q), [(i.id, i.title[:90]) for i in q if "1086" in blob(i) or "1513" in blob(i) or "1801" in blob(i)])
