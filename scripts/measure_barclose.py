r"""STATION 1 for the L04 cluster — RE-VERIFY CL-62 and CL-83 today.

Both rows say the same thing at two grains: the cache holds a bar that had
not closed when it was written, and every consumer reads it as a close.
CL-62 measured it on daily series on 2026-09-30; CL-83 measured it on
Binance one-hour files on 2026-10-02 and says in its own Evidence cell
*"not re-measured by hand"*. Neither figure can be reproduced from a stored
artifact, so this is the measurement the fault-fold method calls station
1's expected cost.

WHAT IS MEASURED, AND FROM WHAT
===============================
Inputs are the live disposable cache `data/cache/` (addendum 132) and
nothing else — the same files `market_data.get_daily`, `get_daily_ohlcv`,
`_eodhd_intraday` and `get_bars` write and every judged cell reads.

1. **DAILY TAIL** — a sidecar whose `last` equals its `fetched_on` holds the
   fetch day's bar. That is CL-62's own test and it is reproduced verbatim,
   split by symbol suffix as CL-62 splits it.
2. **DAILY TAIL, THE STRONGER TEST** — was that bar provably still open when
   the file was written? The file's mtime is the write moment; the venue's
   own session close on that date is the bar's close. Where no calendar is
   registered for the venue the answer is UNDETERMINED and is reported as
   such, never as a pass: `session_calendar` refuses a venue it does not
   know and this measurement keeps that posture.
   **The honest limit, carried from `series/provenance.py`'s own docstring:**
   mtime is *"evidence but not durable"* — a file copied or touched loses it.
   It is used here because the cache is written in place by the loops and
   never copied, and because it is the only independent witness that exists.
3. **INTRADAY TAIL** — CL-83's test: the last stamp plus one interval
   against the file's write time. A bar whose close is after the write
   cannot have been complete when written. Interval comes from the sidecar's
   own `interval` field, never from the filename (REFUTED as a provenance
   source by `series/provenance.py`).
4. **THE WEEKLY RESAMPLE** — `market_data.to_weekly` appends the last
   partial week unconditionally. Neither CL row names it; it is the same
   mechanism at a third grain and is counted here so the cluster is not
   folded one site short.
5. **SIDECAR CONFORMANCE** — how many cache sidecars carry each field
   `series/provenance.py` `_REQUIRED` demands. This is the measurement that
   states the GAP rather than the symptom: R-TB-4 ratified `trusted_bars` as
   a required field on 2026-08-14 and R-TB-3 requires `timestamp_convention`
   with no default, so a sidecar missing them makes both ratified rules
   INAPPLICABLE to the series rather than merely unenforced.

Writes `artifacts/measure_barclose.json`. Reads only; changes nothing.
"""

from __future__ import annotations

import datetime as _dt
import json
import pathlib
import sys
from collections import Counter

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime.session_calendar import (  # noqa: E402
    build_default_session_calendar, SessionCalendarMisuse,
)
from adaptive_apex.series.provenance import _REQUIRED  # noqa: E402

CACHE = REPO / "data" / "cache"

#: Seconds per declared interval. Same table as `data_vendors/freshness.py`;
#: read from the sidecar's declaration, never parsed from the filename.
INTERVAL_SECONDS = {"15m": 900, "1h": 3600, "4h": 14400, "8h": 28800,
                    "1d": 86400, "daily": 86400}

#: Symbol suffix -> the venue whose session closes the bar. Only the venues
#: `build_default_session_calendar` actually registers are mapped; everything
#: else resolves to None and is reported UNDETERMINED. `.FOREX`, `.AU` and
#: `.KO` have no registered calendar, which is itself a stated gap and not a
#: licence to assume one.
SUFFIX_VENUE = {".CC": "kraken", ".US": "ibkr", ".LSE": "lse"}


def _suffix(symbol: str) -> str:
    return ("." + symbol.rsplit(".", 1)[1].upper()) if "." in symbol else ""


def _mtime_utc(path: pathlib.Path):
    return _dt.datetime.fromtimestamp(path.stat().st_mtime, _dt.timezone.utc)


def _sidecars():
    for p in sorted(CACHE.glob("*.provenance.json")):
        try:
            yield p, json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue


def daily_tail(cal):
    """Tests 1 and 2 — CL-62, reproduced and then strengthened."""
    total = 0
    ends_on_fetch_day = Counter()
    open_at_write = Counter()
    verdicts = Counter()
    examples = []
    for path, side in _sidecars():
        name = path.name
        if not (name.endswith("_daily.provenance.json")
                or name.endswith("_ohlcv.provenance.json")):
            continue
        last, fetched = str(side.get("last", ""))[:10], str(
            side.get("fetched_on", ""))[:10]
        if not (len(last) == 10 and len(fetched) == 10):
            continue
        total += 1
        if last != fetched:
            continue
        symbol = str(side.get("symbol", "?"))
        suf = _suffix(symbol)
        ends_on_fetch_day[suf or "(none)"] += 1
        venue = SUFFIX_VENUE.get(suf)
        if venue is None:
            verdicts["UNDETERMINED: no calendar registered for this suffix"] += 1
            continue
        try:
            bar_day = _dt.date.fromisoformat(last)
            vc = cal.for_venue(venue)
        except (ValueError, SessionCalendarMisuse):
            verdicts["UNDETERMINED: venue or date unreadable"] += 1
            continue
        written = _mtime_utc(path)
        if vc.always_open:
            # A 24/7 venue's daily candle closes at the next UTC midnight.
            close = _dt.datetime.combine(
                bar_day + _dt.timedelta(days=1), _dt.time(0, 0),
                tzinfo=_dt.timezone.utc)
        else:
            # Built in the venue's OWN zone and converted, so a
            # daylight-saving shift moves it — the same construction
            # `VenueCalendar.opens_on` uses for the open.
            from zoneinfo import ZoneInfo
            close = _dt.datetime.combine(
                bar_day, vc.close_time,
                tzinfo=ZoneInfo(vc.timezone)).astimezone(_dt.timezone.utc)
        if written < close:
            open_at_write[suf] += 1
            verdicts["OPEN AT WRITE: proven"] += 1
            if len(examples) < 8:
                examples.append({
                    "symbol": symbol, "last_bar": last,
                    "written_utc": written.isoformat(),
                    "venue_close_utc": close.isoformat(),
                    "short_by_seconds": int((close - written).total_seconds()),
                })
        else:
            verdicts["CLOSED AT WRITE"] += 1
    return {
        "series_with_a_readable_pair": total,
        "ends_on_the_fetch_day_by_suffix": dict(ends_on_fetch_day),
        "ends_on_the_fetch_day": sum(ends_on_fetch_day.values()),
        "proven_open_when_written_by_suffix": dict(open_at_write),
        "verdicts": dict(verdicts),
        "examples": examples,
    }


def intraday_tail():
    """Test 3 — CL-83, re-measured by hand as its own cell asks."""
    rows = Counter()
    by_vendor = {}
    examples = []
    for path, side in _sidecars():
        interval = str(side.get("interval") or "")
        if interval not in ("15m", "1h", "4h", "8h"):
            continue
        last = str(side.get("last", ""))
        try:
            stamp = _dt.datetime.strptime(last[:16], "%Y-%m-%d %H:%M").replace(
                tzinfo=_dt.timezone.utc)
        except ValueError:
            rows["UNREADABLE STAMP"] += 1
            continue
        vendor = str(side.get("vendor", "?"))
        seconds = INTERVAL_SECONDS[interval]
        written = _mtime_utc(path)
        bucket = by_vendor.setdefault(
            vendor, {"files": 0, "open_when_written": 0})
        bucket["files"] += 1
        rows["files"] += 1
        # The stamp is the bar's OPEN for both vendors in use: Binance klines
        # stamp `b[0]`, the open time; EODHD intraday stamps the bar start.
        # So the bar closes one interval later.
        closes = stamp + _dt.timedelta(seconds=seconds)
        if closes > written:
            bucket["open_when_written"] += 1
            rows["open_when_written"] += 1
            if len(examples) < 8:
                examples.append({
                    "symbol": str(side.get("symbol", "?")),
                    "interval": interval, "last_stamp": last,
                    "closes_utc": closes.isoformat(),
                    "written_utc": written.isoformat()})
    return {"totals": dict(rows), "by_vendor": by_vendor,
            "examples": examples}


def weekly_resample():
    """Test 4 — the third site, named by neither CL row.

    `to_weekly` emits the last ISO week whether or not it has ended. A daily
    series whose newest bar falls in the ISO week that contains the fetch day
    yields a weekly bar built from a part-week.
    """
    partial = 0
    total = 0
    for path, side in _sidecars():
        if not path.name.endswith("_daily.provenance.json"):
            continue
        last, fetched = str(side.get("last", ""))[:10], str(
            side.get("fetched_on", ""))[:10]
        try:
            lw = _dt.date.fromisoformat(last).isocalendar()[:2]
            fd = _dt.date.fromisoformat(fetched)
        except ValueError:
            continue
        total += 1
        # The week is unfinished when the fetch day is in it and is not its
        # last day (ISO weekday 7 = Sunday).
        if lw == fd.isocalendar()[:2] and fd.isocalendar()[2] < 7:
            partial += 1
    return {"daily_series": total,
            "last_week_unfinished_at_fetch": partial,
            "note": "to_weekly appends the final partial week unconditionally"}


def sidecar_conformance():
    """Test 5 — THE GAP. How many cache sidecars could R-TB-3/R-TB-4 read?"""
    present = Counter()
    total = 0
    for _path, side in _sidecars():
        total += 1
        for key in _REQUIRED:
            if key in side:
                present[key] += 1
    full = sum(1 for _p, s in _sidecars()
               if all(k in s for k in _REQUIRED))
    # F353 / CL-1477: the pairs counted short, NAMED by the loader's own census, so a residue no
    # fetch will cure is a list someone can act on (scripts/retire_legacy_pairs.py), not a count.
    from adaptive_apex.data_vendors.legacy_pairs import census
    return {"sidecars": total,
            "pairs_the_loader_refuses": [p.stem for p in census(CACHE)],
            "required_fields": list(_REQUIRED),
            "present_count_per_required_field":
                {k: present.get(k, 0) for k in _REQUIRED},
            "sidecars_meeting_the_whole_schema": full}


def main() -> int:
    cal = build_default_session_calendar()
    out = {
        "measured_on": _dt.date.today().isoformat(),
        "input": str(CACHE),
        "daily_tail_CL_62": daily_tail(cal),
        "intraday_tail_CL_83": intraday_tail(),
        "weekly_resample_unlogged_site": weekly_resample(),
        "sidecar_conformance_THE_GAP": sidecar_conformance(),
    }
    art = REPO / "artifacts" / "measure_barclose.json"
    art.parent.mkdir(parents=True, exist_ok=True)
    art.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
