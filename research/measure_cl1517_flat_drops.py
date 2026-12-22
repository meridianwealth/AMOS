"""CL-1517: for each bar the DATED calendar still drops from a non-FX daily cache,
is it a vendor fill (close equal to the previous bar's close, volume zero or equal)
or a priced bar? Read-only through the shared-read door; argv[1] = live root,
argv[2] = this tree."""
import csv, glob, io, json, os, sys, collections
sys.path.insert(0, sys.argv[2])
from adaptive_apex.runtime import durable_replace as dr
from adaptive_apex.testing.forward_series import off_session
root = sys.argv[1]
out = collections.defaultdict(lambda: {"dropped": 0, "flat_close": 0, "zero_volume": 0, "priced": []})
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
    ci = next((i for i, h in enumerate(head) if h in ("close", "value", "adjusted_close")), None)
    vi = next((i for i, h in enumerate(head) if h in ("volume",)), None)
    body = [r for r in rows[1:] if r and len(r[di]) >= 10]
    bars = [(r[di][:10], i) for i, r in enumerate(body)]
    _, dropped = off_session(bars, f"{base}.{suf}", "1d")
    idx = {d: i for d, i in bars}
    for d in dropped:
        i = idx[d]; o = out[suf]; o["dropped"] += 1
        flat = ci is not None and i > 0 and body[i][ci] == body[i - 1][ci]
        zero = vi is not None and body[i][vi] in ("0", "0.0", "")
        o["flat_close"] += flat; o["zero_volume"] += zero
        if not flat and not zero:
            o["priced"].append(f"{base}.{suf} {d}")
print(json.dumps(out, indent=1))
