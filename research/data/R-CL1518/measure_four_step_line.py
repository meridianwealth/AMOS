"""CL-1518 step 2 (read-only): has the CL-863 declared exception ('**Four-step: step k of 4**') become a
bypass? For each note that carries the line: does it conform on R-24 (c) anyway, and how old is the
note's first commit."""
import json, os, re, subprocess, sys, datetime as dt
sys.path.insert(0, "tools")
import r24_conformance as R
root = sys.argv[1]
rows = []
for f in sorted(os.listdir(os.path.join(root, "research"))):
    if not (f.startswith("R-") and f.endswith(".md")):
        continue
    t = open(os.path.join(root, "research", f), encoding="utf-8", errors="replace").read()
    k = R.four_step_step(t)
    if k is None:
        continue
    first = subprocess.run(["git", "log", "--diff-filter=A", "--format=%cs", "--", "research/" + f],
                           capture_output=True, text=True, cwd=root).stdout.split()
    miss = R.note_conforms(R.note_legs(t))
    rows.append({"note": f, "declares_step": k, "first_commit": first[-1] if first else None,
                 "legs_missing": miss})
today = dt.date(2026, 12, 22)
age = lambda r: (today - dt.date.fromisoformat(r["first_commit"])).days if r["first_commit"] else None
out = {"declaring": len(rows),
       "declaring_and_missing_a_leg": sum(1 for r in rows if r["legs_missing"]),
       "declaring_missing_older_than_14d": [r["note"] for r in rows if r["legs_missing"] and (age(r) or 0) > 14],
       "rows": rows}
print(json.dumps(out, indent=1))
