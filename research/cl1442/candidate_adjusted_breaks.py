"""CL-1442 O2' CANDIDATE (research; the build ports this into
adaptive_apex/series/adjusted_breaks.py): read a vendor ADJUSTED daily series
at its own split records, and cut it, declared, at the newest break.

A BREAK: the first bar on or after a record's date moves, from the bar before,
by |z| >= NOISE_K, z in the series' own robust sd (MAD x 1.4826 of log
returns) over the SIGMA_BARS bars before it, sd floored at SD_FLOOR. NOISE_K
and SIGMA_BARS are split_adjust's (ruled under F70); SD_FLOOR is chosen a
priori (a flat stretch has sd 0). A record with fewer than SIGMA_BARS + 1
bars before it is UNREAD (named, never a break).
"""
import math
import statistics
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

NOISE_K = 8.0
SIGMA_BARS = 60
SD_FLOOR = 1e-4

CLEAN, CUT = "CLEAN", "CUT"


@dataclass(frozen=True)
class BreakReading:
    state: str                                   # CLEAN or CUT
    breaks: Tuple[Tuple[str, float], ...] = ()   # (bar date, z)
    unread: Tuple[str, ...] = ()                 # record dates not readable
    served_from: Optional[str] = None            # first bar served, on CUT
    withheld: int = 0                            # bars withheld, on CUT


def read(dated: Sequence[Tuple[str, float]],
         records: Sequence[str]) -> BreakReading:
    """`dated`: [(iso date, adjusted value)], ascending. `records`: the
    vendor's split record dates (iso). Never raises on a value <= 0: such a
    bar is not read across (its return is undefined)."""
    dates = [str(d)[:10] for d, _ in dated]
    px = [float(v) for _, v in dated]
    breaks, unread, newest = [], [], None
    for rd in sorted({str(r)[:10] for r in records}):
        i = next((k for k, d in enumerate(dates) if d >= rd), None)
        if i is None:
            continue                              # after the series: nothing to read
        if i < SIGMA_BARS + 1:
            unread.append(rd)
            continue
        win = [(px[k - 1], px[k]) for k in range(i - SIGMA_BARS, i)]
        if px[i] <= 0 or px[i - 1] <= 0 or any(a <= 0 or b <= 0 for a, b in win):
            unread.append(rd)
            continue
        lr = [math.log(b / a) for a, b in win]
        med = statistics.median(lr)
        sd = max(1.4826 * statistics.median(abs(x - med) for x in lr), SD_FLOOR)
        z = math.log(px[i] / px[i - 1]) / sd
        if abs(z) >= NOISE_K:
            breaks.append((dates[i], round(z, 2)))
            newest = i if newest is None else max(newest, i)
    if newest is None:
        return BreakReading(CLEAN, (), tuple(unread))
    return BreakReading(CUT, tuple(breaks), tuple(unread),
                        served_from=dates[newest], withheld=newest)


def cut(dated: Sequence, reading: BreakReading) -> list:
    """The series served: whole on CLEAN, from `served_from` on CUT."""
    if reading.state != CUT:
        return list(dated)
    return [row for row in dated if str(row[0])[:10] >= reading.served_from]
