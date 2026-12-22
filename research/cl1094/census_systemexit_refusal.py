"""F118 / CL-1094 D4 census (session A4, 2026-12-22): which mc_ gates refuse on their OWN ARGUMENTS by
`raise SystemExit(<str>)` (rc 1, message on stderr) or `sys.exit(<str>)` / `return <str>`-style, a form
release_gates._arg_refusals (print + return 2 only) does not read. Read-only; prints one line per hit."""
import ast, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.governance import release_gates as rg

def hits(src):
    tree = ast.parse(src)
    consts = rg._module_names(tree)
    out = []
    for fn in ast.walk(tree):
        if not (isinstance(fn, ast.FunctionDef) and fn.name == "main"):
            continue
        args = None
        for node in ast.walk(fn):
            if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                    and isinstance(node.value, ast.Call) and getattr(node.value.func, "attr", "") == "parse_args"):
                args = node.targets[0].id
        if args is None:
            continue
        derived = rg._argv_locals(fn, args, consts)
        for node in ast.walk(fn):
            if not (isinstance(node, ast.If) and node.body and rg._reads_only_arguments(node.test, args, consts, derived)):
                continue
            last = node.body[-1]
            form = None
            if isinstance(last, ast.Raise) and isinstance(last.exc, ast.Call) and getattr(last.exc.func, "id", "") == "SystemExit":
                a0 = last.exc.args[0] if last.exc.args else None
                form = "raise SystemExit(str)" if a0 is not None and rg._message_pattern(a0) else f"raise SystemExit({ast.dump(a0)[:30] if a0 else ''})"
            elif isinstance(last, ast.Expr) and isinstance(last.value, ast.Call) and ast.unparse(last.value.func) in ("sys.exit", "exit"):
                a0 = last.value.args[0] if last.value.args else None
                form = f"{ast.unparse(last.value.func)}({'str' if a0 is not None and rg._message_pattern(a0) else ast.unparse(a0) if a0 else ''})"
            elif isinstance(last, ast.Return) and isinstance(last.value, ast.Constant) and last.value.value not in (0, None, 2):
                form = f"return {last.value.value!r}"
            elif isinstance(last, ast.Expr) and isinstance(last.value, ast.Call) and getattr(last.value.func, "attr", "") == "error":
                form = "ap.error"
            if form:
                out.append((node.lineno, form, ast.unparse(node.test)[:70]))
    return out

root = Path(__file__).resolve().parents[2] / "scripts"
n = 0
for p in sorted(root.glob("mc_*.py")):
    src = p.read_text(encoding="utf-8", errors="replace")
    sig = rg.signal_of(src)
    if sig.get("kind") != "RUN":
        continue
    for ln, form, test in hits(src):
        n += 1
        print(f"{p.name}:{ln}\t{form}\t{test}")
print(f"TOTAL {n}", file=sys.stderr)
