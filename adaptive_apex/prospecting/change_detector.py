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


def page_hinkley_flags(yields: Sequence[float], *, lam: float = PH_LAMBDA
                       ) -> Tuple[Tuple[int, ...], str]:
    """Indices where the statistic alarms (both directions), plus basis.
    The count feeds `derived_discount(breakpoints=...)` at the boundary.

    `lam` (F327 / CL-1408, R-CL1408-1 PROVISIONAL): the alarm threshold. The
    default is the shipped a-priori 0.05, unchanged; the learner report
    passes a lambda calibrated on shuffled yields
    (`learner_report.calibrated_lambda`), because at 0.05 the live yields
    alarm on 95 of 102 days (research/R-CL1408-1, step 1)."""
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
        if m_pos - min_pos > lam or max_neg - m_neg > lam:
            flags.append(i)
            m_pos = m_neg = min_pos = max_neg = 0.0  # restart after alarm
    return tuple(flags), (
        f"Page-Hinkley delta={PH_DELTA} lambda={lam:g} ("
        + ("a priori, grade E" if lam == PH_LAMBDA else "supplied by the caller")
        + f"); {len(flags)} alarm(s) over {len(yields)} ticks — "
        "AMBER only: feeds derived_discount's breakpoint count at the "
        "boundary, moves nothing itself (P-R14)")


def breakpoint_counts(yield_history: Mapping[str, Sequence[float]]
                      ) -> Mapping[str, int]:
    """Per-patch alarm counts — the rotation-frequency measurement the
    Garivier-Moulines formulas want."""
    return {patch: len(page_hinkley_flags(list(ys))[0])
            for patch, ys in sorted(yield_history.items())}
