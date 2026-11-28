"""T-R19 wired — the singles twin's composition test on the T1 path
(audit edge T3; item 14 S2, 2026-09-18).

THE GAP, NAMED (R3). `testing.composition.composition_test` existed and
nothing called it. The reason is structural and is stated here rather
than hidden: T1 steps a strategy LEG BY LEG with each leg's own single
rule (`t1_paper_run`), and forms the strategy's aggregate as the
equal-weight mean of the legs (R-CL-26). For a multi-instrument M that
aggregate IS the singles basket S(B) — the M paper twin, stepped on M's
OWN cross-sectional signal, has no stepper in the tester. So the two
series the test compares are one series today. What the system did in
the gap's absence: nothing; every admitted strategy is single-legged.

THE MECHANISM. `composition_for` is called for EVERY strategy on the T1
path and returns one of three declared outcomes:
  * single-legged  -> not applicable, T-R19 governs multi-instrument M;
  * multi-legged, M paper path absent -> not applicable WITH the gap
    named (the M stepper), so the day it lands this branch is the wire;
  * multi-legged with an M path -> `composition_test`, matured by the
    same a-priori horizon the g3 seam uses (63 distinct periods), at a
    boundary per the phase calendar, seeded deterministically from the
    strategy id and period end — never a clock. `SharpeDiffMisuse` on
    thin data is RECORDED, not raised through the station.
Demotion is never written here: the verdict is recorded on the period
row; composition change is the research lane (T-R19).
"""

from __future__ import annotations

from typing import Mapping, Optional, Sequence

from adaptive_apex.prospecting.phase_calendar import (
    PHASE_BASIS, is_boundary)
from adaptive_apex.research.sharpe_difference import SharpeDiffMisuse
from adaptive_apex.testing.composition import composition_test
from adaptive_apex.testing.g3_resolution import HORIZON_PERIODS

MATURITY_BASIS = (f"matured = {HORIZON_PERIODS} distinct paper periods, the "
                  "g3 seam's a-priori horizon, UNRULED (M-R1 names no count)")


def seed_for(strategy_id: str, period_end: str) -> int:
    """Deterministic bootstrap seed from the identity of the question."""
    return sum((i + 1) * ord(c) for i, c in enumerate(f"{strategy_id}|{period_end}")) % (2 ** 31)


def composition_for(*, strategy_id: str, n_legs: int,
                    singles_paper_returns: Sequence[float],
                    m_paper_returns: Optional[Sequence[float]],
                    distinct_periods: int, on: str,
                    previous_on: Optional[str]) -> Mapping:
    if n_legs < 2:
        return {"not_applicable": "single-leg strategy: T-R19's singles twin "
                                  "governs multi-instrument M only"}
    if m_paper_returns is None:
        return {"not_applicable": ("multi-leg strategy but the M paper twin "
                                   "has no stepper: T1 steps legs on their "
                                   "single rules, so the aggregate IS S(B). "
                                   "GAP: an M-signal stepper (filed)")}
    matured = distinct_periods >= HORIZON_PERIODS
    boundary = is_boundary(on, previous_on)
    try:
        v = composition_test(strategy_id=strategy_id,
                             m_paper_returns=list(m_paper_returns),
                             singles_paper_returns=list(singles_paper_returns),
                             matured=matured, at_boundary=boundary,
                             seed=seed_for(strategy_id, on))
    except SharpeDiffMisuse as exc:
        return {"decided": False, "demote_to_singles": False, "p_value": None,
                "basis": f"test refused on the data: {exc}"[:200]}
    return {"decided": v.decided, "demote_to_singles": v.demote_to_singles,
            "p_value": v.p_value,
            "basis": f"{v.basis}; {MATURITY_BASIS}; {PHASE_BASIS}"}
