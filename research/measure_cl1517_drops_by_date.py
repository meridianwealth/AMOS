"""CL-1517 census: per venue suffix and date, the bars forward_series.off_session drops from every
NON-FX daily cache. Read-only through the shared-read door; argv[1] = live root, argv[2] = the tree whose
calendar is measured (b4d35790 for before, the build for after)."""
import csv, glob, io, json, os, sys, collections
sys.path.insert(0, sys.argv[2])
from adaptive_apex.runtime import durable_replace as dr
from adaptive_apex.testing.forward_series import off_session
root = sys.argv[1]
by = collections.defaultdict(collections.Counter)
for f in sorted(glob.glob(os.path.join(root, "data", "cache", "*_daily.csv"))):
    b = os.path.basename(f)[:-len("_daily.csv")]
    if b.endswith("_FOREX") or "_" not in b: continue
    base, suf = b.rsplit("_", 1)
    try: rows = list(csv.reader(io.StringIO(dr.read_shared_text(f))))
    except Exception: continue
    if not rows: continue
    head = [h.strip().lower() for h in rows[0]]
    di = next((i for i, h in enumerate(head) if h in ("date","ts","timestamp","time")), 0)
    bars = [(r[di][:10], 1.0) for r in rows[1:] if r and len(r[di]) >= 10]
    _, dropped = off_session(bars, f"{base}.{suf}", "1d")
    for d in dropped: by[suf][d] += 1
out = {s: sorted(c.items()) for s, c in by.items()}
print(json.dumps(out))
