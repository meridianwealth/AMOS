"""F18 / CL-97 side finding (session A2, 2026-12-02): zero-volume daily bars
whose close sits far from BOTH neighbours (NOVO-B.CO's Easter bars at exactly
2x). Read-only over data/cache/*_ohlcv.csv under ROOT; prints counts and the
first examples. Usage: py -3.14 research/measure_cl97_zero_volume_bars.py <root>"""
import csv, glob, math, os, sys, collections

root = sys.argv[1]
hits = []
files = sorted(glob.glob(os.path.join(root, "data", "cache", "*_ohlcv.csv")))
zero_total = 0
for path in files:
    rows = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                rows.append((r["date"], float(r["close"]), float(r.get("volume") or "nan")))
            except Exception:
                pass
    for i in range(1, len(rows) - 1):
        d, c, v = rows[i]
        if v != 0:
            continue
        zero_total += 1
        a, b = rows[i - 1][1], rows[i + 1][1]
        if c <= 0 or a <= 0 or b <= 0:
            continue
        # far from the previous bar and the first later bar with volume
        j = i + 1
        while j < len(rows) - 1 and rows[j][2] == 0:
            j += 1
        nxt = rows[j][1]
        if abs(math.log(c / a)) > 0.3 and abs(math.log(c / nxt)) > 0.3:
            hits.append((os.path.basename(path), d, a, c, nxt, round(c / a, 3)))
print("files", len(files), "zero-volume interior bars", zero_total, "far from both sides", len(hits))
print("series", len({h[0] for h in hits}))
ratio = collections.Counter(h[5] for h in hits)
print("commonest ratios", ratio.most_common(6))
for h in hits[:25]:
    print(h)
