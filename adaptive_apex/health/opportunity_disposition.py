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


def _read_rows(path: str) -> List[dict]:
    p = Path(path)
    if not p.is_file():
        return []
    return [json.loads(line) for line in
            p.read_text(encoding="utf-8").splitlines() if line.strip()]


def nights(rows: Iterable[dict]) -> Dict[str, List[dict]]:
    """Each replay night, **one row per opportunity — the last written**.

    F54 (CL-157): the replay ran twice on 2026-09-09, -10, -11 and -18 and
    appended both runs, so a night read whole counted 134 at detection out
    of 22 opportunities. The last row an opportunity got on a night is that
    night's reading; an earlier one is superseded, never added.
    """
    out: Dict[str, Dict[str, dict]] = {}
    for r in rows:
        out.setdefault(str(r.get("run_on", "")), {})[
            str(r.get("opportunity_id"))] = r
    return {d: list(by_id.values()) for d, by_id in sorted(out.items())}


def newest_traces(path: str = "data/health/opportunity_traces.jsonl"
                  ) -> List[dict]:
    """The most recent replay only, one row per opportunity. Older nights
    are history."""
    by_night = nights(_read_rows(path))
    return by_night[max(by_night)] if by_night else []


def stage_of(trace: dict) -> str:
    """The stage a trace stopped at: where it was first LOST, or —
    marked — where it went UNMEASURED, or ``carried``.

    F54 (CL-157): this used to read ``unknown`` for every unmeasured trace,
    which merges "nobody can tell" with "the record is broken".
    """
    if trace.get("first_lost"):
        return str(trace["first_lost"])
    if trace.get("unmeasured_from"):
        return f"unmeasured:{trace['unmeasured_from']}"
    return "carried"


def lost_at(traces: Iterable[dict]) -> Dict[str, int]:
    """Where each opportunity stopped. **Per stage, not a total.**

    The row merges three stages into one; this keeps them apart because
    they have three different owners. An unmeasured stop is counted under
    its own ``unmeasured:<stage>`` key, never as a loss.
    """
    out: Dict[str, int] = {}
    for trace in traces:
        stage = stage_of(trace)
        out[stage] = out.get(stage, 0) + 1
    return out


def bottleneck(stages: Dict[str, int]) -> Optional[str]:
    """**The conclusion G03 rests on**: the one stage that loses more ruled
    opportunities than any other, or None on a tie or with no loss.

    Unmeasured and carried stops are not losses and never compete. This is
    what a re-read must re-establish when the counts move — the counts
    themselves move nightly at the table's margin (F54 measured 22 of 29
    nights off the old 15/6/1 pin, and 0 of 29 off this conclusion).
    """
    lost = {k: v for k, v in stages.items()
            if not k.startswith("unmeasured:") and k != "carried"}
    if not lost:
        return None
    top = max(lost.values())
    leaders = [k for k, v in lost.items() if v == top]
    return leaders[0] if len(leaders) == 1 else None


def _position(stage: str) -> int:
    """Pipeline position of a stop: a loss at stage S and an unmeasured
    stop from S sit at the same place — both passed everything before S.
    So an old row convicting regime and a new row unmeasured from regime
    is not a move."""
    from .opportunity_replay import STAGES
    if stage == "carried":
        return len(STAGES)
    return STAGES.index(stage.split(":", 1)[-1])


#: The conclusion register row G03 rests on — *"candidate generation IS
#: M14's bottleneck"*, ledger addendum 427 §2. PRIMARY SOURCE: that row and
#: that addendum. The nightly replay re-reads it against ``bottleneck``;
#: when they differ the row is wrong and a work order says so.
G03_BOTTLENECK = "detection"

#: A move SETTLES when the new stop has held this many consecutive replay
#: nights. CHOSEN A PRIORI (R1): the fix loop's three-run-day close rule
#: (H38a, FIX_DRILL.md), reused so one persistence rule governs the estate.
#: Tested, not assumed: scripts/mc_f54_opportunity_stage.py measures it on
#: the real 29-night history and on churned worlds.
SETTLE_NIGHTS = 3

FORWARD = "FORWARD"     #: now stops LATER in the pipeline — it got further.
BACKWARD = "BACKWARD"   #: now stops EARLIER — the pipeline lost ground.


@dataclass(frozen=True)
class Move:
    """One opportunity whose stop changed between two replay nights."""
    opportunity_id: str
    was: str
    now: str
    direction: str
    since: str          #: the first night at the new stop.
    held: int           #: consecutive nights at the new stop, to date.


def stage_moves(by_night: Dict[str, List[dict]]) -> List[Move]:
    """**By name**, every opportunity whose stop on the newest night
    differs from the stop it held before its current run began.

    Read, not alarmed: each is listed with its direction and how many
    nights it has held. The tripwire this replaces (a pinned 15/6/1 on a
    store that moves nightly) failed on 22 of 29 nights, was filed as a
    known failure, and so the one move that mattered — two assets falling
    out of the targeting table when its K went 120 -> 82 on 2026-10-05 —
    was never read.
    """
    days = sorted(by_night)
    if len(days) < 2:
        return []
    seq: Dict[str, List[str]] = {}
    for d in days:
        for t in by_night[d]:
            seq.setdefault(str(t.get("opportunity_id")), []).append(
                (d, stage_of(t)))
    out: List[Move] = []
    newest = days[-1]
    for oid, hist in sorted(seq.items()):
        if hist[-1][0] != newest:
            continue
        now = hist[-1][1]
        held = 0
        for _, s in reversed(hist):
            if _position(s) != _position(now):
                break
            held += 1
        if held == len(hist):
            continue
        prior = hist[-held - 1][1]
        direction = (FORWARD if _position(now) > _position(prior)
                     else BACKWARD)
        out.append(Move(oid, prior, now, direction,
                        hist[-held][0], held))
    return out


def settled_backward(moves: Sequence[Move]) -> List[Move]:
    """The moves to ACT on: lost ground that has held exactly
    SETTLE_NIGHTS nights — once per move, on the night it settles, not
    every night after (the blank-field record's raise-on-JOIN posture)."""
    return [m for m in moves
            if m.direction == BACKWARD and m.held == SETTLE_NIGHTS]


def moves_line(moves: Sequence[Move]) -> str:
    if not moves:
        return "no opportunity changed stop since its last run"
    return "; ".join(
        f"{m.opportunity_id} {m.was}->{m.now} ({m.direction}, "
        f"{m.held} night{'s' if m.held != 1 else ''} since {m.since})"
        for m in moves)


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
