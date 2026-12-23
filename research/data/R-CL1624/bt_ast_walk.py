"""Break test F17#2, 'walk it on the AST' and 'attack the check's own claim'.
(1) Every `<x>.GRIDS[...][1]` / `GRIDS[...][1]` read and every undated `_conventions()` /
`cell_convention(` call across scripts/ and adaptive_apex/, so what lies OUTSIDE the plant's
nine-file scan is named. (2) The plant's scan against spellings it does not catch."""
import ast, pathlib, json, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
def name(n): return getattr(n, "attr", getattr(n, "id", None))
def scan(tree):
    hits = []
    for n in ast.walk(tree):
        if (isinstance(n, ast.Subscript) and isinstance(n.value, ast.Subscript)
                and name(n.value.value) == "GRIDS" and isinstance(n.slice, ast.Constant) and n.slice.value == 1):
            hits.append(("GRIDS[..][1]", n.lineno))
        if isinstance(n, ast.Call) and name(n.func) == "_conventions" and not n.args and not n.keywords:
            hits.append(("_conventions()", n.lineno))
        if isinstance(n, ast.Call) and name(n.func) == "cell_convention" and len(n.args) < 6 \
                and not any(k.arg == "on" for k in n.keywords):
            hits.append(("cell_convention undated", n.lineno))
    return hits
out = {}
for base in ("scripts", "adaptive_apex"):
    for p in sorted((ROOT / base).rglob("*.py")):
        try:
            h = scan(ast.parse(p.read_text(encoding="utf-8")))
        except SyntaxError:
            continue
        if h:
            out[str(p.relative_to(ROOT)).replace("\\", "/")] = h
attack = {
    "alias": "g = rs.GRIDS\nc = g[family][1]\n",
    "getattr": "c = getattr(rs, 'GRIDS')[family][1]\n",
    "tuple_unpack": "grid, c = rs.GRIDS[family]\n",
}
caught = {k: bool(scan(ast.parse(v))) for k, v in attack.items()}
print(json.dumps({"readers": out, "attack_spellings_caught": caught}, indent=1))
