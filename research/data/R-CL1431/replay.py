"""Read-only (F336 / CL-1431): today's targeting table through attention_order,
HEAD's against the fix's, over creation's merged universe (the running
release's hand file + the live synced and discovered files), per class.
Writes nothing.

    PYTHONPATH=. py -3.14 research/data/R-CL1431/replay.py <live root> <release root> <head sha>
"""
import collections as C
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

u = yaml.safe_load(open(f"{REL}/config/instrument_universe.yaml", encoding="utf-8"))
for n in ("instrument_universe_synced.yaml", "instrument_universe_discovered.yaml"):
    u = fix.merge_universes(u, yaml.safe_load(open(f"{D}/{n}", encoding="utf-8")) or {})
rows = fix.load_targeting_rows(f"{D}/targeting_table.json")
print(f"table rows {len(rows)} by class {dict(C.Counter(r['asset_class'] for r in rows))}")
for name, mod in (("HEAD " + HEAD[:8], head), ("FIX", fix)):
    tot, per = 0, {}
    for cls, specs in u.items():
        cells = [dict(s, _iv="1d") for s in (specs or [])]
        _, n = mod.attention_order(cells, rows)
        if n:
            per[cls] = n
        tot += n
    print(f"{name}: instruments fronted {tot} (x5 intervals = {tot * 5} cells) by class {per}")
syms = {s["symbol"] for v in u.values() for s in (v or [])}
unmatched = [r["instrument"] for r in rows
             if fix.creation_symbol(r["instrument"], r.get("venue")) not in syms]
print(f"FIX: table rows with no creation cell {len(unmatched)} {unmatched[:10]}")
