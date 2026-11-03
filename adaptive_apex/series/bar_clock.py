r"""Does a daily OHLC row describe ONE bar — and the bars that do, rebuilt where it does not.

F14, fault CL-487 (logged by prod-f7 under the leftovers rule while building CL-476's fill
convention, 2026-11-02; handed to prod-e0, 2026-11-03).

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
The row: *"The vendor FX crosses' daily OPEN column is on a different clock from their CLOSE
column from 2011 on, and no reader of an ohlcv file checks it."* What the estate does today in
its absence: every reader of an ohlcv row pairs its four prices as one bar. `series_clock`
(CL-410) settled which clock the CLOSE is on and reads no other column;
`fill_convention.open_clock` (CL-476) refuses a misaligned year for a next-open FILL and says
nothing about the bar. The range estimators (`execution/spread_estimate.py` Abdi-Ranaldo and
EDGE) pair the close with the high, low and open of the same row.

WHAT STATION 1 RESTATED (research/R-CL487-bar-clock.md section 1)
==================================================================
The row's words are right and its picture is half the story. Placed against each cross's own 1h
file (2021 on), the cross's OPEN, HIGH and LOW describe the row's own UTC day D, and its CLOSE is
the price at about 00:00 UTC of D: the close of D-1. So it is the CLOSE that sits a day off the
rest of its row, exactly CL-410's finding, and the bar the row's open, high and low belong to
closes in the NEXT row. XAUUSD.FOREX, from the same vendor, is coherent in every year, and moving
its close the crosses' way makes its Abdi-Ranaldo spread 182 bps instead of 43: no rule keyed on a
symbol or a suffix can be right. The clock is a property of a PERIOD of a file.

THE READING (pre-registered: artifacts/mc_cl487_bar_clock/preregistration.md, sha1 in
prereg_sha1.txt beside it, written before this module)
==================================================================================
Per calendar QUARTER (`series_clock.quarter_of`), over rows with a previous and a next row:

* RANGE leg, any venue: corr(log H/L, |own close return|) against corr(log H/L, |next close
  return|), separated by Steiger's test `series_clock.steiger_z` at `series_clock.Z_CRIT`. A
  day's range moves with that SAME day's return; when the close is late, it moves with the next.
* OPEN leg, continuous venues only, over rows that follow no closure (the previous row is the
  previous calendar day): on a market that never shut the open of a bar is the previous bar's close, so rms(log O/C_prev) is small on a coherent bar and rms(log O/C_own) is
  small on a close-late one, each over the period's close-to-close sd, at
  `fill_convention.OPEN_ALIGNED_MAX`. A session venue's overnight gap is real price movement, so
  the leg is not read there.
* MONTHS of the quarter with `series_clock.M_MIN` rows that read different lags make it MIXED.
* Continuous: the legs must agree, or one must speak alone; otherwise MIXED. Session: the range
  leg moves the verdict only on evidence; when it is inconclusive the bar is COHERENT by the
  venue's own definition of a session (stated, a priori).

THE JOIN — `coherent_bars`
==========================
A COHERENT quarter's row stands. A CLOSE_LATE quarter's row d takes the close of the row dated
d + 1 CALENDAR day (CL-410's unit); if that row is absent the bar is HELD. MIXED and UNMEASURED
rows are HELD. Every held date is returned with its reason, never dropped silently.

WHAT THIS DOES THAT NO CHECK REQUIRES
=====================================
It reads every period of every file rather than the three crosses the row names; it gives a
reader the bars it CAN use instead of only refusing; it names, on every reading, the venue class
and which leg decided; and it is keyed on the file's content (path, size, mtime), so a refetch
that restates history (F29) is a new reading, never a stale one.

LIMITS (stated; research note section 6)
=========================================
* The bar a CLOSE_LATE row rebuilds is the vendor's UTC day, not the 17:00 New York FX day; which
  series a loop reads is Hussain's open ruling (addendum 818), not this module's.
* `fill_convention.open_clock` keeps its own test for its own question (may open[i+1] stand for a
  FILL after close[i]); this module answers which bar a row describes. They agree in ONE
  direction only, which the gate pins: a year `open_clock` reads ALIGNED carries no CLOSE_LATE
  quarter. Its MISALIGNED does not mean a late close: a noisy open, or a weekend gap it reads and
  this module's open leg skips, causes it too (CHFZAR 2004-2008 read MISALIGNED there and COHERENT
  here).
* A quantised file (MXNZAR.FOREX's 0.0007 steps, CL-308) gives the range leg nothing to read; it
  reads MIXED, never a lag.

DETERMINISM: no clock is read; nothing is random; readings are memoised on the file's
(path, size, mtime).
"""
from __future__ import annotations

import datetime as _dt
import math
import os
import pathlib
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.series import series_clock as _sc

VERSION = "bar-clock-1"

COHERENT = "COHERENT"
CLOSE_LATE = "CLOSE_LATE"
MIXED = "MIXED"
UNMEASURED = "UNMEASURED"
VERDICTS = (COHERENT, CLOSE_LATE, MIXED, UNMEASURED)
#: the lag each acting verdict means: the row offset (in CALENDAR days) of the row carrying the
#: close of the bar this row's open, high and low describe.
LAG = {COHERENT: 0, CLOSE_LATE: 1}

CONTINUOUS = "continuous"
SESSION = "session"

INCONCLUSIVE = None

SESSION_DEFAULT = ("session default: an exchange session's open, high, low and close are one "
                   "session by the venue's definition, and the range leg did not move it")
HELD_MIXED = "the quarter's bar clock is MIXED"
HELD_UNMEASURED = "the quarter's bar clock is UNMEASURED"
HELD_NO_CLOSE_ROW = "the row carrying this bar's close (the next calendar day) is absent"
HELD_OUTSIDE = "outside every read quarter"


def _open_max() -> float:
    """`fill_convention.OPEN_ALIGNED_MAX`, read from its owner, never copied (CL-476: derived
    from the empty gap between the aligned and misaligned populations)."""
    from adaptive_apex.research import fill_convention as _fc
    return float(_fc.OPEN_ALIGNED_MAX)


def venue_class_for(symbol: str) -> str:
    """The one venue classifier, `fill_convention.venue_class_for`."""
    from adaptive_apex.research import fill_convention as _fc
    return CONTINUOUS if _fc.venue_class_for(symbol) == _fc.CONTINUOUS else SESSION


Row = Tuple[str, float, float, float, float]          # (date, open, high, low, close)


@dataclass(frozen=True)
class LegReading:
    lag: Optional[int]               # 0, 1, or None (inconclusive / not read)
    n: int
    detail: Mapping[str, Optional[float]]


@dataclass(frozen=True)
class PeriodBar:
    period: str
    verdict: str
    n: int
    range_leg: LegReading
    open_leg: Optional[LegReading]
    reason: str


@dataclass(frozen=True)
class BarClockReading:
    symbol: Optional[str]
    venue_class: str
    periods: Mapping[str, PeriodBar]
    version: str = VERSION

    def verdict_on(self, date: str) -> str:
        p = self.periods.get(_sc.quarter_of(date))
        return p.verdict if p else UNMEASURED

    def counts(self) -> Dict[str, int]:
        out = {v: 0 for v in VERDICTS}
        for p in self.periods.values():
            out[p.verdict] += 1
        return out


@dataclass(frozen=True)
class CoherentBars:
    bars: List[Row]
    held: List[Tuple[str, str]] = field(default_factory=list)
    reading: Optional[BarClockReading] = None

    def summary(self) -> dict:
        reasons: Dict[str, int] = {}
        for _, why in self.held:
            reasons[why] = reasons.get(why, 0) + 1
        outside = sum(1 for _d, _o, h, l, c in self.bars if not (l <= c <= h))
        return {"version": VERSION, "bars": len(self.bars), "held": len(self.held),
                "held_by_reason": reasons,
                # recorded, never patched: a kept bar whose close lies outside its own range
                "close_outside_range": outside,
                "periods": self.reading.counts() if self.reading else {},
                "venue_class": self.reading.venue_class if self.reading else None}


# ---------------------------------------------------------------- the legs

def _rms(xs: Sequence[float]) -> float:
    return math.sqrt(sum(x * x for x in xs) / len(xs)) if xs else 0.0


def _pstdev(xs: Sequence[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / n)


def _triples(rows: Sequence[Row]) -> List[Tuple[str, Row, float, float, int]]:
    """(date, row, previous close, next close, calendar days since the previous row) for every row
    with both neighbours, file order."""
    out = []
    for k in range(1, len(rows) - 1):
        gap = (_dt.date.fromisoformat(rows[k][0]) - _dt.date.fromisoformat(rows[k - 1][0])).days
        out.append((rows[k][0], rows[k], rows[k - 1][4], rows[k + 1][4], gap))
    return out


def range_leg(items: Sequence[Tuple[str, Row, float, float]]) -> LegReading:
    rng, own, nxt = [], [], []
    for _, (_, _o, h, l, c), c0, c2, _gap in items:
        rng.append(math.log(h / l))
        own.append(abs(math.log(c / c0)))
        nxt.append(abs(math.log(c2 / c)))
    n = len(rng)
    a, b, x = _sc._pearson(rng, own), _sc._pearson(rng, nxt), _sc._pearson(own, nxt)
    detail = {"r_own": a, "r_next": b, "r_cross": x, "z": None}
    if a is None or b is None or x is None:
        return LegReading(INCONCLUSIVE, n, detail)
    best, other, lag = (a, b, 0) if a >= b else (b, a, 1)
    z = _sc.steiger_z(best, other, x, n)
    detail["z"] = z
    return LegReading(lag if z >= _sc.Z_CRIT else INCONCLUSIVE, n, detail)


def open_leg(items: Sequence[Tuple[str, Row, float, float, int]]) -> LegReading:
    """The leg's premise holds only where the market never shut between the previous row and this
    one, so a row whose previous row is more than one calendar day earlier (a weekend, a holiday, a
    missing day) is not read (pre-registration amendment 3, A6)."""
    gp, go, cc = [], [], []
    for _, (_, o, _h, _l, c), c0, _c2, gap in items:
        if gap > 1:
            continue
        gp.append(math.log(o / c0))
        go.append(math.log(o / c))
        cc.append(math.log(c / c0))
    n = len(cc)
    s = _pstdev(cc)
    if s <= 0:
        return LegReading(INCONCLUSIVE, n, {"g_prev": None, "g_own": None})
    g_prev, g_own = _rms(gp) / s, _rms(go) / s
    cut = _open_max()
    lag = (0 if g_prev < cut <= g_own else 1 if g_own < cut <= g_prev else INCONCLUSIVE)
    return LegReading(lag, n, {"g_prev": g_prev, "g_own": g_own})


def _decide(rl: LegReading, ol: Optional[LegReading], venue_class: str) -> Tuple[Optional[int], str]:
    if venue_class == SESSION:
        if rl.lag is None:
            return 0, SESSION_DEFAULT
        return rl.lag, "range leg"
    legs = [(name, l.lag) for name, l in (("range", rl), ("open", ol)) if l is not None and l.lag is not None]
    if not legs:
        return None, "neither leg conclusive"
    lags = {lag for _, lag in legs}
    if len(lags) > 1:
        return None, "the range and open legs disagree"
    return lags.pop(), " and ".join(name for name, _ in legs) + " leg" + ("s" if len(legs) > 1 else "")


def _month_lags(items, venue_class: str, deciding: str) -> List[int]:
    by: Dict[str, list] = {}
    for it in items:
        by.setdefault(it[0][:7], []).append(it)
    lags = []
    for _, its in sorted(by.items()):
        if len(its) < _sc.M_MIN:
            continue
        if venue_class == CONTINUOUS and "open" in deciding:      # the sharper leg decides
            lag = open_leg(its).lag
        else:
            lag = range_leg(its).lag
        if lag is not None:
            lags.append(lag)
    return lags


def read_period(period: str, items, venue_class: str) -> PeriodBar:
    # A row whose high equals its low carries ONE price, not a bar (the vendor writes the close into
    # all four columns: LTC-USD.CC 2011-2013, MXNZAR.FOREX's quantised years); on it the open leg's
    # g_own is 0 by construction and would read a late close that is not there. Only rows with a
    # range are read (pre-registration amendment 4, A7).
    items = [it for it in items if it[1][2] > it[1][3]]
    n = len(items)
    if n < _sc.N_MIN:
        empty = LegReading(INCONCLUSIVE, n, {})
        return PeriodBar(period, UNMEASURED, n, empty, None,
                         f"{n} rows with a range < N_MIN {_sc.N_MIN}")
    rl = range_leg(items)
    ol = open_leg(items) if venue_class == CONTINUOUS else None
    lag, why = _decide(rl, ol, venue_class)
    if lag is None:
        return PeriodBar(period, MIXED, n, rl, ol, why)
    if why != SESSION_DEFAULT:
        months = _month_lags(items, venue_class, why)
        if len(set(months)) > 1:
            return PeriodBar(period, MIXED, n, rl, ol, "its months read different lags")
    return PeriodBar(period, COHERENT if lag == 0 else CLOSE_LATE, n, rl, ol, why)


def read_bars(rows: Sequence[Row], *, venue_class: str, symbol: Optional[str] = None,
              unit: str = "quarter") -> BarClockReading:
    """The reading of one file's rows (date-ascending, positive prices, high >= low)."""
    if venue_class not in (CONTINUOUS, SESSION):
        raise ValueError(f"venue_class must be {CONTINUOUS!r} or {SESSION!r}")
    key = _sc.UNITS[unit]
    by: Dict[str, list] = {}
    for it in _triples(_clean(rows)):
        by.setdefault(key(it[0]), []).append(it)
    periods = {p: read_period(p, its, venue_class) for p, its in sorted(by.items())}
    return BarClockReading(symbol, venue_class, periods)


def _clean(rows: Sequence[Row]) -> List[Row]:
    out = []
    for r in rows:
        d, o, h, l, c = r[:5]
        if min(o, h, l, c) > 0 and h >= l and all(math.isfinite(v) for v in (o, h, l, c)):
            out.append((d[:10], float(o), float(h), float(l), float(c)))
    return out


def coherent_bars(rows: Sequence[Row], reading: BarClockReading, *,
                  unit: str = "quarter") -> CoherentBars:
    """Each kept bar's four prices describe one bar, keyed by the row of its open, high and low."""
    key = _sc.UNITS[unit]
    clean = _clean(rows)
    close_of = {d: c for d, _o, _h, _l, c in clean}
    bars: List[Row] = []
    held: List[Tuple[str, str]] = []
    for d, o, h, l, c in clean:
        p = reading.periods.get(key(d))
        if p is None:
            held.append((d, HELD_OUTSIDE))
        elif p.verdict == COHERENT:
            bars.append((d, o, h, l, c))
        elif p.verdict == CLOSE_LATE:
            nd = (_dt.date.fromisoformat(d) + _dt.timedelta(days=LAG[CLOSE_LATE])).isoformat()
            cn = close_of.get(nd)
            if cn is None:
                held.append((d, HELD_NO_CLOSE_ROW))
            else:
                bars.append((d, o, h, l, cn))
        else:
            held.append((d, HELD_MIXED if p.verdict == MIXED else HELD_UNMEASURED))
    return CoherentBars(bars, held, reading)


# ---------------------------------------------------------------- the cache

_MEMO: Dict[Tuple[str, int, int], Tuple[List[Row], BarClockReading]] = {}


def read_ohlcv_rows(path) -> List[Row]:
    """The raw (date, open, high, low, close) of an ohlcv file, through the cache's shared reader
    (CL-351: a plain read blocks the publish)."""
    from adaptive_apex.runtime.durable_replace import read_shared_text
    lines = read_shared_text(str(path)).splitlines()
    if not lines:
        return []
    head = lines[0].split(",")
    ix = [head.index(c) for c in ("date", "open", "high", "low", "close")]
    out: List[Row] = []
    for line in lines[1:]:
        parts = line.split(",")
        try:
            out.append((parts[ix[0]][:10], *(float(parts[i]) for i in ix[1:])))
        except (IndexError, ValueError):
            continue
    return _clean(out)


def symbol_for_path(path) -> str:
    """`CHFZAR_FOREX_ohlcv.csv` -> `CHFZAR.FOREX` (the cache's own spelling, `market_data`'s
    `safe` name, reversed at the LAST underscore)."""
    stem = pathlib.Path(path).name
    if stem.endswith("_ohlcv.csv"):
        stem = stem[: -len("_ohlcv.csv")]
    base, _, suffix = stem.rpartition("_")
    return f"{base}.{suffix}" if base else stem


def reading_for_path(path, *, symbol: Optional[str] = None) -> Tuple[List[Row], BarClockReading]:
    p = pathlib.Path(path)
    st = os.stat(p)
    memo_key = (str(p.resolve()), st.st_size, st.st_mtime_ns)
    hit = _MEMO.get(memo_key)
    if hit is not None:
        return hit
    sym = symbol or symbol_for_path(p)
    rows = read_ohlcv_rows(p)
    out = (rows, read_bars(rows, venue_class=venue_class_for(sym), symbol=sym))
    _MEMO[memo_key] = out
    return out


def coherent_for(symbol: str, *, cache_dir=None) -> CoherentBars:
    """The coherent bars of a symbol's cached ohlcv file. Reads the cache only."""
    safe = symbol.replace("/", "-").replace(".", "_")
    path = _sc._cache_dir(cache_dir) / f"{safe}_ohlcv.csv"
    rows, reading = reading_for_path(path, symbol=symbol)
    return coherent_bars(rows, reading)
