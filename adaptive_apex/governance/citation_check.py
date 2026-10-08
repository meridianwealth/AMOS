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
    """
    global _BASENAMES
    if _BASENAMES is None:
        out: dict = {}
        for root in CODE_ROOTS:
            for f in (repo_root / root).rglob("*.py"):
                if "__pycache__" in f.parts:
                    continue
                out.setdefault(f.name, []).append(
                    f.relative_to(repo_root).as_posix())
        _BASENAMES = out
    return _BASENAMES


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


def unresolvable_paths(text: str, repo_root: Optional[Path] = None) -> tuple:
    """Backticked `.py` spans naming no file that exists.

    Kept separate from `_code_paths` deliberately: a citation to a file that
    does not exist is a defect of its own, and it must not be able to make an
    addendum read as EXEMPT.
    """
    root = repo_root or REPO_ROOT
    return tuple(tok for tok in dict.fromkeys(CODE_PATH.findall(text))
                 if resolve_code_path(tok, root) is None)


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
    root = repo_root or REPO_ROOT
    paths = _code_paths(addendum.text, root)
    quotes = _quotes(addendum.text)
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
