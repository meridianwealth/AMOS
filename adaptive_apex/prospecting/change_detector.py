"""Amber-only change detector on patch yield (P-R14, act 8.6).

**THE GAP, NAMED BEFORE THE BUILD (R3).** P-R14 derives the forgetting
rate from MEASURED rotation frequency — and nothing measures rotations.
A change detector on patch yield is the instrument that counts them, and
the spec rules it AMBER-ONLY: it flags, it never acts. What the system
does in its absence: `derived_discount` defers forever (breakpoints
unmeasured), so the index never forgets, however non-stationary the
patches become.

METHOD: Page-Hinkley on the per-tick yield sequence — the standard
sequential change-point statistic (Page 1954; the D-UCB/SW-UCB literature
P-R14 cites tunes to the breakpoint count this detector supplies).
Parameters a priori, grade E, re-ruled at boundaries: delta 0.005
(drift tolerance), lambda 0.05 (alarm threshold).

AMBER MEANS AMBER: the return value is flags and a breakpoint count for
`derived_discount`. Nothing here moves a level, changes a weight, or
touches the ledger — the detector is a measurement, and acting on it
mid-phase would be the chasing the cadence rules forbid.

DETERMINISM: pure function of the supplied sequence.
"""

from __future__ import annotations

from typing import Mapping, Sequence, Tuple

PH_DELTA = 0.005   #: drift tolerance, a priori, grade E
PH_LAMBDA = 0.05   #: alarm threshold, a priori, grade E


def page_hinkley_flags(yields: Sequence[float]
                       ) -> Tuple[Tuple[int, ...], str]:
    """Indices where the statistic alarms (both directions), plus basis.
    The count feeds `derived_discount(breakpoints=...)` at the boundary."""
    if len(yields) < 2:
        return (), "fewer than 2 observations — no change is detectable"
    flags = []
    mean = yields[0]
    m_pos = m_neg = 0.0
    min_pos, max_neg = 0.0, 0.0
    for i, y in enumerate(yields[1:], 1):
        mean += (y - mean) / (i + 1)
        m_pos += y - mean - PH_DELTA
        m_neg += y - mean + PH_DELTA
        min_pos = min(min_pos, m_pos)
        max_neg = max(max_neg, m_neg)
        if m_pos - min_pos > PH_LAMBDA or max_neg - m_neg > PH_LAMBDA:
            flags.append(i)
            m_pos = m_neg = min_pos = max_neg = 0.0  # restart after alarm
    return tuple(flags), (
        f"Page-Hinkley delta={PH_DELTA} lambda={PH_LAMBDA} (a priori, "
        f"grade E); {len(flags)} alarm(s) over {len(yields)} ticks — "
        "AMBER only: feeds derived_discount's breakpoint count at the "
        "boundary, moves nothing itself (P-R14)")


def breakpoint_counts(yield_history: Mapping[str, Sequence[float]]
                      ) -> Mapping[str, int]:
    """Per-patch alarm counts — the rotation-frequency measurement the
    Garivier-Moulines formulas want."""
    return {patch: len(page_hinkley_flags(list(ys))[0])
            for patch, ys in sorted(yield_history.items())}
