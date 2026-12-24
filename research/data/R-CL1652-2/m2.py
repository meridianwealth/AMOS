"""R-CL1652-2 step 1 measurement 2 (session A2, 2026-12-24). Read-only.
Outcome classes of charged, non-relook family looks per ISO week (the weekly_report look rule), to
see which intermediate stage a look can reach and how often: a faster endpoint than FINAL PASS.
Run: py -3.14 research/data/R-CL1652-2/m2.py <bg_progress.jsonl>"""
import collections, json, re, sys
sys.path.insert(0, ".")
from adaptive_apex.health.learning_control import _week
from adaptive_apex.research.cost_relook import is_relook_row
from adaptive_apex.research.hunt_allocation import arm_of_cell_key, is_charged

def klass(o):
    o = re.sub(r"[0-9.+\-e]+", "#", str(o))
    return o[:60]

tot = collections.Counter(); wk = collections.defaultdict(collections.Counter)
for line in open(sys.argv[1], encoding="utf-8"):
    try:
        r = json.loads(line)
    except ValueError:
        continue
    cell = str(r.get("cell", ""))
    if "|" not in cell or arm_of_cell_key(cell) is None or not is_charged(r) or is_relook_row(r):
        continue
    k = klass(r.get("outcome", ""))
    tot[k] += 1
    w = _week(r.get("t", ""))
    if w and w >= "2026-W43" and w <= "2026-W51":
        wk[w][k] += 1
print("outcome classes, all charged looks:")
for k, n in tot.most_common(30):
    print(f"{n:8d}  {k}")
print("\nper week (W43-W51), top classes:")
for w in sorted(wk):
    print(w, dict(wk[w].most_common(6)))

print("\nper week: looks reaching the judge (any 'judged:' outcome) and holdout-discipline reads")
for w in sorted(wk):
    j = sum(n for k, n in wk[w].items() if k.startswith("judg#d"))
    h = sum(n for k, n in wk[w].items() if k.startswith("holdout"))
    print(w, "judged", j, "holdout", h, "looks", sum(wk[w].values()))
