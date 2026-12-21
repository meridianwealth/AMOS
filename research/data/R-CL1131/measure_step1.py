"""F67 step 1 measurement: each option's behaviour on the live cache (read-only)."""
import csv, sys, glob, os, json
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A11")
import scripts.run_specifications as rs
CACHE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache"
def load(stem, last=None):
    with open(os.path.join(CACHE, stem + "_daily.csv"), newline="") as f:
        rows = [(r["date"], float(r["value"])) for r in csv.DictReader(f) if r["value"] not in ("", "nan")]
    return rows[-last:] if last else rows
def run(fn, s, p):
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = fn(s, i, p, pos); out.append(pos)
    return out
def entries(path): return sum(1 for a, b in zip([0] + path, path) if b and not a)
# alternatives
def breakout_strict(s, i, p, pos):
    n, m = p["N"], p["M"]
    if i < max(n, m): return 0
    px = s[i][1]
    if not pos and px > max(v for _, v in s[i - n:i]): return 1
    if pos and px <= min(v for _, v in s[i - m:i]): return 0
    return pos
def _k(s, i, n):
    def rsi_at(k):
        g = l = 0.0
        for j in range(k - n + 1, k + 1):
            d = s[j][1] - s[j - 1][1]; g += max(d, 0.0); l += max(-d, 0.0)
        ag, al = g / n, l / n
        return 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    w = [rsi_at(k) for k in range(i - n + 1, i + 1)]
    lo, hi = min(w), max(w)
    return None if hi - lo < 1e-12 else (w[-1] - lo) / (hi - lo)
def stoch_cross(s, i, p, pos):
    n, lo, hi = p["n"], p["lower"], p["upper"]
    if i < 2 * n + 2: return 0
    k, kp = _k(s, i, n), _k(s, i - 1, n)
    if k is None: return pos
    if not pos and kp is not None and kp < lo <= k: return 1
    if pos and k > hi: return 0
    return pos
def macd_ema_path(s, p, start):
    f, sl, sig = p["fast"], p["slow"], p["signal"]
    out, ema_sig = [], None; a = 2.0 / (sig + 1)
    for i in range(start, len(s)):
        if i < sl + sig + 1: out.append(0); continue
        ef, es = rs._ema(s, i, f), rs._ema(s, i, sl)
        m = ef - es
        if ema_sig is None:
            hist = [rs._ema(s, j, f) - rs._ema(s, j, sl) for j in range(i - sig + 1, i + 1)]
            ema_sig = sum(hist) / len(hist)
        else:
            ema_sig = a * m + (1 - a) * ema_sig
        out.append(1 if m > ema_sig else 0)
    return out
def agree(a, b): return sum(x == y for x, y in zip(a, b)) / max(1, len(a))
res = {}
for sid, stem, fam, p in [("S-BG-7903", "MXNZAR_FOREX", "stoch", {"n": 14, "lower": 0.2, "upper": 0.8}),
                          ("S-BG-14325", "MCK_US", "stoch", {"n": 14, "lower": 0.2, "upper": 0.8}),
                          ("S-BG-10924", "ATEYY_US", "macd", {"fast": 12, "slow": 26, "signal": 9}),
                          ("S-BG-0238", "AMD_US", "breakout", {"N": 20, "M": 10}),
                          ("S-BG-10385", "009150_KO", "breakout", {"N": 20, "M": 10})]:
    s = load(stem, 3000)
    if fam == "stoch": a, b = run(rs.r_stoch_rsi, s, p), run(stoch_cross, s, p)
    elif fam == "macd": rs._ema.__defaults__[0].clear(); a = run(rs.r_macd, s, p); b = macd_ema_path(s, p, rs.WARMUP)
    else: a, b = run(rs.r_breakout, s, p), run(breakout_strict, s, p)
    last250 = agree(a[-250:], b[-250:])
    res[sid] = dict(bars=len(a), agree=round(agree(a, b), 4), agree_last250=round(last250, 4),
                    entries_coded=entries(a), entries_alt=entries(b), in_mkt_coded=round(sum(a)/len(a),3), in_mkt_alt=round(sum(b)/len(b),3),
                    first=s[0][0], last=s[-1][0], differ_last20=sum(x != y for x, y in zip(a[-20:], b[-20:])))
    print(sid, res[sid], flush=True)
# breakout ties across the whole daily cache, last 2000 bars, N=20 M=10
tot = dict(files=0, entries_ge=0, entries_gt=0, tie_entries=0, files_with_tie_entry=0, bars=0, differ=0)
for fp in sorted(glob.glob(os.path.join(CACHE, "*_daily.csv"))):
    try: s = load(os.path.basename(fp)[:-10], 2000)
    except Exception: continue
    if len(s) < 300: continue
    p = {"N": 20, "M": 10}
    a, b = run(rs.r_breakout, s, p), run(breakout_strict, s, p)
    tie = 0; pos = 0
    for i in range(rs.WARMUP, len(s)):
        nxt = rs.r_breakout(s, i, p, pos)
        if nxt and not pos and s[i][1] == max(v for _, v in s[i - 20:i]): tie += 1
        pos = nxt
    tot["files"] += 1; tot["entries_ge"] += entries(a); tot["entries_gt"] += entries(b); tot["tie_entries"] += tie
    tot["files_with_tie_entry"] += (tie > 0); tot["bars"] += len(a); tot["differ"] += sum(x != y for x, y in zip(a, b))
print("BREAKOUT_CACHE", tot)
res["breakout_cache"] = tot
json.dump(res, open(os.path.join(os.path.dirname(__file__), "step1_measure.json"), "w"), indent=1)
