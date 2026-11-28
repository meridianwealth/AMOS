"""§46.7 sizing for the S023 breadth thrust — one implementation, two callers.

WHY THIS IS A MODULE AND NOT A SCRIPT-LOCAL FUNCTION
-----------------------------------------------------
`scripts/size_ground_truth_operating_point.py` and
`tests/test_46_7_not_satisfiable.py` both need the same thrust count and the
same reachability classification. Two copies of one calculation is the defect
(R-002) this programme exists to close, and a test that reimplements the thing
it is checking proves nothing.

Note that `alpha/breadth_thrust_v1.py` already holds a DIFFERENT detector: a
stateful per-forecast trigger. This one is a historical re-arming scan over a
whole series. They are not duplicates and neither should be rewritten to serve
the other's purpose.

WHAT THIS COMPUTES, AND WHAT IT MUST NEVER COMPUTE
---------------------------------------------------
Firing counts and reachability against §46.7's 300 floor. **No precision and no
recall**, here or anywhere in the package, until the four remaining §46.7
parameters are registered. `tests/test_46_7_not_satisfiable.py` enforces that.
"""

from __future__ import annotations

import csv
import io
import math
from pathlib import Path

#: §46.7's floor, read as an EFFECTIVE count. Ruled by Hussain, 2026-08-09;
#: ratified in MILESTONE_LEDGER.md addendum 41.
FLOOR = 300

#: The measured ICC bracket. Provenance: derived from data — addendum 39's
#: one-way ANOVA over 33 tickers, 2,935 daily bars, across three horizons and
#: three labelling rules. Min 0.092 (21-bar, ret>12%); max 0.484 (21-bar,
#: continuous). The 33 are all large caps and so if anything OVERSTATE ICC,
#: which understates the shortfall reported here.
ICC_MIN = 0.092
ICC_MAX = 0.484

#: The model's registered default horizon, continuous labelling. Reported as a
#: third reference point because it is the one a reader will assume.
ICC_DEFAULT_HORIZON = 0.176

#: The registered §28 operating point.
REGISTERED_POINT = (0.40, 0.615, 10)

#: The grid addendum 37 sized. Kept here so the script and the test sweep the
#: same points rather than two hand-maintained lists.
GRID_LOWER = (0.40, 0.45, 0.50)
GRID_UPPER = (0.615, 0.58, 0.55, 0.52, 0.50)
GRID_WINDOW = (10, 15, 20)

_DEFAULT_SERIES = (Path("data") / "backtests" / "s023"
                   / "sp500_breadth_daily.csv")


def load_series(path=None, root=None) -> tuple:
    """Return (ema, dates) from the S023 breadth series.

    Raises rather than returning empty: a sizing run against no data would
    report every point as unreachable, which reads exactly like the finding.
    """
    root = Path(root) if root is not None else Path.cwd()
    path = Path(path) if path is not None else root / _DEFAULT_SERIES
    if not path.exists():
        raise FileNotFoundError(
            f"breadth series not found at {path} — sizing cannot run, and an "
            "empty result would be indistinguishable from the finding")
    rows = list(csv.DictReader(io.open(path, encoding="utf-8")))
    return ([float(r["ratio_ema10"]) for r in rows],
            [r["date"] for r in rows])


def thrusts(ema, dates, lower: float, upper: float, window: int) -> list:
    """Each firing: EMA below `lower`, then above `upper` within `window` bars.

    Non-overlapping and re-arming — once a thrust fires the search restarts
    after it, so one move is one prediction rather than several. Addendum 39
    reconciled this rule against addendum 37's published table and matched
    exactly on all five cells; raw firing bars are a different, larger number.
    """
    out, i, n = [], 0, len(ema)
    while i < n:
        if ema[i] < lower:
            for j in range(i + 1, min(i + 1 + window, n)):
                if ema[j] > upper:
                    out.append(dates[j])
                    i = j
                    break
        i += 1
    return out


def effective_n(events: int, universe: int, icc: float) -> float:
    """§46.2's deflation, applied to §46.7's count per the 2026-08-09 ruling."""
    nominal = events * universe
    return nominal / (1.0 + (universe - 1) * icc)


def universe_needed(events: int, icc: float, floor: int = FLOOR):
    """Smallest universe reaching `floor` effective positives, or None.

    None means UNREACHABLE: the ceiling `events/icc` sits below the floor, and
    no universe of any size gets there. That is the whole finding, so it is
    returned as a distinct value rather than as a large number.
    """
    denominator = events - floor * icc
    if denominator <= 0:
        return None
    return math.ceil(floor * (1.0 - icc) / denominator)


def classify(events: int, floor: int = FLOOR) -> str:
    """UNREACHABLE | CONTINGENT | REACHABLE, against the measured ICC bracket.

    CONTINGENT is the interesting one: reachable at the best measured ICC and
    not at the worst, so whether it works depends on the labelling rule and
    horizon — both blank brackets. Picking them to make a point viable is
    selecting the operating point after observing results, which §46.7 forbids.
    """
    if universe_needed(events, ICC_MIN, floor) is None:
        return "UNREACHABLE"
    if universe_needed(events, ICC_MAX, floor) is None:
        return "CONTINGENT"
    return "REACHABLE"


def size_grid(ema, dates) -> list:
    """One row per grid point: (lower, upper, window, events, classification)."""
    out = []
    for lower in GRID_LOWER:
        for upper in GRID_UPPER:
            for window in GRID_WINDOW:
                events = len(thrusts(ema, dates, lower, upper, window))
                out.append((lower, upper, window, events, classify(events)))
    return out
