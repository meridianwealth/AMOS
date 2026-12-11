"""Read-only break test for F336 / CL-1431 (writes nothing).

    PYTHONPATH=. py -3.14 research/data/R-CL1431/breaktest.py <live root> <release root> <head sha>

B1 synced-file bytes: build_synced_universe on the live screen_buckets, HEAD vs fix, same `on`.
B2 world size: every node of the fabric's newest universe snapshot (1,187) as a table row,
   matched against creation's merged universe, fix vs HEAD.
B3 the obvious fix (cut both sides to the base, as prior_order's _bare does) on today's table:
   which creation cells two distinct table rows would both claim.
B4 AST: every call of attention_order / build_synced_universe in adaptive_apex, scripts, tools,
   and every function named _bare (the base-cut readers left to CL-1432).
"""
import ast
import collections as C
import json
import pathlib
import subprocess
import sys
import types

import yaml

LIVE, REL, HEAD = sys.argv[1:4]
D = f"{LIVE}/data/prospecting"
src = subprocess.run(["git", "show", f"{HEAD}:adaptive_apex/prospecting/creation_universe_sync.py"],
                     capture_output=True, text=True, encoding="utf-8", check=True).stdout
head = types.ModuleType("cus_head")
exec(compile(src, "cus_head", "exec"), head.__dict__)
from adaptive_apex.prospecting import creation_universe_sync as fix  # noqa: E402

# B1
a = head.build_synced_universe(f"{D}/screen_buckets.json", on="2026-12-11")
b = fix.build_synced_universe(f"{D}/screen_buckets.json", on="2026-12-11")
ja, jb = json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True)
print(f"B1 synced universe HEAD == fix: {ja == jb} "
      f"({sum(len(v) for v in b.values())} entries, {len(jb)} bytes as json)")

# B2
u = yaml.safe_load(open(f"{REL}/config/instrument_universe.yaml", encoding="utf-8"))
for n in ("instrument_universe_synced.yaml", "instrument_universe_discovered.yaml"):
    u = fix.merge_universes(u, yaml.safe_load(open(f"{D}/{n}", encoding="utf-8")) or {})
snap = sorted(pathlib.Path(D).glob("universe_u-*.json"))[-1]
nodes = json.load(open(snap))["nodes"]
rows = [{"instrument": n["instrument"], "venue": n["venue"], "index_value": 0.1} for n in nodes]
for name, mod in (("HEAD", head), ("FIX", fix)):
    per = C.Counter()
    for cls, specs in u.items():
        _, k = mod.attention_order([dict(s, _iv="1d") for s in (specs or [])], rows)
        per[cls] = k
    print(f"B2 {snap.name}: {len(rows)} rows; {name} fronts {sum(per.values())} cells {dict(+per)}")
syms = {s["symbol"] for v in u.values() for s in (v or [])}
miss = C.Counter(n["asset_class"] for n in nodes
                 if fix.creation_symbol(n["instrument"], n["venue"]) not in syms)
print(f"B2 FIX: snapshot nodes with no creation cell, by class {dict(miss)} "
      f"(not screened-approved, so not synced: expected)")

# B3
tt = fix.load_targeting_rows(f"{D}/targeting_table.json")
bare = C.defaultdict(set)
for r in tt:
    bare[r["instrument"].rsplit(".", 1)[0]].add(r["instrument"])
both = {k: sorted(v) for k, v in bare.items() if len(v) > 1}
print(f"B3 obvious fix (base cut both sides): table rows sharing one base {both}")
cells = [{"symbol": "ASML.US"}, {"symbol": "ASML.AS"}]
for name, rr in (("ASML.US row only", [{"instrument": "ASML.US", "venue": "ibkr", "index_value": 1}]),):
    out, k = fix.attention_order(cells, rr)
    print(f"B3 FIX with {name}: fronts {k} -> {[c['symbol'] for c in out[:k]]}")

# B4
calls, bares = [], []
for root in ("adaptive_apex", "scripts", "tools"):
    for p in pathlib.Path(root).rglob("*.py"):
        try:
            t = ast.parse(p.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(t):
            if isinstance(node, ast.Call):
                f = node.func
                nm = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
                if nm in ("attention_order", "build_synced_universe", "creation_symbol"):
                    calls.append(f"{p.as_posix()}:{node.lineno} {nm}")
            if isinstance(node, ast.FunctionDef) and node.name == "_bare":
                bares.append(f"{p.as_posix()}:{node.lineno}")
print("B4 calls:", calls)
print("B4 _bare definitions:", bares)
