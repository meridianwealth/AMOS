"""F118 / CL-1099 step 1: every MemoryError death on the promotion record. For each promotion attempt in
data/governance/promotion_acts.jsonl, each gate run in its record's mc.runs whose tail holds 'MemoryError':
the night, the gate, its verdict; and from data/governance/gate_verdicts.jsonl, the same gate's verdicts on
the same day and the next. Read-only.

    py -3.14 research/measure_cl1099_memoryerror.py [--live LIVE]
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--live", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
a = ap.parse_args()
L = Path(a.live)
rows = [json.loads(l) for l in open(L / "data/governance/promotion_acts.jsonl", encoding="utf-8") if l.strip()]
deaths, attempts, runs_seen = [], 0, 0
for r in rows:
    rec = ((r.get("event") or {}).get("record") or {})
    runs = ((rec.get("mc") or {}).get("runs") or {})
    if not runs:
        continue
    attempts += 1
    for g, run in runs.items():
        runs_seen += 1
        if "MemoryError" in str(run.get("tail") or ""):
            deaths.append({"t": r.get("t"), "gate": g, "verdict": run.get("verdict"),
                           "line": str(run.get("tail") or "").strip().splitlines()[-1][-80:]})
by = defaultdict(list)
for ln in open(L / "data/governance/gate_verdicts.jsonl", encoding="utf-8"):
    try:
        v = json.loads(ln)
    except ValueError:
        continue
    by[v.get("gate")].append((v.get("date") or v.get("on") or "", v.get("verdict")))
print(json.dumps({"promotion_attempts_with_runs": attempts, "gate_runs_seen": runs_seen,
                  "memoryerror_deaths": len(deaths)}))
for d in deaths:
    hist = sorted(by.get(d["gate"], []))
    same = [x[1] for x in hist if x[0] == d["t"]]
    green_total = sum(1 for x in hist if x[1] == "GREEN")
    d.update(verdicts_that_day=same, green_runs_ever=green_total, runs_ever=len(hist))
    print(json.dumps(d))
