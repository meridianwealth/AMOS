"""F18 / CL-15 — WHY the sample-sufficiency door failed, and WHAT could reach it.

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
Gate 1's first door (R-CL-15) is MinTRL: the holdout must hold at least
`T* = 1 + V (z / SR)^2` observations, where SR is the HOLDOUT's own per-bar
Sharpe (`scripts/loop_background.py`, the call to
`deflated_sharpe.minimum_track_record_length`). It fails 94% of judged cells.
The fault log read that as *"a bar-length problem"* whose only route is *"more
bars, which is CL-16"* — intraday cells.

**Nothing in the estate states what the door's requirement is IN THE UNIT IT
IS INVARIANT IN, or separates the two different things a FAILED reading
means.** So the register directed work at a route the literature and the
estate's own store both refute:

  * MinTRL counts observations, but its authors work it in YEARS
    (Bailey & López de Prado 2012, *J. Risk*, p.11: *"MinTRL is expressed in
    terms of number of observations, not annual or calendar terms"*, then
    p.12: *"MinTRL is expressed in years"*). The precision of a mean depends
    on the calendar span, not on the number of bars (Merton 1980, *JFE*,
    appendix: *"nothing is gained in terms of accuracy of the expected return
    estimate by choosing finer observation intervals"*). Grade A, both. A
    per-bar Sharpe shrinks by sqrt(k) when sampling k times as often, so
    T* in bars grows by ~k and the calendar span required does not move.
  * Measured on the judged store 2026-10-07: the median required-to-held
    ratio is 4.49 at 1d, 5.15 at 1h, 7.14 at 4h, 3.26 at 15m — intraday cells
    are no nearer the door.
  * 895 of 2,099 FAILED rows that carry a door record (42.6%) are not short
    at all: the holdout Sharpe was <= 0, MinTRL is "never", and no amount of
    data of any frequency makes the door pass on THAT holdout.

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
=============================================
It reads each judged row's PERSISTED door record (`robustness_gate.
door_records`, C8b) and, from that alone:

  1. separates NEVER (holdout Sharpe <= 0 — the reason reads "MinTRL of inf")
     from SHORT (a finite requirement above the holdout) and SUFFICIENT;
  2. states each SHORT cell's requirement as a CALENDAR MULTIPLE of the
     holdout it had — frequency-invariant, so a 15m and a 1d cell compare
     directly — and the Sharpe multiple that would close it at the same span;
  3. says, per cell, which of the three routes the literature supports can
     reach it: MORE CALENDAR (multiply the span), MORE BREADTH (pool
     independent bets — capped at 1/rho effective bets when they correlate
     at rho), or NEITHER within the stated bounds. More bars of the same bet
     is not a route and is never offered as one.

It decides nothing. No gate, loop or allocator reads it; it reports.

THE APPROXIMATION, STATED
=========================
The store persists the observations and the MinTRL, not the moments. So the
Sharpe multiple is derived as sqrt((T*-1)/(T-1)), which holds V — the
skew/kurtosis term — at its observed value. V moves only at second order in
the per-bar Sharpe (~SR^2/4, under 1e-3 at the estate's scales), so this is
recorded rather than worked around. Where the moments ARE in hand,
`deflated_sharpe.minimum_detectable_sharpe` is the exact inverse.

The breadth bound is the equal-weight, equal-Sharpe effective-count formula
M / (1 + (M-1) rho) (the same primitive as `compliance.shortlist.
effective_count`), so the number of instruments needed to multiply the Sharpe
by m is M = m^2 (1 - rho) / (1 - m^2 rho), and none exists when m^2 rho >= 1.
Grinold (1989) is the source of the breadth argument; it was CITED AND NOT
QUOTED in this act's research and so shapes the route's NAME, not a number.
`rho` is a parameter with no default: the reader states the correlation it
is asking at.

Deterministic: no clock, no randomness.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional, Sequence
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

DOOR = "sample_sufficiency"
STORE = os.path.join("data", "loop_state", "bg_failures.jsonl")

#: The three readings of a persisted MinTRL door, plus the two absences.
NEVER = "NEVER"            # holdout Sharpe <= 0: no span makes it pass
SHORT = "SHORT"            # finite requirement above the holdout
SUFFICIENT = "SUFFICIENT"  # the door's own comparison held
UNAVAILABLE = "UNAVAILABLE"  # the door could not be evaluated
UNRECORDED = "UNRECORDED"    # the row predates door records (C8b)

#: Calendar-multiple bands the report tallies SHORT cells into. R1 — BASIS:
#: chosen a priori as doublings (x2, x4) and an order of magnitude (x10):
#: a doubling of the holdout's span is the smallest calendar remedy that is
#: a real act, and x10 is where the estate's own history (the working
#: universe's ~4,800 bars per asset, addendum 104) stops being able to
#: supply it for a ~1,000-2,000 bar holdout. They label a tally; nothing
#: decides on them.
CALENDAR_BANDS = (2.0, 4.0, 10.0)


class SufficiencyAttributionMisuse(Exception):
    """An attribution was asked for in a way that cannot be answered."""


@dataclass(frozen=True)
class DoorReading:
    """One judged row's sample-sufficiency door, read back from its record."""

    strategy_id: str
    interval: str
    reading: str
    observations: Optional[float]
    mintrl: Optional[float]
    sole_killer: bool

    @property
    def calendar_multiple(self) -> Optional[float]:
        """How many times the holdout's span the door asks for. Invariant to
        bar frequency: both counts are in the SAME bars, so the ratio is the
        ratio of calendar spans."""
        if self.reading not in (SHORT, SUFFICIENT):
            return None
        return self.mintrl / self.observations

    @property
    def sharpe_multiple(self) -> Optional[float]:
        """The factor the holdout Sharpe would need, at the SAME span, for
        MinTRL to equal the holdout. V held at its observed value (stated in
        the module docstring)."""
        if self.reading not in (SHORT, SUFFICIENT):
            return None
        if self.observations <= 1:
            return None
        return math.sqrt(max(self.mintrl - 1.0, 0.0)
                         / (self.observations - 1.0))


def instruments_for_sharpe_multiple(multiple: float, rho: float) -> Optional[float]:
    """Instruments of equal Sharpe, pooled equal-weight at pairwise
    correlation `rho`, needed to multiply the Sharpe by `multiple`.

    None where no number suffices: effective breadth is capped at 1/rho, so
    the Sharpe multiple is capped at sqrt(1/rho)."""
    if multiple <= 0:
        raise SufficiencyAttributionMisuse("a Sharpe multiple must be positive")
    if not 0.0 <= rho < 1.0:
        raise SufficiencyAttributionMisuse(
            f"rho {rho} is outside [0, 1): a correlation of one is one bet")
    m2 = multiple * multiple
    if m2 <= 1.0:
        return 1.0
    if m2 * rho >= 1.0:
        return None
    return m2 * (1.0 - rho) / (1.0 - m2 * rho)


def read_row(row: Mapping) -> DoorReading:
    """The door's reading from ONE judged row, from its persisted record only."""
    sid = str(row.get("strategy_id", ""))
    interval = str(row.get("interval") or "?")
    states = row.get("g1_doors") or {}
    failed = [k for k, v in states.items() if v == "FAILED"]
    sole = failed == [DOOR]
    rec = (row.get("g1_door_values") or {}).get(DOOR)
    if not rec:
        return DoorReading(sid, interval, UNRECORDED, None, None, sole)
    reason = str(rec.get("reason") or "")
    obs, thr, state = rec.get("value"), rec.get("threshold"), rec.get("state")
    if state == "CANNOT_EVALUATE":
        return DoorReading(sid, interval, UNAVAILABLE, obs, None, sole)
    # F02 / CL-128 (2026-10-08): the gate now DECLARES the case — branch
    # `never` — so the record says what this reader used to infer from a
    # substring. The substring stays for the 893+ rows written before it.
    if rec.get("branch") == "never" or (thr is None
                                        and "MinTRL of inf" in reason):
        # `door_records` persists a non-finite threshold as None and keeps
        # the fact in the reason; the loop writes inf for a holdout Sharpe
        # at or below zero.
        return DoorReading(sid, interval, NEVER, obs, None, sole)
    if obs is None or thr is None:
        return DoorReading(sid, interval, UNAVAILABLE, obs, thr, sole)
    obs, thr = float(obs), float(thr)
    return DoorReading(sid, interval, SUFFICIENT if obs >= thr else SHORT,
                       obs, thr, sole)


def _quantiles(xs: Sequence[float], qs=(0.25, 0.5, 0.75)) -> Optional[list]:
    if not xs:
        return None
    s = sorted(xs)
    return [round(s[int(q * (len(s) - 1))], 3) for q in qs]


@dataclass
class Attribution:
    """The door's failures, by what they ARE and by what could reach them."""

    rows: int = 0
    by_reading: Dict[str, int] = field(default_factory=dict)
    sole_killer: Dict[str, int] = field(default_factory=dict)
    by_interval: Dict[str, dict] = field(default_factory=dict)
    calendar_bands: Dict[str, int] = field(default_factory=dict)
    breadth: Dict[str, dict] = field(default_factory=dict)

    def as_record(self) -> dict:
        return {"rows": self.rows, "by_reading": self.by_reading,
                "sole_killer": self.sole_killer,
                "by_interval": self.by_interval,
                "short_calendar_bands": self.calendar_bands,
                "short_breadth": self.breadth}


def attribute(rows: Iterable[Mapping], *, rhos: Sequence[float]) -> Attribution:
    """Tally every judged row's door reading.

    `rhos` is REQUIRED: the breadth route's reach depends entirely on how
    correlated the pooled bets are, and a default would be a correlation
    nobody measured.
    """
    if not rhos:
        raise SufficiencyAttributionMisuse(
            "state the correlation(s) the breadth route is asked at")
    out = Attribution()
    multiples: Dict[str, List[float]] = {}
    short_cal: List[float] = []
    short_sr: List[float] = []
    for row in rows:
        r = read_row(row)
        out.rows += 1
        out.by_reading[r.reading] = out.by_reading.get(r.reading, 0) + 1
        if r.sole_killer:
            out.sole_killer[r.reading] = out.sole_killer.get(r.reading, 0) + 1
        iv = out.by_interval.setdefault(r.interval, {})
        iv[r.reading] = iv.get(r.reading, 0) + 1
        if r.reading in (SHORT, SUFFICIENT):
            multiples.setdefault(r.interval, []).append(r.calendar_multiple)
        if r.reading == SHORT:
            short_cal.append(r.calendar_multiple)
            short_sr.append(r.sharpe_multiple)
    for interval, xs in multiples.items():
        out.by_interval[interval]["calendar_multiple_q25_q50_q75"] = _quantiles(xs)
    edges = (1.0,) + CALENDAR_BANDS + (math.inf,)
    for lo, hi in zip(edges, edges[1:]):
        key = f"x{lo:g}-x{hi:g}"
        out.calendar_bands[key] = sum(1 for c in short_cal if lo < c <= hi)
    for rho in rhos:
        need = [instruments_for_sharpe_multiple(m, rho) for m in short_sr]
        reach = [n for n in need if n is not None]
        out.breadth[f"rho={rho:g}"] = {
            "reachable": len(reach), "unreachable": len(need) - len(reach),
            "instruments_q25_q50_q75": _quantiles(reach)}
    return out


def load_rows(path: str = STORE, root: str = ".") -> List[dict]:
    """The judged-failure store, one JSON object a line; a torn line (a
    concurrent append) is skipped and COUNTED by the caller as rows - lines."""
    rows = []
    with open(os.path.join(root, path), encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    return rows
