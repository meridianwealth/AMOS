"""Does an open ruling block a BUILD claim, or does it wait on that build? (F91 / CL-639)

**THE GAP, NAMED BEFORE THE BUILD (R3).** `tools/fold_claim.py` refused a claim
for every cluster with an open row in the rulings sitting
(`tools/fold_clusters.py` `ruling_blocked`). The sitting holds a row ruled IN
PART exactly as it holds an unruled one (`alerts/rulings.ruling_cell` reads a
RULED disposition that says part is still open as OWED, which is right for HIS
queue). So a row whose ruling was given, and whose one open part Hussain will
set FROM A MEASUREMENT THE CLUSTER'S OWN BUILD MAKES, blocked the build that
makes the measurement. CL-616 (vault 1686501): *"RULED (ledger addendum 1122):
'recommendation taken'; the qualification bar for judgement roles still open
(Hussain sets it on the 30-case requalification ...)"* — F149's claim was
refused twice and Hussain typed `--no-ruling-check` by hand; the override is
his by ruling (addendum 1133), so the block itself must not be circular.

**WHAT THIS DOES.** `read_block` reads one blocking row's `Needs a ruling` cell
and returns BLOCKS or DEFERRED_TO_BUILD. DEFERRED_TO_BUILD only when ALL hold:

  1. the cell reads OWED by the sitting's own reader (it stays on his queue:
     nothing here changes what he is asked, or when);
  2. its NEWEST dated disposition says RULED (on its own words, his quotation
     masked — CL-313) and cites an addendum the ledger holds (the vault is
     narrative; `rulings._fault_log_items`' own rule);
  3. EVERY clause of that disposition that leaves something open carries, in
     the same clause, BOTH a deferral to him later (`ruling_record._DEFERRED`,
     the estate's one reading of "set by him after", CL-500, or the active
     form "Hussain sets it on/after the ...") AND a measurement noun
     (`_MEASUREMENT`) — a deferral to a sitting, a date or a person is not a
     measurement the build makes, and stays BLOCKS.

Anything else is BLOCKS: an unruled row, a part ruled with another part a
separate decision (CL-48's links, CL-521's question (ii), CL-45's merge line),
a missing or unreadable cell, an uncited ruling. The failure direction is the
status quo — a false BLOCKS is the old refusal, never a new permission.

**WHAT IT DOES NOT DO.** It does not let the build SET the open part: the
claim tool prints the clause and the ledger row records it, and the drill's
HALT classes (a new number in a decision path) are unchanged. It does not read
prose that never says the open part waits on a measurement (CL-45's
"option (D) is the step" did not): such a deferral must be RECORDED in the
grammar above — `tools/record_ruling.py --still-open "the X still open, set by
him after <the measurement>"` writes exactly that. It does not split a
cluster's ruling-free rows from its blocked ones (Q1 of
`research/R-WAVE-CLAIMS.md`, left to Hussain and not taken here). No clock is
read.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Optional

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import ruling_record as RR

BLOCKS = "BLOCKS"
DEFERRED_TO_BUILD = "DEFERRED_TO_BUILD"

#: the active form of a deferral: "Hussain sets it on the 30-case requalification"
_SETS_LATER = re.compile(
    r"\b(?:he|hussain)\s+(?:sets?|decides?|rules?|chooses?|names?|fixes)\s+"
    r"(?:it|them|this|these|the\s+\w+(?:\s+\w+)?)\s+(?:on|after|from|once)\b", re.I)
#: what a build MAKES that a deferred part can wait on (chosen a priori from the
#: estate's own vocabulary; measured on every partly ruled cell in the vault's
#: history, research/R-CL639-CL640-claim-route.md section 4)
_MEASUREMENT = re.compile(
    r"\b(?:measure\w*|requalification|re-?qualif\w*|runs?|replays?|results?|reading|"
    r"readings|sweep|pilot|simulation|monte\s+carlo|figures?|counts?)\b", re.I)
_ADDENDUM = re.compile(r"\baddend(?:um|a)\s+(\d+)", re.I)


@dataclass(frozen=True)
class Reading:
    row: str
    verdict: str          # BLOCKS | DEFERRED_TO_BUILD
    clause: str           # the open clause deferred to the build, or why it blocks


def _newest_ruled(cell: str) -> Optional[str]:
    live = re.sub(r"[*`_]+", "", RL._STRUCK.sub(" ", cell or "")).strip()
    segs = RL._DISPOSITION.split(live)[1:]
    for seg in reversed(segs):
        own = RL._QUOTED.sub('"…"', seg)
        if RL._PROVISIONAL_WORD.search(own):
            return None                      # a provisional speaks first: not a ruling given
        if RL._RULED_WORD.search(own):
            return own
    return None


def read_block(row: str, cell: Optional[str], held: Optional[Iterable[int]]) -> Reading:
    """BLOCKS or DEFERRED_TO_BUILD for one blocking row — see the module docstring."""
    if not cell or not cell.strip():
        return Reading(row, BLOCKS, "no Needs-a-ruling cell could be read")
    cls, clause = RL.ruling_cell(cell)
    if cls != RL.OWED:
        return Reading(row, BLOCKS, f"the sitting reads it {cls}: {clause}")
    own = _newest_ruled(cell)
    if own is None:
        return Reading(row, BLOCKS, "no ruling given yet: " + clause)
    cited = {int(n) for n in _ADDENDUM.findall(own)}
    if not held or not (cited & set(held)):
        return Reading(row, BLOCKS, "the ruling cites no addendum the ledger holds: " + clause)
    open_parts = [c.strip() for c in re.split(r";", own) if RL._STILL_OPEN.search(c)]
    if not open_parts:
        return Reading(row, BLOCKS, "no open part could be located: " + clause)
    for c in open_parts:
        deferred = RR._DEFERRED.search(c) or _SETS_LATER.search(c)
        if not (deferred and _MEASUREMENT.search(c)):
            return Reading(row, BLOCKS, "an open part does not wait on a measurement: "
                           + RL.clean(c, 200))
    return Reading(row, DEFERRED_TO_BUILD, RL.clean("; ".join(open_parts), 300))
