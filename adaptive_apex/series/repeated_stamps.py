"""Rows a vendor serves twice at ONE bar stamp — collapsed or dropped at the write, and recorded
(F319 / CL-1393).

THE GAP. EODHD's intraday endpoint serves some bars twice inside one response: measured 2026-12-11
on the live cache, 66 of the 1h and 15m files carried 483 repeated stamps, 470 with identical values
and 13 with values that differ (`research/R-CL1393-gate/`). The writer published them as served, and
every reader took both rows: a fit counted one interval twice (a zero return at an identical repeat)
or read a jump that never traded (at a differing one), and the 13 disagreements were recorded nowhere.
The reader-side owner of the shape, `series/provenance.verify_spacing`, refuses it (*"Spacing cannot
be measured on a series that is unordered or has duplicates"*); the sweep's path never calls it.

THE RULE, the one `series/fx_candle.py` already applies to the vendor's minutes under Hussain's terms
(ledger addendum 797, `_minute_rows`, its `R_SPLICE` reason and its `SPLICE_PLANT`):
  * an IDENTICAL repeat is one bar served twice: it is kept once, and nothing is lost;
  * a CONFLICTING repeat is two prices claiming one slot: NEITHER is kept. Choosing one would declare
    a truth the vendor itself did not settle (fx_candle plants "keep the last one seen" as the
    defect). The slot becomes a missing bar, a whole-multiple step `verify_spacing` accepts and a
    return across it spans two intervals honestly.
Both are COUNTED, and each conflict is listed with its values, so the vendor's disagreement is on the
record beside the file rather than inside it.

WHY AT THE WRITE AND NEVER AT THE READ. A cache sidecar's `trusted_bars` counts rows of the FILE from
its start, and `trusted_series.trusted_reading` keeps `series[:trusted_bars]` of the series it is
handed. A reader that collapsed rows would hand it a shorter series than the file the count was
declared over, and the open tail bar the count withholds would be kept. At the write the declaration
is computed over the collapsed series, so the file, its count and every reader agree.

ONLY ADJACENT REPEATS. A stamp repeated after a later stamp is a chronology fault, not a repeat, and
`bar_completeness.completeness` already declares such a series wholly untrusted (CL-1267). This module
does not sort, and leaves that shape for that owner to refuse.

DETERMINISM: a pure function of the rows it is given; no clock, no randomness.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Sequence, Tuple

#: The rule's name, written on the sidecar so a file published before it reads as unchecked.
RULE = "repeated-stamps-v1"

#: How many conflicts the sidecar LISTS (all are counted). Chosen a priori to bound a sidecar a
#: pathological response could swell; the live maximum measured 2026-12-11 is 1 per file.
LISTED_CONFLICTS = 20


@dataclass(frozen=True)
class Collapsed:
    bars: Tuple[Tuple[str, float], ...]
    identical: int                       # rows dropped as an exact repeat of the row kept
    conflicting: int                     # stamps whose rows disagreed; every row of each is dropped
    conflicts: Tuple[Tuple[str, Tuple[float, ...]], ...] = field(default=())

    def sidecar_fields(self) -> dict:
        """The record written beside the file, present on every file the rule ran on."""
        return {"repeated_stamps": {
            "rule": RULE,
            "identical_dropped": self.identical,
            "conflicting_stamps": self.conflicting,
            "conflicts": [[s, list(v)] for s, v in self.conflicts[:LISTED_CONFLICTS]],
            "note": ("an identical repeat is kept once; a stamp served with differing values "
                     "keeps neither (fx_candle's conflicting-minute rule, addendum 797); "
                     "F319 / CL-1393")}}


def collapse(series: Sequence[Tuple[str, float]]) -> Collapsed:
    """`series` is (stamp, value) in the vendor's order. Each run of adjacent rows with one stamp
    becomes one row if every value agrees, and no row if any differs."""
    out: List[Tuple[str, float]] = []
    identical = conflicting = 0
    conflicts: List[Tuple[str, Tuple[float, ...]]] = []
    i, n = 0, len(series)
    while i < n:
        j = i
        while j + 1 < n and series[j + 1][0] == series[i][0]:
            j += 1
        run = series[i:j + 1]
        values = tuple(v for _, v in run)
        if all(v == values[0] for v in values):
            out.append(run[0])
            identical += len(run) - 1
        else:
            conflicting += 1
            conflicts.append((run[0][0], values))
        i = j + 1
    return Collapsed(tuple(out), identical, conflicting, tuple(conflicts))
