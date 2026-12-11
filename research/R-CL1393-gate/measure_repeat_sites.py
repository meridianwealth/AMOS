"""CL-1393 step 1: every repeated bar stamp in the live intraday cache, with
the file's vendor (sidecar), its fetched_on, the two rows' values, and whether
the stamp sits on a window boundary of `_eodhd_intraday`'s request loop
(start 2020-10-01, native windows of _EODHD_NATIVE days). Read-only.
Usage: py -3.14 research/R-CL1393-gate/measure_repeat_sites.py <cache_dir>
"""
import collections, csv, json, pathlib, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors import market_data as md  # noqa: E402

cache = pathlib.Path(sys.argv[1])
start = datetime(2020, 10, 1, tzinfo=timezone.utc)
def bounds(days, until):
    out, c = set(), start
    while c < until:
        c = c + timedelta(days=days); out.add(c.strftime("%Y-%m-%d %H:%M"))
    return out
B = {"1h": bounds(md._EODHD_NATIVE["1h"][1], datetime(2027, 1, 1, tzinfo=timezone.utc)),
     "15m": bounds(md._EODHD_NATIVE["15m"][1], datetime(2027, 1, 1, tzinfo=timezone.utc))}
tally = collections.Counter(); rows_out = []
for suf in ("1h", "15m"):
    for p in sorted(cache.glob(f"*_{suf}.csv")):
        rows = [r for r in csv.reader(open(p, encoding="utf-8", newline="")) if r][1:]
        idx = [i for i in range(1, len(rows)) if rows[i][0] == rows[i-1][0]]
        if not idx:
            continue
        try:
            side = json.loads(p.with_suffix(".provenance.json").read_text(encoding="utf-8"))
        except Exception:
            side = {}
        for i in idx:
            same = rows[i][1:] == rows[i-1][1:]
            onb = rows[i][0] in B[suf]
            tally[(suf, side.get("vendor"), "same" if same else "diff", "boundary" if onb else "interior")] += 1
            rows_out.append((p.name, suf, side.get("vendor"), side.get("fetched_on"), rows[i-1][0], rows[i-1][1], rows[i][1], i, len(rows), same, onb))
for k, v in sorted(tally.items(), key=str):
    print(k, v)
print("--- differing")
for r in rows_out:
    if not r[9]:
        print(r)
print("--- stamp frequency (top 15)")
print(collections.Counter(r[4] for r in rows_out).most_common(15))
print("--- hour-of-stamp")
print(collections.Counter((r[1], r[4][11:]) for r in rows_out).most_common(12))
print("files", len({r[0] for r in rows_out}), "repeats", len(rows_out))
