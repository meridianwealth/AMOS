"""CL-1360 break test: (a) the obvious writer-only fix leaves the reader open; (b) AST walk for every dict
literal carrying a 'nominal_n' key in adaptive_apex/, scripts/, tools/ (who else could write the object)."""
import ast, glob, importlib.util, json, os, subprocess, sys, tempfile
sys.path.insert(0, os.getcwd())
import adaptive_apex.health  # noqa: E402  (the package the old module's relative imports need)

# (a) the reader as it stood before the build (1b82b24c), beside the built writer
old = subprocess.run(["git", "show", "1b82b24cf:adaptive_apex/health/milestone_score.py"],
                     capture_output=True).stdout
d = tempfile.mkdtemp()
p = os.path.join(d, "ms_old.py")
with open(p, "wb") as fh:
    fh.write(old)
spec = importlib.util.spec_from_file_location("adaptive_apex.health.ms_old", p)
M = importlib.util.module_from_spec(spec)
M.__package__ = "adaptive_apex.health"
sys.modules["adaptive_apex.health.ms_old"] = M
spec.loader.exec_module(M)
root = tempfile.mkdtemp()
g = os.path.join(root, "data", "gate")
os.makedirs(g)
with open(os.path.join(g, "m14_gate_run_2026-12-18.json"), "w", encoding="utf-8") as fh:
    json.dump({"gate": {"passed": True, "reasons": [], "nominal_n": 147, "effective_n": None,
                        "design_effect": 2.2, "icc_criterion": 0.4}}, fh)
r = M.read_stage1_gate(root, "2026-12-24", "m4")
print("(a) writer-only fix: the old reader on a hand-built violator reads", r.state, r.reason,
      "- not refused, so a writer-only fix leaves T10 open")

# (b) AST walk
hits = []
for f in sorted(glob.glob("adaptive_apex/**/*.py", recursive=True) + glob.glob("scripts/*.py")
                + glob.glob("tools/*.py")):
    try:
        with open(f, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
    except Exception:
        continue
    for n in ast.walk(tree):
        if isinstance(n, ast.Dict) and any(isinstance(k, ast.Constant) and k.value == "nominal_n"
                                           for k in n.keys):
            hits.append(f"{f.replace(os.sep, '/')}:{n.lineno}")
print("(b) dict literals keyed 'nominal_n' (a writer of the object):", hits)
