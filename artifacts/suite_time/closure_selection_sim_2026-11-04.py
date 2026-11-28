"""Simulate closure-based test selection (R-SUITE-TIME build 1) over the last 60
code commits as worlds. For each commit: the changed .py files under adaptive_apex/,
scripts/, tools/, tests/ are the change set; a test file is SELECTED when it changed
itself or its import closure (release_gates.module_graph + gate_modules on the test
text) meets the change set. Two readings per world: the selected share of the suite's
test files, and the MISS class: test files that NAME a changed file as text (a path
string, a subprocess target) without importing it, which closure selection cannot see.
Read-only; prints JSON. Seed is irrelevant: the worlds are the commits."""
import json, re, subprocess, sys, statistics
from pathlib import Path
ROOT = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance.release_gates import module_graph, closure, gate_modules  # noqa

graph = module_graph(ROOT)
tests = sorted(p for p in (ROOT / "tests").glob("test_*.py"))
tclos = {}; tnames = {}
pathre = re.compile(r"(?:adaptive_apex|scripts|tools)/[A-Za-z0-9_/]+\.py")
for t in tests:
    txt = t.read_text(encoding="utf-8", errors="replace")
    rel = t.relative_to(ROOT).as_posix()
    tclos[rel] = closure(gate_modules(ROOT, txt), graph)
    tnames[rel] = set(pathre.findall(txt))
shas = subprocess.run(["git", "log", "--format=%h", "-60", "--", "adaptive_apex", "scripts", "tools", "tests"],
                      cwd=ROOT, capture_output=True, text=True).stdout.split()
worlds = []
for sha in shas:
    files = subprocess.run(["git", "show", "--format=", "--name-only", sha], cwd=ROOT,
                           capture_output=True, text=True).stdout.split()
    chg = {f for f in files if f.endswith(".py") and f.split("/")[0] in ("adaptive_apex", "scripts", "tools", "tests")}
    if not chg:
        continue
    sel = {t for t in tclos if t in chg or (tclos[t] & chg)}
    named_only = {t for t in tclos if t not in sel and (tnames[t] & chg)}
    unreached = {f for f in chg if not f.startswith("tests/") and not any(f in c for c in tclos.values())}
    worlds.append({"sha": sha, "changed": len(chg), "selected": len(sel), "share": round(len(sel) / len(tclos), 4),
                   "named_not_selected": len(named_only), "changed_reached_by_no_test": len(unreached)})
shares = [w["share"] for w in worlds]
out = {"test_files": len(tclos), "worlds": len(worlds),
       "share_median": statistics.median(shares), "share_p90": sorted(shares)[int(0.9 * (len(shares) - 1))],
       "share_max": max(shares),
       "worlds_with_named_not_selected": sum(1 for w in worlds if w["named_not_selected"]),
       "named_not_selected_total": sum(w["named_not_selected"] for w in worlds),
       "worlds_with_change_no_test_reaches": sum(1 for w in worlds if w["changed_reached_by_no_test"]),
       "worlds": worlds}
print(json.dumps(out, indent=1))
