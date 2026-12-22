"""CL-1483 blast measurement: what forward_series.off_session would drop from
every NON-FX daily cache (data/cache/*_daily.csv except *_FOREX_*), i.e. what the
creation-side wiring would change beyond FX. Read-only; argv[1] = live root."""
import csv, glob, io, json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.runtime import durable_replace as dr
from adaptive_apex.testing.forward_series import off_session
root = sys.argv[1]
per_suffix = collections.Counter(); files = collections.Counter(); hit = collections.Counter(); ex = {}
for f in sorted(glob.glob(os.path.join(root, "data", "cache", "*_daily.csv"))):
    b = os.path.basename(f)[:-len("_daily.csv")]
    if b.endswith("_FOREX") or "_" not in b:
        continue
    base, suf = b.rsplit("_", 1)
    try:
        rows = list(csv.reader(io.StringIO(dr.read_shared_text(f))))
    except Exception:
        continue
    if not rows:
        continue
    head = [h.strip().lower() for h in rows[0]]
    di = next((i for i, h in enumerate(head) if h in ("date", "ts", "timestamp", "time")), 0)
    bars = [(r[di][:10], 1.0) for r in rows[1:] if r and len(r[di]) >= 10]
    _, dropped = off_session(bars, f"{base}.{suf}", "1d")
    files[suf] += 1; per_suffix[suf] += len(dropped)
    if dropped:
        hit[suf] += 1
        ex.setdefault(suf, []).append((f"{base}.{suf}", len(dropped), list(dropped[-3:])))
print(json.dumps({"files": files, "files_with_drops": hit, "drops": per_suffix,
                  "examples": {k: sorted(v, key=lambda x: -x[1])[:5] for k, v in ex.items()}}, indent=1))
