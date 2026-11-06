"""Placement measurement for candidate SWING rules (daily bars), 2026-11-06.

Question: does a candidate rule already have a place in a family the estate
runs? Method (the one research/R-CL473-swing-horizon.md section 3 used): run
each SHIPPED family at its first grid point through the shipped rule function,
run each candidate prototype on the same bars, and read the phi coefficient
between the two long/flat position streams, per instrument, then the median
across instruments. A null leg repeats it on random-walk worlds, where any
overlap is mechanical (two rules reading the same closes), not market structure.

Prototypes are DESCRIPTIVE forms written before any return was read; no return
is computed anywhere in this file. Nothing here admits a family: admission is
addendum 533 R2's breadth test, run at build time.

usage: placement_measure.py [n_null_worlds]
"""
import csv
import datetime
import json
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
import scripts.run_specifications as rs  # noqa: E402

SYMS = ("SPY", "QQQ", "IWM", "AAPL", "MSFT", "NVDA", "AMD", "JPM", "KO", "XOM", "GLD", "TLT", "EFA")
LAST = 3000
FAMILIES = ("breakout", "bollinger_squeeze", "vcp", "ma_cross", "ma_crossover", "macd", "hull_ma",
            "ts_momentum", "stretch_reversion", "rsi_reversion", "stoch_rsi", "rsi2_trend",
            "divergence", "log_corridor", "dead_cat", "seasonality")
SEED = 20261106


def load(sym):
    from adaptive_apex.runtime import durable_replace as dr
    p = os.path.join(REPO, "data", "cache", f"{sym}_US_ohlcv.csv")
    rows = list(csv.DictReader(dr.read_shared_text(p).splitlines()))[-LAST:]
    D, O, H, L, C, V = [], [], [], [], [], []
    for r in rows:
        c, a = float(r["close"]), float(r["adjusted_close"])
        k = a / c if c else 1.0          # one factor per bar: splits and dividends
        D.append(r["date"])
        O.append(float(r["open"]) * k)
        H.append(float(r["high"]) * k)
        L.append(float(r["low"]) * k)
        C.append(a)
        V.append(float(r["volume"]))
    return D, O, H, L, C, V


def world(rng, n):
    """A random walk with an open, a range and a volume: no structure at all."""
    d = datetime.date(2015, 1, 5)
    D, O, H, L, C, V = [], [], [], [], [], []
    c = 100.0
    for _ in range(n):
        o = c * math.exp(rng.gauss(0, 0.004))
        c2 = o * math.exp(rng.gauss(0, 0.011))
        h = max(o, c2) * math.exp(abs(rng.gauss(0, 0.004)))
        lo = min(o, c2) * math.exp(-abs(rng.gauss(0, 0.004)))
        D.append(d.isoformat())
        O.append(o)
        H.append(h)
        L.append(lo)
        C.append(c2)
        V.append(math.exp(rng.gauss(15, 0.4)))
        c = c2
        d += datetime.timedelta(days=3 if d.weekday() == 4 else 1)
    return D, O, H, L, C, V


def hold_n(trig, n, i0, N, early=None):
    """Enter at the close of a trigger bar, hold n bars or until early(i)."""
    pos, out, left = 0, [], 0
    for i in range(i0, N):
        if pos:
            left -= 1
            if left <= 0 or (early and early(i)):
                pos = 0
        if not pos and trig(i):
            pos, left = 1, n
        out.append(pos)
    return out


def candidates(D, O, H, L, C, V, i0):
    N = len(C)
    out = {}
    out["down3_dip"] = hold_n(lambda i: C[i] < C[i - 1] < C[i - 2] < C[i - 3], 5, i0, N,
                              early=lambda i: C[i] > C[i - 1])
    out["one_day_reversal"] = [1 if C[i] < C[i - 1] else 0 for i in range(i0, N)]
    r5 = [None] * N
    for i in range(5, N):
        r5[i] = C[i] / C[i - 5] - 1

    def loser(i):
        w = sorted(x for x in r5[i - 252:i] if x is not None)
        return bool(w) and r5[i] <= w[max(0, int(0.10 * len(w)) - 1)]

    out["loser5_decile"] = hold_n(loser, 5, i0, N)
    out["nr7_up_close"] = hold_n(
        lambda i: (H[i] - L[i]) <= min(H[j] - L[j] for j in range(i - 6, i + 1)) and C[i] > C[i - 1], 3, i0, N)
    out["gap_up_and_hold"] = hold_n(lambda i: O[i] > H[i - 1] and C[i] >= O[i], 3, i0, N)
    out["gap_down_fade"] = hold_n(lambda i: O[i] < L[i - 1] and C[i] > O[i], 2, i0, N)
    out["engulfing_at_10d_low"] = hold_n(
        lambda i: C[i - 1] < O[i - 1] and O[i] <= C[i - 1] and C[i] >= O[i - 1] and L[i] <= min(L[i - 9:i + 1]),
        3, i0, N)
    out["volume_confirmed_20d_high"] = hold_n(
        lambda i: C[i] >= max(C[i - 19:i + 1]) and V[i] > 1.5 * (sum(V[i - 20:i]) / 20), 5, i0, N)
    out["fast_momentum_5d"] = [1 if C[i] > C[i - 5] else 0 for i in range(i0, N)]
    out["near_52w_high_entry"] = hold_n(
        lambda i: C[i] >= 0.98 * max(C[i - 251:i + 1]) and C[i - 1] < 0.98 * max(C[i - 252:i]), 5, i0, N)
    dts = [datetime.date.fromisoformat(d[:10]) for d in D]

    def pre_holiday(i):
        if i + 1 >= N:
            return False
        gap = (dts[i + 1] - dts[i]).days
        return gap > 3 or (gap > 1 and dts[i].weekday() != 4)

    out["pre_holiday"] = [1 if pre_holiday(i) else 0 for i in range(i0, N)]
    out["weekday_mon_tue"] = [1 if dts[i].weekday() in (0, 1) else 0 for i in range(i0, N)]
    return out


def shipped(D, C, i0):
    s = [(D[i], C[i]) for i in range(len(C))]
    out, failed = {}, {}
    for fam in FAMILIES:
        try:
            fn, p = rs.SINGLE[fam], dict(rs.GRIDS[fam][0][0])
            pos, seq = 0, []
            for i in range(i0, len(s)):
                pos = fn(s, i, p, pos)
                seq.append(1 if pos else 0)
            out[fam] = seq
        except Exception as e:  # recorded, never hidden
            failed[fam] = f"{type(e).__name__}: {e}"[:160]
    return out, failed, s


def phi(a, b):
    n = len(a)
    sa, sb = sum(a), sum(b)
    if sa in (0, n) or sb in (0, n):
        return None
    n11 = sum(1 for x, y in zip(a, b) if x and y)
    return (n * n11 - sa * sb) / math.sqrt(sa * (n - sa) * sb * (n - sb))


def stats(pos):
    n = len(pos)
    t = sum(1 for i in range(1, n) if pos[i] and not pos[i - 1]) + (1 if pos and pos[0] else 0)
    return {"trades_yr": round(t / (n / 252), 1),
            "mean_hold": round(sum(pos) / t, 1) if t else None,
            "time_in": round(sum(pos) / n, 3)}


def measure(bars):
    D, O, H, L, C, V = bars
    i0 = rs.WARMUP
    fam, failed, _keep = shipped(D, C, i0)
    cand = candidates(D, O, H, L, C, V, i0)
    res = {"failed": failed, "family": {f: stats(p) for f, p in fam.items()}, "candidate": {}}
    for c, cp in cand.items():
        ph = {}
        for f, fp in fam.items():
            v = phi(cp, fp)
            ph[f] = None if v is None else round(v, 3)
        res["candidate"][c] = dict(stats(cp), phi=ph)
    return res


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 3) if xs else None


def main():
    n_null = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    real = {}
    for sym in SYMS:
        real[sym] = measure(load(sym))
        print("measured", sym, flush=True)
    rng = random.Random(SEED)
    null = []
    for w in range(n_null):
        null.append(measure(world(rng, 1500)))
        print("null world", w, flush=True)
    first = next(iter(real.values()))
    cands, fams = list(first["candidate"]), list(first["family"])
    summary = {}
    for c in cands:
        row = {"trades_yr": med([real[s]["candidate"][c]["trades_yr"] for s in real]),
               "mean_hold": med([real[s]["candidate"][c]["mean_hold"] for s in real]),
               "time_in": med([real[s]["candidate"][c]["time_in"] for s in real]),
               "phi_real": {}, "phi_null": {}}
        for f in fams:
            row["phi_real"][f] = med([real[s]["candidate"][c]["phi"].get(f) for s in real])
            row["phi_null"][f] = med([w["candidate"][c]["phi"].get(f) for w in null])
        scored = [f for f in fams if row["phi_real"][f] is not None]
        best = max(scored, key=lambda f: abs(row["phi_real"][f])) if scored else None
        row["nearest_family"] = best
        row["nearest_phi_real"] = row["phi_real"][best] if best else None
        row["nearest_phi_null"] = row["phi_null"][best] if best else None
        summary[c] = row
    fam_stats = {f: {"mean_hold": med([real[s]["family"][f]["mean_hold"] for s in real if f in real[s]["family"]]),
                     "trades_yr": med([real[s]["family"][f]["trades_yr"] for s in real if f in real[s]["family"]])}
                 for f in fams}
    out = {"run_on": "2026-11-06", "symbols": list(SYMS), "bars": LAST, "seed": SEED, "null_worlds": n_null,
           "families_at_first_grid_point": {f: rs.GRIDS[f][0][0] for f in fams}, "family_stats": fam_stats,
           "failed": {s: real[s]["failed"] for s in real if real[s]["failed"]},
           "summary": summary, "per_symbol": real}
    with open(os.path.join(HERE, "placement_measure.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("%-28s %6s %6s %6s  %-18s %6s %6s" % ("candidate", "tr/yr", "hold", "in", "nearest family", "phi", "null"))
    for c, r in summary.items():
        print("%-28s %6s %6s %6s  %-18s %6s %6s" % (c, r["trades_yr"], r["mean_hold"], r["time_in"],
                                                      r["nearest_family"], r["nearest_phi_real"], r["nearest_phi_null"]))
    print("family holds:", {f: v["mean_hold"] for f, v in fam_stats.items()})
    print("failed:", out["failed"])


if __name__ == "__main__":
    main()
