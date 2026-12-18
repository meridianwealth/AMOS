"""F336 / CL-1416: the O-B reader against the live stores, read-only (the build note's Measurement section)."""
import sys, yaml
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.prospecting.creation_universe_sync import (merge_universes, load_targeting_view, source_binding, bind_to_table)
from adaptive_apex.prospecting.emission import carried_mode
L = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
u = yaml.safe_load((L/"config/instrument_universe.yaml").read_text(encoding="utf-8"))
for f in ("instrument_universe_synced.yaml","instrument_universe_discovered.yaml"):
    p = L/"data/prospecting"/f
    if p.exists():
        s = yaml.safe_load(p.read_text(encoding="utf-8"))
        if s: u = merge_universes(u, s)
tp = str(L/"data/prospecting/targeting_table.json")
v = load_targeting_view(tp)
print("live:", v["mode"], v["cutover_ref"], len(v["rows"]), source_binding(v))
print("carried:", carried_mode(tp))
tot = kept = 0; by = {}
for c, specs in u.items():
    k, d = bind_to_table(list(specs), v["rows"]); tot += len(specs); kept += len(k); by[c] = (len(k), len(specs))
print("if bound: kept", kept, "of", tot, by)
