"""CL-1477 own-measurement leg: every live cache sidecar through the provenance loader.

Read-only; writes nothing. Usage: py -3.14 research/data/R-CL1477/census_live.py <cache dir> > out.json
"""
import datetime as dt
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from adaptive_apex.data_vendors.legacy_pairs import census  # noqa: E402

cache = pathlib.Path(sys.argv[1])
sidecars = sorted(cache.glob("*.provenance.json"))
legacy = census(cache)
out = {"cache": str(cache), "sidecars": len(sidecars),
       "loader_accepts": len(sidecars) - len(legacy), "legacy": []}
for p in legacy:
    side = cache / p.sidecar
    raw = json.loads(side.read_text(encoding="utf-8-sig"))
    out["legacy"].append({
        "stem": p.stem, "csv": p.csv, "keys": sorted(raw),
        "fetched_on": raw.get("fetched_on"), "last": raw.get("last"),
        "mtime_utc": dt.datetime.fromtimestamp(side.stat().st_mtime, dt.timezone.utc).isoformat(),
        "reason": p.reason[:200]})
print(json.dumps(out, indent=1))
