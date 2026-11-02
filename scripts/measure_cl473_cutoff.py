"""CL-473: the own-data leg behind R-CL473-1 and R-CL473-2 (read-only; prints JSON).

Two measurements, neither reading a return. The families were chosen WITHOUT
looking at performance, so no holdout is touched.

1. MECHANICS of the shipped swing rules against the theme's existing reversal
   candidates, on cached daily series: trades a year, mean hold in bars, and
   the share of time in the market.

2. THE CLOSING-AUCTION CUTOFF. An entry decided on the day's final close is not
   knowable when MOC orders close: 15:50 ET on NYSE, by its own fact sheet. For
   each US name with a 15-minute cache, this counts the entry days whose signal
   differs when the day's last close is replaced by the 15:45 close (the close
   of the bar starting 15:30). The range rule IBS ((C-L)/(H-L) < 0.2) is
   measured the same way, on the max and min of the 15-minute closes on both
   sides, so only the TIMING differs. That is the evidence for refusing the
   day's range as an entry input (R-CL473-2).

The 15-minute cache holds closes only, stamped in UTC; regular hours are read
in America/New_York. DETERMINISM: no clock and no randomness; the cache is read
as it stands.

Usage: py -3.14 scripts/measure_cl473_cutoff.py > <out.json>
"""
from __future__ import annotations

import collections
import csv
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.research.family_scope import read_closes  # noqa: E402
from adaptive_apex.runtime.durable_replace import open_shared  # noqa: E402

NY = ZoneInfo("America/New_York")
US = ("SPY_US", "QQQ_US", "AAPL_US", "MSFT_US", "XOM_US", "GLD_US", "AMD_US", "EFA_US")
MECH = US + ("BTC-USD_CC", "ETH-USD_CC", "EURUSD_FOREX", "XAUUSD_FOREX")
NEW = ("rsi2_trend", "double_seven")   # double_seven: measured, then REFUSED (R2)
ANCHORS = ("rsi_reversion", "stretch_reversion", "stoch_rsi")
IBS_ENTRY = 0.2           # Kinlay 2016 / Pagonidis 2013's published threshold
CUTOFF_BAR_START = 930    # 15:30 ET: its close is the 15:45 print
LAST_BAR_START = 945      # 15:45 ET: the session's last 15-minute bar
MIN_BARS = 24             # a near-complete regular session; CHOSEN A PRIORI


def _double_seven(s, i, p, pos):
    """Connors & Alvarez's Double 7s, as built and measured for CL-473, then
    REFUSED by addendum 533 R2 (breadth +0.182 against the ruled 0.5). It is
    kept here, not in the shipped library, so the measurement stays
    reproducible and no rule is built and never called."""
    n = p["N"]
    if i + 1 < n:
        return 0
    window = [v for _, v in s[i - n + 1:i + 1]]
    px = s[i][1]
    if pos:
        return 0 if px >= max(window) else pos
    if px <= min(window) and rs._trend_ok(s, i, p["trend"]):
        return 1
    return 0


RULES = {**{f: (rs.SINGLE[f], rs.GRIDS[f][1]) for f in ("rsi2_trend",) + ANCHORS},
         "double_seven": (_double_seven, {"N": 7, "trend": 200})}


def _cache(name):
    return os.path.join(REPO, "data", "cache", name)


def mechanics():
    out = {}
    for stem in MECH:
        s = read_closes(_cache(f"{stem}_daily.csv"))[-3000:]
        if len(s) < 600:
            continue
        bpy = 365 if "-USD" in stem else (260 if "FOREX" in stem else 252)
        row = {}
        for fam in NEW + ANCHORS:
            (fn, p), pos, ps = RULES[fam], 0, []
            for i in range(rs.WARMUP, len(s)):
                pos = fn(s, i, p, pos)
                ps.append(1 if pos else 0)
            trades = sum(1 for a, b in zip([0] + ps, ps) if b and not a)
            row[fam] = {"trades_per_year": round(trades / (len(ps) / bpy), 1),
                        "mean_hold_bars": round(sum(ps) / trades, 1) if trades else None,
                        "time_in_market": round(sum(ps) / len(ps), 3)}
        out[stem] = row
    return out


def _sessions(stem):
    days = collections.defaultdict(list)
    with open_shared(_cache(f"{stem}_15m.csv"), "utf-8") as fh:
        for r in csv.reader(fh):
            try:
                t = datetime.strptime(r[0], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
                v = float(r[1])
            except (ValueError, IndexError):
                continue
            loc = t.astimezone(NY)
            m = loc.hour * 60 + loc.minute
            if 570 <= m < 960:
                days[loc.date().isoformat()].append((m, v))
    return days


def _ibs(c, h, lo):
    return None if h <= lo else (c - lo) / (h - lo)


def cutoff():
    out, pooled = {}, collections.Counter()
    for stem in US:
        days = _sessions(stem)
        s = read_closes(_cache(f"{stem}_daily.csv"))
        idx = {d: i for i, (d, _) in enumerate(s)}
        cnt = collections.Counter()
        for day, bars in sorted(days.items()):
            bars.sort()
            if len(bars) < MIN_BARS or bars[-1][0] != LAST_BAR_START:
                continue
            cut = [v for m, v in bars if m <= CUTOFF_BAR_START]
            fin = [v for _, v in bars]
            a, b = _ibs(cut[-1], max(cut), min(cut)), _ibs(fin[-1], max(fin), min(fin))
            if a is not None and b is not None:
                cnt["ibs_final_entries"] += b < IBS_ENTRY
                cnt["ibs_flips"] += (a < IBS_ENTRY) != (b < IBS_ENTRY)
            i = idx.get(day)
            if i is None or i < rs.WARMUP + 10:
                continue
            # the adjusted daily close, with today's replaced by the 15:45 print
            # scaled to the daily series' units
            early = s[:i] + [(day, cut[-1] * s[i][1] / fin[-1])]
            for fam in NEW + ANCHORS:
                fn, p = RULES[fam]
                e_final = fn(s, i, p, 0) == 1
                e_early = fn(early, i, p, 0) == 1
                cnt[f"{fam}_final_entries"] += e_final
                cnt[f"{fam}_flips"] += e_final != e_early
        out[stem] = dict(cnt)
        pooled.update(cnt)
    share = {}
    for fam in ("ibs",) + NEW + ANCHORS:
        e, f = pooled[f"{fam}_final_entries"], pooled[f"{fam}_flips"]
        share[fam] = {"entry_days": e, "flips": f, "flip_share": round(f / e, 3) if e else None}
    return {"per_instrument": out, "pooled": share}


def main():
    print(json.dumps({"mechanics": mechanics(), "cutoff": cutoff(),
                      "definition": __doc__.split("\n\n")[2].strip()},
                     indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
