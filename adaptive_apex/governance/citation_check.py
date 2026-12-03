r"""Does this addendum's claim about the code carry a quote that is actually there?

REG-35e's guardrail, in the form its own break-test forced. The register row's
pin is **"QUOTE-verified citations, never keyword detection (0 of 6)"**.

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** nothing checks that a claim entering `MILESTONE_LEDGER.md`
has a verifiable basis.

**What the system does today in its absence:** nothing at all, and the ledger
is APPEND-ONLY — *"a bad claim committed is a bad claim forever, correctable
but never removable"*. `tools/unified_change_check.py` is the nearest
mechanism and asks a different question: whether an ACT carries its spec node,
ledger line, tests and register row. It says nothing about whether a claim's
citation is real.

WHY THIS DOES NOT DETECT THE CLAIM — THE ATTACK THAT KILLED THE FIRST DESIGN
=============================================================================
35e was first written as a keyword gate over
broken/defect/bug/wrong/fails/missing/absent/regression/incorrect/error. Its
break-test ran it against the six real false alarms of 2026-09-24:

      SILENT  "E1-2 tripped a safety guard"
      SILENT  "AMD's registered band is unstable"
      SILENT  "five strategies are unscoreable forever"
      SILENT  "Corwin-Schultz is 46x refuted"
      SILENT  "intraday has not reached the paper book"
      SILENT  "the cross-vs-legs direction is contested"

**Not one contains a trigger word.** Real defect claims are phrased as
findings — *unstable, unscoreable, refuted, has not reached, contested.* The
gate would have been blind to the entire population it was built for.

**So this check never tries to recognise a claim.** It asks a question with
no language judgement in it at all:

    does this addendum name a file in the code, and does at least one
    quoted span in it LITERALLY APPEAR in a file it names?

That survives the keyword attack, and it additionally defeats the
**fabricated citation** — a plausible-looking reference to a real file with
words that are not in it — which a keyword gate could never have caught. It
would have caught the research report's wrong paper title as well (addendum
391, two of five citations defective).

IT BINDS THE NEWEST ADDENDUM ONLY, AND THAT IS A DESIGN CHOICE
================================================================
**Not a weakening — the alternative was measured and rejected.** Verifying
every historical addendum against the working tree turns RED whenever code
legitimately moves under a quote that was true when written. The ledger is a
RECORD; a record does not become false because the thing it recorded changed
afterwards. A check that fires on correct behaviour gets muted, which is the
failure mode 35e's own break-test named twice.

Binding the newest addendum fires at the only moment the fix is cheap —
before the append-only commit — and it is REG-36b's recorded principle
applied: the git-derived DONE list *"works forward and not backward"*, so a
forward-only guarantee is the honest kind.

`audit_all` exists for the same reason a census exists: it REPORTS over every
addendum and asserts nothing.

WHAT IT DOES THAT THE PIN DOES NOT REQUIRE
============================================
  1. **It separates "no citation" from "citation that does not verify".**
     The second is a FABRICATED basis and is materially worse; it is also
     the one no keyword gate could ever reach.
  2. **An addendum that makes no claim about the code is EXEMPT, by its own
     content and not by a list.** Addendum 408 is a permissions record that
     writes no code and names none, and a gate that failed it would be
     demanding a citation for a claim nobody made.
  3. **It names which file each verified quote came from**, so a reader can
     follow the basis rather than trust the tick.

THE LIMIT, STATED RATHER THAN DISCOVERED
==========================================
**One verified quote does not make an addendum true.** An addendum can carry
one real quote and any number of unfounded claims beside it, and nothing
mechanical catches that. This lowers the floor; it does not raise the
ceiling — the same sentence
`tests/test_claude_md_makes_no_stale_claims.py` writes about itself, and for
the same reason.

RELATIONSHIP TO `adaptive_apex/health/spec_scope.py`
------------------------------------------------------
That module already opens `MILESTONE_LEDGER.md` at line 121 and already
matches `## Addendum (\d+)` — but it reads only the head addendum NUMBER,
while this needs the BODY. Two different reads of one file rather than two
parsers of one thing, and it is named here so the next reader does not have
to decide that again.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parents[2]

#: ~~The same shape `spec_scope.py` matches, deliberately.~~ — struck
#: 2026-10-08 (F41 / CL-138): no longer the same shape. The ledger's own
#: correction rule is to strike in place, and on 2026-09-18 a heading NUMBER
#: was corrected that way (`70ccc83`: `## Addendum ~~315~~ 316`). The old
#: pattern matched neither number, so that block read as the previous
#: addendum's body and its collision with the charter session's own 316 was
#: invisible to every duplicate check. This reads that ONE specified form —
#: a struck number, one space, the number that replaces it — as the
#: replacement; nothing looser. A liberal "first number after the word"
#: reads the STRUCK number (315) in all 356 ledger commits that carry the
#: line, which is the misreading itself (research/R-F41-struck-heading-parse.md).
#: Replayed over all 610 ledger commits it parses every `## Addendum` line
#: ever written. `spec_scope.py` still uses the old shape and reads only the
#: NEWEST heading, which a legacy struck line can never be; the gate below
#: (`malformed_headings`, and the no-growth ratchet on `struck_headings` in
#: `tests/test_f41_struck_heading_parse.py`) is what keeps the two from
#: meeting a form one of them cannot read.
ADDENDUM_HEAD = re.compile(r"^## Addendum (?:~~\d+~~ )?(\d+)\b")

#: Any line that LOOKS like an addendum heading, parseable or not.
HEADING_LIKE = re.compile(r"^## Addendum\b")

#: The struck-number form, both numbers captured.
STRUCK_NUMBER = re.compile(r"^## Addendum ~~(\d+)~~ (\d+)\b")

#: A backticked span naming a Python file inside this repo's code.
CODE_PATH = re.compile(r"`([A-Za-z0-9_./-]+\.py)(?::\d+)?`")

#: Directories whose files are CODE. A path outside them is a document.
CODE_ROOTS = ("adaptive_apex", "scripts", "tools", "tests")

#: A quoted span. Both forms the ledger actually uses: italic-quoted
#: (*"..."*) and plain double quotes. Backticked code spans are taken too —
#: an addendum quoting a line of source writes it in backticks, which is how
#: the citation in 35e's own correction was written.
QUOTED = re.compile(r'\*"(.+?)"\*' r'|"([^"\n]{12,400})"', re.DOTALL)
BACKTICKED = re.compile(r"`([^`\n]{12,400})`")

#: F45 / CL-581: what a STRIKE is, read as GFM defines it — *"a matching pair
#: of one or two tildes"*, *"Three or more tildes do not create a
#: strikethrough"*, and *"a new paragraph will cause strikethrough parsing to
#: cease"* — with the ledger's two-tilde form only. Code spans are masked
#: first: GFM gives *"Code span backticks ... higher precedence than any other
#: inline constructs"*, and addendum 919 carries a lone `~~` inside one.
_CODE_SPAN = re.compile(r"`[^`\n]*`")
_STRIKE = re.compile(r"(?<!~)~~(?!~)(?:(?!\n[ \t]*\n).)+?(?<!~)~~(?!~)", re.S)

#: Below this, a "quote" is a token and matching it proves nothing — every
#: short identifier appears somewhere. Chosen a priori at 12 characters and
#: recorded as such (R1): it is not derived from data, and the negative
#: control in the tests is what would move it.
MIN_QUOTE_CHARS = 12


@dataclass(frozen=True)
class Addendum:
    number: int
    title: str
    text: str
    start_line: int


@dataclass(frozen=True)
class Verdict:
    """What an addendum's citations came to.

    `state` is one of:

        EXEMPT      it names no code file, so it asserts nothing about the
                    code and a citation would be a demand for a basis for a
                    claim nobody made
        VERIFIED    at least one quoted span literally appears in a code
                    file the addendum names
        UNVERIFIED  it names code files and NOT ONE of its quotes appears in
                    any of them. Either the basis is missing or it is
                    fabricated, and this check cannot tell those apart —
                    which is why it says UNVERIFIED and not "false"
    """

    number: int
    state: str
    paths_named: tuple
    verified: tuple            # (quote, path) pairs that matched
    quotes_considered: int

    @property
    def ok(self) -> bool:
        return self.state in ("EXEMPT", "VERIFIED")


def split_addenda(text: str) -> tuple:
    """Every `## Addendum N` section, in file order."""
    lines = text.splitlines()
    heads = []
    for n, line in enumerate(lines):
        m = ADDENDUM_HEAD.match(line)
        if m:
            heads.append((n, int(m.group(1)), line.strip()))
    out = []
    for i, (n, num, title) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(lines)
        out.append(Addendum(num, title, "\n".join(lines[n:end]), n + 1))
    return tuple(out)


def malformed_headings(text: str) -> tuple:
    """(line number, line) for every line that LOOKS like an addendum heading
    and that `ADDENDUM_HEAD` does not parse. Every reader skips such a line
    silently — its block becomes the previous addendum's body — so the only
    honest place for it to fail is a gate (RFC 9413 §5.1, "virtuous
    intolerance"); readers keep tolerating it (RFC 1122 §1.2.2)."""
    return tuple((n + 1, line) for n, line in enumerate(text.splitlines())
                 if HEADING_LIKE.match(line) and not ADDENDUM_HEAD.match(line))


def struck_headings(text: str) -> tuple:
    """(line number, struck number, replacing number) for every heading whose
    NUMBER was corrected in place. The other ledger parsers in this estate
    still read the old shape, so each of these is a line they misattribute."""
    return tuple((n + 1, int(m.group(1)), int(m.group(2)))
                 for n, line in enumerate(text.splitlines())
                 for m in [STRUCK_NUMBER.match(line)] if m)


def live_text(text: str) -> str:
    """`text` with every STRUCK span blanked: same length, same newlines.

    F45 / CL-581. The ledger's correction rule (S6) keeps a wrong citation
    struck in place, and the stager refuses a correction that does not
    (`ledger_stage`: *"strike the HEAD words"*). A reader that took struck
    words as a claim made those two owners disagree by design: a corrected
    citation stayed refused for as long as its addendum was the newest, and
    the only way through was to un-backtick the struck token (bf112f0d,
    addendum 1100). Struck text is retracted, which is how `done_index` and
    `alerts/rulings.py` already read it; this reads it the same way, by GFM's
    definition of a strike rather than a looser pattern.
    """
    masked = _CODE_SPAN.sub(lambda m: m.group(0).replace("~", "\0"), text)
    out = list(text)
    for m in _STRIKE.finditer(masked):
        for i in range(m.start(), m.end()):
            if out[i] != "\n":
                out[i] = " "
    return "".join(out)


_BASENAMES: Optional[dict] = None


def _basename_map(repo_root: Path) -> dict:
    """basename -> every code file with that name.

    **A BARE BASENAME IS HOW THIS ESTATE WRITES A PATH**, and refusing one
    was a false refusal on a correct citation. Addendum 415 cited
    `loop_background.py`, which lives under `scripts/`; this module resolved
    only against the repo root and the package, and refused it.

    `tests/test_claude_md_makes_no_stale_claims.py` already states the
    convention and already resolves this way — *"Paths in CLAUDE.md are
    written the way a reader would say them, not as repo-relative paths."*
    Being stricter than the estate's own convention makes the check wrong
    about correct behaviour, and a check that is wrong in that direction
    gets muted.

    *Corrected 2026-10-08 (F45 / CL-145):* the cache is now keyed by the
    root it was built from. It was one global, so a call with any other
    `repo_root` was answered from whichever tree was scanned first — the
    parameter was accepted and ignored for every bare basename. No caller
    in the estate passes another root today (searched: `done_index.py` and
    this module only), so nothing it returned for `REPO_ROOT` changes; the
    F45 gate builds its worlds in temporary trees and would have read the
    wrong one.
    """
    global _BASENAMES
    key = Path(repo_root).resolve()
    if _BASENAMES is None:
        _BASENAMES = {}
    if key not in _BASENAMES:
        out: dict = {}
        for root in CODE_ROOTS:
            for f in (repo_root / root).rglob("*.py"):
                if "__pycache__" in f.parts:
                    continue
                out.setdefault(f.name, []).append(
                    f.relative_to(repo_root).as_posix())
        _BASENAMES[key] = out
    return _BASENAMES[key]


def resolve_code_path(tok: str, repo_root: Optional[Path] = None):
    """One repo-relative code file for a path token, or None.

    **The single resolver for this package.** `done_index.py` imports it
    rather than carrying its own, because two modules resolving paths two
    different ways is R-002's shape and produced exactly that: one accepted
    `loop_background.py` while the other refused it, on the same day.

    Ambiguity is never resolved by picking — a basename matching two files
    returns None. A confident wrong answer is worse than a stated absence.
    """
    root = repo_root or REPO_ROOT
    if "/" not in tok:
        hits = _basename_map(root).get(tok, [])
        return hits[0] if len(hits) == 1 else None
    for base in (root, root / "adaptive_apex"):
        f = base / tok
        if f.is_file():
            rel = f.relative_to(root).as_posix()
            if rel.split("/")[0] in CODE_ROOTS:
                return rel
    return None


def _code_paths(text: str, repo_root: Path) -> tuple:
    """Backticked `.py` spans that resolve to a file under a code root.

    A path that does not resolve is NOT returned and NOT silently ignored —
    `unresolvable_paths` returns it, and the test asserts on that separately.
    Folding the two together would let a typo read as an exemption.
    """
    out = []
    for tok in dict.fromkeys(CODE_PATH.findall(text)):
        rel = resolve_code_path(tok, repo_root)
        if rel:
            out.append(rel)
    return tuple(dict.fromkeys(out))


#: What a cited `.py` span resolves to (F45 / CL-145). The first three name a
#: file a clone of this tree can carry; the rest are why a span names none.
CODE = "CODE"              # a file under a code root (`resolve_code_path`)
EVIDENCE = "EVIDENCE"      # a repo-relative file outside the code roots, in git
UNTRACKED = "UNTRACKED"    # on disk, not ignored, not yet in git: commit it WITH the addendum
IGNORED = "IGNORED"        # on disk and git-ignored: it can never enter the tree
AMBIGUOUS = "AMBIGUOUS"    # a bare basename matching two or more code files
MISSING = "MISSING"        # no such file under this repo
UNJUDGED = "UNJUDGED"      # on disk, but git could not say whether it is ignored
#: F38 / CL-1053: absent from disk, and git records the commit that deleted it
#: in HEAD's history (that commit is the state's one `candidates` entry). Every
#: clone carries it there, so under F45's criterion it resolves.
RETIRED = "RETIRED"

#: The states that RESOLVE. UNTRACKED is among them on purpose: the check runs
#: before the commit, while a new file is untracked by construction, and the
#: estate's code-root files have always resolved on disk (see `path_states`).
#: RETIRED is among them since 2026-12-03 (F38 / CL-1053): a file deleted on
#: purpose is preserved in git history, where every reader can reach it.
RESOLVING = frozenset({CODE, EVIDENCE, UNTRACKED, RETIRED})


def _deleted_at(tok: str, root: Path) -> Optional[str]:
    """F38 / CL-1053: the commit in HEAD's history that deleted the repo-relative path `tok`, or None.
    Only a path with a slash is asked: a bare name names a root file or nothing (CL-397)."""
    if "/" not in tok or tok.startswith(("/", "../")) or ":" in tok or "\\" in tok:
        return None
    lines = _git_lines(root, "log", "-1", "--format=%H", "--diff-filter=D", "HEAD", "--", tok)
    return lines[0] if lines else None



@dataclass(frozen=True)
class PathState:
    token: str
    state: str
    rel: Optional[str]         # the repo-relative file, where one was found
    candidates: tuple = ()     # AMBIGUOUS: every code file with the name
    #: F45 / CL-581: cited ONLY inside struck text. Retracted, so never
    #: refused; `state` still says what the struck token names.
    struck: bool = False

    @property
    def resolves(self) -> bool:
        return self.state in RESOLVING

    @property
    def refused(self) -> bool:
        """A citation naming no file a clone can carry. A struck span is not
        a citation, so it is never refused."""
        return not self.resolves and not self.struck


def _git_lines(root: Path, *args: str, stdin: str = "") -> Optional[list]:
    """stdout lines of one git call in `root`, or None when git cannot answer.

    `check-ignore` exits 1 when NOTHING is ignored — an answer, not a failure;
    only 128 (or no git) is a failure.

    **BYTES, NOT TEXT, ON PURPOSE.** In text mode on Windows every `\n`
    written to stdin becomes `\r\n`, so git read each path but the last
    with a trailing `\r`, matched no ignore rule, and the check passed
    every ignored file it was given in a batch. Found by this module's own
    test on its first run (F45), not by reading.
    """
    import subprocess
    try:
        p = subprocess.run(["git", "-C", str(root), *args],
                           input=stdin.encode("utf-8"), capture_output=True)
    except OSError:                                            # pragma: no cover
        return None
    if p.returncode not in (0, 1):
        return None
    out = p.stdout.decode("utf-8", errors="replace")
    return [ln.rstrip("\r") for ln in out.split("\n") if ln.rstrip("\r")]


def _evidence_rel(tok: str, root: Path) -> Optional[str]:
    """`tok` as a repo-relative file on disk, never one outside the repo.

    F146 / CL-603 (ledger addendum 1111): containment is LEXICAL. The path is
    normalised (`..` and `.` folded) and must stay under the root by its own
    spelling; links are never followed for that test. `resolve()` was used
    before and follows a junction OUT of the tree, so in a tree whose
    `artifacts/` is a junction (every clean close worktree since CL-599, and
    every release) a tracked, present file read MISSING. Presence is then
    asked of the file itself, through any link, which is what a clone of the
    tree carries.

    F45 / CL-397: a slash-less token is a file at the repository ROOT, or
    nothing. It was always None, so a tracked root file (`conftest.py`, the
    throwaway scripts) read MISSING when cited by its bare name — 5 live
    citations measured 2026-11-16. A bare name cannot escape the root, and a
    code-root file of the same name is `path_states`' AMBIGUOUS, not this
    function's choice."""
    if "/" not in tok:
        if tok in ("", ".", "..") or "\\" in tok or ":" in tok:
            return None
        return tok if os.path.isfile(os.path.join(str(root), tok)) else None
    base = os.path.normcase(os.path.normpath(os.path.abspath(str(root))))
    full = os.path.normpath(os.path.join(base, tok))
    if os.path.normcase(full) == base or not os.path.normcase(full).startswith(base + os.sep):
        return None                    # `../`, or an absolute token: outside the repo, not ours
    rel = os.path.relpath(full, base).replace(os.sep, "/")
    return rel if os.path.isfile(full) else None


def path_states(text: str, repo_root: Optional[Path] = None) -> tuple:
    """One `PathState` per distinct backticked `.py` span, in text order.

    **THE QUESTION, AND WHY IT IS NOT `resolve_code_path`'s.** That resolver
    answers *"which CODE file is this?"* — its scope is the code roots, and
    `done_index.py` credits a row by it, so it stays exactly as it is. This
    answers *"does this citation name a file a clone of the tree can carry?"*,
    which is what the newest-addendum path test asks. Before F45 the second
    question was answered with the first function, so a tracked break-test
    under `artifacts/` read as MISSING (CL-145: addenda 620, 642 and 643, six
    ledger commits in all, replayed against each commit's own tree).

    **THE CRITERION, RECONCILED (research/R-F45-citation-artifacts-path.md).**
    The reference-rot literature (Klein et al. 2014; Zittrain, Albert &
    Lessig 2014, A) says a citation survives only if the cited material is
    PRESERVED where every reader can reach it — here, in git. Sadowski et al.
    2018 (B+, the opposing source) says a check that BLOCKS must refuse no
    correct work, and a newly written file is untracked until its commit. So
    the blocking line is *a file git would carry* — on disk and not ignored —
    and UNTRACKED is named, not refused: `tools/verify_citations.py` prints it
    as "commit it with the addendum". An IGNORED file is refused: it is on
    this machine's disk and in no clone, ever (Collberg et al.'s lost-laptop
    case). Measured 2026-10-08 on the live ledger: of 944 cited code files,
    0 ignored and 0 untracked, so the IGNORED rule refuses no citation that
    passed before.

    A bare basename resolves among the code roots, as before: an evidence
    file is cited by its repo-relative path, which is how every rulings
    sitting already cites its script. ~~"A bare basename resolves only among
    the code roots"~~ *(struck 2026-11-16, F45 / CL-397: a bare name also
    names a file at the repository root, judged like any evidence; a root
    file sharing a code basename is AMBIGUOUS — measured, none does today.)*

    *F45 / CL-581, 2026-11-16:* a token cited ONLY inside struck text
    (`live_text`) carries `struck=True` beside its file state — named, so a
    reader sees the retraction, and never refused. A token struck once and
    cited live elsewhere is judged as any citation.
    """
    root = repo_root or REPO_ROOT
    out = []
    pending = []                       # (index, rel) awaiting the ignore check
    live = set(CODE_PATH.findall(live_text(text)))
    for tok in dict.fromkeys(CODE_PATH.findall(text)):
        rel = resolve_code_path(tok, root)
        if rel is not None:
            if "/" not in tok and _evidence_rel(tok, root) is not None:
                out.append(PathState(tok, AMBIGUOUS, None, (rel, tok)))
                continue
            out.append(PathState(tok, CODE, rel))
            pending.append((len(out) - 1, rel))
            continue
        if "/" not in tok:
            hits = tuple(_basename_map(root).get(tok, []))
            if len(hits) > 1:
                at_root = (tok,) if _evidence_rel(tok, root) is not None else ()
                out.append(PathState(tok, AMBIGUOUS, None, hits + at_root))
                continue
        rel = _evidence_rel(tok, root)
        if rel is None:
            # F38 / CL-1053: a file deleted on purpose is carried in history, not missing
            sha = _deleted_at(tok, root)
            out.append(PathState(tok, RETIRED, tok, (sha,)) if sha else PathState(tok, MISSING, None))
            continue
        out.append(PathState(tok, EVIDENCE, rel))
        pending.append((len(out) - 1, rel))
    if pending:
        rels = sorted({rel for _, rel in pending})
        ignored = _git_lines(root, "check-ignore", "--stdin", stdin="\n".join(rels))
        tracked = _git_lines(root, "ls-files", "--", *rels)
        for i, rel in pending:
            ps = out[i]
            if ignored is None or tracked is None:
                # A code-root file keeps the on-disk answer it always had;
                # an evidence file is not vouched for without git.
                if ps.state != CODE:
                    out[i] = PathState(ps.token, UNJUDGED, rel)
            elif rel in ignored:
                out[i] = PathState(ps.token, IGNORED, rel)
            elif rel not in tracked and ps.state == EVIDENCE:
                out[i] = PathState(ps.token, UNTRACKED, rel)
    return tuple(PathState(ps.token, ps.state, ps.rel, ps.candidates, True)
                 if ps.token not in live else ps for ps in out)


def unresolvable_paths(text: str, repo_root: Optional[Path] = None) -> tuple:
    """Backticked `.py` spans naming no file a clone of this tree can carry.

    Kept separate from `_code_paths` deliberately: a citation to a file that
    does not exist is a defect of its own, and it must not be able to make an
    addendum read as EXEMPT.

    ~~"naming no file that exists"~~ — the old first line, struck 2026-10-08
    (F45 / CL-145): it said that and returned every span `resolve_code_path`
    could not place among the CODE ROOTS, so a tracked script under
    `artifacts/` read as missing, and so did a basename naming two code
    files. `path_states` says which of those each span is.
    """
    return tuple(ps.token for ps in path_states(text, repo_root)
                 if ps.refused)


def _quotes(text: str) -> tuple:
    found = []
    for m in QUOTED.finditer(text):
        span = m.group(1) or m.group(2) or ""
        found.append(span)
    found.extend(BACKTICKED.findall(text))
    out = []
    for span in found:
        span = " ".join(span.split())
        if len(span) >= MIN_QUOTE_CHARS:
            out.append(span)
    return tuple(dict.fromkeys(out))


def _appears_in(quote: str, path: Path) -> bool:
    """Whitespace-normalised containment.

    Normalised because a quote lifted from source is re-wrapped to the
    ledger's column width, so a byte-exact match would fail on every honest
    multi-line citation and the check would be useless. Normalisation does
    not weaken it: the WORDS must still all be there, in order.
    """
    try:
        body = " ".join(path.read_text(encoding="utf-8",
                                       errors="replace").split())
    except OSError:                                            # pragma: no cover
        return False
    return quote in body


def verify(addendum: Addendum, repo_root: Optional[Path] = None) -> Verdict:
    """F45 / CL-581: read on `live_text` — a struck path or a struck quote is
    retracted and is no basis for VERIFIED. Measured 2026-11-16 over every
    addendum in the live ledger: no verdict moves."""
    root = repo_root or REPO_ROOT
    text = live_text(addendum.text)
    paths = _code_paths(text, root)
    quotes = _quotes(text)
    if not paths:
        return Verdict(addendum.number, "EXEMPT", (), (), len(quotes))
    hits = []
    for quote in quotes:
        for rel in paths:
            if _appears_in(quote, root / rel):
                hits.append((quote, rel))
                break
    state = "VERIFIED" if hits else "UNVERIFIED"
    return Verdict(addendum.number, state, paths, tuple(hits), len(quotes))


def newest(text: str) -> Optional[Addendum]:
    """The addendum being written — the one moment the fix is still cheap."""
    all_ = split_addenda(text)
    return all_[-1] if all_ else None


def audit_all(text: str, repo_root: Optional[Path] = None) -> tuple:
    """Every addendum, REPORTED. Nothing here asserts; see the docstring."""
    return tuple(verify(a, repo_root) for a in split_addenda(text))


def ledger_text(repo_root: Optional[Path] = None) -> str:
    root = repo_root or REPO_ROOT
    return (root / "MILESTONE_LEDGER.md").read_text(encoding="utf-8",
                                                    errors="replace")
