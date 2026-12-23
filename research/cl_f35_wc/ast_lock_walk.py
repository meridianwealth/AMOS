"""CL-1570 break test: walk ruling_record.py's AST and show every call that writes the register's working copy
(`_replace_wc`, `replace`) is reached only from a function whose every call site sits inside `with _door_lock(...)`."""
import ast, sys
from pathlib import Path
src = Path(sys.argv[1] if len(sys.argv) > 1 else "adaptive_apex/governance/ruling_record.py").read_text(encoding="utf-8")
tree = ast.parse(src)
funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
def calls(node, name):
    return [c for c in ast.walk(node) if isinstance(c, ast.Call) and getattr(c.func, "id", getattr(c.func, "attr", None)) == name]
def under_lock(fn, call):
    for w in ast.walk(fn):
        if isinstance(w, ast.With) and any(isinstance(i.context_expr, ast.Call) and getattr(i.context_expr.func, "id", "") == "_door_lock" for i in w.items):
            if any(c is call for c in ast.walk(w)):
                return True
    return False
writers = sorted({f for f, n in funcs.items() if calls(n, "_replace_wc") or (f == "_replace_wc" and calls(n, "replace"))})
print("functions that write the working copy:", writers)
ok = True
todo = list(writers); seen = set()
while todo:
    w = todo.pop()
    if w in seen: continue
    seen.add(w)
    for f, n in funcs.items():
        for c in calls(n, w):
            locked = under_lock(n, c)
            print(f"  {w} called in {f} at line {c.lineno}: {'UNDER _door_lock' if locked else 'not locked here'}")
            if not locked:
                if f in ("_write_working_copy_locked", "_restore_wc", "_replace_wc"):
                    todo.append(f)            # a locked-by-caller helper: walk ITS callers
                else:
                    ok = False
print("every path to a working-copy write holds the door lock:", ok)
