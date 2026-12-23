"""F338 break test: every call named seeded / seeded_and_declared in scripts/ and adaptive_apex/, by AST."""
import ast, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
for root in ("scripts", "adaptive_apex"):
    for p in sorted((REPO / root).rglob("*.py")):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except Exception as e:
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                f = n.func
                name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
                if name in ("seeded", "seeded_and_declared"):
                    print(f"{p.relative_to(REPO).as_posix()}:{n.lineno} {name}")
