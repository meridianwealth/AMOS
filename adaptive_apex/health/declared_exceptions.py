"""HC.research.declared_exceptions — does every declared landing exception on a research note END?
F236 / CL-1551 (session A6, 2026-12-22), with CL-1518. PROVISIONAL: R-CL1518-1, self-resolved under addendum 718
and routed to amos-assistant. Four steps: research/R-CL1518-graded-leg-full-text.md (gate
scripts/mc_cl1518_graded_leg.py, C4).

THE GAP, NAMED (R3). R-24 (c)'s landing check admits a note that is missing a leg when it DECLARES an exception:
CL-863's `**Four-step: step k of 4**`, or CL-1518's `**Graded leg: none read in full**`. The admission had no end
and no reader. `survey` counted the declarations in a tally that no report showed. Measured 2026-12-22: 106 notes
declare the four-step line, 56 of them still miss a leg, and 24 of those 56 were first committed more than 14 days
earlier.

WHAT THIS DOES. Once a night it reads every research note, its first-commit date (one `git log` pass, taken from
the history and never from the wall clock), and `tools/r24_conformance.declared_exceptions`. It is AMBER when a
declared note still lacks a leg more than `DECLARED_MAX_AGE_DAYS` (30, chosen a priori, PROVISIONAL) after its
first commit, and it names each such note. It is born in SHADOW (H68): it is measured and never alarmed until the
detector gate adopts it.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. It ages the CL-863 four-step line as well as the new empty leg.
It names each note with its age, its kind and the legs it lacks. It reads the tree it runs in, so a release reads
its own notes.

LIMITS, stated. The age is the note's FIRST commit. A note that finished its four steps but never updated its
step line is still read by its legs, so it leaves the list once it conforms. The 30 days rest on no measurement
(section 3.1 (c)).
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys
from typing import Dict, List, Optional, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.research.declared_exceptions"
COMPONENT = (50, "Harness itself")


def first_commits(repo_root: str = ".") -> Dict[str, dt.date]:
    """research note name -> the date of the commit that first added it, read from one `git log` pass."""
    from adaptive_apex.governance.git_env import scrubbed
    out = subprocess.run(["git", "log", "--diff-filter=A", "--format=@%cs", "--name-only", "--", "research/"],
                         cwd=repo_root, capture_output=True, text=True, env=scrubbed(), check=True).stdout
    firsts: Dict[str, dt.date] = {}
    day: Optional[dt.date] = None
    for line in out.splitlines():
        if line.startswith("@"):
            day = dt.date.fromisoformat(line[1:].strip())
        elif line.startswith("research/R-") and line.endswith(".md") and day is not None:
            firsts[line.split("/", 1)[1]] = day          # newest first, so the last write is the first add
    return firsts


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def receipt_from(run_on: str, found: List[dict], max_age: int, shadow: bool = False) -> CheckReceipt:
    note = (f"research/R-*.md declaring a landing exception (CL-863 four-step, CL-1518 empty graded leg) and "
            f"still lacking an R-24 (c) leg, aged from the first commit to {run_on}")
    stale = sorted((e for e in found if e["stale"]), key=lambda e: (-e["age_days"], e["note"]))
    tail = (f" || {len(found)} declared note(s) lacking a leg; {len(stale)} older than {max_age} days; "
            f"{sum(1 for e in found if e['age_days'] is None)} with no first commit (not aged)")
    if stale:
        outcome = "AMBER"
        detail = ("a declared exception has outlived its line; finish the note's legs or strike the declaration: "
                  + " | ".join(f"{e['note']} ({e['kind']}, {e['age_days']} days: {'; '.join(e['why_not'])[:160]})"
                               for e in stale) + tail)
    else:
        outcome, detail = "GREEN", "every declared exception is within its line" + tail
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; it would read "
                                      "AMBER: " + detail)
    return _receipt(run_on, outcome, note, detail)


def declared_exceptions_receipt(run_on: str, repo_root: str = ".", shadow: bool = False
                                ) -> Tuple[CheckReceipt, List[dict]]:
    """(receipt, readings) for the nightly. `run_on` is an ISO date (S8)."""
    tools = os.path.join(os.path.abspath(repo_root), "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    try:
        import r24_conformance as R
        firsts = first_commits(repo_root)
        rdir = os.path.join(repo_root, "research")
        entries = []
        for name in sorted(os.listdir(rdir)):
            if name.startswith("R-") and name.endswith(".md"):
                text = open(os.path.join(rdir, name), encoding="utf-8", errors="replace").read()
                entries.append((name, text, firsts.get(name)))
        found = R.declared_exceptions(entries, R.disk_reader(repo_root), R.load_cutover(repo_root),
                                      dt.date.fromisoformat(run_on))
    except (OSError, ImportError, subprocess.CalledProcessError, ValueError) as e:
        return _receipt(run_on, "ERROR", "research/", f"the notes or their history could not be read: {e}"), []
    return receipt_from(run_on, found, R.DECLARED_MAX_AGE_DAYS, shadow), found
