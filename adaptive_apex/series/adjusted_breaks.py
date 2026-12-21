"""A vendor ADJUSTED daily series read at its own split records: where the
vendor left a split's jump inside the series it calls adjusted, the history
before the break is withheld, and the reading says so.

F70 / CL-1442, built PROVISIONAL on R-CL1442-1 recommendation (a), O2''(a)
(research/R-CL1442-1-adjusted-split-break.md, READY; pre-registration 4 at
858d19dc, results 88ad8f68, both seeds GREEN). Until Hussain rules it, this
is a self-resolved reading, recorded as PROVISIONAL in the ledger addendum.

THE GAP (R3), NAMED BEFORE THE BUILD
====================================
CL-1442: *"a cached `.US` daily"* adjusted series can carry the split it is
adjusted for. EODHD served TECH.US before 2022-11-30 at x16 (its 4:1 split,
written twice), in the adjusted close AND the raw close; our writers pass the
vendor through. 32 adjusted files carried breaks of 8 robust sd or more at a
split record's bar (the note's step 1). In this gap's absence
`market_data.split_adjustment` returns None for a daily series read on the
adjusted close ("adjusted by definition ... Never touched", seed 739539), so
every such break reached every reader as a genuine one-day return (TECH.US:
-75%), and the intraday split witness (`split_records.adjusted_daily_witness`)
judged an intraday record against the broken daily.

WHAT THIS DOES
==============
`read(dated, records, intraday, vintages)`: a BREAK is the first bar on or
after a record's date that moves, from the bar before, |z| >= NOISE_K, z in
the series' own robust sd (MAD x 1.4826 of log returns) over the SIGMA_BARS
bars before it, the sd floored at SD_FLOOR. Each break is read against a
SECOND reference for the record's own session, in order:

  K2 INTRADAY, the cached intraday series' session closes, only where
     |e| >= WITNESS_MIN_LOG (e = -log(ratio), the raw jump the split writes;
     m = the adjusted daily move; m_int = the intraday move):
       |m - (m_int - e)| <= WITNESS_TOL * |e|  -> REFUTED: the intraday is
          raw and the daily's move IS the session's move net of the split,
          a genuine return, served;
       |m - m_int| <= WITNESS_TOL * |e|        -> no decision (same numbers
          whether both are adjusted or both raw);
       neither                                 -> CONFIRMED.
     This is `split_adjust.read_record`'s witness pair read the other way
     round: there the adjusted daily decides the INTRADAY's state, here the
     intraday decides the DAILY's. One pair, two readings, the same two
     constants (WITNESS_TOL, WITNESS_MIN_LOG), imported, never copied.
  K1 RATIO: |e| >= NOISE_MIN_LOG and |m - e| <= RESID_K * sd -> CONFIRMED
     (split_adjust's noise rule: the raw split left inside).
  K3 VINTAGE: a kept vintage holding the record's bar and the bar before,
     with SIGMA_BARS + 1 bars before, that reads |z| < NOISE_K -> CONFIRMED
     (the vendor's own earlier print of the session disagrees).
  otherwise UNREFERENCED.

The series is CUT at the newest CONFIRMED or UNREFERENCED break (arm (a),
CUT_UNREFERENCED): served from that bar on, with every break, its z, its state
and its reference returned. A REFUTED break is never cut. A bar that is not a
record's bar is never read, so a genuine move on any other day is never cut;
on a split day the cost of a false cut is withheld history, never a false
return.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE: it reads EVERY record of EVERY
adjusted equity series a covered reader serves (32 files on the store, not the
one TECH file the row names), it guards the intraday split WITNESS as well as
the series, and it states what it withheld.

STATED LIMITS (the note's sections 7, 10 and 13; each carried, none fixed)
=========================================================================
* A misdated record is not read a bar away; a rescale at a date with no
  record is not read; a split under 8 sd of its series (1.1 at sd 0.02) is
  not a break by this reading.
* K2 reads only where an intraday series holds both sessions (from October
  2020 for most `.US` symbols).
* K1 and K3 cannot confirm a break on a session that genuinely moved 8 robust
  sd or more: the correct print of that session is itself beyond the line,
  so the break is UNREFERENCED and arm (a) cuts it at the record's bar
  (pre-registration 2's C6, section 12).
* A raw split one bar after the record's date is a stated miss (section 7).
* The cut is SERVED only with CUT_SERVED on (OFF until the S5 criterion is
  ruled under section 46.3); until then the reading declares, never cuts.
* The 30 modules and scripts that read the `_ohlcv.csv` adjusted column
  directly are NOT reached: an owed census (pre-mortem (d)), not claimed.

Constants: NOISE_K, SIGMA_BARS, RESID_K, NOISE_MIN_LOG, WITNESS_TOL and
WITNESS_MIN_LOG are `series/split_adjust`'s, ruled under F70, imported here.
SD_FLOOR = 1e-4 is chosen a priori (a flat stretch has sd 0; the note's
step 3). CUT_UNREFERENCED = True is recommendation (a), PROVISIONAL.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

from adaptive_apex.series.split_adjust import (NOISE_K, NOISE_MIN_LOG, RESID_K,
                                               SIGMA_BARS, WITNESS_MIN_LOG,
                                               WITNESS_TOL)

#: chosen a priori: the robust sd's floor, so a flat stretch (sd 0) does not
#: turn any move into an infinite z (R-CL1442-1 step 3).
SD_FLOOR = 1e-4
#: R-CL1442-1 recommendation (a), PROVISIONAL: an UNREFERENCED break is cut
#: too. (b) would serve it, declared.
CUT_UNREFERENCED = True
#: PROVISIONAL switch, OFF: whether a covered reader SERVES the cut. OFF
#: because serving it turns `scripts/mc_f70_data_acts.py` S5 RED (its clause
#: "a .US DAILY series ... is never touched", asserted as byte-identity, which
#: a cut is not although no ratio is applied). Changing that criterion is
#: ARCH-06 section 46.3's route with its own ruling, never this build's act
#: (R3). While OFF the breaks are read and DECLARED (`adjusted_source`'s
#: record) and every series is served as read.
CUT_SERVED = False

CLEAN, CUT = "CLEAN", "CUT"
CONFIRMED, REFUTED, UNREFERENCED = "CONFIRMED", "REFUTED", "UNREFERENCED"


@dataclass(frozen=True)
class Break:
    date: str            # the record's first bar on or after its date
    z: float
    state: str           # CONFIRMED, REFUTED or UNREFERENCED
    by: Optional[str]    # "intraday", "ratio", "vintage" or None

    def as_dict(self) -> dict:
        return {"date": self.date, "z": self.z, "state": self.state, "by": self.by}


@dataclass(frozen=True)
class BreakReading:
    state: str                               # CLEAN or CUT
    breaks: Tuple[Break, ...] = ()
    unread: Tuple[str, ...] = ()             # record dates too early to read
    served_from: Optional[str] = None        # the first bar served, on CUT
    withheld: int = 0                        # bars withheld, on CUT

    def as_record(self) -> dict:
        return {"state": self.state, "served_from": self.served_from,
                "withheld": self.withheld,
                "breaks": [b.as_dict() for b in self.breaks],
                "unread": list(self.unread)}


def _z(px, i):
    win = [(px[k - 1], px[k]) for k in range(i - SIGMA_BARS, i)]
    if px[i] <= 0 or px[i - 1] <= 0 or any(a <= 0 or b <= 0 for a, b in win):
        return None
    lr = [math.log(b / a) for a, b in win]
    med = statistics.median(lr)
    sd = max(1.4826 * statistics.median(abs(x - med) for x in lr), SD_FLOOR)
    return math.log(px[i] / px[i - 1]), sd


def _vintage_quiet(v, d, prev):
    dates = [str(x)[:10] for x, _ in v]
    px = [float(y) for _, y in v]
    j = next((k for k, x in enumerate(dates) if x >= d), None)
    if j is None or j < SIGMA_BARS + 1 or dates[j] != d or dates[j - 1] != prev:
        return None
    r = _z(px, j)
    if r is None:
        return None
    return abs(r[0] / r[1]) < NOISE_K


def judge(m, sd, e, d, prev, intraday, vintages):
    """(state, by) for one break: K2, then K1, then K3, else UNREFERENCED."""
    if intraday and abs(e) >= WITNESS_MIN_LOG and d in intraday and prev in intraday:
        a, b = intraday[prev], intraday[d]
        if a > 0 and b > 0:
            mi = math.log(b / a)
            tol = WITNESS_TOL * abs(e)
            if abs(m - (mi - e)) <= tol:
                return REFUTED, "intraday"
            if abs(m - mi) > tol:
                return CONFIRMED, "intraday"
    if abs(e) >= NOISE_MIN_LOG and abs(m - e) <= RESID_K * sd:
        return CONFIRMED, "ratio"
    for v in vintages or ():
        if _vintage_quiet(v, d, prev):
            return CONFIRMED, "vintage"
    return UNREFERENCED, None


def read(dated: Sequence[Tuple[str, float]],
         records: Sequence[Tuple[str, float]],
         intraday: Optional[Mapping[str, float]] = None,
         vintages: Sequence[Sequence[Tuple[str, float]]] = ()) -> BreakReading:
    """`dated`: [(iso date, adjusted value)] ascending. `records`: [(iso date,
    ratio new/old)]. `intraday`: {iso date: the session's last intraday close}.
    `vintages`: kept copies of the same series, each like `dated`. Pure."""
    dates = [str(d)[:10] for d, _ in dated]
    px = [float(v) for _, v in dated]
    per_bar = {}
    for rd, ratio in records:
        per_bar.setdefault(str(rd)[:10], ratio)
    out, unread, newest = [], [], None
    for rd in sorted(per_bar):
        ratio = per_bar[rd]
        i = next((k for k, d in enumerate(dates) if d >= rd), None)
        if i is None:
            continue
        if i < SIGMA_BARS + 1 or not ratio or ratio <= 0:
            unread.append(rd)
            continue
        r = _z(px, i)
        if r is None:
            unread.append(rd)
            continue
        m, sd = r
        z = m / sd
        if abs(z) < NOISE_K:
            continue
        state, by = judge(m, sd, -math.log(ratio), dates[i], dates[i - 1],
                          intraday, vintages)
        out.append(Break(dates[i], round(z, 2), state, by))
        if state == CONFIRMED or (state == UNREFERENCED and CUT_UNREFERENCED):
            newest = i if newest is None else max(newest, i)
    if newest is None:
        return BreakReading(CLEAN, tuple(out), tuple(unread))
    return BreakReading(CUT, tuple(out), tuple(unread),
                        served_from=dates[newest], withheld=newest)


def cut(dated: Sequence, reading: BreakReading) -> list:
    """The series served: whole on CLEAN, from `served_from` on CUT. Rows are
    returned as they came (any shape whose first item is the date)."""
    if reading.state != CUT:
        return list(dated)
    return [row for row in dated if str(row[0])[:10] >= reading.served_from]
