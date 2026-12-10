import sys, json
exec(open(sys.argv[2], encoding="utf-8").read().split("res = {}")[0])
def anyhit(c):
    return c is not None and (row("O1", c) or row("O3", c))
out = []
for r in sorted(want, key=lambda x: int(x[3:])):
    c = cells.get(r)
    if c is None or not anyhit(c): continue
    out.append({"id": r, "fault": c[1], "where": c[2], "today": c[3], "why": c[5], "needs": c[7] if len(c) > 7 else ""})
from adaptive_apex.governance.gate_report import write_record
write_record(json.dumps(out, indent=1, ensure_ascii=False), sys.argv[3])
print(len(out))
