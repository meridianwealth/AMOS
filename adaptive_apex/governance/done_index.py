r"""Is this item actually built, or does a register only say so?

`REG-36a`'s build, stated in the build order as three lines:

      for each item id in the build order:
        does an addendum claim it BUILT?           (the claim)
        does a commit touch the file it names?     (the verification)
        -> BUILT-AND-VERIFIED / CLAIMED-NOT-VERIFIED / NOT CLAIMED

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** nothing verifies a done-claim. `tools/capability_inventory.py`
is generated and answers *"does this capability exist?"* for CODE; nothing
answers *"was this ITEM built?"*, and the two are different questions because
an item can be built without adding a capability and a capability can exist
for other reasons.

**What the system does today in its absence:** a hand-maintained DONE
section, which is the thing that drifts — *"it drifted within one day of the
build it omits."* Item 32a was built on 2026-09-24 in commit `9b0f0a2` and
marked inside the INTRADAY section rather than under DONE, so **a fresh
session reading the section titled DONE would conclude 32a is unbuilt and
rebuild it.** That is the 2026-08-25 failure shape — four things rebuilt
because nobody knew they were there — with the marking present but in the
wrong place.

**A BUILT claim with no commit touching the named file is a FALSE DONE**, and
it does damage in both directions: rebuilt work, or work believed done that
never happened.

WHY THE CLAIM IS READ FROM A COLUMN AND NOT FROM PROSE
========================================================
`REG-35e`'s break-test established that a claim cannot be recognised by its
words: a keyword gate over broken/defect/wrong was silent on all six real
false alarms. The same finding binds here. **So the claim is not detected in
prose.** It is read from the register's own `Status` or `State` column, which
is a controlled vocabulary in a structured position — the authoritative place
a row says what it is. Free text in the row is used only to find FILES, never
to decide whether a claim was made.

GENERATED, NEVER HAND-MAINTAINED
==================================
On `CLAUDE.md`'s own stated reason for the capability inventory: *"unlike a
written list it cannot go stale and tell you the opposite."* The `DONE`
section becomes emitted rather than written, and the build order stops being
able to drift about what is done.

WHAT THIS DOES THAT THE PIN DOES NOT REQUIRE
==============================================
The pin is two cases: a planted claim with no commit reads
CLAIMED-NOT-VERIFIED, and 32a reads BUILT-AND-VERIFIED against `9b0f0a2`.
Beyond that:

  1. **A BUILT claim that names NO file at all is CLAIMED-NOT-VERIFIED**,
     not skipped. A claim with nothing to check is not a verified claim, and
     skipping it would make the emptiest claims the safest ones.
  2. **It follows the claim's cited addendum to its `FILES:` line.** Most
     rows name their evidence there rather than in the register, so a check
     reading only the row would find nothing and call every honest row
     unverified.
  3. **It reports WHICH commit satisfied the claim**, so a reader can follow
     the verification instead of trusting a tick.

THE HONEST FLOOR — `REG-36b`, AND IT IS PART OF THIS MODULE'S CONTRACT
========================================================================
Measured in the build order: of the addenda then on record, only about a
quarter carried a `RULINGS` line and a sixth a `FILES` line. **Those are the
structured seams this reads, and three quarters of the record does not carry
them.** So this works FORWARD and not backward, and no retrofit is proposed —
claiming one would be the bigger error. Every row built before the convention
is `NOT CLAIMED` here and stays grep-only, which is a statement about this
tool's reach and not about the row.

THE DATE FALLBACK'S LIMIT, MEASURED AND STATED
================================================
Where a row names no commit, verification falls back to *"a commit touching
a named file, dated on or after the claim"*. **That cannot separate two
commits made the same day.** Measured here: `REG-36a`'s row verified against
`ae8dc15`, a commit from earlier the same day that touches
`adaptive_apex/governance/id_registry.py` — a file the claim's addendum
legitimately names, changed by a different act.

**NARROWED 2026-09-25, the day after it was written, because it bit.** A
later build touched the same file and "newest commit on or after the date"
handed 32a's credit to it. The rule is now the EARLIEST commit on or after
the claim, which is the one that can have done the work a claim of that date
describes. **What remains is genuinely narrow:** two commits on ONE day
touching ONE named file are still indistinguishable, and nothing day-grained
can separate them.

**It does not touch what the item asks for:** a BUILT claim with NO commit
touching any named file is still refused, which is the false-done the row
exists to catch. The precise form is the named-commit path, which is why
`REG-37c`'s schema says the `Verified by` column holds *"the COMMIT"*. A row
that names its commit gets the exact check; a row that does not gets the
day-grained one and this paragraph.

DETERMINISM
-------------
Git is read; the wall clock is not. Every date in a verdict comes from the
register's own text or from a commit, never from `today`.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .citation_check import resolve_code_path
from .id_registry import DEFAULT_VAULT, build_index

REPO_ROOT = Path(__file__).resolve().parents[2]

#: The controlled token. Upper-case deliberately: the registers write a status
#: in capitals, and a case-insensitive match would read the word "built"
#: occurring in ordinary prose inside a Status cell as a claim.
BUILT = "BUILT"

#: `**BUILT 2026-09-25**`, `✅ **BUILT 2026-09-24**`.
BUILT_DATE = re.compile(r"\bBUILT\s+(\d{4}-\d{2}-\d{2})\b")

#: `(addendum 413)`, `addendum 414`, `addenda 405-412`.
ADDENDUM_REF = re.compile(r"addend(?:um|a)\s+(\d{2,4})", re.I)

#: A backticked python path.
PY_PATH = re.compile(r"`([A-Za-z0-9_./-]+\.py)`")

#: A backticked short commit hash. Seven is git's usual abbreviation; the
#: lower bound stops it matching ordinary hex-looking words.
COMMIT_REF = re.compile(r"`([0-9a-f]{7,40})`")

#: The `FILES.` / `FILES:` line an addendum ends with. Both spellings occur.
FILES_LINE = re.compile(r"^FILES[.:]\s*(.*)$", re.M | re.I)

BUILT_AND_VERIFIED = "BUILT-AND-VERIFIED"

#: **A FOURTH STATE THE ITEM DID NOT NAME, AND IT HAD TO EXIST.** A row is
#: marked BUILT before the commit that proves it, because the row and the
#: code go in ONE commit. Without this, the suite went red in the window
#: between writing the row and committing it — a check firing on correct
#: behaviour, which is the failure mode that gets checks muted and which
#: `REG-35e`'s break-test named twice.
#:
#: It is NOT a weakening. The files must still be named and must still
#: exist, and git must show real work against them. A claim whose files show
#: neither a commit nor a working-tree change is still CLAIMED-NOT-VERIFIED.
CLAIMED_UNCOMMITTED = "CLAIMED-UNCOMMITTED"
CLAIMED_NOT_VERIFIED = "CLAIMED-NOT-VERIFIED"
NOT_CLAIMED = "NOT-CLAIMED"

#: **A FIFTH STATE, AND THE SUITE FOUND IT RATHER THAN THE DESIGN.** L08
#: (fault CL-107) made `Issuance.cell` RAISE on a row whose width differs from
#: its header's, instead of serving a value read from the wrong column. This
#: module reads `cell("Status")` over EVERY issuance, so five mis-shaped rows in
#: `retired-items.md` turned the whole index into an exception — a tool that
#: answers *"what is BUILT"* returning nothing at all. The fold measured a blast
#: radius of 28 call sites by name and shipped the refusal without auditing
#: them; this is the first of those sites, and the full-suite run is what caught
#: it.
#:
#: **IT IS NOT `NOT_CLAIMED`, and that distinction is the whole point.**
#: `NOT_CLAIMED` asserts something about the row's content — that its status
#: column carries no BUILT token. On a mis-shaped row NOTHING was read, so
#: claiming that would be the shifted value in a different costume: a verdict
#: presented as a reading when there was no reading. The row is reported,
#: by name, as a row this tool cannot grade.
ROW_UNREADABLE = "ROW-UNREADABLE"


@dataclass(frozen=True)
class DoneVerdict:
    item: str
    state: str
    claimed_on: Optional[str]
    addenda: tuple
    files: tuple
    commit: Optional[str]
    why: str
    register: str
    line: int


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=REPO_ROOT, text=True,
                              capture_output=True, timeout=30).stdout.strip()
    except Exception:                                          # pragma: no cover
        return ""


#: Path resolution is `citation_check.resolve_code_path`, not a second copy.
#: **Two modules in one package resolving paths two different ways is R-002's
#: shape, and it produced exactly that on 2026-09-25:** this module learned to
#: resolve a bare basename and `citation_check` did not, so one accepted
#: `loop_background.py` as evidence while the other refused it as a citation,
#: on the same day and in the same addendum. One resolver, imported.
_resolve = resolve_code_path


def _addendum_files(ledger: str, number: int) -> tuple:
    """The `FILES.` line of one addendum, as resolved paths.

    Reads the addendum's own structured seam rather than its prose. Where the
    line is absent the result is empty and the caller says so — that is
    `REG-36b`'s floor showing through, not a failure to look.
    """
    from .citation_check import split_addenda
    out = []
    for addendum in split_addenda(ledger):
        if addendum.number != number:
            continue
        for m in FILES_LINE.finditer(addendum.text):
            tail = addendum.text[m.start():m.start() + 1200]
            for tok in PY_PATH.findall(tail):
                rel = _resolve(tok)
                if rel:
                    out.append(rel)
    return tuple(dict.fromkeys(out))


def _touched_since(rel: str, date: str) -> Optional[str]:
    """The EARLIEST commit touching `rel` on or after `date`, if any.

    **Earliest, not newest, and the change was forced by the limit biting.**
    A claim dated 2026-09-24 says the build landed then, so the FIRST commit
    on or after that date touching the file is the one that did it; a later
    commit touching the same file is a different act.

    Measured 2026-09-25: item 32a verified against `9b0f0a2` until a build
    two rows later touched `scripts/loop_background.py` again, at which point
    "newest" answered `0ff3939` — still BUILT-AND-VERIFIED, still right by
    the letter, and naming the wrong commit. **That is the day-grained
    weakness recorded as a stated limit the day before, biting the next
    day.** Earliest does not remove the weakness — two commits on ONE day
    touching one file are still indistinguishable — but it removes every
    case where a LATER day's work steals the credit, which was all of them.
    """
    out = _git("log", f"--since={date}T00:00:00", "--reverse",
               "--format=%h", "--", rel)
    return out.splitlines()[0].strip() if out else None


def _dirty() -> set:
    """Files git reports as changed or untracked in the working tree."""
    out = _git("status", "--porcelain")
    paths = set()
    for line in out.splitlines():
        rel = line[3:].strip().strip('"')
        if " -> " in rel:                          # a rename
            rel = rel.split(" -> ")[-1]
        if rel:
            paths.add(rel)
    return paths


def _commit_touches(commit: str, files: tuple) -> Optional[str]:
    names = _git("show", "--name-only", "--format=", commit)
    if not names:
        return None
    touched = {n.strip() for n in names.splitlines() if n.strip()}
    for rel in files:
        if rel in touched:
            return rel
    return None


def verify_item(issuance, ledger: str) -> DoneVerdict:
    # L08 / CL-107: ask BEFORE reading. A row whose columns cannot be located
    # has no Status cell to fetch, and `cell()` raises rather than guess.
    if not getattr(issuance, "shape_ok", True):
        return DoneVerdict(
            issuance.qualified, ROW_UNREADABLE, None, (), (), None,
            "this row's width differs from its header's, so no column can be "
            "located and NOTHING was read — not a reading that it is "
            "unclaimed. A literal pipe inside a cell must be written `\\|`; "
            "the row is declared in id_registry.MISSHAPED_ROWS",
            issuance.register, issuance.line)
    status = issuance.cell("Status") or issuance.cell("State")
    row = " ".join(issuance.cells) if issuance.cells else issuance.text

    if BUILT not in status:
        return DoneVerdict(issuance.qualified, NOT_CLAIMED, None, (), (),
                           None, "no BUILT token in the row's status column",
                           issuance.register, issuance.line)

    m = BUILT_DATE.search(status)
    claimed_on = m.group(1) if m else None
    addenda = tuple(sorted({int(n) for n in ADDENDUM_REF.findall(status)}))

    files = [rel for rel in (_resolve(t) for t in PY_PATH.findall(row)) if rel]
    for number in addenda:
        files.extend(_addendum_files(ledger, number))
    files = tuple(dict.fromkeys(files))

    if not files:
        return DoneVerdict(
            issuance.qualified, CLAIMED_NOT_VERIFIED, claimed_on, addenda, (),
            None,
            "claims BUILT and names no file, in the row or in any addendum "
            "it cites. A claim with nothing to check is not a verified one",
            issuance.register, issuance.line)

    for commit in COMMIT_REF.findall(row):
        hit = _commit_touches(commit, files)
        if hit:
            return DoneVerdict(
                issuance.qualified, BUILT_AND_VERIFIED, claimed_on, addenda,
                files, commit, f"named commit {commit} touches {hit}",
                issuance.register, issuance.line)

    if claimed_on:
        for rel in files:
            commit = _touched_since(rel, claimed_on)
            if commit:
                return DoneVerdict(
                    issuance.qualified, BUILT_AND_VERIFIED, claimed_on,
                    addenda, files, commit,
                    f"commit {commit} touches {rel} on or after {claimed_on}",
                    issuance.register, issuance.line)
        dirty = _dirty() & set(files)
        if dirty:
            return DoneVerdict(
                issuance.qualified, CLAIMED_UNCOMMITTED, claimed_on, addenda,
                files, None,
                f"{sorted(dirty)[0]} is changed in the working tree and not "
                f"yet committed — the row and its code go in ONE commit, so "
                f"this is the window before that commit, not a false done",
                issuance.register, issuance.line)
        return DoneVerdict(
            issuance.qualified, CLAIMED_NOT_VERIFIED, claimed_on, addenda,
            files, None,
            f"claims BUILT on {claimed_on} and no commit touches any of the "
            f"{len(files)} file(s) it names on or after that date, and none "
            f"of them is changed in the working tree either",
            issuance.register, issuance.line)

    return DoneVerdict(
        issuance.qualified, CLAIMED_NOT_VERIFIED, None, addenda, files, None,
        "claims BUILT with no date, so there is nothing to verify the "
        "commits against", issuance.register, issuance.line)


def build_done_index(vault: Optional[Path] = None,
                     ledger: Optional[str] = None) -> tuple:
    """Every issuance with a row, verified. Generated — never hand-written."""
    from .citation_check import ledger_text
    text = ledger if ledger is not None else ledger_text()
    index = build_index(vault or DEFAULT_VAULT)
    return tuple(verify_item(i, text) for i in index.issuances if i.cells)


def claimed(verdicts) -> tuple:
    # ROW_UNREADABLE is excluded for the same reason NOT_CLAIMED is, and NOT by
    # being folded into it: this tool does not know whether such a row claims
    # anything. `unreadable()` below is how it stays visible instead of silent.
    return tuple(v for v in verdicts
                 if v.state not in (NOT_CLAIMED, ROW_UNREADABLE))


def unreadable(verdicts) -> tuple:
    """The rows this tool refuses to grade, by name.

    Without this accessor the refusal would be a silence, and the estate's own
    line on that is *"not graded is a condition, not a silence"*.
    """
    return tuple(v for v in verdicts if v.state == ROW_UNREADABLE)


def uncommitted(verdicts) -> tuple:
    return tuple(v for v in verdicts if v.state == CLAIMED_UNCOMMITTED)


def false_dones(verdicts) -> tuple:
    """The one state that causes damage in both directions."""
    return tuple(v for v in verdicts if v.state == CLAIMED_NOT_VERIFIED)
