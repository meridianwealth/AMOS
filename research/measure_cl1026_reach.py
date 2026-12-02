"""F03 / CL-1026 (session A1, 2026-12-02): do the zero-volume bars far from
both neighbours that research/measure_cl97_zero_volume_bars.py counts in the
`*_ohlcv.csv` files REACH a series a loop judges?

The creation loop's 1d series is served from `{safe}_daily.csv`
(`market_data.cache_path`, suffix "daily"); the `_ohlcv.csv` file is read by
`loop_background._session_plan` for next-open fills, keyed on the JUDGED
series' own dates, and by `aux_feeds` for volume. So a holiday bar reaches a
judged price only if its date is also in the `_daily.csv` file.

Read-only over data/cache under ROOT. No clock, no randomness.
Usage: py -3.14 research/measure_cl1026_reach.py <root> [--json OUT]"""
import collections
import csv
import glob
import json
import math
import os
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))))
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

root = sys.argv[1]
out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
cache = os.path.join(root, "data", "cache")


def ohlcv_rows(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                rows.append((r["date"], float(r["close"]), float(r["adjusted_close"]),
                             float(r.get("volume") or "nan")))
            except Exception:
                pass
    return rows


def daily_map(path):
    m = {}
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                m[r["date"][:10]] = float(r["value"])
            except Exception:
                pass
    return m


files = sorted(glob.glob(os.path.join(cache, "*_ohlcv.csv")))
hits, zero_total, zero_moved = [], 0, 0
per_series = collections.Counter()
for path in files:
    rows = ohlcv_rows(path)
    stem = os.path.basename(path)[:-len("_ohlcv.csv")]
    dmap = daily_map(os.path.join(cache, stem + "_daily.csv"))
    for i in range(1, len(rows) - 1):
        d, c, adj, v = rows[i]
        if v != 0:
            continue
        zero_total += 1
        if c != rows[i - 1][1]:
            zero_moved += 1
        a = rows[i - 1][1]
        if c <= 0 or a <= 0:
            continue
        j = i + 1
        while j < len(rows) - 1 and rows[j][3] == 0:
            j += 1
        nxt = rows[j][1]
        if nxt <= 0:
            continue
        if abs(math.log(c / a)) > 0.3 and abs(math.log(c / nxt)) > 0.3:
            # reach: is the date in the served daily file, and is ITS value far too?
            in_daily = dmap is not None and d in dmap
            far_daily = None
            if in_daily:
                ds = sorted(dmap)
                k = ds.index(d)
                if 0 < k < len(ds) - 1:
                    p, x, n = dmap[ds[k - 1]], dmap[d], dmap[ds[k + 1]]
                    far_daily = (p > 0 and x > 0 and n > 0
                                 and abs(math.log(x / p)) > 0.3 and abs(math.log(x / n)) > 0.3)
            hits.append({"series": stem, "date": d, "ratio": round(c / a, 3),
                         "daily_file": dmap is not None, "in_daily": in_daily,
                         "far_in_daily": far_daily})
            per_series[stem] += 1

reach = [h for h in hits if h["far_in_daily"]]
summary = {
    "files": len(files), "zero_volume_interior": zero_total,
    "zero_volume_close_moved": zero_moved,
    "far_from_both": len(hits), "series": dict(per_series),
    "with_daily_file": sum(h["daily_file"] for h in hits),
    "date_in_daily": sum(h["in_daily"] for h in hits),
    "far_in_daily": len(reach),
    "reach_by_series": dict(collections.Counter(h["series"] for h in reach)),
    "no_daily_file_series": sorted({h["series"] for h in hits if not h["daily_file"]}),
}
print(json.dumps(summary, indent=1))
for h in hits:
    if h["in_daily"]:
        print("IN DAILY", h)
if out:
    write_record(json.dumps({"summary": summary, "hits": hits}, indent=1), out)
