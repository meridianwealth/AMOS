"""Every §-reference must point at a clause that exists.

Built after `MILESTONE_LEDGER.md` addendum 33: a reference to "§46.5 §1.4" was  [CITATION-QUOTE]
constructed, then cited from itself through four documents, and reached a
**ratified** amendment. The clause does not exist — §46.5 PASS CRITERIA has no
numbered sub-clauses — and the real rule, §46.3, forbade what the phantom one was
cited to permit.

WHY THIS CHECKS COMPOUNDS AND NOT EVERY REFERENCE
--------------------------------------------------
The obvious guard — "every §N.N resolves to an ARCH-06 sub-section" — was built
first and produced **29 distinct false positives across ~250 occurrences**.
Almost all were legitimate: `determinism.py`'s "§3.2" means §3.2 of the
deterministic-oracles amendment, and FIX documents number their own sections
too. A guard at that noise level is one nobody reads, which is worse than none.

So it checks the **compound** form specifically — `§46.5 §1.4`, an ARCH-06  [CITATION-QUOTE]
section followed by a token claimed as a sub-clause OF it. **ARCH-06 defines no
third level anywhere**, so every compound of that shape is unresolvable by
construction, and the false-positive rate is zero by the same argument.

WHAT IS OUT OF SCOPE, AND WHY
------------------------------
`MILESTONE_LEDGER.md` and `STRATEGY_HISTORY.md` are **append-only**. They carry
the struck references permanently and correctly — that is what makes the error
diagnosable. Scanning them would guarantee a permanent failure, so the guard
covers live code and current decision records only.

A line that QUOTES the error in order to correct it is marked
`[CITATION-QUOTE]` and skipped. The marker is explicit rather than inferred: a
guard that tried to detect "this mention is a correction" from surrounding
prose would be guessing.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

#: `§46.5 §1.4`, `§46.5 section 2.2` — a section, then a claimed sub-clause of it.  [CITATION-QUOTE]
COMPOUND = re.compile(r"§\s?(\d{1,2}\.\d{1,2})\s+(?:§|section\s)\s?"
                      r"(\d{1,2}(?:\.\d{1,2})*)")

#: An explicit opt-out for text that quotes the error to correct it.
QUOTE_MARKER = "[CITATION-QUOTE]"

#: Files this guard does not scan, and why each is out of scope.
#:
#:   * The two histories are **append-only**. They carry the struck references
#:     permanently and correctly — that is what makes the error diagnosable —
#:     so scanning them would guarantee a permanent failure.
#:   * This guard's own test file necessarily contains the pattern it detects,
#:     as fixtures. A detector cannot be tested without one.
EXCLUDED = ("MILESTONE_LEDGER.md", "STRATEGY_HISTORY.md",
            "test_section_references.py")


def scan_text(text: str, name: str = "") -> list:
    """Every compound reference, as (line number, matched text, line)."""
    out = []
    for i, line in enumerate(text.split("\n"), 1):
        if QUOTE_MARKER in line:
            continue
        for m in COMPOUND.finditer(line):
            out.append((i, m.group(0), line.strip()[:120]))
    return out


def scan_repo() -> dict:
    """Live code and scripts. Returns {relative path: [findings]}."""
    findings = {}
    for pattern in ("adaptive_apex/**/*.py", "tests/**/*.py", "scripts/*.py"):
        for path in sorted(REPO_ROOT.glob(pattern)):
            if any(x in path.parts for x in (".venv", "legend", ".claude")):
                continue
            if path.name in EXCLUDED:
                continue
            hits = scan_text(path.read_text(encoding="utf-8", errors="replace"))
            if hits:
                findings[path.relative_to(REPO_ROOT).as_posix()] = hits
    return findings


def scan_vault(vault: Path) -> dict:
    """Current decision records and the open-items register."""
    findings = {}
    for sub in ("03-decisions/*.md", "05-build/*.md"):
        for path in sorted(vault.glob(sub)):
            hits = scan_text(path.read_text(encoding="utf-8", errors="replace"))
            if hits:
                findings[path.name] = hits
    return findings


def report(findings: dict) -> str:
    if not findings:
        return "no compound §-references — every citation points at one clause"
    lines = ["COMPOUND §-REFERENCE(S) FOUND — these name a sub-clause of an",
             "ARCH-06 section, and ARCH-06 defines no third level anywhere.",
             "",
             "The last one of these reached a RATIFIED amendment and was cited",
             "to permit exactly what the real clause forbids (addendum 33).",
             ""]
    for name, hits in sorted(findings.items()):
        for line_no, matched, snippet in hits:
            lines.append(f"  {name}:{line_no}  {matched}")
            lines.append(f"      {snippet}")
    lines += ["",
              "Resolve the reference against 01-architecture/ and cite the",
              f"section that actually contains it. If the line QUOTES the error",
              f"in order to correct it, append {QUOTE_MARKER} to that line."]
    return "\n".join(lines)
