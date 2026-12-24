"""R-CL1652-2 step 1 measurement (session A2, 2026-12-24). Read-only.

Weekly looks and finds of creation, from the LIVE tree's data/loop_state/bg_progress.jsonl, by the
same rule learning_control.weekly_report uses (a charged, non-relook family cell; a find is
"FINAL PASS" in the outcome), ignoring the control tag (no control rows exist before adoption).
Run: py -3.14 research/data/R-CL1652-2/m1.py <path to bg_progress.jsonl>
"""
import json, sys, statistics
sys.path.insert(0, ".")
from adaptive_apex.health.learning_control import _week
from adaptive_apex.research.cost_relook import is_relook_row
from adaptive_apex.research.hunt_allocation import arm_of_cell_key, is_charged

weeks = {}
bad = 0
with open(sys.argv[1], encoding="utf-8") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except ValueError:
            bad += 1
            continue
        cell = str(r.get("cell", ""))
        if "|" not in cell or arm_of_cell_key(cell) is None or not is_charged(r) or is_relook_row(r):
            continue
        wk = _week(r.get("t", ""))
        if wk is None:
            continue
        w = weeks.setdefault(wk, [0, 0])
        w[0] += 1
        w[1] += int("FINAL PASS" in str(r.get("outcome", "")))
print("week      looks  finds")
for wk, (n, k) in sorted(weeks.items()):
    print(f"{wk}  {n:6d}  {k:4d}")
ks = [k for _, k in weeks.values()]
full = sorted(weeks.items())[1:-1]
fk = [k for _, (n, k) in full]
fn = [n for _, (n, k) in full]
print(f"weeks {len(weeks)}, unparsable lines {bad}")
print(f"full weeks (first and last dropped): {len(full)}; finds/week mean {statistics.mean(fk):.3f} "
      f"sd {statistics.pstdev(fk):.3f}; looks/week mean {statistics.mean(fn):.0f}; "
      f"finds/1000 looks {1000*sum(fk)/sum(fn):.4f}; weeks with 0 finds {sum(1 for k in fk if k == 0)}")
