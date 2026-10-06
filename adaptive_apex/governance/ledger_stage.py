r"""May this working-tree ledger be committed WHOLE? — F21 / CL-103.

THE GAP, NAMED BEFORE THE BUILD (R3)
=====================================
**What is missing:** a mechanical proof that committing `MILESTONE_LEDGER.md`
loses nothing HEAD holds and carries nothing nobody can see. **What the
system did in its absence:** `tools/fold_pending/stage_slice.py` staged a
SYNTHESISED ledger — HEAD plus the caller's own addendum — so every addendum
another session had appended to the working tree and not yet committed was
left out of the commit, and out of every later one. Measured 2026-10-05 (the
fault row): HEAD 509 headings, working tree 520; eleven addenda existed only
on disk for three days, three of them RATIFICATIONS, recovered by a full-file
commit at `05a29b9`. The file on disk was right the whole time; the commit
was not.

**The remedy the record already arrived at** (the `fx` session, and
`FIX_DRILL.md` step 20): prove the working tree is a line SUPERSET of HEAD,
then stage the WHOLE file. An append-only ledger is a grow-only set
(Shapiro et al. 2011, grade A — research/R-F21-governance-tooling.md §3): its
correct merge is the UNION, and HEAD-plus-my-slice is a projection.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE
===============================================
The check CL-103 implies is "no HEAD line missing". Beyond it:

  1. **A sanctioned correction is not a loss.** The ledger's own rule is to
     strike in place and append a dated note, so a struck HEAD line is
     changed, not gone. Read with `classify_text_change` — the append-only
     monitor's own classifier (I58 / CL-110, replayed over 380 ledger
     commits), imported, never re-implemented.
  2. **It names every OTHER session's addendum that travels**, so the commit
     message can say whose work it carries — the protocol's rule, which the
     L09 session broke once by asserting nothing travelled (`967e978`).
  3. **It refuses a NEW duplicate heading number**, against HEAD's own set,
     so the standing duplicate (535, red on HEAD) neither blocks a commit nor
     hides a new one. That was the coupling the fault row named: the slice
     workaround "cannot simply be dropped while the duplicate-heading check
     is red on HEAD".
  4. **It refuses a travelling addendum that is not yet COMPLETE** — missing
     its `RULINGS` or `FILES` seam, which every addendum from 402 carries —
     because a peer may be mid-write, and committing half an addendum is the
     tangled commit the counter-source warns about (Herzig & Zeller 2013,
     grade A). Overridable only by NAMING the addendum, never wholesale.

THE PROPERTY IT IS JUDGED AGAINST
==================================
*A merge is correct at the value layer, or it refuses; it never produces a
different, plausible value.* So every failure here is a refusal with the
lines named, and nothing is ever dropped to make a proof pass.

WHAT IT DOES NOT DO
====================
It does not prove the ledger is COHERENT — a clean union can still be wrong
(Brun et al. 2011: 33% of clean merges were build or test conflicts), which
is what the suite and the citation checks are for. It reads; it never writes
the ledger.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable, Tuple

from adaptive_apex.governance.citation_check import split_addenda
from adaptive_apex.health.checkers.architecture import classify_text_change

RULINGS_SEAM = re.compile(r"^RULINGS[.:]", re.M | re.I)
FILES_SEAM = re.compile(r"^FILES[.:]", re.M | re.I)
#: from `tests/test_done_index.py` MANDATORY_FROM — the seams are mandatory
#: from here, so only an addendum at or above it can be judged incomplete
SEAMS_MANDATORY_FROM = 402


@dataclass(frozen=True)
class StageVerdict:
    ok: bool
    lost: Tuple[str, ...]                 # HEAD lines whose words are gone
    corrected: int                        # sanctioned struck corrections
    mine: Tuple[int, ...]                 # the caller's new addenda found
    travelling: Tuple[Tuple[int, str], ...]   # OTHER sessions' new addenda
    new_duplicates: Tuple[int, ...]
    missing_mine: Tuple[int, ...]
    incomplete: Tuple[int, ...]           # new addenda lacking a seam
    reasons: Tuple[str, ...] = field(default=())


def _norm(text: str) -> str:
    return text.replace("\r\n", "\n")


def _dupes(numbers: Iterable[int]) -> set:
    c = Counter(numbers)
    return {n for n, k in c.items() if k > 1}


def prove_stageable(head_text: str, wt_text: str, mine: Iterable[int] = (),
                    allow_incomplete: Iterable[int] = ()) -> StageVerdict:
    """Whether `wt_text` may be committed whole over `head_text`."""
    head, wt = _norm(head_text), _norm(wt_text)
    mine, allow = tuple(sorted(set(mine))), set(allow_incomplete)

    verdict, lost, corrected = classify_text_change(head, wt)

    head_sections = Counter((a.number, a.title) for a in split_addenda(head))
    new = []
    for a in split_addenda(wt):
        key = (a.number, a.title)
        if head_sections[key] > 0:
            head_sections[key] -= 1
        else:
            new.append(a)

    head_nums = [a.number for a in split_addenda(head)]
    wt_nums = [a.number for a in split_addenda(wt)]
    new_dupes = tuple(sorted(_dupes(wt_nums) - _dupes(head_nums)))

    new_nums = {a.number for a in new}
    found_mine = tuple(n for n in mine if n in new_nums)
    missing_mine = tuple(n for n in mine if n not in new_nums)
    travelling = tuple((a.number, a.title) for a in new if a.number not in mine)
    incomplete = tuple(sorted(
        a.number for a in new
        if a.number >= SEAMS_MANDATORY_FROM
        and not (RULINGS_SEAM.search(a.text) and FILES_SEAM.search(a.text))
        and a.number not in allow))

    reasons = []
    if lost:
        reasons.append(f"{len(lost)} HEAD line(s) are not in the working tree "
                       f"and no struck correction keeps their words")
    if new_dupes:
        reasons.append(f"new duplicate addendum number(s) {list(new_dupes)} — "
                       f"renumber before committing; after, it is permanent")
    if missing_mine:
        reasons.append(f"addendum(s) {list(missing_mine)} named as yours are "
                       f"not new in the working tree")
    if incomplete:
        reasons.append(f"new addendum(s) {list(incomplete)} lack a RULINGS or "
                       f"FILES seam — possibly mid-write; name each with "
                       f"--allow-incomplete only once its owner says it is done")
    return StageVerdict(ok=not reasons, lost=tuple(lost), corrected=corrected,
                        mine=found_mine, travelling=travelling,
                        new_duplicates=new_dupes, missing_mine=missing_mine,
                        incomplete=incomplete, reasons=tuple(reasons))
