"""Cadence: light nightly, heavy weekly, the 1/7 rotation. Build step 8.

H11 (revised by simulation): tier by CHECK COST, never by lens — every
checker runs a light probe nightly and its heavy suite weekly; no lens is
ever entirely weekly (tiering by lens cost 7x in undetected-fault damage;
checkersim.py, reproduced 2026-09-04: 3.2 days / cost 65 vs 0.6 / 9).

H29 rotation: each night a random SEVENTH of components ALSO gets its heavy
suite, so no component goes more than ~7 days without a heavy look and an
evasive fault cannot time the schedule (checker_v6_ext.py: damage 69 -> 46,
detection 3.4 -> 2.2 days; reproduced 2026-09-04). The share is re-ruled
from the measured evasive-fault rate.

DETERMINISM: the rotation is a seeded permutation of the component list
keyed by (iso_week, weekday) — threaded in by the caller, never read from a
clock here. Seeding by calendar cell rather than a global counter means a
re-run of the same night selects the same seventh (reproducible), while
consecutive nights differ (unpredictable to a fault that cannot see the
seed).
"""

from __future__ import annotations

import hashlib
from typing import Iterable, List, Sequence, Tuple

#: H29's stated share: a random 1/7 nightly. Re-ruled from measurement.
ROTATION_DENOMINATOR = 7


def rotation_for_night(components: Sequence[int], iso_week: int,
                       weekday: int, salt: str = "amos-h29") -> List[int]:
    """The seventh of components that ALSO gets heavy checks tonight."""
    if not components:
        return []
    key = f"{salt}:{iso_week}:{weekday}".encode()
    seed = int.from_bytes(hashlib.sha256(key).digest()[:8], "big")
    # Deterministic Fisher-Yates on a copy, stdlib-free of global state.
    xs = list(components)
    s = seed
    for i in range(len(xs) - 1, 0, -1):
        s = (s * 6364136223846793005 + 1442695040888963407) % (1 << 64)
        j = s % (i + 1)
        xs[i], xs[j] = xs[j], xs[i]
    take = max(1, len(xs) // ROTATION_DENOMINATOR)
    return sorted(xs[:take])


def plan_night(components: Sequence[int], iso_week: int, weekday: int,
               ) -> List[Tuple[int, str]]:
    """(component, tier) for one night: every component light; the
    rotation seventh heavy as well; and on the weekly boundary (weekday 6)
    every component heavy — the weekly suite."""
    rotated = set(rotation_for_night(components, iso_week, weekday))
    plan: List[Tuple[int, str]] = []
    for c in components:
        plan.append((c, "light"))
        if weekday == 6 or c in rotated:
            plan.append((c, "heavy"))
    return plan


def calendar_cell(run_on: str) -> Tuple[int, int]:
    """(iso_week, weekday_idx 0..6) for an ISO date — the rotation's seed
    cell and the weekly-tier trigger. Pure; the date is threaded in."""
    import datetime as _dt
    iso = _dt.date.fromisoformat(run_on).isocalendar()
    return iso[1], iso[2] - 1     # Mon=0 .. Sun=6


def is_weekly_boundary(run_on: str) -> bool:
    """The heavy-weekly tier runs on the week's last day (Sunday —
    weekday_idx 6, matching plan_night's weekly day)."""
    return calendar_cell(run_on)[1] == 6


def max_days_without_heavy(components: Sequence[int], iso_week: int,
                           horizon_days: int = 14) -> int:
    """Diagnostic: the worst gap any component would experience under the
    plan across a horizon. Used by the self-test to verify H29's ~7-day
    bound rather than assert it."""
    worst = 0
    for c in components:
        last = -1
        gap = 0
        for d in range(horizon_days):
            wk = iso_week + d // 7
            wd = d % 7
            heavy = wd == 6 or c in set(
                rotation_for_night(components, wk, wd))
            if heavy:
                last = d
            else:
                gap = max(gap, d - last if last >= 0 else d + 1)
        worst = max(worst, gap)
    return worst
