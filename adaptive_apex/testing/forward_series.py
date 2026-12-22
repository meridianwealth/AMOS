r"""R-TB-4 AT THE FORWARD STAGE — what T0 and T1 may consume of a series.

Fault `CL-482`, cluster `F43-TRUSTED-PREFIX-UNENFORCED`. The research is
`research/R-CL482-forward-trusted-prefix.md`; its §0 fixed the adoption rule
before the gate (`scripts/mc_cl482_forward_trusted_prefix.py`) first ran.

THE GAP, NAMED BEFORE THE BUILD (R3)
======================================
**What is missing.** R-TB-4 (ratified Hussain, 2026-08-14): bars beyond the
trusted count *"must not be consumed: excluded from replay windows and from
fitting, with the exclusion visible rather than silent ... A consumer that
ignores the marker is the defect."* The consumer rule exists —
`series/trusted_series.py` `trusted_reading` — and the creation loop calls it
(F43, CL-142). **The forward stage did not.** `scripts/t0_parity_run.py` and
`scripts/t1_paper_run.py` handed the whole cached series to `run_parity` and
`step_paper`.

**What the system did in its absence.** A 24/7 or fx holder's paper step
marked equity and took a decision on a bar the vendor was still writing
(EODHD: *"Treat the last row of a 24/7 series as a partial bar that is still
being written, not a settled close"*), recorded that provisional close as
forward evidence, and never revisited it, because `step_paper` skips every bar
at or before its last date. T0 recorded a signal on the same bar and a later
run read it as a vendor restatement when the bar completed. Measured
2026-11-02 (F16 station 1): T1 replayed on the settled cache misses its
recorded equity by up to 0.79% of log return on HOLD-BTC-USD.CC-1d.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE
================================================
1. **It is a consumer, not a second reader.** The slice, the resample
   translation, the length guard and the named unreached states are
   `trusted_reading`'s own; this module only decides what the forward stage
   does with a reading, so the creation loop and the tester cannot disagree
   about which bars are complete.
2. **It hands the record back with the bars**, so each runner can write the
   exclusion onto a record it already writes (T0's parity row, T1's period
   row) — R-TB-4's *"visible rather than silent"*.
3. **It gives the F16 consumed record the kept series' own trusted count**, so
   that record never says a bar was untrusted at consumption when the step
   never consumed it (`holder_restatement` reads that flag to attribute a
   divergence to an incomplete bar).
4. **It is a stated no-op where the record cannot answer** (the
   `trusted_series.UNREACHED_STATES`), exactly as the sweep's rule is: nothing
   excluded, the state named.
5. **It reverts in one word** (`FORWARD_TAIL_POLICY = "record"`), which keeps
   consuming the whole series and still returns the reading.

WHAT IT DOES TO THE PAPER PATH, MEASURED, NOT ARGUED
=======================================================
A paper decision taken on bar d fills at the NEXT bar's close
(`t1_paper.step_paper`, T-R1's one bar of delay), so holding back the
newest bar moves no fill to another bar: each bar is stepped once, on its
final value, one tester cycle later. The gate's I1 shows the enforced path
equals the engine run once on the settled series, and I3 that no carried
decision expires across the change. What it costs is wall-clock: a venue
whose newest bar the record cannot call complete (basis UNDETERMINED) is
stepped one bar behind the cache. T2 places orders off its own gate and
never off a T1 pending decision, so no live order moves.

DETERMINISM: no clock and no randomness — completeness is declared by the
record (*"declared, not inferred"*), never by asking whether a bar has closed
by now. Never raises: a reading that cannot be taken is an unreached state.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

#: R-CL482 (2026-11-03): "enforce" consumes the trusted prefix; "record"
#: consumes the whole series, as before this build, and still returns the
#: reading. The revert is this one word.
FORWARD_TAIL_POLICY = "enforce"

POLICIES = ("enforce", "record")


@dataclass(frozen=True)
class ForwardSeries:
    """What the forward stage may consume, and the record of what it may not.

    `kept` is what the step, T0 and the consumed record are given. `reading`
    is `trusted_series.TrustedReading` (None only where the reading itself
    could not be taken, and `error` then says why). `trusted` is the trusted
    count OF `kept` — the value the F16 consumed record is given."""

    kept: list
    reading: Optional[object]
    policy: str
    error: Optional[str] = None
    #: F14 / CL-1113: the dates dropped by `off_session`, oldest first.
    off_session: tuple = ()

    @property
    def enforced(self) -> bool:
        return (self.policy == "enforce" and self.reading is not None
                and self.reading.state == "OK")

    @property
    def bars_excluded(self) -> int:
        return self.reading.bars_excluded if self.enforced else 0

    @property
    def trusted(self) -> Optional[int]:
        if self.reading is None or self.reading.state != "OK":
            return None
        if self.enforced:
            return len(self.kept)
        return self.reading.trusted

    def record(self) -> dict:
        """The few fields a runner puts on its own record — never the bars."""
        r = self.reading
        out = {"policy": self.policy, "enforced": self.enforced,
               "bars_excluded": self.bars_excluded,
               "bars_kept": len(self.kept),
               "rule": "R-TB-4 at the forward stage (CL-482)",
               # F14 / CL-1113: bars dated on a day the venue never traded, dropped
               "off_session_dropped": len(self.off_session),
               "off_session_last": list(self.off_session[-3:])}
        if r is not None:
            out.update({"state": r.state, "bars_in": r.bars_in,
                        "trusted": r.trusted, "basis": r.basis,
                        "data_file": r.data_file,
                        "last_kept": self.kept[-1][0] if self.kept else None,
                        "note": r.note()})
        else:
            out.update({"state": "READING_FAILED", "reason": self.error})
        return out


def consumable(series: Sequence, symbol: str, interval: str = "1d", *,
               cache_dir=None, policy: Optional[str] = None) -> ForwardSeries:
    """The forward stage's consumable view of `series`, as `get_daily` /
    `get_bars` returned it for `symbol` at `interval`.

    `series` is passed in, never re-loaded — `trusted_reading`'s own rule, for
    the same reason: a second load could be another vintage. `symbol` is the
    series actually loaded (the research symbol where `SERIES_SPEC` declares
    one), since the record belongs to that file."""
    pol = FORWARD_TAIL_POLICY if policy is None else policy
    if pol not in POLICIES:
        raise ValueError(f"forward tail policy {pol!r} is not one of {POLICIES}")
    whole = list(series)
    try:
        from adaptive_apex.series import trusted_series as tsx
        reading = tsx.trusted_reading(whole, symbol, interval,
                                      cache_dir=cache_dir)
    except Exception as exc:                                # noqa: BLE001
        kept, dropped = off_session(whole, symbol, interval)
        return ForwardSeries(kept=kept, reading=None, policy=pol,
                             error=f"{type(exc).__name__}: {str(exc)[:200]}",
                             off_session=dropped)
    if pol == "enforce" and reading.state == "OK":
        kept, dropped = off_session(list(reading.kept), symbol, interval)
        return ForwardSeries(kept=kept, reading=reading, policy=pol,
                             off_session=dropped)
    kept, dropped = off_session(whole, symbol, interval)
    return ForwardSeries(kept=kept, reading=reading, policy=pol,
                         off_session=dropped)


def off_session(bars: Sequence, symbol: str, interval: str = "1d", *, holidays: bool = True):
    """`(kept, dropped_dates)`: a DAILY series without the bars dated on a day
    its venue's session calendar says never traded.

    F14 / CL-1113 (audit V-112; research/R-CL1113-weekend-bar-step.md). The
    vendor stamps FX daily bars on Saturdays and Sundays (CL-966), and the
    paper step loop stepped each as a trading bar: a decision on a day the
    venue was shut, and a weekend quote booked as a close. `series_clock.align`
    has the ruled rule for a CLOSE on a weekday calendar's weekend: DROP it, the
    close-to-close return across the gap still carrying the move. This is that
    rule at the forward stage, asked of the venue's own calendar
    (`bar_completeness.venue_for`, `session_calendar`), so the creation-side
    join and the paper step cannot disagree about which days traded.

    A day is off-session when it is not one of the venue's trading weekdays or
    is one of its calendar holidays. For FX (`opens_previous_day`) the trading
    day is Monday to Friday, the New York 17:00 roll (addendum 768). A no-op,
    by design: a sub-day interval; an always-open venue (crypto); a symbol with
    no registered venue (`venue_for` None: inferring one is what that module
    refuses); a key that is not an ISO date. Never raises; no clock, no
    randomness.

    `holidays` (F03 / CL-1483, PROVISIONAL, ledger 0766b79b): False drops only
    the days that are not one of the venue's trading WEEKDAYS. The creation
    loop passes False because the calendar's holiday table answers past years
    with later rules (CL-1517: Juneteenth before 2022, the UK's moved bank
    holidays), which would delete 18,532 equity bars, all but 13 dated before 2022 and those 13 real sessions or weekend prints
    (research/R-F03-11-bare-key-and-fx-session.md). For FX the two are equal:
    every FX drop measured is a weekend bar. The forward path keeps True.

    F14 / CL-1517 (session A5, 2026-12-22): the calendar is now DATED (each
    holiday rule in force from its first year, the UK's proclaimed days), and
    the creation loop passes True as well (research/R-CL1517-dated-holidays.md).
    False stays for a reader that wants the weekday leg alone."""
    bars = list(bars)
    if interval != "1d" or not bars:
        return bars, ()
    try:
        from adaptive_apex.data_vendors.bar_completeness import venue_for
        from adaptive_apex.runtime.session_calendar import (
            build_default_session_calendar)
        import datetime as _dt
        venue = venue_for(symbol)
        if venue is None:
            return bars, ()
        cal = build_default_session_calendar().for_venue(venue)
        if cal.always_open:
            return bars, ()
        kept, dropped = [], []
        for bar in bars:
            day = _dt.date.fromisoformat(str(bar[0])[:10])
            if (day.weekday() not in cal.trading_weekdays
                    or (holidays and day in cal.holidays(day.year))):
                dropped.append(str(bar[0]))
            else:
                kept.append(bar)
        return kept, tuple(dropped)
    except Exception:                                       # noqa: BLE001
        return bars, ()


def record_consumed(path, index, key: str, fs: ForwardSeries, *,
                    start_after: str, consumed_on: str) -> int:
    """F16's first-consumed record (`holder_restatement.record_consumed`), fed
    what the step CONSUMES: the kept bars and their own trusted count. The
    one call both the T1 runner and the gate make, so they cannot disagree."""
    from adaptive_apex.testing import holder_restatement as hr
    return hr.record_consumed(path, index, key, fs.kept,
                              start_after=start_after, trusted=fs.trusted,
                              consumed_on=consumed_on)
