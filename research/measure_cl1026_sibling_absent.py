"""F03 / CL-1026 (session A1, 2026-12-02), option O7 measured on the live
cache: an `_ohlcv` bar is a vendor NON-TRADING day when BOTH of the vendor's
own records say so — its volume is zero AND the same vendor's `_daily`
product for the stem does not carry the date (inside the daily file's span).
No figure is chosen: the rule reads two records, not a threshold.

For every `_ohlcv` file with a `_daily` sibling it counts the bars O7 drops,
how many of them sit far (> 0.3 log, the CL-97 side finding's own line) from
both kept neighbours, how many the CL-97 measure found, and the bars the
sibling lacks that carry volume (kept: one record is not two).

Read-only. No clock, no randomness.
Usage: py -3.14 research/measure_cl1026_sibling_absent.py <root> [--json OUT]"""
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
FAR = 0.3


def rows(path, cols):
    r = []
    with open(path, encoding="utf-8") as fh:
        for x in csv.DictReader(fh):
            try:
                r.append(tuple(x[c][:10] if i == 0 else float(x[c] or "nan") for i, c in enumerate(cols)))
            except Exception:
                pass
    return r


tot = collections.Counter()
per = collections.Counter()
far_per = collections.Counter()
examples = []
for op in sorted(glob.glob(os.path.join(cache, "*_ohlcv.csv"))):
    stem = os.path.basename(op)[:-len("_ohlcv.csv")]
    dp = os.path.join(cache, stem + "_daily.csv")
    if not os.path.exists(dp):
        tot["ohlcv_without_daily"] += 1
        continue
    o = rows(op, ("date", "adjusted_close", "volume"))
    dd = {d for d, _ in rows(dp, ("date", "value"))}
    if not o or not dd:
        continue
    lo, hi = min(dd), max(dd)
    tot["pairs"] += 1
    tot["ohlcv_bars"] += len(o)
    drop = [i for i, (d, _, v) in enumerate(o) if v == 0 and lo <= d <= hi and d not in dd]
    tot["sibling_lacks_with_volume"] += sum(1 for d, _, v in o if v != 0 and lo <= d <= hi and d not in dd)
    tot["zero_volume_kept_sibling_has"] += sum(1 for d, _, v in o if v == 0 and d in dd)
    tot["dropped"] += len(drop)
    if drop:
        per[stem] += len(drop)
    ds = set(drop)
    keep = [i for i in range(len(o)) if i not in ds]
    pos = {i: k for k, i in enumerate(keep)}
    for i in drop:
        # nearest kept neighbours
        prev = next((j for j in range(i - 1, -1, -1) if j not in ds), None)
        nxt = next((j for j in range(i + 1, len(o)) if j not in ds), None)
        if prev is None or nxt is None:
            continue
        a, c, b = o[prev][1], o[i][1], o[nxt][1]
        if a > 0 and b > 0 and c > 0 and abs(math.log(c / a)) > FAR and abs(math.log(c / b)) > FAR:
            far_per[stem] += 1
            tot["dropped_far"] += 1
            if len(examples) < 12:
                examples.append((stem, o[i][0], a, c, b, round(c / a, 3)))

summary = {"totals": dict(tot), "series_dropped": len(per),
           "dropped_by_series": per.most_common(25),
           "far_by_series": far_per.most_common(), "examples": examples}
print(json.dumps(summary, indent=1))
if out:
    write_record(json.dumps(summary, indent=1), out)
