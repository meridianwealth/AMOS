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

F21 (2026-10-06) — TWO READINGS THE ABOVE PROMISED AND THE CODE DID NOT DO
=============================================================================
* **CL-111 — the claim is the Status cell's LEADING word** (`declared_state`),
  as the section above always said; the code read a substring, and four rows
  that declare OPEN graded DONE. A row that declares open and says a part is
  built is reported by `part_built()`, never graded done.
* **CL-101 — the credited commit's content must SURVIVE** at the graded
  revision, by line provenance (`git blame -w -M`). A reverted build no
  longer verifies; a claim dated before its code landed is refused with the
  surviving later commit named. Grading at a past revision (`rev=`) is how
  the break test replays the logged instance at `e0eef19`.

Both are pinned two ways in `tests/test_done_index.py` and gated by
`scripts/mc_f21_governance_tooling.py`; the record is the F21 addendum.

F56 (2026-10-09) — A COMMIT VERIFIES A CLAIM IT CAN CONTAIN, AND SAYS HOW
==========================================================================
CL-160: the verification asked whether a commit TOUCHED a file the claim
names, never whether it could CONTAIN the claim, so on a file several
sessions commit daily it was close to automatic. Measured 2026-10-09: five
rows read BUILT-AND-VERIFIED while naming a module NO commit had ever held —
four credited to `346b10c`, a WIP snapshot hours older than the builds.

* **A named file no commit has held refuses the credit** (`_never_held`).
  Work in a file no commit holds is in no commit, whatever commit touched the
  claim's other files — an impossibility, the kind SZZ uses to rule a
  candidate out. On disk it is CLAIMED-UNCOMMITTED; at a past revision, or
  gone, CLAIMED-NOT-VERIFIED.
* **Among a day's commits, one that NAMES the claim is preferred**
  (`_subject_ties`): its SUBJECT carries the row's id, its Seq or an addendum
  its Status cites. Never the body — bodies here name addenda that are
  expressly NOT in the commit. This narrows the day-grained limit above; it
  never requires a link, because links are incomplete and biased (Bird et al.
  2009) and a required one would refuse 56 of 160 real builds here.
* **Every credit says how it was earned** (`basis`): NAMED, LINKED or TOUCH.
  A TOUCH credit is listed by `touch_only()` — the residual, stated: a claim
  naming only shared files, whose own edits sit uncommitted beside a peer's
  commit to the same file, still verifies by touch. No file-level reader can
  separate those; refusing on a dirty file was MEASURED to refuse 97 of 160
  real builds and was dropped. The exact repair is the one above: name the
  commit in the row.

Pinned in `tests/test_done_index.py`, gated by `scripts/mc_f56_done_credit.py`;
the research is `research/R-F56-done-credit.md`.

DETERMINISM
-------------
Git is read; the wall clock is not. Every date in a verdict comes from the
register's own text or from a commit, never from `today`.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import git_env
from .citation_check import resolve_code_path
from .id_registry import DEFAULT_VAULT, build_index

REPO_ROOT = Path(__file__).resolve().parents[2]

#: The controlled token. Upper-case deliberately: the registers write a status
#: in capitals, and a case-insensitive match would read the word "built"
#: occurring in ordinary prose inside a Status cell as a claim.
BUILT = "BUILT"

#: **F21 / CL-111 (2026-10-06): THE CLAIM IS THE STATUS CELL'S LEADING WORD.**
#: The docstring above always said the claim is read from a controlled
#: vocabulary in a structured position, and the code asked `BUILT in status` —
#: a SUBSTRING anywhere in the cell. Measured 2026-10-06 over 391 rows: four
#: rows whose Status DECLARES itself open (`CR-PILOT-TRADE-UNIT`,
#: `CR-PIT-REPLAY`, `CL-93`: *"OPEN — mechanism BUILT 2026-10-05 …"*; `CL-95`:
#: *"record BUILT …; wiring OPEN"*) graded BUILT-AND-VERIFIED, i.e. DONE,
#: because a part of each is built and the cell says so in prose.
#: `test_no_row_in_the_register_is_a_false_done` could not see it: it asks
#: whether a claim is BACKED, and these were backed — the defect was in
#: whether a claim was MADE.
#:
#: The leading word is `tools/register.py`'s rule for "is this row settled"
#: (`_is_settled`, measured there on 2026-10-01 for the same reason), and the
#: vocabulary is `tests/test_register_schema_conformance.py`'s. What is
#: skipped before the word is decoration only: emphasis, a check-box glyph, an
#: emoji — and a STRUCK span, because the ledger's own rule is that struck
#: text is retracted, so `~~OPEN~~ BUILT 2026-…` declares BUILT.
_STRUCK = re.compile(r"~~.*?~~", re.S)
_LEAD_WORD = re.compile(r"[A-Za-z][A-Za-z-]*")


def declared_state(status: str) -> str:
    """The word a Status cell DECLARES, upper-cased; '' when it has none.

    The first alphabetic token after struck spans are removed. Hyphenated
    vocabulary (`OPEN-NOT-BLOCKING`) is one word. Nothing after the first
    word is read, so prose further along the cell cannot make a claim.
    """
    m = _LEAD_WORD.search(_STRUCK.sub(" ", status or ""))
    return m.group(0).upper() if m else ""

#: `**BUILT 2026-09-25**`, `✅ **BUILT 2026-09-24**`.
#: *Dated note, 2026-12-03 (F22 / CL-1050, session A5):* ~~a date read only
#: directly after BUILT~~ - struck: `BUILT PROVISIONAL 2026-12-03` read as an
#: undated claim, and the shared false-done test went red for every peer three
#: times in two days (CL-729, L10, CL-813). ONE upper-case status word (an
#: optional comma after it) may stand between BUILT and its date; a lower-case
#: prose word ("BUILT by A5 on ...") still dates nothing.
BUILT_DATE = re.compile(r"\bBUILT\s+(?:[A-Z][A-Z-]+,?\s+)?(\d{4}-\d{2}-\d{2})\b")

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

#: **A SIXTH STATE: GIT DID NOT ANSWER (F22 / CL-1040, 2026-12-03).** Every
#: git read here returned "" when git timed out (30 s) or failed, and an empty
#: answer read as git's answer: "no commit ever held this file", "no commit
#: touched it since", "no line of that commit survives". Under load a tracked,
#: clean file graded CLAIMED-UNCOMMITTED (`scripts/mc_cost_block_symbol_ns.py`,
#: measured by A7 on 2026-12-02), and the empty answer was CACHED for every
#: later row of the index. CL-101's own rule is that a refusal rests on what
#: git SAID. So a row whose grading met a git call that did not answer, and
#: would otherwise be REFUSED (CLAIMED-NOT-VERIFIED or CLAIMED-UNCOMMITTED),
#: reads GIT-UNANSWERED: not a false done and not a pass, listed by
#: `unanswered()`, excluded from `claimed()` as ROW-UNREADABLE is. A
#: BUILT-AND-VERIFIED verdict rests on an answer git gave and stands. A failed
#: answer is never cached. LIMIT: a non-zero exit is read as silence only where
#: the question cannot legitimately fail (the graded revision's tree and
#: history); elsewhere (blame of a deleted path, rev-parse of a vault commit)
#: only a timeout or a failure to run counts.
GIT_UNANSWERED = "GIT-UNANSWERED"

#: How many git calls have not answered since import. A row compares it before
#: and after its own grading; it is never reset, so only its movement is read.
_UNANSWERED = [0]

#: The return code of the newest `_git_rc` call (None: no answer). The readers
#: below call `_git`, the one seam CL-698's cost plants count calls through, and
#: read the code here, so counting a call and reading its answer stay one call.
_LAST_RC: list = [0]


def _not_answered() -> None:
    _UNANSWERED[0] += 1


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
    #: F21 / CL-111: the word the Status cell declares (`declared_state`).
    #: Defaulted so a verdict built before the field existed still compares.
    declared: str = ""
    #: F21 / CL-111: True when the cell declares something OTHER than BUILT
    #: and still carries a BUILT token in its prose — a row that says a PART
    #: of it is built. Not graded as done; reported by `part_built()`.
    built_in_prose: bool = False
    #: F56 / CL-160: how the credited commit was tied to the claim — NAMED (the
    #: row names it), LINKED (its subject names the row) or TOUCH (it touched a
    #: named file and nothing else ties it). '' when nothing was credited.
    basis: str = ""


#: F56 / CL-160 — the three ways a credit is earned, strongest first.
BASIS_NAMED = "NAMED"
BASIS_LINKED = "LINKED"
BASIS_TOUCH = "TOUCH"


def _git(*args: str) -> str:
    return _git_rc(*args)[1]


def _git_rc(*args: str) -> tuple:
    """(return code, stripped stdout); (None, "") when git could not be run or timed out."""
    try:
        r = subprocess.run(["git", *args], cwd=REPO_ROOT, text=True,
                           encoding="utf-8", errors="replace",
                           capture_output=True, timeout=30)
        _LAST_RC[0] = r.returncode
        return r.returncode, r.stdout.strip()
    except Exception:                                          # timeout, or git could not run
        _not_answered()                                        # F22 / CL-1040: said, never read as an answer
        _LAST_RC[0] = None
        return None, ""


#: **F21 / CL-101 (2026-10-06): A COMMIT VERIFIES A CLAIM ONLY IF SOMETHING
#: IT WROTE IS STILL IN THE REVISION BEING GRADED.** Before this, the earliest
#: commit on or after the claim touching a named file verified it, and nothing
#: asked whether that commit's content survived. Measured on the fault row:
#: `a01186d` added `scripts/mc_cost_block_symbol_ns.py` and `e0eef19` deleted
#: it one minute later, so at `e0eef19` a claim crediting `a01186d` read
#: BUILT-AND-VERIFIED over a file that did not exist.
#:
#: Survival is LINE PROVENANCE — `git blame -w -M` attributes each line of the
#: file at the graded revision to the commit that last wrote it, the SZZ
#: family's primitive (research/R-F21-governance-tooling.md §2). `-w` and
#: `-M` keep whitespace changes and in-file moves from stealing attribution.
#: Its known bias is toward reading a commit GONE when a later commit rewrote
#: every line it wrote (a reformat); that direction produces a refusal a human
#: reads, never a silent pass, and it was measured at **0 of 137** live
#: verdicts on 2026-10-06. A commit that only DELETED lines can never show
#: provenance and so never verifies by survival — stated, not hidden.
#:
#: **Only a SUBSTANTIVE line counts** (research note §2, B-SZZ's measured
#: false-survive mode): a blank line, a lone bracket or an import outlives a
#: hand revert of the work around it, so a reverted commit owning one of
#: those would read as surviving. A line counts when it carries a word and is
#: not an import statement.
_BLAME_CACHE: dict = {}
_TRIVIAL = re.compile(r"^\s*(?:$|[^\w]*$|import\s|from\s+\S+\s+import\s)")


#: **F118 / CL-1024 (session A7, 2026-12-02): THE BLAME IS CACHED ON DISK, BY
#: COMMIT AND FILE.** Profiled on the live register (1,398 verdicts), 234 of the
#: index's 314 s was this function, and `_BLAME_CACHE` lives in process memory, so
#: every pytest process that builds the index (`tests/test_register_row_shape.py`'s
#: fixture, in every state and mode of `scripts/mc_f100_vault_readers.py`) paid it
#: again (research/R-CL990-1-breach-cures-four-steps.md section 7). A blame of one
#: file at one COMMIT never changes, so the entry is keyed by the RESOLVED commit
#: id, the path and the blame arguments: never by a clock, never by a ref name.
#: A changed blob is a new commit and so a new key. An entry that cannot be read,
#: or names another commit, path, argument list or format, is a MISS. A blame that
#: failed (non-zero exit, timeout) is never stored. The store sits outside the
#: tree and outside every root the suite's store guard refuses (`data/`,
#: `artifacts/`), so the suite and the gates can fill it: `AMOS_BLAME_CACHE`
#: names it, "off" disables it, and the default is the user's local cache folder.
BLAME_CACHE_ENV = "AMOS_BLAME_CACHE"
BLAME_ARGS = ("blame", "-w", "-M", "--porcelain")
_BLAME_FORMAT = 1
_HEX40 = re.compile(r"^[0-9a-f]{40}$")
#: the commit each graded revision resolved to, keyed by (repository, revision). Only `build_done_index`
#: pins it, once per index, so the disk cache serves an index build; a direct `verify_item` or `_survives`
#: call (a replay, a test) blames as before, with no extra git call.
_REV_CACHE: dict = {}


def _pin_rev(rev: str) -> None:
    """Resolve the revision an index grades, once, for the disk cache (CL-1024)."""
    if blame_cache_dir() is not None:
        _REV_CACHE[(str(REPO_ROOT), rev)] = _git("rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}")


def blame_cache_dir() -> Optional[Path]:
    v = os.environ.get(BLAME_CACHE_ENV, "").strip()
    if v.lower() == "off":
        return None
    if v:
        return Path(v)
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".cache")
    return Path(base) / "amos" / "blame_cache"


def _disk_entry(d: Path, full: str, rel: str) -> Path:
    h = hashlib.sha256(f"{_BLAME_FORMAT}\0{full}\0{rel}\0{' '.join(BLAME_ARGS)}".encode("utf-8")).hexdigest()
    return d / f"{h}.json"


def _disk_read(d: Path, full: str, rel: str) -> Optional[frozenset]:
    try:
        obj = json.loads(_disk_entry(d, full, rel).read_text(encoding="utf-8"))
    except Exception:
        return None
    if (not isinstance(obj, dict) or obj.get("format") != _BLAME_FORMAT or obj.get("commit") != full
            or obj.get("path") != rel or obj.get("args") != list(BLAME_ARGS)):
        return None
    found = obj.get("found")
    if not isinstance(found, list) or not all(isinstance(x, str) and _HEX40.match(x) for x in found):
        return None
    return frozenset(found)


def _disk_write(d: Path, full: str, rel: str, found: frozenset) -> None:
    target = _disk_entry(d, full, rel)
    tmp = target.with_name(f"{target.stem}.{os.getpid()}.tmp")
    try:
        d.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps({"format": _BLAME_FORMAT, "commit": full, "path": rel,
                                   "args": list(BLAME_ARGS), "found": sorted(found)}), encoding="utf-8")
        os.replace(tmp, target)
    except Exception:
        try:
            tmp.unlink()
        except Exception:
            pass


def _blamed_commits(rel: str, rev: str) -> frozenset:
    """Full hashes of every commit that wrote a SUBSTANTIVE line of `rel` at
    `rev`. Porcelain output: a header line per line group whose first field
    is the hash, then the line's content prefixed by a tab."""
    key = (rev, rel)
    if key not in _BLAME_CACHE:
        d = blame_cache_dir()
        full = _REV_CACHE.get((str(REPO_ROOT), rev), "") if d else ""
        cached = _disk_read(d, full, rel) if d and _HEX40.match(full or "") else None
        if cached is not None:
            _BLAME_CACHE[key] = cached
            return cached
        rc, out = _git_rc(*BLAME_ARGS, full or rev, "--", rel)
        found, current = set(), None
        if rc is None:                       # F22 / CL-1040: no answer, so nothing to keep
            return frozenset()
        for line in out.splitlines():
            if line.startswith("\t"):
                if current and not _TRIVIAL.match(line[1:]):
                    found.add(current)
                continue
            head = line.split(" ", 1)[0]
            if len(head) == 40 and all(c in "0123456789abcdef" for c in head):
                current = head
        _BLAME_CACHE[key] = frozenset(found)
        if d and rc == 0 and _HEX40.match(full or ""):
            _disk_write(d, full, rel, _BLAME_CACHE[key])
    return _BLAME_CACHE[key]


#: F22 / CL-698: a commit's full id, read once per index (1,227 uncached
#: `rev-parse` calls took 95 s of the measured build).
_FULL_CACHE: dict = {}


def _survives(commit: str, rel: str, rev: str) -> bool:
    if commit not in _FULL_CACHE:
        full = _git("rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
        rc = _LAST_RC[0]
        if rc is None:                       # F22 / CL-1040: never cache silence
            return False
        _FULL_CACHE[commit] = full
    full = _FULL_CACHE[commit]
    return bool(full) and full in _blamed_commits(rel, rev)


#: **F21 / CL-360 (2026-11-13): A CITED SHORT HASH IS A PREFIX WITH A SHELF
#: LIFE.** Git sizes its abbreviation to the object count (`core.abbrev`
#: auto), so a 7-character citation unique when written can later match a
#: second object. The named-commit path ran `git show <prefix>` with no type
#: hint, which git refuses when ANY object (a blob, a tree) shares the prefix,
#: and the refusal read as "names nothing", silently. A citation is now
#: resolved ONCE, among COMMITS only (`^{commit}`), to its full id; one that
#: two commits share reads AMBIGUOUS and the verdict says so; one this
#: repository never held (the register cites vault commits) reads ABSENT and
#: is skipped as before. research/R-F21-governance-tooling-ninth.md.
REF_RESOLVED, REF_AMBIGUOUS, REF_ABSENT = "RESOLVED", "AMBIGUOUS", "ABSENT"
_REF_CACHE: dict = {}


def resolve_ref(ref: str, repo=None) -> tuple:
    """(state, full commit id or None, candidate commit ids)."""
    root = str(repo) if repo is not None else str(REPO_ROOT)
    key = (root, ref)
    if key in _REF_CACHE:
        return _REF_CACHE[key]

    before = _UNANSWERED[0]

    def g(*args):
        try:
            return subprocess.run(["git", "-C", root, *args], text=True, encoding="utf-8",
                                  errors="replace", capture_output=True, timeout=30,
                                  env=git_env.scrubbed()).stdout.strip()
        except Exception:                                      # F22 / CL-1040
            _not_answered()
            return ""
    full = g("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    if full:
        out = (REF_RESOLVED, full, (full,))
    else:
        cands = tuple(sorted(
            oid for oid in g("rev-parse", f"--disambiguate={ref}").split()
            if g("cat-file", "-t", oid) == "commit"))
        if len(cands) >= 2:
            out = (REF_AMBIGUOUS, None, cands)
        elif len(cands) == 1:                                  # pragma: no cover
            out = (REF_RESOLVED, cands[0], cands)
        else:
            out = (REF_ABSENT, None, ())
    if _UNANSWERED[0] == before:             # F22 / CL-1040: an unanswered reading is not kept
        _REF_CACHE[key] = out
    return out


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

    **F21 / CL-101: and its content must SURVIVE at the graded revision.**
    The candidates are the commits on the FIRST DAY any commit touched the
    file on or after the claim — the day-grained unit this docstring already
    declares indistinguishable — and the earliest of them with a line still
    attributed to it by blame is credited. A commit on a LATER day is not
    tried: that is the 2026-09-25 narrowing, and widening it here would let
    any later edit to a busy file stand in for a reverted build.
    """
    return _touched_since_detail(rel, date)[0]


def _touched_since_detail(rel: str, date: str, rev: str = "HEAD") -> tuple:
    """(credited commit or None, the first-day commits that did NOT survive,
    the earliest LATER-day commit that does survive or None).

    The third value is never credited — it is a hint for the refusal message:
    a claim dated before its code landed (measured: `CP-SYMBOL-NS`, dated
    2026-10-03, code first committed in `948fce9` on 2026-10-05) is repaired
    by naming that commit in the row, which the named-commit path verifies.
    """
    rows = [(h, d) for h, d, _ in _commits_since(rel, date, rev)]
    if not rows:
        return None, (), None
    first_day = rows[0][1]
    gone = []
    for short, day in rows:
        if day != first_day:
            break
        if _survives(short, rel, rev):
            return short, tuple(gone), None
        gone.append(short)
    later = next((s for s, day in rows
                  if day != first_day and _survives(s, rel, rev)), None)
    return None, tuple(gone), later


#: **F56 / CL-160: A COMMIT CANNOT CONTAIN WORK IN A FILE NO COMMIT HAS HELD.**
#: The verification credited the earliest surviving commit touching ANY named
#: file, so a claim naming a shared file and a new module was verified by a
#: peer's commit to the shared file while the module was untracked. Measured
#: 2026-10-09 on five rows (research/R-F56-done-credit.md §1); `346b10c`, a WIP
#: snapshot hours older than four of the builds, verified four of them.
#:
#: The test is an IMPOSSIBILITY, not a likelihood — the kind Śliwerski,
#: Zimmermann & Zeller (2005) use to rule a candidate out: a file absent from
#: the graded revision's tree with no commit reachable from it ever touching
#: the path has never been in any commit, so nothing a commit holds is the
#: work done in it. A file once held and later deleted is NOT never-held;
#: that is CL-101's survival question, answered above.
_TREE_CACHE: dict = {}
_SUBJECT_CACHE: dict = {}


def _held_at(rev: str) -> frozenset:
    if rev not in _TREE_CACHE:
        out = _git("ls-tree", "-r", "--name-only", rev)
        rc = _LAST_RC[0]
        held = frozenset(ln.strip() for ln in out.splitlines() if ln.strip())
        if rc != 0:                          # F22 / CL-1040: the graded tree cannot fail to list
            if rc is not None:
                _not_answered()
            return held
        _TREE_CACHE[rev] = held
    return _TREE_CACHE[rev]


def _never_held(rel: str, rev: str) -> bool:
    """True when no commit reachable from `rev` has ever touched `rel`.
    F22 / CL-698: answered from the one history read (`_path_log`), which
    lists a deletion's path too (`--no-renames`)."""
    if rel in _held_at(rev):
        return False
    log = _path_log(rev)
    if log is None:                                    # pragma: no cover
        out = _git("log", "-1", "--format=%h", rev, "--", rel)
        rc = _LAST_RC[0]
        if rc != 0:                          # F22 / CL-1040: no answer is not "never held"
            if rc is not None:
                _not_answered()
            return False
        return not out
    return rel not in log


#: **F22 / CL-698 (2026-11-13): ONE READING OF HISTORY PER GRADED REVISION,
#: NOT ONE PER FILE PER ROW.** Every BUILT row asked git, per named file,
#: `git log <rev> --since=<date> -- <file>`: measured on the live register at
#: wt-A5 (research/R-F22-cl698-cl700.md, Part B), 2,057 such calls took
#: 733 s of a 1,121 s build, and 463 `log -1` calls for `_never_held` 43 s
#: more. Each is a subprocess walking the same history. The history is now
#: read ONCE per revision (`--name-only --no-renames`, so a rename or a
#: deletion lists the path it left as well as the one it reached;
#: `--diff-merges=combined`, so a merge lists a path only where it differs
#: from EVERY parent, which is when git's default path walk shows it) and
#: indexed by path, newest first in git's own walk order. A question about
#: (file, date) is answered by filtering that list on the committer time,
#: against local midnight of `date`, which is how git reads
#: `--since=<date>T00:00:00`.
#:
#: **Proved equal, not argued:** every (file, date) question one full build
#: of the live register asks was answered both ways and compared, along with
#: every `_never_held` question (research note, Part B, B6). **The stated
#: limit:** the equality is measured on this repository's history (2,645
#: commits, one merge). git's `--since` walk can stop early at a commit whose
#: date is out of order; the filter cannot, and where they would differ the
#: filter's answer is the one the docstrings above describe ("on or after").
_PATH_LOG_CACHE: dict = {}


def _path_log(rev: str) -> Optional[dict]:
    """{path: [(short, day, committer epoch), ...]}, newest first, for every
    commit reachable from `rev`; None if git could not be read."""
    if rev not in _PATH_LOG_CACHE:
        out = _git("log", rev, "--no-renames", "--diff-merges=combined",
                   "--name-only", "--format=\x01%h %cs %ct")
        rc = _LAST_RC[0]
        if rc is not None and rc != 0:       # F22 / CL-1040: the graded history cannot fail
            _not_answered()
        if rc != 0 or not out:
            return None
        log: dict = {}
        for block in out.split("\x01"):
            lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
            if not lines:
                continue
            head = lines[0].split()
            if len(head) != 3:
                continue
            entry = (head[0], head[1], int(head[2]))
            for path in dict.fromkeys(lines[1:]):
                log.setdefault(path, []).append(entry)
        _PATH_LOG_CACHE[rev] = log
    return _PATH_LOG_CACHE[rev]


def _local_midnight(date: str) -> Optional[int]:
    """The epoch of local midnight starting `date` (YYYY-MM-DD), as git reads
    `--since=<date>T00:00:00`; None for anything else."""
    import time
    try:
        return int(time.mktime(time.strptime(date, "%Y-%m-%d")))
    except (ValueError, OverflowError):
        return None


def _commits_since(rel: str, date: str, rev: str) -> list:
    """[(short, day, committer epoch), ...] OLDEST FIRST: the commits reachable
    from `rev` touching `rel` on or after local midnight of `date` — what
    `git log <rev> --since=<date>T00:00:00 --reverse -- <rel>` lists."""
    log = _path_log(rev)
    cut = _local_midnight(date)
    if log is None or cut is None:
        out = _git("log", rev, f"--since={date}T00:00:00", "--reverse",
                   "--format=%h %cs %ct", "--", rel)
        return [(r[0], r[1], int(r[2])) for r in
                (ln.split() for ln in out.splitlines() if ln.strip())
                if len(r) == 3]
    return [e for e in reversed(log.get(rel, ())) if e[2] >= cut]


def _subject(commit: str) -> str:
    """A commit's SUBJECT line — never its body.

    Measured 2026-10-09: bodies in this repo name addenda that are expressly
    NOT in the commit (`9440a34`: *"NOT in this commit: … addenda 657-660,
    662, 663"*), so a body match ties a claim to the commit that says it does
    not hold it. The subject is where the estate's convention names the act.
    """
    if commit not in _SUBJECT_CACHE:
        subject = _git("log", "-1", "--format=%s", commit)
        rc = _LAST_RC[0]
        if rc is None:                       # F22 / CL-1040: never cache silence
            return subject
        _SUBJECT_CACHE[commit] = subject
    return _SUBJECT_CACHE[commit]


def _subject_ties(commit: str, tokens: tuple, addenda: tuple) -> bool:
    """Does `commit`'s subject name the claim — its id or Seq as a whole
    token, or an addendum its Status cites as a whole number?"""
    subject = _subject(commit)
    for tok in tokens:
        if tok and re.search(r"(?<![\w-])" + re.escape(tok) + r"(?![\w-])",
                             subject):
            return True
    cited = set()
    for m in _SUBJECT_ADDENDA.finditer(subject):
        cited.update(int(n) for n in re.findall(r"\d{2,4}", m.group(1)))
    return bool(cited & set(addenda))


#: `addendum 658`, `Addendum 383:`, `addenda 599+601`, `addenda 405, 406` — the
#: numbers in the run that FOLLOWS the word, and only those: a bare number in
#: a subject is usually a count (`648 of 1,340`), never a citation.
_SUBJECT_ADDENDA = re.compile(
    r"addend(?:um|a)\s+((?:\d{2,4}(?:\s*(?:[,+&]|and)\s*(?=\d))?)+)", re.I)


#: A Seq as the live register writes it (`L31`, `I13`, `G01`, `X07`).
_SEQ = re.compile(r"^[A-Z]{1,3}\d{1,3}[a-z]?$")


def _claim_tokens(issuance) -> tuple:
    """The ids a commit subject may name this claim by: the qualified id and,
    where the register has one, its Seq. CL ids in the row's prose are NOT
    tokens — rows cite neighbouring faults, and that tied `CR-TRUSTED-PREFIX`
    to two other sessions' folds when measured."""
    seq = (issuance.cell("Seq") or "").strip("*` ")
    return tuple(t for t in (issuance.qualified,
                             seq if _SEQ.match(seq) else "") if t)


def _tied_first_day(files: tuple, date: str, rev: str, tokens: tuple,
                    addenda: tuple) -> Optional[tuple]:
    """(commit, file) for the earliest commit, among each named file's FIRST
    DAY of commits on or after `date`, whose subject names the claim and whose
    content survives at `rev`; None when no first-day commit is tied.

    The first day is the grain `_touched_since_detail` already declares
    indistinguishable, so this only ever chooses WITHIN it — a later day's
    commit is never reached, which keeps the 2026-09-25 narrowing.
    """
    best = None
    for rel in files:
        rows = _commits_since(rel, date, rev)
        if not rows:
            continue
        first_day = rows[0][1]
        for short, day, stamp in rows:
            if day != first_day:
                break
            if _subject_ties(short, tokens, addenda) \
                    and _survives(short, rel, rev):
                if best is None or int(stamp) < best[2]:
                    best = (short, rel, int(stamp))
                break
    return (best[0], best[1]) if best else None


def _clear_caches() -> None:
    """One reading of git per index, never a stale one."""
    _BLAME_CACHE.clear()
    _TREE_CACHE.clear()
    _SUBJECT_CACHE.clear()
    _REF_CACHE.clear()
    _PATH_LOG_CACHE.clear()
    _FULL_CACHE.clear()
    _REV_CACHE.clear()


def _dirty() -> set:
    """Files git reports as changed or untracked in the working tree.

    F56 (2026-10-09): read UNSTRIPPED. `_git` strips its output, and a
    porcelain line's status is two columns whose first is often a space, so
    the FIRST line `" M scripts/x.py"` arrived as `"M scripts/x.py"` and
    `line[3:]` read `"cripts/x.py"` — the first dirty file was always
    invisible. Found by `scripts/mc_f56_done_credit.py`'s dirty-refusal plant,
    which could not go RED; on this tree it was reading `.gitignore` as
    `gitignore`.
    """
    try:
        out = subprocess.run(["git", "status", "--porcelain"], cwd=REPO_ROOT,
                             text=True, encoding="utf-8", errors="replace",
                             capture_output=True, timeout=30).stdout
    except Exception:                                          # F22 / CL-1040
        _not_answered()
        out = ""
    paths = set()
    for line in out.splitlines():
        rel = line[3:].strip().strip('"')
        if " -> " in rel:                          # a rename
            rel = rel.split(" -> ")[-1]
        if rel:
            paths.add(rel)
    return paths


def _commit_touches(commit: str, files: tuple,
                    rev: str = "HEAD") -> Optional[str]:
    """A named file the named commit touched AND still has a line in at
    `rev` (F21 / CL-101: a named commit that was reverted names nothing)."""
    state, full, _cands = resolve_ref(commit)
    if state != REF_RESOLVED:
        return None
    commit = full                       # CL-360: the id, never the prefix
    names = _git("show", "--name-only", "--format=", commit)
    if not names:
        return None
    touched = {n.strip() for n in names.splitlines() if n.strip()}
    for rel in files:
        if rel in touched and _survives(commit, rel, rev):
            return rel
    return None


def verify_item(issuance, ledger: str, rev: str = "HEAD") -> DoneVerdict:
    """Grade one row. `rev` is the revision graded against — HEAD, except in
    a replay of history (F21's break test grades at `e0eef19`), where the
    working tree is not consulted because it belongs to a different revision.
    """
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
    declared = declared_state(status)
    asked = _UNANSWERED[0]                   # F22 / CL-1040: git calls not answered before this row

    # CL-360: a citation two commits share is NAMED, never read as silence.
    ambiguous = [c for c in dict.fromkeys(COMMIT_REF.findall(row))
                 if resolve_ref(c)[0] == REF_AMBIGUOUS]

    def verdict(state, claimed_on, addenda, files, commit, why, basis=""):
        if state in (CLAIMED_NOT_VERIFIED, CLAIMED_UNCOMMITTED) and _UNANSWERED[0] != asked:
            # F22 / CL-1040: a refusal must rest on what git said, not on its silence.
            return DoneVerdict(
                issuance.qualified, GIT_UNANSWERED, claimed_on, addenda, files, None,
                f"a git call this row's grading made did not answer (it timed out or failed), "
                f"so the {state} it would have read rests on git's silence, not on its answer "
                f"(CL-1040). Re-grade when git answers",
                issuance.register, issuance.line, declared=declared)
        if ambiguous and basis != BASIS_NAMED:
            why += (f". The row cites {', '.join(ambiguous)}, which is AMBIGUOUS: "
                    f"more than one commit in this repository begins with it, "
                    f"so it names none — cite more characters (CL-360)")
        return DoneVerdict(issuance.qualified, state, claimed_on, addenda,
                           files, commit, why, issuance.register,
                           issuance.line, declared=declared, basis=basis)

    # F21 / CL-111: the CLAIM is the declared word, never a token in prose.
    if declared != BUILT:
        in_prose = BUILT in status
        return DoneVerdict(
            issuance.qualified, NOT_CLAIMED, None, (), (), None,
            (f"the Status column declares {declared or 'no word'}; the BUILT "
             f"in its prose describes a PART, and a part is not the row — "
             f"see part_built()") if in_prose else
            "no BUILT token in the row's status column",
            issuance.register, issuance.line, declared=declared,
            built_in_prose=in_prose)

    m = BUILT_DATE.search(status)
    claimed_on = m.group(1) if m else None
    addenda = tuple(sorted({int(n) for n in ADDENDUM_REF.findall(status)}))

    files = [rel for rel in (_resolve(t) for t in PY_PATH.findall(row)) if rel]
    for number in addenda:
        files.extend(_addendum_files(ledger, number))
    files = tuple(dict.fromkeys(files))

    if not files:
        return verdict(
            CLAIMED_NOT_VERIFIED, claimed_on, addenda, (), None,
            "claims BUILT and names no file, in the row or in any addendum "
            "it cites. A claim with nothing to check is not a verified one")

    # F56 / CL-160: FIRST, and before the named-commit path too — a commit the
    # row names cannot hold a file no commit has ever held either.
    never = [rel for rel in files if _never_held(rel, rev)]
    if never:
        listed = ", ".join(never[:4]) + (" …" if len(never) > 4 else "")
        whose = (f"credit from a commit touching its other "
                 f"{len(files) - len(never)} file(s) would be credit for "
                 f"work that commit does not contain (CL-160)")
        on_disk = [rel for rel in never if (REPO_ROOT / rel).is_file()]
        if rev == "HEAD" and on_disk:
            return verdict(
                CLAIMED_UNCOMMITTED, claimed_on, addenda, files, None,
                f"{listed} is held by NO commit — it is in the working tree "
                f"only, so the work this claim names in it is in no commit "
                f"and {whose}. The row and its code go in ONE commit; this "
                f"is the window before that commit, not a false done")
        return verdict(
            CLAIMED_NOT_VERIFIED, claimed_on, addenda, files, None,
            f"{listed} is held by NO commit reachable from {rev}, so the "
            f"work this claim names in it is in no commit and {whose}")

    for commit in COMMIT_REF.findall(row):
        hit = _commit_touches(commit, files, rev)
        if hit:
            return verdict(
                BUILT_AND_VERIFIED, claimed_on, addenda, files, commit,
                f"named commit {commit} touches {hit} and still has a line "
                f"in it at {rev}", BASIS_NAMED)

    if claimed_on:
        tokens = _claim_tokens(issuance)
        tied = _tied_first_day(files, claimed_on, rev, tokens, addenda)
        if tied:
            commit, rel = tied
            return verdict(
                BUILT_AND_VERIFIED, claimed_on, addenda, files, commit,
                f"commit {commit} touches {rel} on or after {claimed_on} "
                f"and still has a line in it at {rev}; its subject names "
                f"this claim", BASIS_LINKED)
        gone_all, later_all = [], []
        for rel in files:
            commit, gone, later = _touched_since_detail(rel, claimed_on, rev)
            gone_all.extend(f"{g} on {rel}" for g in gone)
            if later:
                later_all.append(f"{later} on {rel}")
            if commit:
                return verdict(
                    BUILT_AND_VERIFIED, claimed_on, addenda, files, commit,
                    f"commit {commit} touches {rel} on or after {claimed_on} "
                    f"and still has a line in it at {rev}; NOTHING ties that "
                    f"commit to this claim — its subject names neither "
                    f"{' nor '.join(tokens) or 'the row'} nor an addendum "
                    f"the claim cites, so a peer's commit to a shared file "
                    f"would read the same (CL-160). Name the commit in the "
                    f"row for the exact check", BASIS_TOUCH)
        dirty = (_dirty() & set(files)) if rev == "HEAD" else set()
        if dirty:
            return verdict(
                CLAIMED_UNCOMMITTED, claimed_on, addenda, files, None,
                f"{sorted(dirty)[0]} is changed in the working tree and not "
                f"yet committed — the row and its code go in ONE commit, so "
                f"this is the window before that commit, not a false done")
        if gone_all:
            return verdict(
                CLAIMED_NOT_VERIFIED, claimed_on, addenda, files, None,
                f"claims BUILT on {claimed_on}; the commit(s) that touched its "
                f"files then ({', '.join(gone_all[:4])}) have NO line left in "
                f"those files at {rev} — reverted, deleted or wholly "
                f"rewritten, so the content the claim rests on is not there "
                f"(CL-101)" + (
                    f". A LATER commit does survive ({later_all[0]}): if that "
                    f"is this claim's work, the claim is mis-dated — name the "
                    f"commit in the row" if later_all else ""))
        return verdict(
            CLAIMED_NOT_VERIFIED, claimed_on, addenda, files, None,
            f"claims BUILT on {claimed_on} and no commit touches any of the "
            f"{len(files)} file(s) it names on or after that date, and none "
            f"of them is changed in the working tree either")

    # Two repairs, not one (the `fx` session's X07, 2026-10-06): a row that IS
    # a build dates its claim; a row that never was one drops the word. A
    # message offering only "add a date" pushes the second into claiming a
    # build it did not do.
    return verdict(
        CLAIMED_NOT_VERIFIED, None, addenda, files, None,
        "claims BUILT with no date, so there is nothing to verify the "
        "commits against — date the claim if this row IS a build, or "
        "remove the word if it never was one")


def build_done_index(vault: Optional[Path] = None,
                     ledger: Optional[str] = None,
                     rev: str = "HEAD") -> tuple:
    """Every issuance with a row, verified. Generated — never hand-written."""
    from .citation_check import ledger_text
    _clear_caches()             # one reading of git per index, never a stale one
    _pin_rev(rev)               # CL-1024: the disk blame cache's key for this index
    text = ledger if ledger is not None else ledger_text()
    index = build_index(vault or DEFAULT_VAULT)
    return tuple(verify_item(i, text, rev) for i in index.issuances if i.cells)


def claimed(verdicts) -> tuple:
    # ROW_UNREADABLE is excluded for the same reason NOT_CLAIMED is, and NOT by
    # being folded into it: this tool does not know whether such a row claims
    # anything. `unreadable()` below is how it stays visible instead of silent.
    # F22 / CL-1040: GIT_UNANSWERED likewise - nothing git said grades the row.
    return tuple(v for v in verdicts
                 if v.state not in (NOT_CLAIMED, ROW_UNREADABLE, GIT_UNANSWERED))


def unanswered(verdicts) -> tuple:
    """F22 / CL-1040: the rows graded while git did not answer, by name - a
    condition, not a silence and not a false done. Re-grade them."""
    return tuple(v for v in verdicts if v.state == GIT_UNANSWERED)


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


def part_built(verdicts) -> tuple:
    """F21 / CL-111: rows that DECLARE themselves not built and say in prose
    that a part of them is — the built-and-not-wired shape the estate keeps
    finding. Not done, and not silent either: this is how they stay visible
    after the grader stopped (wrongly) counting them as finished."""
    return tuple(v for v in verdicts if v.built_in_prose)


def touch_only(verdicts) -> tuple:
    """F56 / CL-160: rows verified by TOUCH alone — a surviving commit touched
    a named file and nothing ties it to the claim. Not a false done and not a
    refusal (a required link would refuse real builds — Bird et al. 2009,
    and 56 of 160 measured here); listed so the weakest verifications are
    visible by name. The exact repair is to name the commit in the row."""
    return tuple(v for v in verdicts
                 if v.state == BUILT_AND_VERIFIED and v.basis == BASIS_TOUCH)
