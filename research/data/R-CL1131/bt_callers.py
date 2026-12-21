"""Break test F67#1, AST walk: every CALL of derived_params / convention_as_of / forward_params in the
repository's code (adaptive_apex, scripts, tools), with whether it passes `on`. Read-only."""
import ast, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
NAMES = {"derived_params", "convention_as_of", "forward_params"}
for d in ("adaptive_apex", "scripts", "tools"):
    for p in sorted((ROOT / d).rglob("*.py")):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                f = n.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
                if name in NAMES:
                    kws = sorted(k.arg for k in n.keywords if k.arg)
                    pos = len(n.args)
                    print(f"{p.relative_to(ROOT).as_posix()}:{n.lineno} {name} args={pos} kw={kws}")
