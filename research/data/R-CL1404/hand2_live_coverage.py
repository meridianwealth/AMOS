"""F324 hand #2 (session A8, 2026-12-23): read-only. Load the newest live
universe through universe_graph.load and run the production seed_coverage over
its patch ids. Run from the repo root: py -3.14 -m research... is not needed;
call with PYTHONPATH=. and the live root as argv[1]."""
import sys, pathlib
from adaptive_apex.prospecting import cold_start, universe_graph
root = pathlib.Path(sys.argv[1])
u = sorted((root / "data" / "prospecting").glob("universe_u-*.json"))[-1]
snap = universe_graph.load(u)
pids = sorted({n.patch_id for n in snap.all_nodes})
fx = [n for n in snap.all_nodes if n.asset_class == "forex"]
print("universe", u.name, "nodes", len(snap.all_nodes), "patches", len(pids), "forex nodes", len(fx))
print("seed_weight", {c: cold_start.seed_weight_for_class(c) for c in ("crypto", "equity", "forex", "commodity", "fx")})
print("coverage", dict(cold_start.seed_coverage(pids)))
