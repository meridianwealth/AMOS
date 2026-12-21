import csv, glob, os, json, collections
CACHE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache"
WARM = 252
c = collections.Counter(); byclass = collections.Counter(); files = collections.Counter()
for fp in sorted(glob.glob(os.path.join(CACHE, "*_daily.csv"))):
    try:
        with open(fp, newline="") as f:
            v = [float(r["value"]) for r in csv.DictReader(f) if r["value"] not in ("", "nan")][-2000:]
    except Exception: continue
    if len(v) < 300: continue
    cls = os.path.basename(fp).rsplit("_daily", 1)[0].rsplit("_", 1)[-1]
    pos = 0
    for i in range(WARM, len(v)):
        hi = max(v[i-20:i]); lo = min(v[i-10:i]); px = v[i]
        if not pos and px >= hi:
            pos = 1
            if px == hi:
                stale = px == v[i-1]
                c["tie_stale" if stale else "tie_return"] += 1
                byclass[(cls, "stale" if stale else "return")] += 1; files[cls] += 0
            else: c["strict"] += 1
        elif pos and px <= lo: pos = 0
print(dict(c)); print(sorted(byclass.items(), key=lambda kv: -kv[1])[:12])
