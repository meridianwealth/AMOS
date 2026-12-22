"""CL-1483 measurement: weekend-dated daily bars in the creation loop's FX
daily caches (data/cache/*_FOREX_daily.csv), read through the shared-read door,
and what forward_series.off_session would drop from each. Read-only; argv[1] is
the live root. Prints JSON."""
import csv, datetime as dt, glob, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.runtime import durable_replace as dr
from adaptive_apex.testing.forward_series import off_session

root = sys.argv[1]
out = {"root": root, "files": []}
for f in sorted(glob.glob(os.path.join(root, "data", "cache", "*_FOREX_daily.csv"))):
    rows = list(csv.reader(io.StringIO(dr.read_shared_text(f))))
    if not rows:
        continue
    head = [h.strip().lower() for h in rows[0]]
    di = next((i for i, h in enumerate(head) if h in ("date", "ts", "timestamp", "time")), 0)
    ci = next((i for i, h in enumerate(head) if h in ("close", "adjusted_close", "adj_close")), len(head) - 1)
    bars = []
    for r in rows[1:]:
        try:
            bars.append((r[di][:10], float(r[ci])))
        except (ValueError, IndexError):
            pass
    sym = os.path.basename(f).replace("_FOREX_daily.csv", "") + ".FOREX"
    wk = [d for d, _ in bars if dt.date.fromisoformat(d).weekday() >= 5]
    kept, dropped = off_session(bars, sym, "1d")
    moved = 0
    by = dict(bars)
    for d in wk:
        i = [x for x, _ in bars].index(d)
        if i and bars[i][1] != bars[i - 1][1]:
            moved += 1
    out["files"].append({"symbol": sym, "bars": len(bars), "first": bars[0][0] if bars else None,
                         "last": bars[-1][0] if bars else None, "weekend": len(wk),
                         "weekend_since_2026_09_01": sum(1 for d in wk if d >= "2026-09-01"),
                         "weekend_with_move": moved, "off_session_drops": len(dropped),
                         "weekend_last3": wk[-3:]})
fs = out["files"]
out["summary"] = {"fx_files": len(fs), "with_weekend": sum(1 for x in fs if x["weekend"]),
                  "weekend_bars": sum(x["weekend"] for x in fs),
                  "weekend_with_move": sum(x["weekend_with_move"] for x in fs),
                  "off_session_drops": sum(x["off_session_drops"] for x in fs),
                  "weekend_bars_not_dropped": sum(x["weekend"] - x["off_session_drops"] for x in fs if x["weekend"] > x["off_session_drops"])}
print(json.dumps(out, indent=1))
