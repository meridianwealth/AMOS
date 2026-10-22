"""Read-only: which scripts/ files are in each loop's derived closure, and
what the closure walker misses (scripts.* imports, bare sibling imports)."""
import ast, json, pathlib, sys
HERE = pathlib.Path(__file__).parent
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
c = json.load(open(HERE / "closures.json"))
for n in ("creation", "tester", "fabric", "executor", "assurance"):
    print(n, len(c[n]), [f for f in c[n] if f.startswith("scripts/")])
print("run_specifications.py in creation closure:",
      "scripts/run_specifications.py" in c["creation"])
print("run_specifications.py in tester closure:",
      "scripts/run_specifications.py" in c["tester"])

# what does run_specifications itself import (first-party), that the
# creation closure therefore lacks?
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True
from adaptive_apex.governance.import_closure import closure
files, mods = closure([REPO / "scripts/run_specifications.py"], REPO)
rs_closure = sorted(f.relative_to(REPO.resolve()).as_posix() for f in files)
missing = [f for f in rs_closure if f not in c["creation"]]
print("run_specifications closure:", len(rs_closure), "files; missing from the creation closure:", len(missing))
for f in missing:
    print("   MISSED:", f)


def nfuncs(rel):
    tree = ast.parse((REPO / rel).read_text(encoding="utf-8", errors="replace"))
    return sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in ast.walk(tree))


print("functions in the missed files:", sum(nfuncs(f) for f in missing))
true_creation = sorted(set(c["creation"]) | set(rs_closure))
print("TRUE creation closure:", len(true_creation), "files,", sum(nfuncs(f) for f in true_creation), "functions")
three = set(true_creation) | set(c["tester"]) | set(c["fabric"])
# tester subprocesses t0/t1 which import scripts.run_specifications too
three |= set(rs_closure)
print("TRUE union three loops:", len(three), "files,", sum(nfuncs(f) for f in three), "functions")
json.dump(sorted(three), open(HERE / "three_true.json", "w"), indent=1)
