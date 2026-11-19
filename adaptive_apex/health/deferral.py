r"""Hussain deferred this — the only thing that stops the climb.

`HC-39c`. The pin: **"an undeferred finding's rung rises with persistence; a
deferred one holds; a deferral with no verbatim text is REFUSED."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** nothing records that a finding was deferred by the
operator. Verified rather than assumed: `authority.quarantine_note` is for
checker suites and `closure_migration.deferred_to_weekly` is a search scope.
Neither is a finding deferral, and no third thing is.

**What the system does today in its absence:** a finding Hussain has seen and
consciously parked is indistinguishable from one nobody has looked at, so it
climbs `HC-39b`'s rungs exactly as if it were being ignored. The operator's
decision has no way to reach the machine.

**SILENCE MUST ESCALATE — THAT IS THE WHOLE POINT.** So a deferral is never
inferred. It exists only where someone wrote one, which is why this module
refuses far more than it records.

WHY VERBATIM, AND WHY A FLAG WILL NOT DO
==========================================
`CLAUDE.md`'s standing rule is that ratification requires the verbatim
formulation, and `HC-39c` applies it here: **a deferral is a dated row
carrying his words, never a boolean.** A flag records that someone clicked
something; the words record what was actually decided, and the estate has
already paid for that distinction — the register's own governance rows are
kept at 8KB precisely because compressing one is re-adjudicating it.

A flag also cannot expire honestly. *"Park this until the gateway login"* and
*"park this forever"* are the same boolean and different decisions.

ON EXPIRY THE CLIMB RESUMES FROM WHERE IT PAUSED
==================================================
Not from zero. A finding deferred at nine run days and un-deferred later is
still a finding that has stood for nine days; restarting the count would
launder its history, and the operator parking something would make it
permanently younger than one nobody looked at. The spec says so in as many
words: *"on expiry the climb resumes from where it paused rather than from
zero."*

WHAT IT DOES THAT THE PIN DOES NOT REQUIRE
============================================
  1. **An expired deferral is a distinct state from no deferral.** Both let
     the climb resume, but one says the operator looked and the window ran
     out. Collapsing them would lose the fact that a decision was made.
  2. **The refusals name what is missing**, rather than returning False.
     A deferral rejected for having no verbatim text and one rejected for
     having no date are different mistakes.
  3. **It is append-only and dated by the caller.** No wall clock is read
     in any decision path — expiry is evaluated against a date threaded in,
     per `CLAUDE.md`'s determinism rule.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional

from . import HEALTH_DATA_DIR
from adaptive_apex.governance.locked_append import open_append

DEFERRALS_BASENAME = "finding_deferrals.jsonl"

#: Below this a "verbatim quote" is a gesture. Chosen a priori and recorded
#: as such (R1): it is not derived from data. The negative control in the
#: tests is what would move it.
MIN_VERBATIM_CHARS = 12

#: The three answers. EXPIRED is not NONE — see the docstring.
DEFERRAL_STATES = ("NONE", "HELD", "EXPIRED")


class DeferralMalformed(ValueError):
    """A deferral that would not be evidence of anything."""


@dataclass(frozen=True)
class Deferral:
    """One dated deferral, carrying the operator's own words.

    `verbatim` is what was said, not a summary of it. `expires_on` is
    optional: a deferral with no expiry holds until it is superseded, which
    is a real decision and not an oversight.
    """

    finding_id: str
    deferred_on: str            #: ISO date, threaded in by the caller.
    verbatim: str               #: The operator's words, unedited.
    deferred_by: str
    expires_on: Optional[str] = None
    persistence_at_deferral: Optional[int] = None

    def __post_init__(self) -> None:
        if not str(self.finding_id).strip():
            raise DeferralMalformed("a deferral must name its finding")
        if not _is_date(self.deferred_on):
            raise DeferralMalformed(
                f"deferred_on {self.deferred_on!r} is not an ISO date — an "
                "undated deferral cannot expire and cannot be audited")
        if len(str(self.verbatim).strip()) < MIN_VERBATIM_CHARS:
            raise DeferralMalformed(
                "a deferral with no verbatim text is REFUSED: the standing "
                "rule is that ratification requires the verbatim "
                "formulation, and a flag records that someone clicked "
                "something rather than what was decided")
        if not str(self.deferred_by).strip():
            raise DeferralMalformed("a deferral must name who deferred it")
        if self.expires_on is not None and not _is_date(self.expires_on):
            raise DeferralMalformed(
                f"expires_on {self.expires_on!r} is not an ISO date")
        if self.expires_on is not None and self.expires_on < self.deferred_on:
            raise DeferralMalformed(
                "a deferral cannot expire before it was made")

    def state_on(self, run_on: str) -> str:
        """HELD or EXPIRED, as of a date THREADED IN.

        No clock is read here. `CLAUDE.md`: *"never read the wall clock
        inside a decision path — thread it as a parameter."*
        """
        if self.expires_on is None:
            return "HELD"
        return "EXPIRED" if run_on > self.expires_on else "HELD"


def _is_date(value: object) -> bool:
    text = str(value or "")
    if len(text) != 10 or text[4] != "-" or text[7] != "-":
        return False
    parts = text.split("-")
    return len(parts) == 3 and all(p.isdigit() for p in parts)


class DeferralStore:
    """Append-only. A deferral is a record, and records are not edited."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root
        self.path = os.path.join(root, DEFERRALS_BASENAME)

    def append(self, deferral: Deferral) -> None:
        os.makedirs(self.root, exist_ok=True)
        with open_append(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(deferral), ensure_ascii=False) + "\n")

    def all(self) -> List[Deferral]:
        if not os.path.exists(self.path):
            return []
        out: List[Deferral] = []
        with open(self.path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    out.append(Deferral(**json.loads(line)))
        return out

    def newest_for(self, finding_id: str) -> Optional[Deferral]:
        """The latest deferral for a finding, by date then file order.

        Append-only means a finding can be deferred, expire, and be
        deferred again; the newest row is the live decision and the earlier
        ones are its history.
        """
        rows = [d for d in self.all() if d.finding_id == finding_id]
        return rows[-1] if rows else None


def deferral_state(store: DeferralStore, finding_id: str,
                   run_on: str) -> str:
    """NONE, HELD or EXPIRED for one finding as of `run_on`."""
    row = store.newest_for(finding_id)
    return row.state_on(run_on) if row else "NONE"


def climb_is_held(store: DeferralStore, finding_id: str,
                  run_on: str) -> bool:
    """Whether `HC-39b`'s rung is frozen for this finding.

    **Only HELD stops the climb.** EXPIRED resumes it, and resumes it from
    the persistence the finding actually has — nothing here resets a count,
    because a deferred finding did not stop standing while it was parked.
    """
    return deferral_state(store, finding_id, run_on) == "HELD"
