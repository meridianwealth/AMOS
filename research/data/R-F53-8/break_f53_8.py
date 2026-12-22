"""F53 hand #8 break test (session A10, 2026-12-22): attacks on the R-CL1159-1 switch-on. Read-only; writes one
JSON record beside this file. Run: py -3.14 research/data/R-F53-8/break_f53_8.py"""
import ast, json, random, subprocess, sys
from datetime import date, timedelta
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from adaptive_apex.health import s42_instruments as S, milestone_score as M

out = {}
# 1. the check's own claim: O5h holds ~5% false-MET under the null with the SHIPPED group_sequential,
#    and varies the world size: 1, 4, 12 and 13 windows (seed fixed a priori).
rng = random.Random(20261222)
d0 = date(2026, 11, 17)
def world(nwin, mu):
    n = S.WINDOW * nwin
    return [((d0 + timedelta(days=i)).isoformat(), rng.gauss(mu, 0.00992), 0.0) for i in range(n)]
for nwin in (1, 4, 12, 13):
    met = 0; N = 1000
    for _ in range(N):
        # buy-and-hold flat 0 -> comparator is cash; book excess = book
        if S.group_sequential(world(nwin, 0.0))[0] == S.MET:
            met += 1
    out[f"null_met_rate_{nwin}_windows"] = met / N
# window rule (O0, read every window) on the same null at 12 windows, the rate the ruling replaced
fp = 0
for _ in range(1000):
    ws = S.windows(world(12, 0.0))
    fp += any(w.met for w in ws)
out["null_window_rule_any_of_12"] = fp / 1000
# 4. the obvious fix (flip the switch only): fingerprint would not move, so readings would pool
head = subprocess.run(["git", "show", "28488de90:adaptive_apex/health/milestone_score.py"], cwd=ROOT,
                      capture_output=True, text=True, encoding="utf-8").stdout
import importlib.util, types
spec = importlib.util.spec_from_loader("ms_head", loader=None)
ms_head = types.ModuleType("adaptive_apex.health.ms_head"); ms_head.__package__ = "adaptive_apex.health"; ms_head.__file__ = str(ROOT / "adaptive_apex/health/milestone_score.py")
sys.modules[ms_head.__name__] = ms_head
exec(compile(head, "ms_head", "exec"), ms_head.__dict__)
S.S11_GROUP_SEQUENTIAL = True
out["flip_only_fingerprint"] = ms_head.criteria_fingerprint()
out["flip_only_version"] = ms_head.CRITERIA_VERSION
out["built_fingerprint"] = M.criteria_fingerprint()
out["built_version"] = M.CRITERIA_VERSION
# 7. every reader of the switch, on the AST
readers = []
for base in ("adaptive_apex", "scripts", "tools", "tests"):
    for p in (ROOT / base).rglob("*.py"):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr == "S11_GROUP_SEQUENTIAL":
                readers.append(f"{p.relative_to(ROOT).as_posix()}:{node.lineno}")
            if isinstance(node, ast.Constant) and node.value == "S11_GROUP_SEQUENTIAL":
                readers.append(f"{p.relative_to(ROOT).as_posix()}:{node.lineno} (string)")
out["switch_readers_ast"] = sorted(readers)
# 5. where I did not write the tests: the live store, both rules
live = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
for on in (True, False):
    S.S11_GROUP_SEQUENTIAL = on
    r = M.read_value_proposition(live, "2026-12-22", "value proposition")
    out[f"live_s1_1_switch_{on}"] = [r.state, r.reason, r.detail[:120]]
S.S11_GROUP_SEQUENTIAL = True
(Path(__file__).parent / "break_f53_8.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps(out, indent=1, sort_keys=True))
