"""CL-1114 step 1 (A7, 2026-12-11): reach of the two latent gaps on the live
cache. L2: daily files whose sidecar field is NOT adjusted_close for a symbol
whose default field is adjusted_close, and whether an intraday series of that
symbol exists (it would take that file as its witness). Read-only; argv[1] =
live repo root."""
import json, sys, pathlib
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors import market_data as md, split_records as sr
cache = root / "data" / "cache"
out = []
for side in sorted(cache.glob("*_daily.provenance.json")):
    meta = json.loads(side.read_text(encoding="utf-8"))
    sym = meta.get("symbol") or ""
    if not sym or not sr.applies_to(sym):
        continue
    if md.default_field(sym) != "adjusted_close" or meta.get("field") in (None, "adjusted_close"):
        continue
    safe = sym.replace("/", "-").replace(".", "_")
    out.append({"sym": sym, "field": meta.get("field"),
                "intraday": [iv for iv in ("1h", "15m", "5m", "1m")
                             if (cache / f"{safe}_{iv}.csv").exists()]})
print(json.dumps(out, indent=1))
