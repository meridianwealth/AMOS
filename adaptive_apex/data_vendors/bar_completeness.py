r"""HAD THE NEWEST BAR CLOSED WHEN WE FETCHED IT?

The ingest-path owner of R-TB-4. One question, one module, four bases, and
never an inference presented as a measurement.

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** nothing on the ingest path establishes whether the
newest bar of a fetched series had closed when it was written. The estate
has the RULE and the READER and no WRITER:

* **R-TB-3** (ratified 2026-08-14, `series/alignment.py`) — *"A bar still
  open at `t` does not exist for that decision"*, and the convention that
  says when a bar closes is *"a property of the source"*, never guessed.
* **R-TB-4** (ratified 2026-08-14, `governance/ruling_register.py`) —
  *"Completeness is declared, not inferred. … Bars beyond it are declared
  incomplete and must not be consumed … A consumer that ignores the marker
  is the defect."*
* The readers exist: `series/provenance.py` `trusted_prefix`,
  `research/bar_io.py` `load_trusted_bars`,
  `replay/csv_replay_adapter.py`.

**What the system does today in its absence**, measured 2026-10-05 by
`scripts/measure_barclose.py` over the live cache: **234 of 1,193** daily
series end on their own fetch day, **456 of 1,894** intraday files hold a
bar whose close is later than the file's write time, and **0 of 3,087**
cache sidecars carry the fields `series/provenance.py` `_REQUIRED` demands.
The rule is therefore not merely unenforced on cached series — it is
INAPPLICABLE to them, because the fields it reads are absent.

**What this module does that no check requires:** it reports the BASIS of
every answer. A trusted count alone cannot distinguish a figure the vendor
stated from a figure a calendar inferred from one a conservative default
chose in the dark, and those three carry different weight in any later
argument about a verdict.

THE FOUR BASES, STRONGEST FIRST
=================================
``VENDOR_CLOSE_TIME``
    The vendor states the bar's close. Binance's klines endpoint documents
    index 0 as **"Open time"** and index 6 as **"Close time"**; the estate
    reads 0 and 4 and discards 6. A bar is complete iff its stated close is
    at or before the observation moment. No inference at all.
``SESSION_CALENDAR``
    A calendar is registered for the venue (`runtime/session_calendar.py`
    registers exactly `ibkr`, `kraken`, `lse`). The bar closes at that
    venue's session close on the bar's own date, built in the venue's own
    zone so a daylight-saving shift moves it.
``UTC_GRID``
    An always-open venue has no session, so its daily bar closes at the
    next UTC midnight and its intraday bar one interval after its open
    stamp. This is a convention of the grid, not of a venue's hours, and is
    recorded as such.
``UNDETERMINED``
    None of the three can speak — no vendor close time, and no calendar for
    the venue. **The final bar is then not trusted.** This is not a new
    decision: it is the reading taken and recorded when R-TB-4 was
    implemented — *"`trusted_bars` is a statement about what may be
    CONSUMED, not a metaphysical claim about the bar, and declining to
    consume a bar whose completeness cannot be established is R-TB-1's
    posture expressed as the only value this field can carry."*

WHY A BASIS AND NOT A BOOLEAN
===============================
`series/alignment.py`'s docstring still says *"Apex has no session
calendar"* and the R-TB-4 session could not settle the ISUS bar for that
reason. Both are stale: the calendar landed later. The conservative default
therefore stands where nothing better exists, and a registered calendar is
allowed to improve on it — which only makes sense if each answer says which
one it was.

TWO TIMES, NEVER ONE
======================
`origin_close` is when the bar became complete **by the source's clock**;
`observed_at` is when **we** looked. Everything in the cache today is the
second wearing the first's name. The pattern is OpenTelemetry's, whose log
data model carries `Timestamp` — *"the time at the source"* — beside
`ObservedTimestamp` — *"Time when the event was observed by the collection
system"* — and uses the observer's clock only as a fallback that announces
itself.

WHAT THIS MODULE DOES NOT DO
==============================
It does not drop a bar, re-slice a series, or change what any consumer
reads. It DECLARES. Switching a consumer to the trusted prefix moves every
verdict computed on the 234 daily and 456 intraday series above, which is a
re-judging of history and not a declaration gap's to take (R3).
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, replace
from typing import Optional, Sequence
from zoneinfo import ZoneInfo

from adaptive_apex.data_vendors.routing import (
    CRYPTO, EQUITY, FX, asset_class_of,
)
from adaptive_apex.runtime.session_calendar import (
    SessionCalendarMisuse, build_default_session_calendar,
)

#: The four bases, strongest first. Ordered, because the order IS the rule:
#: a basis is used only when every stronger one is silent.
BASES = ("VENDOR_CLOSE_TIME", "SESSION_CALENDAR", "UTC_GRID", "UNDETERMINED")

#: Seconds per declared interval. The same table `data_vendors/freshness.py`
#: carries; both read a DECLARED interval and neither parses a filename,
#: which `series/provenance.py` refutes as a provenance source.
INTERVAL_SECONDS = {"15m": 900, "1h": 3600, "4h": 14400, "8h": 28800,
                    "1d": 86400, "daily": 86400}

#: Symbol suffix -> the venue whose session closes the bar, for the venues
#: `build_default_session_calendar` actually registers. An unmapped suffix
#: resolves to None and the answer is UNDETERMINED.
#:
#: R1 — BASIS: derived from `routing.asset_class_of`, which owns the
#: symbol-to-class rule, plus the registered venue list read from the
#: calendar itself. The class is NOT restated here; only the equity
#: suffixes a registered venue serves are, because `asset_class_of` calls
#: every non-`.CC`, non-`.FOREX` symbol an equity and three registered
#: venues cannot cover `.HK`, `.AU` or `.KO`.
EQUITY_SUFFIX_VENUE = {".US": "ibkr", ".LSE": "lse", ".L": "lse",
                       # F14 / CL-72, ruled 2026-10-16 (addendum 768): each
                       # registered with its exchange's own published hours.
                       ".HK": "hkex", ".AU": "asx", ".TO": "tsx",
                       # F43 / CL-62, RULED (a) 2026-11-19 (ledger note
                       # fe8a297e): KRX at 15:30:30 Asia/Seoul.
                       ".KO": "krx"}

#: Spot FX's daily bar closes on the venue the calendar calls "fx" (F14 /
#: CL-72): a vendor convention registered at its latest measured candidate,
#: provisional R-F14-1. ~~`.KO` and~~ Every other suffix stays UNDETERMINED.
#: *(Dated note, 2026-11-19, F43 / CL-62: `.KO` is registered to `krx`,
#: RULED (a), ledger note fe8a297e; `.SW`, `.AS`, `.PA`, `.CO` and `.XETRA`
#: keep the withhold.)*
FX_VENUE = "fx"


class BarCompletenessMisuse(ValueError):
    """The question cannot be asked as posed."""


@dataclass(frozen=True)
class Completeness:
    """How many bars from the start are complete, and on what evidence.

    `trusted_bars` is None only for an UNDECLARED legacy reading — never
    zero and never the bar count, which is the posture
    `data_vendors/freshness.py` takes with `missing_bars`: *"a series whose
    freshness could not be computed has not been shown fresh."*
    """

    bars_present: int
    trusted_bars: Optional[int]
    basis: str
    observed_at: str
    origin_close: Optional[str]
    timestamp_convention: str
    bar_interval_seconds: int
    reason: str

    def __post_init__(self) -> None:
        if self.basis not in BASES and self.basis != "UNDECLARED":
            raise BarCompletenessMisuse(
                f"basis {self.basis!r} is not one of {BASES} or UNDECLARED")
        if self.trusted_bars is not None and not (
                0 <= self.trusted_bars <= self.bars_present):
            raise BarCompletenessMisuse(
                f"trusted_bars {self.trusted_bars} outside "
                f"0..{self.bars_present}")

    @property
    def bars_excluded(self) -> int:
        """How many the declaration withholds. Unknown reads as 0 excluded
        ONLY in arithmetic; `declared` is what says whether to believe it."""
        if self.trusted_bars is None:
            return 0
        return self.bars_present - self.trusted_bars

    @property
    def declared(self) -> bool:
        return self.trusted_bars is not None


def venue_for(symbol: str) -> Optional[str]:
    """The venue whose calendar closes this symbol's bar, or None.

    None is a real answer: `.KO`, `.SW` and every suffix without a
    registered calendar read None, and defaulting them to a venue that does
    would be the inference this module exists to refuse. (`.FOREX`, `.HK`,
    `.AU` and `.TO` read None until 2026-10-19, when F14 registered them on
    Hussain's ruling of 2026-10-16, ledger addendum 768.)
    """
    text = str(symbol).strip().upper()
    klass = asset_class_of(text)
    if klass == CRYPTO:
        return "kraken"
    if klass == FX:
        return FX_VENUE
    if klass == EQUITY:
        for suffix, venue in EQUITY_SUFFIX_VENUE.items():
            if text.endswith(suffix):
                return venue
    return None


def _utc(moment) -> _dt.datetime:
    if isinstance(moment, _dt.datetime):
        return (moment if moment.tzinfo else
                moment.replace(tzinfo=_dt.timezone.utc)).astimezone(
                    _dt.timezone.utc)
    text = str(moment)
    try:
        parsed = _dt.datetime.fromisoformat(text)
    except ValueError:
        raise BarCompletenessMisuse(
            f"observation moment {text!r} is not an ISO instant. A fetch "
            "whose moment is unknown cannot establish any bar's "
            "completeness, so it is refused rather than defaulted to now."
        ) from None
    return (parsed if parsed.tzinfo else
            parsed.replace(tzinfo=_dt.timezone.utc)).astimezone(
                _dt.timezone.utc)


def _stamp_to_utc(stamp) -> Optional[_dt.datetime]:
    """A cached stamp to an instant. `YYYY-MM-DD` or `YYYY-MM-DD HH:MM`.

    None rather than a guess when it reads as neither: an unparsed stamp is
    a bar whose close nobody can place, which the caller turns into
    UNDETERMINED rather than into a default.
    """
    text = str(stamp).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return _dt.datetime.strptime(text, fmt).replace(
                tzinfo=_dt.timezone.utc)
        except ValueError:
            continue
    return None


def session_close_utc(venue: str, day: _dt.date, calendar=None
                      ) -> Optional[_dt.datetime]:
    """When `venue`'s session on `day` closes, as an absolute instant.

    None for an always-open venue, which has no session close — the caller
    then falls to the UTC grid rather than being handed a fabricated
    boundary, which is the posture `session_calendar` itself takes.
    """
    cal = calendar or build_default_session_calendar()
    try:
        vc = cal.for_venue(venue)
    except SessionCalendarMisuse:
        return None
    if vc.always_open:
        return None
    # F14 / CL-72: the calendar owns WHEN a daily bar closes - the closing
    # print where it outlasts continuous trading, or a declared vendor bar
    # close (spot FX). Before, this read `close_time` alone.
    return vc.bar_close_utc(day)


def _chronology(bars, getter, vendor_close_times):
    """Where a series' stamps stop advancing (F43 / CL-1267).

    Returns `(backward, duplicates)`: `backward` is a sentence naming the
    first BACKWARD step (a stamp, or a vendor close time, earlier than the
    one before it), or None; `duplicates` counts stamps EQUAL to the one
    before them.

    WHY THE TWO ARE TREATED APART, measured on the live cache 2026-12-10
    (`research/R-CL1267-prefix-chronology.md` section 8): 0 of 3,690 series
    step backward, and 66 intraday series carry 483 interior duplicate rows
    (470 identical repeats, 13 differing, none at the tail). `completeness`
    reads the LAST bar's close and trusts every bar before it. That is
    sound whenever the stamps never go BACKWARD, because a bar's close rises
    with its stamp, so a repeated stamp cannot hide an open bar behind a
    closed one. A backward step can (dossier case FP37). An unparsed stamp
    is skipped: `close_of` already reads it UNDETERMINED.
    """
    backward = None
    duplicates = 0
    previous = None
    for i in range(len(bars)):
        stamp = _stamp_to_utc(getter(bars[i]))
        if stamp is None:
            continue
        if previous is not None:
            if stamp < previous[1] and backward is None:
                backward = (f"bar stamps do not advance at index {i} "
                            f"({previous[1].isoformat()} at {previous[0]}, "
                            f"then {stamp.isoformat()})")
            elif stamp == previous[1]:
                duplicates += 1
        previous = (i, stamp)
    if vendor_close_times is not None and backward is None:
        prior = None
        for i, raw in enumerate(vendor_close_times):
            if raw is None:
                continue
            value = float(raw)
            if prior is not None and value < prior[1]:
                backward = (f"vendor close times do not advance at index {i} "
                            f"({prior[1]} at {prior[0]}, then {value})")
                break
            prior = (i, value)
    return backward, duplicates


def completeness(bars: Sequence,
                 *,
                 observed_at,
                 symbol: str,
                 interval: str,
                 timestamp_convention: str = "open",
                 vendor_close_times: Optional[Sequence] = None,
                 timestamp_of=None,
                 calendar=None) -> Completeness:
    """THE ANSWER. How many bars from the start had closed at `observed_at`.

    `bars` is any sequence whose stamps `timestamp_of` can read; it defaults
    to reading element 0 of a tuple, which is the shape the cache carries.
    `vendor_close_times` is the vendor's own close time per bar where it
    supplies one (Binance index 6, in seconds) — when present it decides,
    because a stated close is not an inference.

    An EMPTY series is a legitimate answer of zero trusted bars, not an
    error.
    """
    seconds = INTERVAL_SECONDS.get(interval)
    if seconds is None:
        raise BarCompletenessMisuse(
            f"interval {interval!r} has no declared span. Guessing one "
            "would put a whole interval of lookahead behind a default.")
    if timestamp_convention not in ("open", "close"):
        raise BarCompletenessMisuse(
            f"timestamp_convention {timestamp_convention!r} is not one this "
            "rule can read (R-TB-3 clause 1 refuses to guess it).")
    moment = _utc(observed_at)
    n = len(bars)
    if n == 0:
        return Completeness(0, 0, "UNDETERMINED", moment.isoformat(), None,
                            timestamp_convention, seconds,
                            "the series is empty; nothing is trusted and "
                            "nothing is withheld")

    getter = timestamp_of or (lambda b: b[0])
    backward, duplicates = _chronology(bars, getter, vendor_close_times)
    if backward is not None:
        # F43 / CL-1267: no bar's completeness can be established from the
        # last index of an unordered series, so NONE is trusted. This is
        # the UNDETERMINED posture quoted below, applied to every bar, and
        # the exclusion is VISIBLE. Raising would have left the sidecar
        # UNDECLARED, which every reader treats as excluding nothing, so the
        # open interior bar would still be consumed.
        return Completeness(
            n, 0, "UNDETERMINED", moment.isoformat(), None,
            timestamp_convention, seconds,
            f"{backward}: a trusted count from the start cannot be "
            "declared over an unordered series, so no bar is trusted "
            "(R-TB-4; F43 / CL-1267)")

    def close_of(index: int):
        """When bar `index` became complete, by the SOURCE's clock, AND the
        basis of that answer — returned together so the two can never
        disagree. `(None, "UNDETERMINED")` where nothing can speak.

        **No wall clock is read anywhere in here.** Every branch is decided
        from the bar's own stamp, the declared interval, the symbol and the
        calendar passed in; `observed_at` is the caller's parameter. A
        decision path that asked `date.today()` would make the same answer
        depend on when it was asked, which the determinism rule forbids and
        which is a close cousin of the defect this module exists to close.
        """
        if vendor_close_times is not None and index < len(vendor_close_times):
            raw = vendor_close_times[index]
            if raw is not None:
                return (_dt.datetime.fromtimestamp(float(raw),
                                                   _dt.timezone.utc),
                        "VENDOR_CLOSE_TIME")
        stamp = _stamp_to_utc(getter(bars[index]))
        if stamp is None:
            return (None, "UNDETERMINED")
        if timestamp_convention == "close":
            return (stamp, "VENDOR_CLOSE_TIME")
        if seconds != 86400:
            return (stamp + _dt.timedelta(seconds=seconds), "UTC_GRID")
        venue = venue_for(symbol)
        if venue is None:
            return (None, "UNDETERMINED")
        close = session_close_utc(venue, stamp.date(), calendar)
        if close is not None:
            return (close, "SESSION_CALENDAR")
        # An always-open venue has no session close; its daily bar closes on
        # the UTC grid. That is a property of the grid, not of venue hours.
        return (stamp + _dt.timedelta(days=1), "UTC_GRID")

    last_close, basis = close_of(n - 1)
    result = _declare(n, last_close, basis, close_of, moment, symbol,
                      timestamp_convention, seconds)
    if duplicates:
        # F43 / CL-1267: named, not refused (see `_chronology`). The rows
        # themselves are a data defect for their consumer, not a tail one.
        result = replace(result, reason=(
            f"{result.reason}; {duplicates} repeated stamp(s), none behind "
            "a closed bar, so the count by last index stands (CL-1267)"))
    return result


def _declare(n, last_close, basis, close_of, moment, symbol,
             timestamp_convention, seconds) -> Completeness:
    """The count from the newest bar's close: `completeness`'s body,
    moved here unchanged so the chronology note can be added to any of its
    three answers (F43 / CL-1267)."""
    if last_close is None:
        # Nothing can speak for the final bar. THE CONSERVATIVE READING, and
        # it is quoted rather than re-decided: declining to consume a bar
        # whose completeness cannot be established.
        return Completeness(
            n, n - 1, "UNDETERMINED", moment.isoformat(), None,
            timestamp_convention, seconds,
            f"no vendor close time and no session calendar for {symbol!r}; "
            "the final bar is withheld because its completeness cannot be "
            "established, not because it is known to be open")

    if last_close <= moment:
        return Completeness(
            n, n, basis, moment.isoformat(), last_close.isoformat(),
            timestamp_convention, seconds,
            f"the newest bar closed at {last_close.isoformat()}, at or "
            f"before the observation at {moment.isoformat()}")

    # The newest bar was open. Walk back to the newest one that was not.
    # More than one can be open at once: a 15m series fetched an hour after
    # its last complete bar carries several.
    trusted = n
    while trusted > 0:
        c, _ = close_of(trusted - 1)
        if c is not None and c <= moment:
            break
        trusted -= 1
    newest = close_of(trusted - 1)[0] if trusted > 0 else None
    return Completeness(
        n, trusted, basis, moment.isoformat(),
        newest.isoformat() if newest else None,
        timestamp_convention, seconds,
        f"the newest {n - trusted} bar(s) close after the observation at "
        f"{moment.isoformat()}; newest trusted close "
        f"{newest.isoformat() if newest else 'none'}")


def sidecar_fields(result: Completeness, *, symbol: str, venue: str,
                   source: str, series_id: str) -> dict:
    """The provenance fields a cache sidecar must carry, from one answer.

    Every key `series/provenance.py` `_REQUIRED` names, so a cache file
    becomes loadable by `load_provenance` and sliceable by `trusted_prefix`
    for the first time. `interval_declared_by` is `VENDOR_DOCUMENTED`
    because the interval is the one WE ASKED THE VENDOR FOR, not one read
    off the file — `MEASURED_FROM_FILE` would make the spacing cross-check
    circular and `series/provenance.py` records that it is not independent.
    """
    if result.trusted_bars is None:
        raise BarCompletenessMisuse(
            "an UNDECLARED reading cannot be written as a declaration")
    return {
        "schema_version": 2,
        "series_id": series_id,
        "bar_interval_seconds": result.bar_interval_seconds,
        "timestamp_unit": "seconds",
        "timestamp_convention": result.timestamp_convention,
        "interval_declared_by": "VENDOR_DOCUMENTED",
        "symbol": symbol,
        "venue": venue,
        "source": source,
        "trusted_bars": result.trusted_bars,
        "completeness_basis": result.basis,
        "completeness_reason": result.reason,
        "origin_close": result.origin_close,
        "observed_at": result.observed_at,
    }


def read_sidecar(sidecar: dict) -> Completeness:
    """A cache sidecar back to a reading. **A legacy one is UNDECLARED.**

    All 3,087 sidecars on disk at the time this module was written predate
    it and declare nothing. They read UNDECLARED — never trusted-all, which
    would bless every one of them in silence and is exactly the failure
    R-TB-4 names: *"A consumer that ignores the marker is the defect."*
    """
    bars = int(sidecar.get("bars") or 0)
    if "trusted_bars" not in sidecar:
        return Completeness(
            bars, None, "UNDECLARED",
            str(sidecar.get("observed_at") or sidecar.get("fetched_on") or ""),
            None, str(sidecar.get("timestamp_convention") or "open"),
            int(sidecar.get("bar_interval_seconds") or 0),
            "this sidecar predates the completeness declaration; it states "
            "nothing about its tail and is not read as stating all bars "
            "complete")
    return Completeness(
        bars, int(sidecar["trusted_bars"]),
        str(sidecar.get("completeness_basis") or "UNDETERMINED"),
        str(sidecar.get("observed_at") or ""),
        sidecar.get("origin_close"),
        str(sidecar.get("timestamp_convention") or "open"),
        int(sidecar.get("bar_interval_seconds") or 0),
        str(sidecar.get("completeness_reason") or ""))


def completeness_line(readings) -> str:
    """One line for the nightly report. Counts, never a series list."""
    readings = list(readings)
    if not readings:
        return ("BAR COMPLETENESS (R-TB-4 on the cache): no series read")
    declared = [r for r in readings if r.declared]
    withheld = sum(r.bars_excluded for r in declared)
    by_basis: dict = {}
    for r in readings:
        by_basis[r.basis] = by_basis.get(r.basis, 0) + 1
    bits = ", ".join(f"{k} {v}" for k, v in sorted(by_basis.items()))
    return ("BAR COMPLETENESS (R-TB-4 on the cache): "
            f"{len(declared)}/{len(readings)} series declare a trusted "
            f"count, {withheld} bar(s) withheld in total; by basis {bits}. "
            "UNDECLARED is a series that states nothing about its tail, "
            "never one shown complete.")
