r"""Each ruled opportunity is targeted, or ruled out BY NAME. Never a count.

`M14-22opp` (register G03). The pin: **"the 22 are targeted or ruled out
BY NAME."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** the disposition. The replay works — 811 traces over
18 run days, every one of the 22 traced every night — and it says WHERE
each opportunity was lost. **Nothing says what was DECIDED about it.** So
an opportunity is re-measured nightly, reported as lost at the same stage,
and nobody has to conclude anything.

**What the system does today in its absence:** a count. *"22 ruled
opportunities lost at detection, open 15 nights"* is a number that can be
reported indefinitely without any of the 22 being resolved, which is
exactly what has happened for fifteen nights.

WHAT THE MEASUREMENT CORRECTED IN THE ROW
===========================================
The row says *"22 ruled opportunities lost at DETECTION (absent from the
targeting table)"*. Measured 2026-09-26 on the newest replay:

      15   first lost at DETECTION
       6   first lost at REGIME
       1   first lost at UNIVERSE

**It is fifteen at detection, not twenty-two.** Six get as far as the
regime stage and fail there, and one never enters the universe at all —
three different problems with three different owners, which a single
"lost at detection" framing merges into one.

**That matters for the row's own conclusion.** *"Candidate generation IS
M14's bottleneck"* stands for the fifteen; the regime six are a different
gate and the universe one is an admissions question.

BY NAME, AND WHY A COUNT IS THE FAILURE MODE
==============================================
`undisposed` returns the opportunity IDs, never a number. A count lets the
set stay abstract and reportable; naming forces each one to be targeted or
argued away. **An opportunity with no disposition is OPEN and is listed**,
which is the only state that cannot be quietly carried.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

TARGETED = "TARGETED"
RULED_OUT = "RULED_OUT"
OPEN = "OPEN"
DISPOSITIONS = (TARGETED, RULED_OUT, OPEN)

#: Below this a "reason" is a shrug. Chosen a priori and recorded as such
#: (R1) — the same floor the deferral record uses, for the same reason.
MIN_REASON_CHARS = 12


class DispositionMalformed(ValueError):
    """A ruling-out that does not say anything."""


@dataclass(frozen=True)
class Disposition:
    opportunity_id: str
    state: str
    first_lost: Optional[str]
    reason: str
    decided_on: Optional[str] = None

    def __post_init__(self) -> None:
        if self.state == RULED_OUT:
            if len(self.reason.strip()) < MIN_REASON_CHARS:
                raise DispositionMalformed(
                    f"{self.opportunity_id} is ruled out with no reason. "
                    "Ruling one out is a decision and a decision carries "
                    "its grounds; without them it is indistinguishable "
                    "from dropping it")
            if not self.decided_on:
                raise DispositionMalformed(
                    f"{self.opportunity_id} is ruled out with no date — "
                    "an undated decision cannot be audited or revisited")


def newest_traces(path: str = "data/health/opportunity_traces.jsonl"
                  ) -> List[dict]:
    """The most recent replay only. Older nights are history."""
    p = Path(path)
    if not p.is_file():
        return []
    rows = [json.loads(line) for line in
            p.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        return []
    newest = max(str(r.get("run_on", "")) for r in rows)
    return [r for r in rows if str(r.get("run_on")) == newest]


def lost_at(traces: Iterable[dict]) -> Dict[str, int]:
    """Where each opportunity was first lost. **Per stage, not a total.**

    The row merges three stages into one; this keeps them apart because
    they have three different owners.
    """
    out: Dict[str, int] = {}
    for trace in traces:
        stage = str(trace.get("first_lost") or "unknown")
        out[stage] = out.get(stage, 0) + 1
    return out


def dispose(opportunity_ids: Iterable[str], traces: Sequence[dict],
            decided: Optional[Dict[str, Disposition]] = None
            ) -> List[Disposition]:
    """One disposition per ruled opportunity. **Every one, always.**

    An opportunity with no recorded decision is OPEN — never omitted,
    because an omitted row is how a set stays abstract.
    """
    decided = decided or {}
    by_id = {str(t.get("opportunity_id")): t for t in traces}
    out: List[Disposition] = []
    for oid in sorted(set(opportunity_ids)):
        trace = by_id.get(oid)
        first_lost = str(trace.get("first_lost")) if trace else None
        existing = decided.get(oid)
        if existing is not None:
            out.append(Disposition(oid, existing.state, first_lost,
                                   existing.reason, existing.decided_on))
        else:
            out.append(Disposition(
                oid, OPEN, first_lost,
                f"no decision on record; first lost at "
                f"{first_lost or 'an unrecorded stage'}"))
    return out


def undisposed(dispositions: Sequence[Disposition]) -> List[str]:
    """**The IDs, never a count.** A count lets the set stay abstract."""
    return sorted(d.opportunity_id for d in dispositions
                  if d.state == OPEN)


def disposition_line(dispositions: Sequence[Disposition],
                     stages: Dict[str, int]) -> str:
    counts = {s: sum(1 for d in dispositions if d.state == s)
              for s in DISPOSITIONS}
    open_ids = undisposed(dispositions)
    where = ", ".join(f"{k} {v}" for k, v in sorted(stages.items(),
                                                    key=lambda kv: -kv[1]))
    tail = (f" OPEN, by name: {', '.join(open_ids[:8])}"
            + (f" and {len(open_ids) - 8} more" if len(open_ids) > 8 else "")
            if open_ids else " none open")
    return (f"OPPORTUNITIES (M14-22opp): {counts[TARGETED]} targeted, "
            f"{counts[RULED_OUT]} ruled out, {counts[OPEN]} open. First "
            f"lost at — {where}.{tail}")
