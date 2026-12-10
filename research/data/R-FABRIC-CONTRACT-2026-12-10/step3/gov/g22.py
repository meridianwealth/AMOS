import sys, pathlib
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A6")
from adaptive_apex.governance.import_closure import closure
R = pathlib.Path(r"C:\dev\AdaptiveApex\wt-A6")
for j in ["adaptive_apex/research/judge.py"]:
    got, _ = closure([R / j], R, follow_subprocesses=False)
    rels = sorted(f.relative_to(R).as_posix() for f in got if str(f).startswith(str(R)))
    print(j, "closure", len(rels), "condition_stamps in closure:", any("condition_stamps" in r for r in rels))
    hits = [r for r in rels if "stamp" in (R / r).read_text(encoding="utf-8", errors="replace").lower() and r.endswith(".py")]
    print(" closure files mentioning 'stamp':", hits[:20])
