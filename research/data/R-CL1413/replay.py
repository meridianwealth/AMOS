"""CL-1413 replay: the built split over the last live plan's quota rows.

Read-only. Usage: py -3.14 research/data/R-CL1413/replay.py <live tree root>
queued = every instrument of the cut, creatable by the register (the loop
queues more; a symbol outside the cut is 'unbucketed').
"""
import json, os, sys
root = sys.argv[1]
sys.path.insert(0, os.getcwd())
from adaptive_apex.research import hunt_allocation as ha
from adaptive_apex.research import screening_stage as ss
cut = json.load(open(os.path.join(root, "data/prospecting/bucket_cut_v1.json"), encoding="utf-8"))
bo = dict(cut["bucket_of"])
reg = ss.read_register(os.path.join(root, ss.REGISTER))
queued = [(s, ss.resolve(s, {}, register=reg).creation_allowed) for s in sorted(bo)]
last = [p for p in ha.read_plans(os.path.join(root, "data/loop_state/bg_hunt_allocation.jsonl")) if p.get("kind") == "plan"][-1]
rows = last["quota"]["rows"]
owed, rep = ha.split_quota((rows, {"queue": len(rows)}), bucket_of=bo, queued=queued)
print("plan", last.get("run_on") or last.get("on"), "rows", len(rows), "owed", rep["owed"], "unreachable", rep["unreachable_count"])
print("first unreachable", json.dumps(rep["unreachable"][0])[:300] if rep["unreachable"] else None)
print("ebkt-001 creatable members", len(ha.quota_members("ebkt-001", bucket_of=bo, queued=queued)), "of", sum(1 for b in bo.values() if b == "ebkt-001"))
