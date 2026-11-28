"""The phase calendar — the ONE place a "phase boundary" is decided.

THE GAP, NAMED (R3, item 14 S2, 2026-09-18). Five ruled mechanisms are
gated on "at a phase boundary" — P-R39 bucket vindication, P-R40 passing
vindication, the return router's `apply_at_boundary`, T-R19's composition
test, and the frontier's starvation guard — and NOTHING in the estate
knew what a boundary was: no runner carried a phase id, no store recorded
when a phase began. Every one of those edges was therefore unreachable by
construction, whatever its inputs. What the system did in the gap's
absence: nothing, silently, forever.

THE MECHANISM. A phase is a calendar quarter. This is CHOSEN A PRIORI and
UNRULED: it matches the two quarterly cadences the estate already carries
— `scripts/run_prospecting.py` sets every PASS verdict's `valid_until` to
the next quarter end, and ARCH-06 §41 names the quarterly rebalance
boundary — so the fabric's boundary acts land on the same date its own
verdicts expire. A boundary is the first tick whose phase differs from
the previous tick's phase. Both dates are THREADED; no clock is read.

What this does that no check requires: it gives every boundary-gated
mechanism the same answer to "is it a boundary?", so two of them cannot
disagree about which phase it is.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: Basis carried onto every record that cites a phase.
PHASE_BASIS = ("phase = calendar quarter; chosen a priori, UNRULED — matches "
               "run_prospecting's quarterly valid_until and the §41 "
               "rebalance boundary")


class PhaseMisuse(Exception):
    """A date that is not an ISO date cannot place a phase."""


def _ym(on: str):
    if not isinstance(on, str) or len(on) < 7 or on[4] != "-":
        raise PhaseMisuse(f"{on!r} is not an ISO date")
    return int(on[:4]), int(on[5:7])


def phase_of(on: str) -> str:
    """'2026-Q3' for any date in July–September 2026."""
    y, m = _ym(on)
    return f"{y}-Q{(m - 1) // 3 + 1}"


def phase_started_on(on: str) -> str:
    """The first day of the phase `on` sits in."""
    y, m = _ym(on)
    return f"{y}-{((m - 1) // 3) * 3 + 1:02d}-01"


def is_boundary(on: str, previous_on: Optional[str]) -> bool:
    """True when `on` is the first tick of a new phase. A first-ever tick
    (no previous) is NOT a boundary: nothing precedes it to close."""
    if previous_on is None:
        return False
    return phase_of(previous_on) != phase_of(on)


def previous_tick_on(progress_path, *, before: str,
                     key: str = "cycle_on",
                     require: Optional[str] = "full_tick") -> Optional[str]:
    """The newest recorded tick date strictly before `before`, from a loop's
    own progress ledger. `require` names a truthy field a row must carry to
    count (the fabric's `full_tick`); None counts every row."""
    p = Path(progress_path)
    if not p.exists():
        return None
    best: Optional[str] = None
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if require and not row.get(require):
            continue
        on = row.get(key)
        if isinstance(on, str) and on < before and (best is None or on > best):
            best = on
    return best
