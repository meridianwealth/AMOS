"""CL-1442 O2'' CANDIDATE (research; the build ports this into
adaptive_apex/series/adjusted_breaks.py): read a vendor ADJUSTED daily series
at its own split records, judge each break against a SECOND reference for the
record's session, and cut, declared, at the newest break no reference refutes.

A BREAK (as O2'): the first bar on or after a record's date moves, from the
bar before, |z| >= NOISE_K, z in the series' own robust sd (MAD x 1.4826 of
log returns) over the SIGMA_BARS bars before it, sd floored at SD_FLOOR.

Each break is then read against, in order:
  K2 INTRADAY (session closes of the cached intraday series, `{date: last
     bar}`), only where |e| >= WITNESS_MIN_LOG, e = -log(ratio) the raw jump
     the split writes, and m the adjusted daily move:
       |m - (m_int - e)| <= WITNESS_TOL * |e|  -> REFUTED: the intraday is raw
          and the daily's move IS the session's move net of the split - a
          genuine return, served;
       |m - m_int| <= WITNESS_TOL * |e|        -> no decision (the intraday
          adjusted and the daily correct, OR both raw: the same numbers);
       neither                                 -> CONFIRMED (K2).
  K1 RATIO: |e| >= NOISE_MIN_LOG and |m - e| <= RESID_K * sd -> CONFIRMED
     (split_adjust's noise rule, conditions 3-4: the raw split left inside).
  K3 VINTAGE: a kept vintage (dated series) that holds the record bar and the
     bar before, with SIGMA_BARS + 1 bars before, reads |z| < NOISE_K there ->
     CONFIRMED (the vendor's own earlier print of the session disagrees).
  otherwise UNREFERENCED: nothing on our side separates a vendor error from a
     genuine move of that size.

The cut is at the newest CONFIRMED break, and - where CUT_UNREFERENCED (the
recommended arm (a)) - the newest UNREFERENCED one too. A REFUTED break is
never cut. Every break, its z, its state and its reference are returned.

Constants: NOISE_K, SIGMA_BARS, RESID_K, NOISE_MIN_LOG, WITNESS_TOL and
WITNESS_MIN_LOG are split_adjust's, ruled under F70; SD_FLOOR 1e-4 chosen a
priori (a flat stretch has sd 0).
"""
import math
import statistics
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

NOISE_K = 8.0
SIGMA_BARS = 60
SD_FLOOR = 1e-4
RESID_K = 2.0
NOISE_MIN_LOG = math.log(1.5)
WITNESS_TOL = 0.25
WITNESS_MIN_LOG = 0.1
CUT_UNREFERENCED = True

CLEAN, CUT = "CLEAN", "CUT"
CONFIRMED, REFUTED, UNREFERENCED = "CONFIRMED", "REFUTED", "UNREFERENCED"


@dataclass(frozen=True)
class Break:
    date: str            # the record's first bar on or after its date
    z: float
    state: str           # CONFIRMED, REFUTED or UNREFERENCED
    by: Optional[str]    # "intraday", "ratio", "vintage" or None


@dataclass(frozen=True)
class BreakReading:
    state: str                               # CLEAN or CUT
    breaks: Tuple[Break, ...] = ()
    unread: Tuple[str, ...] = ()
    served_from: Optional[str] = None
    withheld: int = 0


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
    """(state, by) for one break."""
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
    """`dated`: [(iso date, adjusted value)] ascending. `records`: [(iso
    date, ratio a/b)]. `intraday`: {iso date: the session's last intraday
    close}. `vintages`: kept copies of the same series, each like `dated`."""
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
        state, by = judge(m, sd, -math.log(ratio), dates[i], dates[i - 1], intraday, vintages)
        out.append(Break(dates[i], round(z, 2), state, by))
        if state == CONFIRMED or (state == UNREFERENCED and CUT_UNREFERENCED):
            newest = i if newest is None else max(newest, i)
    if newest is None:
        return BreakReading(CLEAN, tuple(out), tuple(unread))
    return BreakReading(CUT, tuple(out), tuple(unread),
                        served_from=dates[newest], withheld=newest)


def cut(dated: Sequence, reading: BreakReading) -> list:
    """The series served: whole on CLEAN, from `served_from` on CUT."""
    if reading.state != CUT:
        return list(dated)
    return [row for row in dated if str(row[0])[:10] >= reading.served_from]
