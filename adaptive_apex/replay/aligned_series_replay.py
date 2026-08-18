"""Replay across N registered series, under the ratified alignment rule.

R-TB-3 (ratified Hussain, 2026-08-14):

    A decision at moment `t` may use, from any resolution, only bars whose
    close time is at or before `t`. A bar still open at `t` does not exist for
    that decision.

    Riders: a stale bar is reported stale, never carried forward — advancing
    one manufactures a bar that never existed; "at t" is admissible, after t
    is not (consistency with the seam's observation-side verification,
    addendum 53 — two anti-lookahead rules must not differ by one bar).

**This binds every decision, not only regime calls.** So it is enforced here,
in the path that assembles a multi-resolution market event, rather than in
each consumer.

THE ARITHMETIC, WRITTEN OUT — THIS IS WHERE THE LOOKAHEAD HIDES
================================================================
Both series in the estate's 4-hour file, and both in the determinism
fixture, are **open-stamped** (Binance's documented kline convention). So a
bar stamped `ts` closes at `ts + interval`, and the whole rule turns on that
one addition. Reading an open-stamped 4-hour bar as available at its stamp is
a FOUR-HOUR lookahead that no other check in this estate would catch.

With `T0` the common start, a 4-hour bar `k` and a daily bar `d`:

    4h bar k     opens T0 + 14400·k        closes T0 + 14400·(k+1)
    daily bar d  opens T0 + 86400·d        closes T0 + 86400·(d+1)

Decision moments are the closes of the finest (driving) resolution:

    t_k = T0 + 14400·(k+1)

A daily bar is visible at t_k when its close is at or before it:

    86400·(d+1) ≤ 14400·(k+1)   ⟺   6·(d+1) ≤ k+1   ⟺   d ≤ (k−5)/6

The consequence, which is the point of the rule: **the current day's daily
bar is invisible for the first five 4-hour bars of that day and becomes
visible exactly at the sixth**, whose close IS the day's close — admissible
because "at t" is admissible. Through the day the decision sees YESTERDAY's
daily bar, which is the correct and only honest answer, and it is told how
stale that bar is rather than having it advanced.

WARM-UP, STATED RATHER THAN DEFAULTED
--------------------------------------
No event is emitted until EVERY registered resolution has at least one closed
bar. Emitting a partial event would ask every consumer to distinguish "absent
because early in the replay" from "absent because no series was registered" —
two different facts that must not share one signal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence

from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.series.alignment import bar_close_time
from adaptive_apex.series.series_set import SeriesSet


@dataclass(frozen=True)
class AlignedMarketEvent:
    """One decision moment, and what every resolution may show at it."""

    symbol: str
    venue: str
    #: The decision moment, in seconds. The close of a driving-resolution bar.
    ts: float
    #: Resolution → the newest bar VISIBLE at `ts`. Never a bar still open.
    latest: Mapping[str, object] = field(default_factory=dict)
    #: Resolution → that bar's close time.
    latest_close: Mapping[str, float] = field(default_factory=dict)
    #: Resolutions whose newest visible bar closed AT this moment — the ones
    #: whose rolling feature state advances. Everything else is unchanged, not
    #: recomputed and not carried forward.
    advanced: tuple = ()

    @property
    def staleness(self) -> dict:
        """Resolution → how old its newest visible close is, in seconds.

        R-TB-3's rider made concrete: a stale bar is REPORTED stale. Zero for
        a resolution that closed at this moment; 14400 for a daily bar four
        hours into the next day.
        """
        return {r: self.ts - c for r, c in self.latest_close.items()}


class AlignedSeriesReplay:
    """Replays a `SeriesSet` as one aligned stream of decision moments."""

    def __init__(self, series: SeriesSet, *, symbol: Optional[str] = None,
                 venue: Optional[str] = None,
                 driving_resolution: Optional[str] = None):
        if len(series) == 0:
            raise ValueError(
                "AlignedSeriesReplay needs at least one registered series. An "
                "empty set has no decision moments and no resolutions to "
                "align.")
        self.series = series

        #: Resolution → (bars, close_times), both index-aligned and ascending.
        self._bars: dict[str, list] = {}
        self._closes: dict[str, list[float]] = {}
        for registered in series:
            adapter = CSVReplayAdapter(str(registered.path))
            bars = list(adapter.iter_market_events())
            closes = [bar_close_time(b.ts, registered.provenance) for b in bars]
            if closes != sorted(closes):
                raise ValueError(
                    f"{registered.path}: bar closes are not ascending, so "
                    "'visible at t' cannot be decided by position. Alignment "
                    "refuses rather than sorting silently — an out-of-order "
                    "file is a provenance problem, not a formatting one.")
            self._bars[registered.resolution] = bars
            self._closes[registered.resolution] = closes
            self.venue = venue or adapter.venue

        # ~~`self.symbol = symbol or adapter.symbol` INSIDE the loop.~~
        # HOISTED 2026-08-18. It was last-wins: the symbol stamped on every
        # emitted event was whichever series happened to iterate last, which
        # is not a decision but an accident of ordering. It was CORRECT only
        # because a set held one instrument — and nothing enforced that until
        # `SeriesSet.register` gained its instrument guard in this act.
        #
        # **A value that is correct only by accident is what hid the defect.**
        # With a mixed set the loop stamped `BTC-USD` on an event carrying
        # ETH's daily close, and read as deliberate. Reading the set's own
        # symbol once says what is true and cannot drift with iteration order.
        #
        # `venue` is deliberately LEFT in the loop: `SeriesSet` guards the
        # instrument, not the venue, so there is no set-level venue to read
        # and hoisting it would assert an invariant nothing enforces.
        self.symbol = symbol or series.symbol

        # The finest resolution drives, because it is the only one that can
        # express every other's close as one of its own moments. A coarser
        # driver would step over finer closes and silently reduce the replay's
        # own resolution.
        self.driving_resolution = driving_resolution or min(
            series.resolutions(),
            key=lambda r: series[r].provenance.bar_interval_seconds)

    #: Plural, deliberately: `require_source_resolution` looks for the
    #: singular `.resolution` and must NOT find one here, because this path
    #: does not have one resolution to state — it has several, each verified.
    @property
    def resolutions(self) -> tuple:
        return self.series.resolutions()

    def iter_market_events(self):
        """Yield one `AlignedMarketEvent` per decision moment, in order."""
        resolutions = self.resolutions
        # Index of the newest VISIBLE bar per resolution; -1 means none yet.
        cursor = {r: -1 for r in resolutions}

        for t in self._closes[self.driving_resolution]:
            advanced = []
            for r in resolutions:
                closes = self._closes[r]
                i = cursor[r]
                # `<= t` and not `< t`: a bar closing AT the decision moment
                # was complete when the decision was taken. This is the one
                # comparison that must agree with the seam's observation-side
                # check, and it does.
                while i + 1 < len(closes) and closes[i + 1] <= t:
                    i += 1
                if i != cursor[r]:
                    advanced.append(r)
                cursor[r] = i

            if any(cursor[r] < 0 for r in resolutions):
                # Warm-up. Not a default and not a skip-on-error: no aligned
                # event EXISTS at this moment, because one of the series has
                # not produced a bar yet.
                continue

            yield AlignedMarketEvent(
                symbol=self.symbol,
                venue=self.venue,
                ts=t,
                latest={r: self._bars[r][cursor[r]] for r in resolutions},
                latest_close={r: self._closes[r][cursor[r]] for r in resolutions},
                advanced=tuple(advanced),
            )

    def visible_at(self, t: float, resolution: str) -> Sequence:
        """Every bar of `resolution` visible at `t`. The rule, directly.

        Used by tests and by anything needing the whole prefix rather than
        just its newest member.
        """
        closes = self._closes[resolution]
        bars = self._bars[resolution]
        return [b for b, c in zip(bars, closes) if c <= t]
