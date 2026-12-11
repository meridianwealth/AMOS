"""CL-1433 step 1, C-O9 leg: the creation half of P-R23's latency, by family.
    py -3.14 research/R-CL1433-gate/measure_spawn_to_pass.py LIVE_REPO
spawn = the KC4 pool's first REGISTERED row for a strategy id (its `date`);
passed = data/tester/registry.jsonl `verified_on`. Also: kc4 screen re-screen
overlap (window bars vs days between repeat screens of one instrument+rule)."""
import json, re, sys
from collections import defaultdict
from datetime import date
from pathlib import Path
R = Path(sys.argv[1])
spawn = {}; fam = {}; screens = defaultdict(list)
with open(R / "data/trials/kc4_pool.jsonl", encoding="utf-8") as f:
    for line in f:
        try: e = json.loads(line)
        except ValueError: continue
        sid = e.get("strategy_id"); d = (e.get("date") or "")[:10]
        if sid and e.get("event") == "REGISTERED" and d:
            if sid not in spawn or d < spawn[sid]: spawn[sid] = d; fam[sid] = e.get("family")
        t = e.get("trial_id") or ""
        if e.get("event") == "RESOLVED" and t.startswith("SCREEN-"):
            key = re.sub(r"-\d{4}-\d{2}-\d{2}.*$", "", t)
            screens[key].append((d, "edge present" in (e.get("result_summary") or "")))
reg = {}
for line in open(R / "data/tester/registry.jsonl", encoding="utf-8"):
    try: e = json.loads(line)
    except ValueError: continue
    if e.get("verified_on"): reg[e["strategy_id"]] = (e["verified_on"], e.get("family"))
rows = []
for sid, (v, fm) in reg.items():
    if sid in spawn:
        rows.append(((date.fromisoformat(v) - date.fromisoformat(spawn[sid])).days, sid, fm, spawn[sid], v))
rows.sort()
print("admitted", len(reg), "with a spawn row", len(rows))
for r in rows: print(" ", r)
by = defaultdict(list)
for r in rows: by[r[2]].append(r[0])
for k, v in sorted(by.items()): print("family", k, "n", len(v), "median days", sorted(v)[len(v)//2])
gaps = []; pp = [0, 0]
for k, v in screens.items():
    v.sort()
    for (d0, p0), (d1, p1) in zip(v, v[1:]):
        g = (date.fromisoformat(d1) - date.fromisoformat(d0)).days
        gaps.append(g)
        if p0: pp[0] += 1; pp[1] += p1
gaps.sort()
print("screen keys", len(screens), "repeat pairs", len(gaps),
      "gap days median", gaps[len(gaps)//2] if gaps else None, "max", gaps[-1] if gaps else None)
print("present->present on next repeat", pp[1], "of", pp[0])
