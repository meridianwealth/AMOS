r"""Is a correction carried in BOTH its forms? — F44 / CL-144.

THE GAP, NAMED BEFORE THE BUILD (R3)
=====================================
**What is missing:** any check that sees a corrected line standing beside the
line it corrected. **What the system did in its absence:** on 2026-10-08 four
lines of addendum 640 were re-spelled in place (a REPLACEMENT, nothing struck)
after `346b10c` had committed them; `tools/stage_ledger.py` then reported the
four HEAD lines as LOST, which on its own record they were, and the session
staging the ledger put them back byte-equal after their HEAD predecessors
(`bd78883`, whose message says so). The block held both forms of every
changed line, the restored original directly above its twin, and every
append-only monitor passed — they ask whether a HEAD line was LOST, and a line
duplicated by a variant loses nothing. It was found by a human-readable grep.

**Why this is a class and not an accident.** The stager's own design premise
(`ledger_stage.py`, Shapiro et al. 2011, grade A) is that the ledger is a
GROW-ONLY SET merged by union. A G-Set *"supports operations add and lookup
only"*: it has no remove, and a 2P-Set expresses removal only through a
TOMBSTONE. A replacement is a remove plus an add; under union semantics the
remove is ignored and both lines survive. The strike IS this estate's
tombstone. So a replacement that carries no strike, merged with any copy that
still holds the original, can only produce both lines — and git's own
`merge=union` driver documents the same outcome for text (*"take lines from
both versions ... the user should verify the result"*, gitattributes, B).

WHAT IT DETECTS, AND WHY IT IS RELATIVE TO A BASE
==================================================
A **twin**: a line the new text ADDS that nearly duplicates — but does not
equal — a line the base KEPT, standing in the same position of the run beside
it. Concretely: for each run of k lines the alignment inserts (or replaces),
line m of the run is compared with line m of the k surviving lines directly
before the run and directly after it.

The comparison is to a BASE, never to the file alone, because the static form
was measured and refuted (research/R-F44-ledger-correction-merged.md §3): the
live ledger has 103 adjacent line pairs at token Jaccard >= 0.5 with no merge
in them — table rows, FILES lists, the prototype's false positive at 0.77. A
line can only be a twin of something that was THERE before it.

And it is judged per RUN, not per line (`RUN_SHARE`): a per-line rule over
the real history raised five spurious twins, every one a line deep inside an
appended note of 43 to 319 lines that happened to echo a line above it.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE
=============================================
The check CL-144 implies is "no near-duplicate neighbours in a block". Beyond
it: (1) it ignores EXACT repeats, which the old running-log blocks append
legitimately (block 43's repeated status lines score 1.0 and are not
corrections); (2) `replacements` names the OTHER half of the mechanism — a
HEAD line changed in place with no strike — so the stager can say *replaced,
not lost* at the moment a session would otherwise restore the original beside
its replacement, which is how the instance was made.

THREE READINGS AND THREE EXCLUSIONS — each added by a measured failure
=====================================================================
A pair is a twin when ANY reading clears its floor: word Jaccard
(`TWIN_MIN`), character ratio (`RATIO_MIN` — a one-path FILES line
re-spelled reads Jaccard ~0.33), or the added line's STRUCK text against the
kept line (`struck_match` — a struck twin of a short path line reads neither
of the others). An added line is NEVER a twin when it (1) repeats a line the
base already holds, (2) opens a dated note while the kept line does not, or
(3) is a sanctioned correction keeping the words of a line the same edit
removed. Each was a false positive the gate or the history found first.
*(Dated note, 2026-10-29, F44 / CL-454, session prod-2f: a fourth exclusion.
An added line is never a twin when (4) it is a dated note's BODY: a line after
a MARKED note opening in the same added run (`note_body`). The stager refused a
dated note ending with its own FILES line, whose FILES line twinned the
addendum's FILES line above it: 34 of 200 legit gate worlds, and addendum 734's
shape directly. A note whose body quotes a line above it read merged in 64 of
200. Recall on every gated merge cell is unchanged at two seeds; the re-wrapped
LIMIT lost 1 of 200 at two edit sizes.)*

WHAT IT CANNOT DO
==================
Say who wrote a line, or which of the two forms is right — R4 clause (a): the
contradiction is the finding. Three limits, MEASURED in
`scripts/mc_f44_merged_correction.py` and printed, never gated:
  * a twin placed more than a run away from its original is not seen
    (0 of 200 at every edit size) — restoration re-inserts after the HEAD
    predecessor, which is why the instance was adjacent;
  * a run RE-WRAPPED to a different line count pairs positionally with the
    wrong lines (caught 4-103 of 200, by edit size);
  * a merge made inside text the BASE NEVER HELD is invisible: both forms are
    new. `af3bcbb` -> `bd78883` spans 640's own arrival and reads nothing; the
    stager sees the instance only because `346b10c` committed the block first.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from typing import List, Sequence, Tuple

#: the word grammar the append-only monitor's `kept_in` reads with
#: (`adaptive_apex/health/checkers/architecture.py` `_WORD`) — copied as a
#: pattern rather than imported so this module stays importable from the
#: health checker without a cycle; `tests/test_f44_merged_correction.py`
#: pins the two equal so they cannot drift.
WORD = re.compile(r"[^\s~*`_]+")

#: TWIN_MIN — token Jaccard at or above which an added line is a twin of the
#: kept line beside it. DERIVED FROM DATA: every ledger commit pair in the
#: repository's history replayed through `twins` with the run rule below
#: (research note §4) — across 615 consecutive commit pairs the ONLY lines
#: scoring at or above 0.3 are the four merged lines of `bd78883`, at
#: 0.467, 0.556, 0.75 and 0.75. The floor sits inside that empty band,
#: below the weakest real twin, so a twin carrying a longer correction still
#: reads; the gate's recall curve says how much longer.
TWIN_MIN = 0.4
#: RATIO_MIN — the CHARACTER similarity (difflib ratio) at or above which a
#: pair is a twin even when the word Jaccard is low. The word grammar keeps a
#: path as one or two tokens, so a FILES line that is ONE path, re-spelled
#: (`a/b_c.py` -> "a/b_c dot py"), reads Jaccard ~0.33 — the gate's planted
#: path worlds missed at 1-3 in 40 until this was added. DERIVED FROM DATA:
#: over all 210 added runs in the ledger's history, under the run rule, every
#: floor from 0.7 to 0.9 flags only `bd78883`'s runs, and the highest share
#: any other run reaches with both measures combined is 0.057 (`0b9ae36`, 35
#: lines). 0.8 sits above the prototype's FILES-neighbour false positive
#: (0.77), which is the row's own warning.
RATIO_MIN = 0.8
#: RUN_SHARE — the share of an added run's comparable lines that must twin,
#: on ONE side, before the run is read as a merged correction. CHOSEN A
#: PRIORI and then measured: a restored run duplicates the run it restores,
#: so most of its lines twin; an appended note that happens to echo one line
#: above it does not. Measured on the real history (research note §4): the
#: merged runs of `bd78883` read 1/1, 1/2 and 1/1; the five spurious line
#: twins a per-line rule raised sat in appended runs of 43 to 319 lines and
#: read at most 2/43.
RUN_SHARE = 0.5
#: a line needs this many words to be compared at all — chosen a priori:
#: below it ("---", "| a | b |", a bare "FILES:") a Jaccard is noise.
MIN_WORDS = 3


@dataclass(frozen=True)
class Twin:
    added: str          # the line the new text adds
    kept: str           # the base line it nearly duplicates, still present
    score: float
    added_at: int       # 0-based index in the NEW lines
    kept_at: int        # 0-based index in the NEW lines


@dataclass(frozen=True)
class Replacement:
    gone: str           # a base line that is no longer present
    by: str             # the line now standing in its place
    score: float


def words(line: str) -> set:
    return set(w.lower() for w in WORD.findall(line))


def similarity(a: str, b: str) -> float:
    """Token Jaccard over the monitor's own word grammar."""
    A, B = words(a), words(b)
    if not A or not B:
        return 0.0
    return len(A & B) / len(A | B)


#: a line that OPENS a dated note or correction — the ledger's sanctioned form
#: of commentary on text above it. Such a line may QUOTE the line it comments
#: on (the gate's planted note quoting the FILES line two above it scored
#: 0.656 and was the one false positive in 600 legit worlds before this); a
#: merged twin is a copy of a CONTENT line and never opens this way unless
#: the line it duplicates did too, so the exclusion applies only when the
#: kept line does not open with the marker itself.
DATED_OPENING = re.compile(
    r"^\s*[*_(]*\s*(?:dated|struck|corrected|re-spelled)\b", re.I)


def _opens_note(line: str) -> bool:
    return bool(DATED_OPENING.match(line))


#: a heading ends a note: the next addendum is not the note's body
HEADING = re.compile(r"^#{1,6}\s")
#: the MARKED opening that starts a note's body: `DATED_OPENING` with at
#: least one leading `*`, `_` or `(`. Measured on the live ledger 2026-10-29:
#: of 678 lines `DATED_OPENING` matches, the 70 without a marker are wrapped
#: continuation lines ("corrected in place; ..."), not openings; and the gate's
#: worlds found one, a re-spelled content line whose first word became
#: "STRUCK", that took the restored lines after it for a note's body.
NOTE_START = re.compile(r"^\s*[*_(]+\s*(?:dated|struck|corrected|re-spelled)\b", re.I)


def note_body(new_lines: Sequence[str], j1: int, j2: int) -> set:
    """Indices of the added run [j1, j2) that are a dated note's BODY: every
    line after a MARKED note opening (`NOTE_START`), up to the run's end or a
    heading.
    CL-454: a note's lines mirror the block above it BY FORM, never as copies
    — its own FILES line beside the addendum's FILES line scored 0.597 on
    addendum 734's shape, and with the opening excluded that one line was the
    run's whole comparable half, so the stager refused a sanctioned note. The
    OPENING itself stays judged by the rule above (`_opens_note`): a restored
    note opens beside the note it duplicates, so its opening is its twin."""
    out, inside = set(), False
    for j in range(j1, j2):
        line = new_lines[j]
        if HEADING.match(line):
            inside = False
        elif inside:
            out.add(j)
        elif NOTE_START.match(line):
            inside = True
    return out


def char_ratio(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


STRIKE = re.compile(r"~~(.+?)~~")


def _plain(text: str) -> str:
    return " ".join(text.replace("`", " ").replace("*", " ").split()).strip(" ,.;:")


def struck_match(added: str, kept: str) -> float:
    """The character ratio between the text an added line STRIKES and the kept
    line, plainly spelled — high when the added line is a sanctioned
    correction of a line that is still standing beside it. Found by the
    gate: a struck twin of a one-path FILES line reads Jaccard 0.33 and
    ratio 0.63 against its original, yet its struck span IS the original —
    the instance's own fifth line had this shape."""
    spans = STRIKE.findall(added)
    if not spans:
        return 0.0
    return char_ratio(_plain(" ".join(spans)), _plain(kept))


def twin_score(a: str, b: str, threshold: float = None) -> float:
    """The pair's score if it is a twin under ANY of three readings, else
    0.0: the word Jaccard against `threshold` (default TWIN_MIN), the
    character ratio against RATIO_MIN, or `a`'s struck text against `b`
    under RATIO_MIN. Reported as the largest of the three."""
    threshold = TWIN_MIN if threshold is None else threshold
    j = similarity(a, b)
    r = char_ratio(a, b)
    s = struck_match(a, b)
    return max(j, r, s) if (j >= threshold or r >= RATIO_MIN
                            or s >= RATIO_MIN) else 0.0


def _comparable(line: str) -> bool:
    return bool(line.strip()) and len(WORD.findall(line)) >= MIN_WORDS


def _opcodes(old: Sequence[str], new: Sequence[str]):
    """difflib's opcodes, with the common prefix and suffix stripped first —
    the standard diff optimisation, exact because both belong to every
    longest common subsequence. Without it one 79,000-line ledger pair took
    21 s; a merged correction is local, so the middle is small."""
    old, new = list(old), list(new)
    p, n = 0, min(len(old), len(new))
    while p < n and old[p] == new[p]:
        p += 1
    s = 0
    while s < n - p and old[-1 - s] == new[-1 - s]:
        s += 1
    mid = difflib.SequenceMatcher(None, old[p:len(old) - s], new[p:len(new) - s],
                                  autojunk=False).get_opcodes()
    out = [("equal", 0, p, 0, p)] if p else []
    for op, i1, i2, j1, j2 in mid:
        out.append((op, i1 + p, i2 + p, j1 + p, j2 + p))
    if s:
        out.append(("equal", len(old) - s, len(old), len(new) - s, len(new)))
    return out


def twins(old_lines: Sequence[str], new_lines: Sequence[str],
          threshold: float = TWIN_MIN) -> Tuple[Twin, ...]:
    """Every added line that is a near-twin of a KEPT base line beside it."""
    ops = _opcodes(old_lines, new_lines)
    #: a twin is NEW text: a line the base already held, appended again, is
    #: a repeat (the gate's one exact-repeat false positive landed a copy of
    #: an earlier line beside a similar one)
    present = set(old_lines)
    kept = set()
    for op, _i1, _i2, j1, j2 in ops:
        if op == "equal":
            kept.update(range(j1, j2))
    out: List[Twin] = []
    from adaptive_apex.health.checkers.architecture import _SANCTION, kept_in
    for op, i1, i2, j1, j2 in ops:
        if op not in ("insert", "replace"):
            continue
        k = j2 - j1
        # a SANCTIONED correction of a line this same edit removed is that
        # line's correction — the ledger's own rule, read with the monitor's
        # own `kept_in` — never a twin of a similar neighbour. Found by the
        # gate's fresh seed: a struck row in a table of near-identical rows
        # read as a twin of the row beside it (2 in 200 legit worlds).
        gone = [g for g in old_lines[i1:i2] if g.strip()] if op == "replace" else []
        body = note_body(new_lines, j1, j2)
        mine = [j for j in range(j1, j2) if _comparable(new_lines[j]) and j not in body
                and new_lines[j] not in present
                and not (_SANCTION.search(new_lines[j])
                         and any(kept_in(g, new_lines[j]) for g in gone))]
        if not mine:
            continue
        # one SIDE at a time: a restored run sits wholly above or wholly
        # below its twins, so its lines pair with ONE neighbouring run
        best_side: List[Twin] = []
        for offset in (-k, k):
            side: List[Twin] = []
            for j in mine:
                c = j + offset
                if not (0 <= c < len(new_lines)) or c not in kept:
                    continue
                cand, line = new_lines[c], new_lines[j]
                if cand == line or not _comparable(cand):
                    continue
                if _opens_note(line) and not _opens_note(cand):
                    continue
                s = twin_score(line, cand, threshold)
                if s:
                    side.append(Twin(line, cand, round(s, 3), j, c))
            if len(side) > len(best_side):
                best_side = side
        if best_side and len(best_side) / len(mine) >= RUN_SHARE:
            out.extend(best_side)
    return tuple(out)


def replacements(old_lines: Sequence[str], new_lines: Sequence[str],
                 threshold: float = TWIN_MIN) -> Tuple[Replacement, ...]:
    """Base lines changed IN PLACE: gone, with a near-twin standing at the
    same position of the replaced run. Says nothing about whether the change
    was sanctioned — the caller reads that with the monitor's own rule."""
    out: List[Replacement] = []
    for op, i1, i2, j1, j2 in _opcodes(old_lines, new_lines):
        if op != "replace":
            continue
        for m in range(min(i2 - i1, j2 - j1)):
            a, b = old_lines[i1 + m], new_lines[j1 + m]
            if _comparable(a) and _comparable(b):
                s = twin_score(a, b, threshold)
                if s:
                    out.append(Replacement(a, b, round(s, 3)))
    return tuple(out)


def text_twins(old_text: str, new_text: str,
               threshold: float = TWIN_MIN) -> Tuple[Twin, ...]:
    """`twins` over two whole texts, line-ending normalised."""
    return twins(old_text.replace("\r\n", "\n").split("\n"),
                 new_text.replace("\r\n", "\n").split("\n"), threshold)
