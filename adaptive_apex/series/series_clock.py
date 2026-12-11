r"""Which CLOCK is a daily file on, period by period — and a join that respects it.

F14, fault CL-410 (logged by prod-49 while folding F02 / CL-396, 2026-10-26).

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
The row: *"the SAME instrument's daily file and intraday file disagree by one
day ... and nothing records which clock a series is on."* What the estate does
today in its absence: every reader that joins two instruments' daily series by
date (`stats/alignment.aligned_observations` and its callers: g4's held book,
`testing/capital_framework.instrument_risk`'s ERC correlations) pairs the
vendor's stamps as they are. On the cache measured 2026-10-27, CHFZAR against
its own USD leg ZARUSD reads **0.002** joined that way and **-0.797** on the two
1h files compounded on one UTC day.

WHAT STATION 1 RESTATED (research/R-CL410-series-clock.md §1)
=============================================================
* The offset is in the vendor's DAILY file. Triangulating each cross from its
  two USD legs, the cross's 1h file agrees with them at lag 0 (CHFZAR 0.987)
  and its daily file is the outlier — the vendor's close is the 00:00 UTC price
  labelled with the date that midnight begins (ledger addendum 818 measured the
  same close time from the vendor's minutes).
* The clock CHANGES over history: CHFZAR, CHFSGD, EURZAR and GBPZAR read lag 0
  every year to 2010 and lag -1 every year from 2011. One lag per symbol, which
  the row's measurement reads, is wrong for every year it does not cover.
* Of the row's "9 crypto offsets" and "7 at lag +1", none is a clock: every lag
  reads near zero (UNI -0.028 / -0.004 / 0.003). Those two files describe
  unrelated returns; a reader must say UNRELATED, never pick the largest noise.

THE READING (pre-registered: artifacts/mc_cl410_series_clock/preregistration.md
and its amendment 1, sha in prereg_sha1.txt, written before this module)
==============================================================================
Unit: a calendar QUARTER of the daily file. For daily close-to-close return
y(D) and anchor return a(D + l), l in `LAGS`, r(l) is their Pearson correlation
over the quarter's dates. The anchor is the series' own intraday bars
compounded per UTC day (`INTRADAY`), or — for an FX cross with no intraday in
the quarter — the triangulation of its two USD legs' daily files
(`TRIANGULATION`; a RELATIVE clock: it reads the cross against its legs, and the
anchor is named on every period so a consumer can refuse it). A lag is in
CALENDAR days, so an offset bar stamped Saturday is read against Friday's UTC
day.

Verdict, in order — every constant chosen a priori, basis beside it:

1. UNMEASURED when n < `N_MIN` (40: the estate's floor for THIS question,
   `series/fx_vendor_compare.MIN_DAYS`, "two trading months", the clock of the
   vendor's FX daily candle; above Steiger's "with confidence when sample size
   exceeds 20", p.247). Not g4's 60 — `stats/alignment` warns against a floor
   chosen for a different quantity, and 60 left every winter quarter of the
   crosses unmeasured: there is no Sunday 1h bar in US winter, so a winter
   quarter forms 52-56 pairs (pre-registration amendment 2).
2. UNRELATED when max r < `R_MIN` (0.5; derived from data: aligned files read
   0.82-0.998 at their lag on this cache, unrelated pairs at most 0.18).
3. MIXED when the quarter's MONTHS with at least `M_MIN` (15) pairs do not all
   share its best lag — a clock that changed inside the quarter. A "second lag
   above a threshold" rule was rejected a priori: a close a few hours off a UTC
   day (16:00 New York) legitimately puts part of its variance on the next day.
4. MIXED when the best lag does not beat the runner-up by Steiger's (1980) test
   for two correlations sharing one variable, eq. (14),
   ``Z1* = (N-3)^0.5 (z_b - z_s) (2 - 2 s)^-0.5`` with ``s`` the Pearson-Filon
   covariance, eq. (3), at the pooled correlation, at one-sided `ALPHA` 0.001.
   A held quarter is never resolved to the nearer lag. Steiger assumes normal
   independent rows; the gate measures the test's size on fat-tailed,
   volatility-clustered returns (I8) rather than trusting it.
4b. Where a verdict ACTS — an OFFSET, which moves dates, or any verdict on the
   derived TRIANGULATION anchor — the best lag must carry at least `D_MIN`
   (0.80) of the bar's variance: r_b >= 0.80, since for returns summed over
   hours r is the overlapping share itself. Below it the quarter is MIXED. A
   whole-day relabel cannot represent a partial-day clock (Burns, Engle &
   Mezrich 1998): a 12:00 UTC close puts about 64% of its variance on the
   previous UTC day and passes step 4. 0.80 is chosen a priori from the
   estate's precedent for this question (`series/fx_vendor_compare.MIN_WIN`,
   "four days in five"); the real crosses' offset quarters read 0.89-0.99.
   An ALIGNED reading on the series' own intraday anchor moves nothing and is
   exempt: applying the rule there would hold 8.4% of aligned FX quarters on
   the real cache for no gain (pre-registration amendments 3-5).
5. Otherwise ALIGNED (best lag 0) or OFFSET(best lag).

THE JOIN — `align`
==================
Only an OFFSET period's dates move, to D + lag: the trading day the bar
summarises. A bar moved onto a Saturday or Sunday of a weekday calendar is
DROPPED for kind 'close' (a close-to-close return across the gap still carries
it) and COMPOUNDED into the next kept weekday for kind 'return'. Every other
date is HELD — returned with its reason, never silently dropped (CONSORT, as
g4 accounts its members): MIXED, UNRELATED, UNMEASURED, a date outside every
period, and two rows landing on one date ('collision', which happens where an
ALIGNED period meets an OFFSET one).

WHAT THIS DOES THAT NO CHECK REQUIRES
=====================================
It reads every period, not the window a check happens to cover; it names its
anchor; it returns the held dates so a caller can count what its answer does
not stand on; and its reading is keyed on the daily file's content, so a
refetch that restates history (F29) is a new reading, never a stale one.

LIMITS (stated; research note §6)
=================================
* A whole-day relabel cannot represent a partial-day gap. After it, a cross
  closing at 00:00 UTC still ends 2-3 hours after a major's 17:00 New York
  close, and the correlation stays attenuated by that much (Burns, Engle &
  Mezrich 1998). The estate's own 17:00 New York candle
  (`series/fx_candle.py`) is the instrument that removes it; WHICH series a
  loop reads is Hussain's open ruling (addendum 818), not this module's.
* Nothing in a decision path calls `align` from this build. g4 (recorded,
  gates nothing) is wired by F02 / CL-409; ERC sizing and the seam repair's FX
  triangulation are raised as rulings with their measured before and after.
  *(Dated note, 2026-10-28, CL-416 RULED by Hussain, "yes", ledger addendum
  967: both now call it. `testing/capital_framework.instrument_risk` aligns
  each member's RETURNS and joins each pair on its own dates;
  `series/seam_repair.repair` step 3 puts the cross and both legs on trading
  days, reading the cross's clock with its seams' own returns left out
  (`exclude`). An unchecked quarter is held in both.)*

DETERMINISM: no clock is read; nothing is random; readings are memoised on the
files' (path, size, mtime) and recomputed when any of them moves.
"""
from __future__ import annotations

import datetime as _dt
import math
import os
import pathlib
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

LAGS: Tuple[int, ...] = (-1, 0, 1)
N_MIN = 40
R_MIN = 0.5
M_MIN = 15
ALPHA = 0.001
D_MIN = 0.80
#: the one-sided normal quantile at ALPHA (scipy-free; 0.001 -> 3.0902).
Z_CRIT = 3.090232306167813

ALIGNED = "ALIGNED"
OFFSET = "OFFSET"
MIXED = "MIXED"
UNRELATED = "UNRELATED"
UNMEASURED = "UNMEASURED"
VERDICTS = (ALIGNED, OFFSET, MIXED, UNRELATED, UNMEASURED)

INTRADAY = "intraday"
TRIANGULATION = "triangulation"

#: hold reasons beside the verdicts
OUTSIDE = "outside every measured period"
COLLISION = "collision"

#: THE PLANTS (scripts/mc_cl410_series_clock.py). Never set outside the gate.
#: "argmax" reads the best lag with no threshold and no test (the row's rule);
#: "nomonths" removes step 3; "notest" removes step 4; "dropheld" drops held
#: dates silently; "shiftall" moves every date by the newest period's lag.
PLANT: Optional[str] = None


# ---------------------------------------------------------------- arithmetic

def _pearson(a: Sequence[float], b: Sequence[float]) -> Optional[float]:
    # F286 / CL-1292: CL-1283's mechanism in a second copy. Unequal lengths
    # raise; a non-finite value makes the lag unmeasured (None), so
    # `read_period` reads UNMEASURED instead of a verdict built on NaN.
    if len(a) != len(b):
        raise ValueError(f"_pearson needs equal lengths, got {len(a)} and {len(b)}")
    n = len(a)
    if n < 3:
        return None
    if not all(math.isfinite(x) for x in a) or not all(math.isfinite(y) for y in b):
        return None
    ma, mb = sum(a) / n, sum(b) / n
    sa = sum((x - ma) ** 2 for x in a)
    sb = sum((y - mb) ** 2 for y in b)
    if sa <= 0 or sb <= 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(sa * sb)


def _fisher(r: float) -> float:
    r = max(min(r, 0.999999), -0.999999)
    return 0.5 * math.log((1 + r) / (1 - r))


def steiger_z(r_b: float, r_s: float, r_bs: float, n: int) -> float:
    """Steiger (1980) eq. (14): Z1* for H0 rho(y, x_b) = rho(y, x_s) when the
    two correlations share y. `r_bs` is corr(x_b, x_s); the covariance of the
    two z's is eq. (3)'s psi over (1 - rbar^2)^2, evaluated at the pooled
    rbar = (r_b + r_s) / 2 (eq. 10)."""
    rbar = 0.5 * (r_b + r_s)
    r2 = rbar * rbar
    psi = r_bs * (1 - 2 * r2) - 0.5 * r2 * (1 - 2 * r2 - r_bs * r_bs)
    s = psi / ((1 - r2) ** 2) if r2 < 1 else 1.0
    denom = 2 - 2 * s
    if denom <= 1e-12:
        return 0.0
    return math.sqrt(max(n - 3, 0)) * (_fisher(r_b) - _fisher(r_s)) / math.sqrt(denom)


def _day(key: str) -> _dt.date:
    return _dt.date.fromisoformat(key[:10])


def _shift(key: str, days: int) -> str:
    return (_day(key) + _dt.timedelta(days=days)).isoformat()


def quarter_of(key: str) -> str:
    d = _day(key)
    return f"{d.year}Q{(d.month - 1) // 3 + 1}"


def year_of(key: str) -> str:
    return key[:4]


#: the period units: the build reads QUARTERS; YEAR is the gate's sensitivity
#: arm K1, read through the same code.
UNITS = {"quarter": quarter_of, "year": year_of}


def daily_returns(rows: Sequence[Tuple[str, float]]) -> Dict[str, float]:
    """{date: close / previous close - 1}, dated by the LATER row (the
    previous row may be days earlier)."""
    rows = sorted((k[:10], float(v)) for k, v in rows if v)
    return {d1: c1 / c0 - 1.0 for (_, c0), (d1, c1) in zip(rows, rows[1:]) if c0 > 0}


UTC = _dt.timezone.utc
UTC_DAY = "00:00 UTC of D+1 (the UTC day)"


def close_rule(symbol: str) -> str:
    """Which RULED close ends the anchor's day for `symbol` (amendment 7)."""
    from adaptive_apex.data_vendors.bar_completeness import EQUITY_SUFFIX_VENUE
    if symbol.endswith(".FOREX"):
        return "fx_day 17:00 America/New_York (addendum 768)"
    for suf, venue in EQUITY_SUFFIX_VENUE.items():
        if symbol.endswith(suf):
            return f"session_calendar {venue} bar_close_utc"
    return UTC_DAY


def anchor_close_utc(symbol: str, day: _dt.date) -> _dt.datetime:
    """When the anchor's day `day` ends for `symbol`, in UTC: the series' RULED
    close, never an estimated hour. `.FOREX`: `series/fx_day.day_end_utc`
    (17:00 New York, the FX trading day ruled in addendum 768); a suffix
    `data_vendors/bar_completeness.EQUITY_SUFFIX_VENUE` maps: that venue's
    `session_calendar` `bar_close_utc` (its session close); `.CC` and every
    other suffix: 00:00 UTC of day + 1. DST moves it by construction, so a
    caller asks per day, never for one hour per period."""
    if symbol.endswith(".FOREX"):
        from adaptive_apex.series import fx_day
        return fx_day.day_end_utc(day)
    from adaptive_apex.data_vendors.bar_completeness import EQUITY_SUFFIX_VENUE
    for suf, venue in EQUITY_SUFFIX_VENUE.items():
        if symbol.endswith(suf):
            from adaptive_apex.runtime.session_calendar import build_default_session_calendar
            cal = _CAL.get("cal")
            if cal is None:
                cal = _CAL["cal"] = build_default_session_calendar()
            got = cal.for_venue(venue).bar_close_utc(day)
            if got is not None:
                return got
    return _dt.datetime.combine(day + _dt.timedelta(days=1), _dt.time(0), UTC)


_CAL: Dict[str, object] = {}

#: The `how` `price_from_utc` gives a series that is not `.FOREX`: its ruled close.
RULED_CLOSE = "RULED_CLOSE"


def price_from_utc(symbol: str, day: _dt.date, *, reading: Optional["ClockReading"] = None
                   ) -> Tuple[Optional[_dt.datetime], str]:
    """(instant, how): the time the value of `symbol`'s daily row dated `day` is
    FROM, never the time it is filed under. F14 / CL-979, R-CL979-1 (o1r),
    provisional: the vendor's FX daily clock is per symbol (35 of 152 pairs read
    the 00:00 UTC price of D, 74 the 17:00 New York close, the rest unclear:
    research/R-CL979-fx-decision-stamp.md section 3), so a constant stamp is
    wrong on one class or the other.

    `.FOREX`: the symbol's own measured clock (`reading_for`, or `reading` when
    passed) for the period covering `day`: OFFSET with lag -1 -> 00:00 UTC of
    `day`; ALIGNED with lag 0 -> `anchor_close_utc` (17:00 New York, addendum
    768). Any other verdict or lag, or no period covering `day` -> (None, the
    verdict or UNMEASURED): no measurement, so no instant (R4 clause (c)). Every
    other suffix -> (`anchor_close_utc`, RULED_CLOSE), unchanged. May raise
    where the clock cannot be read; the caller says UNMEASURED."""
    if not symbol.endswith(".FOREX"):
        return anchor_close_utc(symbol, day), RULED_CLOSE
    r = reading if reading is not None else reading_for(symbol)
    p = r.period_of(day.isoformat())
    if p is None:
        return None, UNMEASURED
    if p.verdict == OFFSET and p.lag == -1:
        return _dt.datetime.combine(day, _dt.time(0), UTC), OFFSET
    if p.verdict == ALIGNED and p.lag == 0:
        return anchor_close_utc(symbol, day), ALIGNED
    return None, (p.verdict if p.verdict not in (OFFSET, ALIGNED)
                  else f"{UNMEASURED}:{p.verdict} lag {p.lag}")


def intraday_anchor(rows: Sequence[Tuple[str, float]], symbol: Optional[str] = None
                    ) -> Dict[str, float]:
    """The intraday bars' close-to-close returns compounded per anchor day.
    A bar keyed by its OPEN (EODHD intraday keys are UTC; the sidecar's
    `timestamp_convention` is "open") closes one hour later and belongs to
    the day D with close(D-1) < its close <= close(D), close being
    `anchor_close_utc(symbol, .)`. With no symbol the day is the UTC day of
    the key. A day's first bar carries the move from the previous bar, so
    the compounded days chain exactly."""
    rows = sorted((k, float(v)) for k, v in rows if v)
    out: Dict[str, float] = {}
    memo: Dict[_dt.date, _dt.datetime] = {}

    def close(d: _dt.date) -> _dt.datetime:
        if d not in memo:
            memo[d] = anchor_close_utc(symbol, d)
        return memo[d]

    for (_, c0), (k1, c1) in zip(rows, rows[1:]):
        if c0 <= 0:
            continue
        if symbol is None:
            d = k1[:10]
        else:
            t = _dt.datetime.fromisoformat(k1[:16]).replace(tzinfo=UTC) + _dt.timedelta(hours=1)
            day = t.date() - _dt.timedelta(days=1)
            while close(day) < t:
                day += _dt.timedelta(days=1)
            d = day.isoformat()
        out[d] = (1.0 + out.get(d, 0.0)) * (c1 / c0) - 1.0
    return out


def triangulation_anchor(leg_x: Mapping[str, float],
                         leg_y: Mapping[str, float]) -> Dict[str, float]:
    """Daily returns of X/Y from the price of one X and of one Y in USD, on
    the dates both legs carry."""
    keys = sorted(set(leg_x) & set(leg_y))
    px = {k: leg_x[k] / leg_y[k] for k in keys if leg_x[k] > 0 and leg_y[k] > 0}
    return daily_returns(sorted(px.items()))


# ------------------------------------------------------------------ reading

@dataclass
class PeriodClock:
    period: str
    start: str
    end: str
    verdict: str
    lag: Optional[int]
    r_by_lag: Dict[int, Tuple[Optional[float], int]]
    n: int
    z: Optional[float]
    anchor: Optional[str]
    reason: str = ""

    def record(self) -> dict:
        return {"period": self.period, "start": self.start, "end": self.end,
                "verdict": self.verdict, "lag": self.lag,
                "r_by_lag": {str(k): [None if r is None else round(r, 4), n]
                             for k, (r, n) in self.r_by_lag.items()},
                "n": self.n, "z": None if self.z is None else round(self.z, 3),
                "anchor": self.anchor, "reason": self.reason}


def _lag_pairs(y: Mapping[str, float], a: Mapping[str, float], keys: Iterable[str],
               lag: int) -> Tuple[List[str], List[float], List[float]]:
    ks, ys, xs = [], [], []
    for k in keys:
        t = _shift(k, lag)
        if t in a:
            ks.append(k)
            ys.append(y[k])
            xs.append(a[t])
    return ks, ys, xs


def read_period(period: str, keys: Sequence[str], y: Mapping[str, float],
                anchor: Mapping[str, float], anchor_name: str) -> PeriodClock:
    """The pre-registered verdict for one period's daily dates `keys`."""
    keys = sorted(keys)
    start, end = (keys[0], keys[-1]) if keys else ("", "")
    r_by: Dict[int, Tuple[Optional[float], int]] = {}
    pairs = {}
    for lag in LAGS:
        ks, ys, xs = _lag_pairs(y, anchor, keys, lag)
        pairs[lag] = (ks, ys, xs)
        r_by[lag] = (_pearson(ys, xs), len(ks))
    known = {l: r for l, (r, _) in r_by.items() if r is not None}
    if not known:
        return PeriodClock(period, start, end, UNMEASURED, None, r_by, 0, None,
                           anchor_name, "no lag forms a pair")
    best = max(known, key=known.get)
    n = r_by[best][1]
    if PLANT == "argmax":
        v = ALIGNED if best == 0 else OFFSET
        return PeriodClock(period, start, end, v, best, r_by, n, None, anchor_name,
                           "PLANT argmax")
    if n < N_MIN:
        return PeriodClock(period, start, end, UNMEASURED, None, r_by, n, None,
                           anchor_name, f"{n} pairs < {N_MIN}")
    if known[best] < R_MIN:
        return PeriodClock(period, start, end, UNRELATED, None, r_by, n, None,
                           anchor_name, f"max r {known[best]:.3f} < {R_MIN}")
    if anchor_name == TRIANGULATION and PLANT != "argmax":
        # amendment 8: a relative clock built from legs whose own clocks are
        # unmeasured decides nothing; its reading is kept as a hint
        hint = f"triangulation would read lag {best:+d} at r {known[best]:.3f}"
        return PeriodClock(period, start, end, UNMEASURED, None, r_by, n, None,
                           anchor_name, f"{hint}; a triangulation anchor decides no "
                           "verdict (its legs' clocks are unmeasured here)")
    if PLANT != "nomonths":
        months: Dict[str, List[str]] = {}
        for k in keys:
            months.setdefault(k[:7], []).append(k)
        windows = [(m, months[m]) for m in sorted(months)]
        # amendment 8: the quarter's HEAD and TAIL are windows too, because a
        # single break always leaves its minority at an edge. A window is the
        # dates from that edge until the best lag has M_MIN pairs (amendment 10:
        # M_MIN dates alone form fewer pairs at lag -1 in a winter quarter).
        for name, seq in (("head", keys), ("tail", keys[::-1])):
            win, got = [], 0
            for k in seq:
                win.append(k)
                got += _shift(k, best) in anchor
                if got >= M_MIN:
                    break
            if got >= M_MIN and len(win) < len(keys):
                windows.append((name, sorted(win)))
        for m, mk in windows:
            rm = {}
            for lag in LAGS:
                _, ys, xs = _lag_pairs(y, anchor, mk, lag)
                if len(ys) >= M_MIN:
                    r = _pearson(ys, xs)
                    if r is not None:
                        rm[lag] = r
            # a window is read when the best lag and at least one other carry
            # M_MIN pairs (amendment 10)
            if best in rm and len(rm) >= 2 and max(rm, key=rm.get) != best:
                return PeriodClock(period, start, end, MIXED, None, r_by, n, None,
                                   anchor_name, f"window {m} reads lag "
                                   f"{max(rm, key=rm.get):+d}, the quarter {best:+d}")
    others = [l for l in known if l != best]
    runner = max(others, key=known.get) if others else None
    z = None
    if runner is not None:
        # the two correlations on the SAME daily dates (both lags present)
        common = [k for k in pairs[best][0] if _shift(k, runner) in anchor]
        yb = [y[k] for k in common]
        xb = [anchor[_shift(k, best)] for k in common]
        xs_ = [anchor[_shift(k, runner)] for k in common]
        rb, rs, rbs = _pearson(yb, xb), _pearson(yb, xs_), _pearson(xb, xs_)
        if None not in (rb, rs, rbs):
            z = steiger_z(rb, rs, rbs, len(common))
        if PLANT != "notest" and (z is None or z < Z_CRIT):
            return PeriodClock(period, start, end, MIXED, None, r_by, n, z,
                               anchor_name, f"lag {best:+d} does not beat {runner:+d} "
                               f"(Steiger Z1* {z if z is None else round(z, 2)} < {Z_CRIT:.2f})")
    # step 4b: where a verdict ACTS (an OFFSET moves dates; any verdict on the
    # derived triangulation anchor), the best lag must carry D_MIN of the bar's
    # variance. r = overlap / total for returns summed over hours, so r_b itself
    # is that share (amendment 5; amendments 3 and 4 mis-derived it).
    acts = best != 0 or anchor_name == TRIANGULATION
    if acts and PLANT != "notest" and known[best] < D_MIN:
        return PeriodClock(period, start, end, MIXED, None, r_by, n, z, anchor_name,
                           f"lag {best:+d} carries r {known[best]:.2f} < {D_MIN} of the "
                           "bar's variance (a partial-day or derived clock)")
    return PeriodClock(period, start, end, ALIGNED if best == 0 else OFFSET,
                       best, r_by, n, z, anchor_name, "")


@dataclass
class ClockReading:
    symbol: str
    periods: List[PeriodClock]
    weekdays_only: bool = True
    source: Dict[str, object] = field(default_factory=dict)
    unit: str = "quarter"

    def period_of(self, key: str) -> Optional[PeriodClock]:
        q = UNITS[self.unit](key)
        for p in self.periods:
            if p.period == q:
                return p
        return None

    def lag_on(self, key: str) -> Optional[int]:
        """The lag to apply to a bar stamped `key`, or None when that date is
        held (MIXED, UNRELATED, UNMEASURED, or outside every period)."""
        p = self.period_of(key)
        if p is None or p.verdict not in (ALIGNED, OFFSET):
            return None
        return p.lag

    def tally(self) -> Dict[str, int]:
        out = {v: 0 for v in VERDICTS}
        for p in self.periods:
            out[p.verdict] += 1
        return out

    def record(self) -> dict:
        return {"symbol": self.symbol, "unit": self.unit,
                "weekdays_only": self.weekdays_only,
                "source": self.source, "tally": self.tally(),
                "periods": [p.record() for p in self.periods]}


def read_clock(symbol: str, daily_rows: Sequence[Tuple[str, float]],
               anchors: Sequence[Tuple[str, Mapping[str, float]]], *,
               weekdays_only: bool = True, unit: str = "quarter",
               exclude: Iterable[str] = ()) -> ClockReading:
    """One verdict per calendar quarter of the daily file. `anchors` is in
    order of preference; a quarter is read on the first anchor that gives it
    at least `N_MIN` pairs at some lag, else on the first anchor at all.
    `exclude`: return dates left out of the READING only (CL-416: a seam's own
    return, which no clock explains; the caller still aligns every date)."""
    y = daily_returns(daily_rows)
    if exclude:
        drop = {k[:10] for k in exclude}
        y = {k: v for k, v in y.items() if k not in drop}
    by_q: Dict[str, List[str]] = {}
    for k in sorted(y):
        by_q.setdefault(UNITS[unit](k), []).append(k)
    periods = []
    for q in sorted(by_q):
        chosen = None
        for name, a in anchors:
            pc = read_period(q, by_q[q], y, a, name)
            if chosen is None:
                chosen = pc
            if max(n for _, n in pc.r_by_lag.values()) >= N_MIN:
                chosen = pc
                break
        if chosen is None:
            ks = by_q[q]
            chosen = PeriodClock(q, ks[0], ks[-1], UNMEASURED, None, {}, 0, None,
                                 None, "no anchor")
        periods.append(chosen)
    return ClockReading(symbol, periods, weekdays_only, unit=unit)


# --------------------------------------------------------------------- join

@dataclass
class Aligned:
    pairs: List[Tuple[str, float]]
    held: List[Tuple[str, str]]
    moved: int
    dropped_weekend: int
    moved_keys: List[str] = field(default_factory=list)

    def record(self) -> dict:
        reasons: Dict[str, int] = {}
        for _, why in self.held:
            reasons[why] = reasons.get(why, 0) + 1
        return {"kept": len(self.pairs), "moved": self.moved,
                "dropped_weekend": self.dropped_weekend, "held": len(self.held),
                "held_by_reason": reasons}


def align(pairs: Sequence[Tuple[str, float]], reading: ClockReading,
          kind: str = "return") -> Aligned:
    """Relabel `pairs` ((YYYY-MM-DD..., value)) to the trading day each bar
    summarises. Only confirmed OFFSET periods move; held dates are returned
    with their reason. kind 'close': a bar moved onto a weekend of a weekday
    calendar is dropped; kind 'return': its return is compounded into the
    next kept weekday.

    A CORRELATION OR RISK CONSUMER ALIGNS RETURNS, NEVER CLOSES. A held close
    breaks the close chain: returns computed from the closes that remain span
    the held dates (a held quarter becomes one return), and on the live ibkr
    book that turned AMD-CHFSGD from -0.07 into +0.53 (measured 2026-10-27,
    the gate's first live leg). Compute each bar's return on the vendor's own
    rows first, then `align(returns, reading, kind="return")`."""
    if kind not in ("return", "close"):
        raise ValueError(f"kind {kind!r}: 'return' or 'close'")
    newest = None
    if PLANT == "shiftall":
        live = [p for p in reading.periods if p.verdict in (ALIGNED, OFFSET)]
        newest = live[-1].lag if live else 0
    targets: Dict[str, List[Tuple[str, float]]] = {}
    held: List[Tuple[str, str]] = []
    moved = 0
    moved_keys: List[str] = []
    for key, v in sorted(pairs):
        k = key[:10]
        if newest is not None:
            lag: Optional[int] = newest
        else:
            p = reading.period_of(k)
            if p is None:
                held.append((k, OUTSIDE))
                continue
            if p.verdict not in (ALIGNED, OFFSET):
                held.append((k, p.verdict))
                continue
            lag = p.lag
        t = _shift(k, lag or 0)
        if lag:
            moved += 1
            moved_keys.append(k)
        targets.setdefault(t, []).append((k, float(v)))
    out: List[Tuple[str, float]] = []
    dropped = 0
    carry: Optional[float] = None
    for t in sorted(targets):
        rows = targets[t]
        if len(rows) > 1:
            held.extend((k, COLLISION) for k, _ in rows)
            carry = None
            continue
        v = rows[0][1]
        if reading.weekdays_only and _day(t).weekday() >= 5:
            dropped += 1
            if kind == "return":
                carry = (1.0 + (carry or 0.0)) * (1.0 + v) - 1.0
            continue
        if kind == "return" and carry is not None:
            v = (1.0 + carry) * (1.0 + v) - 1.0
            carry = None
        out.append((t, v))
    if PLANT == "dropheld":
        held = []
    return Aligned(out, sorted(held), moved, dropped, moved_keys)


# ------------------------------------------------------------- the cache

_MEMO: Dict[tuple, ClockReading] = {}


def _cache_dir(cache_dir) -> pathlib.Path:
    if cache_dir is not None:
        return pathlib.Path(cache_dir)
    from adaptive_apex.governance.live_root import live_root
    return pathlib.Path(live_root()) / "data" / "cache"


def _read_rows(path: pathlib.Path, column: Optional[str] = None) -> List[Tuple[str, float]]:
    from adaptive_apex.runtime.durable_replace import read_shared_text
    out = []
    lines = read_shared_text(str(path)).splitlines()
    if not lines:
        return out
    head = lines[0].split(",")
    col = (head.index(column) if column in head else
           head.index("value") if "value" in head else
           head.index("adjusted_close") if "adjusted_close" in head else
           head.index("close") if "close" in head else 1)
    for line in lines[1:]:
        parts = line.split(",")
        try:
            v = float(parts[col])
        except (IndexError, ValueError):
            continue
        if v > 0 and math.isfinite(v):
            out.append((parts[0], v))
    return out


def _stat(path: pathlib.Path):
    try:
        st = os.stat(path)
        return (str(path), st.st_size, st.st_mtime_ns)
    except OSError:
        return (str(path), None, None)


def _usd_leg(ccy: str, cache: pathlib.Path) -> Tuple[Optional[Dict[str, float]], List[pathlib.Path]]:
    """The price of one `ccy` in USD from the daily cache, by date."""
    a = cache / f"{ccy}USD_FOREX_daily.csv"
    b = cache / f"USD{ccy}_FOREX_daily.csv"
    if a.exists():
        return {k[:10]: v for k, v in _read_rows(a)}, [a]
    if b.exists():
        return {k[:10]: 1.0 / v for k, v in _read_rows(b)}, [b]
    return None, []


def reading_for(symbol: str, *, cache_dir=None, daily_path=None,
                exclude: Iterable[str] = ()) -> ClockReading:
    """The clock of `symbol`'s daily file (vendor symbol, e.g. 'CHFZAR.FOREX';
    its cache stem is derived the way `market_data` writes it). The daily file
    read is the one `series/adjusted_source.resolve` chooses — the file the
    money-path readers stand on — unless `daily_path` names another. Anchors:
    the series' own 1h file; and, for an FX cross without USD, the
    triangulation of its two USD legs. Read-only; memoised on the files'
    (path, size, mtime). `exclude`: return dates left out of the reading
    (`read_clock`; CL-416's seam repair passes the seams it tests)."""
    cache = _cache_dir(cache_dir)
    stem = symbol.replace(".", "_")
    if daily_path is None:
        from adaptive_apex.series import adjusted_source
        src = adjusted_source.resolve(stem, cache)
        chosen = src.chosen
        daily_path = pathlib.Path(chosen.path) if chosen is not None else cache / f"{stem}_daily.csv"
        column = chosen.column if chosen is not None else None
    else:
        column = None
    daily_path = pathlib.Path(daily_path)
    h1 = cache / f"{stem}_1h.csv"
    pair = symbol.split(".")[0]
    is_cross = symbol.endswith(".FOREX") and len(pair) == 6 and "USD" not in pair
    legs: List[pathlib.Path] = []
    if is_cross:
        for c in (pair[:3], pair[3:]):
            for p in (cache / f"{c}USD_FOREX_daily.csv", cache / f"USD{c}_FOREX_daily.csv"):
                legs.append(p)
    exclude = tuple(sorted({k[:10] for k in exclude}))
    key = (symbol, PLANT, exclude) + tuple(_stat(p) for p in [daily_path, h1] + legs)
    if key in _MEMO:
        return _MEMO[key]
    daily = _read_rows(daily_path, column) if daily_path.exists() else []
    anchors: List[Tuple[str, Mapping[str, float]]] = []
    if h1.exists():
        anchors.append((INTRADAY, intraday_anchor(_read_rows(h1), symbol)))
    used_legs: List[str] = []
    if is_cross:
        lx, px = _usd_leg(pair[:3], cache)
        ly, py = _usd_leg(pair[3:], cache)
        if lx and ly:
            anchors.append((TRIANGULATION, triangulation_anchor(lx, ly)))
            used_legs = [p.name for p in px + py]
    weekdays = not symbol.endswith(".CC")
    rd = read_clock(symbol, daily, anchors, weekdays_only=weekdays, exclude=exclude)
    rd.source = {"daily": daily_path.name, "intraday": h1.name if h1.exists() else None,
                 "close_rule": close_rule(symbol),
                 "legs": used_legs, "daily_bars": len(daily)}
    _MEMO[key] = rd
    return rd
