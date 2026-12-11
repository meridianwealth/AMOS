"""F320 / CL-1397 measure: on the live stores, (1) every T1 leg's consecutive booked
bar_equity steps at x10 or more either way; (2) every daily cache file's consecutive
closes at x10 or more either way (or non-positive) on or after 2026-08-01, i.e. what
the engine hold would stop today. Read-only. Usage: py -3.14 research/measure_cl1397_scale_break.py LIVE_ROOT"""
import csv, json, pathlib, sys
root = pathlib.Path(sys.argv[1]); B = 10.0
eq = {}
for line in open(root / "data/tester/t1_state.jsonl", encoding="utf-8"):
    if not line.strip():
        continue
    r = json.loads(line)
    for d, e in r.get("bar_equity") or []:
        eq.setdefault(r["strategy_id"], {})[d] = e
legs = []
for sid, path in eq.items():
    pts = sorted(path.items())
    for (d0, e0), (d1, e1) in zip(pts, pts[1:]):
        if e0 > 0 and e1 > 0 and (e1 / e0 >= B or e1 / e0 <= 1 / B):
            legs.append([sid, d0, e0, d1, e1])
files, hits = 0, []
for f in sorted((root / "data/cache").glob("*_daily.csv")):
    files += 1
    rows = list(csv.reader(open(f, encoding="utf-8")))
    hdr = rows[0]
    ci = hdr.index("close") if "close" in hdr else 1
    prev = None
    for row in rows[1:]:
        try:
            d, p = row[0], float(row[ci])
        except (ValueError, IndexError):
            continue
        if prev is not None and d >= "2026-08-01":
            if p <= 0 or prev[1] <= 0 or p / prev[1] >= B or p / prev[1] <= 1 / B:
                hits.append([f.name, prev[0], prev[1], d, p])
        prev = (d, p)
print(json.dumps({"bound": B, "t1_legs": len(eq), "t1_steps_at_bound": legs,
                  "daily_cache_files": files, "cache_steps_since_2026_08_01": hits}, indent=1))
