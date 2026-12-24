"""Which hands CLOSED (released) on or after 2026-12-22 left fault rows that no record settles and nothing is
positioned to settle? Read-only; asked by amos-assistant 2026-12-24 (session A8, CL-1626's fold-reader owner).

Per row of each such cluster (tools/fold_clusters.py CLUSTERS), through the repo's own readers:
  SETTLED   Status not OPEN and in CL_DISPOSITION (the close runner wrote it)
  NOTED     Status not OPEN, not in CL_DISPOSITION, DONE in a committed fold note (built; only a passing close settles it)
  STATUSONLY Status not OPEN, in neither (nothing records its fold)
  OPEN      Status reads OPEN (open work, not this pattern)
Per cluster: its CURRENT hand (assignments.current), and its newest close job's state (assignments.close_jobs).
A cluster is STRANDED when it has a NOTED or STATUSONLY row, no OPEN hand, and no close QUEUED or RUNNING.
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
import fold_clusters as FC  # noqa: E402
from adaptive_apex.governance import assignments as AS  # noqa: E402
from adaptive_apex.governance.id_registry import CL_DISPOSITION  # noqa: E402

SINCE = sys.argv[1] if len(sys.argv) > 1 else "2026-12-22"
rows = [json.loads(l) for l in open(AS.ledger_path(), encoding="utf-8") if l.strip()]
swept = collections.OrderedDict()
for r in rows:
    if r.get("event") == "closed" and r.get("on", "") >= SINCE:
        swept.setdefault(r["cluster"], []).append(r)

state = AS.load()
jobs = AS.close_jobs()
by_cluster = collections.defaultdict(list)
for j in jobs.values():
    c = j["cluster"] if isinstance(j, dict) else j.cluster
    by_cluster[c].append(j)

with FC.one_read():
    idx = FC._index()
    noted = FC._noted_ids(state=state)
    by_local = {i.local: i for i in idx.issuances if i.prefix == "CL" and i.is_active}
    clusters = {c.key: c for c in FC.CLUSTERS}
    out = []
    for key, evs in swept.items():
        c = clusters.get(key)
        if c is None:
            out.append({"cluster": key, "note": "not in CLUSTERS"})
            continue
        cls = collections.Counter()
        per = {}
        for rid in c.rows:
            i = by_local.get(rid)
            if i is None:
                k = "INACTIVE"
            elif FC.status_reads_open(i):
                k = "OPEN"
            elif rid in CL_DISPOSITION:
                k = "SETTLED"
            elif rid in noted:
                k = "NOTED"
            else:
                k = "STATUSONLY"
            cls[k] += 1
            per[rid] = k
        cur = AS.current(key, state=state)
        js = sorted(by_cluster.get(key, []), key=lambda j: j["id"] if isinstance(j, dict) else j.id)
        newest = js[-1] if js else None
        jstate = (newest["state"] if isinstance(newest, dict) else newest.state) if newest else None
        jid = (newest["id"] if isinstance(newest, dict) else newest.id) if newest else None
        live_close = jstate in ("QUEUED", "RUNNING")
        unsettled = [r for r, k in per.items() if k in ("NOTED", "STATUSONLY")]
        out.append({"cluster": key, "released_on": [e["on"] for e in evs], "why": (evs[-1].get("why") or "")[:90],
                    "rows": dict(cls), "unsettled": unsettled,
                    "hand": (f"{cur.session}#{cur.number} {cur.state}" if cur else None),
                    "newest_close": f"{jid} {jstate}" if jid else None,
                    "stranded": bool(unsettled) and not (cur and cur.state == "OPEN") and not live_close})

print(json.dumps({"since": SINCE, "clusters_released": len(out),
                  "stranded": [o for o in out if o.get("stranded")],
                  "unsettled_but_covered": [o for o in out if o.get("unsettled") and not o.get("stranded")],
                  "all": out}, indent=1))
