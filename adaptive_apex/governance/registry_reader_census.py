"""Which source files read the tester registry, and does each honour the void list? — CL-395.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The void ruling (ledger addendum 665
section 1) was honoured by the readers that remembered to ask
`forward_holds.voided` and by no other: on 2026-10-26, 6 of the 38 source
files naming `data/tester/registry.jsonl` did, and T2 pooled a void id's
fills into two live strategies' evidence. Nothing listed the readers, so
nothing could keep the NEXT one honest — the CL-279 shape, one ruling
honoured by some stages and not others.

**WHAT IT DOES.** Over every TRACKED `.py` under `adaptive_apex/`, `scripts/`
and `tools/`, a file that names the registry path is classed:

  * OWNER      — `adaptive_apex/testing/forward_registry.py`, the one reader;
  * MEDIATED   — it imports `forward_registry` (checked in its text);
  * VOID_AWARE — it calls `voided(` or `hold_reason(` itself, or imports
                 either from `forward_holds` under an alias (checked);
  * GATE       — `scripts/mc_*.py` or `scripts/break_*.py`: a measurement on
                 planted or replayed stores, never a standing loop's decision;
  * DECLARED   — listed in `DECLARED` with the reason it acts on nothing
                 (an observer: a count, a freshness read, a provenance list,
                 a docstring), each reason checked by reading the file.

Anything else is a FINDING, and `tests/test_cl395_void_reach.py` fails on one.
A file that reads through `forward_registry` without naming the path needs
no class: it cannot see a void row as live.

**THE HONEST LIMITS, CARRIED.** Static: a function handed registry ROWS by
its caller, or the path through an imported constant, is invisible here;
the first is covered where the caller is mediated, the second is the three
gates that import a reader module's constant. A DECLARED observer is trusted
to stay an observer: a new decision inside one is a re-classification the
reviewer owes, which no syntax rule can see.

DETERMINISM: pure over files; no clock, no randomness.
"""
from __future__ import annotations

import pathlib
import re
import subprocess
from typing import Dict, Iterable, List, Optional, Tuple

REPO = pathlib.Path(__file__).resolve().parents[2]

OWNER_FILE = "adaptive_apex/testing/forward_registry.py"
OWNER, MEDIATED, VOID_AWARE, GATE, DECLARED_CLASS, FINDING = (
    "OWNER", "MEDIATED", "VOID_AWARE", "GATE", "DECLARED", "FINDING")

#: Every spelling of the registry path seen in the tree on 2026-10-26.
_NAMES = re.compile(r"tester/registry\.jsonl|[\"']tester[\"']\s*[/,]\s*[\"']registry\.jsonl")
_MEDIATED = re.compile(r"\bforward_registry\b")
_VOID_AWARE = re.compile(r"\bvoided\(|\bhold_reason\(|"
                         r"forward_holds\s+import\s+[^\n]*\b(voided|hold_reason)\b")
_GATE = re.compile(r"^scripts/(mc|break)_[^/]+\.py$")
_ROOTS = ("adaptive_apex/", "scripts/", "tools/")

#: path -> why it acts on nothing a void id could corrupt. Read 2026-10-26.
DECLARED: Dict[str, str] = {
    "adaptive_apex/governance/live_stores.py":
        "classifies the registry as a live store (a path in a class list); reads no row",
    "adaptive_apex/health/benchmark.py":
        "plants a registry into a scratch copy of the estate for the health benchmark; decides nothing",
    "adaptive_apex/health/grounded_live.py":
        "grounds the nightly's citations against the registry's rows (report only)",
    "adaptive_apex/health/harmony_nightly.py":
        "reconciles ledger counts across three stores (report only)",
    "adaptive_apex/health/monitors.py":
        "counts registry rows for the health monitors (report only)",
    "adaptive_apex/health/promotion_judge_check.py":
        "reconciles T2 status against the stage record (report only; T2's VOID state is in T2_STATES)",
    "adaptive_apex/health/stage_probers.py":
        "replays known opportunities through the stages' own records, read-only (report only)",
    "adaptive_apex/health/watcher.py":
        "data freshness per admitted leg and funnel counts (report only; over-watching is the safe side)",
    "adaptive_apex/reporting/l_emitter.py":
        "names the registry as a source and counts its lines; strategies' states come from t2_status",
    "adaptive_apex/research/holdout_discipline.py":
        "names the registry in a docstring only",
    "adaptive_apex/testing/asset_access.py":
        "names the registry in a docstring only",
    "adaptive_apex/testing/lesson_resolution.py":
        "closes a lesson when the registry row it said was missing exists (evidence of a write, not of an edge)",
    "scripts/measure_cl279_before_after.py":
        "CL-279's one-off before/after record, written 2026-10-16; not a standing loop",
    "scripts/measure_cl686_vintage_residue.py":
        "F169 / CL-686's read-only research measurement (2026-11-13): counts cache-vintage anchors "
        "per registry leg, prints one JSON document, writes nothing; not a standing loop",
    "scripts/replay_decisions.py":
        "the release gate's decision replay: compares two code versions on the same rows; sizes nothing",
}


def tracked(repo: pathlib.Path = REPO) -> List[str]:
    from adaptive_apex.governance import git_env
    out = subprocess.run(["git", "ls-files", "--", *_ROOTS], cwd=str(repo),
                         capture_output=True, text=True, check=True,
                         env=git_env.scrubbed()).stdout
    return sorted(p for p in out.splitlines() if p.endswith(".py"))


def classify(path: str, text: str,
             declared: Optional[Dict[str, str]] = None) -> Optional[str]:
    """The class of one file, or None when it does not name the registry."""
    if not _NAMES.search(text):
        return None
    if path == OWNER_FILE:
        return OWNER
    if _MEDIATED.search(text):
        return MEDIATED
    if _VOID_AWARE.search(text):
        return VOID_AWARE
    if _GATE.match(path):
        return GATE
    if path in (DECLARED if declared is None else declared):
        return DECLARED_CLASS
    return FINDING


def census(files: Iterable[Tuple[str, str]],
           declared: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """{path: class} for every file in `files` ((path, text) pairs) that
    names the registry."""
    out = {}
    for path, text in files:
        c = classify(path, text, declared)
        if c is not None:
            out[path] = c
    return out


def run(repo: pathlib.Path = REPO) -> Dict[str, str]:
    files = []
    for p in tracked(repo):
        f = repo / p
        if f.exists():
            files.append((p, f.read_text(encoding="utf-8", errors="replace")))
    return census(files)


def findings(result: Dict[str, str]) -> List[str]:
    return sorted(p for p, c in result.items() if c == FINDING)


def stale_declarations(result: Dict[str, str],
                       declared: Optional[Dict[str, str]] = None) -> List[str]:
    """Declared paths that no longer read as DECLARED (moved, mediated, or
    gone) — a declaration that outlives its file is a list going stale."""
    d = DECLARED if declared is None else declared
    return sorted(p for p in d if result.get(p) != DECLARED_CLASS)
