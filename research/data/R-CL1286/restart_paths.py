"""CL-1286: which commands of tools/close_queue.py can start the close runner (call ensure_runner or launch),
read by ast from a given copy of the file. Run on HEAD's copy and on the build's."""
import ast, sys
src = open(sys.argv[1], encoding="utf-8").read()
tree = ast.parse(src)
fns = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
def calls(fn):
    return {c.func.id for c in ast.walk(fn) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}
starters = {"ensure_runner", "launch"}
for name in sorted(n for n in fns if n.startswith("cmd_") or n == "run_runner"):
    hit = sorted(calls(fns[name]) & starters)
    print(f"{name:16s} {'STARTS via ' + ','.join(hit) if hit else 'starts none'}")
