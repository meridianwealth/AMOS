"""Which clock IS the vendor's FX daily candle on? — read from the vendor's OWN
1-minute bars, never inferred from the cached one-price hourly feed.

F14, the FX aligned daily-candle build (CL-327, addendum 797). This module is
the VENDOR COMPARISON and nothing else; the cutoff is `series/fx_day.py`'s and
the minutes are `market_data.eodhd_minutes`'.

THE QUESTION
============
R-F14-1 (interim option (a)) trusts a vendor FX daily bar only from 00:00 UTC
of the next day, because the hourly feed put the vendor's close nearest
16:00 New York for 98 pairs, 17:00 NY for 23 and 00:00 UTC for 21. The hourly
feed is a DIFFERENT, one-price feed, so that reading said which hour was
nearest and could not say whether any hour reproduced the close. This module
builds the vendor's candidate closes from the same minutes and asks which one
reproduces the vendor's own daily close, day by day.

THE STATISTIC (pre-registered in research/R-F14-fx-aligned-candle.md §1,
fixed in this module before the first real reading)
====================================================
For pair p, candidate clock c, shared weekday D (a vendor daily row AND a
built close at c, the newest minute no more than 60 min stale):

    e(p, c, D) = |log(C_built(p, c, D) / C_vendor(p, D))|  in basis points

* `m(p, c)` = the median of e over the shared days;
* `w(p, c)` = the share of UNTIED shared days on which c is strictly the
  closest candidate (a day where the two closest are equal within
  `TIE_BP` says nothing about which clock it was);
* VERDICT, in order:
  - INSUFFICIENT when fewer than `MIN_DAYS` (40) days are shared;
  - MATCH(c) when c has the least m, m(p, c) <= `TOL_BP` (1.0 bp) and
    w(p, c) >= `MIN_WIN` (0.80);
  - AMBIGUOUS when the least m is within TOL_BP but no candidate wins 80%
    of the untied days — two clocks the data cannot tell apart, which is a
    HOLD (it is never resolved to the nearer one);
  - NONE when no candidate is within TOL_BP — another clock or another feed,
    a finding, never forced to the nearest (`diagnose` then sweeps the
    close time from 36 h before to 36 h after 00:00 UTC on D by the return
    correlation; that sweep is labelled DIAGNOSTIC and was not
    pre-registered).

TOL_BP is chosen a priori: a vendor daily built from these minutes
reproduces to rounding (zero), and a close one hour off moves by the hour's
return, whose median on an FX major is several basis points; 1 bp is a tenth
of the latter and well above the former. MIN_WIN = 0.80 is chosen a priori as
"four days in five"; MIN_DAYS = 40 as two trading months. Sensitivity at 0.5
and 2.0 bp is reported in the note and decides nothing.

PLANTS (scripts/mc_f14_fx_candle.py P2): a vendor candle planted on another
clock must read NONE, and its twin on 16:00 NY must read MATCH(NY1600).
"""

from __future__ import annotations

import datetime as _dt
import math
import statistics
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.series import fx_day as FD
from adaptive_apex.series.fx_candle import closes_by_clock

TOL_BP = 1.0
MIN_WIN = 0.80
MIN_DAYS = 40
TIE_BP = 0.01

MATCH = "MATCH"
AMBIGUOUS = "AMBIGUOUS"
NONE = "NONE"
INSUFFICIENT = "INSUFFICIENT"


@dataclass
class PairReading:
    symbol: str
    verdict: str
    clock: Optional[str]
    days: int
    median_bp: Dict[str, Optional[float]]
    win_share: Dict[str, Optional[float]]
    untied_days: int
    first: Optional[str] = None
    last: Optional[str] = None
    per_day: Dict[str, Dict[str, float]] = field(default_factory=dict, repr=False)

    def record(self) -> dict:
        return {"symbol": self.symbol, "verdict": self.verdict,
                "clock": self.clock, "days": self.days,
                "median_bp": self.median_bp, "win_share": self.win_share,
                "untied_days": self.untied_days, "first": self.first,
                "last": self.last}


def _bp(a: float, b: float) -> float:
    return abs(math.log(a / b)) * 1e4


def read_pair(symbol: str, built: Mapping[str, Mapping[str, float]],
              vendor: Mapping[str, float], *, tol_bp: float = TOL_BP,
              min_win: float = MIN_WIN, min_days: int = MIN_DAYS) -> PairReading:
    """The verdict for one pair from its candidate closes and the vendor's
    daily closes ({iso day: close}). Only WEEKDAYS on which the vendor row
    and EVERY candidate exist are shared, so each clock is judged on the same
    days."""
    labels = list(built)
    shared = sorted(d for d in vendor
                    if _dt.date.fromisoformat(d).weekday() in FD.TRADING_WEEKDAYS
                    and all(d in built[l] for l in labels) and vendor[d] > 0)
    per_day = {d: {l: _bp(built[l][d], vendor[d]) for l in labels} for d in shared}
    med = {l: (statistics.median(per_day[d][l] for d in shared) if shared else None)
           for l in labels}
    wins = {l: 0 for l in labels}
    untied = 0
    for d in shared:
        e = sorted((per_day[d][l], l) for l in labels)
        if len(e) > 1 and e[1][0] - e[0][0] <= TIE_BP:
            continue
        untied += 1
        wins[e[0][1]] += 1
    share = {l: (wins[l] / untied if untied else None) for l in labels}
    first, last = (shared[0], shared[-1]) if shared else (None, None)
    if len(shared) < min_days:
        return PairReading(symbol, INSUFFICIENT, None, len(shared), med, share,
                           untied, first, last, per_day)
    best = min(labels, key=lambda l: med[l])
    if med[best] > tol_bp:
        verdict, clock = NONE, None
    elif (share[best] or 0.0) >= min_win:
        verdict, clock = MATCH, best
    else:
        verdict, clock = AMBIGUOUS, None
    return PairReading(symbol, verdict, clock, len(shared), med, share, untied,
                       first, last, per_day)


#: The DIAGNOSTIC offset sweep: minutes from 00:00 UTC on D, from 36 hours
#: before to 36 hours after, every 15 minutes. Not pre-registered.
SWEEP_MIN = tuple(range(-36 * 60, 36 * 60 + 1, 15))


def _corr(a: Sequence[float], b: Sequence[float]) -> Optional[float]:
    if len(a) < 3:
        return None
    ma, mb = statistics.fmean(a), statistics.fmean(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    if not sa or not sb:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def diagnose(rows: Sequence[dict], vendor: Mapping[str, float],
             days: Iterable[_dt.date], offsets: Sequence[int] = SWEEP_MIN,
             top: int = 3) -> dict:
    """WHEN is the vendor's close, read from the minutes? DIAGNOSTIC only:
    not pre-registered, it explains a non-MATCH and decides nothing.

    For each offset (minutes from 00:00 UTC on D) the minute close there is
    read for every day (no more than 60 minutes stale). Two statistics:

    * `corr`: the correlation of the vendor's day-to-day log returns with
      the minutes' at that offset. It peaks at the vendor's clock even when
      the vendor's daily comes from ANOTHER FEED, because feed noise is
      independent of the timing; measured 2026-10-19 the peak is sharp
      (CHFZAR 0.9988 at 0.0 h, 0.9965 a quarter-hour either side).
    * `median_bp`: the level match at that offset. A level minimum alone
      lands at the market's QUIETEST hour when no offset reproduces the
      vendor (a small hourly move looks like a near match), which is why
      the correlation leads.

    Returns the `top` offsets by correlation, each with its level median and
    the number of returns compared."""
    import bisect
    days = [d for d in days if d.isoformat() in vendor and vendor[d.isoformat()] > 0]
    stamps = sorted((int(r["timestamp"]), float(r["close"])) for r in rows
                    if r.get("timestamp") is not None and r.get("close"))
    keys = [s for s, _ in stamps]
    res = []
    for off in offsets:
        pts = []
        for d in days:
            t = int(_dt.datetime.combine(d, _dt.time(0), FD.UTC).timestamp()) + off * 60
            i = bisect.bisect_right(keys, t - 60) - 1
            pts.append(stamps[i][1] if i >= 0 and t - (keys[i] + 60) <= 3600 else None)
        a, b, lev = [], [], []
        for k, d in enumerate(days):
            if pts[k] is None:
                continue
            lev.append(_bp(pts[k], vendor[d.isoformat()]))
            if k and pts[k - 1] is not None:
                a.append(math.log(vendor[d.isoformat()] / vendor[days[k - 1].isoformat()]))
                b.append(math.log(pts[k] / pts[k - 1]))
        c = _corr(a, b)
        if c is not None:
            res.append({"offset_h": off / 60, "corr": round(c, 5),
                        "median_bp": round(statistics.median(lev), 3) if lev else None,
                        "returns": len(a)})
    res.sort(key=lambda r: -r["corr"])
    return {"label": "DIAGNOSTIC (not pre-registered)", "best": res[:top]}


def latest_close_offset_h(diag: Mapping) -> Optional[float]:
    """The diagnostic's best offset in hours from 00:00 UTC on D, or None.
    R-F14-1's option (a) trusts a bar from 00:00 UTC on D+1, offset +24 h:
    a vendor close at an offset above 24 would be trusted before it closed."""
    best = (diag or {}).get("best") or []
    return best[0]["offset_h"] if best else None


def divergence(built: Mapping[str, float], vendor: Mapping[str, float]) -> dict:
    """The CANONICAL candle's divergence from the vendor's daily close on the
    shared weekdays: the characterisation §1 asks for, per pair."""
    e = [_bp(built[d], vendor[d]) for d in sorted(built) if d in vendor
         and vendor[d] > 0
         and _dt.date.fromisoformat(d).weekday() in FD.TRADING_WEEKDAYS]
    if not e:
        return {"days": 0}
    q = statistics.quantiles(e, n=20) if len(e) >= 20 else None
    return {"days": len(e), "median_bp": statistics.median(e),
            "p95_bp": q[18] if q else max(e), "max_bp": max(e)}


def vendor_weekend_rows(vendor_rows: Iterable[Tuple[str, float]]) -> Dict[str, int]:
    """How many of the vendor's daily rows fall on a Saturday or a Sunday —
    rows no trading day of the ruled convention can stand on."""
    out = {"saturday": 0, "sunday": 0, "rows": 0}
    for d, _ in vendor_rows:
        out["rows"] += 1
        wd = _dt.date.fromisoformat(d[:10]).weekday()
        if wd == 5:
            out["saturday"] += 1
        elif wd == 6:
            out["sunday"] += 1
    return out
