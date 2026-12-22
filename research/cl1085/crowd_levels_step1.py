"""R-CL1085-1, step 1 returned AGAIN (2026-12-22, A9): are sweep-and-reverse events CONCENTRATED at the stop levels
a crowd can compute, against matched non-crowd levels at the same distance, per asset class?

Hussain, relayed by amos-assistant 2026-12-22: *"maybe the institutions cannot se our stops but they can calculate it
... all they need to do is calculate stop losses of majority of retail and catch it ... we have to be better than a
conventional retail trader used as a bait."*

For a LONG position's protective sell stop (the short side mirrors it), at each entry bar i (price P = close[i]):
CROWD levels below P (the retail heuristics named in the ask):
  swing20  the 20-bar low (a stop just beyond a recent swing extreme)
  round    the nearest round number below P (unit per class, a priori)
  pct1, pct2, pct5           P x (1 - 1%, 2%, 5%)
  atr1, atr1.5, atr2, atr3   P - k x ATR14
  prevday  the prior UTC day's low (crypto intraday) or the prior bar's low (daily data)
  orange   the opening-range low (first hour of the UTC day; crypto 15m only)
MATCHED CONTROL for each crowd level at distance d = (P - L)/P: the mean of the same statistic at d x 0.75 and
d x 1.25 from the same entry (two non-crowd levels bracketing it, so a monotone distance effect cancels).

Given a PIERCE within the horizon (first bar whose low <= L):
  wick   the pierce bar CLOSES back above L (the sweep signature)
  reclaim  within M bars the price regains L + d/2 x P (half way back to entry)
A crowd level where sweeps concentrate shows wick/reclaim rates ABOVE its matched control.

DATA (read-only, live tree): crypto 15m OHLC (Binance proxy) BTC, ETH, SOL from 2023-01-01; US equities and ETFs
daily OHLC (EODHD, raw prices; windows where adjusted/close moves > 2% are skipped: splits) from 2015-01-01;
FX daily OHLC (`data/cache/fx_candles`, built from minutes) from 2015-01-01. GAPS (R4 (c)): equities and FX hold no
intraday OHLC (their 15m files are closes only), so the opening range and intraday sweeps are NOT measured there;
a daily wick is the finest equity/FX grain. Every parameter is chosen a priori, stated beside it. No clock, no
randomness.
"""
from __future__ import annotations

import csv
import glob
import math
import os
from pathlib import Path

import numpy as np

LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache"
OUT = Path(__file__).with_suffix(".out.txt")
SWING_N, ATR_N = 20, 14                 # a priori: the common retail look-backs
PCTS, ATRK = (0.01, 0.02, 0.05), (1.0, 1.5, 2.0, 3.0)
CTRL = (0.75, 1.25)                     # a priori: matched controls bracketing the crowd distance


def load_crypto(sym):
    d, h, l, c = [], [], [], []
    with open(os.path.join(LIVE, "binance_ohlcv", f"{sym}_CC_15m.csv"), newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d.append(r["date"]); h.append(float(r["high"])); l.append(float(r["low"])); c.append(float(r["close"]))
    return np.array(d), np.array(h), np.array(l), np.array(c), None


def load_daily(path, adj=True):
    d, h, l, c, ratio = [], [], [], [], []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                hh, ll, cc = float(r["high"]), float(r["low"]), float(r["close"])
            except (ValueError, KeyError):
                continue
            if not (hh > 0 and ll > 0 and cc > 0):
                continue
            d.append(r["date"]); h.append(hh); l.append(ll); c.append(cc)
            ratio.append(float(r["adjusted_close"]) / cc if adj and r.get("adjusted_close") else 1.0)
    return np.array(d), np.array(h), np.array(l), np.array(c), np.array(ratio)


def atr(h, l, c, n=ATR_N):
    prev = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h - l, np.maximum(abs(h - prev), abs(l - prev)))
    out = np.full(len(c), np.nan)
    cs = np.cumsum(tr)
    out[n:] = (cs[n:] - cs[:-n]) / n
    return out


def outcome(h, l, c, i, L, H, M, P):
    """(pierced, wick, reclaim) for a long stop at L from entry bar i."""
    seg = l[i + 1:i + 1 + H]
    hit = np.nonzero(seg <= L)[0]
    if not len(hit):
        return 0, 0, 0
    j = i + 1 + hit[0]
    wick = int(c[j] > L)
    target = L + 0.5 * (P - L)
    reclaim = int((h[j:j + M] >= target).any())
    return 1, wick, reclaim


def run_asset(name, d, h, l, c, ratio, *, start, step, H, M, round_unit, intraday):
    a = atr(h, l, c)
    tally = {}

    def add(kind, i, L, P):
        if not (0 < L < P):
            return
        dist = (P - L) / P
        if dist < 1e-4 or dist > 0.25:
            return
        if ratio is not None and abs(ratio[min(i + H, len(c) - 1)] / ratio[i] - 1) > 0.02:
            return                                   # a split or large adjustment inside the window
        p, w, r = outcome(h, l, c, i, L, H, M, P)
        cw = cr = cp = 0
        for f in CTRL:
            pc, wc, rc = outcome(h, l, c, i, P * (1 - dist * f), H, M, P)
            cp += pc; cw += wc; cr += rc
        t = tally.setdefault(kind, [0, 0, 0, 0, 0, 0, 0])
        t[0] += 1; t[1] += p; t[2] += w; t[3] += r; t[4] += cp; t[5] += cw; t[6] += cr

    day_low, day_key, or_low = {}, None, {}
    if intraday:
        for k, t in enumerate(d):
            dk = t[:10]
            day_low[dk] = min(day_low.get(dk, 1e18), l[k])
            if t[11:13] == "00":
                or_low[dk] = min(or_low.get(dk, 1e18), l[k])
        days = sorted(day_low)
        prev_of = {days[k]: days[k - 1] for k in range(1, len(days))}
    for i in range(max(SWING_N, ATR_N) + 1, len(c) - H - 1, step):
        if d[i] < start:
            continue
        P = c[i]
        add("swing20", i, l[i - SWING_N + 1:i + 1].min(), P)
        add("round", i, math.floor(P / round_unit) * round_unit, P)
        for x in PCTS:
            add(f"pct{int(x * 100)}", i, P * (1 - x), P)
        if a[i] == a[i]:
            for k in ATRK:
                add(f"atr{k:g}", i, P - k * a[i], P)
        if intraday:
            dk = d[i][:10]
            if dk in prev_of:
                add("prevday", i, day_low[prev_of[dk]], P)
            if d[i][11:13] >= "01" and dk in or_low:
                add("orange", i, or_low[dk], P)
        else:
            add("prevday", i, l[i - 1], P)
    return tally


def fmt(kind, t):
    n, p, w, r, cp, cw, cr = t
    wr = w / p if p else float("nan")
    rr = r / p if p else float("nan")
    cwr = cw / cp if cp else float("nan")
    crr = cr / cp if cp else float("nan")
    # two-proportion z on the wick rate, crowd vs control (control pools two levels)
    if p and cp:
        pool = (w + cw) / (p + cp)
        se = math.sqrt(pool * (1 - pool) * (1 / p + 1 / cp)) or float("nan")
        z = (wr - cwr) / se
    else:
        z = float("nan")
    return (f"  {kind:8s} entries {n:6d} pierced {p:6d}  WICK crowd {wr:.3f} vs control {cwr:.3f} (z {z:+.1f})"
            f"  RECLAIM crowd {rr:.3f} vs control {crr:.3f}")


CLASSES = {
    # class: (assets, loader, start, step, H, M, round_unit, intraday)
    "crypto (15m, Binance proxy)": [
        ("BTC-USD", lambda: load_crypto("BTC-USD"), "2023-01-01", 16, 96, 16, 1000.0, True),
        ("ETH-USD", lambda: load_crypto("ETH-USD"), "2023-01-01", 16, 96, 16, 100.0, True),
        ("SOL-USD", lambda: load_crypto("SOL-USD"), "2023-01-01", 16, 96, 16, 10.0, True)],
    "US equities and ETFs (daily, EODHD raw)": [
        (s, (lambda s=s: load_daily(os.path.join(LIVE, f"{s}_US_ohlcv.csv"))), "2015-01-01", 1, 20, 5, None, False)
        for s in ("SPY", "QQQ", "IWM", "AAPL", "MSFT", "NVDA", "AMZN", "JPM", "XOM")],
    "FX (daily, built from minutes)": [
        (os.path.basename(p).split("_")[0], (lambda p=p: load_daily(p, adj=False)), "2015-01-01", 1, 20, 5, None, False)
        for p in sorted(glob.glob(os.path.join(LIVE, "fx_candles", "*_FOREX_daily.csv")))],
}


def unit_for(cls, P):
    # a priori round units: equities $10 above $100 else $1 (whole-dollar and ten-dollar levels);
    # FX 50 pips (0.0050, or 0.50 for JPY-scale prices) -- the "big figure" halves
    if cls.startswith("US"):
        return 10.0 if P >= 100 else 1.0
    return 0.5 if P > 20 else 0.005


def main():
    lines = []
    for cls, assets in CLASSES.items():
        pooled = {}
        lines.append(f"== {cls} ==")
        for name, loader, start, step, H, M, unit, intraday in assets:
            try:
                d, h, l, c, ratio = loader()
            except FileNotFoundError:
                lines.append(f"  {name}: no file, skipped")
                continue
            u = unit if unit else unit_for(cls, float(np.median(c[-250:])))
            t = run_asset(name, d, h, l, c, ratio, start=start, step=step, H=H, M=M, round_unit=u,
                          intraday=intraday)
            for k, v in t.items():
                pv = pooled.setdefault(k, [0] * 7)
                for q in range(7):
                    pv[q] += v[q]
        lines.append(f"  pooled over {len(assets)} assets (horizon {assets[0][4]} bars, reclaim within {assets[0][5]}):")
        for k in sorted(pooled):
            lines.append(fmt(k, pooled[k]))
    text = "\n".join(lines)
    print(text)
    OUT.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
