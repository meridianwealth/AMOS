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

F36 / CL-133 — WORK THAT TRAVELS INSIDE A BLOCK, NOT ONLY UNDER A HEADING
==========================================================================
**The gap (R3):** `travelling` above is built from NEW HEADINGS only, so a
dated note or a struck correction that another session wrote INSIDE an
existing addendum (`tools/fold_pending/note_under_addendum.py` writes exactly
that) rode along unreported: the stager printed "TRAVELLING: 0" and the
committer wrote that nothing else travelled. Measured on the real history
(research/R-F36-stage-report-notes.md): **120 of 607 consecutive ledger
commit pairs** added text inside an existing block while the heading report
read zero; the logged instance is `1bf1784` — 23 non-blank lines under three
blocks (626, 627, 630), one of them a correction. The PROOF was sound; only
the REPORT was narrower than it read.

`notes_in_existing_blocks` names, per EXISTING block, the non-blank lines
the working tree adds that HEAD's block lacks — as a MULTISET per block, not
a line alignment, because alignment misreads moved text (the full-file
recovery `05a29b9` re-ordered blocks: a histogram diff reads 242 lines added,
the multiset reads none, and none were) — and splits out the struck
corrections, which keep a gone line's words under the estate's own sanction
mark. What it does that the check does not require: the preamble counts as a
block; a heading corrected IN PLACE (`## Addendum ~~315~~ 316`) is paired
with the heading it corrects, so a renumbering reads as one correction and
not as 200 lines under a neighbour (*2026-10-08, F41 / CL-138: this module
first split such a heading with a private pattern because the shared one
could not see it; the shared one now reads it and the private copy is
struck*); a block the caller names as carrying its OWN note
(`notes_under`) must show added text or the proof refuses, like `--mine`.

**What it cannot do, deliberately:** say WHOSE a line is. The text carries
no author, and line attribution is unreliable even for people — four human
labellers disagreed on ~11% of lines in Herbold et al. 2022. So it names the
BLOCK and the COUNT; the committer reads that block's diff and names the
owner. A block holding both the caller's note and a peer's is reported as
the caller's, with that limit printed beside it.

F44 / CL-144 — A CORRECTION IN BOTH FORMS, AND THE REMEDY THAT MADE IT
=======================================================================
**The gap (R3):** the proof is "no HEAD line lost", and a line DUPLICATED by
a variant loses nothing — so on 2026-10-08 addendum 640 was committed
(`bd78883`) holding four superseded lines beside their four corrections, and
this proof read OK. Worse, THIS module invited it: the four had been
re-spelled in place with no strike, the proof reported them LOST, and the
session put them back byte-equal after their HEAD predecessors, directly
above their replacements. Lost was right on its record; restore was the
wrong remedy, and nothing said so.

So the proof now (1) REFUSES a merged correction — an added line that nearly
duplicates the HEAD line beside it, judged per block against HEAD by
`adaptive_apex/governance/merged_correction.py` (base-relative and per run,
because the static form was refuted on the live ledger), and (2) names a
lost line that was REPLACED in place, so the refusal says *strike, do not
restore*. What it does that the check does not require: (2) — CL-144 asks
for a detector; the defect was made by a remedy, and a detector alone would
have let it be made and then refused it. The form the refusal prescribes is
the one addendum 640's CL-144 note found by measurement to satisfy both this
proof and the citation test: the HEAD words struck in original order on the
same line, the correction after each.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable, List, Tuple

from adaptive_apex.governance.citation_check import split_addenda
from adaptive_apex.governance.merged_correction import replacements, twins
from adaptive_apex.health.checkers.architecture import (_SANCTION,
                                                        classify_text_change,
                                                        kept_in)

RULINGS_SEAM = re.compile(r"^RULINGS[.:]", re.M | re.I)
FILES_SEAM = re.compile(r"^FILES[.:]", re.M | re.I)
#: from `tests/test_done_index.py` MANDATORY_FROM — the seams are mandatory
#: from here, so only an addendum at or above it can be judged incomplete
SEAMS_MANDATORY_FROM = 402
#: ~~STRUCK_HEAD = re.compile(r"^## Addendum ~~\d+~~\s*(\d+)\b")~~ — struck
#: 2026-10-08 (F41 / CL-138): this was a SECOND grammar for one thing, written
#: by F36 because the shared `citation_check.ADDENDUM_HEAD` could not read a
#: heading corrected in place. That pattern now reads it, so this module reads
#: blocks through `split_addenda` alone — two copies of a grammar are the
#: parser differential (Momot et al. 2016) the fault was made of.
#: the number a BlockNote carries for the text before the first heading
PREAMBLE = 0


@dataclass(frozen=True)
class BlockNote:
    """Text added INSIDE one block HEAD already had (F36 / CL-133)."""
    number: int                           # PREAMBLE (0) for the head of file
    title: str                            # the block's heading as it now reads
    notes: int                            # added non-blank lines, not corrections
    corrections: int                      # struck corrections keeping a gone line

    @property
    def lines(self) -> int:
        return self.notes + self.corrections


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
    # F36 / CL-133: work travelling INSIDE existing blocks
    mine_notes: Tuple[BlockNote, ...] = field(default=())
    travelling_notes: Tuple[BlockNote, ...] = field(default=())
    missing_notes: Tuple[int, ...] = field(default=())
    # F44 / CL-144: a correction carried in both forms, and lost lines
    # that were in fact replaced in place (gone line, what stands there)
    merged: Tuple["MergedLine", ...] = field(default=())
    replaced: Tuple[Tuple[str, str], ...] = field(default=())


def _norm(text: str) -> str:
    return text.replace("\r\n", "\n")


def _blocks(text: str) -> List[Tuple[int, str, str]]:
    """(number, heading, text) for the preamble and every addendum, in file
    order — exactly `split_addenda`'s blocks, indexed the way it indexes."""
    lines = text.splitlines()
    adds = split_addenda(text)
    first = adds[0].start_line - 1 if adds else len(lines)
    out = [(PREAMBLE, "(before the first addendum)", "\n".join(lines[:first]))]
    out += [(a.number, a.title, a.text) for a in adds]
    return out


def _tally(number: int, title: str, old: str, new: str):
    added = Counter(new.split("\n")) - Counter(old.split("\n"))
    gone = Counter(old.split("\n")) - Counter(new.split("\n"))
    lines = [ln for ln, k in added.items() for _ in range(k) if ln.strip()]
    if not lines:
        return None
    gone_l = [ln for ln, k in gone.items() for _ in range(k) if ln.strip()]
    corr = sum(1 for ln in lines
               if _SANCTION.search(ln) and any(kept_in(g, ln) for g in gone_l))
    return BlockNote(number, title, len(lines) - corr, corr)


#: above this many blocks sharing one number AND heading, pairing is greedy
EXACT_PAIRING_MAX = 6


def _assign(js, cands, head, wt) -> dict:
    """Pair working-tree blocks `js` with HEAD blocks `cands` that share a
    key. Usually one each. Where a number AND its heading repeat (a
    duplicate whose copies read alike), file order can pair a copy with the
    wrong original and invent the difference as notes — so the pairing is
    the one that LOSES the fewest HEAD lines (an append-only block keeps its
    text), then adds the fewest, chosen jointly over the group."""
    if len(js) == 1 and len(cands) == 1:
        return {js[0]: cands[0]}
    ctr = lambda side, k: Counter(side[k][2].split("\n"))

    def cost(j, i):
        h, w = ctr(head, i), ctr(wt, j)
        return (sum((h - w).values()), sum((w - h).values()))

    c = {(j, i): cost(j, i) for j in js for i in cands}
    if len(js) <= EXACT_PAIRING_MAX and len(cands) <= EXACT_PAIRING_MAX:
        from itertools import permutations
        best = None
        if len(js) <= len(cands):
            for perm in permutations(cands, len(js)):
                tot = tuple(map(sum, zip(*(c[j, i] for j, i in zip(js, perm)))))
                if best is None or tot < best[0]:
                    best = (tot, dict(zip(js, perm)))
        else:
            for perm in permutations(js, len(cands)):
                tot = tuple(map(sum, zip(*(c[j, i] for j, i in zip(perm, cands)))))
                if best is None or tot < best[0]:
                    best = (tot, dict(zip(perm, cands)))
        return best[1]
    out, free = {}, list(cands)
    for j in js:
        if not free:
            break
        i = min(free, key=lambda i: c[j, i])
        free.remove(i)
        out[j] = i
    return out


def notes_in_existing_blocks(head_text: str, wt_text: str) -> Tuple[BlockNote, ...]:
    """Every block HEAD already had that the working tree ADDS text inside,
    in working-tree order. A block new to HEAD is never here — it is a
    travelling (or the caller's) addendum, reported whole."""
    head, wt, pairs = _paired_blocks(head_text, wt_text)
    out = []
    for j in sorted(pairs):
        n, t, text = wt[j]
        note = _tally(n, t, head[pairs[j]][2], text)
        if note:
            out.append(note)
    return tuple(out)


def _paired_blocks(head_text: str, wt_text: str):
    """(HEAD blocks, working-tree blocks, {wt index: HEAD index}) — the one
    pairing every per-block reading here uses (F44 lifted it out of
    `notes_in_existing_blocks` unchanged, so the notes report and the
    merged-correction check can never pair a block two ways)."""
    head, wt = _blocks(_norm(head_text)), _blocks(_norm(wt_text))
    pool: dict = {}
    for i, (n, t, _) in enumerate(head):
        pool.setdefault((n, t), []).append(i)
    used = set()
    pairs, unmatched, groups = {}, [], {}
    for j, (n, t, _) in enumerate(wt):
        (groups.setdefault((n, t), []) if (n, t) in pool else unmatched).append(j)
    for key, js in groups.items():
        pairs.update(_assign(js, pool[key], head, wt))
    used.update(pairs.values())
    # a heading corrected in place: the wt heading keeps the HEAD heading's
    # words under a sanction mark — the same rule the proof uses for a line
    for j in unmatched:
        wt_head = wt[j][1]
        if not _SANCTION.search(wt_head):
            continue
        free = [i for i, (n, t, _) in enumerate(head)
                if i not in used and i and kept_in(t, wt_head)]
        if free:
            i = _assign([j], free, head, wt)[j]
            used.add(i)
            pairs[j] = i
    return head, wt, pairs


@dataclass(frozen=True)
class MergedLine:
    """F44 / CL-144: a line the working tree adds beside the HEAD line it
    nearly duplicates — a correction carried in BOTH its forms."""
    number: int                 # the block (PREAMBLE for the head of file)
    added: str
    kept: str
    score: float


def merged_corrections(head_text: str, wt_text: str) -> Tuple[MergedLine, ...]:
    """Every merged correction inside a block HEAD already had, judged per
    block against HEAD's own copy by `merged_correction.twins`."""
    head, wt, pairs = _paired_blocks(head_text, wt_text)
    out = []
    for j in sorted(pairs):
        n, _t, text = wt[j]
        old = head[pairs[j]][2]
        if old == text:
            continue
        for tw in twins(old.split("\n"), text.split("\n")):
            out.append(MergedLine(n, tw.added, tw.kept, tw.score))
    return tuple(out)


def replaced_in_place(head_text: str, wt_text: str,
                      lost: Iterable[str]) -> Tuple[Tuple[str, str], ...]:
    """F44: which LOST HEAD lines were in fact REPLACED — a near-twin stands
    where each was. The stager's "lost" is right on its own record and the
    remedy it invites (put the line back) is what made CL-144: restored
    beside its replacement, the block carries both. Naming the replacement
    lets the refusal say what to do instead."""
    lost = set(lost)
    head, wt, pairs = _paired_blocks(head_text, wt_text)
    out = []
    for j in sorted(pairs):
        old, text = head[pairs[j]][2], wt[j][2]
        if old == text:
            continue
        for r in replacements(old.split("\n"), text.split("\n")):
            if r.gone in lost:
                out.append((r.gone, r.by))
    return tuple(out)


def _dupes(numbers: Iterable[int]) -> set:
    c = Counter(numbers)
    return {n for n, k in c.items() if k > 1}


def prove_stageable(head_text: str, wt_text: str, mine: Iterable[int] = (),
                    allow_incomplete: Iterable[int] = (),
                    notes_under: Iterable[int] = ()) -> StageVerdict:
    """Whether `wt_text` may be committed whole over `head_text`.
    `notes_under`: existing addenda the caller wrote a note INSIDE (F36)."""
    head, wt = _norm(head_text), _norm(wt_text)
    mine, allow = tuple(sorted(set(mine))), set(allow_incomplete)
    under = tuple(sorted(set(notes_under)))

    verdict, lost, corrected = classify_text_change(head, wt)

    head_sections = Counter((a.number, a.title) for a in split_addenda(head))
    new = []
    for a in split_addenda(wt):
        key = (a.number, a.title)
        if head_sections[key] > 0:
            head_sections[key] -= 1
        else:
            new.append(a)
    # F41: a heading corrected IN PLACE is not a new addendum — it keeps a
    # vanished HEAD heading's words under the sanction mark, and is reported
    # inside its block as a correction. Its NUMBER still counts below, so a
    # renumbering that collides is a new duplicate, which is the point.
    vanished = [t for (n, t), k in head_sections.items() for _ in range(k)]
    for a in list(new):
        hit = next((t for t in vanished
                    if _SANCTION.search(a.title) and kept_in(t, a.title)), None)
        if hit is not None:
            vanished.remove(hit)
            new.remove(a)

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

    in_block = notes_in_existing_blocks(head, wt)
    mine_notes = tuple(b for b in in_block if b.number in under)
    travelling_notes = tuple(b for b in in_block if b.number not in under)
    missing_notes = tuple(n for n in under
                          if not any(b.number == n for b in in_block))

    merged = merged_corrections(head, wt)
    replaced = replaced_in_place(head, wt, lost) if lost else ()

    reasons = []
    if lost:
        reasons.append(f"{len(lost)} HEAD line(s) are not in the working tree "
                       f"and no struck correction keeps their words")
    if replaced:
        reasons.append(
            f"{len(replaced)} of them were REPLACED IN PLACE, not lost — do NOT "
            f"restore a HEAD line beside its replacement (that is CL-144, a "
            f"correction in both forms); strike the HEAD words in their "
            f"original order on the same line and put the correction after "
            f"them, so the line keeps its words under the sanction mark")
    if merged:
        reasons.append(
            f"{len(merged)} added line(s) nearly duplicate the HEAD line they "
            f"stand beside — a correction carried in BOTH forms (CL-144); keep "
            f"one line, with the HEAD words struck in it")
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
    if missing_notes:
        reasons.append(f"addendum(s) {list(missing_notes)} named as carrying "
                       f"your note gain no text in the working tree")
    return StageVerdict(ok=not reasons, lost=tuple(lost), corrected=corrected,
                        mine=found_mine, travelling=travelling,
                        new_duplicates=new_dupes, missing_mine=missing_mine,
                        incomplete=incomplete, reasons=tuple(reasons),
                        mine_notes=mine_notes,
                        travelling_notes=travelling_notes,
                        missing_notes=missing_notes,
                        merged=merged, replaced=replaced)
