"""The holdout RESERVATION record — where the boundary was fixed, when, by
whom; written before the family touches the series, read by the pilot.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `research/holdout.py` partitions a
series in memory and says of itself *"this module makes the reservation; it
does not build the walk-forward"* — it has never WRITTEN one. The creation
loop re-derives the boundary as `dev_n = int(len(dated) * 0.75)` and hands the
pilot `dated[:dev_n]` with `holdout_start_index=dev_n`, so the pilot sees
`index == len(in_sample)` on every honest call and on a leaked one alike
(`research/R-I45-47-stage-contracts.md`, break test B2). CL-59: *"a replay
counts as forward evidence only if the window was reserved before the family
touched it, and today's holdout was not."* Nothing could check that, because
nothing recorded it. What the system did in the gap's absence: trusted the
caller's index, every time.

**WHAT A RESERVATION IS.** One append-only row per (instrument, bar size,
series end): the boundary as an index AND a date, the series length, the
day it was reserved, and the basis (§46.9's 25% of span, or the ruling that
set it otherwise). It is NOT a trial — a seventh `TrialType` would move every
deflated score the estate has produced (`trial_registry.py`) — so it lives in
its own store beside the pool, `data/trials/holdout_reservations.jsonl`.

**WHAT IT PROVES, AND WHAT IT CANNOT.** Order and boundary: a later reader
can check that the slice it was handed ends where the reservation says and
that the reservation predates the first trial on that instrument. It cannot
prove nobody read the cached series past the boundary (Szollosi et al. 2020:
preregistration proves order, not purity). `check` says which.

**A MOVED BOUNDARY IS THE DEFECT.** A second reservation for the same key
with a different boundary is refused: resizing the split after the result is
the overfitting mechanism §46.9's split exists to prevent (holdout.py's own
words). The same boundary again is idempotent.

DETERMINISM: dates threaded; no clock.
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from typing import Optional, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

DEFAULT_BASENAME = "holdout_reservations.jsonl"


class ReservationRefused(ValueError):
    """A reservation that would move a boundary already on record."""


@dataclass(frozen=True)
class Reservation:
    instrument: str
    bar_size: str
    series_end: str            #: ISO date of the series' last bar
    total_bars: int
    boundary_index: int        #: first holdout bar, 0-based, == development bars
    boundary_date: str         #: ISO date of that bar
    reserved_on: str           #: the day the reservation was written
    basis: str                 #: §46.9 25% of span, or the ruling that set it

    def key(self) -> Tuple[str, str, str]:
        return (self.instrument, self.bar_size, self.series_end)


def _rows(path):
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                yield row


def beside_pool(pool_path) -> str:
    """The store's default place: beside the trial pool it accompanies."""
    return os.path.join(os.path.dirname(os.fspath(pool_path)) or ".", DEFAULT_BASENAME)


def lookup(path, instrument: str, bar_size: str, series_end: Optional[str] = None
           ) -> Optional[Reservation]:
    """The reservation for an instrument and bar size — for ``series_end``
    when given, else the newest by reserved_on then file order."""
    found = None
    for row in _rows(path):
        if row.get("instrument") != instrument or row.get("bar_size") != bar_size:
            continue
        if series_end is not None and row.get("series_end") != series_end:
            continue
        try:
            r = Reservation(**{k: row[k] for k in Reservation.__dataclass_fields__})
        except (KeyError, TypeError):
            continue
        if found is None or r.reserved_on >= found.reserved_on:
            found = r
    return found


def reserve(path, *, instrument: str, bar_size: str, series_end: str, total_bars: int,
            boundary_index: int, boundary_date: str, reserved_on: str,
            basis: str = "ARCH-06 §46.9: contiguous most-recent holdout of at least 25% of span") -> Reservation:
    """Write the reservation, once. Idempotent on an identical boundary;
    REFUSED on a different one for the same key."""
    if not (0 < boundary_index < total_bars):
        raise ReservationRefused(
            f"boundary {boundary_index} must leave both a development span and a holdout "
            f"inside {total_bars} bars")
    new = Reservation(instrument=instrument, bar_size=bar_size, series_end=series_end,
                      total_bars=int(total_bars), boundary_index=int(boundary_index),
                      boundary_date=boundary_date, reserved_on=reserved_on, basis=basis)
    old = lookup(path, instrument, bar_size, series_end)
    if old is not None:
        if (old.boundary_index, old.total_bars) == (new.boundary_index, new.total_bars):
            return old
        raise ReservationRefused(
            f"{instrument} {bar_size} ending {series_end}: the holdout was reserved on "
            f"{old.reserved_on} at bar {old.boundary_index} of {old.total_bars} ({old.boundary_date}); "
            f"moving it to {new.boundary_index} of {new.total_bars} is resizing the split after the "
            f"fact — the mechanism §46.9's split exists to prevent")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(asdict(new), sort_keys=True) + "\n")
    return new


def check(reservation: Optional[Reservation], *, holdout_start_index: int,
          n_in_sample: int, located=None) -> Tuple[str, str]:
    """What the slice a stage was handed says against the record.

    Returns (state, reason): VERIFIED when the index equals the recorded
    boundary and the slice ends there; MISMATCH when either differs (the
    caller's holdout is not the reserved one — a leak or a moved boundary);
    UNVERIFIED when no reservation is on record. Never proves non-contamination.

    `located` (F62 / CL-1269, addendum 1743) is the visit's
    `holdout.VisitBoundary`. A LOCATED boundary is the reservation placed by
    its DATE on today's series, so a slice ending there is the reserved one
    even where the vendor has moved the index: LOCATED, with the offset, when
    the index differs from the record; VERIFIED when it does not. A slice that
    does not end at the located index is still a MISMATCH.
    """
    if reservation is None:
        return "UNVERIFIED", ("no reservation on record for this instrument — the boundary the caller "
                              "states cannot be checked (CL-59: reserve before the family touches it)")
    if located is not None and getattr(located, "state", None) == "LOCATED":
        li = located.index
        if holdout_start_index == li and n_in_sample == li:
            if li == reservation.boundary_index:
                return "VERIFIED", (f"boundary at bar {li} ({reservation.boundary_date}) matches the "
                                    f"reservation of {reservation.reserved_on}, located by date; order "
                                    "and boundary verified, not purity")
            return "LOCATED", (f"boundary located by date at bar {li} (first row of "
                               f"{reservation.boundary_date}); the reservation of "
                               f"{reservation.reserved_on} says bar {reservation.boundary_index} of "
                               f"{reservation.total_bars}, offset {li - reservation.boundary_index} "
                               "(bars the vendor inserted or removed before the boundary, or the "
                               "day's first bar on an intraday series); order and boundary "
                               "verified by date, not purity")
    b = reservation.boundary_index
    if holdout_start_index != b:
        return "MISMATCH", (f"the caller says the holdout starts at bar {holdout_start_index}; the "
                            f"reservation of {reservation.reserved_on} says bar {b} of "
                            f"{reservation.total_bars} ({reservation.boundary_date})")
    if n_in_sample != b:
        return "MISMATCH", (f"the in-sample slice has {n_in_sample} bars; the reservation of "
                            f"{reservation.reserved_on} puts the boundary at {b} — the slice reaches "
                            f"{'into the holdout' if n_in_sample > b else 'short of the boundary'}")
    return "VERIFIED", (f"boundary at bar {b} ({reservation.boundary_date}) matches the reservation of "
                        f"{reservation.reserved_on}; order and boundary verified, not purity")
