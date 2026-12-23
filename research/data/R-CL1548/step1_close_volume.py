"""R-CL1548 step 1: close volume and outcomes, from the live close queue record (read-only):
how many closes a reviewer team would face per day, and what the close itself returns.
No clock: the window is the record's own dates."""
import json, pathlib, collections, sys
LIVE = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
p = LIVE / "data/governance/close_queue.jsonl"
import hashlib
raw = p.read_bytes()
rows = [json.loads(l) for l in raw.decode("utf-8", "replace").splitlines() if l.strip()]
ev = collections.Counter(r["event"] for r in rows)
sub_days = collections.Counter(str(r["t"])[:10] for r in rows if r["event"] == "submitted")
fin = [r for r in rows if r["event"] == "finished"]
last14 = sorted(sub_days)[-14:]
out = {"record": "data/governance/close_queue.jsonl", "sha256_prefix": hashlib.sha256(raw).hexdigest()[:12],
       "first": rows[0]["t"], "last": rows[-1]["t"], "events": dict(ev),
       "finished_outcomes": dict(collections.Counter(str(r.get("outcome")) for r in fin)),
       "distinct_clusters_submitted": len({r.get("cluster") for r in rows if r["event"] == "submitted"}),
       "submits_last14": {d: sub_days[d] for d in last14},
       "submits_per_day_last14": round(sum(sub_days[d] for d in last14) / len(last14), 1)}
print(json.dumps(out, indent=1))
