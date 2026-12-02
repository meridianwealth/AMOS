"""The estate's OWN FX daily candle — built from the vendor's 1-minute bars at
the one ruled cutoff, never read from the vendor's daily.

F14, the FX aligned daily-candle build (CL-327; approved by Hussain, ledger
addendum 797, *"this has to be kept modular"*). This module is the BUILDER and
the STORE and nothing else: the cutoff is `series/fx_day.py`'s, the fetch is
`data_vendors/market_data.py` `eodhd_minutes` (the single history channel,
CP-VENDOR-1), the windows asked for are `data_vendors/fx_minute_budget.py`'s,
and the comparison with the vendor's own candle is `series/fx_vendor_compare.py`.

THE GAP (R3)
============
What is missing: an FX daily candle whose window is KNOWN. The vendor's ends
at 16:00 New York for most pairs, 17:00 for some and 00:00 UTC for others
(research/R-F14-vendor-fetch-and-time.md §3), and nothing in its row says
which. What the estate does today in its absence: every FX daily reader takes
the vendor's close as if all pairs shared one clock.

What this does that no check requires: it AGGREGATES AS IT FETCHES (a 120-day
1-minute window is ~126,000 bars and only the day's candle is kept), it says
of every day how much of the day it saw, and it never publishes a day it did
not see as a day.

THE CANDLE (R1 — chosen a priori, reasons stated)
=================================================
For trading day D = (17:00 NY on D-1, 17:00 NY on D]: O is the first minute's
open, H the highest high, L the lowest low, C the last minute's close; a
minute belongs to the day its START falls in (the vendor's `timestamp` is the
minute's start, probed 2026-10-19: a 10-minute window starting on the hour
returned offsets 0..540 s). Beside it: the minutes seen, the minutes the day
holds (read from the bounds; 1,440 for every canonical day, `fx_day.expected_minutes`), the coverage, the largest run
of missing minutes and the first and last minute seen.

A day is a HOLE — published, labelled, and never returned as complete — when
any of these holds (pre-registered in research/R-F14-fx-aligned-candle.md §1
before the first real build):

* coverage under `MIN_COVERAGE` (0.50) — chosen a priori: the sparsest real
  day the handover measured (MXNZAR 2010, 833 of 1,440 minutes, 0.58) is a
  thin market and still a day; under half the day is not;
* a run of `MAX_GAP_MIN` (180) or more missing minutes inside the day — three
  hours is longer than any session hand-over in the 24-hour market, so a gap
  that long is the feed's, not the market's;
* the first minute more than `EDGE_GAP_MIN` (60) after the open, or the last
  more than 60 before the close — a close an hour stale is a close at another
  clock, which is the defect this build exists to remove;
* two DIFFERENT bars stamped the same minute — a second feed spliced in
  (the 1h/15m cache is a different feed from the 1m one and is one-price;
  never splice them — research/R-F70-data-gap-acts.md).

A day that had not closed when the minutes were observed is not a candle at
all, complete or hole (`fx_day.is_complete`).

THE STORE
=========
One file per pair under the cache's `fx_candles/` folder, published through
`market_data._publish` (the pair lock, the content digest, the vintage row),
with a provenance sidecar naming the source (1m), the convention, the hole
rules and the counts. **It is read by no loop, no gate and no decision path**
until a ruling says so (Hussain's terms, addendum 797). Before the 1-minute
history begins, `labelled_closes` returns the vendor's daily rows LABELLED as
the vendor's; it never fills a hole from them.

PLANTS (scripts/mc_f14_fx_candle.py): `HOLE_RULE_PLANT` publishes a gapped
day as complete; `SPLICE_PLANT` absorbs a conflicting second feed.
"""

from __future__ import annotations

import bisect
import csv
import datetime as _dt
import io
import json
import pathlib
from dataclasses import asdict, dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.series import fx_day as FD

MIN_COVERAGE = 0.50
MAX_GAP_MIN = 180
EDGE_GAP_MIN = 60
SOURCE_INTERVAL = "1m"
STORE_DIR = "fx_candles"

COMPLETE = "COMPLETE"
HOLE = "HOLE"

R_COVERAGE = "coverage"
R_GAP = "gap"
R_HEAD = "late_open"
R_TAIL = "stale_close"
R_SPLICE = "conflicting_minute"
R_EMPTY = "no_minutes"

#: Plants (the gate only). True publishes a day under the gap and edge rules
#: as COMPLETE (coverage alone still applies); True absorbs a conflicting
#: duplicate minute by keeping the last one seen.
HOLE_RULE_PLANT = False
SPLICE_PLANT = False

FIELDS = ("date", "open", "high", "low", "close", "minutes", "expected",
          "coverage", "max_gap_min", "first", "last", "state", "reasons",
          "close_NY1600", "close_UTC0000")


class FeedRefused(ValueError):
    """Rows that are not the 1-minute feed were handed to the builder."""


@dataclass
class Candle:
    date: str
    open: Optional[float]
    high: Optional[float]
    low: Optional[float]
    close: Optional[float]
    minutes: int
    expected: int
    coverage: float
    max_gap_min: int
    first: Optional[str]
    last: Optional[str]
    state: str
    reasons: Tuple[str, ...] = field(default_factory=tuple)
    clocks: Dict[str, float] = field(default_factory=dict)

    @property
    def complete(self) -> bool:
        return self.state == COMPLETE

    def row(self) -> dict:
        d = asdict(self)
        d["reasons"] = ";".join(self.reasons)
        clocks = d.pop("clocks") or {}
        for c in COMPARISON_CLOCKS:
            d[f"close_{c.label}"] = clocks.get(c.label, "")
        return d


def _iso(t: _dt.datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%MZ")


def _minute_rows(rows: Iterable[dict]) -> Tuple[dict, List[str], int]:
    """{start_epoch: (o, h, l, c)} with conflicts listed by day-free stamp,
    and the count of rows dropped as unusable (a missing or non-positive
    price, or a stamp off the minute grid)."""
    out: dict = {}
    conflicts: List[int] = []
    dropped = 0
    for r in rows:
        try:
            ts = int(r["timestamp"])
            o, h, l, c = (float(r[k]) for k in ("open", "high", "low", "close"))
        except (KeyError, TypeError, ValueError):
            dropped += 1
            continue
        if ts % 60 or min(o, h, l, c) <= 0 or h < l:
            dropped += 1
            continue
        bar = (o, h, l, c)
        prev = out.get(ts)
        if prev is not None and prev != bar:
            if SPLICE_PLANT:
                out[ts] = bar
                continue
            conflicts.append(ts)
            continue
        out[ts] = bar
    return out, conflicts, dropped


def build_candles(rows: Iterable[dict], *, observed_at,
                  window: Optional[Tuple[int, int]] = None,
                  cutoff: FD.Cutoff = FD.CANONICAL,
                  interval: str = SOURCE_INTERVAL) -> List[Candle]:
    """One candle per trading day the minutes reach, oldest first.

    `rows` are the vendor's own (`market_data.eodhd_minutes`); `interval` is
    what the caller fetched, and anything but 1m is refused — a 1h or 15m
    row is a different feed. `window` = (start, end) epoch seconds of the
    request: a day not wholly inside it is not emitted, so a candle is never
    built from half its minutes because a request ended mid-day. A day not
    closed at `observed_at` is not emitted either."""
    if interval != SOURCE_INTERVAL and not SPLICE_PLANT:
        raise FeedRefused(f"an FX candle is built from {SOURCE_INTERVAL} bars "
                          f"only; {interval} is a different feed")
    bars, conflicts, _dropped = _minute_rows(rows)
    by_day: dict = {}
    for ts in sorted(bars):
        d = FD.trading_day_of(ts, cutoff)
        if d is not None:
            by_day.setdefault(d, []).append(ts)
    conflict_days = {FD.trading_day_of(ts, cutoff) for ts in conflicts}
    days = set(by_day) | {d for d in conflict_days if d is not None}
    if window is not None:
        w0, w1 = int(window[0]), int(window[1])
        first = FD.trading_day_of(w0, cutoff) or _dt.datetime.fromtimestamp(w0, FD.UTC).date()
        last = FD.trading_day_of(max(w0, w1 - 60), cutoff) or _dt.datetime.fromtimestamp(w1, FD.UTC).date()
        days |= set(FD.trading_days(first, last))
        days = {d for d in days
                if FD.day_start_utc(d, cutoff).timestamp() >= w0
                and FD.day_end_utc(d, cutoff).timestamp() <= w1}
    clock_closes = (window_clock_closes(
        [{"timestamp": ts, "close": bars[ts][3]} for ts in bars], window)
        if window is not None and cutoff is FD.CANONICAL else {})
    out = []
    for d in sorted(days):
        if not FD.is_complete(d, observed_at, cutoff):
            continue
        c = _candle(d, by_day.get(d, []), bars, d in conflict_days, cutoff)
        c.clocks = dict(clock_closes.get(d.isoformat(), {}))
        out.append(c)
    return out


def attach_clock_closes(candles: Sequence[Candle],
                        clock_closes: Dict[str, Dict[str, float]]) -> None:
    """Fill comparison closes a later window saw (the 00:00 UTC close of
    a window's last day) into candles already built, never overwriting one."""
    for c in candles:
        for label, v in clock_closes.get(c.date, {}).items():
            c.clocks.setdefault(label, v)


def _candle(d: _dt.date, stamps: Sequence[int], bars: dict, conflicted: bool,
            cutoff: FD.Cutoff) -> Candle:
    start, end = FD.bounds_utc(d, cutoff)
    s0, s1 = int(start.timestamp()), int(end.timestamp())
    expected = (s1 - s0) // 60
    reasons = []
    if not stamps:
        return Candle(d.isoformat(), None, None, None, None, 0, expected, 0.0,
                      expected, None, None, HOLE, (R_EMPTY,))
    o = bars[stamps[0]][0]
    c = bars[stamps[-1]][3]
    h = max(bars[t][1] for t in stamps)
    l = min(bars[t][2] for t in stamps)
    gaps = [(b - a) // 60 - 1 for a, b in zip(stamps, stamps[1:])]
    max_gap = max(gaps) if gaps else 0
    head = (stamps[0] - s0) // 60
    tail = (s1 - (stamps[-1] + 60)) // 60
    coverage = len(stamps) / expected
    if coverage < MIN_COVERAGE:
        reasons.append(R_COVERAGE)
    if not HOLE_RULE_PLANT:
        if max_gap >= MAX_GAP_MIN:
            reasons.append(R_GAP)
        if head > EDGE_GAP_MIN:
            reasons.append(R_HEAD)
        if tail > EDGE_GAP_MIN:
            reasons.append(R_TAIL)
    if conflicted:
        reasons.append(R_SPLICE)
    first = _dt.datetime.fromtimestamp(stamps[0], FD.UTC)
    last = _dt.datetime.fromtimestamp(stamps[-1], FD.UTC)
    return Candle(d.isoformat(), o, h, l, c, len(stamps), expected,
                  round(coverage, 4), int(max(max_gap, head, tail)),
                  _iso(first), _iso(last), HOLE if reasons else COMPLETE,
                  tuple(reasons))


#: The vendor's other candidate clocks, kept beside each candle so the
#: comparison and the drift alert read the store alone. Comparison closes,
#: never the candle: the candle is the canonical clock's.
COMPARISON_CLOCKS = (FD.NY1600, FD.UTC0000)
STALE_MIN = EDGE_GAP_MIN


def closes_by_clock(rows: Sequence[dict], days: Iterable[_dt.date],
                    clocks: Sequence[FD.Cutoff] = FD.CANDIDATES,
                    stale_min: int = STALE_MIN) -> Dict[str, Dict[str, float]]:
    """{clock label: {iso day: close}} - the same minutes read at each clock.
    The newest minute strictly before the clock's close, no more than
    `stale_min` before it; a day without one has no close at that clock."""
    stamps = sorted((int(r["timestamp"]), float(r["close"])) for r in rows
                    if r.get("timestamp") is not None and r.get("close"))
    keys = [s for s, _ in stamps]
    out: Dict[str, Dict[str, float]] = {c.label: {} for c in clocks}
    for d in days:
        for c in clocks:
            end = int(c.end_utc(d).timestamp())
            i = bisect.bisect_right(keys, end - 60) - 1
            if i < 0:
                continue
            ts, close = stamps[i]
            if end - (ts + 60) <= stale_min * 60:
                out[c.label][d.isoformat()] = close
    return out


def window_clock_closes(rows: Sequence[dict], window: Tuple[int, int],
                        clocks: Sequence[FD.Cutoff] = COMPARISON_CLOCKS
                        ) -> Dict[str, Dict[str, float]]:
    """{iso day: {label: close}} for every trading day whose clock close the
    window fully SEES (the close, and the `STALE_MIN` before it, inside the
    window). The 00:00 UTC close of a window's last day falls in the NEXT
    window, which is why this is computed per window and merged."""
    w0, w1 = int(window[0]), int(window[1])
    d0 = _dt.datetime.fromtimestamp(w0, FD.UTC).date() - _dt.timedelta(days=2)
    d1 = _dt.datetime.fromtimestamp(w1, FD.UTC).date() + _dt.timedelta(days=1)
    days = [d for d in FD.trading_days(d0, d1)]
    out: Dict[str, Dict[str, float]] = {}
    for c in clocks:
        seen = [d for d in days
                if w0 + STALE_MIN * 60 <= c.end_utc(d).timestamp() <= w1]
        for day, close in closes_by_clock(rows, seen, (c,))[c.label].items():
            out.setdefault(day, {})[c.label] = close
    return out


# ------------------------------------------------------------------ the store
def _cache(cache=None) -> pathlib.Path:
    if cache is not None:
        return pathlib.Path(cache)
    from adaptive_apex.data_vendors import market_data as md
    return md.CACHE


def path_for(symbol: str, cache=None) -> pathlib.Path:
    safe = symbol.replace("/", "-").replace(".", "_")
    return _cache(cache) / STORE_DIR / f"{safe}_daily.csv"


def merge(old: Sequence[Candle], new: Sequence[Candle]) -> List[Candle]:
    """The store's candles after a fetch: a newly built day replaces the old
    one (a trailing hole the vendor has since filled), every other day stays."""
    by = {c.date: c for c in old}
    for c in new:
        prev = by.get(c.date)
        if prev is not None:
            for label, v in prev.clocks.items():
                c.clocks.setdefault(label, v)
        by[c.date] = c
    return [by[k] for k in sorted(by)]


def _text(candles: Sequence[Candle]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    for c in candles:
        w.writerow(c.row())
    return buf.getvalue().rstrip("\n")


def publish(symbol: str, candles: Sequence[Candle], *, observed_at: str,
            fetched_on: str, cache=None, extra: Optional[dict] = None) -> pathlib.Path:
    """Write the pair's whole candle file and its sidecar as one unit."""
    from adaptive_apex.data_vendors import market_data as md
    path = path_for(symbol, cache)
    path.parent.mkdir(parents=True, exist_ok=True)
    complete = [c for c in candles if c.complete]
    holes = [c for c in candles if not c.complete]
    by_reason: dict = {}
    for c in holes:
        for r in c.reasons:
            by_reason[r] = by_reason.get(r, 0) + 1
    side = {
        "symbol": symbol, "vendor": "eodhd-intraday-1m",
        "source_interval": SOURCE_INTERVAL, "interval": "1d",
        "convention": FD.CONVENTION,
        "cutoff": "17:00 America/New_York (zoneinfo), ruled addendum 768",
        "role": "OWN STORE (F14, CL-327) - read by no loop, gate or decision "
                "path until a ruling says so (addendum 797)",
        "fetched_on": fetched_on, "observed_at": observed_at,
        "days": len(candles), "complete": len(complete), "holes": len(holes),
        "holes_by_reason": by_reason,
        "first": candles[0].date if candles else None,
        "last": candles[-1].date if candles else None,
        "first_complete": complete[0].date if complete else None,
        "last_complete": complete[-1].date if complete else None,
        "hole_rules": {"min_coverage": MIN_COVERAGE, "max_gap_min": MAX_GAP_MIN,
                       "edge_gap_min": EDGE_GAP_MIN,
                       "basis": "research/R-F14-fx-aligned-candle.md §1"},
        "note": "weekend minutes (Friday 17:00 to Sunday 17:00 New York) "
                "belong to no trading day and make no candle",
    }
    if extra:
        side.update(extra)
    md._publish(path, _text(candles), side, indent=1)
    return path


def read_sidecar(symbol: str, cache=None) -> Optional[dict]:
    p = path_for(symbol, cache).with_suffix(".provenance.json")
    if not p.exists():
        return None
    # CL-351: through the shared reader, which shares delete with the publisher
    # (a plain open is the census finding this replaced).
    from adaptive_apex.runtime import durable_replace as _dr
    return json.loads(_dr.read_shared_text(p, encoding="utf-8"))


def _num(v) -> Optional[float]:
    return float(v) if v not in (None, "") else None


class CandleList(list):
    """The candles `read` returns: a list, so no caller changes, that also
    carries the STORE's age. F14 / CL-967: nothing schedules
    `scripts/build_fx_candles.py`, and a reader of this store was told nothing
    of its age (the 8 stored pairs ended 2026-10-16 on 2026-11-20). `newest` is
    the newest COMPLETE candle day in the store (None for an empty store) and
    `source` the file read; a reader compares `newest` with its OWN decision
    day, so no clock is read here. Refresh by running the builder:
    `py -3.14 scripts/build_fx_candles.py build` (research/R-CL967-fx-candle-runner.md)."""
    newest: Optional[str] = None
    source: Optional[str] = None


def read(symbol: str, cache=None, *, include_holes: bool = False) -> List[Candle]:
    """The pair's stored candles, oldest first; HOLE days only when asked.
    Returned as a `CandleList`, which carries the store's newest complete day."""
    from adaptive_apex.data_vendors import market_data as md
    p = path_for(symbol, cache)
    if not p.exists():
        out = CandleList()
        out.source = str(p)
        return out

    def parse(rows):
        out = []
        for r in rows:
            out.append(Candle(
                r["date"], _num(r["open"]), _num(r["high"]), _num(r["low"]),
                _num(r["close"]), int(r["minutes"]), int(r["expected"]),
                float(r["coverage"]), int(r["max_gap_min"]), r["first"] or None,
                r["last"] or None, r["state"],
                tuple(x for x in (r.get("reasons") or "").split(";") if x),
                {c.label: float(r[f"close_{c.label}"]) for c in COMPARISON_CLOCKS
                 if r.get(f"close_{c.label}")}))
        return out
    candles = md._read_cached(p, parse)
    out = CandleList(candles if include_holes else [c for c in candles if c.complete])
    complete = [c.date for c in candles if c.complete]
    out.newest = max(complete) if complete else None
    out.source = str(p)
    return out


VENDOR_LABEL = "VENDOR-DAILY"


def labelled_closes(symbol: str, cache=None,
                    vendor_rows: Optional[Sequence[Tuple[str, float]]] = None
                    ) -> List[Tuple[str, float, str]]:
    """(date, close, label): the vendor's daily closes LABELLED `VENDOR-DAILY`
    strictly before the first built day, then the built COMPLETE candles
    labelled with the convention. A HOLE stays a gap — never filled from the
    vendor, whose candle is on another clock. Weekend vendor rows are kept
    out: no trading day of this convention falls on them."""
    built = read(symbol, cache)
    allc = read(symbol, cache, include_holes=True)
    if vendor_rows is None:
        vendor_rows = _vendor_daily(symbol, cache)
    start = allc[0].date if allc else None
    out = [(d, float(v), VENDOR_LABEL) for d, v in vendor_rows
           if (start is None or d < start)
           and _dt.date.fromisoformat(d[:10]).weekday() in FD.TRADING_WEEKDAYS]
    out += [(c.date, c.close, FD.CONVENTION) for c in built]
    return out


def _vendor_daily(symbol: str, cache=None) -> List[Tuple[str, float]]:
    from adaptive_apex.data_vendors import market_data as md
    safe = symbol.replace("/", "-").replace(".", "_")
    p = _cache(cache) / f"{safe}_daily.csv"
    if not p.exists():
        return []
    return md._read_cached(p, lambda rows: [(r["date"], float(r["value"]))
                                            for r in rows if r.get("value")])
