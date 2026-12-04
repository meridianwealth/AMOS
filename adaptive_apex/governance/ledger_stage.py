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

F48 / CL-148 — THE EVIDENCE AN ADDENDUM CITES MUST TRAVEL IN THE SAME COMMIT
=============================================================================
**The gap (R3):** the newest-addendum citation test runs in the suite,
BEFORE the commit, when a file written for the addendum is untracked by
construction, so it must let UNTRACKED resolve (F45, addendum 645). The
commit is the one act that can hold the two together, and this proof read
the ledger's own lines and never its citations. **What the system did in its
absence, measured (research/R-F48-cited-evidence-unstaged.md):** replayed
over all 621 ledger commits against each commit's own tree, **229 cited spans
in 55 commits named a file the commit did not hold** — 153 in addenda the
commit's own message names, 76 in addenda that travelled with someone else's
commit. And it is LIVE, not latent as the fault row says: addenda 644, 647
and 648 were committed whole in `ca006f4` while **seven code files they cite
have never been committed** — invisible to the citation test because
`citation_check.path_states` reads an untracked file under a code root as
CODE (it judges tracked-ness for evidence outside the code roots only).

`evidence_not_in_commit` reads every backticked repo-relative path the commit
CARRIES — the new addenda whole, and the lines added inside existing blocks —
and judges each against the INDEX plus the paths about to be staged: a file
on disk, inside the repo, not git-ignored, and not going into the commit is
REFUSED. The caller's own addenda (`mine`, `notes_under`) are refused
outright, with the paths to stage; another session's are refused unless the
caller NAMES the addendum (`allow`), exactly as `allow_incomplete` works —
never wholesale, and the stager prints a line for the commit message.

**What it does that the check does not require:** (1) it reads every cited
path, not only `.py` spans — on the live ledger 7 of the 16 cited files on
disk and outside git are `.json` artefacts and `.md` research notes, which the
citation test cannot see at all; (2) it judges code-root files by the index,
closing `path_states`' blind spot rather than inheriting it; (3) it names the
debt HEAD ALREADY carries — every cited file on disk that HEAD's own ledger
names and HEAD does not hold — on every stage, so an orphan like 644/647/648
is read by the next committer and not only by a replay. A carried citation
of a file HEAD ALREADY owes is named and not refused: the commit does not
create that absence, and refusing it held a correct addendum hostage to an
orphan no live session owns (addendum 653 on the day this was built).

**What it deliberately does NOT do:** refuse a cited file that is MISSING
from disk (a third-party path such as a library's own module, or a moved
file) — that is the citation test's question, with its own history; refuse a
git-ignored file — no commit can carry it, and the citation test refuses it
as a `.py` (8 cited files on the live ledger are ignored; NOTE `data/` is not
ignored wholesale — the estate tracks 500+ live stores under it, so a cited,
untracked store is refused like any file, and its owner passes or names it);
or compare the staged CONTENT of a tracked file with
the working copy — measured over 381 addenda, a quote that verifies only
against a later version flipped the citation verdict in 2, so a refusal there
would be almost all noise. It never stages and never writes.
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
                                                        escaped_controls,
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
    # F192 / CL-736: a line rewritten only to escape its control bytes is a
    # correction of the record's bytes, not a note (the classifier's allowance)
    esc = Counter(e for _g, e in escaped_controls(gone_l, lines))
    corr = 0
    for ln in lines:
        if esc[ln] > 0:
            esc[ln] -= 1
            corr += 1
        elif _SANCTION.search(ln) and any(kept_in(g, ln) for g in gone_l):
            corr += 1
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

    # F41: a heading corrected IN PLACE is not a new addendum — it keeps a
    # vanished HEAD heading's words under the sanction mark, and is reported
    # inside its block as a correction. Its NUMBER still counts below, so a
    # renumbering that collides is a new duplicate, which is the point.
    # (F48 lifted this reading into `_new_addenda` unchanged, so the evidence
    # check and this proof can never disagree on which addenda are new.)
    new = _new_addenda(head, wt)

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


# --------------------------------------------------------------------------
# F48 / CL-148 — the cited evidence must travel in the same commit
# --------------------------------------------------------------------------

#: a backticked repo-relative path with a file extension — the `.py` spans
#: go through `citation_check.path_states` (bare basenames, the package
#: prefix); this reads every OTHER cited file, which that test cannot see
CITED_PATH = re.compile(
    r"`([A-Za-z0-9_][A-Za-z0-9_./-]*/[A-Za-z0-9_.-]+\.[A-Za-z0-9]{1,8})(?::\d+)?`")


@dataclass(frozen=True)
class Cited:
    """One file a carried block cites that is on disk, inside the repo, not
    git-ignored — and NOT going into the commit."""
    number: int                 # the addendum (PREAMBLE for the head of file)
    token: str                  # the span as written
    rel: str                    # the repo-relative file it names
    mine: bool                  # the caller's own addendum or note


@dataclass(frozen=True)
class EvidenceVerdict:
    ok: bool
    refused: Tuple[Cited, ...]        # mine, or travelling and not named
    allowed: Tuple[Cited, ...]        # travelling, named by the caller
    head_debt: Tuple[Cited, ...]      # HEAD already carries these (advisory)
    judged: bool = True               # False: git could not answer
    reasons: Tuple[str, ...] = field(default=())
    recited: Tuple[Cited, ...] = field(default=())  # HEAD already owes these
    #: F48 / CL-173: cited files HEAD HOLDS that the judged tree does not —
    #: the commit would DELETE them (a staged deletion in the index). Refused
    #: for mine and peers alike; naming cannot excuse one.
    deleted: Tuple[Cited, ...] = field(default=())


def _cited_tokens(text: str) -> Tuple[str, ...]:
    """Every distinct cited path span, `.py` and otherwise, in text order."""
    from adaptive_apex.governance.citation_check import CODE_PATH
    return tuple(dict.fromkeys(CODE_PATH.findall(text)
                               + CITED_PATH.findall(text)))


def _carried(head_text: str, wt_text: str):
    """(number, text) for what this commit CARRIES that HEAD lacks: every
    new addendum whole, and the lines added inside each existing block —
    read through the same pairing the notes report uses, so a block is
    never read two ways."""
    head, wt = _norm(head_text), _norm(wt_text)
    out = [(a.number, a.text) for a in _new_addenda(head, wt)]
    hb, wb, pairs = _paired_blocks(head, wt)
    for j in sorted(pairs):
        n, _t, text = wb[j]
        old = hb[pairs[j]][2]
        if old == text:
            continue
        have = Counter(old.split("\n"))
        added = []
        for ln in text.split("\n"):
            if have[ln] > 0:
                have[ln] -= 1
            else:
                added.append(ln)
        if any(ln.strip() for ln in added):
            out.append((n, "\n".join(added)))
    return out


def _new_addenda(head: str, wt: str) -> list:
    """The working tree's addenda that HEAD does not hold, by (number,
    heading) as a multiset — `prove_stageable`'s own reading, less the
    headings corrected in place (a correction, not a new addendum)."""
    head_sections = Counter((a.number, a.title) for a in split_addenda(head))
    new = []
    for a in split_addenda(wt):
        key = (a.number, a.title)
        if head_sections[key] > 0:
            head_sections[key] -= 1
        else:
            new.append(a)
    vanished = [t for (n, t), k in head_sections.items() for _ in range(k)]
    for a in list(new):
        hit = next((t for t in vanished
                    if _SANCTION.search(a.title) and kept_in(t, a.title)), None)
        if hit is not None:
            vanished.remove(hit)
            new.remove(a)
    return new


def _on_disk(token: str, root) -> "str | None":
    """The repo-relative file a span names, on disk, or None. `.py` spans
    resolve exactly as the citation test resolves them; anything else must
    be a repo-relative path inside the repo."""
    from adaptive_apex.governance.citation_check import (_evidence_rel,
                                                         resolve_code_path)
    if token.endswith(".py"):
        rel = resolve_code_path(token, root)
        if rel is not None:
            return rel
    return _evidence_rel(token, root)


def evidence_not_in_commit(head_text: str, wt_text: str, root,
                           mine: Iterable[int] = (),
                           notes_under: Iterable[int] = (),
                           allow: Iterable[int] = (),
                           also_staged: Iterable[str] = (),
                           index: "Iterable[str] | None" = None
                           ) -> EvidenceVerdict:
    """Does every file the carried text cites go into this commit?

    `root` is the repository; `index` the repo-relative paths the index
    holds (read from git when None); `also_staged` the explicit paths the
    caller is about to stage with the ledger. A file is IN THE COMMIT when
    it is in either. `allow`: another session's addenda the caller names
    as travelling without their files, by number.

    F48 / CL-173: `index` is the TREE THE COMMIT WILL HAVE, less the paths
    being staged. Left None it is the shared index, which is right only for
    a caller whose commit IS the index (`tools/stage_ledger.py`, then a plain
    commit); a caller that commits HEAD plus its own paths passes HEAD's tree
    (`tools/safe_commit.py` `ledger_reasons`), so a stale shared index cannot
    decide its verdict. A cited file HEAD holds and that tree lacks is NOT
    unstaged evidence: the commit would DELETE it. It goes to `deleted`,
    refused whoever wrote the addendum, with the restore as its remedy —
    never `--allow-unstaged-evidence`, which would record a committed basis
    as missing."""
    from pathlib import Path

    from adaptive_apex.governance.citation_check import _git_lines
    root = Path(root)
    mine_set = set(mine) | set(notes_under)
    allow_set = set(allow)

    def gather(blocks):
        found = []
        for number, text in blocks:
            for tok in _cited_tokens(text):
                rel = _on_disk(tok, root)
                if rel is not None:
                    found.append((number, tok, rel))
        return found

    carried = gather(_carried(head_text, wt_text))
    debt_src = gather([(n, t) for n, _ti, t in _blocks(_norm(head_text))])
    rels = sorted({rel for _n, _t, rel in carried + debt_src})
    if not rels:
        return EvidenceVerdict(True, (), (), ())
    # stdin and whole listings, never paths on the command line: the live
    # ledger cites ~1,000 files and Windows caps a command line at 32,767
    ignored = _git_lines(root, "check-ignore", "--stdin", stdin="\n".join(rels))
    if index is None:
        index = _git_lines(root, "ls-files", "--cached")
    head_tree = _git_lines(root, "ls-tree", "-r", "--name-only", "HEAD")
    if ignored is None or index is None:
        return EvidenceVerdict(
            False, (), (), (), judged=False,
            reasons=("git could not say which cited files are ignored or "
                     "staged — the evidence check could not be judged",))
    ignored, in_commit = set(ignored), set(index)
    for p in also_staged:
        p = Path(p).as_posix()
        in_commit.add(p[2:] if p.startswith("./") else p)

    # HEAD's own debt: cited by HEAD's ledger, on disk, in no commit yet —
    # and not mended by this one
    in_head = set(head_tree or ())
    debt = tuple(Cited(n, tok, rel, False)
                 for n, tok, rel in dict.fromkeys(debt_src)
                 if rel not in ignored and rel not in in_head
                 and rel not in in_commit)
    owed = {c.rel for c in debt}

    # A file HEAD ALREADY owes is not refused again: this commit does not
    # create that absence, and refusing it would hold every later committer
    # hostage to an orphan nobody live can commit (found 2026-10-08 on the
    # live tree: addendum 653 cites F43's never-committed module by name, as
    # the module it does NOT duplicate). It stays named, as debt.
    refused, allowed, reread, deleted = [], [], [], []
    seen = set()
    for number, tok, rel in carried:
        # one entry per (addendum, file): a path and its bare basename name
        # the same file, and the first spelling is the one reported
        if rel in ignored or rel in in_commit or (number, rel) in seen:
            continue
        seen.add((number, rel))
        c = Cited(number, tok, rel, number in mine_set)
        if rel in in_head:
            deleted.append(c)
        elif rel in owed:
            reread.append(c)
        elif not c.mine and number in allow_set:
            allowed.append(c)
        else:
            refused.append(c)

    reasons = []
    if deleted:
        nums = sorted({c.number for c in deleted})
        files = sorted({c.rel for c in deleted})
        reasons.append(
            f"this commit would DELETE {len(files)} committed file(s) that "
            f"addend{'um' if len(nums) == 1 else 'a'} {nums} cite — HEAD holds "
            f"them and the index does not (a staged deletion; a stale index "
            f"is the usual cause). Restore the index entries, HEAD unchanged: "
            f"git reset -q -- {' '.join(files)} — then stage again. Naming "
            f"the addendum does not apply: its basis IS committed")
    own = [c for c in refused if c.mine]
    peer = [c for c in refused if not c.mine]
    if own:
        files = sorted({c.rel for c in own})
        reasons.append(
            f"your addend{'um' if len({c.number for c in own}) == 1 else 'a'} "
            f"{sorted({c.number for c in own})} cite{'s' if len(files) == 1 else ''} "
            f"{len(files)} file(s) on disk that this commit would not hold — "
            f"pass them as paths: {' '.join(files)}")
    if peer:
        nums = sorted({c.number for c in peer})
        reasons.append(
            f"travelling addend{'um' if len(nums) == 1 else 'a'} {nums} cite "
            f"{len({c.rel for c in peer})} file(s) on disk that this commit "
            f"would not hold — its owner commits them first, or name each "
            f"with --allow-unstaged-evidence once its owner says so (the "
            f"commit then carries the claim without its basis, and says so)")
    return EvidenceVerdict(ok=not reasons, refused=tuple(refused),
                           allowed=tuple(allowed), head_debt=debt,
                           reasons=tuple(reasons), recited=tuple(reread),
                           deleted=tuple(deleted))


def snapshot_citations(head_text: str, wt_text: str, root,
                       mine: Iterable[int] = (),
                       notes_under: Iterable[int] = ()) -> Tuple[Tuple[str, ...], tuple]:
    """F58 / CL-167: does every live store the carried text cites point at
    an evidence snapshot? Returns (reasons, citations).

    The ruling (ledger addendum 665, note of 2026-10-12): *"ledger citations
    point at the snapshot"*. Once a D or E store has left git it is in no
    clone, so a bare path to it is the reference-rot case the F45 note
    graded A (Klein et al. 2014; Zittrain et al. 2014): `evidence_not_in_commit`
    above skips an ignored file by design and would pass it SILENTLY. Here
    the caller's OWN addendum or note citing such a store is refused unless
    it carries an `evidence@<commit>` token naming a snapshot on
    `evidence/live-stores` that holds the store
    (`adaptive_apex/governance/evidence_snapshot.py` `citations`). Another
    session's travelling block is NAMED, never refused — this commit does not
    create that gap. Only the CARRIED text is read, so no existing addendum is
    held hostage."""
    from adaptive_apex.governance import evidence_snapshot as ES
    own = set(mine) | set(notes_under)
    cites = ES.citations(_carried(head_text, wt_text), str(root), own,
                         cited_tokens=_cited_tokens)
    bad = [c for c in cites if c.mine and c.state in ("NO_TOKEN", "UNHELD")]
    reasons = []
    if bad:
        nums = sorted({c.number for c in bad})
        files = sorted({c.rel for c in bad})
        reasons.append(
            f"your addend{'um' if len(nums) == 1 else 'a'} {nums} cite "
            f"{len(files)} live store(s) the CL-167 ruling takes out of git "
            f"without an evidence snapshot that holds them ({' '.join(files)}) "
            f"— run `py -3.14 tools/evidence_snapshot.py take --addendum {nums[0]}` "
            f"and put the evidence@<commit> token it prints in the addendum "
            f"(a store that does not exist: name it with --path, and the "
            f"snapshot records its absence for the token to cite, CL-1071)")
    return tuple(reasons), tuple(cites)
