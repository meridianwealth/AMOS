"""R-CL1248-1 step 1: the fabric's stage 4/5 grades on nights inside and outside
the two presence-refresh outage runs (onset rows 896 and 2404 of
data/prospecting/loop_progress.jsonl, measured by step1_replay.py).
Usage: py -3.14 research/data/R-CL1248-1/step1_stage_grades.py <live root>"""
import collections, json, os, sys
RUNS = (("2026-10-08", "2026-11-11"), ("2026-12-08", "9999"))
c = collections.Counter()
with open(os.path.join(sys.argv[1], "data/health/harness_ledger.jsonl"), encoding="utf-8", errors="replace") as fh:
    for line in fh:
        if '"H32.fabric.stage' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        q = r.get("question_id")
        if q not in ("H32.fabric.stage4_self", "H32.fabric.stage5_cross"):
            continue
        d = str(r.get("run_on"))
        c[(q, r.get("outcome"), any(a <= d <= b for a, b in RUNS))] += 1
for k, v in sorted(c.items()):
    print(f"{k[0]} {k[1]} inside_outage={k[2]}: {v}")
