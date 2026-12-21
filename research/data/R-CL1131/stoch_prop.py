"""Property P-SR: every coded stoch_rsi entry is a cross UP through `lower`. Count violations (read-only, live cache)."""
import csv, glob, os, sys, json
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A11")
import scripts.run_specifications as rs
CACHE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache"
def kval(s, i, n):
    def rsi_at(k):
        g = l = 0.0
        for j in range(k - n + 1, k + 1):
            d = s[j][1] - s[j - 1][1]; g += max(d, 0.0); l += max(-d, 0.0)
        ag, al = g / n, l / n
        return 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    w = [rsi_at(k) for k in range(i - n + 1, i + 1)]
    lo, hi = min(w), max(w)
    return None if hi - lo < 1e-12 else (w[-1] - lo) / (hi - lo)
files = sorted(glob.glob(os.path.join(CACHE, "*_daily.csv")))[::13]   # every 13th file: a fixed, unseeded sample
tot = dict(files=0, entries=0, cross_up=0, level_only=0)
p = {"n": 14, "lower": 0.2, "upper": 0.8}
for fp in files:
    with open(fp, newline="") as f:
        s = [(r["date"], float(r["value"])) for r in csv.DictReader(f) if r["value"] not in ("", "nan")][-1500:]
    if len(s) < 400: continue
    tot["files"] += 1; pos = 0
    for i in range(rs.WARMUP, len(s)):
        nxt = rs.r_stoch_rsi(s, i, p, pos)
        if nxt and not pos:
            tot["entries"] += 1
            kp = kval(s, i - 1, 14)
            if kp is not None and kp >= 0.2: tot["cross_up"] += 1
            else: tot["level_only"] += 1
        pos = nxt
print(tot)
