"""CL-1413 measure: which quota rows can any bucket member carry?

Read-only. Usage: py -3.14 research/data/R-CL1413/measure.py <live tree root>
Reads data/prospecting/bucket_cut_v1.json, bucket_odds_v1.json,
data/loop_state/bg_progress.jsonl, bg_hunt_allocation.jsonl and the
screening register (screening_stage.REGISTER) under the root given.
"""
import collections
import json
import os
import sys

root = sys.argv[1]
sys.path.insert(0, os.getcwd())
from adaptive_apex.research import hunt_allocation as ha  # noqa: E402
from adaptive_apex.research import screening_stage as ss  # noqa: E402
from adaptive_apex.prospecting import family_coverage as fc  # noqa: E402

cut = json.load(open(os.path.join(root, "data/prospecting/bucket_cut_v1.json"), encoding="utf-8"))
bucket_of = dict(cut["bucket_of"])
odds = ha.odds_from_store(json.load(open(os.path.join(root, "data/prospecting/bucket_odds_v1.json"), encoding="utf-8")))
reg = ss.read_register(os.path.join(root, ss.REGISTER))
prog = os.path.join(root, "data/loop_state/bg_progress.jsonl")
plans = ha.read_plans(os.path.join(root, "data/loop_state/bg_hunt_allocation.jsonl"))
last = [p for p in plans if p.get("kind") == "plan"][-1]
families = sorted({r["family"] for p in plans if p.get("kind") == "plan"
                   for r in (p.get("quota") or {}).get("rows", [])} |
                  {f for (f, _b) in fc.coverage_matrix(prog, bucket_of=bucket_of)})
print("cut", cut.get("version"), "cut_on", cut.get("cut_on"))
by_b = collections.defaultdict(list)
for s, b in bucket_of.items():
    by_b[b].append(s)
for b, mem in sorted(by_b.items()):
    st = collections.Counter(ss.resolve(s, {}, register=reg).status for s in mem)
    fails = [s for s in mem if not ss.resolve(s, {}, register=reg).creation_allowed]
    print(f"bucket {b}: {len(mem)} members, register status {dict(st)}, creation refused {fails[:5]}")
print("last plan", last.get("run_on") or last.get("on"), "phase", last.get("phase"))
rows = last["quota"]["rows"]
print("last plan quota rows", len(rows), "buckets", collections.Counter(r["bucket"] for r in rows))
print("quota report", {k: v for k, v in last["quota"].items() if k not in ("rows", "deferred_rows")})
for r in rows:
    mem = by_b.get(r["bucket"], [])
    ok = [s for s in mem if ss.resolve(s, {}, register=reg).creation_allowed]
    if not ok:
        print("  UNREACHABLE", r["family"], r["bucket"], "members", mem)
q = [p for p in plans if p.get("kind") == "sweep_end" and p.get("phase") == "2026-Q4"]
print("Q4 sweep_end", len(q), "with quota_spent", sum(1 for p in q if p.get("quota_spent")))
