"""R-CL1186-1 step 1: every release stamp's suite comparison, read-only."""
import json, sys
from pathlib import Path
R = Path(sys.argv[1])
by_commit = {}
rows = []
for d in sorted(R.iterdir()):
    p = d / "RELEASE.json"
    if not p.is_file():
        continue
    s = json.loads(p.read_text(encoding="utf-8"))
    g = s.get("gate") or {}
    c = g.get("comparison") or {}
    col = c.get("collected") or {}
    runs = c.get("runs") or {}
    rows.append((d.name, s.get("commit", "")[:8], g.get("baseline"), g.get("status"), c.get("status"),
                 col.get("base"), col.get("candidate"), (runs.get("base") or {}).get("exit"),
                 (runs.get("base") or {}).get("collected"), (runs.get("base") or {}).get("seconds"),
                 len(g.get("new_failures") or []), len(c.get("blind_spot") or []),
                 len(c.get("new_failing") or []), len(c.get("new_items") or [])))
    by_commit[d.name] = col.get("candidate")
print("release commit baseline gate cmp base_coll cand_coll base_exit base_run_coll base_s new blind new_failing new_items base_own_cand_coll")
for r in rows:
    print(*r, by_commit.get(r[2]))
