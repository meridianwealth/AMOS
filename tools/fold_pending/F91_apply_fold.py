"""F91 SESSION-ACCOUNTABILITY: register row L72 and CL-305's two cells.
Session adaptive-apex-oneclick-prod-18, 2026-10-17, addendum 785. Row-by-row
and REFUSING: every line this script does not own must be byte-identical
before and after, and each target must be found exactly once in its expected
shape, or nothing is written. CL-314 (logged by the same build, Needs a ruling
YES) stays OPEN and is not touched.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"

L72 = (
    "| L72 | DONE | CR-SESSION-ACCOUNTABILITY | Nobody owned a cluster: DONE was taken on a "
    "session's word and a late row sat ownerless (CL-305) | engineering | BUILT 2026-10-17 "
    "(addendum 785; ruled by Hussain, addendum 773). `adaptive_apex/governance/assignments.py`: "
    "the assignments ledger (handed / row_added / closed / reopened), folded per cluster, and "
    "the per-session scoreboard; `tools/assignments.py` hands, records the assistant's "
    "five-section report, and prints status and the scoreboard. `tools/log_fault.py`: every new "
    "row INHERITS its cluster's OPEN assignment or names `assign_to`, else is refused "
    "(OWNER_UNNAMED); the rule is `assignments.owner_check`. "
    "`adaptive_apex/governance/handoff_check.py` + `tools/handoff_check.py`: DONE verified "
    "mechanically (rows folded, board DONE, the cluster's tests at HEAD, its own addendum and "
    "cited commits, LEFTOVERS tagged, the report received); the owning session closes its own "
    "assignment on PASS. `adaptive_apex/health/assignment_health.py`: HC.governance.assignments "
    "at step 6za, SHADOW, names STALL (N = 3 run days), ORPHAN, RELEASED_OPEN and REOPENED by "
    "session and reopens a closed assignment that no longer verifies; a P1 rule silent in "
    "shadow, a digest line, /scoreboard. First close through it: F47 (prod-e0). Repo 47a3007, "
    "78d090e, d021d01 | nothing blocks it. LEFTOVERS: the `ruled` event and its nightly "
    "condition - RULING CL-314; the CLAUDE.md pointer waits on Hussain's word in session - "
    "LIMIT, by his instruction; forward-only coverage, unresolvable cited tokens unread, a LIMIT "
    "tag checked for a reason not its truth, nightly test cost growing - LIMIT, by design or a "
    "measured price; six provisionals R-F91-1..6 IN FORCE, AWAITING PRESENTATION | 1 | "
    "governance | M14 | `tests/test_f91_session_accountability.py` (18), "
    "`tests/test_fault_intake.py` (+4) | `scripts/mc_f91_session_accountability.py` GREEN: 18 "
    "plant readings and twins as pre-registered (sha1 a8d32750), 6 of 6 mutants caught, real "
    "record as predicted | addendum 785 |"
)

OLD_TAIL = "| — | OPEN |"
NEW_TAIL = "| L72 | ~~OPEN~~ FOLDED 2026-10-17 as `CR-SESSION-ACCOUNTABILITY` (row L72, addendum 785) |"


def main() -> int:
    raw = REG.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    before = list(lines)
    touched = set()

    hits = [i for i, l in enumerate(lines) if l.startswith("| **CL-305** |")]
    if len(hits) != 1:
        print(f"REFUSE: CL-305 found {len(hits)} times"); return 1
    i = hits[0]
    if not lines[i].endswith(OLD_TAIL):
        print(f"REFUSE: CL-305's tail is not the expected shape: {lines[i][-90:]!r}"); return 1
    lines[i] = lines[i][: -len(OLD_TAIL)] + NEW_TAIL
    touched.add(i)

    if any(l.startswith("| L72 |") for l in lines):
        print("REFUSE: L72 already present"); return 1
    l71 = [i for i, l in enumerate(lines) if l.startswith("| L71 |")]
    if len(l71) != 1:
        print(f"REFUSE: L71 found {len(l71)} times"); return 1
    item = L72.split(" | ")[3]
    if len(item) > 120:
        print(f"REFUSE: Item cell {len(item)} chars > 120 (REG-37c)"); return 1
    lines.insert(l71[0] + 1, L72)

    shifted = [l for j, l in enumerate(lines) if j != l71[0] + 1]
    if len(shifted) != len(before):
        print("REFUSE: line count drifted"); return 1
    for j, (a, b) in enumerate(zip(before, shifted)):
        if j in touched:
            continue
        if a != b:
            print(f"REFUSE: line {j + 1} would change"); return 1

    tmp = REG.with_suffix(".md.f91tmp")
    tmp.write_bytes(nl.join(lines).encode("utf-8"))
    from adaptive_apex.runtime.durable_replace import replace as durable_replace
    durable_replace(str(tmp), str(REG))
    print(f"WROTE L72 + CL-305's two cells; {len(before) - len(touched)} other lines proven identical")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    sys.exit(main())
