"""Cross-timeframe alignment — WHICH BARS A DECISION MAY SEE.

**STATUS: RATIFIED as R-TB-3 by Hussain, 2026-08-14.** Proposed and built in
addendum 54, ratified unchanged in addendum 55. It BINDS EVERY DECISION, not
only regime calls — R-EST-4 is its regime-layer form — and it is enforced in
`replay/aligned_series_replay.py`, the path that assembles a multi-resolution
decision moment, rather than left to each consumer.

R-TB-2 flags this as load-bearing, and it is right: cross-timeframe alignment
is a filtered-versus-smoothed question in disguise. Six 4-hour bars close
inside every daily bar, and the wrong rule hands a daily decision the 4-hour
bar that closed after it — reinventing exactly the hindsight
`RegimeAssess._verify_observation_side_filtered` has just started refusing.
**An alignment inherited by accident is an alignment nobody checked.**

THE RULE, AS RATIFIED
=====================

    A decision taken at moment `t` may use, from any resolution, only bars
    whose CLOSE time is at or before `t`. A bar still open at `t` does not
    exist for that decision.

Three clauses, each with its own basis.

1. **CLOSE, NOT STAMP.** A bar is not available until it closes: its high,
   low, close and volume are unknown until then. Which moment the stamp
   denotes is a property of the source, so `SeriesProvenance` carries
   `timestamp_convention` and this module refuses to guess.
   *Basis: primary — ARCH-06 §35, "the call used only data available at the
   time it describes".* An open-stamped 4h bar read as available at its stamp
   is a four-hour lookahead that no other check in this estate would catch;
   `tests/test_aligned_series_replay.py` now asserts the conversion directly.

2. **AT `t` IS ADMISSIBLE; AFTER `t` IS NOT.** A bar closing exactly at the
   decision moment was complete when the decision was taken.
   *Basis: primary — consistency with `_verify_observation_side_filtered`,
   ratified this same week, which permits a window element AT `effective_at`
   and refuses one after it.* Two anti-lookahead rules in one estate must not
   differ by one bar; whichever were chosen, choosing it twice is the point.

3. **NO INTERPOLATION, NO CARRY-FORWARD BEYOND THE LAST CLOSE.** Where the
   most recent closed bar of resolution S is older than `t`, that stale bar is
   what is visible — it is not advanced, blended, or refreshed toward `t`.
   *Basis: chosen a priori.* The alternative manufactures a bar that never
   existed, which is the R-BV-1 defect in a different costume. The staleness
   is real information and belongs to the caller, so `visible_bars` reports
   the age of the newest visible close rather than smoothing it away.

WHAT THIS RULE IS NOT
---------------------
It is **not** a resampling rule. It does not say how to build a daily bar out
of six 4-hour bars, and deliberately: aggregation needs a session boundary,
and Apex has no session calendar — the known gap `data_integrity`
`_baseline_spacing` already documents and scenario family J1 is waived for.
Stating a rule that silently assumed UTC midnight boundaries would be that
gap re-entering as an assumption.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from adaptive_apex.series.provenance import SeriesProvenance

#: Ratified as R-TB-3, 2026-08-14. Was "PROPOSED" between addenda 54 and 55;
#: a module still claiming PROPOSED after ratification is a false statement of
#: what governs, which is why this is a checked constant and not a comment.
STATUS = "RATIFIED"
RULING = "R-TB-3"


class AlignmentUndeterminable(ValueError):
    """The rule cannot be applied — the convention is unknown."""


def bar_close_time(bar_timestamp: float, provenance: SeriesProvenance) -> float:
    """When this bar became complete, in seconds.

    Clause 1. Under the `open` convention a bar stamped `t` closes at
    `t + interval`; under `close` the stamp IS the close.
    """
    ts = float(bar_timestamp) * provenance.seconds_per_timestamp_unit
    if provenance.timestamp_convention == "close":
        return ts
    if provenance.timestamp_convention == "open":
        return ts + float(provenance.bar_interval_seconds)
    raise AlignmentUndeterminable(
        f"{provenance.series_id}: timestamp_convention "
        f"{provenance.timestamp_convention!r} is not one this rule can read. "
        "Whether a stamp denotes the open or the close decides a whole "
        "interval of lookahead, so it is refused rather than assumed.")


@dataclass(frozen=True)
class VisibleWindow:
    """What a decision at `as_of` may see from one resolution."""

    bars: tuple
    as_of: float
    newest_close: Optional[float]
    resolution: str

    @property
    def staleness_seconds(self) -> Optional[float]:
        """How old the newest visible close is. Clause 3 — reported, not
        smoothed away. None when nothing is visible at all."""
        if self.newest_close is None:
            return None
        return self.as_of - self.newest_close

    def __len__(self) -> int:
        return len(self.bars)

    def __bool__(self) -> bool:
        return bool(self.bars)


def visible_bars(bars: Sequence,
                 *,
                 provenance: SeriesProvenance,
                 as_of: float,
                 timestamp_of=None) -> VisibleWindow:
    """The bars of one series a decision at `as_of` may use. THE RULE.

    `as_of` is in seconds. `timestamp_of` extracts a bar's stamp; it defaults
    to reading a `ts` key, which is the shape every adapter in this estate
    emits.

    An EMPTY window is a legitimate answer, not an error: early in a series no
    bar of a slower resolution has closed yet. The caller is told nothing is
    visible and decides what that means — it is not handed the first bar
    anyway.
    """
    getter = timestamp_of or (lambda b: b["ts"])
    kept = []
    newest: Optional[float] = None
    for bar in bars:
        close = bar_close_time(getter(bar), provenance)
        if close <= as_of:
            kept.append(bar)
            if newest is None or close > newest:
                newest = close
    return VisibleWindow(bars=tuple(kept), as_of=float(as_of),
                         newest_close=newest,
                         resolution=provenance.resolution)


def latest_visible_bar(bars: Sequence, *, provenance: SeriesProvenance,
                       as_of: float, timestamp_of=None):
    """The single most recent CLOSED bar at `as_of`, or None.

    The common case: a daily decision reading the last completed 4-hour bar.
    Returns None rather than the nearest bar in either direction.
    """
    window = visible_bars(bars, provenance=provenance, as_of=as_of,
                          timestamp_of=timestamp_of)
    return window.bars[-1] if window.bars else None
