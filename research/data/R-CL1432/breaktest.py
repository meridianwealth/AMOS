"""CL-1432 break test, items B2 (world size), B3 (the obvious fix), B4 (AST walk).
Usage: py -3.14 research/data/R-CL1432/breaktest.py LIVE_ROOT CODE_ROOT"""
import ast, collections, glob, json, sys
from pathlib import Path
LIVE, CODE = sys.argv[1], sys.argv[2]
sys.path.insert(0, CODE)
from adaptive_apex.prospecting.creation_universe_sync import lookup, row_symbols
from adaptive_apex.prospecting.handoff import spawned_strategies
bare = lambda s: s.rsplit(".", 1)[0] if "." in s else s
sp = spawned_strategies(f"{LIVE}/data/trials/kc4_pool.jsonl")
nodes = json.load(open(sorted(glob.glob(f"{LIVE}/data/prospecting/universe_u-*.json"))[-1],
                       encoding="utf-8"))["nodes"]

# B2: every snapshot node as a table row; then every node but one listing of each namesake pair
def joins(rows):
    old = {bare(str(r["instrument"])) for r in rows}
    new = {k: 1 for r in rows for k in row_symbols(str(r["instrument"]), r.get("venue"))}
    o = sum(bare(s["instrument"]) in old for s in sp)
    n = sum(lookup(new, s["instrument"]) is not None for s in sp)
    return o, n
print("B2 all", len(nodes), "nodes as rows: spawns on table old/new", joins(nodes))
byb = collections.defaultdict(list)
for x in nodes:
    byb[bare(str(x["instrument"]))].append(str(x["instrument"]))
pairs = {b: sorted(v) for b, v in byb.items() if len(v) > 1}
drop = {v[0] for v in pairs.values()}
rows = [x for x in nodes if str(x["instrument"]) not in drop]
o, n = joins(rows)
wrong = collections.Counter(s["instrument"] for s in sp if s["instrument"] in drop)
print("B2 namesake pairs", pairs)
print("B2 one listing of each pair dropped", sorted(drop), ": spawns on table old", o, "new", n,
      "; old hands down", sum(wrong.values()), "spawns of an off-table listing", dict(wrong))

# B3: the obvious fix, exact first then fall back to the base (what _Patches.of did)
def exact_then_bare(keyed, sym):
    return keyed.get(sym) if sym in keyed else keyed.get(bare(sym))
k = {}
for r in [{"instrument": "ASML.US"}]:
    k[r["instrument"]] = 1; k[bare(r["instrument"])] = 1
print("B3 exact-then-base, table {ASML.US}: ASML.AS matched ->", exact_then_bare(k, "ASML.AS") is not None,
      "; row_symbols/lookup ->", lookup({x: 1 for x in row_symbols("ASML.US", "ibkr")}, "ASML.AS") is not None)

# B4: AST walk for a base cut  x.rsplit(".", 1)[0]  or  x.split(".", 1)[0]  or a def _bare
hits = []
for root in ("adaptive_apex", "scripts", "tools"):
    for f in Path(CODE, root).rglob("*.py"):
        try:
            t = ast.parse(f.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for nd in ast.walk(t):
            if isinstance(nd, ast.FunctionDef) and nd.name == "_bare":
                hits.append((str(f.relative_to(CODE)), nd.lineno, "def _bare"))
            if (isinstance(nd, ast.Subscript) and isinstance(nd.value, ast.Call)
                    and isinstance(nd.value.func, ast.Attribute)
                    and nd.value.func.attr in ("rsplit", "split")
                    and nd.value.args and isinstance(nd.value.args[0], ast.Constant)
                    and nd.value.args[0].value == "."
                    and isinstance(nd.slice, ast.Constant) and nd.slice.value == 0):
                hits.append((str(f.relative_to(CODE)), nd.lineno, nd.value.func.attr + '(".")[0]'))
print("B4 base cuts left:", len(hits))
for h in hits:
    print("  ", *h)
callers = collections.defaultdict(list)
for root in ("adaptive_apex", "scripts", "tools"):
    for f in Path(CODE, root).rglob("*.py"):
        try:
            t = ast.parse(f.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for nd in ast.walk(t):
            if isinstance(nd, ast.Call):
                nm = getattr(nd.func, "attr", None) or getattr(nd.func, "id", None)
                if nm in ("prior_order", "handoff_sync", "row_symbols", "spawn_symbols", "lookup", "_Patches"):
                    callers[nm].append(f"{f.relative_to(CODE)}:{nd.lineno}")
for k_, v in sorted(callers.items()):
    print("B4 callers", k_, v)
