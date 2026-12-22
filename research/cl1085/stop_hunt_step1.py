"""R-CL1085-1, step 1 returned (2026-12-22): break STOP-HUNTING on our own data.

Hussain, relayed by amos-assistant 2026-12-22: *"but by the game theory logic,
what if the other party is manipulating the market to hit our stop losses?"*

Read-only over the live tree's caches. Measures, per asset (BTC-USD, XRP-USD):
how often a long position's protective sell stop at E3's levels is pierced by
a short wick that then recovers, and what that cost against holding; and each
option ALONE: a confirmation rule (1h close beyond the level), a
volatility-scaled level, the round-number clustering Osler (2003) describes,
and whether wick triggers are market-wide (both assets in the same bar).

DATA, stated with its gap: `data/cache/binance_ohlcv/{BTC,XRP}-USD_CC_15m.csv`
(Binance public klines, open/high/low/close). This is a PROXY of the venue we
would trade (Kraken): a wick on Binance is not a wick on Kraken, and Kraken's
INDEX price is not cached anywhere, so the index-trigger option is NOT measured
here. No minute OHLC is cached (the 1m file holds closes for 5 days only), so a
wick shorter than 15 minutes that recovers inside its bar is counted as a
same-bar recovery, the finest grain we hold.

Every parameter below is CHOSEN A PRIORI (R1), the reason beside it.
Deterministic: no clock, no randomness.
"""

from __future__ import annotations

import csv
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
SRC = LIVE / "data/cache/binance_ohlcv"
#: Window: 2023-01-01 on — chosen a priori, the post-2022 market structure the
#: live bot would trade in; the full history is reported beside it.
WINDOWS = {"2023-on": "2023-01-01", "full": "2000-01-01"}
#: Entries: one long per day at the 00:00 UTC 1h close — chosen a priori, so
#: entries do not overlap within a day and are not selected on price.
#: E3's levels: 75 bps (trend_breakout_v1's floor `min_stop_bps`), 113 bps
#: (mean_reversion_v2's fixed `stop_bps`), the ATR-scaled level trend_breakout
#: declares (max(75, ATR20/close)), and F268's 2% and 5% (gate distances).
FIXED_BPS = (75, 113, 200, 500)
HORIZON_BARS = 960          # 240 h of 15m bars: F268's strategy exit at hour 240
RECOVER_N = (1, 4, 16)      # same bar, 1 h, 4 h: chosen a priori, short/medium/long wick
#: "Hunted": after the trigger the price trades back to the ENTRY within 4 h,
#: the strong form of a stop run (stopped out, then the move fully reverses).
HUNT_N = 16
#: Round numbers (Osler 2003 clusters stop-loss sells just BELOW them):
#: BTC multiples of 1,000, XRP multiples of 0.10 — chosen a priori as the
#: coarse round levels; the band is the 0.30% just below one.
ROUND = {"BTC-USD": 1000.0, "XRP-USD": 0.10}
ROUND_BAND = 0.003
#: Confirmation rule: trigger only on a 1h close at or below the level, exit at
#: that close (the bot does it; a resting venue order cannot).


def load(sym):
    rows = []
    with open(SRC / f"{sym}_CC_15m.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append((r["date"], float(r["high"]), float(r["low"]),
                         float(r["close"])))
    d = np.array([r[0] for r in rows])
    return d, np.array([r[1] for r in rows]), np.array([r[2] for r in rows]), \
        np.array([r[3] for r in rows])


def atr20_1h(d, h, l, c):
    """ATR20 on 1h bars grouped by the 15m bars' own hour key (causal): the value
    for an hour is known at that hour's last 15m bar and carried forward."""
    n = len(c)
    out = np.full(n, np.nan)
    keys, hh, ll, cc, last = [], [], [], [], []
    for i in range(n):
        k = d[i][:13]
        if not keys or keys[-1] != k:
            keys.append(k); hh.append(h[i]); ll.append(l[i]); cc.append(c[i]); last.append(i)
        else:
            hh[-1] = max(hh[-1], h[i]); ll[-1] = min(ll[-1], l[i]); cc[-1] = c[i]; last[-1] = i
    hh, ll, cc = np.array(hh), np.array(ll), np.array(cc)
    prev = np.concatenate([[cc[0]], cc[:-1]])
    tr = np.maximum(hh - ll, np.maximum(abs(hh - prev), abs(ll - prev)))
    atr = np.convolve(tr, np.ones(20) / 20, mode="full")[:len(tr)]
    atr[:19] = np.nan
    cur = np.nan
    j = 0
    for i in range(n):
        while j < len(last) and last[j] <= i:
            cur = atr[j]; j += 1
        out[i] = cur
    return out


def shuffled(h, l, c, seed):
    """NULL: the same bars in a random order (seeded). Each bar keeps its own
    high/low/close relative to its open; the chain of opens is rebuilt. Wick
    SHAPE and volatility survive; any sequencing (a run, then a reversal) does not."""
    rng = np.random.default_rng(seed)
    o = np.concatenate([[c[0]], c[:-1]])
    rh, rl, rc = h / o, l / o, c / o
    idx = rng.permutation(len(c))
    rh, rl, rc = rh[idx], rl[idx], rc[idx]
    cc = c[0] * np.cumprod(rc)
    oo = np.concatenate([[c[0]], cc[:-1]])
    return oo * rh, oo * rl, cc


def one(sym, start, null_seed=None):
    d, h, l, c = load(sym)
    atr = atr20_1h(d, h, l, c)
    if null_seed is not None:
        h, l, c = shuffled(h, l, c, null_seed)
        atr = atr20_1h(d, h, l, c)
    entries = [i for i in range(len(d) - HORIZON_BARS - 1)
               if d[i] >= start and d[i].endswith("23:45")]   # bar closing 00:00
    res = {}
    levels = {f"{b}bps": (lambda i, b=b: b / 1e4) for b in FIXED_BPS}
    levels["ATR(tb_v1)"] = lambda i: max(75 / 1e4, (atr[i] / c[i]) if atr[i] == atr[i] else 75 / 1e4)
    # vol-scaled: k x ATR/close, k fixed a priori at 1.5 (a common practitioner
    # multiple; reported as a reading, not tuned to the sample)
    levels["1.5xATR"] = lambda i: 1.5 * atr[i] / c[i] if atr[i] == atr[i] else np.nan
    for name, dist in levels.items():
        trig = rec = {n: 0 for n in RECOVER_N}
        rec = {n: 0 for n in RECOVER_N}
        n_e = n_t = hunted = 0
        cost_all, cost_hunt, conf_t, conf_cost, conf_beyond = [], [], 0, [], []
        rb = {"in_band": [0, 0, 0], "out": [0, 0, 0]}   # entries, triggers, hunted
        for i in entries:
            dd = dist(i)
            if not dd == dd:
                continue
            n_e += 1
            P = c[i]
            S = P * (1 - dd)
            R = ROUND[sym]
            above = np.ceil(S / R) * R
            band = "in_band" if (above - S) / above <= ROUND_BAND else "out"
            rb[band][0] += 1
            seg_l = l[i + 1:i + 1 + HORIZON_BARS]
            hit = np.nonzero(seg_l <= S)[0]
            held = c[i + HORIZON_BARS] / P - 1
            if len(hit):
                j = i + 1 + hit[0]
                n_t += 1
                rb[band][1] += 1
                for n in RECOVER_N:
                    if (c[j:j + n] > S).any():
                        rec[n] += 1
                is_h = (h[j:j + HUNT_N] >= P).any()
                hunted += is_h
                rb[band][2] += is_h
                stopped = S / P - 1        # fill AT the level: a floor on the loss
                cost_all.append(held - stopped)
                if is_h:
                    cost_hunt.append(held - stopped)
            # confirmation: first 1h close (15m index ending :45) at/below S
            seg_c = c[i + 1:i + 1 + HORIZON_BARS]
            idx = [k for k in np.nonzero(seg_c <= S)[0]
                   if d[i + 1 + k].endswith(":45")]
            if idx:
                k = idx[0]
                conf_t += 1
                ex = seg_c[k] / P - 1
                conf_beyond.append((S / P - 1 - ex) * 1e4)
                conf_cost.append(held - ex)
        res[name] = dict(
            entries=n_e, triggered=n_t, trig_rate=n_t / max(n_e, 1),
            recover={n: rec[n] / max(n_t, 1) for n in RECOVER_N},
            hunted=hunted, hunted_rate=hunted / max(n_t, 1),
            stop_cost_bps_mean=1e4 * float(np.mean(cost_all)) if cost_all else None,
            hunted_cost_bps_mean=1e4 * float(np.mean(cost_hunt)) if cost_hunt else None,
            conf_triggered=conf_t, conf_rate=conf_t / max(n_e, 1),
            conf_beyond_bps_median=float(np.median(conf_beyond)) if conf_beyond else None,
            conf_beyond_bps_p95=float(np.percentile(conf_beyond, 95)) if conf_beyond else None,
            conf_cost_bps_mean=1e4 * float(np.mean(conf_cost)) if conf_cost else None,
            round_band=rb)
    return res, d, l, c


def market_wide(start, dist=113 / 1e4):
    """Of BTC's hunted triggers at 113 bps, how many fall in a 15m bar where XRP's
    own low is >= `dist` below its previous close (a same-bar market-wide sweep)."""
    db, hb, lb, cb = load("BTC-USD")
    dx, hx, lx, cx = load("XRP-USD")
    xi = {t: k for k, t in enumerate(dx)}
    n = both = 0
    for i in range(len(db) - HORIZON_BARS - 1):
        if db[i] < start or not db[i].endswith("23:45"):
            continue
        P = cb[i]; S = P * (1 - dist)
        hit = np.nonzero(lb[i + 1:i + 1 + HORIZON_BARS] <= S)[0]
        if not len(hit):
            continue
        j = i + 1 + hit[0]
        if not (hb[j:j + HUNT_N] >= P).any():
            continue
        k = xi.get(db[j])
        if k is None or k == 0:
            continue
        n += 1
        drop = lx[k] / cx[k - 1] - 1
        both += drop <= -0.5 * dist
    # base rate: any BTC 15m bar that itself fell >= dist below its previous
    # close (a BTC drop of the size that pierces), and the same XRP test
    base_n = base_both = 0
    for j in range(1, len(db)):
        if db[j] < start or lb[j] / cb[j - 1] - 1 > -dist:
            continue
        k = xi.get(db[j])
        if k is None or k == 0:
            continue
        base_n += 1
        base_both += lx[k] / cx[k - 1] - 1 <= -0.5 * dist
    return n, both, base_n, base_both


def main():
    out = []
    for wname, start in WINDOWS.items():
        for sym in ("BTC-USD", "XRP-USD"):
            res, d, _, _ = one(sym, start)
            out.append(f"== {sym} window {wname} (from {start}; data to {d[-1]}) ==")
            nul, _, _, _ = one(sym, start, null_seed=20261222)
            for name, r in res.items():
                rb = r["round_band"]
                def rate(x):
                    return (f"{x[2]}/{x[1]} hunted of {x[1]}/{x[0]} triggered"
                            if x[0] else "n/a")
                out.append(
                    f"  {name:11s} entries {r['entries']:5d}  trig {r['trig_rate']:.3f}"
                    f"  recover(same bar/1h/4h) "
                    + "/".join(f"{r['recover'][n]:.3f}" for n in RECOVER_N)
                    + f"  HUNTED(back to entry<=4h) {r['hunted_rate']:.3f} ({r['hunted']})"
                    f" [NULL shuffled bars: trig {nul[name]['trig_rate']:.3f} hunted {nul[name]['hunted_rate']:.3f}"
                    f" recover4h {nul[name]['recover'][16]:.3f}]"
                    f"  stop cost vs hold mean {r['stop_cost_bps_mean'] and round(r['stop_cost_bps_mean'],1)}bps"
                    f" (hunted {r['hunted_cost_bps_mean'] and round(r['hunted_cost_bps_mean'],1)})")
                out.append(
                    f"  {'':11s} CONFIRM(1h close): trig {r['conf_rate']:.3f}"
                    f"  exit beyond level median {r['conf_beyond_bps_median'] and round(r['conf_beyond_bps_median'],1)}bps"
                    f" p95 {r['conf_beyond_bps_p95'] and round(r['conf_beyond_bps_p95'],1)}"
                    f"  cost vs hold {r['conf_cost_bps_mean'] and round(r['conf_cost_bps_mean'],1)}bps"
                    f"  | ROUND band: in {rate(rb['in_band'])}; out {rate(rb['out'])}")
        n, both, bn, bb = market_wide(start)
        out.append(f"  MARKET-WIDE ({wname}): of {n} BTC hunted triggers at 113bps, "
                   f"{both} ({both / max(n, 1):.3f}) coincide with an XRP 15m drop "
                   f">= 56.5bps from its previous close in the same bar; BASE RATE: of "
                   f"{bn} BTC 15m bars whose low fell >= 113bps below the previous close, "
                   f"{bb} ({bb / max(bn, 1):.3f})")
    text = "\n".join(out)
    print(text)
    (Path(__file__).with_suffix(".out.txt")).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
