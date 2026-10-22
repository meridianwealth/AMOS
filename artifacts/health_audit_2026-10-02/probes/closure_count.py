"""Read-only: import closures of the standing loops + function counts."""
import ast, pathlib, sys, json
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True
from adaptive_apex.governance.import_closure import closure

LOOPS = {"creation": "scripts/loop_background.py",
         "tester": "scripts/loop_tester.py",
         "fabric": "scripts/loop_fabric.py"}
OTHER = {"cost_sensitivity": "scripts/cost_sensitivity_weekly.py",
         "venue_fees": "scripts/venue_fee_measure.py",
         "executor": "scripts/loop_executor.py",
         "assurance": "scripts/run_full_assurance.py"}

def funcs(path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return []
    out = []
    class V(ast.NodeVisitor):
        def __init__(s): s.stack = []
        def visit_FunctionDef(s, n):
            out.append((".".join(s.stack + [n.name]), n.lineno,
                        any(isinstance(d, ast.Name) and d.id == "property" for d in n.decorator_list)))
            s.stack.append(n.name); s.generic_visit(n); s.stack.pop()
        visit_AsyncFunctionDef = visit_FunctionDef
        def visit_ClassDef(s, n):
            s.stack.append(n.name); s.generic_visit(n); s.stack.pop()
    V().visit(tree)
    return out

res = {}
allfiles = set()
per = {}
for name, entry in {**LOOPS, **OTHER}.items():
    for follow in (True, False):
        files, mods = closure([REPO / entry], REPO, follow_subprocesses=follow)
        n_fn = sum(len(funcs(f)) for f in files)
        res[(name, follow)] = (len(files), n_fn)
        if follow:
            per[name] = files
for k, v in res.items():
    print(k, "files", v[0], "functions", v[1])
three = set().union(*(per[n] for n in LOOPS))
print("UNION three loops (with subprocessed scripts): files", len(three),
      "functions", sum(len(funcs(f)) for f in three))
aa = [f for f in three if "adaptive_apex" in f.parts]
sc = [f for f in three if "scripts" in f.parts]
print("  of which adaptive_apex files", len(aa), "fns", sum(len(funcs(f)) for f in aa),
      "; scripts files", len(sc), "fns", sum(len(funcs(f)) for f in sc))
six = set().union(*per.values())
print("UNION all 6 daemons + assurance: files", len(six), "functions", sum(len(funcs(f)) for f in six))
# whole first-party package
allpy = [p for p in (REPO / "adaptive_apex").rglob("*.py")]
print("adaptive_apex total files", len(allpy), "functions", sum(len(funcs(f)) for f in allpy))
outside = [p for p in allpy if p.resolve() not in six]
print("adaptive_apex files in NO daemon/assurance closure:", len(outside),
      "functions", sum(len(funcs(f)) for f in outside))
outside3 = [p for p in allpy if p.resolve() not in three]
print("adaptive_apex files outside the THREE loops' closure:", len(outside3),
      "functions", sum(len(funcs(f)) for f in outside3))
# membership of the claimed-dark modules
for m in ["adaptive_apex/runtime/regime_exit.py", "adaptive_apex/runtime/regime_forecast.py",
          "adaptive_apex/research/monte_carlo.py", "adaptive_apex/research/spec_ensemble.py",
          "adaptive_apex/research/regime_weight_test.py", "adaptive_apex/research/pbo.py",
          "adaptive_apex/research/walk_forward.py", "adaptive_apex/research/measurement_runner.py",
          "adaptive_apex/research/tier_budget.py", "adaptive_apex/research/edge_map.py",
          "adaptive_apex/research/spawn_priors.py", "adaptive_apex/research/holdout.py",
          "adaptive_apex/research/cs_momentum.py", "adaptive_apex/research/family_fade.py",
          "adaptive_apex/research/shadow_proposals.py", "adaptive_apex/health/lineage_probe.py",
          "adaptive_apex/health/monitors.py", "adaptive_apex/research/cell_prediction.py"]:
    p = (REPO / m).resolve()
    print(f"{m}: creation={p in per['creation']} tester={p in per['tester']} fabric={p in per['fabric']} assurance={p in per['assurance']} n_funcs={len(funcs(p))}")
json.dump({n: sorted(f.relative_to(REPO.resolve()).as_posix() for f in fs) for n, fs in per.items()},
          open(pathlib.Path(__file__).with_name("closures.json"), "w"), indent=1)
